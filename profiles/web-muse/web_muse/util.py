"""Standard-library helpers for the web-muse profile."""

from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path


PROFILE_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = PROFILE_DIR.parents[1]
DEFAULT_CKRS_CLI = REPO_ROOT / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
DEFAULT_POLICY = (
    REPO_ROOT / "plugin-dist" / "ckrs" / "config" / "ckrs"
    / "knowledge" / "connectors" / "u1-policy.json"
)
DEFAULT_BRIDGE_CLI = PROFILE_DIR / "bridge" / "ckrs_bridge.py"
STATIC_DIR = PROFILE_DIR / "static"
PROFILE_MANIFEST = PROFILE_DIR / "profile.json"

BRIDGE_RETRIEVAL_LABEL = "BRIDGE_RETRIEVAL_NOT_CKRS_U1"
PROFILE_RELEASE_STATUS = "OWNER_AUTHORIZED_AVAILABLE_PROFILE"
FORMAL_RELEASE = "OWNER_AUTHORIZED_PROFILE_RELEASE"
RELEASE_CLASS = "OWNER_AUTHORIZED_AVAILABLE_PROFILE"
BASE_CORE_PRIMARY_STATUS = "PRIMARY_UNCHANGED"
PROFILE_PLACEMENT = "ADDITIVE_PROFILE_NOT_PRIMARY"

STAGES = (
    ("brief", "Brief 研究啟動"),
    ("discovery", "Discovery 候選來源"),
    ("approval", "Approval 批准留痕"),
    ("fetch", "Fetch 抓取快照"),
    ("grading", "Grading 證據分級"),
    ("delivery", "Delivery 交付下載"),
)


class WebMuseError(RuntimeError):
    def __init__(self, code: str, message: str, status_code: int = 400):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.status_code = status_code


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def canonical_sha256(obj) -> str:
    data = json.dumps(
        obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return sha256_bytes(data)


def canonical_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def atomic_write_bytes(path: Path, data: bytes) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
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
    return atomic_write_bytes(path, (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def write_text_atomic(path: Path, text: str) -> Path:
    return atomic_write_bytes(path, text.encode("utf-8"))


def append_event(task_dir: Path, event: str, **fields) -> dict:
    task_dir = Path(task_dir)
    task_dir.mkdir(parents=True, exist_ok=True)
    record = {"at": utc_now(), "event": event, **fields}
    with (task_dir / "events.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def new_task_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return f"task-{stamp}-{uuid.uuid4().hex[:8]}"


def normalize_host(value) -> str:
    """Validate/normalize one exact DNS hostname; never accept IP literals."""
    if not isinstance(value, str):
        raise WebMuseError("HOST_INVALID", "host must be a string", 400)
    host = value.strip().lower().rstrip(".")
    if not host or len(host) > 253 or any(ord(c) < 33 or ord(c) == 127 for c in host):
        raise WebMuseError("HOST_INVALID", f"invalid host: {value!r}", 400)
    literal = host.strip("[]")
    try:
        ipaddress.ip_address(literal)
    except ValueError:
        pass
    else:
        raise WebMuseError("IP_LITERAL_HOST_FORBIDDEN", host, 400)
    if (host in {"localhost", "metadata.google.internal"}
            or host.endswith((".localhost", ".local", ".internal", ".home.arpa"))):
        raise WebMuseError("LOCAL_HOST_FORBIDDEN", host, 400)
    labels = host.split(".")
    if not (2 <= len(labels) <= 127):
        raise WebMuseError("HOST_INVALID", host, 400)
    for label in labels:
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label):
            raise WebMuseError("HOST_INVALID", host, 400)
    return host


def normalize_hosts(values) -> list[str]:
    if values is None:
        return []
    if isinstance(values, str):
        values = re.split(r"[\s,;]+", values)
    if not isinstance(values, list):
        raise WebMuseError("HOSTS_INVALID", "authorized_hosts must be a list or string", 400)
    out = []
    for raw in values:
        if raw is None or str(raw).strip() == "":
            continue
        host = normalize_host(str(raw))
        if host not in out:
            out.append(host)
    return out


def host_authorized(host, authorized_hosts) -> tuple[bool, str | None, str | None]:
    """U1: exact host or subdomain of an authorized root (www-insensitive).

    Returns (within, matched_authorized_root, basis). Ledger callers record
    basis so inheritance is auditable, never silent.
    """
    try:
        h = normalize_host(str(host))
    except WebMuseError:
        return False, None, None
    for raw in authorized_hosts or []:
        try:
            root = normalize_host(str(raw))
        except WebMuseError:
            continue
        bare = root[4:] if root.startswith("www.") else root
        if h == root:
            return True, root, "EXACT_HOST"
        if h == bare or h == "www." + bare:
            return True, root, "WWW_NORMALIZED"
        if h.endswith("." + bare):
            return True, root, "SUBDOMAIN_INHERITED"
    return False, None, None


def origin_group(host: str) -> str:
    host = normalize_host(host)
    return host[4:] if host.startswith("www.") else host


def safe_task_dir(data_dir: Path, task_id: str) -> Path:
    if not re.fullmatch(r"task-[A-Za-z0-9-]{8,}", str(task_id)):
        raise WebMuseError("TASK_ID_INVALID", "invalid task id", 400)
    base = Path(data_dir).resolve() / "tasks"
    path = (base / task_id).resolve()
    try:
        path.relative_to(base)
    except ValueError as exc:
        raise WebMuseError("TASK_PATH_UNSAFE", "task path escaped data dir", 400) from exc
    return path


def pick_probe_query(line_text: str) -> str:
    """Pick a deterministic non-empty substring present in the line."""
    text = str(line_text or "")
    for pattern in (
        r"[A-Za-z0-9][A-Za-z0-9._:-]{2,}",
        r"[\u3400-\u9fff]{2,}",
    ):
        m = re.search(pattern, text)
        if m:
            return m.group(0)[:120]
    stripped = text.strip()
    if stripped:
        return stripped[:120]
    return ""


def file_locator(rel_path: str, line: int) -> str:
    return f"file:{rel_path.replace(os.sep, '/')}:{int(line)}"


def md_escape_cell(value) -> str:
    return str(value if value is not None else "").replace("|", "\\|").replace("\n", " ").replace("\r", " ")
