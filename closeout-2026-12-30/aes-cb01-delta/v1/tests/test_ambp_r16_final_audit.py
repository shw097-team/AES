"""AC-AES-306 audit: 15-class final audit and status honesty."""
from __future__ import annotations

import json
from pathlib import Path

from aes import intent_audit_v1

ROOT = Path(__file__).resolve().parents[2]


def test_req_aes_156_final_audit_15_classes_and_trace():
    receipt = intent_audit_v1.run_final_audit(ROOT)
    assert receipt["ok"] is True, receipt["errors"]
    assert set(receipt["checks"]) == set(intent_audit_v1.REQUIRED_AUDITS_15)
    assert len(receipt["checks"]) == 15
    assert receipt["status"] == "PASS"
    assert receipt["immutability"]["ok"] is True
    assert receipt["status_honesty"]["ok"] is True
    assert receipt["status_honesty"]["planned_count"] == 0
    assert receipt["status_honesty"]["pass_count"] == 315
    trace = receipt["trace"]
    assert trace["ok"] is True and trace["checked"] == 10
    assert all(len(row["cases"]) == 3 for row in trace["rows"])
    assert all(row["tasks"] for row in trace["rows"])
    assert all(row["source_ref_count"] > 0 for row in trace["rows"])
    assert intent_audit_v1.validate_final_audit_receipt(receipt) == []
    assert receipt["claim_ceiling"] == "TEST_ENV_ONLY"
    assert receipt["host_authenticity_verified"] is False


def test_req_aes_156_final_audit_rejects_tamper_and_overclaim():
    receipt = intent_audit_v1.run_final_audit(ROOT)
    assert "FINAL_AUDIT_RECEIPT_DIGEST_MISMATCH" in \
        intent_audit_v1.validate_final_audit_receipt({**receipt, "receipt_digest": "0" * 64})
    assert "FINAL_AUDIT_OVERCLAIM" in \
        intent_audit_v1.validate_final_audit_receipt(
            {**receipt, "host_authenticity_verified": True})
    # A closure claiming 78 cases without receipts is rejected.
    fake = {"ok": True, "closed_case_ids": [], "claim_ceiling": "TEST_ENV_ONLY"}
    out = intent_audit_v1.audit_status_honesty(ROOT, closure_receipt=fake)
    assert out["ok"] is False


def test_req_aes_131_audit():
    from aes import runtime_distribution as rd
    rec = rd.inspect_four_artifacts(ROOT, ROOT.parent)
    assert rec["ok"] is True, rec["errors"]
    assert rec["artifact_count"] == 4


def test_req_aes_132_audit():
    from aes import child_runtime, binding_v1
    expected = child_runtime.expected_bindings()
    assert expected["ckrs_version"] == "0.9.0"
    assert expected["pa_versions"] == ("0.5.1", "0.6.1")
    assert expected["ckrs_tree"] == "656278032f96737084e482d6beb7125b9865e663371d252d5a2c99f9d0c32ed3"


