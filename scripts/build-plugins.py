"""Build the two private skills-only plugins in Agent Plugins 1.0 format."""

from __future__ import annotations

import json
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "plugin-dist"

# A zip carries a per-member timestamp.  If the host clock is used, two builds
# of identical sources produce different bytes, which breaks the "same version,
# same bytes" requirement (B6/BX09).  Pin every member to one fixed stamp.
FIXED_ZIP_TIME = (1980, 1, 1, 0, 0, 0)

PLUGINS = {
    "pa-ases-blueprint-compiler": {
        "displayName": "PA-ASES Blueprint Compiler",
        "shortDescription": "Compile chats into build packs",
        "longDescription": ("Turns an Owner's multi-turn chat, attachments and decisions into "
                            "four PACK documents, a digest-bound bundle and a DAG, with explicit "
                            "DISCOVERY / COMPILE / REVISE modes."),
        "category": "Developer Tools",
        "defaultPrompt": "Compile my requirements into a PA-ASES blueprint bundle.",
        "version": "0.3.5",
        "skills": [("blueprint-compile", "core/skills/blueprint-compile/SKILL.md"), ("owner-intent-reconstruct", "core/skills/owner-intent-reconstruct/SKILL.md"), ("comparative-evaluation", "core/skills/comparative-evaluation/SKILL.md")],
        "refs": ["core/policies/authority.md", "core/policies/qualification.md", "core/manifest.json"],
    },
    "pa-ases-fde-stack": {
        "displayName": "PA-ASES FDE Stack",
        "shortDescription": "Autonomous build and assurance",
        "longDescription": ("Runs the PA-ASES builder loop on the host's native Goal/Plan: "
                            "real implementation and runs, project-native tests plus fresh "
                            "review, exact-set evidence when required, and private delivery "
                            "with LKG rollback."),
        "category": "Developer Tools",
        "defaultPrompt": "Run fde-execute on the imported bundle and report the next READY slice.",
        "version": "0.1.1",
        "skills": [
            ("fde-execute", "core/skills/fde-execute/SKILL.md"),
            ("fde-assure", "core/skills/fde-assure/SKILL.md"),
            ("fde-deliver", "core/skills/fde-deliver/SKILL.md"),
            ("fde-sbb", "core/skills/fde-sbb/SKILL.md"),
            ("fde-rca", "core/skills/fde-rca/SKILL.md"),
        ],
        "refs": ["core/policies/effects.md", "core/policies/authority.md",
                 "core/policies/qualification.md", "core/manifest.json"],
    },
}


def write_lf(path: Path, data: bytes | str) -> None:
    """Write text with LF regardless of host newline policy."""
    if isinstance(data, str):
        data = data.encode("utf-8")
    path.write_bytes(data.replace(b"\r\n", b"\n").replace(b"\r", b"\n"))


def frontmatter_ok(path: Path) -> tuple[bool, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return False, "missing frontmatter"
    body = text.split("---", 2)
    if len(body) < 3:
        return False, "unterminated frontmatter"
    fm = body[1]
    return ("name:" in fm and "description:" in fm), fm.strip()[:80]


def write_zip(archive: Path, root: Path, base: str) -> None:
    """Deterministic archive: sorted members, fixed stamp, fixed attributes."""
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        members = sorted((p for p in root.rglob("*") if p.is_file()),
                         key=lambda p: p.relative_to(root).as_posix().lower())
        for path in members:
            info = zipfile.ZipInfo(
                (Path(base) / path.relative_to(root)).as_posix(),
                date_time=FIXED_ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            info.create_system = 0
            zf.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED,
                        compresslevel=9)


def main() -> int:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    for name, spec in PLUGINS.items():
        pdir = OUT / name
        (pdir / "skills").mkdir(parents=True)
        (pdir / "references").mkdir()
        manifest = {
            "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
            "name": name,
            "version": spec.get("version", "0.1.0"),
            "description": spec["longDescription"],
            "author": {"name": "PA-ASES Owner"},
            "extensions": {
                "com.openai": {
                    "interface": {
                        "displayName": spec["displayName"],
                        "shortDescription": spec["shortDescription"],
                        "longDescription": spec["longDescription"],
                        "developerName": "PA-ASES Owner",
                        "category": spec["category"],
                        "capabilities": [],
                        "defaultPrompt": spec["defaultPrompt"],
                    }
                }
            },
        }
        write_lf(pdir / "plugin.json",
                 json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        for skill_name, rel in spec["skills"]:
            src = ROOT / rel
            dst = pdir / "skills" / skill_name / "SKILL.md"
            dst.parent.mkdir(parents=True, exist_ok=True)
            write_lf(dst, src.read_bytes())
            agent_dir = src.parent / "agents"
            if agent_dir.is_dir():
                shutil.copytree(agent_dir, dst.parent / "agents")
            ok, detail = frontmatter_ok(dst)
            if not ok:
                print(f"INVALID {dst}: {detail}")
                return 1
        for rel in spec["refs"]:
            src = ROOT / rel
            dst = pdir / "references" / Path(rel).name
            write_lf(dst, src.read_bytes())
        for path in pdir.rglob("*"):
            if path.is_file() and path.suffix.lower() in {".md", ".yaml", ".yml", ".json", ".txt"}:
                write_lf(path, path.read_bytes())
        archive = OUT / f"{name}.zip"
        write_zip(archive, pdir, name)
        json.loads((pdir / "plugin.json").read_text(encoding="utf-8"))
        print(f"built {name}: skills={len(spec['skills'])} files="
              f"{sum(1 for _ in pdir.rglob('*') if _.is_file())} zip={archive.stat().st_size}B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
