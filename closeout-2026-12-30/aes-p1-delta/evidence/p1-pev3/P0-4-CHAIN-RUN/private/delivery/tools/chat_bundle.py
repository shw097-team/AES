#!/usr/bin/env python3
"""Normalise Chat-produced PACK files into an importable bundle.json.

The Chat host has no filesystem, so a model can produce correct PACK bytes but
cannot necessarily compute or lay out a valid envelope.  This receiver-side
adapter keeps the *content* exactly as produced and only builds the envelope
(`bundle.json`, `dag.tsv` if missing) that `pa_ases import` validates.

  python chat_bundle.py --dir <dir-with-packs> --revision 2026.12.08-chat-1 \
         --mission bmk-local-cli --scope cw-fixture/1
"""
import argparse
import hashlib
import json
from pathlib import Path

PACKS = ["packs/01-intent-outcomes.md", "packs/02-domain-requirements.md",
         "packs/03-architecture-contracts.md", "packs/04-implementation-verification.md"]
ROLES = ["pack01", "pack02", "pack03", "pack04"]
CONTENT_SKIP = {"bundle_digest", "content_digest", "created_at"}


def cjson(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def cjson_digest(obj):
    return hashlib.sha256(cjson(obj).encode("utf-8")).hexdigest()


def build(root, revision, mission, scope, base_ref="none", target="refs/heads/main",
          acceptance="openspec:build-private-ase-stack"):
    root = Path(root)
    missing = [p for p in PACKS if not (root / p).is_file()]
    if missing:
        raise SystemExit("missing packs: " + ", ".join(missing))
    dag = root / "dag.tsv"
    if not dag.is_file():
        dag.write_text("task_id\tdepends_on\nT01\t\n", encoding="utf-8", newline="\n")
    files = []
    for rel, role in list(zip(PACKS, ROLES)) + [("dag.tsv", "dag")]:
        b = (root / rel).read_bytes()
        files.append({"path": rel, "role": role, "sha256": hashlib.sha256(b).hexdigest()})
    bundle = {"schema_version": 1, "mission_id": mission, "revision": revision,
              "base_ref": base_ref, "target_ref": target,
              "acceptance_ref": acceptance, "scope_ref": scope,
              "scope_state": "OPEN", "files": files}
    # The importer validates both fields with their own definitions: content
    # excludes the digest fields/created_at, bundle_digest covers everything.
    bundle["content_digest"] = cjson_digest(
        {k: v for k, v in bundle.items() if k not in CONTENT_SKIP})
    bundle["bundle_digest"] = cjson_digest(bundle)
    (root / "bundle.json").write_text(json.dumps(bundle, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf-8", newline="\n")
    return bundle


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--revision", required=True)
    ap.add_argument("--mission", required=True)
    ap.add_argument("--scope", required=True)
    a = ap.parse_args()
    b = build(a.dir, a.revision, a.mission, a.scope)
    print(json.dumps({"bundle_digest": b["bundle_digest"], "files": len(b["files"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
