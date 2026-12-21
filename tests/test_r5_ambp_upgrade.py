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

    assert __version__ == "0.6.1"
    assert AMBP_REVISION == "2026.12.21-r7"
    p = load_profile(ROOT)
    assert p["product_version"] == "0.6.1"
    assert p["ambp_revision"] == "2026.12.21-r7"
    assert p["claim_status"] == {
        "native_plan_e2e": "LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION",
        "formal_release": "RELEASED_MAIN_PRIMARY_V0_6_1",
    }
    try:
        dist = version("aes-stack")
    except PackageNotFoundError:
        dist = None
    if dist is not None:
        assert dist == "0.6.1"
    pyproject = _text(ROOT / "pyproject.toml")
    assert 'version = "0.6.1"' in pyproject
    lock = json.loads(_text(ROOT / "core" / "AES.lock.json"))
    bundle = json.loads(_text(AMBP / "bundle" / "bundle.json"))
    a = lock["components"]["AES"]
    assert a["version"] == "0.6.1"
    assert a["ambp_revision"] == "2026.12.21-r7"
    assert a["ambp_bundle_digest"] == bundle["bundle_digest"]
    assert a["ambp_bundle_content_digest"] == bundle["content_digest"]
    assert a["governance_status"] == "AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION"
    assert a["release_status"] == "MAIN_PRIMARY_RELEASED_V0_6_1"
    assert a["runtime_status"] == "V061_R2_CORE_IMPLEMENTED_LOCAL_TESTED"
    assert "R2_P0_TO_P7_IMPLEMENTED_LOCAL_TESTED" in a["r2_target_status"]
    assert "R2_P7_PG_OWNER_PROMOTED_RELEASED" in a["r2_target_status"]
    assert "R2_P8_AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED" in a["r2_target_status"]
    assert lock["claim_boundaries"]["host_authenticity_verified"] is False
    assert lock["claim_boundaries"]["native_plan_e2e"] == "LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION"
    assert lock["claim_boundaries"]["formal_release"] == "RELEASED_MAIN_PRIMARY_V0_6_1"
    assert lock["new_schedulers"] == 0 and lock["new_runtimes"] == 0


def test_acceptance_status_discipline_and_doc_nodes():
    lines = _text(AMBP / "acceptance" / "cases.tsv").splitlines()
    assert len(lines) == 77
    rows = {}
    for line in lines[1:]:
        fields = line.split("\t")
        assert len(fields) == 6
        assert all(f.strip() for f in fields), fields[0]
        rows[fields[0]] = fields
    assert set(rows) == {f"AC-AES-{i:02d}" for i in range(1, 77)}
    for i in range(1, 37):
        assert rows[f"AC-AES-{i:02d}"][5] == "PASS_TESTED"
    for i in range(37, 48):
        f = rows[f"AC-AES-{i:02d}"]
        assert f[5] == "DOC_CONTRACT_TESTED"
        assert "tests/test_r5_ambp_upgrade.py::test_ambp_doc_contracts" in f[4]
        assert f"REQ-AES-{i - 11:03d}" == f[2]
    for i in range(48, 57):
        f = rows[f"AC-AES-{i:02d}"]
        assert f[5] == "PASS_TESTED"
        assert not f[4].startswith("PLANNED:")
        assert f"REQ-AES-{i - 22:03d}" == f[2]
    for i in range(57, 59):
        f = rows[f"AC-AES-{i:02d}"]
        assert f[5] == "PLANNED"
        assert f[4].startswith("PLANNED:")
        assert f"REQ-AES-{i - 22:03d}" == f[2]
    for i in range(59, 77):
        f = rows[f"AC-AES-{i:02d}"]
        if i in (59, 69, 70, 71, 73, 76):
            assert f[5] == "DOC_CONTRACT_TESTED"
        else:
            assert f[5] == "PLANNED" and f[4].startswith("PLANNED:")


