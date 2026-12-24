"""AMBP current contract + historical evidence discipline tests (updated for r8)."""
import json
import shutil
from pathlib import Path

from aes import AMBP_REVISION, __version__
from aes.orchestration import load_profile
from aes.paases_bridge import verify_bundle

ROOT = Path(__file__).resolve().parents[1]
AMBP = ROOT / "AMBP"


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _bundle_text() -> str:
    bundle = AMBP / "bundle"
    return "\n".join(_text(p) for p in sorted((bundle / "packs").glob("*.md")))


def test_version_profile_lock_and_status_separation():
    from importlib.metadata import PackageNotFoundError, version

    assert __version__ == "1.0.0"
    assert AMBP_REVISION == "2026.12.23-r14"
    p = load_profile(ROOT)
    assert p["product_version"] == "1.0.0"
    assert p["ambp_revision"] == "2026.12.23-r14"
    assert p["claim_status"] == {
        "native_plan_e2e": "LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION",
        "formal_release": "PACKAGED_AND_INSTALL_VERIFIED_LOCAL_NOT_TAGGED",
    }
    try:
        dist = version("aes-stack")
    except PackageNotFoundError:
        dist = None
    if dist is not None:
        assert dist == "1.0.0"
    assert 'version = "1.0.0"' in _text(ROOT / "pyproject.toml")
    lock = json.loads(_text(ROOT / "core" / "AES.lock.json"))
    bundle = json.loads(_text(AMBP / "bundle" / "bundle.json"))
    a = lock["components"]["AES"]
    assert a["version"] == "1.0.0"
    assert a["ambp_revision"] == "2026.12.23-r14"
    assert a["ambp_bundle_digest"] == bundle["bundle_digest"]
    assert a["ambp_bundle_content_digest"] == bundle["content_digest"]
    assert a["governance_status"] == "AMBP_AUTHORIZED_FOR_CONSTRUCTION"
    assert a["release_status"] == "PACKAGED_AND_INSTALL_VERIFIED_LOCAL_NOT_TAGGED"
    assert a["runtime_status"] == "V100_FULLSTACK_R14_IMPLEMENTED_LOCAL_TESTED"
    assert "R2_P0_TO_P8_IMPLEMENTED_LOCAL_TESTED" in a["r2_target_status"]
    assert "R2_P7_PG_OWNER_PROMOTED_RELEASED" in a["r2_target_status"]
    assert "R2_P8_IMPLEMENTED_LOCAL_TESTED" in a["r2_target_status"]
    assert a["r2_p8_status"] == "IMPLEMENTED_LOCAL_TESTED"
    assert lock["claim_boundaries"]["host_authenticity_verified"] is False
    assert lock["claim_boundaries"]["native_plan_e2e"] == "LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION"
    assert lock["claim_boundaries"]["formal_release"] == "PACKAGED_AND_INSTALL_VERIFIED_LOCAL_NOT_TAGGED"
    assert lock["new_schedulers"] == 0 and lock["new_runtimes"] == 0


def test_acceptance_status_discipline_and_doc_nodes():
    lines = _text(AMBP / "acceptance" / "cases.tsv").splitlines()
    assert len(lines) == 229
    rows = {}
    for line in lines[1:]:
        fields = line.split("\t")
        assert len(fields) == 6
        assert all(f.strip() for f in fields), fields[0]
        rows[fields[0]] = fields
    assert set(rows) == {f"AC-AES-{i:02d}" if i < 100 else f"AC-AES-{i}" for i in range(1, 229)}
    for i in range(1, 37):
        assert rows[f"AC-AES-{i:02d}"][5] in ("PASS_TESTED", "DOC_CONTRACT_TESTED")
    for i in range(37, 48):
        f = rows[f"AC-AES-{i:02d}"]
        assert f[5] in ("DOC_CONTRACT_TESTED", "PASS_TESTED")
        assert f"REQ-AES-{i - 11:03d}" == f[2]
    for i in range(48, 59):
        f = rows[f"AC-AES-{i:02d}"]
        assert f[5] == "PASS_TESTED"
        assert not f[4].startswith("PLANNED:")
        assert f"REQ-AES-{i - 22:03d}" == f[2]
    doc_ids = {59, 69, 70, 71, 73, 76, 93, 112}
    for i in range(59, 118):
        f = rows[f"AC-AES-{i:02d}"]
        assert f[5] in ("DOC_CONTRACT_TESTED", "PASS_TESTED")
        assert not f[4].startswith("PLANNED:")
        for req in f[2].split(","):
            assert req.strip() in _text(
                AMBP / "openspec" / "changes" / "build-aes" / "specs" / "aes" / "spec.md"
            )


