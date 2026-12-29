import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

from aes.p2 import wave3 as w3
from aes.r21 import governance as gov
from aes.r21.common import R21Error, canonical_digest, seal, write_json
from aes.r23 import four_gates as fg
from aes.r23 import trust_anchors

ROOT = Path(__file__).resolve().parents[1]


def test_chore_lane_never_downgrades_protected_shipped_paths(tmp_path):
    ok_zip = w3.classify_chore("zip", ["evidence/delivery/a.zip"])
    assert ok_zip["ok"] is True
    assert ok_zip["version_bump"] is False and ok_zip["full_seal"] is False
    w3.verify_chore_receipt(ok_zip)
    ok_close = w3.classify_chore(
        "closeout", ["construction/AES-P2-UPGRADE-2026-12-29-01/CLOSEOUT-REPORT.md"])
    assert ok_close["ok"] is True and ok_close["full_seal"] is False
    ok_readme = w3.classify_chore(
        "readme", ["evidence/README.md"], after_closeout=True)
    assert ok_readme["ok"] is True and ok_readme["version_bump"] is False
    # Shipped/protected surfaces cannot silently become chores.
    for kind, path in (("zip", "release/aes.zip"),
                       ("readme", "README.md"),
                       ("closeout", "CLOSEOUT.md"),
                       ("readme", "src/aes/cli.py")):
        bad = w3.classify_chore(kind, [path])
        assert bad["ok"] is False
        assert "PROTECTED_SURFACE_CHORE_REFUSED" in bad["errors"]
        assert bad["full_seal"] is False
    bump = w3.classify_chore(
        "zip", ["evidence/x.zip"], request_version_bump=True)
    assert bump["ok"] is False and "UNPLANNED_VERSION_BUMP" in bump["errors"]


