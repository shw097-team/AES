#!/usr/bin/env python3
"""SRC06:T-LEGACY raw evidence: what still reads, what is now refused.

Builds one bundle and four variants, then records the product's own answer:

  A  current bundle                      -> validates
  B  legacy bundle without content_digest -> still validates, no stable identity
  C  bundle without scope_state           -> refused (MISSING_SCOPE_STATE)
  D  bundle with a member lacking role    -> refused (MISSING_MEMBER_ROLE)

The point is the pair B/C/D: history stays readable, but a bundle that predates
the scope/role contract cannot be admitted as if it had one.

  python legacy_probe.py --out LEGACY.json
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from pa_ases.bundle import build_bundle, content_matches, validate_bundle  # noqa: E402
from pa_ases.util import PaAsesError  # noqa: E402

PACKS = {f"pack0{i}": f"# pack {i}\n" for i in range(1, 5)}
DAG = [{"task_id": "A", "depends_on": "", "write_scope": "a", "expected": "x"}]


def make(root: Path) -> Path:
    bundle = root / "bundle"
    build_bundle(bundle, mission_id="LEGACY", revision="r1", base_ref="empty",
                 target_ref="t", acceptance_ref="a", scope_ref="s", packs=PACKS,
                 dag_rows=DAG, source_refs=[{"turn": "T1", "role": "explicit"}])
    return bundle


def variant(src: Path, dst: Path, mutate) -> Path:
    shutil.copytree(src, dst)
    meta = dst / "bundle.json"
    doc = json.loads(meta.read_text(encoding="utf-8"))
    mutate(doc)
    # keep the historical digest definition valid: digest excludes itself
    body = dict(doc)
    body.pop("bundle_digest", None)
    import hashlib
    doc["bundle_digest"] = hashlib.sha256(
        json.dumps(body, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")).hexdigest()
    meta.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    return dst


def outcome(fn) -> dict:
    try:
        value = fn()
        return {"ok": True, "value": value}
    except PaAsesError as exc:
        return {"ok": False, "code": exc.code}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    root = Path(tempfile.mkdtemp(prefix="paases-legacy-"))
    current = make(root)

    no_content = variant(current, root / "no-content",
                         lambda d: d.pop("content_digest", None))
    no_scope = variant(current, root / "no-scope",
                       lambda d: d.pop("scope_state", None))
    no_role = variant(current, root / "no-role",
                      lambda d: d["files"][0].pop("role", None))

    current_out = outcome(lambda: validate_bundle(current)["bundle_digest"])
    legacy_out = outcome(lambda: validate_bundle(no_content))
    scope_out = outcome(lambda: validate_bundle(no_scope))
    role_out = outcome(lambda: validate_bundle(no_role))
    identity = (content_matches(validate_bundle(no_content))
                if legacy_out["ok"] else None)

    ok = (current_out["ok"]
          and legacy_out["ok"]
          and identity is True
          and scope_out.get("code") == "MISSING_SCOPE_STATE"
          and role_out.get("code") == "MISSING_MEMBER_ROLE")
    record = {
        "schema_version": 1,
        "kind": "GATE_LEGACY_RAW",
        "formal": False,
        "cases": {
            "current_validates": current_out,
            "legacy_without_content_digest_validates": legacy_out,
            "legacy_has_no_stable_identity": identity,
            "without_scope_state": scope_out,
            "member_without_role": role_out,
        },
        "verdict": "PASS" if ok else "FAIL",
        "note": ("Raw evidence for SRC06:T-LEGACY. History stays readable; a bundle "
                 "that predates the scope/role contract is refused, not upgraded."),
    }
    Path(a.out).write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8", newline="\n")
    print(json.dumps({"verdict": record["verdict"],
                      "legacy_ok": legacy_out["ok"],
                      "scope_code": scope_out.get("code"),
                      "role_code": role_out.get("code")}, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
