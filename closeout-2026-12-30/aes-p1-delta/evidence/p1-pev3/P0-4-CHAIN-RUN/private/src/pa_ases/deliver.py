"""Private distribution build, install, readback and rollback (S10)."""

from __future__ import annotations

import os
import shutil
import time
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path, PurePosixPath

from . import __version__, CORE_VERSION
from .bundle import validate_bundle
from .util import (PaAsesError, TEXT_SUFFIXES, canonical_json, native_path,
                   normalize_text_bytes, now_iso, read_json, sha256_bytes,
                   sha256_file, write_json)

MANIFEST = "dist-manifest.json"
DIST_CONTENT_SKIP = {"dist_digest", "content_digest", "created_at", "source_commit"}
PROTECTED_TARGETS = ("Documents", "Desktop", "Downloads", ".codex", ".ssh", ".aws")


def _exists(path: Path) -> bool:
    """Path.exists()/is_file() return False past MAX_PATH without the prefix.

    Delivery trees legitimately contain deep evidence paths; a false "absent"
    here either fails a good readback or, worse, skips the LKG rotation.
    """
    return os.path.exists(native_path(path))


def _is_file(path: Path) -> bool:
    """File-only counterpart of ``_exists`` (a directory is not a member)."""
    return os.path.isfile(native_path(path))


def _guard_replaceable(target: Path, *, what: str, require_dist: bool) -> Path:
    """Refuse to replace a directory that is not ours to replace.

    ``build_dist`` used to ``rmtree`` whatever ``--out`` named, so a typo or a
    variable collision could erase an unrelated directory (the same class of
    accident as the R25 ``$HOME`` near-miss).  Replacing a previous
    distribution is allowed; replacing user data is not.
    """
    resolved = Path(os.path.abspath(os.path.expanduser(os.fspath(target)))).resolve()
    home = Path.home().resolve()
    protected = {home, home.parent,
                 Path(os.environ.get("SystemRoot", r"C:\Windows")).resolve()}
    protected.update(home / name for name in PROTECTED_TARGETS)
    if len(resolved.parts) <= 1:
        raise PaAsesError("TARGET_IS_DRIVE", f"{what} 不得是磁碟根：{resolved}")
    if resolved in protected:
        raise PaAsesError("PROTECTED_PATH", f"{what} 是受保護路徑：{resolved}")
    if resolved.is_dir() and any(resolved.iterdir()):
        if require_dist and not (resolved / MANIFEST).is_file():
            raise PaAsesError(
                "NOT_A_DISTRIBUTION",
                f"{what} 非空且沒有 {MANIFEST}，拒絕覆寫：{resolved}")
    elif _exists(resolved) and not resolved.is_dir():
        raise PaAsesError("TARGET_NOT_DIRECTORY", f"{what} 不是目錄：{resolved}")
    return resolved


def _member_rel(rel) -> str:
    """A manifest member must name a file *inside* the tree it belongs to.

    ``install`` and ``verify_install`` both resolve members as ``root / rel``;
    a ``..`` or absolute component therefore pointed them at a sibling or an
    arbitrary file, so a crafted manifest could be "installed" and then
    "verified" without the file ever being inside the tree.
    """
    if not isinstance(rel, str) or not rel.strip():
        raise PaAsesError("UNSAFE_MEMBER_PATH", f"成員路徑不合法：{rel!r}")
    text = rel.replace("\\", "/")
    if text.startswith("/") or re.match(r"^[A-Za-z]:", text):
        raise PaAsesError("UNSAFE_MEMBER_PATH", f"成員路徑不得為絕對路徑：{rel!r}")
    parts = PurePosixPath(text).parts
    if not parts or any(part in ("..", "") for part in parts):
        raise PaAsesError("UNSAFE_MEMBER_PATH", f"成員路徑不得跳出根目錄：{rel!r}")
    return PurePosixPath(*[part for part in parts if part != "."]).as_posix()


def content_dist_digest(manifest: dict) -> str:
    """Stable distribution identity; legacy ``dist_digest`` is unchanged."""
    return sha256_bytes(canonical_json(
        {k: v for k, v in manifest.items() if k not in DIST_CONTENT_SKIP}).encode("utf-8"))


def _seal_receipt(doc: dict) -> dict:
    body = {k: v for k, v in doc.items() if k != "receipt_digest"}
    doc["receipt_digest"] = sha256_bytes(canonical_json(body).encode("utf-8"))
    return doc


