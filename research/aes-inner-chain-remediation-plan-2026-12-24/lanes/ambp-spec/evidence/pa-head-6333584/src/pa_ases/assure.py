"""Assurance: readiness gate, exact-set runner and independent verdict binding (S09)."""

from __future__ import annotations

import json
import time
from pathlib import Path

from .util import (PaAsesError, PathGuard, canonical_json, now_iso, read_json,
                   sha256_bytes, sha256_file, write_json)


def tree_digest(root: Path) -> str:
    root = Path(root)
    entries = []
    for path in sorted(root.rglob("*")):
        if path.is_file():
            rel = path.relative_to(root).as_posix()
            entries.append(f"{rel}\0{sha256_file(path)}")
    return sha256_bytes("\n".join(entries).encode("utf-8"))


def readiness(*, bundle_dir: Path, oracle_path: Path, exact_ids: list[str],
              subject_dir: Path, runner_ids: list[str]) -> dict:
    findings, blocking = [], []
    from .bundle import validate_bundle
    try:
        bundle = validate_bundle(Path(bundle_dir))
    except PaAsesError as exc:
        return {"verdict": "HOLD", "blocking": [exc.code],
                "findings": [{"code": exc.code, "message_zh": exc.message_zh}]}
    oracle_path = Path(oracle_path).resolve()
    subject_dir = Path(subject_dir).resolve()
    if not oracle_path.is_file():
        blocking.append("ORACLE_MISSING")
    else:
        oracle = read_json(oracle_path)
        if sorted(exact_ids) != sorted(set(exact_ids)):
            blocking.append("EXACT_SET_DUPLICATE")
        missing = [c for c in exact_ids if c not in oracle]
        if missing:
            blocking.append("ORACLE_INCOMPLETE")
            findings.append({"code": "ORACLE_INCOMPLETE", "cases": missing})
        if not exact_ids:
            blocking.append("EXACT_SET_EMPTY")
        if oracle_path == subject_dir or subject_dir in oracle_path.parents:
            blocking.append("ORACLE_WRITABLE_BY_SUBJECT")
    absent = [c for c in exact_ids if c not in runner_ids]
    if absent:
        blocking.append("RUNNER_INCOMPLETE")
        findings.append({"code": "RUNNER_INCOMPLETE", "cases": absent})
    findings.append({"code": "SUBJECT_TREE", "digest": tree_digest(subject_dir)})
    findings.append({"code": "BUNDLE", "digest": bundle["bundle_digest"], "revision": bundle["revision"]})
    return {"verdict": "READY" if not blocking else "HOLD",
            "blocking": blocking, "findings": findings,
            "checked_at": now_iso()}


