import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "scripts" / "dogfood_p8.py"
SCENARIOS = ("greenfield", "brownfield", "skill", "doc", "bug", "corpus", "resume")


def canonical_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def canonical_digest(obj) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def child_env() -> dict:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    return env


def run_validator(report_path: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-B", str(RUNNER), "--validate-report", str(report_path),
         "--repo-root", str(ROOT)],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8",
        errors="replace", env=child_env(), timeout=120,
    )


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def reseal_report(report: dict) -> dict:
    report["report_digest"] = canonical_digest(
        {k: v for k, v in report.items() if k != "report_digest"})
    return report


@pytest.fixture(scope="module")
def dogfood_run(tmp_path_factory):
    out = tmp_path_factory.mktemp("dogfood-p8")
    proc = subprocess.run(
        [sys.executable, "-B", str(RUNNER), "--out", str(out),
         "--repo-root", str(ROOT)],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8",
        errors="replace", env=child_env(), timeout=300,
    )
    return {"out": out, "proc": proc}


def load_report(run) -> dict:
    path = run["out"] / "dogfood-report.json"
    assert path.is_file(), run["proc"].stdout + "\n" + run["proc"].stderr
    return read_json(path)


def test_runner_executes_seven_scenarios_with_fresh_review_receipts(dogfood_run):
    proc = dogfood_run["proc"]
    assert proc.returncode == 0, proc.stdout + "\n" + proc.stderr
    out = dogfood_run["out"]
    report = load_report(dogfood_run)

    assert report["kind"] == "AES_R2_P8_INTEGRATED_DOGFOOD_REPORT"
    assert report["status"] == "LOCAL_TEST_ENV_ONLY"
    assert report["host_authenticity_verified"] is False
    assert report["claim_ceiling"] == "TEST_ENV_ONLY_NOT_ATTESTATION"
    assert set(report["scenarios"]) == set(SCENARIOS)
    assert set(report["scenario_order"]) == set(SCENARIOS)
    assert report["summary"]["scenario_count"] == 7
    assert report["summary"]["passed"] == 7
    assert report["summary"]["failed"] == 0
    assert report["summary"]["all_rounds_within_cap"] is True
    assert report["summary"]["all_strategies_within_cap"] is True
    assert report["summary"]["all_fresh_reviewed"] is True
    assert report["summary"]["all_terminal_accepted"] is True

    body = {k: v for k, v in report.items() if k != "report_digest"}
    assert report["report_digest"] == canonical_digest(body)

    validation = read_json(out / "dogfood-validation.json")
    assert validation["ok"] is True and validation["errors"] == []
    assert validation["report_digest"] == report["report_digest"]

    for name in SCENARIOS:
        scenario = report["scenarios"][name]
        assert scenario["ok"] is True, name
        assert scenario["status"] == "LOCAL_TEST_ENV_ONLY"
        assert scenario["host_authenticity_verified"] is False
        assert 1 <= scenario["rounds_used"] <= 3
        assert scenario["max_rounds"] == 3
        assert len(scenario["rounds"]) == scenario["rounds_used"]
        assert [r["round_no"] for r in scenario["rounds"]] == list(
            range(1, scenario["rounds_used"] + 1))
        assert scenario["rounds"][-1]["state"] == "ACCEPTED"
        assert scenario["terminal_state"] == "READY"
        assert scenario["mission_terminal"] is False
        assert scenario["early_stop_verified"] is True

        per_root = Counter(row["root_cause"] for row in scenario["strategies"])
        assert all(count <= 2 for count in per_root.values()), per_root

        assert scenario["raw_logs"], name
        assert scenario["artifacts"], name
        for rel in scenario["raw_logs"] + scenario["artifacts"]:
            assert (out / rel).is_file(), rel

        receipt_path = out / scenario["review_receipt"]["path"]
        receipt = read_json(receipt_path)
        assert receipt["kind"] == "REVIEWER_RECEIPT"
        assert receipt["verdict"] == "ACCEPT"
        assert receipt["fresh_context"] is True
        assert receipt["read_only"] is True
        assert receipt["no_repair"] is True
        assert receipt["checks_failed"] == 0
        assert receipt["checks_total"] > 0
        assert receipt["reviewer_context_id"] != scenario["maker_context_id"]
        assert receipt["reviewer_context_id"] != receipt["maker_context_id"]
        receipt_body = {k: v for k, v in receipt.items() if k != "digest"}
        assert receipt["digest"] == canonical_digest(receipt_body)
        assert receipt["digest"] == scenario["review_receipt"]["digest"]
        raw_review = out / name / receipt["raw_ref"]
        assert raw_review.is_file()
        assert sha256_file(raw_review) == receipt["raw_digest"]
        assert receipt["candidate_digest"] == scenario["candidate_digest"]
        assert receipt["plan_digest"] == scenario["plan_digest"]
        assert receipt["oracle_digest"] == scenario["oracle_digest"]

        acceptance = read_json(out / scenario["acceptance_ref"])
        acceptance_body = {k: v for k, v in acceptance.items() if k != "digest"}
        assert acceptance["kind"] == "ACCEPTANCE_RECEIPT"
        assert acceptance["digest"] == canonical_digest(acceptance_body)
        assert acceptance["digest"] == scenario["acceptance_digest"]
        assert acceptance["subject_digest"] == scenario["candidate_digest"]
        assert acceptance["oracle_digest"] == scenario["oracle_digest"]
        assert acceptance["plan_digest"] == scenario["plan_digest"]
        assert acceptance["verdict"] == "ACCEPTED"
        assert acceptance["fresh_review_ref"] == "review/review-receipt.json"

        db_path = out / name / "state.db"
        con = sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        try:
            mission = con.execute(
                "SELECT rounds_used,max_rounds,state FROM missions WHERE mission_id=?",
                (scenario["mission_id"],)).fetchone()
            assert mission["state"] == "READY"
            assert mission["rounds_used"] == scenario["rounds_used"]
            assert mission["max_rounds"] == 3
            rounds = con.execute(
                "SELECT round_no,state,outcome FROM rounds WHERE mission_id=? ORDER BY round_no",
                (scenario["mission_id"],)).fetchall()
            assert [r["round_no"] for r in rounds] == list(
                range(1, scenario["rounds_used"] + 1))
            assert rounds[-1]["state"] == "ACCEPTED"
            assert rounds[-1]["outcome"] == "ACCEPTED"
        finally:
            con.close()