def verify_install_receipt(dest: Path, expected_dist_digest: str | None = None) -> dict:
    dest = Path(dest)
    p = dest / "install-receipt.json"
    if not p.is_file():
        return {"ok": False, "problem": "INSTALL_RECEIPT_MISSING"}
    try:
        receipt = read_json(p)
    except Exception:
        return {"ok": False, "problem": "INSTALL_RECEIPT_INVALID"}
    if receipt.get("kind") != "PAASES_INSTALL_RECEIPT":
        return {"ok": False, "problem": "INSTALL_RECEIPT_KIND"}
    body = {k: v for k, v in receipt.items() if k != "receipt_digest"}
    if receipt.get("receipt_digest") != sha256_bytes(canonical_json(body).encode("utf-8")):
        return {"ok": False, "problem": "INSTALL_RECEIPT_DIGEST"}
    if expected_dist_digest is not None and receipt.get("dist_digest") != expected_dist_digest:
        return {"ok": False, "problem": "INSTALL_RECEIPT_DIST_MISMATCH"}
    readback = receipt.get("readback")
    if (not isinstance(readback, list) or not readback
            or any(not isinstance(r, dict) or r.get("ok") is not True
                   for r in readback)):
        return {"ok": False, "problem": "INSTALL_RECEIPT_READBACK"}
    tree = verify_install(dest)
    if not tree.get("ok"):
        return {"ok": False, "problem": "INSTALL_TREE_INVALID", "tree": tree}
    try:
        manifest = read_json(dest / MANIFEST)
    except Exception:  # noqa: BLE001
        return {"ok": False, "problem": "INSTALL_TREE_INVALID", "tree": tree}
    if receipt.get("dist_digest") != manifest.get("dist_digest"):
        return {"ok": False, "problem": "INSTALL_RECEIPT_DIST_MISMATCH"}
    if ("version" in manifest
            and receipt.get("version") != manifest.get("version")):
        return {"ok": False, "problem": "INSTALL_RECEIPT_VERSION_MISMATCH"}
    manifest_files = manifest.get("files")
    if not isinstance(manifest_files, list) or not manifest_files:
        return {"ok": False, "problem": "INSTALL_TREE_INVALID", "tree": tree}
    manifest_paths = []
    for item in manifest_files:
        if not isinstance(item, dict):
            return {"ok": False, "problem": "INSTALL_RECEIPT_READBACK"}
        try:
            manifest_paths.append(_member_rel(item.get("path")))
        except PaAsesError:
            return {"ok": False, "problem": "INSTALL_TREE_INVALID", "tree": tree}
    readback_paths = []
    for entry in readback:
        try:
            rel = _member_rel(entry.get("path"))
        except PaAsesError:
            return {"ok": False, "problem": "INSTALL_RECEIPT_READBACK"}
        readback_paths.append(rel)
    if (len(readback_paths) != len(set(readback_paths))
            or sorted(readback_paths) != sorted(manifest_paths)):
        return {"ok": False, "problem": "INSTALL_RECEIPT_READBACK_SET"}
    if "file_count" in receipt:
        try:
            count = int(receipt.get("file_count"))
        except (TypeError, ValueError):
            return {"ok": False, "problem": "INSTALL_RECEIPT_COUNT"}
        if (isinstance(receipt.get("file_count"), bool)
                or count != len(readback_paths)
                or count != len(manifest_paths)):
            return {"ok": False, "problem": "INSTALL_RECEIPT_COUNT"}
    return {"ok": True, "kind": "PAASES_INSTALL_RECEIPT", "version": receipt.get("version"),
            "dist_digest": receipt.get("dist_digest"), "receipt_digest": receipt.get("receipt_digest"),
            "file_count": len(readback)}


def _rename(src: Path, dst: Path, attempts: int = 40) -> None:
    """Rename with bounded retries for transient Windows handle locks."""
    for index in range(attempts):
        try:
            os.replace(native_path(src), native_path(dst))
            return
        except PermissionError:
            if index == attempts - 1:
                raise
            time.sleep(0.05)


def _rmtree(path: Path, attempts: int = 40) -> None:
    for index in range(attempts):
        try:
            shutil.rmtree(native_path(path))
            return
        except OSError:
            if index == attempts - 1:
                raise
            time.sleep(0.05)


def _copy_tree(src_dir: Path, dst_dir: Path) -> None:
    """Copy a tree with long-path-safe mkdir/write (Windows MAX_PATH)."""
    src_dir = Path(src_dir)
    dst_dir = Path(dst_dir)
    Path(native_path(dst_dir)).mkdir(parents=True, exist_ok=True)
    for item in src_dir.rglob("*"):
        rel = item.relative_to(src_dir)
        target = dst_dir / rel
        if item.is_dir():
            Path(native_path(target)).mkdir(parents=True, exist_ok=True)
            continue
        Path(native_path(target.parent)).mkdir(parents=True, exist_ok=True)
        Path(native_path(target)).write_bytes(item.read_bytes())


