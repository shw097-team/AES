"""V3-11 self-check supporting tests + R-02/R-03 disposition + CLI non-closure."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from aes.r21 import policy_engine, policy_runtime
from aes.r23 import residual_ledger as rl
from aes.r23 import trust_root_slice as trs

REPO = Path(__file__).resolve().parents[1]


def test_selfcheck_7_write_probe_is_real_os_attempt_not_marker():
    # Attempting to create an existing directory path fails with a real OS error.
    target = REPO / "tests"  # existing directory
    ev = trs.run_write_probe(target, nonce="nonce-123")
    assert ev["created"] is False
    assert ev["os_error"] and ev["target_unchanged"] is True
    assert trs.verify_write_probe_evidence(ev, expected_nonce="nonce-123")["ok"] is True
    # Marker-only fabricated claim is rejected.
    fake = {"kind": "AES_PEV3_WRITE_PROBE_EVIDENCE", "marker_only": True,
            "created": False, "os_error": "", "target_unchanged": True,
            "nonce": "nonce-123"}
    r = trs.verify_write_probe_evidence(fake, expected_nonce="nonce-123")
    assert r["ok"] is False and "MARKER_ONLY_NOT_ACCEPTED" in r["errors"]


def test_selfcheck_8_zero_decision_unknown_action_safe_hold_not_auto():
    policy, digest, _pin = policy_runtime.load_pinned_policy()
    facts = policy_engine.make_facts(
        action_kind="SOMETHING_NEW_UNCLASSIFIED", target_scope="TASK_WORKSPACE",
        change_class="CODE", target_paths=["x.py"], reversibility="ROLLBACK_TESTED",
        evidence={"grant_valid": True, "rollback_path_recorded": True},
    )
    rec = policy_engine.evaluate(
        policy, facts, policy_digest=digest, mission_id="M-SELFCHECK",
        lane_id="selfcheck", step_id="unknown", seq=0,
        prev_receipt_hash=policy_engine.GENESIS_HASH,
    )
    assert rec["verdict"] != "AUTO"
    assert rec.get("rule_id") == "R-ESC-POLICY-NOT-COVERED"
    # Internal safe-hold does not turn into a broad owner engineering question;
    # consequence card only asks ACCEPT/REJECT on explicit worst-consequence.
    from aes.r23 import consequence_card as cc
    card = cc.make_consequence_card(
        request_and_options="Only accept or reject the finished private deliverable.",
        worst_credible_outcome_and_impact_ceiling="At most 1 local file; 0 bytes egress; 0 TWD.",
        reversibility_and_containment="Reversible by additive patch inside 30 days.",
        accept_consequence="Private acceptance only; public_release remains false.",
        reject_consequence="Automatic RCA and local rollback attempt; all work stays local.",
        evidence_digest_and_appendix={"digest": "a" * 64},
        expiry_reopen_owner="2027-01-15 or next subject change; owner_ticket=WP-PEV3",
        recommended_default_and_unknowns="Safe default reject if any check failed.",
        decision_requested="ACCEPT",
    )
    assert cc.verify_consequence_card(card)["ok"] is True


def test_selfcheck_9_local_digest_without_trust_root_stays_test_env_only(tmp_path: Path, monkeypatch):
    import hashlib
    import subprocess
    from aes.r23 import release_gate_pev3 as rg
    from aes.r23 import signing, trust_anchors
    anchors = tmp_path / "anchors"; anchors.mkdir()
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", anchors)
    origin = "https://github.com/shw097-team/AES.git"
    root = tmp_path / "repo"
    root.mkdir()

    def git(*args: str) -> str:
        cp = subprocess.run(
            ["git", "-c", f"safe.directory={root.resolve()}", "-C", str(root), *args],
            capture_output=True, text=True, encoding="utf-8")
        assert cp.returncode == 0, cp.stderr
        return cp.stdout.strip()

    git("init", "-q")
    git("config", "user.email", "t@example.invalid")
    git("config", "user.name", "t")
    (root / "README.md").write_text("x\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    git("remote", "add", "origin", origin)
    ref = git("rev-parse", "--symbolic-full-name", "HEAD")
    commit = git("rev-parse", "HEAD")
    opriv, opub = signing.generate_keypair_pem()
    rpriv, rpub = signing.generate_keypair_pem()
    vpriv, vpub = signing.generate_keypair_pem()
    fpriv, fpub = signing.generate_keypair_pem()
    trust_anchors.write_pinned_json("release-trust-store.json", {
        "schema_version": 1, "kind": "AES_PEV3_RELEASE_TRUST_STORE",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "keys": {
            "owner": [{"key_id": "o1", "public_key_pem": opub}],
            "visibility": [{"key_id": "v1", "public_key_pem": vpub}],
            "readback": [{"key_id": "r1", "public_key_pem": rpub}],
            "facts": [{"key_id": "f1", "public_key_pem": fpub}],
        }})
    remote_digest = hashlib.sha256(origin.encode()).hexdigest()
    vis = rg.make_visibility_receipt(
        remote_url_digest=remote_digest, repository_visibility="PUBLIC",
        remote_owner="OTHER", audience="PUBLIC", private_key_pem=vpriv)
    fr = rg.make_facts_receipt(
        root, target_ref=ref, target_commit=commit, private_key_pem=fpriv,
        data_classification="PRIVATE", reversibility="REVERSIBLE",
        secret_scan_clean=True)
    facts = rg.objective_facts_from_state(root, target_ref=ref, visibility_receipt=vis,
                                          facts_receipt=fr, now="2026-12-28T00:00:00Z")
    fd = rg.scope_digest_for_facts(facts)
    unsigned = rg.make_owner_grant(
        facts_digest=fd, destination_class="EXTERNAL_PUBLIC",
        subject_digest=commit, expires_at="2099-01-01T00:00:00Z",
        target_ref=ref, target_commit=commit)
    rb = rg.make_readback_receipt(ref=ref, commit=commit,
                                  remote_url_digest=remote_digest)
    out = rg.evaluate_release_action(
        root, grant=unsigned, readback=rb, visibility_receipt=vis,
        facts_receipt=fr, target_ref=ref, target_commit=commit,
        now="2026-12-28T00:00:00Z")
    assert out["published"] is False
    assert "OWNER_GRANT_SIGNATURE_INVALID_OR_MISSING" in out["errors"]
    assert out["verdict"] == "ESCALATE_OWNER_GRANT_REQUIRED"
    signed_grant = rg.make_owner_grant(
        facts_digest=fd, destination_class="EXTERNAL_PUBLIC",
        subject_digest=commit, expires_at="2099-01-01T00:00:00Z",
        target_ref=ref, target_commit=commit, private_key_pem=opriv)
    out2 = rg.evaluate_release_action(
        root, grant=signed_grant, readback=rb, visibility_receipt=vis,
        facts_receipt=fr, target_ref=ref, target_commit=commit,
        now="2026-12-28T00:00:00Z")
    assert out2["published"] is False and out2["verdict"] == "HOLD"
    assert "REMOTE_READBACK_SIGNATURE_INVALID_OR_MISSING" in out2["errors"]
    assert out["claim_ceiling"] == "TEST_ENV_ONLY"
    assert out["host_authenticity_verified"] is False


def test_selfcheck_10_no_new_runtime_daemon_or_second_ledger():
    new_modules = [
        "touch_surface.py", "residual_ledger.py", "release_gate_pev3.py",
        "consequence_card.py", "four_gates.py", "countersign_sampling.py",
        "transition_points.py", "ambp_r23.py", "budget_calibration.py",
        "trust_root_slice.py",
    ]
    for name in new_modules:
        text = (REPO / "src/aes/r23" / name).read_text(encoding="utf-8")
        for forbidden in ("threading.", "subprocess.Popen", "apscheduler",
                          "schedule.every", "CREATE TABLE", "sqlite3.connect",
                          "win32com", "schtasks", "TaskScheduler"):
            assert forbidden not in text, (name, forbidden)
    assert rl.REOPEN_MODE == "EVENT_DRIVEN_ONLY"
    # CLI reused existing aes entrypoint; no new executable/runtime package added.
    assert (REPO / "src/aes/cli.py").is_file()
    # New JSONL ledger is the single residual ledger under AMBP/governance.
    gov = REPO / "AMBP/governance"
    assert not list(gov.glob("RESIDUAL-LEDGER-*.jsonl"))
    assert (gov / "RESIDUAL-PREAUTH.json").is_file()


def test_r02_r03_disposition_and_external_review_label():
    good = {
        "five_conditions": {"F1_no_fake_completion": True, "F2_real_evidence": True,
                            "F3_traceable_rollback": True, "F4_residual_honest": True,
                            "F5_claim_ceiling": True},
        "r02": {"guardian_pipeline_retired": True, "timer_not_repaired": True,
                "historical_raw_preserved": True},
        "r03": {"historical_validate_exit_1": True,
                "historical_red_output_preserved": True,
                "acceptance_split_verified": True, "not_changed_to_green": True},
        "external_review_evidence": {"present": True,
                                     "label": "未簽章外審/異 harness 複核",
                                     "unsigned": True, "signed_verdict_claimed": False},
    }
    d = trs.dispose_r02_r03(good)
    assert d["ok"] is True and d["validate_red_preserved"] is True
    assert d["r02_disposition"].startswith("SUPERSEDED")
    assert d["r03_disposition"].startswith("SUPERSEDED")
    # Claiming a signed verdict or dropping evidence is rejected.
    bad = json.loads(json.dumps(good))
    bad["external_review_evidence"]["signed_verdict_claimed"] = True
    assert trs.dispose_r02_r03(bad)["ok"] is False
    bad2 = json.loads(json.dumps(good))
    bad2["five_conditions"]["F1_no_fake_completion"] = False
    d2 = trs.dispose_r02_r03(bad2)
    assert d2["ok"] is False and d2["r03_disposition"] == "UNVERIFIED_HOLD"


def test_cli_nonclosure_surfaces_explicitly_marked():
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1",
           "PYTHONPATH": str(REPO / "src")}
    proc = subprocess.run(
        [sys.executable, "-B", "-m", "aes", "r23", "validate", "--structural-only"],
        cwd=str(REPO), capture_output=True, text=True, encoding="utf-8",
        env=env, timeout=180,
    )
    body = json.loads(proc.stdout)
    assert body.get("closure_eligible") is False
    assert body.get("claim_scope") == "NON_CLOSURE_STRUCTURAL_ONLY"
    assert body.get("non_closure_reason") == "STRUCTURAL_ONLY_FLAG_NEVER_SATISFIES_CLOSURE"