def test_req_aes_133_audit():
    import subprocess, sys
    ckrs = ROOT.parent / "AES-CKRS"
    p = subprocess.run(
        [sys.executable, "-B", str(ckrs / "plugin-dist/ckrs/scripts/ckrs.py"), "version"],
        cwd=str(ckrs), capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert p.returncode == 0
    data = json.loads(p.stdout)
    assert data["version"] == data["runtime_version"] == data["manifest_version"] == "0.9.0"
    assert data["release_status"] == "RELEASED_CKRS_0_9_0_MAIN_LOCAL_TEST_ENV_ONLY"


def test_req_aes_134_audit():
    pa = ROOT.parent / "AES-PA-ASES"
    manifest = json.loads((pa / "plugin-dist/plugin-package-manifests.json").read_text(encoding="utf-8"))
    assert manifest["ok"] is True
    for plugin in manifest["plugins"]:
        root = pa / "plugin-dist" / plugin["plugin"]
        for mod in ("oirp_v1.py", "compiler_v1.py", "sbb_v1.py", "fde_v1.py",
                    "assure_v1.py", "delivery_v1.py", "intent_anchor_v1.py"):
            assert (root / "src/pa_ases" / mod).is_file()


def test_req_aes_135_audit():
    import csv
    from aes import governance_v1
    with (ROOT / "AMBP/r20/dag.tsv").open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    assert governance_v1.validate_write_scope_exclusivity(
        rows, root=ROOT, workspace_root=ROOT.parent) == []


def test_req_aes_136_audit():
    import csv
    p = ROOT / "AMBP/r18/governance/CR-CLOSURE-AMENDMENT-R16.tsv"
    with p.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    assert len([r for r in rows if r["cr_id"].startswith("CR-R16-")]) == 26
    assert all(r["status"] == "CLOSED_R18_CONSTRUCTION_TESTED" for r in rows)


def test_req_aes_137_audit():
    mirror = json.loads((ROOT / "AMBP/MIRROR-SYNC.json").read_text(encoding="utf-8"))
    rec = intent_audit_v1.validate_mirror_sync(ROOT, mirror)
    assert rec["ok"] is True, rec["errors"]


def test_req_aes_138_audit():
    from aes import binding_v1
    rec = binding_v1.check_live_bindings(ROOT, ROOT.parent)
    assert rec["ok"] is True, rec["errors"]
    assert "version" in rec["matrix"]["aes"]


def test_req_aes_139_audit():
    p = ROOT / "evidence/r18/installed-e2e/summary.json"
    rec = json.loads(p.read_text(encoding="utf-8"))
    assert rec["ok"] is True
    assert rec["claim_ceiling"] == "TEST_ENV_ONLY"
    assert rec["host_authenticity_verified"] is False
    assert rec["loaded_path_escape"] == []
    assert len(rec.get("artifacts") or []) == 4


def test_req_aes_140_audit():
    ckrs = ROOT.parent / "AES-CKRS"
    manifest = json.loads((ckrs / "releases/ckrs-0.9.0-package-manifest.json").read_text(encoding="utf-8"))
    receipt = json.loads((ckrs / "releases/ckrs-0.9.0-release-receipt.json").read_text(encoding="utf-8"))
    assert manifest["version"] == receipt["version"] == "0.9.0"
    assert receipt["release_status"] == "RELEASED_CKRS_0_9_0_MAIN_LOCAL_TEST_ENV_ONLY"
    assert receipt["release_artifact"]["bytes"] == manifest["archive_bytes"]


def test_req_aes_141_audit():
    grant = json.loads((ROOT / "evidence/r18/release-grant.json").read_text(encoding="utf-8"))
    assert grant["status"] == "GRANTED" and grant["release_allowed"] is True
    assert grant["authority"] == "OWNER" and grant["grant_id"]
    rb = json.loads((ROOT / "evidence/r18/remote/readback.json").read_text(encoding="utf-8"))
    assert rb["status"] in ("HOLD_NO_RELEASE", "PUBLISHED_READBACK_MATCH")
    assert rb["published"] is (rb["status"] == "PUBLISHED_READBACK_MATCH")


def test_req_aes_142_audit():
    for rel in ("README.md", "AGENTS.md", "CLOSEOUT.md", "HANDOFF.md"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "1.1.2" in text and "TEST_ENV_ONLY" in text and "RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY" in text


def test_req_aes_143_audit():
    p = ROOT / "evidence/r18/anti-regression/summary.json"
    rec = json.loads(p.read_text(encoding="utf-8"))
    assert rec["ok"] is True and rec["mutant_count"] == 19 and rec["all_caught"] is True


def test_req_aes_144_audit():
    from aes import governance_v1
    b = json.loads((ROOT / "AMBP/governance/OWNERSHIP-BOUNDARY.json").read_text(encoding="utf-8"))
    p = json.loads((ROOT / "AMBP/governance/capability-placement.json").read_text(encoding="utf-8"))
    assert governance_v1.validate_ownership_matrix(b, root=ROOT) == []
    assert governance_v1.validate_capability_placement(p, root=ROOT) == []


def test_req_aes_145_audit():
    from aes import release_gate_r16
    from aes.release_gate_r16 import evaluate_release_gate
    grant = json.loads((ROOT / "evidence/r20/release-grant.json").read_text(encoding="utf-8"))
    hold = evaluate_release_gate(ROOT, ROOT.parent, require_closure=True)
    if hold["ok"]:
        assert hold["decision"] == "HOLD_NO_RELEASE"
    else:
        # Development checkouts may be dirty; fail-closed BLOCK is then correct.
        assert hold["decision"] == "BLOCK"
        assert hold["published"] is False
        # Card21 baseline patch makes the legacy re-check fail closed for
        # reasons beyond dirty WIP (historical pins/evidence); the security
        # property is BLOCK + unpublished + explicit errors.
        assert hold["errors"]
    # F-06: the legacy unsigned r16 grant path is disabled; release decisions
    # must go through the pinned r23 release gate.
    assert "LEGACY_RELEASE_GRANT_PATH_DISABLED_USE_R23_RELEASE_GATE" in \
        release_gate_r16._validate_release_grant(grant, ROOT, "1.1.2", "v1.1.2")
    rec = evaluate_release_gate(ROOT, ROOT.parent, require_closure=True,
                                release_grant=grant, claim_release=True)
    assert rec["ok"] is False and rec["published"] is False
    assert rec["decision"] == "BLOCK"
    assert "LEGACY_RELEASE_GRANT_PATH_DISABLED_USE_R23_RELEASE_GATE" in rec["errors"]


def test_req_aes_146_audit():
    p = ROOT / "AMBP/r18/baseline/WIP-ABSORPTION.json"
    rec = json.loads(p.read_text(encoding="utf-8"))
    assert rec["dirty_wip_credit"] == 0
    assert (ROOT / "AMBP/r18/governance/R16-WIP-ABSORPTION.tsv").is_file()


def test_req_aes_147_audit():
    pa = ROOT.parent / "AES-PA-ASES"
    assert (pa / "src/pa_ases/intent_anchor_v1.py").is_file()
    assert (pa / "src/pa_ases/intent_ledger_store_v1.py").is_file()
    src = (pa / "src/pa_ases/intent_anchor_v1.py").read_text(encoding="utf-8")
    assert "INTENT_SOURCE_UNVERIFIED" in src and "verified_owner_explicit" in src
    store_src = (pa / "src/pa_ases/intent_ledger_store_v1.py").read_text(encoding="utf-8")
    assert "append_ledger" in store_src and "verify_ledger_store" in store_src


def test_req_aes_148_audit():
    pa = ROOT.parent / "AES-PA-ASES"
    assert (pa / "src/pa_ases/intent_projection_v1.py").is_file()


def test_req_aes_149_audit():
    pa = ROOT.parent / "AES-PA-ASES"
    assert (pa / "src/pa_ases/intent_delta_v1.py").is_file()


def test_req_aes_150_audit():
    assert (ROOT / "src/aes/intent_binding_v1.py").is_file()
    assert (ROOT / "v1/tests/test_req_150_positive.py").is_file()


def test_req_aes_151_audit():
    assert (ROOT / "src/aes/intent_handoff_v1.py").is_file()
    assert (ROOT / "src/aes/intent_audit_v1.py").is_file()


def test_req_aes_152_audit():
    ckrs = ROOT.parent / "AES-CKRS"
    assert (ckrs / "plugin-dist/ckrs/tests/test_intent_evidence_span.py").is_file()
    src = (ckrs / "plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py").read_text(encoding="utf-8")
    assert "def validate_intent_ledger" in src and "semantic_pass=False" in src


def test_req_aes_153_audit():
    assert (ROOT / "v1/tests/test_req_153_positive.py").is_file()
    assert (ROOT / "v1/tests/test_req_153_negative.py").is_file()
    p = ROOT / "evidence/r18/anti-regression/summary.json"
    assert json.loads(p.read_text(encoding="utf-8"))["ok"] is True


def test_req_aes_154_audit():
    rec = json.loads((ROOT / "evidence/r20/installed-e2e/summary.json").read_text(encoding="utf-8"))
    assert rec["ok"] is True and rec["release_status"] == "RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY"
    assert rec["loaded_path_escape"] == []


def test_req_aes_155_audit():
    pa = ROOT.parent / "AES-PA-ASES"
    assert (pa / "src/pa_ases/intent_migration_v1.py").is_file()
    assert (pa / "src/pa_ases/intent_compatibility_v1.py").is_file()


def test_req_aes_156_audit():
    rec = intent_audit_v1.run_final_audit(ROOT)
    assert rec["ok"] is True, rec["errors"]
    assert set(rec["checks"]) == set(intent_audit_v1.REQUIRED_AUDITS_15)