def test_ambp_doc_contracts():
    spec = _text(AMBP / "openspec" / "changes" / "build-aes" / "specs" / "aes" / "spec.md")
    btext = _bundle_text()
    g = _text(AMBP / "GOAL.md")
    master = _text(AMBP / "MASTER-BLUEPRINT.md")
    b03 = _text(AMBP / "blueprint" / "03-architecture-contracts.md")
    for i in range(26, 37):
        assert f"REQ-AES-{i:03d}" in spec
        assert f"REQ-AES-{i:03d}" in btext
    required = [
        "AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION",
        "V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED",
        "IMPLEMENTED_LOCAL_TESTED",
        "GoalBinding", "TaskSpec", "PlanRevision", "NativeBindingReceipt",
        "DispatchTicket", "HostEventEnvelope", "HostEventVerificationReceipt",
        "DelegationReceipt", "ExecutionGrant", "GrantVerificationReceipt",
        "LaneLease", "EffectAttempt", "AcceptanceReceipt", "ReviewerReceipt",
        "CKRSResearchRequest", "CKRSResearchHandoff", "AESIntegrationEvidenceManifest",
        "HOST_RAW_VERIFIED_LOCAL", "COOPERATIVE_OBSERVATION",
        "NATIVE_BINDING_UNAVAILABLE", "UNENFORCED_NATIVE_DIRECT",
        "R2-P0", "R2-P1", "R2-P2", "R2-P3", "R2-P4", "R2-P5", "R2-P6",
        "R2-P7", "R2-P7-PG", "R2-P8", "Open Owner Decisions",
        "DoR", "PLANNED", "DOC_CONTRACT_TESTED",
    ]
    for token in required:
        assert token in btext or token in spec, token
    for token in ("AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION",
                  "V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED", "PLANNED"):
        assert token in g and token in master
    for token in ("append-only", "CAS", "REVISION_INVALIDATED",
                  "verify-grant", "HOST_RAW_VERIFIED_LOCAL",
                  "SINGLE_LANE_JUSTIFIED", "P7-PG", "ENFORCED"):
        assert token in b03 or token in btext, token
    # Substantive contract clauses (not just names).
    for token in (
        "plans、plan_revisions、dispatch_tickets、host_events",
        "execution_grants、grant_verifications、lane_leases、delegations",
        "effect_attempts、acceptance_bindings、reviewer_receipts、research_handoffs",
        "legacy", "保留",
        "sha256(scope|goal_digest|logical_operation|target|semantic_input_digest)",
        "sha256(plan_revision|round|lane|nonce)",
        "subject_digest、goal_digest、plan_digest、exact_cases",
        "test_raw_ref、fresh_review_ref、round_no、verdict、digest",
        "telemetry", "UNKNOWN", "no-progress",
        "PRODUCT_HOLD", "license PENDING", "formal_release", "NOT_AUTHORIZED",
        "DoR",
    ):
        hay = btext + "\n" + spec
        assert token in hay, token
    for i in range(1, 15):
        assert f"r2 R{i} trace" in btext, i
    for i in range(0, 12):
        assert f"r2 T-C{i} trace" in btext, i


def test_bundle_is_self_contained_when_copied(tmp_path):
    dst = tmp_path / "bundle"
    shutil.copytree(AMBP / "bundle", dst)
    res = verify_bundle(dst)
    assert res["ok"] is True and res["revision"] == "2026.12.21-r7"
    p2 = _text(dst / "packs" / "02-domain-requirements.md")
    p3 = _text(dst / "packs" / "03-architecture-contracts.md")
    p4 = _text(dst / "packs" / "04-implementation-verification.md")
    for i in range(26, 37):
        assert f"REQ-AES-{i:03d}" in p2
    for token in ("ExecutionGrant", "LaneLease", "PlanRevision",
                  "R2 phase gates", "Enforcement matrix", "Claim ceiling",
                  "Open Owner Decisions", "IMPLEMENTED_LOCAL_TESTED"):
        assert token in p3, token
    for token in ("AC-AES-37", "AC-AES-47", "AC-AES-48", "AC-AES-58"):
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
    assert "native Plan E2E `LIMITED`（本機無" not in text
    assert "fixture" in text
    assert "宿主永久" in text or "永久沒有 Native Plan" in text or "永久無 Native Plan" in text
    assert "DESCRIPTIVE_ONLY" in text
    profile = json.loads(_text(ROOT / "core" / "profiles" / "aes-joint.json"))
    assert set(profile["claim_status"]) == {"native_plan_e2e", "formal_release"}
    assert "retired_claim" not in profile["claim_status"]
    assert profile["claim_status"]["native_plan_e2e"] != "LIMITED_PORTABLE_FALLBACK_ON_HOST_WITHOUT_NATIVE_PLAN"


def test_sources_spec_cases_and_bundle_are_synchronized():
    src = json.loads(_text(AMBP / "sources.json"))
    spec = _text(AMBP / "openspec" / "changes" / "build-aes" / "specs" / "aes" / "spec.md")
    assert src["mission_id"] == "AES"
    assert src["revision"] == "2026.12.21-r7"
    assert len(src["turns"]) == 20 and any(t["id"] == "U13" for t in src["turns"]) and any(t["id"] == "U16" for t in src["turns"])
    assert [r["id"] for r in src["requirements"]] == [f"REQ-AES-{i:03d}" for i in range(1, 48)]
    assert [t["task_id"] for t in src["dag"]] == [f"T{i:02d}" for i in range(1, 51)]
    assert [a["id"] for a in src["acceptance_cases"]] == [f"AC-AES-{i:02d}" for i in range(1, 77)]
    for i in range(1, 48):
        assert f"### Requirement: REQ-AES-{i:03d}" in spec or f"### Requirement: REQ-AES-{i:03d} —" in spec
    assert spec.count("#### Scenario") >= 27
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
    assert len(rows) == 76
    assert [a["id"] for a in src["acceptance_cases"]] == [f"AC-AES-{i:02d}" for i in range(1, 77)]
    for a in src["acceptance_cases"]:
        assert a["expected"] == rows[a["id"]][3], a["id"]
    ac33 = rows["AC-AES-33"][3]
    assert "17 turns/36 REQ/38 DAG/58 AC" in ac33
    assert "15 turns/25 REQ/27 DAG" not in ac33
    # Bundle pack04 is compiled from sources acceptance_cases -> same text.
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
    assert (ROOT / "evidence" / "loop" / "LOOP-LOG-v0.5.0.md").is_file()
