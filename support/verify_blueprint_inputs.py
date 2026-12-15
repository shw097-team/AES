#!/usr/bin/env python3
import argparse
import hashlib
import json
import sys
from pathlib import Path


def fail(message):
    raise ValueError(message)


def read_json(path):
    with path.open(encoding="utf-8-sig") as f:
        return json.load(f)


def file_sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_member(root, name):
    if not isinstance(name, str) or not name or Path(name).is_absolute():
        fail("attachment path must be relative")
    if ".." in Path(name).parts:
        fail("attachment traversal")
    p = (root / name).resolve(strict=True)
    if not p.is_relative_to(root) or not p.is_file():
        fail("attachment outside admitted root or not a file")
    return p


def index(items, key):
    if not isinstance(items, list) or not items:
        fail(f"missing {key} list")
    result = {}
    for item in items:
        k = item.get(key)
        if not isinstance(k, str) or not k.strip() or k in result:
            fail(f"invalid/duplicate {key}: {k!r}")
        result[k] = item
    return result


def verify(s, root, expected_cases):
    for k in ("mission_id", "revision", "target_ref", "base_ref",
              "scope_ref", "acceptance_ref"):
        v = s.get(k)
        if not isinstance(v, str) or not v.strip() or v.startswith("MISSING"):
            fail(f"missing reference {k}")
    turns = index(s.get("turns"), "id")
    roles = {"explicit", "inferred", "missing", "conflict", "rejected", "delegation"}
    for k, t in turns.items():
        if t.get("role") not in roles or not str(t.get("text", "")).strip():
            fail(f"invalid turn {k}")
        if t["role"] == "missing":
            fail(f"unresolved missing source {k}")
        if t["role"] == "explicit" and t.get("speaker") != "Owner":
            fail(f"non-Owner explicit turn {k}")
    attachments = index(s.get("attachments"), "id")
    for k, a in attachments.items():
        p = safe_member(root, a.get("name"))
        if p.stat().st_size != a.get("bytes") or file_sha(p) != a.get("sha256"):
            fail(f"attachment digest/size mismatch {k}")
    reqs = index(s.get("requirements"), "id")
    tasks = index(s.get("dag"), "task_id")
    cases = index(s.get("acceptance_cases"), "id")
    if set(cases) != set(expected_cases) or len(expected_cases) != len(set(expected_cases)):
        fail("acceptance exact set mismatch")
    deps = {}
    for tid, t in tasks.items():
        raw = t.get("depends_on", "")
        if not isinstance(raw, str):
            fail(f"invalid dependency syntax {tid}")
        deps[tid] = set(x.strip() for x in raw.split(",") if x.strip())
        if tid in deps[tid] or not deps[tid] <= tasks.keys():
            fail(f"unknown/self dependency {tid}")
        if not t.get("write_scope") or not t.get("expected"):
            fail(f"empty write scope/exit {tid}")
        if not t.get("requirement_ids") or not set(t["requirement_ids"]) <= reqs.keys():
            fail(f"unknown/missing task requirement {tid}")
    # Kahn algorithm, never executes tasks.
    remaining = dict(deps)
    while remaining:
        ready = {k for k, v in remaining.items() if not v}
        if not ready:
            fail("DAG cycle")
        remaining = {k: v - ready for k, v in remaining.items() if k not in ready}
    covered = set()
    for cid, c in cases.items():
        rid = c.get("requirement_id")
        if rid not in reqs or not c.get("expected"):
            fail(f"bad case {cid}")
        if not c.get("task_ids") or not set(c["task_ids"]) <= tasks.keys():
            fail(f"bad case task mapping {cid}")
        for tid in c["task_ids"]:
            if rid not in tasks[tid]["requirement_ids"]:
                fail(f"inconsistent mapping {cid}/{tid}")
        covered.add(rid)
    if covered != reqs.keys():
        fail("requirements not fully mapped to cases")
    for rid, r in reqs.items():
        if not r.get("text") or not r.get("source_refs"):
            fail(f"unlocated requirement {rid}")
        kinds = {c.get("kind") for c in cases.values() if c["requirement_id"] == rid}
        if not {"POS", "NEG"} <= kinds:
            fail(f"missing positive/negative scenario {rid}")
    return {"state": "STRUCTURAL_PASS_ONLY", "requirements": len(reqs),
            "tasks": len(tasks), "cases": len(cases), "attachments": len(attachments)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--sources", type=Path, required=True)
    p.add_argument("--source-root", type=Path, required=True)
    p.add_argument("--expected-cases", type=Path, required=True)
    a = p.parse_args()
    try:
        result = verify(read_json(a.sources), a.source_root.resolve(strict=True),
                        read_json(a.expected_cases))
        print(json.dumps(result, ensure_ascii=False))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print(f"FAIL-CLOSED: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