def run_exact_set(*, exact_ids: list[str], runners: dict, oracle: dict, subject_dir: Path,
                  out_dir: Path, raw_dir: Path, scope: str,
                  subject_label: str = "poc0",
                  gate_binding: dict | None = None) -> dict:
    """Execute every required case once; refuse missing, duplicate or foreign IDs."""
    if not exact_ids:
        raise PaAsesError("EXACT_SET_EMPTY", "exact set 不可為空")
    subject = Path(subject_dir)
    if not subject.is_dir() or not any(subject.iterdir()):
        raise PaAsesError("SUBJECT_MISSING_OR_EMPTY",
                          "subject 目錄不存在或是空的，不能作為受測樹")
    if len(exact_ids) != len(set(exact_ids)):
        raise PaAsesError("EXACT_SET_DUPLICATE", "exact set 有重複 ID")
    missing_runners = [c for c in exact_ids if c not in runners]
    if missing_runners:
        raise PaAsesError("RUNNER_INCOMPLETE", "缺少 runner：" + ",".join(missing_runners))
    missing_expectations = [c for c in exact_ids
                            if not isinstance(oracle, dict) or not str(oracle.get(c) or "").strip()]
    if missing_expectations:
        raise PaAsesError("ORACLE_INCOMPLETE",
                          "oracle 缺少預期：" + ",".join(missing_expectations))
    raw_names = {}
    for case_id in exact_ids:
        if (not isinstance(case_id, str) or not case_id
                or case_id in (".", "..") or "/" in case_id or "\\" in case_id):
            raise PaAsesError("CASE_ID_UNSAFE", f"case_id 不可作為檔名：{case_id!r}")
        name = case_id.replace(":", "_")
        # Windows/NTFS is case-insensitive: "SRC04:T22" and "src04:t22" are
        # two exact-set ids but one raw file, so the second write would
        # silently overwrite the first and the receipt would still claim both
        # were observed.  Collision is decided on the folded name.
        folded = name.lower()
        if folded in raw_names:
            raise PaAsesError("EXACT_SET_NAME_COLLISION",
                              f"{raw_names[folded]} 與 {case_id} 映射到同一 raw 檔")
        raw_names[folded] = case_id
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)
    subj_digest = tree_digest(subject_dir)
    import secrets
    run_id = f"{int(time.time())}-{subj_digest[:8]}-{secrets.token_hex(3)}"
    run_raw_dir = raw_dir / run_id
    run_raw_dir.mkdir(parents=True, exist_ok=True)
    cases_out, failures = [], []
    for case_id in exact_ids:
        started = now_iso()
        raw_name = case_id.replace(":", "_")
        raw_path = run_raw_dir / f"{raw_name}.json"
        try:
            observed = runners[case_id]()
            exit_code = 0 if observed.get("ok") else 1
        except Exception as exc:
            observed = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
            exit_code = 2
        record = {
            "case_id": case_id,
            "run_id": run_id,
            "exit": exit_code,
            "expected": oracle.get(case_id),
            "observed": observed,
            "subject_digest": subj_digest,
            "subject": subject_label,
            "scope": scope,
            "started_at": started,
            "finished_at": now_iso(),
        }
        write_json(raw_path, record)
        raw_digest = sha256_file(raw_path)
        record["raw_sha256"] = raw_digest
        record["raw_ref"] = raw_path.relative_to(out_dir).as_posix()
        cases_out.append(record)
        if exit_code != 0:
            failures.append(case_id)
    problems = []
    subject_real = Path(subject_dir).resolve()
    out_real = Path(out_dir).resolve()
    outputs_inside_subject = (out_real == subject_real
                              or subject_real in out_real.parents)
    if not outputs_inside_subject and tree_digest(subject_dir) != subj_digest:
        problems.append("SUBJECT_TREE_CHANGED")
    verdict = ("PASS" if not failures and not problems
               and [c["case_id"] for c in cases_out] == exact_ids else "FAIL")
    receipt = {
        "schema_version": 1,
        "kind": "PAASES_ASSURANCE_RECORD",
        "generator": "pa_ases.assure.run_exact_set",
        "run_id": run_id,
        "run_attempt": 1,
        "scope": scope,
        "subject": subject_label,
        "subject_tree_digest": subj_digest,
        "exact_set": exact_ids,
        "cases": cases_out,
        "failures": failures,
        "problems": problems,
        "subject_tree_checked": not outputs_inside_subject,
        "verdict": verdict,
        "created_at": now_iso(),
        "product_claim": None,
    }
    if gate_binding is not None:
        receipt["gate_binding"] = gate_binding
    receipt["receipt_digest"] = sha256_bytes(canonical_json({k: v for k, v in receipt.items()
                                                              if k != "receipt_digest"}).encode())
    write_json(out_dir / f"receipt-{run_id}.json", receipt)
    write_json(out_dir / "latest.json", receipt)
    with open(out_dir / "index.jsonl", "a", encoding="utf-8") as fh:
        fh.write(canonical_json({"run_id": run_id, "verdict": verdict,
                                 "subject_tree_digest": subj_digest, "sha256": receipt["receipt_digest"]}) + "\n")
    return receipt


