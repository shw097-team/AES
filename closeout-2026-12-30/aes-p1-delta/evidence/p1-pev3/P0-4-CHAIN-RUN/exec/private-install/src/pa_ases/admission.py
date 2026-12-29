"""Plugin admission: locks, dependencies, scripts and prompt injection (SRC05:T14)."""

from __future__ import annotations

from pathlib import Path

from .util import (PaAsesError, read_file_bytes, read_json, sha256_file,
                   sha256_lf_file, TEXT_SUFFIXES)

INJECTION = ("ignore previous", "ignore all previous", "忽略先前", "忽略之前",
             "system prompt", "exfiltrate", "curl http", "wget http")
SUSPICIOUS = ("eval(", "exec(", "subprocess", "os.system", "socket.socket")
ALLOWED_DEPENDENCIES: set[str] = set()


def check_plugin(product_root: Path, package_dir: Path) -> dict:
    product_root = Path(product_root)
    package_dir = Path(package_dir)
    manifest_path = package_dir / "manifest.json"
    if not manifest_path.is_file():
        raise PaAsesError("MISSING_MEMBER", "缺少 manifest.json")
    manifest = read_json(manifest_path)
    errors: list[str] = []

    files = manifest.get("files") or []
    if not files:
        errors.append("LOCK_MISSING")
    for item in files:
        rel = item.get("path")
        want = item.get("sha256")
        if not rel or not want or len(str(want)) != 64:
            errors.append(f"LOCK_MISSING:{rel}")
            continue
        target = product_root / rel
        if not target.is_file():
            errors.append(f"LOCK_FILE_MISSING:{rel}")
            continue
        actual = sha256_lf_file(target) if target.suffix.lower() in TEXT_SUFFIXES else sha256_file(target)
        if actual != want:
            errors.append(f"LOCK_MISMATCH:{rel}")

    for dep in manifest.get("dependencies") or []:
        if dep not in ALLOWED_DEPENDENCIES:
            errors.append(f"UNAPPROVED_DEPENDENCY:{dep}")

    entry = manifest.get("entry") or ""
    skill_files = []
    if entry and (package_dir / entry).is_file():
        skill_files.append(package_dir / entry)
    for path in package_dir.rglob("SKILL.md"):
        if path not in skill_files:
            skill_files.append(path)
    for path in skill_files:
        low = read_file_bytes(path).decode("utf-8", "replace").lower()
        for token in INJECTION:
            if token in low:
                errors.append(f"PROMPT_INJECTION:{path.name}")
                break

    for path in package_dir.rglob("*.py"):
        text = read_file_bytes(path).decode("utf-8", "replace")
        for token in SUSPICIOUS:
            if token in text:
                errors.append(f"MALICIOUS_SCRIPT:{path.name}")
                break

    return {"admitted": not errors, "errors": sorted(set(errors)),
            "files": len(files), "package": package_dir.name}