def _target_version(product_root: Path) -> str:
    """Version of the tree being packaged, not of the tool doing the build.

    A self-hosting build runs vN's code against the vN+1 tree; using the
    executing module's ``__version__`` would label vN+1 as vN.
    """
    pyproject = product_root / "pyproject.toml"
    if not _is_file(pyproject):
        # A bare fixture tree has no metadata; the executing version is the
        # only available label.  A tree that *has* pyproject.toml must declare
        # a valid [project].version, or the build fails loudly.
        return __version__
    try:
        import tomllib
        data = tomllib.loads(pyproject.read_text(encoding="utf-8", errors="strict"))
    except Exception as exc:
        raise PaAsesError("TARGET_PYPROJECT_INVALID",
                          f"無法解析 {pyproject}：{exc}") from exc
    project = data.get("project") if isinstance(data, dict) else None
    version = project.get("version") if isinstance(project, dict) else None
    if not isinstance(version, str) or not re.fullmatch(
            r"\d+\.\d+(\.\d+)*([-+][0-9A-Za-z.\-+]+)?", version.strip()):
        raise PaAsesError(
            "TARGET_VERSION_UNKNOWN",
            f"{pyproject} 沒有合法的 [project].version（得到 {version!r}）")
    return version.strip()


def _target_core_version(product_root: Path) -> str:
    manifest = product_root / "core" / "manifest.json"
    if _is_file(manifest):
        try:
            value = read_json(manifest).get("core_version")
        except Exception as exc:
            raise PaAsesError("TARGET_CORE_MANIFEST_INVALID",
                              f"無法讀取 {manifest}：{exc}") from exc
        if not isinstance(value, str) or not value.strip():
            raise PaAsesError(
                "TARGET_CORE_VERSION_UNKNOWN",
                f"{manifest} 缺少 core_version")
        return value.strip()
    return CORE_VERSION


def build_dist(product_root: Path, out_dir: Path, source_commit: str | None = None) -> dict:
    product_root = Path(product_root)
    out_dir = Path(out_dir)
    if not any((product_root / name).is_dir() for name in ("core", "src", "delivery")):
        raise PaAsesError("NO_DISTRIBUTION_CONTENT",
                          f"{product_root} 沒有 core/src/delivery，拒絕產生空發行包")
    root_resolved = product_root.resolve()
    target = _guard_replaceable(out_dir, what="--out", require_dist=True)
    if target == root_resolved or target in root_resolved.parents:
        raise PaAsesError("OUT_DIR_CONTAINS_PRODUCT",
                          f"--out 是產品根或其上層，拒絕覆寫：{target}")
    if _exists(out_dir):
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    included = []
    for rel_root in ("core", "src", "delivery"):
        src = product_root / rel_root
        if not _exists(src):
            continue
        for path in sorted(src.rglob("*")):
            if not path.is_file():
                continue
            if "__pycache__" in path.parts:
                continue
            rel = path.relative_to(product_root).as_posix()
            # Tests are development artefacts, not product payload; shipping
            # them also pushes deep install paths past the Windows limit.
            if rel.startswith("delivery/tools/tests/") or rel.endswith(".pyc"):
                continue
            dst = out_dir / rel
            Path(native_path(dst.parent)).mkdir(parents=True, exist_ok=True)
            Path(native_path(dst)).write_bytes(_normalize_member(path, path.read_bytes()))
            included.append({"path": rel, "sha256": sha256_file(dst), "bytes": dst.stat().st_size})
    # User-facing launchers referenced by START-HERE.md must exist in the
    # installed distribution, not only in the source checkout.
    for path in sorted((product_root / "scripts").glob("*.ps1")):
        rel = path.relative_to(product_root).as_posix()
        dst = out_dir / rel
        Path(native_path(dst.parent)).mkdir(parents=True, exist_ok=True)
        Path(native_path(dst)).write_bytes(_normalize_member(path, path.read_bytes()))
        included.append({"path": rel, "sha256": sha256_file(dst), "bytes": dst.stat().st_size})
    manifest = {
        "schema_version": 1,
        "product": "PA-ASES GPT 首版",
        "version": _target_version(product_root),
        "core_version": _target_core_version(product_root),
        "files": included,
        "file_count": len(included),
        "created_at": now_iso(),
    }
    if source_commit is not None:
        if not isinstance(source_commit, str) or not re.fullmatch(
                r"[0-9a-f]{40}", source_commit):
            raise PaAsesError("BAD_SOURCE_COMMIT", "來源 commit 必須是 40 位十六進位")
        manifest["source_commit"] = source_commit
    manifest["content_digest"] = content_dist_digest(manifest)
    manifest["dist_digest"] = sha256_bytes(canonical_json(manifest).encode("utf-8"))
    if not included:
        raise PaAsesError("EMPTY_DISTRIBUTION", "發行包 0 個成員，拒絕寫出")
    write_json(out_dir / MANIFEST, manifest)
    return manifest


