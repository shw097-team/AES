"""Behavioral tests for the protected fail-closed review gate verifier."""
from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from aes.r23 import review_gate

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "aes_gate_verify", ROOT / "bootstrap" / "gate_verify.py")
gate_verify = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(gate_verify)


def _kp():
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    key = ec.generate_private_key(ec.SECP256R1())
    priv = key.private_bytes(serialization.Encoding.PEM,
                             serialization.PrivateFormat.PKCS8,
                             serialization.NoEncryption())
    pub = key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo).decode()
    return priv, pub


def _fixture(tmp_path):
    priv1, pub1 = _kp()
    priv2, pub2 = _kp()
    trust = {
        "schema_version": 1, "kind": review_gate.TRUST_KIND,
        "claim_ceiling": "TEST_ENV_ONLY",
        "reviewers": {
            "R1_STRUCTURAL": {
                "role": "R1_STRUCTURAL", "principal": "AESReviewerR1",
                "key_id": "r1-key",
                "key_thumbprint": review_gate.public_key_thumbprint(pub1),
                "public_key_pem": pub1, "non_exportable_os_key": True,
                "os_principal_verified": True, "revoked": False,
            },
            "R2_ADVERSARIAL": {
                "role": "R2_ADVERSARIAL", "principal": "AESReviewerR2",
                "key_id": "r2-key",
                "key_thumbprint": review_gate.public_key_thumbprint(pub2),
                "public_key_pem": pub2, "non_exportable_os_key": True,
                "os_principal_verified": True, "revoked": False,
            },
        },
    }
    trust_path = tmp_path / "trust-store.json"
    trust_path.write_text(json.dumps(trust), encoding="utf-8")
    pin_path = tmp_path / "trust-store.pin.json"
    pin_path.write_text(json.dumps({
        "trust_store_digest": review_gate.canonical_digest(trust),
        "trust_store_sha256": hashlib.sha256(trust_path.read_bytes()).hexdigest(),
    }), encoding="utf-8")
    codex = tmp_path / "codex.exe"
    codex.write_bytes(b"appx-codex-test-fixture")
    codex_sha = hashlib.sha256(codex.read_bytes()).hexdigest()
    subject = "c" * 64
    run_id = "r23-p0-" + subject[:12]
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def signed(role, principal, key_id, thumb, priv, nonce, **over):
        doc = {
            "schema_version": 1, "kind": review_gate.VERDICT_KIND,
            "reviewer_role": role, "reviewer_principal": principal,
            "key_id": key_id, "key_thumbprint": thumb,
            "subject_digest": subject, "tree_digest": subject, "file_count": 3,
            "decided_at": now, "nonce": nonce, "model": "deepseek-v4.1-flash",
            "session_id": "session-" + role,
            "command": [codex.as_posix(), "exec", "--json",
                        "--sandbox", "read-only", "--cd", str(tmp_path)],
            "exit_code": 0, "verdict": "ACCEPT", "blocking_findings": [],
            "blocker_count": 0, "read_only": True, "no_repair": True,
            "fresh_context": True, "requested_run_id": run_id,
        }
        doc.update(over)
        return review_gate.sign_verdict_with_key(doc, private_key_pem=priv)

    r1 = signed("R1_STRUCTURAL", "AESReviewerR1", "r1-key",
                trust["reviewers"]["R1_STRUCTURAL"]["key_thumbprint"],
                priv1, "nonce-r1-0123456789abcdef")
    r2 = signed("R2_ADVERSARIAL", "AESReviewerR2", "r2-key",
                trust["reviewers"]["R2_ADVERSARIAL"]["key_thumbprint"],
                priv2, "nonce-r2-0123456789abcdef")

    def write_role(role, v):
        d = tmp_path / "archive" / run_id / role
        d.mkdir(parents=True, exist_ok=True)
        vp = d / "verdict.json"
        vp.write_text(json.dumps(v), encoding="utf-8")
        rr = {
            "kind": "AES_REVIEWER_RUNNER_RECEIPT", "run_id": run_id,
            "role": role, "subject_digest": subject, "file_count": 3,
            "verdict_sha256": hashlib.sha256(vp.read_bytes()).hexdigest(),
            "verdict_decision": v["verdict"],
            "blocking_findings": v["blocking_findings"],
            "review": {"exit_code": 0},
            "write_probe": {"denied": True},
            "rollout": {"found": True},
            "runtime": {"runtime_kind": "APPX_CODEX_EXE",
                        "codex_exe": codex.as_posix(),
                        "codex_exe_sha256": codex_sha},
        }
        rp = d / "runner-receipt.json"
        rp.write_text(json.dumps(rr), encoding="utf-8")
        return vp, rp

    p1 = write_role("R1", r1)
    p2 = write_role("R2", r2)
    return {
        "trust": trust_path, "pin": pin_path, "codex": codex.as_posix(),
        "codex_sha": codex_sha, "subject": subject, "run_id": run_id,
        "r1": p1, "r2": p2, "signed": signed, "priv1": priv1, "priv2": priv2,
        "thumb1": trust["reviewers"]["R1_STRUCTURAL"]["key_thumbprint"],
        "thumb2": trust["reviewers"]["R2_ADVERSARIAL"]["key_thumbprint"],
        "archive": tmp_path / "archive",
    }


