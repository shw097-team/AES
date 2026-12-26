#!/usr/bin/env python3
from __future__ import annotations
import shutil
import zipfile
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
OUT = WS / "codex-local-plugins" / "fullstack-v111-20261226"


def extract(zip_path: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            rel = Path(info.filename)
            if rel.is_absolute() or ".." in rel.parts:
                raise SystemExit("unsafe " + info.filename)
            target = (dest / rel).resolve()
            target.relative_to(dest.resolve())
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(z.read(info))


def main() -> int:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    extract(WS / "AES/release/aes-1.1.1-plugin.zip", OUT)
    # PA release ZIPs carry their plugin directory as the archive root.
    extract(WS / "AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler-0.6.1-r19-20261226.zip",
            OUT)
    extract(WS / "AES-PA-ASES/plugin-dist/pa-ases-fde-stack-0.5.1-r19-20261226.zip",
            OUT)
    extract(WS / "AES-CKRS/releases/ckrs-0.8.1-skills-plugin.zip", OUT / "ckrs")
    m = (WS / "codex-local-plugins/fullstack-v110-20261226/.agents/plugins/marketplace.json").read_text(
        encoding="utf-8")
    m = m.replace("aes-fullstack-v110-20261226", "aes-fullstack-v111-20261226")
    m = m.replace("AES Fullstack v1.1.0 (2026-12-26)", "AES Fullstack v1.1.1 (2026-12-26)")
    (OUT / ".agents/plugins").mkdir(parents=True)
    (OUT / ".agents/plugins/marketplace.json").write_text(m, encoding="utf-8", newline="\n")
    print("extracted", OUT)
    for p in sorted(OUT.iterdir()):
        print(p.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
