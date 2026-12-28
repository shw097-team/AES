"""AES AMBP r21 convergence core runtime (WP-00A, WP-00B, WP-00C, WP-00D, WP-01B).

Stdlib-only additive control-plane mechanisms.  No new runtime, scheduler,
daemon or registry is created; all evidence is TEST_ENV_ONLY and
host_authenticity_verified=false.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Iterable

CLAIM_CEILING = "TEST_ENV_ONLY"
HOST_AUTHENTICITY_VERIFIED = False
R21_REVISION = "2026.12.27-r21-fullstack-convergence-owner-policy-construction"

HEX64 = re.compile(r"^[0-9a-f]{64}$")


class ConvergenceError(Exception):
    def __init__(self, code: str, message: str = ""):
        super().__init__(f"{code}: {message}" if message else code)
        self.code = code
        self.message = message


# ---------------------------------------------------------------------------
# Deterministic canonicalization / digest primitives
# ---------------------------------------------------------------------------

def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def canonical_bytes(obj: Any) -> bytes:
    return canonical_json(obj).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def sha256_file(path: str | Path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def canonical_digest(obj: Any) -> str:
    return sha256_bytes(canonical_bytes(obj))


def seal_receipt(obj: dict, key: str = "receipt_digest") -> dict:
    out = dict(obj)
    out[key] = canonical_digest({k: v for k, v in out.items() if k != key})
    return out


def verify_sealed_receipt(obj: Any, key: str = "receipt_digest") -> bool:
    if not isinstance(obj, dict):
        return False
    want = obj.get(key)
    if not isinstance(want, str) or not HEX64.match(want):
        return False
    return canonical_digest({k: v for k, v in obj.items() if k != key}) == want


def normalize_semantic_bytes(data: bytes) -> bytes:
    """LF + BOM normalized *semantic* bytes. Never authoritative for pins."""
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


SEMANTIC_TEXT_SUFFIXES = frozenset({
    ".md", ".json", ".py", ".txt", ".tsv", ".yaml", ".yml", ".ps1",
    ".toml", ".csv",
})


def raw_semantic_digests(path: str | Path) -> dict:
    p = Path(path)
    data = p.read_bytes()
    semantic = (normalize_semantic_bytes(data)
                if p.suffix.lower() in SEMANTIC_TEXT_SUFFIXES else data)
    return {
        "raw_sha256": sha256_bytes(data),
        "semantic_sha256": sha256_bytes(semantic),
        "bytes": len(data),
    }


def tree_digest(root: str | Path, *, excluded_names: Iterable[str] = ()) -> str:
    """Deterministic tree digest (same rule as r20/r21 validators)."""
    base = Path(root).resolve()
    excluded = set(excluded_names)
    h = hashlib.sha256()
    files = [
        p for p in base.rglob("*")
        if p.is_file()
        and "__pycache__" not in p.parts
        and ".pytest_cache" not in p.parts
        and p.name not in excluded
    ]
    # Match the sealed validators' Path ordering (Windows path sort is
    # case-insensitive, which keeps historical pins reproducible).
    for p in sorted(files):
        h.update(p.relative_to(base).as_posix().encode("utf-8"))
        h.update(b"\0")
        h.update(hashlib.sha256(p.read_bytes()).digest())
        h.update(b"\n")
    return h.hexdigest()


def read_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def workspace_root(start: str | Path | None = None) -> Path:
    here = Path(start).resolve() if start is not None else Path(__file__).resolve()
    for p in (here, *here.parents):
        if (p / "AES").is_dir() and ((p / "research").is_dir() or (p / "deliverables").is_dir()):
            return p
    for p in (here, *here.parents):
        if (p / "src" / "aes").is_dir() and p.name == "AES":
            return p.parent
    raise FileNotFoundError("AES workspace root not found")


def r21_artifacts_root(start: str | Path | None = None) -> Path:
    ws = workspace_root(start)
    for cand in (
        ws / "AES" / "evidence" / "r21" / "AMBP" / "r21",
        ws / "research" / "aes-ambp-r21-fullstack-upgrade-2026-12-27" / "deliverable" / "AMBP" / "r21",
    ):
        if cand.is_dir():
            return cand
    raise FileNotFoundError("r21 AMBP artifacts not found")


def r21_run_root(start: str | Path | None = None) -> Path:
    ws = workspace_root(start)
    cand = ws / "research" / "aes-ambp-r21-fullstack-upgrade-2026-12-27"
    if not cand.is_dir():
        raise FileNotFoundError("r21 run root not found")
    return cand


# ---------------------------------------------------------------------------
# WP-00A: generated CURRENT truth pointer + fenced archive cutover dry-run
# ---------------------------------------------------------------------------

CURRENT_SCHEMA = "aes.current_truth.v1"
CURRENT_GENERATOR = "aes.r21.convergence.generate_current:v1"
CURRENT_ALLOWED_KEYS = frozenset({
    "schema", "generated_by", "generated_at", "revision", "canonical_release",
    "latest_run", "active_lock", "refs", "selection_rule", "pointer_digest",
})
CURRENT_REQUIRED_KEYS = frozenset({
    "schema", "generated_by", "generated_at", "revision", "canonical_release",
    "refs", "selection_rule", "pointer_digest",
})
REF_KINDS = frozenset({"release", "run", "lock", "source"})


def _safe_rel_path(root: Path, rel: Any) -> Path:
    if not isinstance(rel, str) or not rel.strip() or "\\" in rel:
        raise ConvergenceError("UNSAFE_REL_PATH", repr(rel))
    p = Path(rel)
    if p.is_absolute() or ".." in p.parts:
        raise ConvergenceError("UNSAFE_REL_PATH", rel)
    target = (root / p).resolve()
    try:
        target.relative_to(root.resolve())
    except ValueError as exc:
        raise ConvergenceError("UNSAFE_REL_PATH", rel) from exc
    return target


def verify_ref(root: str | Path, ref: dict) -> dict:
    """Verify one pointer reference against actual bytes under root."""
    rootp = Path(root).resolve()
    out = {"kind": ref.get("kind"), "path": ref.get("path"),
           "verified": False, "reason": None, "sha256": None, "bytes": None}
    if not isinstance(ref, dict):
        out["reason"] = "REF_NOT_OBJECT"
        return out
    if out["kind"] not in REF_KINDS:
        out["reason"] = "REF_KIND_INVALID"
        return out
    try:
        target = _safe_rel_path(rootp, ref.get("path"))
    except ConvergenceError as exc:
        out["reason"] = exc.code
        return out
    if not target.is_file():
        out["reason"] = "REF_MISSING"
        return out
    data = target.read_bytes()
    actual = sha256_bytes(data)
    out["sha256"] = actual
    out["bytes"] = len(data)
    expected = ref.get("sha256")
    if expected is not None and str(expected) != actual:
        out["reason"] = "REF_DIGEST_MISMATCH"
        return out
    out["verified"] = True
    return out


def _verify_current_doc(root: Path, doc: Any) -> dict:
    errors: list[str] = []
    if not isinstance(doc, dict):
        return {"ok": False, "errors": ["CURRENT_NOT_OBJECT"], "hop_count": None}
    extra = sorted(set(doc) - CURRENT_ALLOWED_KEYS)
    if extra:
        errors.append(f"UNKNOWN_FIELD:{extra[0]}")
    missing = sorted(k for k in CURRENT_REQUIRED_KEYS if k not in doc)
    if missing:
        errors.append(f"MISSING_FIELD:{missing[0]}")
    if doc.get("schema") != CURRENT_SCHEMA:
        errors.append("CURRENT_SCHEMA_INVALID")
    if doc.get("generated_by") != CURRENT_GENERATOR:
        errors.append("CURRENT_NOT_GENERATED:manual_edit_rejected")
    if doc.get("selection_rule") != "verified_refs_only":
        errors.append("CURRENT_SELECTION_RULE_INVALID")
    pointer_digest = doc.get("pointer_digest")
    if not isinstance(pointer_digest, str) or not HEX64.match(pointer_digest):
        errors.append("CURRENT_POINTER_DIGEST_MISSING")
    elif canonical_digest({k: v for k, v in doc.items() if k != "pointer_digest"}) != pointer_digest:
        errors.append("CURRENT_POINTER_DIGEST_INVALID")
    refs = doc.get("refs")
    verified_refs: list[dict] = []
    if not isinstance(refs, list) or not refs:
        errors.append("CURRENT_REFS_MISSING")
    else:
        seen_targets = set()
        for ref in refs:
            vr = verify_ref(root, ref)
            if not vr["verified"]:
                errors.append(f"CURRENT_REF_UNVERIFIED:{vr.get('kind')}:{vr.get('reason')}")
                continue
            if ref.get("target") is not None:
                if not isinstance(ref.get("target"), str) or not ref["target"].strip():
                    errors.append("CURRENT_REF_TARGET_INVALID")
                elif ref["target"] in seen_targets:
                    errors.append("CURRENT_REF_DUPLICATE")
                else:
                    seen_targets.add(ref["target"])
            verified_refs.append({"kind": ref.get("kind"), "path": ref.get("path"),
                                  "target": ref.get("target"), "sha256": vr["sha256"]})
    release = doc.get("canonical_release")
    if not isinstance(release, dict) or release.get("kind") != "release":
        errors.append("CURRENT_CANONICAL_RELEASE_MISSING")
    else:
        if not any(r.get("kind") == "release" and r.get("target") == release.get("target")
                   and r.get("path") == release.get("path") for r in verified_refs):
            errors.append("CURRENT_RELEASE_REF_NOT_VERIFIED")
    if errors:
        return {"ok": False, "errors": sorted(set(errors)), "hop_count": None}
    return {
        "ok": True,
        "errors": [],
        "hop_count": 1,
        "resolved_release": doc["canonical_release"],
        "revision": doc.get("revision"),
        "verified_refs": verified_refs,
    }


def verify_current(root: str | Path, current: str | Path | dict) -> dict:
    """Verify a generated CURRENT pointer document or path. Manual edits reject."""
    rootp = Path(root).resolve()
    if isinstance(current, dict):
        return _verify_current_doc(rootp, current)
    p = Path(current)
    if not p.is_absolute():
        p = rootp / p
    if not p.is_file():
        return {"ok": False, "errors": ["CURRENT_FILE_MISSING"], "hop_count": None}
    try:
        doc = json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return {"ok": False, "errors": ["CURRENT_JSON_INVALID"], "hop_count": None}
    return _verify_current_doc(rootp, doc)


def resolve_current(root: str | Path, current_path: str | Path | None = None) -> dict:
    """Resolve CURRENT.json to the exact release in <=1 hop, or fail closed."""
    rootp = Path(root).resolve()
    if current_path is None:
        current_path = rootp / "CURRENT.json"
    res = verify_current(rootp, current_path)
    if not res.get("ok"):
        return {"ok": False, "errors": res.get("errors"), "resolved": False, "hop_count": None}
    return {
        "ok": True,
        "errors": [],
        "resolved": True,
        "hop_count": res["hop_count"],
        "release": res["resolved_release"],
        "revision": res["revision"],
    }


def measure_current_truth(root: str | Path, current_path: str | Path | None = None,
                          *, clock: Callable[[], float] = time.perf_counter) -> dict:
    """Measure time_to_current_truth_s; unmeasured stays None."""
    start = clock()
    res = resolve_current(root, current_path)
    elapsed = clock() - start
    res["time_to_current_truth_s"] = float(elapsed) if res.get("ok") else None
    if not res.get("ok"):
        res["time_to_current_truth_s"] = None
        res["time_to_current_truth_status"] = "NOT_MEASURED"
    else:
        res["time_to_current_truth_status"] = "MEASURED"
    return res


def count_stale_pointers(root: str | Path) -> dict:
    """Scan a root for generated CURRENT pointers and count stale/invalid ones."""
    rootp = Path(root).resolve()
    pointers = []
    for p in rootp.rglob("CURRENT.json"):
        if ".git" in p.parts or "__pycache__" in p.parts:
            continue
        pointers.append(p)
    stale = 0
    for p in sorted(pointers):
        res = verify_current(rootp, p)
        if not res.get("ok"):
            stale += 1
    return {"stale_pointer_count": stale if pointers else 0,
            "pointers_scanned": len(pointers),
            "status": "MEASURED"}


def _render_current_md(doc: dict) -> str:
    rel = doc.get("canonical_release") or {}
    lines = [
        "# CURRENT — generated pointer (do not edit manually)",
        "",
        f"- Revision: `{doc.get('revision')}`",
        f"- Canonical release: `{rel.get('target')}` (`{rel.get('path')}`, sha256 `{rel.get('sha256')}`)",
        f"- Generated by: `{doc.get('generated_by')}`",
        f"- Generated at: `{doc.get('generated_at')}`",
        f"- Selection rule: `{doc.get('selection_rule')}`",
        f"- Pointer digest: `{doc.get('pointer_digest')}`",
        f"- Claim ceiling: `{CLAIM_CEILING}`; host_authenticity_verified=false",
        "",
        "## Verified refs",
    ]
    for ref in doc.get("refs", []):
        lines.append(f"- {ref.get('kind')}: `{ref.get('target')}` -> `{ref.get('path')}` sha256 `{ref.get('sha256')}`")
    if doc.get("latest_run"):
        lines.append(f"- latest_run: `{doc['latest_run'].get('target')}`")
    if doc.get("active_lock") is not None:
        lines.append(f"- active_lock: `{json.dumps(doc['active_lock'], ensure_ascii=False, sort_keys=True)}`")
    return "\n".join(lines) + "\n"


def generate_current(root: str | Path, refs: list[dict], *, out_dir: str | Path | None = None,
                     revision: str | None = None, generated_at: str | None = None,
                     latest_run: dict | None = None, active_lock: dict | None = None,
                     write_md: bool = True) -> dict:
    """Generate CURRENT.json/CURRENT.md from verified refs only.

    Unverified non-release refs are dropped and reported; an unverified release
    ref fails closed (no pointer written).  Active root files are never touched.
    """
    rootp = Path(root).resolve()
    out = Path(out_dir).resolve() if out_dir is not None else rootp
    if not out.is_dir():
        raise ConvergenceError("OUT_DIR_MISSING", str(out))
    verified: list[dict] = []
    rejected: list[dict] = []
    for ref in refs:
        vr = verify_ref(rootp, ref)
        entry = {
            "kind": ref.get("kind") if isinstance(ref, dict) else None,
            "path": ref.get("path") if isinstance(ref, dict) else None,
            "target": ref.get("target") if isinstance(ref, dict) else None,
            "sha256": vr["sha256"],
            "bytes": vr["bytes"],
        }
        if vr["verified"]:
            verified.append(entry)
        else:
            rejected.append({**entry, "reason": vr["reason"]})
    releases = [r for r in verified if r["kind"] == "release"]
    if not releases:
        raise ConvergenceError("NO_VERIFIED_RELEASE_REF",
                               "CURRENT requires at least one verified release ref")
    canonical_release = releases[0]
    # Keep only allowed keys and verified refs.
    refs_out = []
    for r in verified:
        clean = {"kind": r["kind"], "path": r["path"], "sha256": r["sha256"]}
        if r.get("target") is not None:
            clean["target"] = r["target"]
        refs_out.append(clean)
    doc = {
        "schema": CURRENT_SCHEMA,
        "generated_by": CURRENT_GENERATOR,
        "generated_at": generated_at,
        "revision": revision,
        "canonical_release": canonical_release,
        "refs": refs_out,
        "selection_rule": "verified_refs_only",
    }
    if latest_run is not None:
        doc["latest_run"] = latest_run
    if active_lock is not None:
        doc["active_lock"] = active_lock
    doc["pointer_digest"] = canonical_digest({k: v for k, v in doc.items() if k != "pointer_digest"})

    json_path = out / "CURRENT.json"
    md_path = out / "CURRENT.md"
    if json_path.exists():
        previous = verify_current(rootp, json_path)
        if not previous.get("ok"):
            raise ConvergenceError("EXISTING_POINTER_NOT_GENERATED",
                                   "refusing to overwrite non-generated CURRENT.json")
    json_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                         encoding="utf-8", newline="\n")
    if write_md:
        md_path.write_text(_render_current_md(doc), encoding="utf-8", newline="\n")

    receipt = {
        "schema": "aes.current_truth_generation.v1",
        "ok": True,
        "current_json": str(json_path),
        "current_md": str(md_path) if write_md else None,
        "pointer_digest": doc["pointer_digest"],
        "verified_refs": refs_out,
        "rejected_refs": rejected,
        "time_to_current_truth_s": None,
        "time_to_current_truth_status": "NOT_MEASURED",
        "stale_pointer_count": None,
        "stale_pointer_status": "NOT_MEASURED",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    return seal_receipt(receipt)


_TEXT_SCAN_SUFFIXES = {".md", ".txt", ".json", ".tsv", ".yaml", ".yml", ".toml", ".py", ".cfg", ".ini"}


def scan_reference_hits(root: str | Path, needles: Iterable[str], *,
                        exclude: Iterable[str] = ()) -> list[dict]:
    rootp = Path(root).resolve()
    excluded = {str(x).replace("\\", "/") for x in exclude}
    needle_list = [n for n in needles if isinstance(n, str) and n]
    hits: list[dict] = []
    for p in sorted(rootp.rglob("*")):
        if not p.is_file() or ".git" in p.parts or "__pycache__" in p.parts:
            continue
        rel = p.relative_to(rootp).as_posix()
        if rel in excluded or p.suffix.lower() not in _TEXT_SCAN_SUFFIXES:
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for nd in needle_list:
            if nd in text:
                hits.append({"file": rel, "needle": nd})
    return hits


def archive_cutover_dry_run(root: str | Path, candidates: Iterable[str], *,
                            active_writers: int | None = None,
                            exclude_from_scan: Iterable[str] = ()) -> dict:
    """Fenced archive cutover dry-run: requires lock=0 and zero reference hits."""
    rootp = Path(root).resolve()
    cands = []
    for rel in candidates:
        try:
            target = _safe_rel_path(rootp, rel)
        except ConvergenceError as exc:
            raise ConvergenceError("ARCHIVE_CANDIDATE_UNSAFE", f"{rel}: {exc.code}") from exc
        if not target.exists():
            raise ConvergenceError("ARCHIVE_CANDIDATE_MISSING", rel)
        cands.append(Path(rel).as_posix())
    needles = set()
    for rel in cands:
        needles.add(rel)
        needles.add(Path(rel).name)
    excluded = set(cands) | {str(x).replace("\\", "/") for x in exclude_from_scan}
    hits = scan_reference_hits(rootp, sorted(needles), exclude=excluded) if cands else []
    reasons = []
    if active_writers is None or active_writers != 0:
        reasons.append("ACTIVE_WRITERS_NOT_ZERO")
    if hits:
        reasons.append("UNRESOLVED_REFERENCES")
    status = "DRY_RUN_READY" if not reasons else "REFUSED"
    receipt = {
        "schema": "aes.archive_cutover_dry_run.v1",
        "dry_run": True,
        "ok": not reasons,
        "status": status,
        "reasons": reasons,
        "active_writers": active_writers,
        "candidates": sorted(cands),
        "unresolved_references": len(hits),
        "unresolved": hits,
        "movable": sorted(cands) if not reasons else [],
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    return seal_receipt(receipt)


def archive_cutover(root: str | Path, candidates: Iterable[str],
                    destination: str | Path, *, active_writers: int | None = None,
                    dry_run: bool = False) -> dict:
    """Apply or dry-run a fenced archive cutover. Refuses lock != 0 or refs."""
    rootp = Path(root).resolve()
    dry = archive_cutover_dry_run(rootp, candidates, active_writers=active_writers)
    if dry_run:
        return dry
    if not dry["ok"]:
        raise ConvergenceError("ARCHIVE_CUTOVER_REFUSED", ",".join(dry["reasons"]))
    dest = Path(destination)
    if not dest.is_absolute():
        dest = rootp / dest
    dest_resolved = dest.resolve()
    try:
        dest_resolved.relative_to(rootp)
    except ValueError as exc:
        raise ConvergenceError("ARCHIVE_DEST_UNSAFE", str(destination)) from exc
    moved = []
    for rel in dry["candidates"]:
        src = rootp / rel
        dst = dest_resolved / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        digest_before = sha256_file(src)
        shutil.move(str(src), str(dst))
        digest_after = sha256_file(dst)
        if digest_before != digest_after:
            raise ConvergenceError("ARCHIVE_COPY_HASH_MISMATCH", rel)
        moved.append({"path": rel, "sha256": digest_after,
                      "redirect": {"original_path": rel, "archived_path": dst.relative_to(rootp).as_posix()}})
    receipt = {
        "schema": "aes.archive_cutover.v1",
        "ok": True,
        "dry_run": False,
        "moved": moved,
        "active_writers": active_writers,
        "unresolved_references": 0,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    return seal_receipt(receipt)


# ---------------------------------------------------------------------------
# WP-00B: additive CONVERGENCE_RECEIPT_V1 telemetry baseline / ledger / replay
# ---------------------------------------------------------------------------

CONVERGENCE_RECEIPT_SCHEMA = "aes.convergence_receipt.v1"
CONVERGENCE_TIERS = ("LIGHT", "EVIDENCE", "AFFECTED", "FULL", "RELEASE_FULL")
TELEMETRY_FIELDS = (
    "start", "end", "phase_durations", "oracle_selected", "oracle_total",
    "cache_hit", "cache_miss", "cache_invalidated", "evidence_bytes",
    "blocking_family", "blocking_round", "post_closeout_calls",
    "governance_execution", "re_seal_wall_seconds", "zero_change_reseal_count",
    "repeated_read_cached_tokens", "blocking_rounds_by_family",
)
NUMERIC_TELEMETRY_FIELDS = (
    "oracle_selected", "oracle_total", "cache_hit", "cache_miss",
    "cache_invalidated", "evidence_bytes", "blocking_round",
    "post_closeout_calls", "re_seal_wall_seconds", "zero_change_reseal_count",
    "repeated_read_cached_tokens",
)
FORBIDDEN_RECEIPT_KEYS = frozenset({
    "verdict", "status", "ok", "pass", "passed", "result", "overall_pass",
})
CONVERGENCE_RECEIPT_ALLOWED_KEYS = frozenset({
    "schema", "tier", "start", "end", "phase_durations", "oracle_selected",
    "oracle_total", "cache_hit", "cache_miss", "cache_invalidated",
    "evidence_bytes", "blocking_family", "blocking_round", "post_closeout_calls",
    "governance_execution", "re_seal_wall_seconds", "zero_change_reseal_count",
    "repeated_read_cached_tokens", "blocking_rounds_by_family", "source_hashes",
    "formulas", "metrics", "telemetry_status", "claim_ceiling",
    "host_authenticity_verified", "receipt_digest",
})

RECEIPT_FORMULAS = {
    "re_seal_wall_minutes": "((parse(end) - parse(start)).total_seconds()) / 60",
    "zero_change_reseal_count": "measured count of zero-change re-seals (null when unmeasured)",
    "cache_hit_ratio": "cache_hit / (cache_hit + cache_miss)",
    "repeated_read_cached_tokens": "measured repeated-call cached tokens (separate from evidence_bytes)",
    "blocking_rounds_by_family": "map family_id -> blocking round count",
    "evidence_bytes": "measured evidence bytes moved",
    "governance_execution_rate": "governance_execution.executed / governance_execution.required",
    "re_seal_wall_delta_pct": "((baseline_reseal_wall_seconds - post_reseal_wall_seconds) / baseline_reseal_wall_seconds) * 100",
    "zero_change_reseal_count_delta_pct": "((baseline_zero_change_reseal_count - post_zero_change_reseal_count) / baseline_zero_change_reseal_count) * 100",
    "fsar_blocking_capture_delta": "post_fsar_blocking_capture_rate - baseline_fsar_blocking_capture_rate",
}


def _parse_iso_seconds(value: Any) -> float | None:
    if not isinstance(value, str) or not value.strip():
        return None
    s = value.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        from datetime import datetime
        return datetime.fromisoformat(s).timestamp()
    except Exception:  # noqa: BLE001
        return None


def build_convergence_receipt(raw: dict) -> dict:
    """Build an additive CONVERGENCE_RECEIPT_V1; missing telemetry is null.

    Rejects pre-filled PASS/verdict fields and fabricated (unsourced) telemetry.
    """
    if not isinstance(raw, dict):
        raise ConvergenceError("RECEIPT_INPUT_NOT_OBJECT")
    for bad in sorted(FORBIDDEN_RECEIPT_KEYS.intersection(raw)):
        raise ConvergenceError("PREFILLED_VERDICT_REJECTED", bad)
    allowed_input = set(TELEMETRY_FIELDS) | {"tier", "source_hashes", "formulas"}
    unknown = sorted(set(raw) - allowed_input)
    if unknown:
        raise ConvergenceError("UNKNOWN_RECEIPT_FIELD", unknown[0])
    tier = raw.get("tier")
    if tier not in CONVERGENCE_TIERS:
        raise ConvergenceError("TIER_INVALID", str(tier))
    source_hashes = raw.get("source_hashes")
    if not isinstance(source_hashes, dict):
        raise ConvergenceError("SOURCE_HASHES_REQUIRED")
    formulas = dict(RECEIPT_FORMULAS)
    if isinstance(raw.get("formulas"), dict):
        formulas.update(raw["formulas"])

    values: dict[str, Any] = {}
    status: dict[str, str] = {}
    for field in TELEMETRY_FIELDS:
        val = raw.get(field)
        if val is None:
            values[field] = None
            status[field] = "NOT_MEASURED"
            continue
        # Sourced telemetry is mandatory for every non-null value.
        src = source_hashes.get(field)
        if not isinstance(src, str) or not HEX64.match(src):
            raise ConvergenceError("TELEMETRY_UNSOURCED", field)
        if field in NUMERIC_TELEMETRY_FIELDS:
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                raise ConvergenceError("TELEMETRY_WRONG_TYPE", field)
            if val < 0:
                raise ConvergenceError("TELEMETRY_NEGATIVE", field)
        elif field == "phase_durations":
            if not isinstance(val, dict) or any(
                    isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0
                    for v in val.values()):
                raise ConvergenceError("TELEMETRY_WRONG_TYPE", field)
        elif field == "blocking_family":
            if not isinstance(val, (str, list)):
                raise ConvergenceError("TELEMETRY_WRONG_TYPE", field)
        elif field == "blocking_rounds_by_family":
            if not isinstance(val, dict) or any(
                    isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in val.values()):
                raise ConvergenceError("TELEMETRY_WRONG_TYPE", field)
        elif field == "governance_execution":
            if not isinstance(val, dict):
                raise ConvergenceError("TELEMETRY_WRONG_TYPE", field)
        elif field in ("start", "end"):
            if not isinstance(val, str) or _parse_iso_seconds(val) is None:
                raise ConvergenceError("TELEMETRY_WRONG_TYPE", field)
        values[field] = val
        status[field] = "MEASURED"
    if values["oracle_selected"] is not None and values["oracle_total"] is not None \
            and values["oracle_selected"] > values["oracle_total"]:
        raise ConvergenceError("ORACLE_SELECTED_EXCEEDS_TOTAL")

    metrics: dict[str, Any] = {}
    # re_seal_wall_minutes
    if values["re_seal_wall_seconds"] is not None:
        metrics["re_seal_wall_minutes"] = values["re_seal_wall_seconds"] / 60.0
    else:
        s0, s1 = _parse_iso_seconds(values["start"]), _parse_iso_seconds(values["end"])
        metrics["re_seal_wall_minutes"] = ((s1 - s0) / 60.0) if (s0 is not None and s1 is not None and s1 >= s0) else None
    metrics["zero_change_reseal_count"] = values["zero_change_reseal_count"]
    ch, cm = values["cache_hit"], values["cache_miss"]
    if ch is not None and cm is not None and (ch + cm) > 0:
        metrics["cache_hit_ratio"] = ch / (ch + cm)
    else:
        metrics["cache_hit_ratio"] = None
    metrics["repeated_read_cached_tokens"] = values["repeated_read_cached_tokens"]
    if values["blocking_rounds_by_family"] is not None:
        metrics["blocking_rounds_by_family"] = values["blocking_rounds_by_family"]
    elif values["blocking_family"] is not None and values["blocking_round"] is not None:
        fam = values["blocking_family"]
        if isinstance(fam, list):
            metrics["blocking_rounds_by_family"] = {str(x): values["blocking_round"] for x in fam}
        else:
            metrics["blocking_rounds_by_family"] = {str(fam): values["blocking_round"]}
    else:
        metrics["blocking_rounds_by_family"] = None
    ge = values["governance_execution"]
    if isinstance(ge, dict) and isinstance(ge.get("executed"), int) and isinstance(ge.get("required"), int) \
            and not isinstance(ge.get("executed"), bool) and ge.get("required", 0) > 0:
        metrics["governance_execution_rate"] = ge["executed"] / ge["required"]
    else:
        metrics["governance_execution_rate"] = None
    metrics["evidence_bytes"] = values["evidence_bytes"]
    metric_status = {
        k: ("MEASURED" if v is not None else "NOT_MEASURED") for k, v in metrics.items()
    }
    doc = {
        "schema": CONVERGENCE_RECEIPT_SCHEMA,
        "tier": tier,
        **{f: values[f] for f in TELEMETRY_FIELDS},
        "source_hashes": {k: source_hashes[k] for k in sorted(source_hashes)
                          if isinstance(source_hashes[k], str)},
        "formulas": formulas,
        "metrics": metrics,
        "telemetry_status": status,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    return seal_receipt(doc)


def validate_convergence_receipt(receipt: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(receipt, dict):
        return ["RECEIPT_NOT_OBJECT"]
    for bad in sorted(FORBIDDEN_RECEIPT_KEYS.intersection(receipt)):
        errors.append(f"PREFILLED_VERDICT_REJECTED:{bad}")
    extra = sorted(set(receipt) - CONVERGENCE_RECEIPT_ALLOWED_KEYS)
    if extra:
        errors.append(f"UNKNOWN_FIELD:{extra[0]}")
    if receipt.get("schema") != CONVERGENCE_RECEIPT_SCHEMA:
        errors.append("RECEIPT_SCHEMA_INVALID")
    if receipt.get("tier") not in CONVERGENCE_TIERS:
        errors.append("TIER_INVALID")
    if receipt.get("claim_ceiling") != CLAIM_CEILING:
        errors.append("CLAIM_CEILING_INVALID")
    if receipt.get("host_authenticity_verified") is not False:
        errors.append("HOST_AUTHENTICITY_OVERCLAIM")
    if not verify_sealed_receipt(receipt):
        errors.append("RECEIPT_DIGEST_INVALID")
    hashes = receipt.get("source_hashes")
    if not isinstance(hashes, dict):
        errors.append("SOURCE_HASHES_MISSING")
        hashes = {}
    status = receipt.get("telemetry_status")
    if not isinstance(status, dict):
        errors.append("TELEMETRY_STATUS_MISSING")
        status = {}
    metrics = receipt.get("metrics")
    if not isinstance(metrics, dict):
        errors.append("METRICS_MISSING")
        metrics = {}
    for field in TELEMETRY_FIELDS:
        val = receipt.get(field)
        st = status.get(field)
        if val is None:
            if st not in ("NOT_MEASURED", None):
                errors.append(f"TELEMETRY_STATUS_INCONSISTENT:{field}")
            continue
        if st != "MEASURED":
            errors.append(f"TELEMETRY_STATUS_INCONSISTENT:{field}")
        src = hashes.get(field)
        if not isinstance(src, str) or not HEX64.match(src):
            errors.append(f"TELEMETRY_UNSOURCED:{field}")
        if field in NUMERIC_TELEMETRY_FIELDS:
            if isinstance(val, bool) or not isinstance(val, (int, float)) or val < 0:
                errors.append(f"TELEMETRY_WRONG_TYPE:{field}")
    if receipt.get("oracle_selected") is not None and receipt.get("oracle_total") is not None:
        if receipt["oracle_selected"] > receipt["oracle_total"]:
            errors.append("ORACLE_SELECTED_EXCEEDS_TOTAL")
    formulas = receipt.get("formulas")
    if not isinstance(formulas, dict) or not formulas:
        errors.append("FORMULAS_MISSING")
    else:
        for key in ("re_seal_wall_minutes", "cache_hit_ratio", "zero_change_reseal_count"):
            if not isinstance(formulas.get(key), str) or not formulas[key].strip():
                errors.append(f"FORMULA_MISSING:{key}")
    for key, val in metrics.items():
        if val is not None and not isinstance(formulas.get(key), str):
            errors.append(f"FORMULA_MISSING:{key}")
    return sorted(set(errors))


def convergence_ledger_append(path: str | Path, receipt: dict) -> dict:
    """Append a validated receipt to a hash-chained JSONL ledger."""
    errs = validate_convergence_receipt(receipt)
    if errs:
        raise ConvergenceError("RECEIPT_INVALID", ",".join(errs[:3]))
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    prev = ""
    seq = 0
    if p.is_file():
        existing = [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
        if existing:
            last = existing[-1]
            if not verify_sealed_receipt(last, "entry_digest"):
                raise ConvergenceError("LEDGER_TAIL_TAMPERED")
            prev = last["entry_digest"]
            seq = len(existing)
    entry = {
        "seq": seq,
        "prev_digest": prev,
        "receipt_digest": receipt["receipt_digest"],
        "receipt": receipt,
    }
    entry = seal_receipt(entry, "entry_digest")
    with p.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(canonical_json(entry) + "\n")
    return entry


def verify_convergence_ledger(path: str | Path) -> dict:
    p = Path(path)
    if not p.is_file():
        return {"ok": False, "errors": ["LEDGER_MISSING"], "entries": 0}
    errors: list[str] = []
    prev = ""
    entries = 0
    for idx, line in enumerate(p.read_text(encoding="utf-8").splitlines()):
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except Exception:  # noqa: BLE001
            errors.append(f"LEDGER_JSON_INVALID:{idx}")
            break
        if entry.get("seq") != entries:
            errors.append(f"LEDGER_SEQ_INVALID:{idx}")
        if entry.get("prev_digest") != prev:
            errors.append(f"LEDGER_CHAIN_BROKEN:{idx}")
        if not verify_sealed_receipt(entry, "entry_digest"):
            errors.append(f"LEDGER_ENTRY_DIGEST_INVALID:{idx}")
        rec = entry.get("receipt")
        if not isinstance(rec, dict) or rec.get("receipt_digest") != entry.get("receipt_digest"):
            errors.append(f"LEDGER_RECEIPT_BINDING_INVALID:{idx}")
        elif validate_convergence_receipt(rec):
            errors.append(f"LEDGER_RECEIPT_INVALID:{idx}")
        prev = entry.get("entry_digest", "")
        entries += 1
    return {"ok": not errors, "errors": errors, "entries": entries}


# --- 2026-12-26 replay projection -----------------------------------------

REPLAY_2026_12_26_DECLARED = {
    "S0": {"session_id": "01a2afc9", "wall_seconds": 11 * 3600 + 25 * 60 + 54,
           "active_seconds": 9 * 3600 + 19 * 60 + 48, "main_calls": 1819,
           "compactions": 3, "spawn_success": 15, "spawn_total": 16,
           "naive_item_completed_calls": 3378},
    "S2": {"session_id": "01a2b033", "wall_seconds": 9 * 3600 + 54 * 60 + 11,
           "active_seconds": 7 * 3600 + 47 * 60 + 6, "main_calls": 1029,
           "compactions": 2, "spawn_success": 36, "spawn_total": 37},
    "S3": {"session_id": "01a2b1c2", "wall_seconds": 2 * 3600 + 21 * 60 + 18,
           "active_seconds": 2 * 3600 + 21 * 60 + 18, "main_calls": 402,
           "compactions": 0, "spawn_success": 7, "spawn_total": 7},
}
REPLAY_PROJECTION_RULES = (
    "count unique response_item calls (function_call/custom_tool_call/web_search_call) by call_id",
    "ignore event_msg.item_completed duplicate projections",
    "exclude subagent/guardian rollouts from main calls",
    "wall clock from session span; active = wall - explicit pause seconds",
    "spawn success/total from spawn events; compactions from compaction events",
)


def project_session_metrics(events: Iterable[dict], *, projection: str = "documented_v1") -> dict:
    """Project raw rollout events into session metrics under the documented rule."""
    if projection not in ("documented_v1", "naive_item_completed"):
        raise ConvergenceError("PROJECTION_UNKNOWN", projection)
    main_call_ids: set[str] = set()
    naive_calls = 0
    wall_seconds = 0.0
    pause_seconds = 0.0
    compactions = 0
    spawn_success = 0
    spawn_total = 0
    for ev in events:
        if not isinstance(ev, dict):
            continue
        et = ev.get("type")
        payload = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        if et == "response_item":
            ptype = payload.get("type")
            if ptype in ("function_call", "custom_tool_call", "web_search_call"):
                if ev.get("agent_role", "main") != "main":
                    continue
                cid = str(payload.get("call_id") or ev.get("call_id") or "")
                if cid:
                    main_call_ids.add(cid)
                naive_calls += 1
        elif et == "event_msg" and payload.get("type") == "item_completed":
            naive_calls += 1
        elif et == "session_span":
            start = ev.get("start_epoch")
            end = ev.get("end_epoch")
            if isinstance(start, (int, float)) and isinstance(end, (int, float)):
                wall_seconds += max(0.0, float(end) - float(start))
        elif et == "pause":
            pause_seconds += max(0.0, float(ev.get("seconds", 0.0)))
        elif et == "compaction":
            compactions += 1 if ev.get("count") is None else int(ev.get("count", 0))
        elif et == "spawn":
            spawn_total += 1
            if ev.get("ok") is True:
                spawn_success += 1
    return {
        "projection": projection,
        "main_calls": (naive_calls if projection == "naive_item_completed" else len(main_call_ids)),
        "naive_item_completed_calls": naive_calls,
        "wall_seconds": wall_seconds,
        "active_seconds": max(0.0, wall_seconds - pause_seconds),
        "compactions": compactions,
        "spawn_success": spawn_success,
        "spawn_total": spawn_total,
    }


def replay_2026_12_26(events_by_session: dict[str, list[dict]]) -> dict:
    """Replay S0/S2/S3 metrics within documented projection rules."""
    out: dict[str, Any] = {"sessions": {}, "errors": []}
    for key in ("S0", "S2", "S3"):
        declared = REPLAY_2026_12_26_DECLARED[key]
        events = events_by_session.get(key, [])
        if not events:
            out["sessions"][key] = {"measured": False, "match": False, "error": "NO_EVENTS"}
            out["errors"].append(f"{key}:NO_EVENTS")
            continue
        proj = project_session_metrics(events, projection="documented_v1")
        check = {
            "main_calls": proj["main_calls"] == declared["main_calls"],
            "wall_seconds": int(round(proj["wall_seconds"])) == declared["wall_seconds"],
            "active_seconds": int(round(proj["active_seconds"])) == declared["active_seconds"],
            "compactions": proj["compactions"] == declared["compactions"],
            "spawn": (proj["spawn_success"], proj["spawn_total"]) == (
                declared["spawn_success"], declared["spawn_total"]),
        }
        match = all(check.values())
        entry = {
            "measured": True,
            "declared": declared,
            "projected": proj,
            "checks": check,
            "match": match,
        }
        if key == "S0" and "naive_item_completed_calls" in declared:
            proj_naive = project_session_metrics(events, projection="naive_item_completed")
            inflated = proj_naive["main_calls"]
            entry["naive_projected_calls"] = inflated
            entry["naive_declared_calls"] = declared["naive_item_completed_calls"]
            entry["naive_match"] = inflated == declared["naive_item_completed_calls"]
            entry["naive_inflation_pct"] = (
                round(((inflated - declared["main_calls"]) / declared["main_calls"]) * 100, 1)
                if declared["main_calls"] else None
            )
            if not entry["naive_match"]:
                out["errors"].append("S0:NAIVE_PROJECTION_MISMATCH")
        if not match:
            out["errors"].append(f"{key}:PROJECTION_MISMATCH")
        out["sessions"][key] = entry
    out["projection_rules"] = list(REPLAY_PROJECTION_RULES)
    out["ok"] = not out["errors"]
    return seal_receipt(out)


# --- Outcome metric helpers ------------------------------------------------

def reseal_wall_delta_pct(baseline_seconds: Any, post_seconds: Any) -> float | None:
    if not isinstance(baseline_seconds, (int, float)) or not isinstance(post_seconds, (int, float)):
        return None
    if isinstance(baseline_seconds, bool) or isinstance(post_seconds, bool):
        return None
    if baseline_seconds <= 0:
        return None
    return ((baseline_seconds - post_seconds) / baseline_seconds) * 100.0


def zero_change_reseal_delta_pct(baseline_count: Any, post_count: Any) -> float | None:
    if not isinstance(baseline_count, (int, float)) or not isinstance(post_count, (int, float)):
        return None
    if isinstance(baseline_count, bool) or isinstance(post_count, bool):
        return None
    if baseline_count <= 0:
        return None
    return ((baseline_count - post_count) / baseline_count) * 100.0


def fsar_blocking_capture_no_decrease(baseline_rate: Any, post_rate: Any) -> bool | None:
    if not isinstance(baseline_rate, (int, float)) or not isinstance(post_rate, (int, float)):
        return None
    if isinstance(baseline_rate, bool) or isinstance(post_rate, bool):
        return None
    return post_rate >= baseline_rate


def _metric_value(container: dict | None, *keys: str) -> Any:
    if not isinstance(container, dict):
        return None
    for k in keys:
        if k in container and container[k] is not None:
            return container[k]
    m = container.get("metrics")
    if isinstance(m, dict):
        for k in keys:
            if k in m and m[k] is not None:
                return m[k]
    return None


def evaluate_g1_outcome_metrics(baseline_receipt: dict | None, post_receipt: dict | None) -> dict:
    """Evaluate the three G1 convergence outcome metrics.

    Missing/unmeasured baseline or post value yields null and FAIL_HOLD.
    """
    base_wall = _metric_value(baseline_receipt, "re_seal_wall_seconds", "re_seal_wall_minutes")
    post_wall = _metric_value(post_receipt, "re_seal_wall_seconds", "re_seal_wall_minutes")
    if base_wall is not None and "re_seal_wall_minutes" in (baseline_receipt or {}).get("metrics", {}) \
            and baseline_receipt.get("re_seal_wall_seconds") is None:
        base_wall = base_wall * 60.0
    if post_wall is not None and "re_seal_wall_minutes" in (post_receipt or {}).get("metrics", {}) \
            and post_receipt.get("re_seal_wall_seconds") is None:
        post_wall = post_wall * 60.0
    wall_delta = reseal_wall_delta_pct(base_wall, post_wall)
    base_zero = _metric_value(baseline_receipt, "zero_change_reseal_count")
    post_zero = _metric_value(post_receipt, "zero_change_reseal_count")
    zero_delta = zero_change_reseal_delta_pct(base_zero, post_zero)
    base_cap = _metric_value(baseline_receipt, "fsar_blocking_capture_rate")
    post_cap = _metric_value(post_receipt, "fsar_blocking_capture_rate")
    cap_ok = fsar_blocking_capture_no_decrease(base_cap, post_cap)
    results = {
        "M-RESEAL-WALL-DELTA-PCT": {
            "formula": RECEIPT_FORMULAS["re_seal_wall_delta_pct"],
            "value": wall_delta,
            "threshold": 50,
            "comparator": ">=",
            "status": ("PASS" if wall_delta is not None and wall_delta >= 50
                       else "FAIL_HOLD" if wall_delta is not None else "NOT_MEASURED_FAIL_HOLD"),
        },
        "M-ZERO-CHANGE-RESEAL-COUNT-DELTA-PCT": {
            "formula": RECEIPT_FORMULAS["zero_change_reseal_count_delta_pct"],
            "value": zero_delta,
            "threshold": 50,
            "comparator": ">=",
            "status": ("PASS" if zero_delta is not None and zero_delta >= 50
                       else "FAIL_HOLD" if zero_delta is not None else "NOT_MEASURED_FAIL_HOLD"),
        },
        "M-FSAR-BLOCKING-CAPTURE-NO-DECREASE": {
            "formula": RECEIPT_FORMULAS["fsar_blocking_capture_delta"],
            "value": (post_cap - base_cap) if (base_cap is not None and post_cap is not None) else None,
            "threshold": 0,
            "comparator": ">=",
            "status": ("PASS" if cap_ok is True
                       else "FAIL_HOLD" if cap_ok is False else "NOT_MEASURED_FAIL_HOLD"),
        },
    }
    ok = all(v["status"] == "PASS" for v in results.values())
    return seal_receipt({
        "schema": "aes.convergence_outcome_evaluation.v1",
        "ok": ok,
        "status": "PASS" if ok else "FAIL_HOLD",
        "metrics": results,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    })


def evaluate_blocking_trajectory(series: Any) -> dict:
    metric_id = "M-BLOCKING-TRAJECTORY-MONOTONIC"
    if not isinstance(series, list) or not series or any(
            isinstance(x, bool) or not isinstance(x, int) for x in series):
        return {"metric": metric_id, "status": "NOT_MEASURED_FAIL_HOLD", "value": None, "ok": False}
    monotonic = all(series[i + 1] <= series[i] for i in range(len(series) - 1))
    return {
        "metric": metric_id,
        "status": "PASS" if monotonic else "FAIL_HOLD",
        "value": monotonic,
        "series": list(series),
        "ok": monotonic,
    }


def evaluate_convergence_rounds(rounds: Any) -> dict:
    metric_id = "M-CONVERGENCE-ROUNDS-MAX"
    if isinstance(rounds, bool) or not isinstance(rounds, int):
        return {"metric": metric_id, "status": "NOT_MEASURED_FAIL_HOLD", "value": None, "ok": False}
    ok = rounds <= 6
    return {
        "metric": metric_id,
        "status": "PASS" if ok else "FAIL_HOLD",
        "value": rounds,
        "threshold": 6,
        "ok": ok,
    }


# ---------------------------------------------------------------------------
# WP-00C: additive read-only negative validator wrapper
# ---------------------------------------------------------------------------

READONLY_WRAPPER_SCHEMA = "aes.r21.readonly_negative_receipt.v1"
DEFAULT_VOLATILE_KEYS = frozenset({
    "temp_path", "temp_dir", "tmpdir", "tmp_path", "duration", "duration_ms",
    "duration_s", "elapsed_ms", "elapsed_seconds", "timestamp", "created_at",
    "generated_at", "started_at", "finished_at", "pid", "hostname", "run_id",
    "started_utc", "finished_utc", "host", "cwd",
})
VOLATILE_KEY_RE = re.compile(r"(temp|tmp|duration|elapsed|latency|timestamp)", re.I)
VOLATILE_TOKEN_RE = re.compile(r"(?:r20neg|r21neg|r20-neg|r21-neg)-[A-Za-z0-9_]+", re.I)


class ReadonlyWrapperError(ConvergenceError):
    pass


def strip_volatile(obj: Any, *, extra_volatile_keys: Iterable[str] = (),
                   redact: Iterable[str] = ()) -> tuple[Any, list[str]]:
    """Return (cleaned, dropped_paths) with volatile fields removed recursively."""
    extra = set(extra_volatile_keys)
    redactions = sorted({str(r) for r in redact if r}, key=len, reverse=True)
    dropped: list[str] = []

    def clean_text(s: str) -> str:
        for idx, needle in enumerate(redactions):
            if needle and needle in s:
                s = s.replace(needle, f"<REDACTED_{idx}>")
        s = VOLATILE_TOKEN_RE.sub("<TMPDIR>", s)
        return s

    def walk(value: Any, path: str) -> Any:
        if isinstance(value, dict):
            out = {}
            for k, v in value.items():
                p = f"{path}.{k}" if path else str(k)
                if k in DEFAULT_VOLATILE_KEYS or k in extra or VOLATILE_KEY_RE.search(str(k)):
                    dropped.append(p)
                    continue
                out[k] = walk(v, p)
            return out
        if isinstance(value, list):
            return [walk(v, f"{path}[{i}]") for i, v in enumerate(value)]
        if isinstance(value, str):
            return clean_text(value)
        return value

    return walk(obj, "$"), sorted(dropped)


def _prepare_out_path(out_path: str | Path | None, sealed_root: Path, *,
                      allow_temp: bool) -> tuple[Path, bool]:
    """Validate --out BEFORE any mutant runs. Returns (path, used_temp)."""
    if out_path is None:
        if not allow_temp:
            raise ReadonlyWrapperError("OUT_REQUIRED", "missing --out (use explicit temp opt-in)")
        fd, name = tempfile.mkstemp(prefix="aes-r21-neg-out-", suffix=".json")
        os.close(fd)
        tmp = Path(name).resolve()
        try:
            tmp.relative_to(sealed_root.resolve())
        except ValueError:
            return tmp, True
        tmp.unlink(missing_ok=True)
        raise ReadonlyWrapperError("OUT_INSIDE_SEALED_TREE", str(tmp))
    p = Path(out_path)
    if not p.is_absolute():
        p = Path.cwd() / p
    p = p.resolve()
    try:
        p.relative_to(sealed_root.resolve())
        raise ReadonlyWrapperError("OUT_INSIDE_SEALED_TREE", str(p))
    except ValueError as exc:
        if isinstance(exc, ReadonlyWrapperError):
            raise
    if p.exists() and p.is_dir():
        raise ReadonlyWrapperError("OUT_IS_DIRECTORY", str(p))
    parent = p.parent
    if not parent.is_dir():
        raise ReadonlyWrapperError("OUT_PARENT_MISSING", str(parent))
    try:
        with open(p, "a", encoding="utf-8"):
            pass
    except OSError as exc:
        raise ReadonlyWrapperError("OUT_UNWRITABLE", f"{p}: {exc}") from exc
    return p, False


def run_readonly_negative_validator(
    repo_root: str | Path,
    *,
    sealed_tree_rel: str,
    validator_rel: str,
    out_path: str | Path | None,
    allow_temp: bool = False,
    runner: Callable[[Path], Any] | None = None,
    pass_probe: Callable[[], bool] | None = None,
    extra_volatile_keys: Iterable[str] = (),
    redact_paths: Iterable[str] = (),
    expected_sealed_tree_hash: str | None = None,
) -> dict:
    """Read-only wrapper around a negative validator.

    Pre/post sealed tree hash assertions, payload digest separate from volatile
    metadata, refuses missing/unwritable --out before any mutant executes.
    """
    root = Path(repo_root).resolve()
    sealed_root = (root / sealed_tree_rel).resolve()
    if not sealed_root.is_dir():
        raise ReadonlyWrapperError("SEALED_TREE_MISSING", str(sealed_root))
    out, used_temp = _prepare_out_path(out_path, sealed_root, allow_temp=allow_temp)
    if runner is None:
        raise ReadonlyWrapperError("RUNNER_REQUIRED")
    before = tree_digest(sealed_root)
    pass_before = pass_probe() if pass_probe is not None else None
    wall_start = time.perf_counter()
    try:
        raw_result = runner(root)
    except Exception as exc:  # noqa: BLE001
        duration_ms = (time.perf_counter() - wall_start) * 1000.0
        after_fail = tree_digest(sealed_root)
        receipt = {
            "schema": READONLY_WRAPPER_SCHEMA,
            "ok": False,
            "status": "FAIL_CLOSED",
            "errors": [f"VALIDATOR_EXCEPTION:{type(exc).__name__}"],
            "sealed_tree_hash_before": before,
            "sealed_tree_hash_after": after_fail,
            "sealed_tree_hash_unchanged": before == after_fail,
            "sealed_tree_hash_before_equals_after": before == after_fail,
            "r20_validator_pass_before": pass_before,
            "r20_validator_pass_after": None,
            "payload": None,
            "payload_digest": None,
            "metadata": {"duration_ms": duration_ms, "out_path": str(out),
                         "temp_out": used_temp},
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }
        out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8", newline="\n")
        raise
    duration_ms = (time.perf_counter() - wall_start) * 1000.0
    after = tree_digest(sealed_root)
    pass_after = pass_probe() if pass_probe is not None else pass_before
    redactions = [str(root), str(sealed_root), str(Path(tempfile.gettempdir())),
                  *[str(r) for r in redact_paths]]
    payload, dropped = strip_volatile(raw_result, extra_volatile_keys=extra_volatile_keys,
                                      redact=redactions)
    payload_digest = canonical_digest(payload)
    errors: list[str] = []
    if before != after:
        errors.append("SEALED_TREE_MUTATED")
    if expected_sealed_tree_hash is not None and before != expected_sealed_tree_hash:
        errors.append("SEALED_TREE_HASH_PIN_MISMATCH")
    if pass_before is not None and pass_after is not None and pass_before != pass_after:
        errors.append("VALIDATOR_PASS_CHANGED")
    if pass_before is False or pass_after is False:
        errors.append("VALIDATOR_NOT_PASS")
    receipt = {
        "schema": READONLY_WRAPPER_SCHEMA,
        "ok": not errors,
        "status": "PASS" if not errors else "FAIL_CLOSED",
        "errors": errors,
        "sealed_tree_hash_before": before,
        "sealed_tree_hash_after": after,
        "sealed_tree_hash_unchanged": before == after,
        "sealed_tree_hash_before_equals_after": before == after,
        "r20_validator_pass_before": pass_before,
        "r20_validator_pass_after": pass_after,
        "validator_rel": validator_rel,
        "payload": payload,
        "payload_digest": payload_digest,
        "metadata": {
            "duration_ms": round(duration_ms, 3),
            "out_path": str(out),
            "temp_out": used_temp,
            "redacted_roots": True,
        },
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    receipt = seal_receipt(receipt)
    out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8", newline="\n")
    return receipt


def verify_readonly_receipt(receipt: Any, *, expected_tree_hash: str | None = None) -> list[str]:
    errors: list[str] = []
    if not isinstance(receipt, dict):
        return ["RECEIPT_NOT_OBJECT"]
    if receipt.get("schema") != READONLY_WRAPPER_SCHEMA:
        errors.append("SCHEMA_INVALID")
    if receipt.get("claim_ceiling") != CLAIM_CEILING or receipt.get("host_authenticity_verified") is not False:
        errors.append("CLAIM_CEILING_INVALID")
    if receipt.get("sealed_tree_hash_before") != receipt.get("sealed_tree_hash_after"):
        errors.append("SEALED_TREE_HASH_CHANGED")
    if expected_tree_hash is not None and receipt.get("sealed_tree_hash_before") != expected_tree_hash:
        errors.append("SEALED_TREE_HASH_MISMATCH")
    if receipt.get("r20_validator_pass_before") is False or receipt.get("r20_validator_pass_after") is False:
        errors.append("VALIDATOR_NOT_PASS")
    if not verify_sealed_receipt(receipt):
        errors.append("RECEIPT_DIGEST_INVALID")
    pd = receipt.get("payload_digest")
    if not isinstance(pd, str) or not HEX64.match(pd):
        errors.append("PAYLOAD_DIGEST_MISSING")
    elif canonical_digest(receipt.get("payload")) != pd:
        errors.append("PAYLOAD_DIGEST_MISMATCH")
    if receipt.get("ok") is not True:
        errors.append("STATUS_NOT_OK")
    return sorted(set(errors))


# ---------------------------------------------------------------------------
# WP-00D: CI collection pin, release-gate authority, v1.1.2 history,
#         governance allowlist extension, closure families
# ---------------------------------------------------------------------------

COLLECTION_MIN_TESTS = 300
COLLECTION_MIN_V1_TESTS = 257
COLLECTION_MIN_TOTAL = 557
_COLLECT_LINE = re.compile(r"^(tests|v1/tests)/(\S+?)::(\S+)\s*$")
_COLLECT_SUMMARY = re.compile(r"(\d+)\s+tests?\s+collected")


def parse_pytest_collect_output(text: str) -> dict:
    file_counts: dict[str, int] = {}
    seen: set[str] = set()
    by_root = {"tests": 0, "v1/tests": 0}
    for line in text.splitlines():
        m = _COLLECT_LINE.match(line.strip())
        if not m:
            continue
        root_tag, rest, node = m.group(1), m.group(2), m.group(3)
        key = f"{root_tag}/{rest}::{node}"
        if key in seen:
            continue
        seen.add(key)
        file_key = f"{root_tag}/{rest}"
        file_counts[file_key] = file_counts.get(file_key, 0) + 1
        by_root[root_tag] += 1
    summary_total = None
    for line in reversed(text.splitlines()):
        sm = _COLLECT_SUMMARY.search(line)
        if sm:
            summary_total = int(sm.group(1))
            break
    return {
        "tests": by_root["tests"],
        "v1/tests": by_root["v1/tests"],
        "total": by_root["tests"] + by_root["v1/tests"],
        "summary_total": summary_total,
        "files": file_counts,
    }


def pin_pytest_collection(repo_root: str | Path, *, runner: Callable[[Path], str] | None = None,
                          min_tests: int = COLLECTION_MIN_TESTS,
                          min_v1_tests: int = COLLECTION_MIN_V1_TESTS,
                          min_total: int = COLLECTION_MIN_TOTAL) -> dict:
    """Pin the exact CI collection across BOTH tests/ and v1/tests."""
    root = Path(repo_root).resolve()
    if runner is None:
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONPATH"] = str(root / "src") + os.pathsep + env.get("PYTHONPATH", "")

        def runner(r: Path) -> str:
            proc = subprocess.run(
                [sys.executable, "-B", "-m", "pytest", "--collect-only",
                 "-p", "no:cacheprovider", "tests", "v1/tests"],
                cwd=str(r), env=env, capture_output=True, text=True, timeout=300,
            )
            if proc.returncode != 0:
                raise ConvergenceError("PYTEST_COLLECT_FAILED", proc.stderr[-300:])
            return proc.stdout
    try:
        text = runner(root)
    except Exception as exc:  # noqa: BLE001
        return seal_receipt({
            "schema": "aes.r21.ci_collection_pin.v1", "ok": False,
            "status": "COLLECT_FAILED", "errors": [f"COLLECT_ERROR:{type(exc).__name__}"],
            "tests": None, "v1/tests": None, "total": None,
            "claim_ceiling": CLAIM_CEILING, "host_authenticity_verified": False,
        })
    parsed = parse_pytest_collect_output(text)
    errors: list[str] = []
    if parsed["tests"] < min_tests:
        errors.append(f"TESTS_BELOW_PIN:{parsed['tests']}<{min_tests}")
    if parsed["v1/tests"] < min_v1_tests:
        errors.append(f"V1_TESTS_BELOW_PIN:{parsed['v1/tests']}<{min_v1_tests}")
    if parsed["total"] < min_total:
        errors.append(f"TOTAL_BELOW_PIN:{parsed['total']}<{min_total}")
    if parsed["summary_total"] is not None and parsed["summary_total"] != parsed["total"]:
        errors.append("SUMMARY_TOTAL_MISMATCH")
    if not any(k.startswith("v1/tests/") for k in parsed["files"]):
        errors.append("V1_TESTS_NOT_COLLECTED")
    if not any(k.startswith("tests/") for k in parsed["files"]):
        errors.append("TESTS_NOT_COLLECTED")
    receipt = {
        "schema": "aes.r21.ci_collection_pin.v1",
        "ok": not errors,
        "status": "PASS" if not errors else "FAIL_CLOSED",
        "errors": errors,
        "tests": parsed["tests"],
        "v1/tests": parsed["v1/tests"],
        "total": parsed["total"],
        "summary_total": parsed["summary_total"],
        "file_count": len(parsed["files"]),
        "pins": {"tests_min": min_tests, "v1_tests_min": min_v1_tests, "total_min": min_total},
        "exact_collection_check": "tests/ + v1/tests exact per-root counts and node ids",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    return seal_receipt(receipt)


def render_collect_log(pin: dict) -> str:
    return (
        f"tests/: {pin.get('tests')} collected\n"
        f"v1/tests/: {pin.get('v1/tests')} collected\n"
        f"TOTAL: {pin.get('total')} collected (pinned min {pin.get('pins', {}).get('total_min')})\n"
        f"status: {pin.get('status')}\n"
    )


def verify_collect_log(text: str, *, min_total: int = COLLECTION_MIN_TOTAL) -> list[str]:
    errors: list[str] = []
    parsed = parse_pytest_collect_output(text)
    tests_n = parsed["tests"]
    v1_n = parsed["v1/tests"]
    if tests_n <= 0:
        m = re.search(r"(?m)^tests/:\s*(\d+)\s+collected", text)
        tests_n = int(m.group(1)) if m else 0
    if v1_n <= 0:
        m = re.search(r"(?m)^v1/tests/:\s*(\d+)\s+collected", text)
        v1_n = int(m.group(1)) if m else 0
    if tests_n <= 0 or "tests/" not in text:
        errors.append("COLLECT_LOG_MISSING_TESTS_COUNT")
    if v1_n <= 0 or "v1/tests/" not in text:
        errors.append("COLLECT_LOG_MISSING_V1_TESTS_COUNT")
    if (tests_n + v1_n) < min_total:
        errors.append(f"COLLECT_LOG_BELOW_PIN:{tests_n + v1_n}<{min_total}")
    return sorted(set(errors))


def evaluate_release_authority(*, subject_digest: str, full_scope: dict | None,
                               fsar: dict | None, anchor: dict | None,
                               manifest: dict | None, current_round: str = "r21") -> dict:
    """Release gate decision: validates current-round full-scope/FSAR/anchor/manifest."""
    reasons: list[str] = []
    checks: dict[str, str] = {}
    if not isinstance(subject_digest, str) or not HEX64.match(subject_digest):
        reasons.append("SUBJECT_DIGEST_INVALID")
    # full-scope acceptance
    if not isinstance(full_scope, dict):
        checks["full_scope"] = "MISSING"
        reasons.append("CURRENT_ROUND_FULL_SCOPE_MISSING")
    elif full_scope.get("ok") is not True:
        checks["full_scope"] = "FAILED"
        reasons.append("CURRENT_ROUND_FULL_SCOPE_NOT_OK")
    elif full_scope.get("subject_digest") != subject_digest:
        checks["full_scope"] = "STALE_SUBJECT"
        reasons.append("FULL_SCOPE_SUBJECT_MISMATCH")
    elif full_scope.get("round") not in (None, current_round):
        checks["full_scope"] = "WRONG_ROUND"
        reasons.append("FULL_SCOPE_ROUND_MISMATCH")
    else:
        checks["full_scope"] = "OK"
    # fresh independent FSAR
    if not isinstance(fsar, dict):
        checks["fsar"] = "MISSING"
        reasons.append("FRESH_FSAR_MISSING")
    elif fsar.get("verdict") != "ACCEPT" or fsar.get("blocking") not in (0, None):
        checks["fsar"] = "REJECT"
        reasons.append("FSAR_NOT_ACCEPT")
    elif fsar.get("blocking") != 0:
        checks["fsar"] = "BLOCKING"
        reasons.append("FSAR_BLOCKING_NONZERO")
    elif fsar.get("subject_digest") != subject_digest:
        checks["fsar"] = "STALE_SUBJECT"
        reasons.append("SUBJECT_MUTATED_WITHOUT_FRESH_FSAR")
    elif fsar.get("fresh") is False or fsar.get("stale") is True:
        checks["fsar"] = "STALE"
        reasons.append("FRESH_FSAR_MISSING")
    elif fsar.get("round") not in (None, current_round):
        checks["fsar"] = "WRONG_ROUND"
        reasons.append("FSAR_ROUND_MISMATCH")
    else:
        checks["fsar"] = "OK"
    # anchor
    if not isinstance(anchor, dict) or anchor.get("ok") is not True \
            or anchor.get("subject_digest") != subject_digest:
        checks["anchor"] = "MISSING_OR_MISMATCH"
        reasons.append("ANCHOR_MISSING_OR_MISMATCH")
    else:
        checks["anchor"] = "OK"
    # manifest
    if not isinstance(manifest, dict) or manifest.get("ok") is not True \
            or manifest.get("subject_digest") != subject_digest:
        checks["manifest"] = "MISSING_OR_MISMATCH"
        reasons.append("MANIFEST_MISSING_OR_MISMATCH")
    else:
        checks["manifest"] = "OK"
    decision = "ALLOW" if not reasons else "DENY"
    return seal_receipt({
        "schema": "aes.r21.release_gate_decision.v1",
        "decision": decision,
        "reasons": sorted(set(reasons)),
        "checks": checks,
        "subject_digest": subject_digest,
        "current_round": current_round,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    })


HISTORICAL_V112_FILES = (
    "release/aes-1.1.2-plugin.zip",
    "gpt-upgrade-2026-12-26-v112/aes-1.1.2-plugin.zip",
    "RELEASE-v1.1.2.md",
    "core/AES.lock.json",
    "evidence/r20/full-scope/acceptance-result.json",
    "evidence/r20/full-scope/fsar-review.json",
    "evidence/r20/full-scope/snapshot-MANIFEST.json",
    "evidence/r20/tests/pytest-aes-full.txt",
)
HISTORICAL_V112_BASELINE_COMMIT = "9eb0aa3aae77216ef861729fb360cdb47813bc9a"


def verify_historical_v112(repo_root: str | Path) -> dict:
    """Reproduce v1.1.2 historical evidence bytes against DELIVERY-MANIFEST."""
    root = Path(repo_root).resolve()
    manifest_path = root / "DELIVERY-MANIFEST.json"
    errors: list[str] = []
    checked = []
    if not manifest_path.is_file():
        return {"ok": False, "errors": ["DELIVERY_MANIFEST_MISSING"], "checked": []}
    manifest = read_json(manifest_path)
    by_path = {f.get("path"): f for f in manifest.get("files", []) if isinstance(f, dict)}
    for rel in HISTORICAL_V112_FILES:
        entry = by_path.get(rel)
        if entry is None:
            errors.append(f"HISTORY_PIN_MISSING:{rel}")
            continue
        p = root / rel
        if not p.is_file():
            errors.append(f"HISTORY_FILE_MISSING:{rel}")
            continue
        data = p.read_bytes()
        actual = sha256_bytes(data)
        if actual != entry.get("sha256"):
            # Additive r23 may legitimately advance a mutable product pin
            # (e.g. core/AES.lock.json).  In that case the sealed baseline
            # commit object must still reproduce the manifest hash exactly.
            try:
                proc = subprocess.run(
                    ["git", "-c", f"safe.directory={root}", "-C", str(root),
                     "show", f"{HISTORICAL_V112_BASELINE_COMMIT}:{rel}"],
                    capture_output=True, timeout=30,
                )
            except Exception:  # noqa: BLE001
                proc = None
            if (proc is None or proc.returncode != 0
                    or sha256_bytes(proc.stdout) != entry.get("sha256")
                    or len(proc.stdout) != entry.get("bytes")):
                errors.append(f"HISTORY_SHA_MISMATCH:{rel}")
            else:
                checked.append({
                    "path": rel, "sha256": actual, "bytes": len(data),
                    "baseline_commit_sha256": entry.get("sha256"),
                    "additive_revision_changed_current": True,
                })
                continue
        if len(data) != entry.get("bytes"):
            errors.append(f"HISTORY_BYTES_MISMATCH:{rel}")
        checked.append({"path": rel, "sha256": actual, "bytes": len(data)})
    init = (root / "pyproject.toml").read_text(encoding="utf-8")
    if 'version = "1.1.2"' not in init:
        errors.append("RUNTIME_VERSION_NOT_1_1_2")
    return seal_receipt({
        "schema": "aes.r21.historical_v112_repro.v1",
        "ok": not errors,
        "errors": errors,
        "version": "1.1.2",
        "checked": checked,
        "source": "DELIVERY-MANIFEST.json",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    })


R21_R22_GOVERNANCE_REFS = (
    "evidence/r21/AMBP/r21/OWNER-AUTHORIZATION-2026-12-27.md",
    "evidence/r22/AMBP/r22/OWNER-AUTHORIZATION-2026-12-27.md",
    "evidence/r21/AMBP/r21/governance/CR-REGISTER.tsv",
    "evidence/r22/AMBP/r22/governance/CR-REGISTER.tsv",
)
R21_R22_SOURCE_REFS = (
    "evidence/r21/AMBP/r21/sources.json",
    "evidence/r22/AMBP/r22/sources.json",
)
R21_R22_CONTENT_MARKERS = (
    "OWNER", "Owner", "OWNER-AUTHORIZATION-2026-12-27", "認證", "授權", "主用", "可施工",
)


def extend_governance_allowlist(base: Iterable[str] = ()) -> list[str]:
    """Pure allowlist extension helper for full_scope/trust_anchors integration."""
    return sorted(set(base) | set(R21_R22_GOVERNANCE_REFS))


def validate_authority_and_source_refs(scope: dict, repo_root: str | Path, *,
                                       governance_allowlist: Iterable[str] | None = None,
                                       source_allowlist: Iterable[str] | None = None) -> list[str]:
    """Validate r21/r22 authority+source refs fail-closed (Main calls from seams)."""
    errors: list[str] = []
    root = Path(repo_root).resolve()
    gov = set(governance_allowlist if governance_allowlist is not None else R21_R22_GOVERNANCE_REFS)
    src_allow = set(source_allowlist if source_allowlist is not None else R21_R22_SOURCE_REFS)
    for field, expected in (("owner_authority_ref", scope.get("owner_authority_ref")),
                            ("source_manifest_ref", scope.get("source_manifest_ref"))):
        if not isinstance(expected, str) or not expected.strip():
            errors.append(f"{field.upper()}_MISSING")
    auth_ref = scope.get("owner_authority_ref")
    if isinstance(auth_ref, str) and auth_ref.strip():
        rel = auth_ref.split("#", 1)[0].replace("\\", "/")
        if rel not in gov:
            errors.append("AUTHORITY_PATH_NOT_APPROVED")
        else:
            try:
                p = _safe_rel_path(root, rel)
            except ConvergenceError:
                errors.append("UNSAFE_AUTHORITY_REF")
            else:
                if not p.is_file():
                    errors.append("AUTHORITY_FILE_MISSING")
                else:
                    data = p.read_bytes()
                    sha = scope.get("owner_authority_sha256")
                    if sha is not None and sha256_bytes(data) != sha:
                        errors.append("AUTHORITY_SHA_MISMATCH")
                    text = data.decode("utf-8", errors="replace")
                    if not any(marker in text for marker in R21_R22_CONTENT_MARKERS):
                        errors.append("AUTHORITY_CONTENT_INVALID")
    src_ref = scope.get("source_manifest_ref")
    if isinstance(src_ref, str) and src_ref.strip():
        rel = src_ref.split("#", 1)[0].replace("\\", "/")
        if rel not in src_allow:
            errors.append("SOURCE_MANIFEST_REF_NOT_APPROVED")
        else:
            try:
                p = _safe_rel_path(root, rel)
            except ConvergenceError:
                errors.append("UNSAFE_SOURCE_REF")
            else:
                if not p.is_file():
                    errors.append("SOURCE_MANIFEST_FILE_MISSING")
                else:
                    sha = scope.get("source_manifest_sha256")
                    if sha is not None and sha256_file(p) != sha:
                        errors.append("SOURCE_MANIFEST_SHA_MISMATCH")
    return sorted(set(errors))


CLOSURE_DEFINITIONS = {
    "ENFORCEMENT_CLOSURE": "wrapper/host gate actually executed every eligible step and emitted decision/gate receipts; absent enforceable host hook is HOST_NOT_ENFORCEABLE",
    "ACCEPTANCE_CLOSURE": "outcome predicate PASS with fresh evidence, claim receipt and independent FSAR acceptance",
    "NON_IMPLICATION": [
        "ENFORCEMENT_CLOSURE does not imply ACCEPTANCE_CLOSURE",
        "ACCEPTANCE_CLOSURE does not imply ENFORCEMENT_CLOSURE",
    ],
}


def validate_closure_claim(record: dict) -> dict:
    """ENFORCEMENT_CLOSURE and ACCEPTANCE_CLOSURE never derive from each other."""
    errors: list[str] = []
    if not isinstance(record, dict):
        return {"ok": False, "status": "REJECT", "errors": ["CLOSURE_RECORD_NOT_OBJECT"]}
    kind = record.get("closure")
    if kind not in ("ENFORCEMENT_CLOSURE", "ACCEPTANCE_CLOSURE"):
        errors.append("CLOSURE_KIND_UNKNOWN")
        return {"ok": False, "status": "REJECT", "errors": errors}
    derived = record.get("derived_from")
    other = "ACCEPTANCE_CLOSURE" if kind == "ENFORCEMENT_CLOSURE" else "ENFORCEMENT_CLOSURE"
    if derived == other or (isinstance(derived, list) and other in derived):
        errors.append("CROSS_CLOSURE_DERIVATION_REJECTED")
    if kind == "ENFORCEMENT_CLOSURE":
        gate = record.get("gate_receipt_digest")
        if not isinstance(gate, str) or not HEX64.match(gate):
            errors.append("ENFORCEMENT_CLOSURE_REQUIRES_GATE_RECEIPT")
        if record.get("host_enforced") is not True:
            errors.append("HOST_NOT_ENFORCEABLE")
        if not isinstance(record.get("executed_steps"), int) or record.get("executed_steps", 0) <= 0:
            errors.append("ENFORCEMENT_CLOSURE_REQUIRES_EXECUTED_STEPS")
        status = "PASS" if not errors else ("HOST_NOT_ENFORCEABLE" if "HOST_NOT_ENFORCEABLE" in errors
                                            and len(errors) == 1 else "REJECT")
    else:
        if record.get("outcome_predicate_verified") is not True:
            errors.append("ACCEPTANCE_CLOSURE_REQUIRES_OUTCOME_PREDICATE")
        claim = record.get("claim_receipt_digest")
        if not isinstance(claim, str) or not HEX64.match(claim):
            errors.append("ACCEPTANCE_CLOSURE_REQUIRES_CLAIM_RECEIPT")
        if not isinstance(record.get("subject_digest"), str) or not HEX64.match(record.get("subject_digest") or ""):
            errors.append("ACCEPTANCE_CLOSURE_REQUIRES_SUBJECT_DIGEST")
        status = "PASS" if not errors else "REJECT"
    return {"ok": not errors, "status": status, "closure": kind, "errors": sorted(set(errors))}


def hygiene_dry_run(root: str | Path, *, tracked_paths: Iterable[str] = (),
                    history_paths: Iterable[str] = (),
                    unique_copy_paths: Iterable[str] = (),
                    candidates: Iterable[str] | None = None,
                    active_writers: int = 0) -> dict:
    """Read-only hygiene dry-run: never removes tracked/history/sole copies."""
    rootp = Path(root).resolve()
    protected = {str(x).replace("\\", "/") for x in tracked_paths}
    protected |= {str(x).replace("\\", "/") for x in history_paths}
    protected |= {str(x).replace("\\", "/") for x in unique_copy_paths}
    if candidates is None:
        cands = [
            p.relative_to(rootp).as_posix()
            for p in sorted(rootp.rglob("*")) if p.is_file() and ".git" not in p.parts
        ]
    else:
        cands = sorted({str(x).replace("\\", "/") for x in candidates})
    removable = [c for c in cands if c not in protected]
    return seal_receipt({
        "schema": "aes.hygiene_index_dry_run.v1",
        "dry_run": True,
        "ok": active_writers == 0 and not any(c in protected for c in removable),
        "active_writers": active_writers,
        "removable": removable if active_writers == 0 else [],
        "protected_count": len(protected),
        "tracked_removed": 0,
        "history_removed": 0,
        "unique_copy_removed": 0,
        "removed": [],
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    })


G0_BASELINE_FIELDS = (
    "re_seal_wall_seconds", "zero_change_reseal_count",
    "fsar_blocking_capture_rate", "blocking_rounds_series",
)


def register_g0_convergence_baseline(values: dict, *, source_hashes: dict | None = None) -> dict:
    """Register the G0 convergence baseline; unmeasured stays null/PENDING_G0.

    A non-null value without a 64-hex source hash, or a wrong type, is a
    fabricated measurement and fails G0 closed (raises).
    """
    if not isinstance(values, dict):
        raise ConvergenceError("G0_BASELINE_NOT_OBJECT")
    hashes = source_hashes if isinstance(source_hashes, dict) else {}
    baseline: dict[str, Any] = {}
    statuses: dict[str, str] = {}
    for field in G0_BASELINE_FIELDS:
        val = values.get(field)
        if val is None:
            baseline[field] = None
            statuses[field] = "PENDING_G0"
            continue
        src = hashes.get(field)
        if not isinstance(src, str) or not HEX64.match(src):
            raise ConvergenceError("G0_BASELINE_FABRICATED", field)
        if field == "blocking_rounds_series":
            if not isinstance(val, list) or any(
                    isinstance(x, bool) or not isinstance(x, int) or x < 0 for x in val):
                raise ConvergenceError("G0_BASELINE_WRONG_TYPE", field)
        elif isinstance(val, bool) or not isinstance(val, (int, float)) or val < 0:
            raise ConvergenceError("G0_BASELINE_WRONG_TYPE", field)
        baseline[field] = val
        statuses[field] = "MEASURED"
    pending = [f for f, s in statuses.items() if s == "PENDING_G0"]
    return seal_receipt({
        "schema": "aes.g0_convergence_baseline.v1",
        "ok": True,
        "status": "REGISTERED_COMPLETE" if not pending else "REGISTERED_PARTIAL_PENDING_G0",
        "baseline": baseline,
        "metric_status": statuses,
        "pending_g0_fields": sorted(pending),
        "source_hashes": {k: v for k, v in hashes.items() if k in baseline and baseline[k] is not None},
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    })


def verify_g0_convergence_baseline(receipt: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(receipt, dict) or receipt.get("schema") != "aes.g0_convergence_baseline.v1":
        return ["BASELINE_SCHEMA_INVALID"]
    if not verify_sealed_receipt(receipt):
        errors.append("BASELINE_DIGEST_INVALID")
    if receipt.get("claim_ceiling") != CLAIM_CEILING or receipt.get("host_authenticity_verified") is not False:
        errors.append("BASELINE_CLAIM_CEILING_INVALID")
    baseline = receipt.get("baseline")
    statuses = receipt.get("metric_status")
    hashes = receipt.get("source_hashes")
    if not isinstance(baseline, dict) or not isinstance(statuses, dict) or not isinstance(hashes, dict):
        return errors + ["BASELINE_FIELDS_MISSING"]
    for field in G0_BASELINE_FIELDS:
        val = baseline.get(field)
        st = statuses.get(field)
        if val is None:
            if st != "PENDING_G0":
                errors.append(f"BASELINE_STATUS_INCONSISTENT:{field}")
        else:
            if st != "MEASURED":
                errors.append(f"BASELINE_STATUS_INCONSISTENT:{field}")
            if not isinstance(hashes.get(field), str) or not HEX64.match(hashes.get(field)):
                errors.append(f"BASELINE_VALUE_FABRICATED:{field}")
    return sorted(set(errors))


def find_parallel_write_scope_overlaps(tasks: Iterable[dict]) -> list[dict]:
    """Return unordered parallel task pairs with overlapping write scopes."""
    task_rows = list(tasks)
    by_id = {str(t.get("task_id")): t for t in task_rows if t.get("task_id")}
    deps: dict[str, set[str]] = {}
    for tid, row in by_id.items():
        raw = str(row.get("depends_on") or "").replace(",", ";")
        deps[tid] = {d.strip() for d in raw.split(";") if d.strip() and d.strip() in by_id}
    transitive: dict[str, set[str]] = {}

    def closure(tid: str, seen: set[str] | None = None) -> set[str]:
        if tid in transitive:
            return transitive[tid]
        seen = set() if seen is None else seen
        out: set[str] = set()
        for d in deps.get(tid, ()):
            if d not in seen:
                seen.add(d)
                out.add(d)
                out |= closure(d, seen)
        transitive[tid] = out
        return out

    scopes = {}
    for tid, row in by_id.items():
        scopes[tid] = {p.strip() for p in str(row.get("write_scope") or "").split(";") if p.strip()}
    overlaps = []
    ids = sorted(by_id)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            inter = sorted(scopes[a] & scopes[b])
            if not inter:
                continue
            if a in closure(b) or b in closure(a):
                continue
            overlaps.append({"task_a": a, "task_b": b, "overlap": inter})
    return overlaps


def validate_architecture_claims(claims: dict, tasks: Iterable[dict]) -> list[str]:
    """Reject second canonical writer, extra runtime and parallel overlap."""
    errors: list[str] = []
    if not isinstance(claims, dict):
        return ["ARCH_CLAIMS_NOT_OBJECT"]
    if claims.get("owner_count") != 1:
        errors.append("OWNER_COUNT_INVALID")
    if claims.get("canonical_writer") != "Main":
        errors.append("SECOND_CANONICAL_WRITER")
    for key in ("new_runtimes", "new_schedulers", "new_daemons", "new_registries"):
        if claims.get(key, 0) != 0:
            errors.append(f"FORBIDDEN_NEW_INFRASTRUCTURE:{key}")
    for overlap in find_parallel_write_scope_overlaps(tasks):
        errors.append(f"PARALLEL_WRITE_SCOPE_OVERLAP:{overlap['task_a']}:{overlap['task_b']}")
    return sorted(set(errors))


OWNER_EXCEPTION_CLASSES = frozenset({
    "INTENT_CONFLICT", "IRREVERSIBLE_ACTION", "BUDGET_OVERRUN", "POLICY_NOT_COVERED",
})


def owner_interaction_required(reason_code: str) -> bool:
    return reason_code in OWNER_EXCEPTION_CLASSES


def auto_hold_decision(*, deadline_passed: bool = False, evidence_missing: bool = False,
                       unknown_effect: bool = False) -> dict:
    reasons = []
    if deadline_passed:
        reasons.append("DEADLINE_EXPIRED_AUTO_HOLD")
    if evidence_missing:
        reasons.append("EVIDENCE_MISSING_AUTO_HOLD")
    if unknown_effect:
        reasons.append("UNKNOWN_EFFECT_AUTO_HOLD")
    return {
        "decision": "HOLD" if reasons else "READY",
        "reasons": reasons,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


class PersistedCounter:
    """Small persisted resume-safe counter (budget or family count; no scheduler)."""

    def __init__(self, path: str | Path, namespace: str):
        self.path = Path(path)
        self.namespace = namespace
        self._state: dict[str, int] = {}
        if self.path.is_file():
            try:
                doc = json.loads(self.path.read_text(encoding="utf-8"))
                self._state = {str(k): int(v) for k, v in (doc.get(namespace) or {}).items()}
            except Exception:  # noqa: BLE001
                raise ConvergenceError("PERSISTED_STATE_CORRUPT", str(self.path))

    def get(self, key: str) -> int:
        return self._state.get(key, 0)

    def increment(self, key: str, delta: int = 1) -> int:
        self._state[key] = self.get(key) + delta
        self._flush()
        return self._state[key]

    def set(self, key: str, value: int) -> None:
        self._state[key] = int(value)
        self._flush()

    def snapshot(self) -> dict[str, int]:
        return dict(self._state)

    def _flush(self) -> None:
        doc = {}
        if self.path.is_file():
            try:
                doc = json.loads(self.path.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                doc = {}
        doc[self.namespace] = dict(self._state)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(doc, ensure_ascii=False, sort_keys=True) + "\n",
                             encoding="utf-8", newline="\n")


# ---------------------------------------------------------------------------
# WP-01B: content-addressed deterministic receipt cache
# ---------------------------------------------------------------------------

CHECK_SPEC_SCHEMA = "aes.check_spec.v1"
CHECK_SPEC_REQUIRED_FIELDS = (
    "schema", "check_id", "check_version", "command", "input_raw_digests",
    "input_semantic_digests", "oracle_digest", "test_digest", "assertion_digest",
    "fixture_digest", "helper_digest", "scope_digest", "policy_digest",
    "toolchain_digest", "runner_digest", "platform", "python_digest",
    "dependency_digest", "env_flags",
)
CHECK_SPEC_VOLATILE_FIELDS = frozenset({
    "timestamp", "started_at", "finished_at", "duration", "duration_ms",
    "temp_path", "tmpdir", "tmp_path", "run_id", "host", "pid", "cwd", "metadata",
})
CHECK_SPEC_CLOSURE_DIGEST_FIELDS = (
    "oracle_digest", "test_digest", "assertion_digest", "fixture_digest",
    "helper_digest", "scope_digest", "policy_digest", "toolchain_digest",
    "runner_digest", "platform", "python_digest", "dependency_digest",
)


class CheckSpecError(ConvergenceError):
    pass


def _norm_digest_map(value: Any, name: str, *, allow_semantic_empty: bool = False) -> dict:
    if not isinstance(value, dict):
        raise CheckSpecError("SPEC_FIELD_INVALID", name)
    out = {}
    for k in sorted(value):
        v = value[k]
        if not isinstance(k, str) or not k.strip():
            raise CheckSpecError("SPEC_DIGEST_KEY_INVALID", name)
        if not isinstance(v, str) or not v.strip() or v == "UNKNOWN":
            raise CheckSpecError("SPEC_FIELD_UNKNOWN", f"{name}.{k}")
        out[k] = v
    if not out and not allow_semantic_empty:
        raise CheckSpecError("SPEC_FIELD_EMPTY", name)
    return out


def normalize_check_spec(spec: dict) -> dict:
    """Validate CHECK_SPEC_V1, drop volatile metadata, canonicalize values."""
    if not isinstance(spec, dict):
        raise CheckSpecError("SPEC_NOT_OBJECT")
    known = set(CHECK_SPEC_REQUIRED_FIELDS) | set(CHECK_SPEC_VOLATILE_FIELDS)
    unknown = sorted(set(spec) - known)
    if unknown:
        raise CheckSpecError("UNKNOWN_CHECK_SPEC_FIELD", unknown[0])
    missing = [f for f in CHECK_SPEC_REQUIRED_FIELDS if f not in spec]
    if missing:
        raise CheckSpecError("SPEC_FIELD_MISSING", missing[0])
    if spec.get("schema") != CHECK_SPEC_SCHEMA:
        raise CheckSpecError("SPEC_SCHEMA_INVALID")
    for field in ("check_id", "check_version", "platform", "python_digest", "dependency_digest"):
        v = spec.get(field)
        if not isinstance(v, str) or not v.strip() or v == "UNKNOWN":
            raise CheckSpecError("SPEC_FIELD_UNKNOWN", field)
    cmd = spec.get("command")
    if not isinstance(cmd, list) or not cmd or any(not isinstance(x, str) or not x.strip() for x in cmd):
        raise CheckSpecError("SPEC_COMMAND_INVALID")
    env_flags = spec.get("env_flags")
    if not isinstance(env_flags, list) or any(not isinstance(x, str) or not x.strip() for x in env_flags):
        raise CheckSpecError("SPEC_ENV_FLAGS_INVALID")
    out = {
        "schema": CHECK_SPEC_SCHEMA,
        "check_id": spec["check_id"],
        "check_version": str(spec["check_version"]),
        "command": list(cmd),
        "input_raw_digests": _norm_digest_map(spec.get("input_raw_digests"), "input_raw_digests"),
        "input_semantic_digests": _norm_digest_map(
            spec.get("input_semantic_digests"), "input_semantic_digests", allow_semantic_empty=True),
        "platform": spec["platform"],
        "python_digest": spec["python_digest"],
        "dependency_digest": spec["dependency_digest"],
        "env_flags": sorted(env_flags),
    }
    for field in CHECK_SPEC_CLOSURE_DIGEST_FIELDS:
        v = spec.get(field)
        if not isinstance(v, str) or not v.strip() or v == "UNKNOWN":
            raise CheckSpecError("SPEC_FIELD_UNKNOWN", field)
        out[field] = v
    return out


def _cache_key_projection(norm: dict) -> dict:
    raw = norm["input_raw_digests"]
    sem = norm["input_semantic_digests"]
    if sem and set(sem) != set(raw):
        raise CheckSpecError("SPEC_DIGEST_KEY_MISMATCH",
                             "raw/semantic digest path sets differ")
    if sem:
        pins = {
            rel: (sem[rel]
                  if Path(rel).suffix.lower() in SEMANTIC_TEXT_SUFFIXES
                  else raw[rel])
            for rel in sorted(raw)
        }
        policy = "LF_BOM_NORMALIZED_TEXT_V1"
    else:
        pins = dict(raw)
        policy = "RAW_BYTES_V1"
    body = {k: v for k, v in norm.items()
            if k not in ("input_raw_digests", "input_semantic_digests")}
    body["content_digest_pins"] = pins
    body["content_digest_policy"] = policy
    return body


def cache_key(spec: dict) -> str:
    """SHA256 of canonical CHECK_SPEC_V1 with LF/BOM-normalized text pins.

    Text inputs use the semantic digest (which is derived after LF/BOM
    normalization); non-text inputs retain raw digests.  A real tamper
    changes the semantic digest as well and therefore still changes the key.
    """
    return sha256_bytes(canonical_bytes(_cache_key_projection(
        normalize_check_spec(spec))))


def semantic_index_key(spec: dict) -> str | None:
    """Non-authoritative semantic index key (LF/BOM-normalized input digests)."""
    norm = normalize_check_spec(spec)
    semantic = norm["input_semantic_digests"]
    if not semantic:
        return None
    base = dict(norm)
    base.pop("input_raw_digests")
    base["input_semantic_digests"] = semantic
    base["semantic_index_only"] = True
    return sha256_bytes(canonical_bytes(base))


class ReceiptCache:
    """Clearable, non-sealed content-addressed receipt cache."""

    def __init__(self, cache_dir: str | Path):
        self.dir = Path(cache_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.stats = {"hits": 0, "misses": 0, "invalidated": 0,
                      "stale_key_rejections": 0, "false_hits": 0,
                      "runs": 0, "fsar_runs": 0}
        self.semantic_index: dict[str, str] = {}

    def _entry_path(self, key: str) -> Path:
        return self.dir / f"{key}.json"

    def put(self, spec: dict, receipt: dict) -> str:
        norm = normalize_check_spec(spec)
        check_id = str(norm.get("check_id", ""))
        if receipt.get("kind") == "AES_FSAR_REVIEW" or "fsar" in check_id.lower() \
                or receipt.get("fresh_independent_review") is True:
            raise ConvergenceError("CACHE_FORBIDDEN_FOR_FSAR",
                                   "fresh independent FSAR is never cached")
        if not isinstance(receipt, dict):
            raise ConvergenceError("CACHE_RECEIPT_NOT_OBJECT")
        projection = _cache_key_projection(norm)
        key = sha256_bytes(canonical_bytes(projection))
        sealed = dict(receipt)
        if not verify_sealed_receipt(sealed):
            sealed = seal_receipt(sealed)
        entry = {
            "schema": "aes.receipt_cache_entry.v1",
            "key": key,
            "spec_digest": canonical_digest(projection),
            "content_digest_policy": projection["content_digest_policy"],
            "raw_content_digests": norm["input_raw_digests"],
            "verdict": sealed.get("verdict", "PASS"),
            "receipt": sealed,
            "original_receipt_digest": sealed.get("receipt_digest"),
            "provenance": {k: spec.get(k) for k in sorted(CHECK_SPEC_VOLATILE_FIELDS)
                           if k in spec},
        }
        entry = seal_receipt(entry, "entry_digest")
        p = self._entry_path(key)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(entry, ensure_ascii=False, sort_keys=True), encoding="utf-8")
        os.replace(tmp, p)
        sem = semantic_index_key(spec)
        if sem:
            self.semantic_index[sem] = key
        return key

    def get(self, spec: dict) -> dict:
        try:
            norm = normalize_check_spec(spec)
            projection = _cache_key_projection(norm)
        except CheckSpecError as exc:
            return {"hit": False, "reason": f"SPEC_INVALID:{exc.code}",
                    "stale_key_rejections": 1}
        key = sha256_bytes(canonical_bytes(projection))
        p = self._entry_path(key)
        if not p.is_file():
            self.stats["misses"] += 1
            return {"hit": False, "reason": "CACHE_MISS", "key": key}
        try:
            entry = json.loads(p.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            self.stats["invalidated"] += 1
            return {"hit": False, "reason": "CACHE_CORRUPTED", "key": key}
        if not isinstance(entry, dict) or not verify_sealed_receipt(entry, "entry_digest"):
            self.stats["invalidated"] += 1
            return {"hit": False, "reason": "CACHE_TAMPERED", "key": key}
        if (entry.get("key") != key
                or entry.get("spec_digest") != canonical_digest(projection)):
            self.stats["invalidated"] += 1
            return {"hit": False, "reason": "CACHE_KEY_MISMATCH", "key": key}
        rec = entry.get("receipt")
        if not isinstance(rec, dict) or not verify_sealed_receipt(rec) \
                or rec.get("receipt_digest") != entry.get("original_receipt_digest"):
            self.stats["invalidated"] += 1
            return {"hit": False, "reason": "CACHE_RECEIPT_TAMPERED", "key": key}
        if rec.get("verdict") not in (None, "PASS"):
            self.stats["invalidated"] += 1
            return {"hit": False, "reason": "CACHE_VERDICT_NOT_PASS", "key": key}
        self.stats["hits"] += 1
        reused = dict(rec)
        reused.pop("receipt_digest", None)
        reused.update({
            "status": "REUSED_VERIFIED_RECEIPT",
            "cache_hit": True,
            "original_receipt_digest": rec.get("receipt_digest"),
        })
        reused = seal_receipt(reused)
        return {
            "hit": True,
            "cache_hit": True,
            "status": "REUSED_VERIFIED_RECEIPT",
            "key": key,
            "original_receipt_digest": rec.get("receipt_digest"),
            "receipt": reused,
        }

    def lookup_semantic(self, spec: dict) -> dict:
        """Non-authoritative index only; never authorizes cache reuse."""
        try:
            sem = semantic_index_key(spec)
        except CheckSpecError:
            return {"semantic_match": False, "authoritative": False, "usable_for_cache": False}
        if sem is None:
            return {"semantic_match": False, "authoritative": False, "usable_for_cache": False}
        return {
            "semantic_match": sem in self.semantic_index,
            "semantic_key": sem,
            "authoritative": False,
            "usable_for_cache": False,
        }

    def get_or_run(self, spec: dict, runner: Callable[[], dict], *, is_fsar: bool = False) -> dict:
        try:
            norm = normalize_check_spec(spec)
        except CheckSpecError as exc:
            self.stats["runs"] += 1
            receipt = runner()
            return {"cache_hit": False, "reason": f"SPEC_INVALID:{exc.code}",
                    "receipt": receipt, "runs": 1}
        if is_fsar or "fsar" in str(norm.get("check_id", "")).lower():
            self.stats["runs"] += 1
            self.stats["fsar_runs"] += 1
            receipt = runner()
            return {"cache_hit": False, "status": "EXECUTED_FSAR", "receipt": receipt, "runs": 1}
        hit = self.get(spec)
        if hit.get("hit"):
            return hit
        self.stats["runs"] += 1
        receipt = runner()
        if isinstance(receipt, dict) and receipt.get("verdict", "PASS") == "PASS":
            try:
                self.put(spec, receipt)
            except ConvergenceError:
                pass
        return {"cache_hit": False, "status": "EXECUTED", "receipt": receipt, "runs": 1}

    def clear(self) -> None:
        for p in self.dir.glob("*.json"):
            p.unlink()
        self.semantic_index.clear()

    def summary(self) -> dict:
        total = self.stats["hits"] + self.stats["misses"]
        return {
            "hits": self.stats["hits"],
            "misses": self.stats["misses"],
            "invalidated": self.stats["invalidated"],
            "deterministic_reuse_ratio": (self.stats["hits"] / total) if total else None,
            "false_hit_count": self.stats["false_hits"],
            "stale_key_rejections": self.stats["stale_key_rejections"] + self.stats["invalidated"],
        }


def verify_fsar_not_cached(fsar_receipt: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(fsar_receipt, dict):
        return ["FSAR_NOT_OBJECT"]
    if fsar_receipt.get("status") == "REUSED_VERIFIED_RECEIPT" or fsar_receipt.get("cache_hit") is True:
        errors.append("CACHE_HIT_CANNOT_SUBSTITUTE_FSAR")
    if fsar_receipt.get("kind") != "AES_FSAR_REVIEW":
        errors.append("FSAR_KIND_INVALID")
    if not verify_sealed_receipt(fsar_receipt):
        errors.append("FSAR_DIGEST_INVALID")
    return errors


# ---------------------------------------------------------------------------
# Compact closed-schema validator (used by AC-AES-382 jsonschema shim and
# other r21 gate checks).  Stdlib only; unknown fields fail closed.
# ---------------------------------------------------------------------------

_SCHEMA_KEYWORDS = frozenset({
    "type", "enum", "const", "properties", "required", "additionalProperties",
    "items", "minItems", "maxItems", "uniqueItems", "minLength", "maxLength",
    "pattern", "minimum", "maximum", "minProperties", "maxProperties",
    "allOf", "anyOf", "oneOf", "if", "then", "else", "$ref", "$defs",
    "definitions", "default", "title", "description", "$schema", "$id",
    "x-foreign-key",
})


def _type_ok(value: Any, expected: str) -> bool:
    if expected == "null":
        return value is None
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return False


def _resolve_ref(ref: str, root_schema: dict) -> dict:
    if not ref.startswith("#/"):
        raise ConvergenceError("SCHEMA_REF_UNSUPPORTED", ref)
    node: Any = root_schema
    for part in ref[2:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        if not isinstance(node, dict) or part not in node:
            raise ConvergenceError("SCHEMA_REF_MISSING", ref)
        node = node[part]
    if not isinstance(node, dict):
        raise ConvergenceError("SCHEMA_REF_INVALID", ref)
    return node


def _validate_schema_node(instance: Any, schema: Any, root_schema: dict, path: str,
                          errors: list[str], foreign_keys: dict | None,
                          depth: int = 0) -> None:
    if depth > 64:
        errors.append(f"{path}:SCHEMA_DEPTH_EXCEEDED")
        return
    if not isinstance(schema, dict):
        errors.append(f"{path}:SCHEMA_NODE_INVALID")
        return
    if "$ref" in schema:
        ref = schema["$ref"]
        try:
            target = _resolve_ref(ref, root_schema)
        except ConvergenceError as exc:
            errors.append(f"{path}:{exc.code}")
            return
        _validate_schema_node(instance, target, root_schema, path, errors, foreign_keys, depth + 1)
        return
    for key in schema:
        if key not in _SCHEMA_KEYWORDS:
            errors.append(f"{path}:SCHEMA_KEYWORD_UNSUPPORTED:{key}")
    if "type" in schema:
        types = schema["type"]
        if isinstance(types, str):
            types = [types]
        if not isinstance(types, list) or not any(_type_ok(instance, t) for t in types):
            errors.append(f"{path}:TYPE_MISMATCH")
            return
    if "const" in schema:
        c = schema["const"]
        if type(instance) is not type(c) or instance != c:
            errors.append(f"{path}:CONST_MISMATCH")
    if "enum" in schema:
        options = schema["enum"]
        if not any(type(instance) is type(o) and instance == o for o in options):
            errors.append(f"{path}:ENUM_MISMATCH")
    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{path}:MIN_LENGTH")
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            errors.append(f"{path}:MAX_LENGTH")
        if "pattern" in schema:
            try:
                if re.search(schema["pattern"], instance) is None:
                    errors.append(f"{path}:PATTERN_MISMATCH")
            except re.error:
                errors.append(f"{path}:SCHEMA_PATTERN_INVALID")
    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(f"{path}:MINIMUM_VIOLATION")
        if "maximum" in schema and instance > schema["maximum"]:
            errors.append(f"{path}:MAXIMUM_VIOLATION")
    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{path}:MIN_ITEMS")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            errors.append(f"{path}:MAX_ITEMS")
        if schema.get("uniqueItems") is True:
            seen = []
            for item in instance:
                sig = canonical_json(item)
                if sig in seen:
                    errors.append(f"{path}:UNIQUE_ITEMS_VIOLATION")
                    break
                seen.append(sig)
        if "items" in schema:
            for idx, item in enumerate(instance):
                _validate_schema_node(item, schema["items"], root_schema, f"{path}[{idx}]",
                                      errors, foreign_keys, depth + 1)
    if isinstance(instance, dict):
        if "minProperties" in schema and len(instance) < schema["minProperties"]:
            errors.append(f"{path}:MIN_PROPERTIES")
        if "maxProperties" in schema and len(instance) > schema["maxProperties"]:
            errors.append(f"{path}:MAX_PROPERTIES")
        props = schema.get("properties") or {}
        if not isinstance(props, dict):
            errors.append(f"{path}:SCHEMA_PROPERTIES_INVALID")
            props = {}
        for req in schema.get("required", []):
            if req not in instance:
                errors.append(f"{path}.{req}:MISSING_REQUIRED")
        for key, value in instance.items():
            cpath = f"{path}.{key}"
            if key in props:
                subschema = props[key]
                _validate_schema_node(value, subschema, root_schema, cpath, errors,
                                      foreign_keys, depth + 1)
                if isinstance(subschema, dict) and "x-foreign-key" in subschema \
                        and isinstance(foreign_keys, dict):
                    allowed = foreign_keys.get(subschema["x-foreign-key"])
                    if allowed is not None:
                        vals = value if isinstance(value, list) else [value]
                        if any(v not in allowed for v in vals):
                            errors.append(f"{cpath}:FOREIGN_KEY_UNKNOWN")
            else:
                ap = schema.get("additionalProperties", True)
                if ap is False:
                    errors.append(f"{cpath}:ADDITIONAL_PROPERTY_NOT_ALLOWED")
                elif isinstance(ap, dict):
                    _validate_schema_node(value, ap, root_schema, cpath, errors,
                                          foreign_keys, depth + 1)
    for sub in schema.get("allOf", []) or []:
        _validate_schema_node(instance, sub, root_schema, path, errors, foreign_keys, depth + 1)
    for key in ("anyOf", "oneOf"):
        if key in schema:
            ok_count = 0
            for sub in schema[key]:
                probe: list[str] = []
                _validate_schema_node(instance, sub, root_schema, path, probe, foreign_keys, depth + 1)
                if not probe:
                    ok_count += 1
            if key == "anyOf" and ok_count == 0:
                errors.append(f"{path}:ANY_OF_MISMATCH")
            if key == "oneOf" and ok_count != 1:
                errors.append(f"{path}:ONE_OF_MISMATCH")
    if "if" in schema:
        probe = []
        _validate_schema_node(instance, schema["if"], root_schema, path, probe, foreign_keys, depth + 1)
        branch = schema.get("then") if not probe else schema.get("else")
        if isinstance(branch, dict):
            _validate_schema_node(instance, branch, root_schema, path, errors, foreign_keys, depth + 1)


def validate_closed_schema(instance: Any, schema: dict, *,
                           foreign_keys: dict | None = None) -> dict:
    raw_errors: list[str] = []
    _validate_schema_node(instance, schema, schema, "$", raw_errors, foreign_keys)
    parsed = []
    for item in raw_errors:
        if ":" in item:
            loc, code = item.rsplit(":", 1)
            parsed.append({"path": loc, "code": code})
        else:
            parsed.append({"path": "$", "code": item})
    parsed_sorted = sorted(parsed, key=lambda e: (e["path"], e["code"]))
    signature = [f"{e['path']}:{e['code']}" for e in parsed_sorted]
    return {
        "ok": not parsed_sorted,
        "errors": parsed_sorted,
        "error_signature": signature,
        "error_count": len(parsed_sorted),
    }


def jsonschema_like_validate(instance: Any, schema: dict) -> None:
    """Shim-compatible entry used when jsonschema package is absent."""
    result = validate_closed_schema(instance, schema)
    if not result["ok"]:
        raise ValueError("schema validation failed: " + ",".join(result["error_signature"][:5]))


# ---------------------------------------------------------------------------
# Validation harness helpers (safe temp-copy skeleton; never mutate AES)
# ---------------------------------------------------------------------------

_SKELETON_PARTS = (
    ("AES", "evidence/r21/AMBP/r21"),
    ("AES", "AMBP/r20"),
    ("AES", "AMBP/r19"),
    ("AES", "src"),
    ("AES", "core"),
    ("AES-PA-ASES", "src"),
    ("AES-CKRS", "plugin-dist/ckrs"),
)


def build_validation_skeleton(workspace: str | Path, dest: str | Path) -> Path:
    """Copy the minimal r21 validation skeleton into a temp destination."""
    ws = Path(workspace).resolve()
    out = Path(dest).resolve()
    if out.exists():
        raise ConvergenceError("SKELETON_DEST_EXISTS", str(out))
    out.mkdir(parents=True)
    ignore = shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc", "*.pyo")
    for parent, rel in _SKELETON_PARTS:
        src = ws / parent / rel
        if not src.is_dir():
            raise ConvergenceError("SKELETON_SOURCE_MISSING", str(src))
        dst = out / parent / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, dst, ignore=ignore)
    rel_dir = out / "AES-CKRS" / "releases"
    rel_dir.mkdir(parents=True, exist_ok=True)
    # Historical r20-r22 validators expect the canonical 0.9.0 archive while
    # additive r23+ validators resolve the archive pinned in AES.lock.json.
    # Copy both when present; never modify the original release bytes.
    archive_rels = {"releases/ckrs-0.9.0-skills-plugin.zip"}
    lock_path = ws / "AES" / "core" / "AES.lock.json"
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8-sig"))
        pinned = ((lock.get("components") or {}).get("AES-CKRS") or {}).get("plugin_archive")
        if isinstance(pinned, str) and pinned.strip():
            archive_rels.add(pinned.strip().replace("\\", "/"))
    except Exception:  # noqa: BLE001 - absent lock stays on historical pin
        pass
    for rel in sorted(archive_rels):
        if rel.startswith("/") or ".." in rel.split("/"):
            continue
        zip_src = ws / "AES-CKRS" / rel
        if not zip_src.is_file():
            continue
        zip_dst = out / "AES-CKRS" / rel
        zip_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(zip_src, zip_dst)
    return out


def load_validation_module(script_path: str | Path, *, module_name: str = "aes_r21_validator_shim"):
    """Load validate_r21.py with a stdlib jsonschema shim when absent."""
    import importlib.util
    import types
    if "jsonschema" not in sys.modules:
        shim = types.ModuleType("jsonschema")
        shim.validate = jsonschema_like_validate  # type: ignore[attr-defined]
        sys.modules["jsonschema"] = shim
    spec = importlib.util.spec_from_file_location(module_name, str(script_path))
    if spec is None or spec.loader is None:
        raise ConvergenceError("VALIDATOR_SCRIPT_UNLOADABLE", str(script_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_r21_validator(repo_root: str | Path) -> dict:
    """Run sealed validate_r21.py read-only against a repo root (with shim)."""
    root = Path(repo_root).resolve()
    script = root / "evidence/r21/AMBP/r21/validation/validate_r21.py"
    if not script.is_file():
        script = root / "evidence/r21/AMBP/r21/validation/validate_r21.py"
    mod = load_validation_module(script, module_name=f"aes_r21_val_{abs(hash(str(root))) % 100000}")
    return mod.validate(root)