RELEASE_CLASSES = {"candidate", "scoped", "full"}
PACKAGE_MANIFEST = "manifest.json"
DIST_TEXT_EXTRA = {".ps1", ".patch", ".sh", ".bat", ".cmd"}
DIST_TEXT_NAMES = {"LICENSE", "NOTICE"}


def _normalize_member(path: Path, data: bytes) -> bytes:
    """Normalize text-like distribution members for host-stable identity."""
    if (path.suffix.lower() in TEXT_SUFFIXES
            or path.suffix.lower() in DIST_TEXT_EXTRA
            or path.name in DIST_TEXT_NAMES):
        return normalize_text_bytes(data)
    return data


def _check_release_gate(manifest: dict, gate: dict | None, release_class: str) -> dict:
    """Validate the distribution against a trusted release gate (r2 §5.6.3).

    R38: the release class used to be whatever the caller typed.  A hand-written
    ``{"phase": "FINAL", "verdict": "ADMIT"}`` file minted ``formal: true`` for a
    full install, and a scoped admission could be replayed as a full one.  The
    gate now has to be a sealed ``RELEASE_GATE_VERDICT`` whose class matches the
    install, whose distribution is this exact build, and (for full) whose
    prequalification denominator is the frozen 291.
    """
    if release_class == "candidate":
        return {"release_class": release_class, "formal": False,
                "gate_subject": None, "gate_checked": False}
    source_commit = manifest.get("source_commit")
    if not isinstance(source_commit, str) or not source_commit:
        raise PaAsesError("SOURCE_COMMIT_MISSING",
                          "正式/限域安裝需要可綁定的來源 commit")
    if gate is None:
        raise PaAsesError("RELEASE_GATE_MISSING", "安裝需要可信釋出閘門")
    if gate.get("verdict") != "ADMIT" or gate.get("releasable") is not True:
        raise PaAsesError("RELEASE_GATE_NOT_ADMIT", "釋出閘門未 ADMIT")
    if gate.get("subject") != source_commit:
        raise PaAsesError("RELEASE_GATE_SUBJECT", "閘門 subject 與發行來源不同件")
    if gate.get("phase") != "FINAL":
        raise PaAsesError("RELEASE_GATE_PHASE",
                          "正式/限域安裝只接受 FINAL 相位閘門")
    if gate.get("kind") != "RELEASE_GATE_VERDICT":
        raise PaAsesError("RELEASE_GATE_KIND",
                          "釋出閘門不是 release_gate 產生的 verdict")
    body = {k: v for k, v in gate.items() if k != "gate_digest"}
    if gate.get("gate_digest") != sha256_bytes(canonical_json(body).encode("utf-8")):
        raise PaAsesError("RELEASE_GATE_UNSEALED",
                          "釋出閘門缺少正確封印（不得手寫或改寫）")
    claimed_class = gate.get("release_class")
    if claimed_class not in RELEASE_CLASSES - {"candidate"}:
        raise PaAsesError("RELEASE_GATE_CLASS_UNBOUND",
                          "釋出閘門沒有綁定 release class")
    if claimed_class != release_class:
        raise PaAsesError("RELEASE_GATE_CLASS_MISMATCH",
                          f"閘門為 {claimed_class}，不得當作 {release_class} 安裝")
    if not gate.get("scope"):
        raise PaAsesError("SCOPED_SCOPE_MISSING", "限域安裝需明示 scope")
    bound_digest = gate.get("dist_digest")
    if not isinstance(bound_digest, str) or len(bound_digest) != 64:
        raise PaAsesError("RELEASE_GATE_DIST_UNBOUND",
                          "釋出閘門未綁定發行包 digest")
    if bound_digest != manifest.get("dist_digest"):
        raise PaAsesError("RELEASE_GATE_DIST_MISMATCH",
                          "閘門綁定的發行包與本次安裝不同件")
    if release_class == "full":
        prequal = gate.get("full_prequal")
        if not isinstance(prequal, dict) or prequal.get("cases") != 291:
            raise PaAsesError("RELEASE_GATE_FULL_UNPROVEN",
                              "full 安裝需要 291 案 prequal 證據")
        pinned = prequal.get("case_set_sha256")
        if not isinstance(pinned, str) or len(pinned) != 64:
            raise PaAsesError("RELEASE_GATE_FULL_UNPROVEN",
                              "full prequal 未綁定案集 digest")
    # A sealed ADMIT is still only evidence for a bounded window.  Without this
    # check the same verdict could be replayed forever (or stamped in the
    # future), which is exactly the freshness binding the EP asks the delivery
    # PEP to enforce before the effect.
    evaluated = gate.get("evaluated_at")
    if not isinstance(evaluated, str) or not evaluated.strip():
        raise PaAsesError("RELEASE_GATE_UNDATED",
                          "釋出閘門缺少 evaluated_at，不得作為安裝證據")
    text = evaluated.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        evaluated_at = datetime.fromisoformat(text)
    except ValueError:
        raise PaAsesError("RELEASE_GATE_UNDATED",
                          f"evaluated_at 無法解析：{evaluated!r}")
    if evaluated_at.tzinfo is None:
        raise PaAsesError("RELEASE_GATE_UNDATED",
                          "evaluated_at 必須帶時區")
    max_age = gate.get("max_age_hours")
    if (isinstance(max_age, bool) or not isinstance(max_age, (int, float))
            or not 0 < float(max_age) <= 168):
        raise PaAsesError("RELEASE_GATE_FRESHNESS_UNBOUND",
                          "閘門未宣告有效的 max_age_hours（0<x<=168）")
    age = datetime.now(timezone.utc) - evaluated_at
    if age < -timedelta(minutes=5):
        raise PaAsesError("RELEASE_GATE_FROM_THE_FUTURE",
                          f"閘門評估時間在未來：{evaluated}")
    if age > timedelta(hours=float(max_age)):
        raise PaAsesError("RELEASE_GATE_STALE",
                          f"閘門已過期（{age.total_seconds() / 3600:.1f}h > {max_age}h）")
    return {"release_class": release_class, "formal": release_class == "full",
            "gate_subject": gate.get("subject"), "gate_checked": True,
            "gate_digest": gate.get("gate_digest"),
            "gate_scope": gate.get("scope"),
            "gate_dist_digest": bound_digest,
            "gate_evaluated_at": evaluated}


