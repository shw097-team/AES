"""PA-ASES FDE Stack canonical versioned delivery/SHA256SUMS/LKG implementation."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from .v1_common import canonical_digest

CLAIM_CEILING = "TEST_ENV_ONLY"


class DeliveryError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(_lp(path).read_bytes()).hexdigest()


def _lp(path: str | Path) -> Path:
    p = Path(path)
    if os.name == "nt":
        s = str(p.resolve())
        if not s.startswith("\\\\?\\"):
            return Path("\\\\?\\" + s)
    return p


def _safe_member(name: str) -> str:
    if not isinstance(name, str) or not name:
        raise DeliveryError("UNSAFE_ARCHIVE_PATH", "空的 archive member")
    norm = name.replace("\\", "/")
    if norm.startswith("/") or (len(norm) > 1 and norm[1] == ":"):
        raise DeliveryError("UNSAFE_ARCHIVE_PATH", f"archive 絕對路徑：{name}")
    parts = PurePosixPath(norm).parts
    if any(p in ("..", "") for p in parts):
        raise DeliveryError("UNSAFE_ARCHIVE_PATH", f"archive 路徑跳脫：{name}")
    return "/".join(p for p in parts if p != ".")


def build_sha256sums(root: str | Path, out: str | Path | None = None,
                     *, exclude: tuple[str, ...] = ("SHA256SUMS.txt",)) -> str:
    base = Path(root).resolve()
    lines = []
    for path in sorted(base.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        rel = path.relative_to(base).as_posix()
        if rel in exclude:
            continue
        lines.append(f"{sha256_file(path)}  {rel}")
    text = "\n".join(lines) + ("\n" if lines else "")
    if out is not None:
        Path(out).write_text(text, encoding="utf-8")
    return text


def verify_sha256sums(sums_path: str | Path) -> dict:
    path = Path(sums_path).resolve()
    root = path.parent
    errors = []
    count = 0
    if not path.is_file():
        raise DeliveryError("SUMS_MISSING", f"缺少 SHA256SUMS：{path}")
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        parts = line.split("  ", 1)
        if len(parts) != 2 or len(parts[0]) != 64:
            errors.append(f"BAD_LINE:{lineno}")
            continue
        want, rel = parts
        try:
            _safe_member(rel)
        except DeliveryError:
            errors.append(f"UNSAFE_PATH:{rel}")
            continue
        p = root / rel
        if not p.is_file():
            errors.append(f"MISSING:{rel}")
            continue
        if sha256_file(p) != want:
            errors.append(f"MISMATCH:{rel}")
        count += 1
    return {
        "schema_version": 1,
        "kind": "AES_V1_SHA256SUMS_VERIFICATION",
        "ok": not errors,
        "files_verified": count,
        "errors": errors,
        "claim_ceiling": CLAIM_CEILING,
    }


def _extract_archive(archive: Path, target: Path) -> list[dict]:
    files = []
    try:
        with zipfile.ZipFile(archive) as zf:
            names = [n for n in zf.namelist() if not n.endswith("/")]
            for name in names:
                rel = _safe_member(name)
                dest = target / rel
                _lp(dest.parent).mkdir(parents=True, exist_ok=True)
                data = zf.read(name)
                _lp(dest).write_bytes(data)
                files.append({"path": rel, "bytes": len(data),
                              "sha256": hashlib.sha256(data).hexdigest()})
    except zipfile.BadZipFile as exc:
        raise DeliveryError("ARCHIVE_INVALID", f"ZIP 損壞：{archive}") from exc
    return sorted(files, key=lambda x: x["path"])


def install_plugin(archive: str | Path, dest_root: str | Path,
                   *, expected_version: str | None = None) -> dict:
    archive = Path(archive).resolve()
    root = Path(dest_root).resolve()
    if not archive.is_file():
        raise DeliveryError("ARCHIVE_MISSING", f"找不到 archive：{archive}")
    root.mkdir(parents=True, exist_ok=True)
    installed = root / "installed"
    lkg = root / "installed.lkg"
    archive_sha = sha256_file(archive)
    prev_receipt_path = installed / "install-receipt.json"
    prev_version = None
    prev_sha = None
    if prev_receipt_path.is_file():
        try:
            prev = json.loads(prev_receipt_path.read_text(encoding="utf-8-sig"))
            prev_version = prev.get("version")
            prev_sha = prev.get("archive_sha256")
        except Exception:  # noqa: BLE001
            prev = {}
    if installed.is_dir() and prev_sha == archive_sha and (
        expected_version is None or prev_version == expected_version
    ):
        verify = verify_install(root, expected_version=prev_version)
        return {
            "schema_version": 1,
            "kind": "AES_V1_INSTALL_RECEIPT",
            "ok": True,
            "reused": True,
            "version": prev_version,
            "archive_sha256": archive_sha,
            "install_dir": str(installed),
            "reuse_readback": verify,
            "claim_ceiling": CLAIM_CEILING,
        }
    with tempfile.TemporaryDirectory(prefix="aes-v1-install-", dir=str(root)) as td:
        extract_dir = Path(td) / "new"
        extract_dir.mkdir()
        files = _extract_archive(archive, extract_dir)
        manifest_path = extract_dir / "plugin.json"
        if not manifest_path.is_file():
            # AES release archive root is aes/plugin.json
            candidates = list(extract_dir.glob("*/plugin.json"))
            if len(candidates) == 1:
                manifest_path = candidates[0]
        if not manifest_path.is_file():
            raise DeliveryError("PLUGIN_MANIFEST_MISSING", "archive 缺少 plugin.json")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
        version = str(manifest.get("version") or "")
        if expected_version is not None and version != expected_version:
            raise DeliveryError(
                "VERSION_MISMATCH",
                f"archive version={version} expected={expected_version}",
            )
        if installed.is_dir():
            if lkg.exists():
                shutil.rmtree(lkg)
            shutil.move(str(installed), str(lkg))
        shutil.move(str(extract_dir), str(installed))
    readback = []
    for item in files:
        p = installed / item["path"]
        if not p.is_file():
            raise DeliveryError("READBACK_MISSING", f"安裝後缺檔：{item['path']}")
        actual = sha256_file(p)
        if actual != item["sha256"]:
            raise DeliveryError("READBACK_MISMATCH", f"安裝後 hash 不符：{item['path']}")
        readback.append({"path": item["path"], "sha256": actual, "ok": True})
    receipt = {
        "schema_version": 1,
        "kind": "AES_V1_INSTALL_RECEIPT",
        "ok": True,
        "version": version,
        "archive": str(archive),
        "archive_sha256": archive_sha,
        "archive_bytes": archive.stat().st_size,
        "install_dir": str(installed),
        "files": len(readback),
        "readback": readback,
        "readback_digest": canonical_digest(readback),
        "previous_version": prev_version,
        "lkg_dir": str(lkg) if lkg.is_dir() else None,
        "installed_at": _now(),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    receipt["receipt_digest"] = canonical_digest(receipt)
    _lp(installed / "install-receipt.json").write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return receipt


def verify_install(dest_root: str | Path, *, expected_version: str | None = None,
                   run_entrypoint: bool = True) -> dict:
    root = Path(dest_root).resolve()
    installed = root / "installed"
    receipt_path = installed / "install-receipt.json"
    if not receipt_path.is_file():
        raise DeliveryError("INSTALL_RECEIPT_MISSING", "install-receipt.json 不存在")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8-sig"))
    if receipt.get("kind") != "AES_V1_INSTALL_RECEIPT" or receipt.get("ok") is not True:
        raise DeliveryError("INSTALL_RECEIPT_INVALID", "install receipt 無效")
    body = {k: v for k, v in receipt.items() if k != "receipt_digest"}
    if receipt.get("receipt_digest") != canonical_digest(body):
        raise DeliveryError("INSTALL_RECEIPT_INVALID", "install receipt digest 不符")
    if expected_version is not None and receipt.get("version") != expected_version:
        raise DeliveryError("VERSION_MISMATCH", "安裝版本不符")
    checked = 0
    for item in receipt.get("readback") or []:
        p = installed / _safe_member(item["path"])
        if not _lp(p).is_file() or sha256_file(p) != item["sha256"]:
            raise DeliveryError("READBACK_MISMATCH", f"readback 不符：{item['path']}")
        checked += 1
    cli_candidates = (
        installed / "aes/scripts/aes_cli.py",
        installed / "scripts/aes_cli.py",
        installed / "runtime/scripts/aes_cli.py",
    )
    cli = next((p for p in cli_candidates if p.is_file()), cli_candidates[0])
    cli_output = None
    if run_entrypoint and cli.is_file():
        cp = subprocess.run(
            [os.sys.executable, "-B", str(cli), "version"],
            capture_output=True, text=True, timeout=30,
        )
        if cp.returncode != 0:
            raise DeliveryError("ENTRYPOINT_FAILED", cp.stderr or cp.stdout)
        cli_output = json.loads(cp.stdout)
        if cli_output.get("version") != receipt.get("version"):
            raise DeliveryError("ENTRYPOINT_VERSION_MISMATCH", str(cli_output))
    return {
        "schema_version": 1,
        "kind": "AES_V1_INSTALL_READBACK",
        "ok": True,
        "version": receipt.get("version"),
        "files_verified": checked,
        "entrypoint": cli_output,
        "claim_ceiling": CLAIM_CEILING,
    }


def rollback_install(dest_root: str | Path) -> dict:
    root = Path(dest_root).resolve()
    installed = root / "installed"
    lkg = root / "installed.lkg"
    if not lkg.is_dir():
        raise DeliveryError("LKG_MISSING", "沒有 installed.lkg 可回滾")
    failed = root / "rolled-back"
    if failed.exists():
        shutil.rmtree(failed)
    if installed.exists():
        shutil.move(str(installed), str(failed))
    shutil.move(str(lkg), str(installed))
    receipt = json.loads((installed / "install-receipt.json").read_text(encoding="utf-8-sig"))
    verification = verify_install(root, expected_version=receipt.get("version"), run_entrypoint=True)
    out = {
        "schema_version": 1,
        "kind": "AES_V1_ROLLBACK_RECEIPT",
        "ok": True,
        "rolled_back_to_version": receipt.get("version"),
        "readback": verification,
        "rolled_back_from": str(failed),
        "rolled_back_at": _now(),
        "claim_ceiling": CLAIM_CEILING,
    }
    (root / "rollback-receipt.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return out