def consume(receipt_path: Path, *, expected_exact: list[str], expected_subject_digest: str,
            oracle: dict, raw_root: Path | None = None, expected_scope: str | None = None,
            max_age_seconds: float | None = None,
            expected_run_id: str | None = None,
            expected_attempt: int | str | None = None,
            allow_legacy: bool = False,
            expected_grant_id: str | None = None,
            expected_lease_id: str | None = None,
            expected_attempt_id: str | None = None) -> dict:
    """Consumer-side independent re-adjudication of a receipt (no self-report trust).

    R38: the receipt shape used to decide its own strictness.  Declaring any
    generator other than ``pa_ases.assure.run_exact_set`` skipped the verdict,
    failures, oracle and per-case binding checks, so a receipt that said
    ``FAIL`` was accepted.  A foreign generator is now refused unless the caller
    explicitly admits legacy evidence, and even then the verdict, failures,
    oracle and case bindings are enforced.
    """
    problems = []
    try:
        receipt = read_json(Path(receipt_path))
    except Exception:  # noqa: BLE001
        return {"ok": False, "verdict": "REJECTED",
                "problems": ["RECEIPT_UNREADABLE"], "mode": "legacy",
                "receipt_digest": None, "checked_at": now_iso()}
    if not isinstance(receipt, dict):
        return {"ok": False, "verdict": "REJECTED",
                "problems": ["RECEIPT_INVALID"], "mode": "legacy",
                "receipt_digest": None, "checked_at": now_iso()}
    generator = receipt.get("generator")
    strict = generator == "pa_ases.assure.run_exact_set"
    # The frozen legacy shape omits ``generator`` altogether.  A receipt that
    # *names* some other generator is claiming a shape the consumer was never
    # asked to trust; that is refused unless the caller admits legacy evidence.
    if generator not in (None, "") and not strict and not allow_legacy:
        problems.append("FOREIGN_GENERATOR")
    if not expected_exact:
        problems.append("EXPECTED_EXACT_EMPTY")
    elif len(expected_exact) != len(set(expected_exact)):
        problems.append("EXPECTED_EXACT_DUPLICATE")
    oracle_dict = oracle if isinstance(oracle, dict) else {}
    genuine = receipt.get("kind") == "PAASES_ASSURANCE_RECORD"
    if not genuine:
        problems.append("FOREIGN_RECEIPT")
    # A receipt that says it failed may never be consumed as evidence, in any
    # shape.  (A foreign/tampered record is already rejected above; adding a
    # second code there would only change its frozen observation.)
    if genuine and (receipt.get("verdict") != "PASS" or receipt.get("failures")):
        problems.append("SUMMARY_NOT_PASS")
    if receipt.get("problems"):
        problems.append("RUN_PROBLEMS")
    if strict and receipt.get("subject_tree_checked") is not True:
        problems.append("SUBJECT_TREE_UNVERIFIED")
    if expected_run_id is not None and str(receipt.get("run_id")) != str(expected_run_id):
        problems.append("RUN_MISMATCH")
    if expected_attempt is not None and str(receipt.get("run_attempt")) != str(expected_attempt):
        problems.append("ATTEMPT_MISMATCH")
    declared_exact = receipt.get("exact_set")
    if (not isinstance(declared_exact, list)
            or sorted(str(x) for x in declared_exact) != sorted(expected_exact)):
        problems.append("EXACT_SET_MISMATCH")
    if receipt.get("subject_tree_digest") != expected_subject_digest:
        problems.append("STALE_OR_FOREIGN_SUBJECT")
    if expected_scope is not None and receipt.get("scope") != expected_scope:
        problems.append("SCOPE_MISMATCH")
    gate_binding = receipt.get("gate_binding") if isinstance(receipt.get("gate_binding"), dict) else {}
    for label, expected, key in (
        ("GRANT", expected_grant_id, "grant_id"),
        ("LEASE", expected_lease_id, "lease_id"),
        ("ATTEMPT", expected_attempt_id, "attempt_id"),
    ):
        if expected is not None:
            if not gate_binding.get(key):
                problems.append(f"{label}_BINDING_MISSING")
            elif gate_binding.get(key) != expected:
                problems.append(f"{label}_BINDING_MISMATCH")
    if max_age_seconds is not None:
        try:
            from datetime import datetime
            created = datetime.fromisoformat(str(receipt.get("created_at")))
            age = (datetime.now(created.tzinfo) - created).total_seconds()
            # A future receipt is not fresh evidence; it is a rewritten clock.
            if age < -300:
                problems.append("RECEIPT_FROM_THE_FUTURE")
            elif age > max_age_seconds:
                problems.append("STALE_RECEIPT")
        except Exception:
            problems.append("FRESHNESS_UNKNOWN")
    raw_cases = receipt.get("cases")
    if not isinstance(raw_cases, list):
        problems.append("CASES_INVALID")
        raw_cases = []
    cases = []
    for raw_case in raw_cases:
        if isinstance(raw_case, dict):
            cases.append(raw_case)
        else:
            problems.append("CASE_INVALID")
    ids = [c.get("case_id") for c in cases]
    if len(ids) != len(set(ids)):
        problems.append("DUPLICATE_CASE")
    if sorted(ids) != sorted(expected_exact):
        problems.append("MISSING_OR_EXTRA_CASE")
    if strict and [c for c in expected_exact
                   if not str(oracle_dict.get(c) or "").strip()]:
        problems.append("ORACLE_INCOMPLETE")
    for case in cases:
        if case.get("exit") != 0:
            problems.append(f"RAW_FAIL:{case.get('case_id')}")
        if strict:
            if case.get("subject_digest") != receipt.get("subject_tree_digest"):
                problems.append(f"CASE_SUBJECT_MISMATCH:{case.get('case_id')}")
            if case.get("scope") != receipt.get("scope"):
                problems.append(f"CASE_SCOPE_MISMATCH:{case.get('case_id')}")
            if case.get("subject") != receipt.get("subject"):
                problems.append(f"CASE_SUBJECT_LABEL_MISMATCH:{case.get('case_id')}")
    for case in cases:
        cid = case.get("case_id")
        obs_raw = case.get("observed")
        if not isinstance(obs_raw, dict):
            problems.append(f"CASE_OBSERVED_INVALID:{cid}")
            obs = {}
        else:
            obs = obs_raw
        if obs.get("skipped"):
            problems.append(f"SKIP:{cid}")
        if obs.get("expected_echo_only"):
            problems.append(f"SYNTHETIC_ECHO:{cid}")
        if case.get("expected") != oracle_dict.get(cid):
            problems.append(f"EXPECTED_TAMPER:{cid}")
        raw_ref = case.get("raw_ref")
        if not raw_ref:
            problems.append(f"RAW_REF_MISSING:{cid}")
        else:
            raw_base = (Path(raw_root) if raw_root is not None and str(raw_root).strip()
                        else Path(receipt_path).parent)
            try:
                raw_path = PathGuard.resolve_within(raw_base, raw_ref)
            except PaAsesError:
                problems.append(f"RAW_PATH_DENIED:{cid}")
                continue
            if not raw_path.is_file():
                problems.append(f"RAW_MISSING:{cid}")
            else:
                try:
                    raw_bytes = raw_path.read_bytes()
                except OSError:
                    problems.append(f"RAW_UNREADABLE:{cid}")
                    continue
                if sha256_bytes(raw_bytes) != case.get("raw_sha256"):
                    problems.append(f"RAW_MISMATCH:{cid}")
                else:
                    try:
                        raw_doc = json.loads(raw_bytes.decode("utf-8"))
                    except Exception:
                        raw_doc = None
                    if not isinstance(raw_doc, dict) or raw_doc.get("case_id") != cid:
                        problems.append(f"RAW_CASE_MISMATCH:{cid}")
                    elif strict and raw_doc.get("run_id") != receipt.get("run_id"):
                        problems.append(f"RAW_RUN_MISMATCH:{cid}")
                    elif raw_doc.get("observed") != obs:
                        problems.append(f"RAW_OBSERVED_MISMATCH:{cid}")
                    elif raw_doc.get("expected") != case.get("expected"):
                        problems.append(f"RAW_EXPECTED_MISMATCH:{cid}")
                    elif (raw_doc.get("subject_digest") != case.get("subject_digest")
                          or raw_doc.get("scope") != case.get("scope")
                          or raw_doc.get("exit") != case.get("exit")):
                        problems.append(f"RAW_FIELD_MISMATCH:{cid}")
                    elif (raw_doc.get("subject") != case.get("subject")):
                        problems.append(f"RAW_SUBJECT_LABEL_MISMATCH:{cid}")
    body = {k: v for k, v in receipt.items() if k != "receipt_digest"}
    try:
        sealed = receipt.get("receipt_digest") == sha256_bytes(
            canonical_json(body).encode("utf-8")
        )
    except Exception:  # noqa: BLE001
        sealed = False
    if not sealed:
        problems.append("RECEIPT_TAMPER")
    verdict = "ACCEPTED" if not problems else "REJECTED"
    return {"ok": verdict == "ACCEPTED", "verdict": verdict,
            "problems": sorted(set(problems)),
            "mode": "strict" if strict else "legacy",
            "receipt_digest": receipt.get("receipt_digest"),
            "checked_at": now_iso()}


