"""Compute deterministic package manifests for the two private plugins."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pa_ases.util import (canonical_json, normalize_text_bytes, sha256_bytes,
                          TEXT_SUFFIXES, write_json)  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = {
    "blueprint-compiler": {
        "surface": "chat",
        "skills": ["blueprint-compile", "owner-intent-reconstruct", "comparative-evaluation"],
        "entry": "SKILL.md",
    },
    "fde-stack": {
        "surface": "work+codex",
        "skills": ["fde-execute", "fde-assure", "fde-deliver", "fde-sbb", "fde-rca"],
        "entry": "SKILL.md",
    },
}


def collect(rel_paths):
    out = []
    for rel in rel_paths:
        path = ROOT / rel
        data = path.read_bytes()
        if path.suffix.lower() in TEXT_SUFFIXES:
            data = normalize_text_bytes(data)
        out.append({"path": rel, "sha256": sha256_bytes(data), "bytes": len(data)})
    return out


def main():
    for name, spec in PACKAGES.items():
        pkg = ROOT / "packages" / name
        files = ["packages/" + name + "/SKILL.md", "core/manifest.json",
                 "core/policies/authority.md", "core/policies/qualification.md"]
        for skill in spec["skills"]:
            files.append(f"core/skills/{skill}/SKILL.md")
        if name == "fde-stack":
            for doc in ("effects.md",):
                files.append(f"core/policies/{doc}")
        links = collect(sorted(set(files)))
        manifest = {
            "schema_version": 1,
            "name": name,
            "surface": spec["surface"],
            "entry": spec["entry"],
            "skills": spec["skills"],
            "files": links,
            "file_count": len(links),
        }
        manifest["package_digest"] = sha256_bytes(canonical_json(manifest).encode("utf-8"))
        write_json(pkg / "manifest.json", manifest)
        print(name, manifest["package_digest"])


if __name__ == "__main__":
    main()