def test_bug_red_then_green_and_resume_keeps_rounds(dogfood_run):
    out = dogfood_run["out"]
    report = load_report(dogfood_run)

    bug = report["scenarios"]["bug"]
    assert bug["rounds_used"] == 2
    assert [r["round_no"] for r in bug["rounds"]] == [1, 2]
    assert bug["rounds"][0]["outcome"] == "FAILED"
    assert bug["rounds"][1]["state"] == "ACCEPTED"
    red = read_json(out / "bug" / "raw" / "red-pytest.json")
    green = read_json(out / "bug" / "raw" / "green-pytest.json")
    assert red["returncode"] != 0
    assert "failed" in (red["stdout"] + red["stderr"]).lower()
    assert green["returncode"] == 0
    assert "passed" in green["stdout"].lower()
    patch = (out / "bug" / "raw" / "patch.diff").read_text(encoding="utf-8")
    assert "slugify" in patch
    assert any(line.startswith("-") and not line.startswith("---")
               for line in patch.splitlines())
    assert any(line.startswith("+") and not line.startswith("+++")
               for line in patch.splitlines())
    assert len(bug["strategies"]) == 2
    assert all(row["root_cause"] == "slug-delimiter" for row in bug["strategies"])
    cap = read_json(out / "bug" / "raw" / "strategy-cap.json")
    assert cap["rejected_code"] == "STRATEGY_CAP"

    resume = report["scenarios"]["resume"]
    assert resume["rounds_used"] == 2
    assert [r["round_no"] for r in resume["rounds"]] == [1, 2]
    assert resume["rounds"][0]["outcome"] == "FAILED"
    assert resume["rounds"][1]["state"] == "ACCEPTED"
    phase_a = read_json(out / "resume" / "raw" / "phaseA.json")
    phase_b = read_json(out / "resume" / "raw" / "phaseB.json")
    assert phase_a["pid"] != phase_b["pid"]
    assert phase_a["rounds_used_after_begin"] == 1
    assert phase_a["round"] == 1
    assert phase_b["init_rounds_used"] == 1
    assert phase_b["before"]["mission"]["rounds_used"] == 1
    assert phase_b["before"]["mission"]["state"] == "IN_FLIGHT"
    assert phase_b["round_after_begin"] == 2
    assert phase_b["after"]["mission"]["rounds_used"] == 2
    output_text = (out / "resume" / "artifacts" / "resume-output.txt").read_text(
        encoding="utf-8")
    assert "resumed_without_reset=true" in output_text
    assert "round_after=2" in output_text
    assert "rounds_used_before=1" in output_text
    assert "rounds_used_after=2" in output_text

    con = sqlite3.connect((out / "resume" / "state.db").resolve().as_uri() + "?mode=ro",
                          uri=True)
    con.row_factory = sqlite3.Row
    try:
        mission = con.execute(
            "SELECT rounds_used,state FROM missions WHERE mission_id=?",
            ("dogfood-resume",)).fetchone()
        assert mission["rounds_used"] == 2 and mission["state"] == "READY"
        rounds = con.execute(
            "SELECT round_no,outcome FROM rounds WHERE mission_id=? ORDER BY round_no",
            ("dogfood-resume",)).fetchall()
        assert [(r["round_no"], r["outcome"]) for r in rounds] == [
            (1, "FAILED"), (2, "ACCEPTED")]
    finally:
        con.close()


