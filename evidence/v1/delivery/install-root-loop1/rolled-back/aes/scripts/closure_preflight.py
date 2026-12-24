#!/usr/bin/env python3
"""RCC closure preflight (AMBP r9, REQ-AES-057).

Pure stdlib structural preflight.  It compares a frozen closure contract
against a ledger projection and emits STRUCTURAL_PASS_ONLY or FAIL_CLOSED.
It is NOT a semantic proof and NOT a host/formal qualification receipt.

Usage: python scripts/closure_preflight.py frozen_contract.json ledger.json
"""
import hashlib
import json
import sys
from pathlib import Path


def digest(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True,
        ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def index(rows):
    out = {}
    if not isinstance(rows, list):
        raise ValueError("rows must be a list")
    for row in rows:
        k = row.get("id")
        if not isinstance(k, str) or not k or k in out:
            raise ValueError("bad id:" + str(k))
        out[k] = row
    return out


def inspect(c, p):
    errors = []

    def check(ok, message):
        if not ok:
            errors.append(message)

    check(c["schema_version"] == p["schema_version"] == 1, "schema")
    for k in ("mission_id", "plan_revision", "subject_sha256", "oracle_sha256",
              "authorization_ref", "environment_digest"):
        check(bool(c.get(k)) and c.get(k) == p.get(k), "identity:" + k)
    check(p.get("frozen_contract_digest") == digest(c), "contract drift")
    req, task, tool = [index(c[k]) for k in ("requirements", "tasks", "tools")]
    accept, done, observed = [index(p[k]) for k in ("acceptance", "tasks", "tools")]
    check(bool(req) and bool(task), "empty scope")
    check(set(done) == set(task), "task set")
    check(set(observed) == set(tool), "tool set")
    visiting, visited = set(), set()

    def visit(t):
        if t in visiting:
            raise ValueError("cycle:" + t)
        if t in visited:
            return
        if t not in task:
            raise ValueError("missing dependency:" + t)
        visiting.add(t)
        for d in task[t]["depends_on"]:
            visit(d)
        visiting.remove(t)
        visited.add(t)

    for t in task:
        visit(t)
    expected = set()
    for rid, r in req.items():
        n = r.get("necessity")
        check(n in ("REQUIRED", "OPTIONAL_OWNER", "DEFERRED_OWNER",
                    "WITHDRAWN_OWNER", "CONDITIONAL_OWNER"), "necessity:" + rid)
        if n != "REQUIRED":
            check(bool(r.get("owner_decision_ref")), "decision:" + rid)
        if n == "DEFERRED_OWNER":
            errors.append("remaining original scope:" + rid)
        if n == "CONDITIONAL_OWNER":
            check(isinstance(r.get("trigger"), bool), "trigger missing:" + rid)
        if not (n == "REQUIRED" or (n == "CONDITIONAL_OWNER" and r.get("trigger") is True)):
            continue
        check(bool(r.get("source_ref") and r.get("capability_id") and
                   r.get("tasks") and r.get("cases")), "orphan:" + rid)
        for t in r["tasks"]:
            check(t in task and done.get(t, {}).get("status") == "ACCEPTED", "task:" + t)
        for a in r["cases"]:
            expected.add(a)
            x = accept.get(a, {})
            check(x.get("verdict") == "PASS" and bool(x.get("raw_ref"))
                  and bool(x.get("review_ref")) and
                  x.get("subject_sha256") == c["subject_sha256"] and
                  x.get("oracle_sha256") == c["oracle_sha256"] and
                  (r.get("kind") == "DOCUMENT" or x.get("evidence_kind") == "RUNTIME"),
                  "case:" + a)
    check(set(accept) == expected, "exact cases")
    for t, x in done.items():
        if t not in task or x.get("status") != "ACCEPTED":
            continue
        for d in task[t]["depends_on"]:
            check(done.get(d, {}).get("status") == "ACCEPTED", "dependency:" + t + ":" + d)
    for tid, spec in tool.items():
        x = observed.get(tid, {})
        cons = spec.get("consumers", [])
        check(set(cons) <= set(task), "tool orphan:" + tid)
        policy = spec.get("policy")
        check(policy in ("REQUIRED_BOOTSTRAP", "BEFORE_USE", "CONDITIONAL_JIT",
                         "OPTIONAL", "NATIVE_PROVIDED", "METHOD_ONLY", "EXTERNAL_HOLD"),
              "tool policy:" + tid)
        if policy == "CONDITIONAL_JIT":
            check(isinstance(spec.get("trigger"), bool), "tool trigger:" + tid)
        if not (policy in ("REQUIRED_BOOTSTRAP", "BEFORE_USE", "NATIVE_PROVIDED")
                or (policy == "CONDITIONAL_JIT" and spec.get("trigger") is True)):
            continue
        check(bool(spec.get("pin")) and spec["pin"] not in ("latest", "UNRESOLVED")
              and x.get("pin") == spec["pin"], "tool pin:" + tid)
        check(x.get("state") in ("QUALIFIED", "ACTIVE") and
              bool(x.get("probe_ref") and x.get("authorization_ref") and x.get("readback_ref")),
              "tool qualification:" + tid)
        if policy != "NATIVE_PROVIDED":
            check(bool(x.get("install_ref")), "tool install:" + tid)
        for t in cons:
            if done.get(t, {}).get("status") == "ACCEPTED":
                check(x.get("state") == "ACTIVE" and t in x.get("consumed_by", []),
                      "consumer:" + tid + ":" + t)
                check(spec.get("qualify_task") in task[t]["depends_on"], "deadline:" + tid)
    return errors


def main(argv):
    try:
        if len(argv) != 2:
            raise ValueError("usage: closure_preflight.py contract.json ledger.json")
        c, p = [json.loads(Path(q).read_text(encoding="utf-8")) for q in argv]
        if isinstance(c, dict) and c.get("kind") == "AES_RCC_CLOSURE_CONTRACT":
            # Actual AMBP r9/r10 closure contract schema: reuse the canonical
            # stdlib projection/ledger evaluator instead of a divergent schema.
            import sys
            src = str(Path(__file__).resolve().parents[1] / "src")
            if src not in sys.path:
                sys.path.insert(0, src)
            from aes import closure
            res = closure.evaluate_ledger(c, p)
            errors = res["errors"]
        else:
            errors = inspect(c, p)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        errors = [str(exc)]
    print(json.dumps({"status": "FAIL_CLOSED" if errors else "STRUCTURAL_PASS_ONLY",
                      "errors": errors}, ensure_ascii=False))
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
