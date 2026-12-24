"""Shared deterministic helpers: canonical JSON, digests, atomic writes, paths."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import time
from pathlib import Path


class PaAsesError(Exception):
    """Base error carrying a stable machine code and a Chinese message."""

    def __init__(self, code: str, message_zh: str, detail: str = ""):
        super().__init__(f"{code}: {message_zh}")
        self.code = code
        self.message_zh = message_zh
        self.detail = detail

    def as_dict(self) -> dict:
        out = {"code": self.code, "message_zh": self.message_zh}
        if self.detail:
            out["detail"] = self.detail
        return out


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def native_path(path) -> str:
    """Return an OS path that survives Windows MAX_PATH for deep project roots.

    Only absolute drive paths are prefixed; other platforms and short paths are
    returned unchanged so normal identity comparisons keep working.
    """
    raw = os.fspath(path)
    absolute = os.path.abspath(raw)
    if os.name == "nt" and len(absolute) >= 240 and not absolute.startswith("\\\\?\\"):
        if len(absolute) > 1 and absolute[1] == ":":
            return "\\\\?\\" + absolute
    return raw


def read_file_bytes(path: Path) -> bytes:
    with open(native_path(path), "rb") as fh:
        return fh.read()


def write_file_bytes(path: Path, data: bytes) -> None:
    os.makedirs(native_path(Path(path).parent), exist_ok=True)
    with open(native_path(path), "wb") as fh:
        fh.write(data)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(native_path(path), "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


TEXT_SUFFIXES = {".md", ".json", ".txt", ".yaml", ".yml", ".toml", ".py", ".tsv",
                 ".css", ".html", ".csv", ".ini", ".cfg"}


def normalize_text_bytes(data: bytes) -> bytes:
    """Return LF-normalized bytes for EOL-stable content hashing."""
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def sha256_lf_file(path: Path) -> str:
    data = read_file_bytes(path)
    return sha256_bytes(normalize_text_bytes(data))


def lf_size(path: Path) -> int:
    return len(normalize_text_bytes(read_file_bytes(path)))


def canonical_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=False) + "\n"


def atomic_write_bytes(path: Path, data: bytes) -> None:
    path = Path(path)
    os.makedirs(native_path(path.parent), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=native_path(path.parent), prefix=".tmp-", suffix=".part")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, native_path(path))
    finally:
        if os.path.exists(native_path(tmp)):
            os.unlink(native_path(tmp))


def atomic_write_text(path: Path, text: str) -> None:
    atomic_write_bytes(path, text.encode("utf-8"))


def write_json(path: Path, obj) -> None:
    atomic_write_text(path, dumps(obj))


def read_json(path: Path):
    # utf-8-sig tolerates a BOM written by Windows tooling without changing bytes
    with open(native_path(path), "r", encoding="utf-8-sig") as fh:
        return json.load(fh)


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime())


class PathGuard:
    """Reject absolute, UNC, drive-relative, reparse and escaping member names."""

    RESERVED = {
        "CON", "PRN", "AUX", "NUL",
        *{f"COM{i}" for i in range(1, 10)},
        *{f"LPT{i}" for i in range(1, 10)},
    }

    @classmethod
    def member_name(cls, name: str) -> str:
        if not isinstance(name, str) or not name:
            raise PaAsesError("PATH_DENIED", "路徑不可為空")
        if "\x00" in name:
            raise PaAsesError("PATH_DENIED", "路徑含不可見字元")
        if name != name.strip():
            raise PaAsesError("PATH_DENIED", "路徑前後不得有空白")
        normalized = name.replace("\\", "/")
        if normalized.startswith("/") or normalized.startswith("//"):
            raise PaAsesError("PATH_DENIED", "不接受絕對或 UNC 路徑")
        if len(normalized) > 1 and normalized[1] == ":":
            raise PaAsesError("PATH_DENIED", "不接受磁碟機路徑")
        parts = normalized.split("/")
        for part in parts:
            if part in ("", ".", ".."):
                raise PaAsesError("PATH_DENIED", "路徑片段不合法")
            stem = part.split(".")[0].upper()
            if stem in cls.RESERVED:
                raise PaAsesError("PATH_DENIED", "保留檔名不可使用")
            if any(ord(ch) < 32 for ch in part):
                raise PaAsesError("PATH_DENIED", "路徑含控制字元")
        return "/".join(parts)

    @classmethod
    def resolve_within(cls, root: Path, rel: str) -> Path:
        safe = cls.member_name(rel)
        base = root.resolve()
        target = (base / safe).resolve()
        if base != target and base not in target.parents:
            raise PaAsesError("PATH_DENIED", "路徑逃逸出允許根")
        return target


def display_basename(name: str) -> str:
    """Validate a user supplied display file name; never used as a real path."""
    if not isinstance(name, str) or not name.strip():
        raise PaAsesError("INVALID_REFERENCE", "檔名不可為空")
    if any(ch in name for ch in ("/", "\\")) or ":" in name:
        raise PaAsesError("PATH_DENIED", "檔名不可含路徑分隔符")
    if any(ord(ch) < 32 for ch in name):
        raise PaAsesError("PATH_DENIED", "檔名含控制字元")
    if name in (".", "..") or name != name.strip():
        raise PaAsesError("PATH_DENIED", "檔名不合法")
    stem = name.split(".")[0].upper()
    if stem in PathGuard.RESERVED:
        raise PaAsesError("PATH_DENIED", "保留檔名不可使用")
    return name
