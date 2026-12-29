#!/usr/bin/env python3
"""Report every place a bundle departs from the native bundle contract.

``pa-ases import`` refuses at the first violation; this tool reports *all*
differences at once so a foreign producer (for example a chat-host skill) can be
told exactly what to emit.  It computes the same digests the Builder computes.

  python bundle_contract_diff.py --bundle <dir> [--json-out report.json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

REQUIRED = ["schema_version", "mission_id", "revision", "base_ref", "target_ref",
            "acceptance_ref", "scope_ref", "scope_state", "files", "bundle_digest"]
KNOWN_ROLES = {"pack01", "pack02", "pack03", "pack04", "dag", "discovery", "revision"}
SCOPE_STATES = {"OPEN", "HOLD"}
OPTIONAL = {"content_digest", "created_at", "source_refs"}


def canonical(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def diff(bundle_dir: Path) -> dict:
    bundle_dir = Path(bundle_dir)
    meta = bundle_dir / "bundle.json"
    deltas = []
    if not meta.is_file():
        return {"verdict": "NONCONFORMANT", "deltas": [{"code": "BUNDLE_JSON_MISSING"}],
                "bundle_dir": str(bundle_dir)}
    doc = json.loads(meta.read_text(encoding="utf-8"))
    for key in REQUIRED:
        if key not in doc:
            deltas.append({"code": "MISSING_FIELD", "detail": key})
    for key in sorted(set(doc) - set(REQUIRED) - OPTIONAL):
        deltas.append({"code": "UNKNOWN_FIELD", "detail": key})
    if doc.get("schema_version") != 1:
        deltas.append({"code": "SCHEMA_VERSION", "detail": doc.get("schema_version")})
    scope = doc.get("scope_state")
    if "scope_state" in doc and scope not in SCOPE_STATES:
        deltas.append({"code": "SCOPE_STATE_NOT_ADMITTED", "detail": scope})
    files = doc.get("files")
    if not isinstance(files, list) or not files:
        deltas.append({"code": "FILES_MISSING_OR_EMPTY"})
        files = []
    for item in files:
        rel = item.get("path")
        if not rel:
            deltas.append({"code": "MEMBER_WITHOUT_PATH"})
            continue
        if not item.get("role"):
            deltas.append({"code": "MEMBER_WITHOUT_ROLE", "detail": rel})
        elif item["role"] not in KNOWN_ROLES:
            deltas.append({"code": "MEMBER_ROLE_UNKNOWN",
                           "detail": f"{rel}:{item['role']}"})
        target = bundle_dir / rel
        if not target.is_file():
            deltas.append({"code": "MEMBER_FILE_MISSING", "detail": rel})
            continue
        actual = sha(target)
        if item.get("sha256") != actual:
            deltas.append({"code": "MEMBER_DIGEST_MISMATCH", "detail": rel})
    if "bundle_digest" in doc:
        body = dict(doc)
        declared = body.pop("bundle_digest")
        if declared != hashlib.sha256(canonical(body).encode("utf-8")).hexdigest():
            deltas.append({"code": "BUNDLE_DIGEST_MISMATCH"})
    content_ok = None
    if doc.get("content_digest") is not None:
        body = dict(doc)
        declared = body.pop("content_digest")
        body.pop("bundle_digest", None)
        body.pop("created_at", None)  # matches pa_ases.bundle.CONTENT_SKIP
        content_ok = declared == hashlib.sha256(canonical(body).encode("utf-8")).hexdigest()
        if not content_ok:
            deltas.append({"code": "CONTENT_DIGEST_MISMATCH"})
    return {
        "schema_version": 1,
        "kind": "BUNDLE_CONTRACT_DIFF",
        "formal": False,
        "bundle_dir": str(bundle_dir),
        "verdict": "CONFORMANT" if not deltas else "NONCONFORMANT",
        "delta_count": len(deltas),
        "deltas": deltas,
        "observed": {
            "keys": sorted(doc),
            "scope_state": scope,
            "mission_id": doc.get("mission_id"),
            "base_ref": doc.get("base_ref"),
            "members": [item.get("path") for item in files],
            "member_roles": [item.get("role") for item in files],
            "content_digest_matches": content_ok,
        },
        "note": "Report only; the Builder still decides admission.",
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--json-out", default="")
    a = ap.parse_args(argv)
    out = diff(Path(a.bundle))
    if a.json_out:
        Path(a.json_out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8", newline="\n")
    print(json.dumps({"verdict": out["verdict"], "deltas": out["deltas"]}, ensure_ascii=False))
    return 0 if out["verdict"] == "CONFORMANT" else 1


if __name__ == "__main__":
    raise SystemExit(main())
