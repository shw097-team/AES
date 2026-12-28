"""Shared deterministic helpers for the CKRS plugin.

This module deliberately depends only on the Python standard library. Later
capability modules add their adapters under their own DAG write scopes.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import re
import stat
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path


SCHEMA_VERSION = 1
PLUGIN_ROOT = Path(__file__).resolve().parents[2]


def bundled_config_path(*parts: str) -> Path:
    """Resolve a policy/registry/config file bundled with the installed plugin."""
    return PLUGIN_ROOT.joinpath("config", "ckrs", *parts)


def resolve_product_root() -> Path:
    """Locate the development product checkout only when one actually exists.

    Installed plugins execute from the Codex plugin cache and must never infer
    a sibling development checkout. An explicit CKRS_PRODUCT_ROOT is honoured
    for development/acceptance commands that operate on product-level fixtures.
    """
    override = os.environ.get("CKRS_PRODUCT_ROOT")
    if override:
        return Path(override).resolve()
    if (PLUGIN_ROOT.parent.name == "plugin-dist"
            and (PLUGIN_ROOT.parents[1] / "cases").is_dir()
            and (PLUGIN_ROOT.parents[1] / "plugin-dist").is_dir()):
        return PLUGIN_ROOT.parents[1].resolve()
    return PLUGIN_ROOT


STATUS_VALUES = (
    "HIT", "NO_MATCH", "UNAVAILABLE", "NOT_CONFIGURED", "ACCESS_DENIED",
    "ERROR", "PARTIAL", "SKIPPED", "NOT_APPLICABLE", "NOT_RUN",
)
RESEARCH_STATUS_VALUES = ("COMPLETE", "LIMITED", "BLOCKED")
BUDGET_KEYS = ("wall", "token", "cost", "retry", "subagent", "experiment")
BUDGET_UNITS = {
    "wall": "seconds",
    "token": "tokens",
    "cost": "usd",
    "retry": "count",
    "subagent": "count",
    "experiment": "count",
}
DEFAULT_LIMITS = {
    # r5: budgets start AVAILABLE as an adaptive soft budget, never as
    # pre-exhausted zero quotas.  Charging paid cost still requires separate
    # authorization (paid_effects_allowed=false).
    "wall": 3600,
    "token": 100000,
    "cost": 10.0,
    "retry": 3,
    "subagent": 4,
    "experiment": 4,
}


class CliError(Exception):
    """Structured fail-closed CLI error."""

    def __init__(self, code: str, message: str, exit_code: int = 2,
                 payload: dict | None = None):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.exit_code = exit_code
        self.payload = payload or {}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def ttl_to_seconds(ttl: str) -> float:
    """Parse a bounded ISO-8601 duration such as PT1H/PT30M/P1D."""
    if not isinstance(ttl, str) or not ttl.strip():
        raise CliError("BUDGET_EXTENSION_INVALID", "ttl 必須為 ISO-8601 duration")
    match = re.fullmatch(
        r"P(?:(\d+(?:\.\d+)?)D)?"
        r"(?:T(?:(\d+(?:\.\d+)?)H)?(?:(\d+(?:\.\d+)?)M)?(?:(\d+(?:\.\d+)?)S)?)?",
        ttl.strip().upper())
    if not match or not any(match.groups()):
        raise CliError("BUDGET_EXTENSION_INVALID", f"ttl 無效：{ttl}")
    if "T" in ttl.strip().upper() and not any(match.groups()[1:]):
        raise CliError("BUDGET_EXTENSION_INVALID", "ttl 的 T 後需有時間分量")
    days, hours, minutes, seconds = (
        float(x) if x is not None else 0.0 for x in match.groups())
    total = days * 86400 + hours * 3600 + minutes * 60 + seconds
    if not math.isfinite(total) or total <= 0:
        raise CliError("BUDGET_EXTENSION_INVALID", "ttl 必須大於 0 且有限")
    return total


def _parse_utc_timestamp(ts: str) -> datetime:
    value = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def canonical_bytes(obj) -> bytes:
    return json.dumps(
        obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def atomic_write_bytes(path: Path, data: bytes) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(temp_name, path)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise
    return path


def write_json_atomic(path: Path, obj) -> Path:
    return atomic_write_bytes(
        path, (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def is_reparse_point(path: Path) -> bool:
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return False
    if stat.S_ISLNK(st.st_mode):
        return True
    flags = getattr(st, "st_file_attributes", 0)
    return bool(flags & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def has_reparse_in_existing_path(path: Path) -> bool:
    cur = Path(os.path.abspath(path))
    while True:
        try:
            if cur.exists() or cur.is_symlink():
                if is_reparse_point(cur):
                    return True
        except OSError:
            return True
        if cur.parent == cur:
            return False
        cur = cur.parent


def read_file_checked(path: Path, max_bytes: int = 8 * 1024 * 1024):
    """Read an explicitly authorized file while rejecting reparse escapes."""
    raw = Path(path)
    if not raw.exists() and not raw.is_symlink():
        raise CliError("SOURCE_MISSING", f"來源不存在：{raw}", 2)
    if has_reparse_in_existing_path(raw):
        raise CliError("ACCESS_DENIED",
                       f"拒絕 symlink/reparse 路徑：{raw}", 3)
    if not raw.is_file():
        raise CliError("SOURCE_UNAVAILABLE", f"來源不是檔案：{raw}", 2)
    resolved = raw.resolve(strict=True)
    if is_reparse_point(resolved):
        raise CliError("ACCESS_DENIED", f"拒絕 reparse 來源：{resolved}", 3)
    with resolved.open("rb") as fh:
        data = fh.read(max_bytes + 1)
    truncated = len(data) > max_bytes
    if truncated:
        data = data[:max_bytes]
    return data, resolved, truncated


class BudgetLedger:
    """Persistent six-category budget; refuses reset/expansion/paid effects."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.data: dict | None = None

    def load(self) -> dict | None:
        if self.data is not None:
            return self.data
        if not self.path.is_file():
            return None
        data = read_json(self.path)
        if not isinstance(data, dict) or data.get("kind") != "BudgetLedger":
            raise CliError("BUDGET_INVALID", "budget ledger 格式不合法")
        cats = data.get("categories")
        if not isinstance(cats, dict) or set(cats) != set(BUDGET_KEYS):
            raise CliError("BUDGET_INVALID", "budget ledger 六類欄位不完整")
        self.data = data
        return data

    @staticmethod
    def _normalize_one(key: str, raw) -> tuple[float | int, str]:
        if isinstance(raw, dict):
            unknown = sorted(set(raw) - {"limit", "soft_limit", "hard_limit", "unit"})
            if unknown:
                raise CliError(
                    "BAD_BUDGET_KEY",
                    f"{key} 未知欄位：{','.join(unknown)}", 2)
            limit = raw.get("limit")
            unit = raw.get("unit", BUDGET_UNITS[key])
        else:
            limit = raw
            unit = BUDGET_UNITS[key]
        if (isinstance(limit, bool) or not isinstance(limit, (int, float))
                or not math.isfinite(limit) or limit < 0):
            raise CliError("BUDGET_INVALID", f"{key} limit 必須是非負數")
        if unit != BUDGET_UNITS[key]:
            raise CliError("BUDGET_INVALID", f"{key} unit 必須是 {BUDGET_UNITS[key]}")
        return limit, unit

    def configure(self, limits: dict) -> dict:
        if not isinstance(limits, dict):
            raise CliError("BUDGET_INVALID", "limits 必須是 object")
        unknown = sorted(set(limits) - set(BUDGET_KEYS))
        if unknown:
            raise CliError(
                "BAD_BUDGET_KEY",
                f"未知 budget key：{','.join(unknown)}；允許：{','.join(BUDGET_KEYS)}", 2)
        existing = self.load()
        base = copy.deepcopy(existing) if existing else {
            "schema_version": SCHEMA_VERSION,
            "kind": "BudgetLedger",
            "created_at": utc_now(),
            "paid_effects_allowed": False,
            "budget_mode": "adaptive_soft_default",
            "categories": {
                key: {
                    "limit": DEFAULT_LIMITS[key],
                    "used": 0,
                    "unit": BUDGET_UNITS[key],
                    "state": "AVAILABLE",
                    "soft": True,
                }
                for key in BUDGET_KEYS
            },
        }
        for key in BUDGET_KEYS:
            if key not in limits:
                continue
            raw_spec = limits[key]
            limit, unit = self._normalize_one(key, raw_spec)
            old = base["categories"][key]
            if existing and limit > old["limit"]:
                raise CliError(
                    "BUDGET_EXPANSION",
                    f"不得擴張 {key} limit {old['limit']} → {limit}", 3)
            soft_limit = limit
            hard_limit = limit
            if isinstance(raw_spec, dict):
                soft_limit = raw_spec.get("soft_limit", limit)
                hard_limit = raw_spec.get("hard_limit", limit)
                for label, value in (("soft_limit", soft_limit),
                                     ("hard_limit", hard_limit)):
                    if (isinstance(value, bool) or not isinstance(
                            value, (int, float)) or not math.isfinite(value)
                            or value < 0):
                        raise CliError(
                            "BUDGET_INVALID",
                            f"{key} {label} 必須是非負數")
                if soft_limit > hard_limit:
                    raise CliError(
                        "BUDGET_INVALID",
                        f"{key} soft_limit 不得大於 hard_limit")
            used = old["used"]
            base["categories"][key] = {
                "limit": limit,
                "used": used,
                "unit": unit,
                "state": ("EXHAUSTED" if limit <= used else "AVAILABLE"),
                "soft": True,
                "soft_limit": soft_limit,
                "hard_limit": hard_limit,
            }
        base["paid_effects_allowed"] = False
        base["updated_at"] = utc_now()
        self.data = base
        write_json_atomic(self.path, base)
        return self.readback()

    def ensure(self) -> dict:
        if self.load() is None:
            return self.configure(DEFAULT_LIMITS)
        return self.readback()

    def approve_extension(self, category: str, approved_by: str,
                          scope_ref: str, ttl: str, *,
                          approval_provenance: str = "",
                          approval_ref: str = "",
                          approval_file: Path | None = None) -> dict:
        """Record a bounded JIT extension approval for a soft-limit pause."""
        if category not in BUDGET_KEYS:
            raise CliError("BUDGET_INVALID", f"未知 budget 類別：{category}")
        if not all(isinstance(x, str) and x.strip()
                   for x in (approved_by, scope_ref, ttl)):
            raise CliError("BUDGET_EXTENSION_INVALID",
                           "extension 需 approved_by/scope_ref/ttl")
        if approval_provenance != "OWNER_APPROVAL":
            raise CliError(
                "BUDGET_EXTENSION_INVALID",
                "extension 需 approval_provenance=OWNER_APPROVAL", 3)
        if not isinstance(approval_ref, str) or not approval_ref.strip():
            raise CliError(
                "BUDGET_EXTENSION_INVALID",
                "extension 需 approval_ref 指向 Owner 核准來源", 3)
        ref_hex = approval_ref.strip().lower()
        if not re.fullmatch(r"[0-9a-f]{64}", ref_hex):
            raise CliError(
                "BUDGET_EXTENSION_INVALID",
                "approval_ref 必須是核准來源檔案的 SHA-256", 3)
        if approval_file is None:
            raise CliError(
                "BUDGET_EXTENSION_INVALID",
                "extension 需 approval_file 供解析比對", 3)
        try:
            file_path = Path(approval_file)
            raw = file_path.read_bytes()
        except OSError as exc:
            raise CliError(
                "BUDGET_EXTENSION_INVALID",
                f"approval_file 無法讀取：{exc}", 3) from exc
        if len(raw) > 1024 * 1024:
            raise CliError(
                "BUDGET_EXTENSION_INVALID", "approval_file 超過 1 MiB", 3)
        if hashlib.sha256(raw).hexdigest() != ref_hex:
            raise CliError(
                "BUDGET_EXTENSION_INVALID",
                "approval_ref 與 approval_file SHA-256 不符", 3)
        try:
            approval_doc = json.loads(raw.decode("utf-8-sig"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise CliError(
                "BUDGET_EXTENSION_INVALID",
                f"approval_file JSON 無效：{exc}", 3) from exc
        if not isinstance(approval_doc, dict):
            raise CliError(
                "BUDGET_EXTENSION_INVALID", "approval_file 必須為 object", 3)
        if (approval_doc.get("approval_provenance") != "OWNER_APPROVAL"
                or approval_doc.get("decision") not in ("APPROVED", "APPROVE")
                or not str(approval_doc.get("approval_id") or "").strip()
                or approval_doc.get("category") != category
                or str(approval_doc.get("approved_by") or "").strip()
                != approved_by.strip()
                or str(approval_doc.get("scope_ref") or "").strip()
                != scope_ref.strip()
                or str(approval_doc.get("ttl") or "").strip() != ttl.strip()):
            raise CliError(
                "BUDGET_EXTENSION_INVALID",
                "approval_file 的 provenance/decision/id/category/approver/"
                "scope/ttl 與要求不符", 3)
        if approval_doc.get("expires_at") is not None:
            try:
                if _parse_utc_timestamp(
                        approval_doc.get("expires_at")) <= datetime.now(timezone.utc):
                    raise CliError(
                        "BUDGET_EXTENSION_INVALID",
                        "approval_file 已過期", 3)
            except (TypeError, ValueError) as exc:
                raise CliError(
                    "BUDGET_EXTENSION_INVALID",
                    "approval_file expires_at 無效", 3) from exc
        ttl_seconds = ttl_to_seconds(ttl)
        approved_at = datetime.now(timezone.utc)
        expires_at = approved_at + timedelta(seconds=ttl_seconds)
        self.ensure()
        assert self.data is not None
        self.data.setdefault("extension_approved", {})[category] = {
            "category": category,
            "approved_by": approved_by.strip(),
            "approval_provenance": "OWNER_APPROVAL",
            "approval_ref": ref_hex,
            "approval_id": str(approval_doc.get("approval_id")).strip(),
            "scope_ref": scope_ref.strip(), "ttl": ttl.strip(),
            "ttl_seconds": ttl_seconds,
            "at": approved_at.isoformat(),
            "expires_at": expires_at.isoformat(),
        }
        self.data["updated_at"] = utc_now()
        write_json_atomic(self.path, self.data)
        return self.readback()

    def charge(self, category: str, amount: float, reason: str = "",
               scope_ref: str = "") -> dict:
        if category not in BUDGET_KEYS:
            raise CliError("BUDGET_INVALID", f"未知 budget 類別：{category}")
        if (isinstance(amount, bool) or not isinstance(amount, (int, float))
                or not math.isfinite(amount) or amount < 0):
            raise CliError("BUDGET_INVALID", "charge amount 必須是非負數")
        self.ensure()
        data = self.data
        assert data is not None
        if category == "cost" and amount > 0:
            raise CliError(
                "PAID_EFFECT_NOT_AUTHORIZED",
                "未批准付費新增效果；拒絕 cost charge", 3,
                {"ledger": self.readback()})
        cat = data["categories"][category]
        new_used = cat["used"] + amount
        at_dt = datetime.now(timezone.utc)
        at = at_dt.isoformat()
        hard_limit = cat.get("hard_limit", cat["limit"])
        soft_limit = cat.get("soft_limit", hard_limit)
        if new_used > hard_limit:
            cat["state"] = "EXHAUSTED"
            data["last_refusal"] = {
                "at": at, "category": category, "amount": amount,
                "reason": reason, "code": "BUDGET_EXHAUSTED",
            }
            data["updated_at"] = at
            write_json_atomic(self.path, data)
            raise CliError(
                "BUDGET_EXHAUSTED",
                f"{category} 逾硬上限：{cat['used']}+{amount} > {hard_limit}", 3,
                {"ledger": self.readback()})
        extension = data.get("extension_approved", {}).get(category)
        extension_errors: list[str] = []
        extension_ok = False
        if isinstance(extension, dict):
            if (extension.get("approval_provenance") != "OWNER_APPROVAL"
                    or not re.fullmatch(
                        r"[0-9a-f]{64}",
                        str(extension.get("approval_ref") or "").strip().lower())
                    or not str(extension.get("approval_id") or "").strip()):
                extension_errors.append("APPROVAL_PROVENANCE_INVALID")
            if extension.get("category") not in (None, category):
                extension_errors.append("EXTENSION_CATEGORY_MISMATCH")
            try:
                if _parse_utc_timestamp(extension.get("expires_at") or "") <= at_dt:
                    extension_errors.append("EXTENSION_EXPIRED")
            except (TypeError, ValueError):
                extension_errors.append("EXTENSION_EXPIRY_INVALID")
            if (not isinstance(scope_ref, str) or not scope_ref.strip()
                    or scope_ref.strip() != extension.get("scope_ref")):
                extension_errors.append("EXTENSION_SCOPE_MISMATCH")
            extension_ok = not extension_errors
        elif extension is not None:
            extension_errors.append("EXTENSION_INVALID")
        if new_used > soft_limit and not extension_ok:
            cat["state"] = "PAUSED_SOFT_LIMIT_REQUEST_EXTENSION"
            data["extension_request"] = {
                "at": at, "category": category, "amount": amount,
                "used": cat["used"], "soft_limit": soft_limit,
                "hard_limit": hard_limit, "reason": reason,
                "code": "BUDGET_SOFT_LIMIT_PAUSED",
                "requested_action": "REQUEST_JIT_EXTENSION_OR_DEGRADE",
                "extension_approval_valid": extension_ok,
                "extension_validation_errors": sorted(set(extension_errors)),
            }
            data["updated_at"] = at
            write_json_atomic(self.path, data)
            raise CliError(
                "BUDGET_SOFT_LIMIT_PAUSED",
                f"{category} 超軟閾值：{cat['used']}+{amount} > {soft_limit}；"
                "先暫停並請求擴額或降級", 3, {"ledger": self.readback()})
        cat["used"] = new_used
        cat["state"] = ("EXHAUSTED" if new_used > hard_limit
                        else "AVAILABLE")
        data["last_charge"] = {
            "at": at, "category": category, "amount": amount, "reason": reason,
            "scope_ref": scope_ref.strip() if isinstance(scope_ref, str) else "",
            "extension_used": bool(new_used > soft_limit and extension_ok),
        }
        data["updated_at"] = at
        write_json_atomic(self.path, data)
        return self.readback()

    def readback(self) -> dict:
        if self.data is not None:
            return copy.deepcopy(self.data)
        data = self.load()
        if data is not None:
            return copy.deepcopy(data)
        return {
            "schema_version": SCHEMA_VERSION,
            "kind": "BudgetLedger",
            "configured": False,
            "paid_effects_allowed": False,
            "categories": {},
        }


def split_query_terms(question: str) -> list[str]:
    terms: set[str] = set()
    for token in re.findall(r"[A-Za-z0-9][A-Za-z0-9._:-]{2,}", question):
        terms.add(token.lower())
    for chunk in re.findall(r"[\u3400-\u9fff]{2,}", question):
        terms.add(chunk.lower())
        for n in (2, 3, 4, 5):
            if len(chunk) < n:
                continue
            for i in range(0, len(chunk) - n + 1):
                terms.add(chunk[i:i + n].lower())
    return sorted(terms, key=lambda x: (-len(x), x))