def _load_v_test_module():
    path = Path(__file__).with_name("test_pev3_gate_antiritual.py")
    spec = importlib.util.spec_from_file_location("p2_v_fixture_mod", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_gate_bound_claim_and_handwritten_claims_fail(tmp_path, monkeypatch):
    mod = _load_v_test_module()
    anchors = tmp_path / "anchors"
    anchors.mkdir()
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", anchors)
    trust_anchors.write_pinned_json("verifier-trust-store.json", {
        "schema_version": 1, "kind": "AES_PEV3_VERIFIER_TRUST_STORE",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "keys": [{"key_id": f"vk{i}",
                  "principal": ("independent-reviewer-1" if i < 2 else ("r1" if i == 2 else "r2")),
                  "public_key_pem": pub}
                 for i, (_priv, pub) in enumerate(mod._VERIFY_KEYS)],
    })
    v_doc = mod._v_doc()
    v_doc["subject_digest"] = "a" * 64
    v_doc["verified_subject_digest"] = "a" * 64
    v_doc["verifier"]["signatures"] = [
        mod._sign_verifier("V", v_doc, mod._VERIFY_KEYS[2][0], "vk2", "r1"),
        mod._sign_verifier("V", v_doc, mod._VERIFY_KEYS[3][0], "vk3", "r2"),
    ]
    binding = mod._binding("V")
    gate_receipt = fg.gate_v_acceptance(v_doc, authors=["main"], binding=binding)
    assert gate_receipt["ok"] is True, gate_receipt["errors"]
    subject = v_doc["subject_digest"]
    scope = "d" * 64
    oracle = "e" * 64
    plan = "f" * 64
    acc = w3.bind_gate_v_receipt(
        gate_receipt, v_doc, authors=["main"], binding=binding,
        subject_digest=subject, scope_digest=scope,
        oracle_digest=oracle, plan_digest=plan, root=ROOT)
    claim = w3.emit_gate_claim_marker(
        acc, claim_id="CLM-P2-GATE", subject_digest=subject,
        scope_digest=scope, oracle_digest=oracle, plan_digest=plan)
    marker = claim["marker"]
    good_doc = f"Status gate marker\nRELEASED {marker}\n"
    good = w3.verify_claim_document_strict(
        good_doc, {claim["receipt"]["claim_id"]: claim["receipt"]},
        subject_digest=subject,
        acceptances={acc["acceptance_digest"]: acc})
    assert good["ok"] is True and good["claimed"] is True
    # The sealed acceptance can be resolved from the local pinned store too.
    store_root = tmp_path / "aes-root"
    stored_path = w3.store_gate_acceptance(acc, root=store_root)
    assert stored_path.is_file()
    good_stored = w3.verify_claim_document_strict(
        good_doc, {claim["receipt"]["claim_id"]: claim["receipt"]},
        subject_digest=subject, root=store_root)
    assert good_stored["ok"] is True and good_stored["claimed"] is True
    # Bare handwritten ACCEPT and RELEASED fail as unclaimed.
    for text in ("RELEASED without a marker\n", "ACCEPT without a marker\n"):
        bad = w3.verify_claim_document_strict(text, {})
        assert bad["ok"] is False
        assert bad["reason_code"] == "UNCLAIMED_HANDWRITTEN_CLAIM"
    # Caller-built acceptance dictionaries are refused.
    with pytest.raises(R21Error) as exc:
        w3.emit_gate_claim_marker(
            {"verdict": "PASS", "subject_digest": subject, "receipt_digest": "b" * 64,
             "acceptance_digest": "c" * 64},
            claim_id="CLM-FORGED", subject_digest=subject, scope_digest=scope,
            oracle_digest="e" * 64, plan_digest="f" * 64)
    assert exc.value.code == "GATE_V_BOUND_ACCEPTANCE_REQUIRED"
    # A generic r21 claim receipt without gate acceptance binding is not enough.
    unbound = gov.emit_claim_receipt(
        {"verdict": "PASS", "subject_digest": subject, "receipt_digest": "b" * 64,
         "acceptance_digest": "c" * 64, "claim_ceiling": "TEST_ENV_ONLY"},
        claim_id="CLM-UNBOUND", subject_digest=subject, scope_digest=scope,
        oracle_digest="e" * 64, plan_digest="f" * 64)
    unbound_doc = f"RELEASED {gov.render_claim_marker(unbound)}\n"
    rejected = w3.verify_claim_document_strict(
        unbound_doc, {unbound["claim_id"]: unbound}, subject_digest=subject)
    assert rejected["ok"] is False and rejected["reason_code"] == "CLAIM_NOT_GATE_GENERATED"
    # Generic claim receipt + forged 64-hex gate_acceptance_digest + reseal
    # must fail as CLAIM_NOT_GATE_GENERATED (no pinned/recomputable acceptance).
    forged_generic = gov.emit_claim_receipt(
        {"verdict": "PASS", "subject_digest": subject, "receipt_digest": "b" * 64,
         "acceptance_digest": "c" * 64, "claim_ceiling": "TEST_ENV_ONLY"},
        claim_id="CLM-FORGED-GATE", subject_digest=subject, scope_digest=scope,
        oracle_digest=oracle, plan_digest=plan)
    forged_generic["gate_acceptance_digest"] = canonical_digest({"forged": "not-a-gate-acceptance"})
    forged_generic = seal(
        {k: v for k, v in forged_generic.items() if k != "digest"}, digest_key="digest")
    forged_doc = "RELEASED " + gov.render_claim_marker(forged_generic) + "\n"
    forged_res = w3.verify_claim_document_strict(
        forged_doc, {forged_generic["claim_id"]: forged_generic}, subject_digest=subject)
    assert forged_res["ok"] is False
    assert forged_res["reason_code"] == "CLAIM_NOT_GATE_GENERATED"
    assert forged_res["claimed"] is False
    # A sealed acceptance whose raw v_doc no longer recomputes Gate V fails.
    fake_acc = dict(acc)
    fake_vdoc = json.loads(json.dumps(v_doc))
    fake_vdoc["results"][0]["outcome"] = "FAIL"
    fake_acc["v_doc"] = fake_vdoc
    fake_acc["v_doc_sha256"] = canonical_digest(fake_vdoc)
    fake_acc.pop("acceptance_digest")
    fake_acc = seal(fake_acc, digest_key="acceptance_digest")
    fake_rec = dict(claim["receipt"])
    fake_rec["gate_acceptance_digest"] = fake_acc["acceptance_digest"]
    fake_rec.pop("digest", None)
    fake_rec = seal(fake_rec, digest_key="digest")
    fake_res = w3.verify_claim_document_strict(
        "RELEASED " + gov.render_claim_marker(fake_rec) + "\n",
        {fake_rec["claim_id"]: fake_rec}, subject_digest=subject,
        acceptances={fake_acc["acceptance_digest"]: fake_acc})
    assert fake_res["ok"] is False and fake_res["reason_code"] == "CLAIM_NOT_GATE_GENERATED"
    # Forged gate receipt digest cannot bind.
    forged = dict(gate_receipt)
    forged["ok"] = True
    forged["receipt_digest"] = "0" * 64
    with pytest.raises(R21Error) as exc2:
        w3.bind_gate_v_receipt(
            forged, v_doc, authors=["main"], binding=binding,
            subject_digest=subject, scope_digest=scope, root=ROOT)
    assert exc2.value.code == "GATE_V_RECEIPT_NOT_RECOMPUTED"
    # A self-consistent forged acceptance whose embedded Gate-V receipt was
    # never recomputed from v_doc cannot emit a gate-bound marker.
    fake_gr = {
        "schema_version": 1, "kind": "AES_PEV3_GATE_V_RECEIPT", "gate": "V",
        "ok": True, "verdict": "PASS_TEST_ENV_ONLY", "errors": [],
    }
    fake_gr["receipt_digest"] = canonical_digest(fake_gr)
    fake_acc = {
        "schema_version": 1, "kind": "AES_GATE_V_BOUND_ACCEPTANCE",
        "verdict": "PASS", "subject_digest": subject, "scope_digest": scope,
        "oracle_digest": oracle, "plan_digest": plan,
        "receipt_digest": fake_gr["receipt_digest"],
        "gate_receipt_digest": fake_gr["receipt_digest"],
        "gate_v_receipt": fake_gr, "authors": ["main"],
        "v_doc": v_doc, "v_doc_sha256": canonical_digest(v_doc),
        "gate_binding_digest": canonical_digest(binding),
        "recomputed_by": "CALLER_FORGERY", "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    fake_acc = seal(fake_acc, digest_key="acceptance_digest")
    with pytest.raises(R21Error) as fexc:
        w3.emit_gate_claim_marker(
            fake_acc, claim_id="CLM-FORGED-SELF", subject_digest=subject,
            scope_digest=scope, oracle_digest=oracle, plan_digest=plan)
    assert fexc.value.code == "GATE_V_RECOMPUTE_FAILED"


def test_finding_reconcile_exact_count_and_resolvable_proof(tmp_path):
    root = tmp_path / "repo"
    (root / "evidence").mkdir(parents=True)
    p1 = root / "evidence" / "f1.txt"
    p2 = root / "evidence" / "f2.txt"
    p1.write_text("proof one\n", encoding="utf-8")
    p2.write_text("proof two\n", encoding="utf-8")
    h1 = hashlib.sha256(p1.read_bytes()).hexdigest()
    h2 = hashlib.sha256(p2.read_bytes()).hexdigest()
    lanes = {"lane-a": ["F1", "F2"]}
    rows = [
        {"id": "F1", "disposition": "FIXED", "evidence_path": "evidence/f1.txt",
         "evidence_digest": h1},
        {"id": "F2", "disposition": "NOT_APPLICABLE", "evidence_path": "evidence/f2.txt",
         "evidence_digest": h2},
    ]
    ok = w3.reconcile_findings_exact(lanes, rows, declared_count=2, root=root)
    assert ok["gate_pass"] is True and ok["counts_exact"] is True
    # dropped finding
    dropped = w3.reconcile_findings_exact(lanes, rows[:1], declared_count=2, root=root)
    assert dropped["gate_pass"] is False and dropped["missing_findings"] == ["F2"]
    # same count but swapped id must still fail exact set reconciliation
    swap_rows = [dict(rows[0]), dict(rows[1], id="F9")]
    swap = w3.reconcile_findings_exact(lanes, swap_rows, declared_count=2, root=root)
    assert swap["gate_pass"] is False and swap["counts_match"] is True
    # count mismatch exact compare
    bad_count = w3.reconcile_findings_exact(lanes, rows, declared_count=3, root=root)
    assert bad_count["gate_pass"] is False
    assert "DECLARED_COUNT_MISMATCH" in bad_count["count_errors"]
    # fake hash or missing file cannot be a disposition proof
    fake = [dict(rows[0], evidence_digest="0" * 64), rows[1]]
    bad_proof = w3.reconcile_findings_exact(lanes, fake, declared_count=2, root=root)
    assert bad_proof["gate_pass"] is False
    assert any("EVIDENCE_PROOF_UNRESOLVED:F1" in e for e in bad_proof["proof_errors"])
    no_proof = [dict(rows[0], evidence_path=None), rows[1]]
    bad_proof2 = w3.reconcile_findings_exact(lanes, no_proof, declared_count=2, root=root)
    assert bad_proof2["gate_pass"] is False
    # Combined gate fails if any component fails.
    gate = w3.run_wave3_gate(
        claim_text="ACCEPT\n", claim_receipts={}, lanes=lanes,
        finding_rows=rows, declared_count=1, root=root)
    assert gate["ok"] is False
    gate_ok = w3.run_wave3_gate(
        lanes=lanes, finding_rows=rows, declared_count=2, root=root)
    assert gate_ok["ok"] is True