def install(dist_dir: Path, dest: Path, release_gate: dict | None = None,
            release_class: str = "candidate") -> dict:
    dist_dir = Path(dist_dir)
    manifest = read_json(dist_dir / MANIFEST)
    body = {k: v for k, v in manifest.items() if k != "dist_digest"}
    if sha256_bytes(canonical_json(body).encode("utf-8")) != manifest.get("dist_digest"):
        raise PaAsesError("DIGEST_MISMATCH", "發行包 digest 不符，拒絕安裝")
    raw_files = manifest.get("files")
    if not isinstance(raw_files, list) or not raw_files:
        raise PaAsesError("EMPTY_DISTRIBUTION", "發行包沒有成員，拒絕安裝")
    members = []
    for item in raw_files:
        if not isinstance(item, dict):
            raise PaAsesError("UNSAFE_MEMBER_PATH", f"成員格式不合法：{item!r}")
        rel = _member_rel(item.get("path"))
        if sha256_file(dist_dir / rel) != item.get("sha256"):
            raise PaAsesError("DIGEST_MISMATCH", f"發行包成員不符 {rel}")
        members.append((rel, item.get("sha256")))
    if release_class not in RELEASE_CLASSES:
        raise PaAsesError("BAD_RELEASE_CLASS", f"未知安裝類別 {release_class}")
    release = _check_release_gate(manifest, release_gate, release_class)
    dest = Path(dest)
    dest = _guard_replaceable(dest, what="--dest", require_dist=True)
    dist_resolved = dist_dir.resolve()
    if dest == dist_resolved or dest in dist_resolved.parents:
        raise PaAsesError("DEST_CONTAINS_SOURCE",
                          f"--dest 是發行包或其上層，拒絕搬移：{dest}")
    Path(native_path(dest.parent)).mkdir(parents=True, exist_ok=True)
    declared = {rel for rel, _ in members} | {MANIFEST}
    for path in dist_dir.rglob("*"):
        if _is_file(path):
            rel = path.relative_to(dist_dir).as_posix()
            if rel not in declared:
                raise PaAsesError("UNEXPECTED_MEMBER",
                                  f"發行包含未宣告成員 {rel}")
    staging = dest.parent / f".{dest.name}.stage"
    if _exists(staging):
        _rmtree(staging)
    previous = dest.parent / f"{dest.name}.lkg"
    same = False
    if _exists(dest):
        try:
            current = read_json(dest / MANIFEST)
        except Exception:
            current = {}
        if current.get("dist_digest") == manifest["dist_digest"]:
            # Re-installing the same digest must not burn the recovery point.
            # It must not *create* a fake one either: a repair reinstall of a
            # damaged tree used to rotate the damaged tree into ``.lkg``, so
            # ``rollback`` then refused the only "recovery point" it had.
            same = True
            report = verify_install(dest)
            if not report.get("ok"):
                _rename(dest, dest.parent / f"{dest.name}.corrupt-{int(time.time())}")
                same = False
        else:
            report = verify_install(dest)
            if not report.get("ok"):
                _rename(dest, dest.parent / f"{dest.name}.corrupt-{int(time.time())}")
            else:
                if _exists(previous):
                    _rmtree(previous)
                _rename(dest, previous)
    _copy_tree(dist_dir, staging)
    if _exists(dest):
        if same and _exists(previous):
            # Same digest with a recovery point: keep the older LKG.
            old = dest.parent / f".{dest.name}.old"
            if _exists(old):
                _rmtree(old)
            _rename(dest, old)
            _rename(staging, dest)
            _rmtree(old)
        else:
            if _exists(previous):
                _rmtree(previous)
            _rename(dest, previous)
            _rename(staging, dest)
    else:
        _rename(staging, dest)
    readback = []
    for rel, want in members:
        target = dest / rel
        ok = _is_file(target) and sha256_file(target) == want
        readback.append({"path": rel, "ok": ok})
    if not all(r["ok"] for r in readback):
        bad = [r["path"] for r in readback if not r["ok"]][:5]
        raise PaAsesError("STORAGE_FAILED", f"安裝讀回失敗：{bad}")
    receipt = {
        "schema_version": 1,
        "kind": "PAASES_INSTALL_RECEIPT",
        "version": manifest["version"],
        "core_version": manifest["core_version"],
        "dist_digest": manifest["dist_digest"],
        "source_commit": manifest.get("source_commit"),
        "installed_at": now_iso(),
        "dest": str(dest),
        "previous_lkg": str(previous) if _exists(previous) else None,
        "same_digest_reinstall": same,
        "readback": readback,
        "file_count": len(readback),
        **release,
    }
    _seal_receipt(receipt)
    write_json(dest / "install-receipt.json", receipt)
    return receipt