def test_p0_08_gate_verifier_accept_reject_invalid_and_tamper(tmp_path, monkeypatch):
    monkeypatch.setattr(
        gate_verify.Path, "home",
        classmethod(lambda cls: tmp_path / "not-a-user-home"))
    fx = _fixture(tmp_path)
    kwargs = dict(
        role="R1", run_id=fx["run_id"], verdict_path=fx["r1"][0],
        runner_path=fx["r1"][1], trust_store_path=fx["trust"],
        trust_pin_path=fx["pin"], subject_digest=fx["subject"],
        file_count=3, expected_codex_exe=fx["codex"],
        expected_codex_sha256=fx["codex_sha"],
    )
    accept = gate_verify.verify_role(**kwargs)
    assert accept["ok"] is True and accept["status"] == "ACCEPT", accept["errors"]
    assert accept["exit_code"] == 0
    # Tampering the runner receipt hash is invalid (exit 4), never ACCEPT.
    bad_runner = json.loads(fx["r1"][1].read_text(encoding="utf-8"))
    bad_runner["verdict_sha256"] = "0" * 64
    rp = tmp_path / "bad-runner.json"
    rp.write_text(json.dumps(bad_runner), encoding="utf-8")
    invalid = gate_verify.verify_role(**{**kwargs, "runner_path": rp})
    assert invalid["ok"] is False and invalid["status"] == "INVALID"
    assert invalid["exit_code"] == 4
    assert "RUNNER_VERDICT_SHA_MISMATCH" in invalid["errors"]
    # A validly signed REJECT is a valid REJECT (exit 3), not silently ACCEPT.
    reject = fx["signed"](
        "R2_ADVERSARIAL", "AESReviewerR2", "r2-key", fx["thumb2"],
        fx["priv2"], "nonce-r2-reject-0123456789",
        verdict="REJECT", blocking_findings=["B1"], blocker_count=1)
    vpath = fx["archive"] / fx["run_id"] / "R2" / "verdict.json"
    vpath.write_text(json.dumps(reject), encoding="utf-8")
    rr = json.loads((fx["archive"] / fx["run_id"] / "R2" /
                     "runner-receipt.json").read_text(encoding="utf-8"))
    rr["verdict_sha256"] = hashlib.sha256(vpath.read_bytes()).hexdigest()
    rr["verdict_decision"] = "REJECT"
    rr["blocking_findings"] = ["B1"]
    (fx["archive"] / fx["run_id"] / "R2" / "runner-receipt.json").write_text(
        json.dumps(rr), encoding="utf-8")
    rej = gate_verify.verify_role(
        role="R2", run_id=fx["run_id"], verdict_path=vpath,
        runner_path=fx["archive"] / fx["run_id"] / "R2" / "runner-receipt.json",
        trust_store_path=fx["trust"], trust_pin_path=fx["pin"],
        subject_digest=fx["subject"], file_count=3,
        expected_codex_exe=fx["codex"], expected_codex_sha256=fx["codex_sha"])
    assert rej["ok"] is False and rej["status"] == "REJECT"
    assert rej["exit_code"] == 3
    # Missing verdict is invalid.
    miss = gate_verify.verify_role(**{**kwargs, "verdict_path": tmp_path / "missing.json"})
    assert miss["status"] == "INVALID" and miss["exit_code"] == 4


def test_p0_08_gate_scripts_do_not_unconditionally_set_ok_true():
    gate = (ROOT / "bootstrap" / "run_review_gate.ps1").read_text(encoding="utf-8")
    guardian = (ROOT.parent / "construction/AES-P0-RCA-2026-12-27-01/p0-8" /
                "review_gate_guardian.ps1").read_text(encoding="utf-8")
    assert 'gate["ok"] = $true' not in gate
    assert 'status = "ACCEPTED"' in gate
    assert "REVIEW_REJECTED" in gate
    assert "exit (if" not in guardian
    assert "accepted_ledger_updated" in guardian
    assert "SUBJECT_ALREADY_ATTEMPTED" in guardian


def test_p0_08_guardian_never_imports_candidate_code_and_enforces_pre_review_state():
    guardian = (ROOT.parent / "construction/AES-P0-RCA-2026-12-27-01/p0-8" /
                "review_gate_guardian.ps1").read_text(encoding="utf-8")
    assert "sys.path.insert" not in guardian
    assert "from aes import full_scope" not in guardian
    assert "from aes.r23 import validator" not in guardian
    assert "gate_identity.py" in guardian
    assert "GATE_IDENTITY_HELPER_MISSING" in guardian
    assert "FREEZE_SELF_CHECK_NOT_PRE_REVIEW_PENDING" in guardian
    assert "REVIEWED_LEDGER_CONTAINS_NON_ACCEPT_ENTRY" in guardian
    assert '$selfCheck.ok -ne $false' in guardian
    assert '[string]$selfCheck.status -ne "FAIL"' in guardian
    assert '($null -ne $selfCheck.review_gate)' in guardian
    assert '@($selfCheck.errors) -notcontains "INDEPENDENT_REVIEW_MISSING"' in guardian
    assert 'exit (if' not in guardian


def test_p0_08_gate_identity_helper_matches_candidate_subject_and_sealed_pins():
    from aes import full_scope
    from aes.r23 import validator

    expected_subject, expected_count = full_scope._subject_from_root(ROOT)
    proc = subprocess.run(
        [sys.executable, "-B", str(ROOT / "bootstrap" / "gate_identity.py"),
         "--compute-subject", str(ROOT)],
        capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert out["subject_digest"] == expected_subject
    assert out["file_count"] == expected_count
    sealed = validator.validate_sealed_pins(ROOT)
    assert out["sealed_pins_ok"] is sealed["ok"]
    assert out["sealed_pins_errors"] == sealed["errors"]
    assert out["claim_ceiling"] == "TEST_ENV_ONLY"
    assert out["host_authenticity_verified"] is False