def test_ambp_doc_contracts():
    spec = _text(AMBP / "openspec" / "changes" / "build-aes" / "specs" / "aes" / "spec.md")
    btext = _bundle_text()
    g = _text(AMBP / "GOAL.md")
    master = _text(AMBP / "MASTER-BLUEPRINT.md")
    b03 = _text(AMBP / "blueprint" / "03-architecture-contracts.md")
    for i in range(26, 49):
        assert f"REQ-AES-{i:03d}" in spec
    for i in range(37, 49):
        assert f"REQ-AES-{i:03d}" in btext
    required = [
        "AMBP_AUTHORIZED_FOR_CONSTRUCTION",
        "V100_FULLSTACK_R14_IMPLEMENTED_LOCAL_TESTED",
        "IMPLEMENTED_LOCAL_TESTED",
        "GoalBinding", "TaskSpec", "PlanRevision", "NativeBindingReceipt",
        "DispatchTicket", "HostEventEnvelope", "HostEventVerificationReceipt",
        "DelegationReceipt", "ExecutionGrant", "GrantVerificationReceipt",
        "LaneLease", "EffectAttempt", "AcceptanceReceipt", "ReviewerReceipt",
        "CKRSResearchRequest", "CKRSResearchHandoff", "AESIntegrationEvidenceManifest",
        "HOST_RAW_VERIFIED_LOCAL", "COOPERATIVE_OBSERVATION",
        "NATIVE_BINDING_UNAVAILABLE", "UNENFORCED_NATIVE_DIRECT",
        "R2-P0", "R2-P1", "R2-P2", "R2-P3", "R2-P4", "R2-P5", "R2-P6",
        "R2-P7", "R2-P7-PG", "R2-P8", "DoR", "DOC_CONTRACT_TESTED",
    ]
    hay = g + "\n" + master + "\n" + spec + "\n" + b03
    for token in required:
        assert token in hay, token
    for token in ("append-only", "CAS", "REVISION_INVALIDATED",
                  "verify-grant", "HOST_RAW_VERIFIED_LOCAL",
                  "SINGLE_LANE_JUSTIFIED", "P7-PG", "ENFORCED"):
        assert token in b03 or token in btext, token
    for token in (
        "plans、plan_revisions、dispatch_tickets、host_events",
        "execution_grants、grant_verifications、lane_leases、delegations",
        "effect_attempts、acceptance_bindings、reviewer_receipts、research_handoffs",
        "sha256(scope|goal_digest|logical_operation|target|semantic_input_digest)",
        "sha256(plan_revision|round|lane|nonce)",
        "subject_digest、goal_digest、plan_digest、exact_cases",
        "test_raw_ref、fresh_review_ref、round_no、verdict、digest",
        "telemetry", "UNKNOWN", "no-progress", "作品授權",
        "DoR",
    ):
        assert token in spec + "\n" + btext or token in b03, token


def test_bundle_is_self_contained_when_copied(tmp_path):
    dst = tmp_path / "bundle"
    shutil.copytree(AMBP / "bundle", dst)
    res = verify_bundle(dst)
    assert res["ok"] is True and res["revision"] == "2026.12.23-r14"
    p2 = _text(dst / "packs" / "02-domain-requirements.md")
    p3 = _text(dst / "packs" / "03-architecture-contracts.md")
    p4 = _text(dst / "packs" / "04-implementation-verification.md")
    for i in range(26, 49):
        assert f"REQ-AES-{i:03d}" in p2
    for token in ("v1-single-owner", "v1-sole-terminal", "v1-stage-gates",
                  "v1-boundaries", "v1-no-shrink"):
        assert token in p3, token
    assert "v1-stage-gates" in _text(AMBP / "blueprint" / "03-architecture-contracts.md")
    for token in ("AC-AES-37", "AC-AES-48", "AC-AES-58", "AC-AES-77"):
        assert token in p4, token


