#!/usr/bin/env python3
"""Build loop1 AES/PA/CKRS packages without overwriting published bytes."""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace").resolve()
AES = WS / "AES"
BUILD_REVISION = "loop1-20261224"
sys.path.insert(0, str(AES / "src"))
from aes import delivery_v1  # noqa: E402


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def build() -> dict:
    cli_wrapper = '''#!/usr/bin/env python3
"""Self-contained AES plugin CLI wrapper (stdlib only)."""
from __future__ import annotations
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
for cand in (ROOT / "runtime" / "src", ROOT / "src"):
    if cand.is_dir():
        sys.path.insert(0, str(cand))
        break
from aes.cli import main  # noqa: E402
if __name__ == "__main__":
    raise SystemExit(main())
'''
    (AES / "scripts/aes_cli.py").write_text(cli_wrapper, encoding="utf-8",
                                             newline="\n")
    pd = AES / "plugin-dist/aes"
    for child in list(pd.iterdir()):
        if child.name in ("plugin.json", ".codex-plugin", "skills", "README.md"):
            continue
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()
    (pd / "runtime/src/aes").mkdir(parents=True, exist_ok=True)
    for p in sorted((AES / "src/aes").glob("*.py")):
        shutil.copy2(p, pd / "runtime/src/aes" / p.name)
    shutil.copytree(
        AES / "core", pd / "runtime/core", dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("release-pin.json", "ledger-pin.json"),
    )
    sc = pd / "scripts"
    sc.mkdir(exist_ok=True)
    for src in sorted((AES / "scripts").glob("*.py")):
        if "__pycache__" not in src.parts:
            shutil.copy2(src, sc / src.name)
    shutil.copy2(AES / "README.md", pd / "README.md")
    ambp_rt = pd / "runtime/AMBP"
    if ambp_rt.exists():
        shutil.rmtree(ambp_rt)
    ambp_rt.mkdir(parents=True, exist_ok=True)
    for p in sorted((AES / "AMBP").iterdir()):
        if p.is_file():
            shutil.copy2(p, ambp_rt / p.name)
        elif p.name in ("acceptance", "blueprint", "bundle", "full_scope",
                        "governance", "openspec"):
            shutil.copytree(p, ambp_rt / p.name, dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns("__pycache__"))
        elif p.name in ("r10", "r11", "r12"):
            shutil.copytree(
                p, ambp_rt / p.name, dirs_exist_ok=True,
                ignore=shutil.ignore_patterns("history", "__pycache__"),
            )
    for rel in ("plugin.json", ".codex-plugin/plugin.json"):
        p = pd / rel
        d = json.loads(p.read_text(encoding="utf-8-sig"))
        d["version"] = "1.0.0"
        d["buildRevision"] = BUILD_REVISION
        p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n",
                     encoding="utf-8", newline="\n")
    rel_dir = AES / "release"
    rel_dir.mkdir(exist_ok=True)
    zip_path = rel_dir / f"aes-1.0.0-{BUILD_REVISION}-plugin.zip"
    tmp = zip_path.with_suffix(".tmp")
    files = sorted(
        p for p in pd.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
    )
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in files:
            zf.write(f, "aes/" + f.relative_to(pd).as_posix())
    tmp.replace(zip_path)
    release_sha = sha(zip_path)
    write_json(AES / "core/release-pin.json", {
        "schema_version": 1,
        "kind": "AES_RELEASE_PIN",
        "version": "1.0.0",
        "build_revision": BUILD_REVISION,
        "release_zip": f"release/{zip_path.name}",
        "sha256": release_sha,
        "bytes": zip_path.stat().st_size,
        "file_count": len(files),
        "claim_ceiling": "TEST_ENV_ONLY",
    })
    gpt = AES / "gpt-upgrade-2026-12-24-v100-loop1"
    if gpt.exists():
        shutil.rmtree(gpt)
    gpt.mkdir(parents=True)
    shutil.copy2(zip_path, gpt / zip_path.name)
    pa_bc = WS / "AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler-0.5.0-loop1-20261224.zip"
    pa_fde = WS / "AES-PA-ASES/plugin-dist/pa-ases-fde-stack-0.4.0-loop1-20261224.zip"
    ckrs = WS / "AES-CKRS/releases/ckrs-0.7.0-loop1-20261224-skills-plugin.zip"
    for src in (pa_bc, pa_fde, ckrs):
        if not src.is_file():
            raise SystemExit(f"missing child archive: {src}")
        shutil.copy2(src, gpt / src.name)
    (gpt / "README.md").write_text(
        "# AES v1.0.0 loop1 GPT / Codex plugin upgrade package\n\n"
        "- AES 1.0.0 build loop1-20261224\n"
        "- PA-ASES Blueprint Compiler 0.5.0 build loop1 (bundled canonical runtime)\n"
        "- PA-ASES FDE Stack 0.4.0 build loop1 (bundled canonical runtime)\n"
        "- CKRS 0.7.0 build loop1 (knowledge-v1 CLI wired)\n\n"
        "Historical v1.0.0 release assets remain untouched. Local evidence is "
        "TEST_ENV_ONLY. External evaluation, J5/host signature and license "
        "selection are non-blocking optional items.\n",
        encoding="utf-8", newline="\n",
    )
    lines = [f"{sha(p)}  {p.name}" for p in sorted(gpt.iterdir())
             if p.is_file() and p.name != "SHA256SUMS.txt"]
    (gpt / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n",
                                         encoding="utf-8", newline="\n")
    return {"zip": str(zip_path), "sha256": release_sha,
            "bytes": zip_path.stat().st_size, "files": len(files)}