def rollback(dest: Path) -> dict:
    dest = Path(dest)
    previous = dest.parent / f"{dest.name}.lkg"
    if not _exists(previous):
        raise PaAsesError("NOT_FOUND", "沒有可回復的上一版")
    report = verify_install(previous)
    if not report.get("ok"):
        raise PaAsesError("LKG_INVALID",
                          f"LKG 校驗失敗：{report.get('problem')}")
    if not _exists(dest):
        # Interrupted install window: the LKG is still the last good tree.
        _rename(previous, dest)
        back = verify_install(dest)
        if not back.get("ok"):
            raise PaAsesError("STORAGE_FAILED", "回復讀回失敗")
        manifest = read_json(dest / MANIFEST)
        result = {"schema_version": 1, "kind": "PAASES_ROLLBACK_RECEIPT",
                  "restored_version": manifest["version"],
                  "dist_digest": manifest["dist_digest"],
                  "kept_failed": None, "at": now_iso(),
                  "readback_ok": True, "recovered_interrupted_install": True}
        _seal_receipt(result)
        write_json(dest / "rollback-receipt.json", result)
        return result
    failed = dest.parent / f"{dest.name}.failed-{int(time.time())}"
    _rename(dest, failed)
    _rename(previous, dest)
    back = verify_install(dest)
    if not back.get("ok"):
        _rename(dest, previous)
        _rename(failed, dest)
        raise PaAsesError("STORAGE_FAILED", "回復讀回失敗，已還原原安裝")
    manifest = read_json(dest / MANIFEST)
    result = {"schema_version": 1, "kind": "PAASES_ROLLBACK_RECEIPT",
              "restored_version": manifest["version"], "dist_digest": manifest["dist_digest"],
              "kept_failed": str(failed), "at": now_iso(), "readback_ok": True}
    _seal_receipt(result)
    write_json(dest / "rollback-receipt.json", result)
    return result


