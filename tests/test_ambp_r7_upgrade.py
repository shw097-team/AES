"""AMBP r7 upgrade contract tests (2026.12.21-r7)."""
import json
from pathlib import Path

from aes import AMBP_REVISION, __version__
from aes.orchestration import load_profile
from aes.paases_bridge import verify_bundle

ROOT = Path(__file__).resolve().parents[1]
AMBP = ROOT / "AMBP"


def _text(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def test_r7_identity_and_authorization():
    assert __version__ == "0.6.0"
    assert AMBP_REVISION == "2026.12.21-r7"
    prof = load_profile(ROOT)
    assert prof["ambp_revision"] == "2026.12.21-r7"
    assert prof["ambp_status"] == "AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION"
    assert prof["r2_p8_status"] == "AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED"
    lock = json.loads(_text(ROOT / "core" / "AES.lock.json"))
    a = lock["components"]["AES"]
    assert a["ambp_revision"] == "2026.12.21-r7"
    assert a["governance_status"] == "AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION"
    assert "R2_P8_AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED" in a["r2_target_status"]
    assert a["release_status"] == "MAIN_PRIMARY_RELEASED_V0_6_0"
    assert (AMBP / "OWNER-AUTHORIZATION-2026-12-21-r7.md").is_file()
    cr = _text(AMBP / "governance" / "CR-REGISTER.md")
    assert "CR-AES-022" in cr and "AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION" in cr
    for fn in ("GOAL.md", "MASTER-BLUEPRINT.md", "README.md"):
        t = _text(AMBP / fn)
        assert "2026.12.21-r7" in t and "AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION" in t
        assert "R2_P8_AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED" in t or "AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED" in t


def test_r7_sources_and_acceptance():
    src = json.loads(_text(AMBP / "sources.json"))
    assert src["revision"] == "2026.12.21-r7"
    assert len(src["turns"]) == 20
    assert [r["id"] for r in src["requirements"]] == [f"REQ-AES-{i:03d}" for i in range(1, 48)]
    assert [t["task_id"] for t in src["dag"]] == [f"T{i:02d}" for i in range(1, 51)]
    assert [a["id"] for a in src["acceptance_cases"]] == [f"AC-AES-{i:02d}" for i in range(1, 77)]
    spec = _text(AMBP / "openspec" / "changes" / "build-aes" / "specs" / "aes" / "spec.md")
    b02 = _text(AMBP / "blueprint" / "02-domain-requirements.md")
    p2 = _text(AMBP / "bundle" / "packs" / "02-domain-requirements.md")
    p4 = _text(AMBP / "bundle" / "packs" / "04-implementation-verification.md")
    for i in range(37, 48):
        rid = f"REQ-AES-{i:03d}"
        assert f"### Requirement: {rid}" in spec and rid in b02 and rid in p2
    rows = {}
    for line in _text(AMBP / "acceptance" / "cases.tsv").splitlines()[1:]:
        f = line.split("\t")
        rows[f[0]] = f
    assert len(rows) == 76
    doc_ids = {59, 69, 70, 71, 73, 76}
    for i in range(59, 77):
        aid = f"AC-AES-{i:02d}"
        assert aid in rows
        assert rows[aid][5] == ("DOC_CONTRACT_TESTED" if i in doc_ids else "PLANNED")
        if i not in doc_ids:
            assert rows[aid][4].startswith("PLANNED:")
        for req in rows[aid][2].split(","):
            assert req.strip() in spec
    for a in src["acceptance_cases"]:
        if int(a["id"].split("-")[-1]) >= 59:
            assert a["expected"] == rows[a["id"]][3]
            assert f"`{a['id']}`：{a['expected']}" in p4
    dag = _text(AMBP / "bundle" / "dag.tsv")
    for i in range(39, 51):
        assert f"T{i:02d}" in dag


def test_r7_blueprint_and_toolchain_coverage():
    r7 = AMBP / "r7"
    trace = _text(r7 / "BLUEPRINT-TRACEABILITY.tsv")
    for token in ("I00", "I11", "C00", "C10", "P0", "P9", "REQ-AES-037", "REQ-AES-047", "T39", "T50", "AC-AES-59", "AC-AES-76", "BP-G-", "BP-K-", "BP-P-"):
        assert token in trace, token
    tool = _text(r7 / "TOOLCHAIN-COVERAGE.tsv")
    for token in ("AES", "CKRS", "PA-ASES Blueprint Compiler", "PA-ASES FDE Stack", "QMD", "pytest", "GitHub Actions", "gh CLI", "MISSING", "NOT_INSTALLED", "PLANNED", "INSTALLED"):
        assert token in tool, token
    selfcheck = _text(r7 / "SELF-CHECK-REPORT.md")
    for token in ("破壞性缺漏", "來源反向", "整合", "回歸", "飄移", "需求覆蓋", "工具", "防降級", "可行", "治理過重", "單一 Owner", "Native", "無人值守"):
        assert token in selfcheck, token
    gap = json.loads(_text(r7 / "DESTRUCTIVE-GAP-TESTS.json"))
    assert gap["revision"] == "2026.12.21-r7" and len(gap["cases"]) >= 8
    assert (r7 / "DRIFT-AND-COVERAGE-AUDIT.md").is_file()


def test_r7_anti_downgrade_and_status_discipline():
    lock = json.loads(_text(ROOT / "core" / "AES.lock.json"))
    assert lock["new_schedulers"] == 0 and lock["new_runtimes"] == 0
    assert lock["claim_boundaries"]["host_authenticity_verified"] is False
    rows = {}
    for line in _text(AMBP / "acceptance" / "cases.tsv").splitlines()[1:]:
        f = line.split("\t")
        rows[f[0]] = f
    # runtime P8 items must remain PLANNED (not PASS_TESTED) in AMBP r7
    for i in list(range(60, 69)) + [72, 74, 75]:
        assert rows[f"AC-AES-{i:02d}"][5] == "PLANNED"
    current = _text(ROOT / "README.md") + _text(AMBP / "GOAL.md") + _text(AMBP / "blueprint" / "01-intent-outcomes.md")
    assert "DESCRIPTIVE_ONLY" in current
    assert "1+1>2" not in current
    # remote/local CKRS tree mismatch is recorded (not silently ignored)
    tool = _text(AMBP / "r7" / "TOOLCHAIN-COVERAGE.tsv")
    assert "b5a4a6a" in tool and "6fbabda" in tool and "BINDING_MISMATCH" in tool


def test_r7_bundle_lock_and_runtime_sync():
    bundle = ROOT / "AMBP" / "bundle"
    res = verify_bundle(bundle)
    assert res["ok"] is True and res["revision"] == "2026.12.21-r7"
    b = json.loads(_text(bundle / "bundle.json"))
    lock = json.loads(_text(ROOT / "core" / "AES.lock.json"))
    a = lock["components"]["AES"]
    assert a["ambp_bundle_digest"] == b["bundle_digest"]
    assert a["ambp_bundle_content_digest"] == b["content_digest"]
    rt = ROOT / "plugin-dist" / "aes" / "runtime"
    assert "2026.12.21-r7" in _text(rt / "src" / "aes" / "__init__.py")
    assert "2026.12.21-r7" in _text(rt / "core" / "profiles" / "aes-joint.json")
    assert json.loads(_text(rt / "core" / "AES.lock.json"))["components"]["AES"]["ambp_bundle_digest"] == b["bundle_digest"]
    assert (rt / "AMBP" / "bundle" / "bundle.json").read_bytes() == (bundle / "bundle.json").read_bytes()
    assert (rt / "AMBP" / "acceptance" / "cases.tsv").read_bytes() == (AMBP / "acceptance" / "cases.tsv").read_bytes()


def test_r7_evidence_artifacts_exist():
    for rel in ("evidence/r7/SELF-CHECK.json", "evidence/r7/LOOP-LOG-v0.5.0-r7.md", "evidence/tests/pytest-v07.txt", "evidence/tests/pytest-v07-receipt.json"):
        assert (ROOT / rel).is_file(), rel
    sc = json.loads(_text(ROOT / "evidence" / "r7" / "SELF-CHECK.json"))
    assert sc["revision"] == "2026.12.21-r7" and sc["status"] in ("PASS", "PASS_WITH_OPEN_PLANNED")