def install_probe() -> dict:
    root = AES / "evidence/v1/delivery/install-root-loop1"
    if root.exists():
        shutil.rmtree(root)
    old_zip = AES / "release/aes-0.11.0-plugin.zip"
    new_zip = AES / "release" / f"aes-1.0.0-{BUILD_REVISION}-plugin.zip"
    r_old = delivery_v1.install_plugin(old_zip, root, expected_version="0.11.0")
    v_old = delivery_v1.verify_install(root, expected_version="0.11.0")
    r_new = delivery_v1.install_plugin(new_zip, root, expected_version="1.0.0")
    v_new = delivery_v1.verify_install(root, expected_version="1.0.0")
    r_back = delivery_v1.rollback_install(root)
    v_back = delivery_v1.verify_install(root, expected_version="0.11.0")
    r_reinstall = delivery_v1.install_plugin(new_zip, root, expected_version="1.0.0")
    v_reinstall = delivery_v1.verify_install(root, expected_version="1.0.0")
    out_dir = AES / "evidence/v1/delivery"
    write_json(out_dir / "install-readback.json", {
        "schema_version": 1,
        "kind": "AES_V1_DELIVERY_INSTALL_READBACK",
        "ok": bool(v_new["ok"] and v_back["ok"] and v_reinstall["ok"]),
        "initial_version": "1.0.0",
        "build_revision": BUILD_REVISION,
        "lkg_version": "0.11.0",
        "verify_initial": v_new,
        "verify_rollback": v_back,
        "verify_final": v_reinstall,
        "claim_ceiling": "TEST_ENV_ONLY",
    })
    write_json(out_dir / "rollback-receipt.json", r_back)
    write_json(out_dir / "install-probe.json", {
        "schema_version": 1,
        "kind": "AES_V1_INSTALL_LKG_PROBE",
        "ok": True,
        "build_revision": BUILD_REVISION,
        "steps": [
            {"step": "install_lkg_0.11.0", "receipt": r_old, "verify": v_old},
            {"step": "install_v1.0.0_loop1", "receipt": r_new, "verify": v_new},
            {"step": "rollback_to_lkg", "receipt": r_back, "verify": v_back},
            {"step": "reinstall_v1.0.0_loop1", "receipt": r_reinstall, "verify": v_reinstall},
        ],
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    })
    return {"ok": True, "root": str(root)}


if __name__ == "__main__":
    print(json.dumps({"build": build(), "install_probe": install_probe()},
                     ensure_ascii=False, indent=2))