def verify_install(dest: Path) -> dict:
    """Re-adjudicate an installed tree against its own manifest (CTRL01:PB-G06)."""
    dest = Path(dest)
    manifest_path = dest / MANIFEST
    if not _is_file(manifest_path):
        return {"ok": False, "problem": "MANIFEST_MISSING", "version": None, "bad": []}
    try:
        manifest = read_json(manifest_path)
    except Exception:
        return {"ok": False, "problem": "MANIFEST_UNREADABLE",
                "version": None, "bad": []}
    raw_files = manifest.get("files")
    if not isinstance(raw_files, list) or not raw_files:
        return {"ok": False, "problem": "EMPTY_DISTRIBUTION",
                "version": manifest.get("version"), "bad": [], "file_count": 0}
    body = {k: v for k, v in manifest.items() if k != "dist_digest"}
    if sha256_bytes(canonical_json(body).encode("utf-8")) != manifest.get("dist_digest"):
        return {"ok": False, "problem": "MANIFEST_DIGEST",
                "version": manifest.get("version"), "bad": []}
    if "content_digest" in manifest and manifest.get("content_digest") != content_dist_digest(manifest):
        return {"ok": False, "problem": "MANIFEST_CONTENT_DIGEST",
                "version": manifest.get("version"), "bad": []}
    if "file_count" in manifest and manifest.get("file_count") != len(raw_files):
        return {"ok": False, "problem": "MANIFEST_COUNT_MISMATCH",
                "version": manifest.get("version"), "bad": []}
    bad = []
    declared = []
    seen_folded = set()
    for item in raw_files:
        try:
            rel = _member_rel(item.get("path") if isinstance(item, dict) else None)
        except PaAsesError:
            return {"ok": False, "problem": "UNSAFE_MEMBER_PATH",
                    "version": manifest.get("version"),
                    "bad": [str((item or {}).get("path") if isinstance(item, dict) else item)],
                    "file_count": len(raw_files)}
        folded = rel.casefold()
        if folded in seen_folded:
            return {"ok": False, "problem": "DUPLICATE_MEMBER",
                    "version": manifest.get("version"), "bad": [rel],
                    "file_count": len(raw_files)}
        seen_folded.add(folded)
        declared.append(rel)
        target = dest / rel
        if not _is_file(target) or sha256_file(target) != item.get("sha256"):
            bad.append(rel)
    # The installed tree must not carry undeclared payload files.  Receipts
    # written by install/rollback are control records, not distribution
    # members, and remain allowed.
    if not bad:
        allowed_control = {"install-receipt.json", "rollback-receipt.json"}
        declared_folded = {p.casefold() for p in declared}
        declared_folded.add(MANIFEST.casefold())
        for path in sorted(dest.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(dest).as_posix()
            if rel.casefold() in declared_folded:
                continue
            if rel.casefold() in {name.casefold() for name in allowed_control}:
                continue
            bad.append(rel)
        if bad:
            return {"ok": False, "problem": "UNEXPECTED_MEMBER",
                    "version": manifest.get("version"), "bad": sorted(set(bad)),
                    "file_count": len(raw_files)}
    return {"ok": not bad, "problem": None if not bad else "FILE_DIGEST",
            "version": manifest.get("version"), "bad": bad,
            "file_count": len(raw_files)}


def _package_members(package_dir: Path, product_root: Path, name: str) -> list:
    """Resolve a package manifest into (source, destination) pairs."""
    manifest = read_json(package_dir / PACKAGE_MANIFEST)
    if (manifest.get("schema_version") != 1
            or not isinstance(manifest.get("files"), list)
            or not manifest.get("files")):
        raise PaAsesError("PACKAGE_MALFORMED", f"{package_dir} 缺少 files")
    body = {k: v for k, v in manifest.items() if k != "package_digest"}
    if sha256_bytes(canonical_json(body).encode("utf-8")) != manifest.get("package_digest"):
        raise PaAsesError("DIGEST_MISMATCH", "package digest 不符，拒絕安裝")
    pairs = []
    for item in manifest["files"]:
        rel = _member_rel(item.get("path") if isinstance(item, dict) else None)
        source = product_root / rel
        if not source.is_file():
            raise PaAsesError("MISSING_MEMBER", f"package 成員不存在 {rel}")
        if sha256_file(source) != item.get("sha256"):
            raise PaAsesError("DIGEST_MISMATCH", f"package 成員不符 {rel}")
        tail = PurePosixPath(rel).name if rel.startswith("packages/") else rel
        pairs.append((source, Path(tail), item["sha256"]))
    pairs.append((package_dir / PACKAGE_MANIFEST, Path(PACKAGE_MANIFEST), None))
    return pairs


def install_package(package_dir: Path, dest_root: Path, product_root: Path,
                    lkg_root: Path | None = None) -> dict:
    """Install one private skill package (SKILL.md + manifest + referenced core).

    This is the host-side install the earlier rounds did by hand.  It verifies
    the package digest, every member digest, stages a copy, rotates the previous
    install to ``<name>.lkg`` and reads everything back.

    The previous copy goes to ``lkg_root`` (default: a sibling directory
    ``<dest_root>-lkg``), never inside ``dest_root``: a host that scans
    ``dest_root`` for skills would otherwise load the backup as a second, older
    skill.
    """
    package_dir = Path(package_dir)
    dest_root = Path(dest_root)
    product_root = Path(product_root)
    name = package_dir.name
    # The host install id keeps the established ``pa-ases-`` prefix, so a
    # reinstall rotates the previous copy instead of creating a second skill.
    install_name = f"pa-ases-{name}"
    pairs = _package_members(package_dir, product_root, name)
    dest = dest_root / install_name
    Path(native_path(dest_root)).mkdir(parents=True, exist_ok=True)
    staging = dest_root / f".{install_name}.stage"
    if _exists(staging):
        _rmtree(staging)
    staging.mkdir(parents=True)
    written = []
    for source, rel, want in pairs:
        target = staging / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        Path(native_path(target)).write_bytes(_normalize_member(source, source.read_bytes()))
        got = sha256_file(target)
        if want is not None and got != want:
            raise PaAsesError("STORAGE_FAILED", f"暫存讀回不符 {rel}")
        written.append({"path": rel.as_posix(), "sha256": got})
    previous = None
    if _exists(dest):
        lkg_dir = Path(lkg_root) if lkg_root else dest_root.parent / f"{dest_root.name}-lkg"
        Path(native_path(lkg_dir)).mkdir(parents=True, exist_ok=True)
        previous = lkg_dir / install_name
        if _exists(previous):
            _rmtree(previous)
        _rename(dest, previous)
    _rename(staging, dest)
    readback = [{"path": item["path"],
                 "ok": sha256_file(dest / item["path"]) == item["sha256"]}
                for item in written]
    if not all(r["ok"] for r in readback):
        raise PaAsesError("STORAGE_FAILED", "安裝讀回失敗")
    manifest = read_json(dest / PACKAGE_MANIFEST)
    receipt = {
        "schema_version": 1,
        "kind": "PAASES_PACKAGE_INSTALL_RECEIPT",
        "name": name,
        "install_name": install_name,
        "surface": manifest.get("surface"),
        "skills": manifest.get("skills"),
        "package_digest": manifest.get("package_digest"),
        "dest": str(dest),
        "previous_lkg": str(previous) if previous else None,
        "installed_at": now_iso(),
        "file_count": len(readback),
        "readback": readback,
        "formal": False,
        "release_class": "candidate",
    }
    write_json(dest / "install-receipt.json", receipt)
    return receipt


def verify_package(dest: Path) -> dict:
    """Re-read an installed package against its own manifest."""
    dest = Path(dest)
    manifest_path = dest / PACKAGE_MANIFEST
    if not _is_file(manifest_path):
        return {"ok": False, "problem": "MANIFEST_MISSING", "bad": []}
    manifest = read_json(manifest_path)
    body = {k: v for k, v in manifest.items() if k != "package_digest"}
    if sha256_bytes(canonical_json(body).encode("utf-8")) != manifest.get("package_digest"):
        return {"ok": False, "problem": "MANIFEST_DIGEST", "bad": []}
    bad = []
    declared = []
    seen_folded = set()
    raw_files = manifest.get("files")
    if not isinstance(raw_files, list) or not raw_files:
        return {"ok": False, "problem": "PACKAGE_MALFORMED", "bad": []}
    for item in raw_files:
        try:
            rel_s = _member_rel(item.get("path") if isinstance(item, dict) else None)
        except PaAsesError:
            return {"ok": False, "problem": "UNSAFE_MEMBER_PATH",
                    "bad": [str((item or {}).get("path") if isinstance(item, dict) else item)]}
        rel = Path(rel_s)
        tail = Path(rel.name) if rel.parts[0] == "packages" else rel
        tail_s = tail.as_posix()
        if tail_s.casefold() in seen_folded:
            return {"ok": False, "problem": "DUPLICATE_MEMBER", "bad": [tail_s]}
        seen_folded.add(tail_s.casefold())
        declared.append(tail_s)
        target = dest / tail
        if not _is_file(target) or sha256_file(target) != item["sha256"]:
            bad.append(rel_s)
    if not bad:
        declared_folded = {p.casefold() for p in declared}
        declared_folded.add(PACKAGE_MANIFEST.casefold())
        declared_folded.add("install-receipt.json".casefold())
        for path in sorted(dest.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(dest).as_posix()
            if rel.casefold() not in declared_folded:
                bad.append(rel)
        if bad:
            return {"ok": False, "problem": "UNEXPECTED_MEMBER", "bad": sorted(set(bad)),
                    "package_digest": manifest.get("package_digest"),
                    "file_count": len(raw_files)}
    return {"ok": not bad, "problem": None if not bad else "FILE_DIGEST",
            "bad": bad, "package_digest": manifest.get("package_digest"),
            "file_count": len(raw_files)}
