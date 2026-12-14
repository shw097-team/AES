#!/usr/bin/env python3
"""Independent read-back checks for the CKRS_AMBP delivery.

Read-only. Recomputes every digest rather than trusting bundle.json, and
checks the OpenSpec / cases / DAG / traceability denominators agree.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = json.loads((ROOT / "VERSION.json").read_text(encoding="utf-8"))
EXPECTED_BLUEPRINT = VERSION["blueprint"]["public_sha256"]


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def fail(msg: str) -> None:
    raise SystemExit(f"FAIL-CLOSED: {msg}")


def main() -> None:
    checks = []

    if sha(ROOT / "MASTER-BLUEPRINT.md") != EXPECTED_BLUEPRINT:
        fail("MASTER-BLUEPRINT digest != r1 baseline")
    checks.append("blueprint_sha256")

    bundle = json.loads((ROOT / "bundle" / "bundle.json").read_text(encoding="utf-8"))
    if bundle.get("schema_version") != 1:
        fail("schema_version")
    for key in ("mission_id", "revision", "base_ref", "target_ref", "acceptance_ref", "scope_ref"):
        if not isinstance(bundle.get(key), str) or not bundle[key]:
            fail(f"missing {key}")
    if bundle.get("scope_state") not in ("OPEN", "HOLD"):
        fail("scope_state")
    if bundle["scope_state"] != "OPEN":
        fail("scope_state != OPEN")
    roles = [f.get("role") for f in bundle["files"]]
    if roles != ["pack01", "pack02", "pack03", "pack04", "dag", "discovery"]:
        fail(f"file roles: {roles}")

    for item in bundle["files"]:
        p = ROOT / "bundle" / item["path"]
        if not p.is_file():
            fail(f"missing member {item['path']}")
        if sha(p) != item["sha256"]:
            fail(f"member digest {item['path']}")
    checks.append("member_digests")

    recomputed = dict(bundle)
    declared_bundle = recomputed.pop("bundle_digest")
    if declared_bundle != hashlib.sha256(canonical(recomputed)).hexdigest():
        fail("bundle_digest")
    recomputed2 = {
        k: v
        for k, v in bundle.items()
        if k not in {"bundle_digest", "content_digest", "created_at"}
    }
    if bundle.get("content_digest") != hashlib.sha256(canonical(recomputed2)).hexdigest():
        fail("content_digest")
    checks.append("bundle_and_content_digest")

    # Pack mirrors must be byte-identical to the native bundle.
    for name in (
        "01-intent-outcomes.md",
        "02-domain-requirements.md",
        "03-architecture-contracts.md",
        "04-implementation-verification.md",
    ):
        if sha(ROOT / "packs" / name) != sha(ROOT / "bundle" / "packs" / name):
            fail(f"pack mirror drift {name}")
    if sha(ROOT / "dag.tsv") != sha(ROOT / "bundle" / "dag.tsv"):
        fail("dag mirror drift")
    checks.append("pack_mirrors")

    sources = json.loads((ROOT / "sources" / "sources.json").read_text(encoding="utf-8"))
    reqs = {r["id"] for r in sources["requirements"]}
    if len(reqs) != 32:
        fail("requirement count")
    cases = json.loads((ROOT / "cases" / "expected-case-ids.json").read_text(encoding="utf-8"))
    if len(cases) != 64 or len(set(cases)) != 64:
        fail("case exact-set count")
    if {c["id"] for c in sources["acceptance_cases"]} != set(cases):
        fail("case set mismatch")
    if {c["requirement_id"] for c in sources["acceptance_cases"]} != reqs:
        fail("requirement coverage")

    spec_text = ""
    for p in sorted((ROOT / "openspec" / "changes" / "build-ckrs" / "specs").rglob("spec.md")):
        spec_text += p.read_text(encoding="utf-8")
    spec_reqs = re.findall(r"^### Requirement: (REQ-CKRS-\d+)", spec_text, re.M)
    spec_scen = re.findall(r"^#### Scenario: (CKRS-\d+-[PN])", spec_text, re.M)
    if len(spec_reqs) != 32 or len(set(spec_reqs)) != 32:
        fail("openspec requirement count")
    if set(spec_reqs) != reqs:
        fail("openspec requirement ids")
    if len(spec_scen) != 64 or set(spec_scen) != set(cases):
        fail("openspec scenario ids != case exact set")
    checks.append("openspec_denominator")

    dag_rows = [l.split("\t") for l in (ROOT / "dag.tsv").read_text(encoding="utf-8").splitlines()[1:] if l.strip()]
    if [r[0] for r in dag_rows] != [f"C{i:02d}" for i in range(1, 11)]:
        fail("dag task ids")
    ids = {r[0] for r in dag_rows}
    for r in dag_rows:
        if r[0] in ids and r[1] and not set(r[1].split(",")) <= ids:
            fail(f"dag unknown dep {r[0]}")
        if not r[2] or not r[3]:
            fail(f"dag empty write/exit {r[0]}")
    checks.append("dag")

    trace = (ROOT / "sources" / "traceability.tsv").read_text(encoding="utf-8").splitlines()
    if len(trace) - 1 != 32:
        fail("traceability rows")
    for line in trace[1:]:
        rid, tasks, cids, status = line.split("\t")
        if not tasks or not cids or status != "CANDIDATE":
            fail(f"traceability row {rid}")
    checks.append("traceability")

    current = json.loads(
        (ROOT / "evidence" / "candidate-import" / "current.json").read_text(encoding="utf-8")
    )
    if current["bundle_digest"] != declared_bundle or current.get("formal") is not False:
        fail("candidate import readback")
    if current.get("scope_state") != "OPEN":
        fail("candidate scope")
    checks.append("candidate_import")

    out = {
        "state": "PASS",
        "checks": checks,
        "requirements": len(reqs),
        "cases": len(cases),
        "tasks": len(dag_rows),
        "bundle_digest": declared_bundle,
        "content_digest": bundle["content_digest"],
        "candidate_import": current["path"] if "path" in current else current["bundle_digest"],
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001 - fail closed with a visible reason
        print(f"FAIL-CLOSED: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(2)