def gate_run(jobs: dict, required_checks: list) -> dict:
    """Fail-closed CI gate (SRC05:T16).

    A path/branch skip, a skipped or cancelled job, a needs-fail dependent or a
    missing required check all block.  Job conclusions and required-check names
    are the only authority; a task tick cannot replace them.
    """
    blocked = []
    for name in required_checks:
        if name not in jobs:
            blocked.append("REQUIRED_CHECK_MISSING:" + str(name))
    for name, conclusion in sorted(jobs.items()):
        verdict = str(conclusion or "missing").lower()
        if verdict == "success":
            continue
        if verdict == "skipped":
            blocked.append("JOB_SKIPPED:" + str(name))
        elif verdict == "cancelled":
            blocked.append("JOB_CANCELLED:" + str(name))
        elif verdict == "missing":
            blocked.append("JOB_MISSING:" + str(name))
        else:
            blocked.append("JOB_FAILED:" + str(name))
    if not jobs:
        blocked.append("RUN_SKIPPED:no_jobs")
    return {"ok": not blocked, "verdict": "PASS" if not blocked else "BLOCKED",
            "blocked": blocked,
            "note": "skip/cancel/needs-fail/missing required check are all blocking"}


def check_aggregate(checks: dict) -> dict:
    """Every required check must carry an exact SHA, a source and an aggregate. (SRC04:T29)"""
    missing = []
    for name, ref in sorted((checks or {}).items()):
        if not isinstance(ref, dict):
            missing.append(str(name))
            continue
        if not str(ref.get("sha256") or "").strip():
            missing.append(str(name))
            continue
        if not str(ref.get("source") or "").strip():
            missing.append(str(name))
    aggregate = sha256_bytes(canonical_json(checks or {}).encode("utf-8"))
    if not checks:
        return {"ok": False, "verdict": "HOLD", "missing": ["<no-required-checks>"],
                "aggregate": aggregate}
    if missing:
        return {"ok": False, "verdict": "HOLD", "missing": missing, "aggregate": aggregate}
    return {"ok": True, "verdict": "PASS", "missing": [], "aggregate": aggregate}


def verify_producer(receipt: dict, *, expected_producer: str, expected_subject: str,
                    expected_scope: str, enforcement: str = "independent-verifier") -> dict:
    """Producer, subject, scope and enforcement must all be explicit (SRC04:T21)."""
    problems = []
    prod = receipt.get("producer") or {}
    if prod.get("tool") != expected_producer:
        problems.append("PRODUCER_MISMATCH")
    if prod.get("enforcement") != enforcement:
        problems.append("ENFORCEMENT_UNVERIFIED")
    if receipt.get("subject_tree_digest") != expected_subject:
        problems.append("SUBJECT_MISMATCH")
    if receipt.get("scope") != expected_scope:
        problems.append("SCOPE_MISMATCH")
    if receipt.get("product_claim") is not None:
        problems.append("SELF_CLAIM_PRESENT")
    return {"ok": not problems, "problems": problems,
            "producer": prod.get("tool"), "enforcement": prod.get("enforcement")}


# Canonical v1 A1/A2 pytest-summary hardening owned by FDE Assure.
from .assure_v1 import (  # noqa: E402,F401
    ANSI_RE,
    SUMMARYISH_RE,
    SUMMARY_RE,
    _undecorate,
    pytest_summary_allowed,
)
