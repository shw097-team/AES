#!/usr/bin/env python3
"""Verify release pin, upgrade checksums, local git state and remote readback."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _within(root: Path, rel: str) -> Path | None:
    if not isinstance(rel, str) or not rel.strip():
        return None
    p = (root / rel).resolve()
    try:
        p.relative_to(root.resolve())
    except ValueError:
        return None
    return p


def _git(root: Path, *args: str) -> str:
    try:
        p = subprocess.run(["git", "-c", "core.longpaths=true", "-C", str(root), *args], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=30)
        return p.stdout.strip() if p.returncode == 0 else ""
    except Exception:  # noqa: BLE001
        return ""


def _git_ok(root: Path, *args: str) -> bool:
    try:
        p = subprocess.run(["git", "-c", "core.longpaths=true", "-C", str(root), *args], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=30)
        return p.returncode == 0
    except Exception:  # noqa: BLE001
        return False


def _evidence_only_between(root: Path, base: str, head: str) -> bool:
    """Allow post-publication evidence/manifest commits without subject drift."""
    if base == head:
        return True
    if len(base) != 40 or len(head) != 40:
        return False
    if not _git_ok(root, "merge-base", "--is-ancestor", base, head):
        return False
    try:
        p = subprocess.run(
            ["git", "-c", "core.longpaths=true", "-C", str(root),
             "diff", "--name-only", f"{base}..{head}"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    except Exception:  # noqa: BLE001
        return False
    if p.returncode != 0:
        return False
    names = [ln.strip() for ln in p.stdout.splitlines() if ln.strip()]
    # Only evidence bytes and the delivery manifest may change after the
    # tagged release commit.  Any code/test/AMBP/release drift is stale.
    return all(n == "DELIVERY-MANIFEST.json" or n.startswith("evidence/")
               for n in names)


def _find_upgrade(root: Path, version: str, zip_path: Path) -> Path | None:
    matches = []
    for d in sorted(root.glob("gpt-upgrade-*")):
        if not d.is_dir():
            continue
        candidate = d / zip_path.name
        if candidate.is_file() and sha(candidate) == sha(zip_path):
            matches.append(d)
    return matches[-1] if matches else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--readback", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    errors: list[str] = []
    pin_path = root / "core/release-pin.json"
    pin = {}
    if not pin_path.is_file():
        errors.append("RELEASE_PIN_MISSING")
    else:
        try:
            pin = json.loads(pin_path.read_text(encoding="utf-8-sig"))
        except Exception:  # noqa: BLE001
            errors.append("RELEASE_PIN_INVALID")
    zip_ref = str(pin.get("release_zip") or "")
    zip_path = _within(root, zip_ref) if zip_ref else None
    if zip_path is None or not zip_path.is_file():
        errors.append("RELEASE_ZIP_UNSAFE_OR_MISSING")
        zip_path = root / "__missing__"
    elif sha(zip_path) != pin.get("sha256") or zip_path.stat().st_size != pin.get("bytes"):
        errors.append("RELEASE_PIN_MISMATCH")
    version = str(pin.get("version") or "")
    upgrade = _find_upgrade(root, version, zip_path) if zip_path.is_file() else None
    if upgrade is None:
        errors.append("UPGRADE_BUNDLE_MISSING_OR_ZIP_MISMATCH")
    else:
        sums_path = upgrade / "SHA256SUMS.txt"
        if not sums_path.is_file():
            errors.append("SHA256SUMS_MISSING")
        else:
            for line in sums_path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                parts = line.split("  ", 1)
                if len(parts) != 2 or len(parts[0]) != 64:
                    errors.append("SHA256SUMS_INVALID")
                    continue
                digest, name = parts
                p = _within(upgrade, name)
                if p is None:
                    errors.append("SHA256SUMS_PATH_UNSAFE")
                elif not p.is_file() or sha(p) != digest:
                    errors.append(f"SHA256SUM_MISMATCH:{name}")
    readback = None
    release_status = str(pin.get("release_status") or "HOLD_NO_RELEASE")
    released = release_status.startswith("RELEASED_")
    if args.readback:
        p = Path(args.readback)
        if not p.is_file():
            errors.append("READBACK_MISSING")
        else:
            try:
                readback = json.loads(p.read_text(encoding="utf-8-sig"))
            except Exception:  # noqa: BLE001
                errors.append("READBACK_INVALID")
                readback = {}
            if not isinstance(readback, dict):
                errors.append("READBACK_NOT_OBJECT")
                readback = {}
            if readback.get("ok") is not True:
                errors.append("READBACK_NOT_OK")
            if readback.get("claim_ceiling") != "TEST_ENV_ONLY" \
                    or readback.get("host_authenticity_verified") is not False:
                errors.append("READBACK_CLAIM_BOUNDARY_INVALID")
            status = readback.get("status")
            if released:
                if status != "PUBLISHED_READBACK_MATCH":
                    errors.append("READBACK_STATUS_REQUIRED_PUBLISHED")
                if readback.get("published") is not True or readback.get("pushed") is not True:
                    errors.append("READBACK_PUBLICATION_FLAGS_INVALID")
                if not isinstance(readback.get("release_tag"), str) or \
                        readback.get("release_tag") != f"v{version}":
                    errors.append("READBACK_TAG_VERSION_MISMATCH")
                if not isinstance(readback.get("release_assets_count"), int) or \
                        readback.get("release_assets_count", 0) < 1:
                    errors.append("READBACK_RELEASE_ASSETS_INVALID")
                head = _git(root, "rev-parse", "HEAD")
                branch = _git(root, "rev-parse", "--abbrev-ref", "HEAD")
                release_commit = str(readback.get("local_head") or "")
                if len(release_commit) != 40:
                    errors.append("READBACK_RELEASE_COMMIT_INVALID")
                    release_commit = ""
                release_tree = (_git(root, "rev-parse", f"{release_commit}^{{tree}}")
                                if release_commit else "")
                if not release_tree or readback.get("local_tree") != release_tree \
                        or readback.get("remote_tree") != release_tree \
                        or readback.get("tree_match") is not True:
                    errors.append("READBACK_TREE_MISMATCH")
                if release_commit and not _evidence_only_between(root, release_commit, head):
                    errors.append("READBACK_STALE_LOCAL_HEAD")
                if readback.get("branch") != branch:
                    errors.append("READBACK_BRANCH_MISMATCH")
                if readback.get("remote_ref") != f"refs/heads/{branch}":
                    errors.append("READBACK_REMOTE_REF_MISMATCH")
                sha_fields = ("remote_branch_sha", "remote_main")
                for field in sha_fields:
                    val = readback.get(field)
                    if not isinstance(val, str) or len(val) != 40:
                        errors.append(f"READBACK_{field.upper()}_INVALID")
                if readback.get("remote_branch_sha") != readback.get("remote_main") \
                        or readback.get("remote_main") != release_commit:
                    errors.append("READBACK_REMOTE_HEAD_MISMATCH")
                tag_ref = _git(root, "rev-parse", f"v{version}^{{}}")
                if not tag_ref:
                    errors.append("READBACK_TAG_MISSING")
                elif (readback.get("tag_target_commit") != tag_ref
                      or release_commit != tag_ref):
                    errors.append("READBACK_TAG_TARGET_MISMATCH")
                ev_refs = readback.get("readback_evidence")
                if not isinstance(ev_refs, list) or not ev_refs or any(
                        _within(root, r) is None or not _within(root, r).is_file() for r in ev_refs):
                    errors.append("READBACK_EVIDENCE_REFS_INVALID")
            else:
                if status != "HOLD_NO_RELEASE" or readback.get("published") is True:
                    errors.append("READBACK_HOLD_STATUS_INVALID")
    result = {
        "schema_version": 1,
        "kind": "AES_RELEASE_READBACK_VERIFICATION",
        "ok": not errors,
        "errors": sorted(set(errors)),
        "release_zip": zip_ref,
        "release_zip_sha256": pin.get("sha256"),
        "release_zip_bytes": pin.get("bytes"),
        "release_status": release_status,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "remote_readback": readback,
    }
    result["receipt_digest"] = hashlib.sha256(
        json.dumps({k: v for k, v in result.items() if k != "receipt_digest"},
                   ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8", newline="\n")
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