def test_retired_claim_and_fixture_inference_removed_from_current_docs():
    current = [
        ROOT / "README.md", ROOT / "AGENTS.md",
        AMBP / "README.md", AMBP / "GOAL.md", AMBP / "MASTER-BLUEPRINT.md",
        AMBP / "blueprint" / "01-intent-outcomes.md",
        AMBP / "blueprint" / "02-domain-requirements.md",
        AMBP / "blueprint" / "03-architecture-contracts.md",
        AMBP / "blueprint" / "04-implementation-verification.md",
        AMBP / "openspec" / "changes" / "build-aes" / "specs" / "aes" / "spec.md",
    ]
    text = "\n".join(_text(p) for p in current)
    assert "1+1>2" not in text
    assert "LIMITED_PORTABLE_FALLBACK_ON_HOST_WITHOUT_NATIVE_PLAN" not in text
    assert "DESCRIPTIVE_ONLY" in text
    profile = json.loads(_text(ROOT / "core" / "profiles" / "aes-joint.json"))
    assert set(profile["claim_status"]) == {"native_plan_e2e", "formal_release"}
    assert "retired_claim" not in profile["claim_status"]


def test_sources_spec_cases_and_bundle_are_synchronized():
    src = json.loads(_text(AMBP / "sources.json"))
    spec = _text(AMBP / "openspec" / "changes" / "build-aes" / "specs" / "aes" / "spec.md")
    assert src["mission_id"] == "AES"
    assert src["revision"] == "2026.12.23-r14"
    assert len(src["turns"]) == 32 and any(t["id"] == "U13" for t in src["turns"]) and any(t["id"] == "U16" for t in src["turns"])
    assert [r["id"] for r in src["requirements"]] == [f"REQ-AES-{i:03d}" for i in range(1, 131)]
    assert [t["task_id"] for t in src["dag"]] == [f"T{i:02d}" if i < 100 else f"T{i}" for i in range(1, 209)]
    assert [a["id"] for a in src["acceptance_cases"]] == [f"AC-AES-{i:02d}" if i < 100 else f"AC-AES-{i}" for i in range(1, 229)]
    for i in range(1, 131):
        assert f"### REQ-AES-{i:03d}" in spec
    assert spec.count("### REQ-AES-") >= 130
    lines = _text(AMBP / "acceptance" / "cases.tsv").splitlines()[1:]
    for line in lines:
        fields = line.split("\t")
        for req in fields[2].split(","):
            assert req.strip() in spec, req


def test_sources_acceptance_expected_matches_cases_tsv_exactly():
    src = json.loads(_text(AMBP / "sources.json"))
    rows = {}
    for line in _text(AMBP / "acceptance" / "cases.tsv").splitlines()[1:]:
        f = line.split("\t")
        rows[f[0]] = f
    assert len(rows) == 228
    assert [a["id"] for a in src["acceptance_cases"]] == [f"AC-AES-{i:02d}" if i < 100 else f"AC-AES-{i}" for i in range(1, 229)]
    for a in src["acceptance_cases"]:
        assert a["expected"] == rows[a["id"]][3], a["id"]
    p4 = _text(AMBP / "bundle" / "packs" / "04-implementation-verification.md")
    for a in src["acceptance_cases"]:
        assert f"`{a['id']}`：{a['expected']}" in p4, a["id"]


def test_v04_history_evidence_remains_present_and_immutable_paths_not_used_for_v05():
    old_receipt = json.loads(_text(ROOT / "evidence" / "tests" / "pytest-v04-receipt.json"))
    old_e2e = json.loads(_text(ROOT / "evidence" / "e2e" / "e2e-summary.json"))
    assert old_receipt["version"] == "0.4.0"
    assert old_e2e["version"] == "0.4.0"
    assert (ROOT / "evidence" / "loop" / "LOOP-LOG-v0.4.0.md").is_file()
    assert (ROOT / "evidence" / "v05" / "e2e" / "e2e-summary.json").is_file()
    assert (ROOT / "evidence" / "tests" / "pytest-v05.txt").is_file()
    assert (ROOT / "evidence" / "loop" / "LOOP-LOG-v0.6.0.md").is_file() or (ROOT / "evidence" / "loop" / "LOOP-LOG-v0.5.0.md").is_file()