def test_validator_rejects_tampered_reviewer_and_round_overflow(dogfood_run, tmp_path):
    out = dogfood_run["out"]
    report = load_report(dogfood_run)
    report_path = out / "dogfood-report.json"
    receipt_path = out / "greenfield" / "review" / "review-receipt.json"
    original_report_text = report_path.read_text(encoding="utf-8")
    original_receipt_text = receipt_path.read_text(encoding="utf-8")
    try:
        tampered_report = json.loads(original_report_text)
        receipt = json.loads(original_receipt_text)
        receipt["reviewer_context_id"] = tampered_report["scenarios"]["greenfield"]["maker_context_id"]
        receipt.pop("digest", None)
        receipt["digest"] = canonical_digest(receipt)
        receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n",
                                encoding="utf-8")
        tampered_report["scenarios"]["greenfield"]["review_receipt"]["digest"] = receipt["digest"]
        reseal_report(tampered_report)
        report_path.write_text(
            json.dumps(tampered_report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
        proc = run_validator(report_path)
        assert proc.returncode != 0
        payload = json.loads(proc.stdout)
        assert payload["ok"] is False
        assert any("reviewer_not_fresh_context" in e or "verify_reviewer_failed" in e
                   for e in payload["errors"]), payload["errors"]

        receipt_path.write_text(original_receipt_text, encoding="utf-8")
        overflow = json.loads(original_report_text)
        overflow["scenarios"]["greenfield"]["rounds_used"] = 4
        reseal_report(overflow)
        report_path.write_text(
            json.dumps(overflow, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
        proc2 = run_validator(report_path)
        assert proc2.returncode != 0
        payload2 = json.loads(proc2.stdout)
        assert payload2["ok"] is False
        assert any("rounds_used_out_of_cap" in e for e in payload2["errors"]), payload2["errors"]
    finally:
        receipt_path.write_text(original_receipt_text, encoding="utf-8")
        report_path.write_text(original_report_text, encoding="utf-8")

    # The untampered run still validates cleanly.
    proc3 = run_validator(report_path)
    assert proc3.returncode == 0
    assert json.loads(proc3.stdout)["ok"] is True
    assert report["report_digest"]


def test_ci_candidate_workflow_uses_hash_locked_runner():
    lock_text = (ROOT / "requirements-aes-ci.lock").read_text(encoding="utf-8")
    req_lines = [line.strip() for line in lock_text.splitlines()
                 if line.strip() and not line.strip().startswith("#")]
    assert any(line.startswith("pytest==") for line in req_lines)
    hashes = [part for line in req_lines for part in line.split()
              if part.startswith("--hash=sha256:")]
    assert len(hashes) >= 5
    for item in hashes:
        value = item.split("sha256:", 1)[1]
        assert len(value) == 64
        int(value, 16)
    assert "pytest" in lock_text and "pluggy" in lock_text and "iniconfig" in lock_text

    workflow = (ROOT / ".github" / "workflows" / "aes-global-p8-candidate.yml").read_text(
        encoding="utf-8")
    assert "workflow_dispatch:" in workflow
    assert "permissions:" in workflow and "contents: read" in workflow
    assert "python -m pip install --require-hashes -r requirements-aes-ci.lock" in workflow
    assert "python -B -m pytest -q -p no:cacheprovider" in workflow
    assert "pip install --quiet pytest" not in workflow
    assert "candidate" in workflow.lower()
    pinned = [line for line in workflow.splitlines() if "uses:" in line]
    assert pinned
    for line in pinned:
        ref = line.split("uses:", 1)[1].strip().split()[0]
        assert "@" in ref
        assert len(ref.split("@", 1)[1]) == 40
