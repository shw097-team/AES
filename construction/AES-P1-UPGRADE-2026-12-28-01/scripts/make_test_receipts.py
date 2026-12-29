"""Build the final-subject test receipt and the V3-11 10-item self-check
result from the actual full pytest log (no fabricated outcomes)."""
from __future__ import annotations

import hashlib
import json
import platform
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AES = ROOT / "AES"
CON = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AES / "src"))

from aes import full_scope  # noqa: E402

LOG = CON / "evidence/T15/PYTEST-FULL.log"
EXIT = CON / "evidence/T15/PYTEST-FULL.exit.txt"
EV = AES / "evidence/p1-pev3"

NODE_RE = re.compile(r"^(\S+::\S+)\s+(PASSED|FAILED|SKIPPED|ERROR|XFAIL|XPASS)\b")
SUMMARY_RE = re.compile(
    r"(\d+) failed, (\d+) passed, (\d+) skipped|(\d+) passed, (\d+) skipped|(\d+) passed")

V3_ITEMS = [
    ("1", "分級 fail-up／anti-gaming",
     ["tests/test_pev3_touch_surface.py"]),
    ("2", "研究 Gate R 負例/正例",
     ["tests/test_pev3_gate_antiritual.py::test_gate_r_positive",
      "tests/test_pev3_gate_antiritual.py::test_gate_r_negatives"]),
    ("3", "AMBP Gate A 負例/正例",
     ["tests/test_pev3_gate_antiritual.py::test_gate_a_positive",
      "tests/test_pev3_gate_antiritual.py::test_gate_a_negatives",
      "tests/test_pev3_gate_antiritual.py::test_gate_policy_bindings_dedicated_and_no_generic_auto",
      "tests/test_pev3_ambp_r23.py"]),
    ("4", "實作 Gate I／真實 facts",
     ["tests/test_pev3_gate_antiritual.py::test_gate_i_positive",
      "tests/test_pev3_gate_antiritual.py::test_gate_i_negatives",
      "tests/test_pev3_facts_probe.py", "tests/test_pev3_e2e.py"]),
    ("5", "驗收 Gate V／Owner 分欄",
     ["tests/test_pev3_gate_antiritual.py::test_gate_v_positive_pending_owner_is_not_accepted",
      "tests/test_pev3_gate_antiritual.py::test_gate_v_negatives",
      "tests/test_pev3_owner_split.py"]),
    ("6", "殘餘帳 hash-chain／重開",
     ["tests/test_pev3_residual_ledger.py"]),
    ("7", "發布門 facts／grant／readback",
     ["tests/test_pev3_release_gate.py"]),
    ("8", "零裁決 POLICY_NOT_COVERED safe-hold",
     ["tests/test_pev3_v3_selfcheck.py::test_selfcheck_8_zero_decision_unknown_action_safe_hold_not_auto"]),
    ("9", "外部 attestation 上限 TEST_ENV_ONLY",
     ["tests/test_pev3_v3_selfcheck.py::test_selfcheck_9_local_digest_without_trust_root_stays_test_env_only",
      "tests/test_pev3_trust_root.py::test_blocker_classification_unknown_fails_closed"]),
    ("10", "無新 runtime／daemon／第二帳本",
     ["tests/test_pev3_v3_selfcheck.py::test_selfcheck_10_no_new_runtime_daemon_or_second_ledger",
      "tests/test_pev3_transition_points.py",
      "tests/test_pev3_countersign_sampling.py"]),
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    if not LOG.is_file() or not EXIT.is_file():
        print("MISSING_TEST_LOG")
        return 2
    exit_code = int(EXIT.read_text(encoding="ascii").strip())
    text = LOG.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    outcomes: dict[str, str] = {}
    for ln in lines:
        m = NODE_RE.match(ln)
        if m:
            outcomes[m.group(1)] = m.group(2)
    tail = "\n".join(lines[-5:])
    failed = len(re.findall(r"\bFAILED\b", tail))
    m = re.search(r"(\d+) failed, (\d+) passed(?:, (\d+) skipped)?", tail)
    if m:
        failed, passed, skipped = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
    else:
        m2 = re.search(r"(\d+) passed(?:, (\d+) skipped)?", tail)
        if not m2:
            print("NO_PYTEST_SUMMARY_LINE")
            return 2
        failed, passed, skipped = 0, int(m2.group(1)), int(m2.group(2) or 0)
    subject, count = full_scope._subject_from_root(AES)
    closure = json.loads((EV / "P1-CLOSURE.json").read_text(encoding="utf-8"))
    bound = bool(closure.get("subject_digest") == subject
                 and closure.get("file_count") == count)
    all_green = (exit_code == 0 and failed == 0 and bound)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def resolve(prefix: str) -> list[str]:
        if "::" in prefix:
            return [prefix] if prefix in outcomes else []
        return [k for k in outcomes if k.startswith(prefix + "::")]

    items = []
    for item_id, title, prefixes in V3_ITEMS:
        nodes = []
        for pre in prefixes:
            nodes.extend(resolve(pre))
        nodes = sorted(set(nodes))
        ok = bool(nodes) and all(outcomes[n] == "PASSED" for n in nodes)
        items.append({
            "item": item_id, "title": title, "ok": ok,
            "status": "PASS_TEST_ENV_ONLY" if ok else "UNVERIFIED_OR_FAILED",
            "tests": [{"nodeid": n, "outcome": outcomes[n]} for n in nodes],
            "test_count": len(nodes),
        })

    v3doc = {
        "schema_version": 1, "kind": "AES_PEV3_V3_SELFCHECK_RESULTS",
        "created_at": now, "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "subject_digest": subject, "file_count": count,
        "closure_bound": bound, "full_suite_exit_code": exit_code,
        "all_10_ok": all(i["ok"] for i in items), "items": items,
        "raw_pytest_log_ref": "construction/AES-P1-UPGRADE-2026-12-28-01/evidence/T15/PYTEST-FULL.log",
        "raw_pytest_log_sha256": sha(LOG),
    }
    (EV / "V3-SELFCHECK-RESULTS.json").write_bytes(
        (json.dumps(v3doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))

    tdoc = {
        "schema_version": 1, "kind": "AES_P1_FULL_TEST_RECEIPT",
        "created_at": now, "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "subject_digest": subject, "file_count": count,
        "subject_bound": bound,
        "argv": ["python", "-B", "-m", "pytest", "-v", "-o", "addopts=",
                 "-p", "no:cacheprovider", "v1/tests", "tests"],
        "cwd": str(AES), "python": platform.python_version(),
        "exit_code": exit_code, "passed": passed, "failed": failed,
        "skipped": skipped, "all_green": all_green,
        "raw_log_ref": "construction/AES-P1-UPGRADE-2026-12-28-01/evidence/T15/PYTEST-FULL.log",
        "raw_log_sha256": sha(LOG), "raw_log_bytes": LOG.stat().st_size,
        "raw_exit_ref": "construction/AES-P1-UPGRADE-2026-12-28-01/evidence/T15/PYTEST-FULL.exit.txt",
        "raw_exit_sha256": sha(EXIT),
    }
    (EV / "TEST-RESULT-SUMMARY.json").write_bytes(
        (json.dumps(tdoc, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    print(json.dumps({"exit_code": exit_code, "passed": passed, "failed": failed,
                      "skipped": skipped, "subject_bound": bound,
                      "all_10_ok": v3doc["all_10_ok"],
                      "items_ok": [i["ok"] for i in items]}, ensure_ascii=False))
    return 0 if all_green else 1


if __name__ == "__main__":
    raise SystemExit(main())
