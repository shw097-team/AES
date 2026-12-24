#!/usr/bin/env python3
"""Build a non-author split workspace from official shipped ZIPs and copied evidence."""
from __future__ import annotations
import argparse, json, shutil, zipfile
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace").resolve()
AES = WS / "AES"
CKRS = WS / "AES-CKRS"
PA = WS / "AES-PA-ASES"


def extract(zip_path: Path, dest: Path, prefix: str | None = None) -> int:
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    count = 0
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            name = info.filename
            if prefix:
                if not name.startswith(prefix):
                    raise SystemExit(f"unexpected prefix for {zip_path.name}: {name}")
                rel = name[len(prefix):]
            else:
                rel = name
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(name))
            count += 1
    return count


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--aes-zip", default=str(AES / "release/aes-1.0.0-loop1-20261224-plugin.zip"))
    ap.add_argument("--ckrs-zip", default=str(CKRS / "releases/ckrs-0.7.0-loop1-20261224-skills-plugin.zip"))
    ap.add_argument("--pa-bc-zip", default=str(PA / "plugin-dist/pa-ases-blueprint-compiler-0.5.0-loop1-20261224.zip"))
    ap.add_argument("--pa-fde-zip", default=str(PA / "plugin-dist/pa-ases-fde-stack-0.4.0-loop1-20261224.zip"))
    ap.add_argument("--no-replace-aes-dist", action="store_true")
    ap.add_argument("--lf-normalize-aes-dist", action="store_true")
    args = ap.parse_args()
    out = Path(args.out).resolve()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    aes_out = out / "AES"
    shutil.copytree(AES, aes_out, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
    (aes_out / ".git").mkdir()
    # Official AES plugin-dist extracted from shipped ZIP (strip aes/ prefix).
    if not args.no_replace_aes_dist:
        extract(Path(args.aes_zip), aes_out / "plugin-dist/aes", "aes/")
    if args.lf_normalize_aes_dist:
        pd = aes_out / "plugin-dist/aes"
        for p in pd.rglob("*"):
            if p.is_file() and p.suffix.lower() in {".py", ".json", ".md", ".tsv", ".txt", ".toml", ".yaml", ".yml", ".ps1"}:
                b = p.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
                p.write_bytes(b)
        # Keep shipped ZIP bytes at release path intact (anchor should verify ship bytes).
    # CKRS split: official ZIP ext to plugin-dist/ckrs (LF) + shipped archive for lock pin.
    ckrs_out = out / "AES-CKRS"
    (ckrs_out / "releases").mkdir(parents=True)
    shutil.copy2(Path(args.ckrs_zip), ckrs_out / "releases" / Path(args.ckrs_zip).name)
    extract(Path(args.ckrs_zip), ckrs_out / "plugin-dist/ckrs")
    # PA split: official ZIP extracts into plugin-dist dirs + shipped archives at lock paths.
    pa_out = out / "AES-PA-ASES"
    (pa_out / "plugin-dist").mkdir(parents=True)
    shutil.copy2(Path(args.pa_bc_zip), pa_out / "plugin-dist" / Path(args.pa_bc_zip).name)
    shutil.copy2(Path(args.pa_fde_zip), pa_out / "plugin-dist" / Path(args.pa_fde_zip).name)
    extract(Path(args.pa_bc_zip), pa_out / "plugin-dist/pa-ases-blueprint-compiler", "pa-ases-blueprint-compiler/")
    extract(Path(args.pa_fde_zip), pa_out / "plugin-dist/pa-ases-fde-stack", "pa-ases-fde-stack/")
    # External anchor copied beside AES root (outside AES root).
    (out / "trust-store").mkdir()
    shutil.copy2(WS / "trust-store/r14-anchor.json", out / "trust-store/r14-anchor.json")
    print(json.dumps({"split_root": str(out), "aes_dist_from_zip": not args.no_replace_aes_dist,
                      "aes_dist_lf_normalized": args.lf_normalize_aes_dist,
                      "ckrs_dist_files": sum(1 for p in (ckrs_out/"plugin-dist/ckrs").rglob("*") if p.is_file()),
                      "pa_bc_files": sum(1 for p in (pa_out/"plugin-dist/pa-ases-blueprint-compiler").rglob("*") if p.is_file())},
                     ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
