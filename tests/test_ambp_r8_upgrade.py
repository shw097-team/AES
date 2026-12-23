"""AMBP current contract tests (updated for r9 / AES 0.9.0; r8 history preserved)."""
import json
from pathlib import Path

from aes import AMBP_REVISION, __version__
from aes.orchestration import load_profile
from aes.paases_bridge import verify_bundle

ROOT = Path(__file__).resolve().parents[1]
AMBP = ROOT / "AMBP"
PLUGIN = ROOT / "plugin-dist" / "aes"


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _rows() -> dict[str, list[str]]:
    rows = {}
    for line in _text(AMBP / "acceptance" / "cases.tsv").splitlines()[1:]:
        fields = line.split("\t")
        rows[fields[0]] = fields
    return rows


def test_r8_identity_and_authorization():
    assert __version__ == "1.0.0"
    assert AMBP_REVISION == "2026.12.23-r14"
    prof = load_profile(ROOT)
    assert prof["product_version"] == "1.0.0"
    assert prof["ambp_revision"] == "2026.12.23-r14"
    assert prof["r2_p8_status"] == "IMPLEMENTED_LOCAL_TESTED"
    assert prof["plugin_bindings"] == {
        "pa-ases-blueprint-compiler": "0.5.0",
        "pa-ases-fde-stack": "0.4.0",
        "ckrs": "0.7.0",
    }
    lock = json.loads(_text(ROOT / "core" / "AES.lock.json"))
    a = lock["components"]["AES"]
    assert lock["status"] == "PACKAGED_AND_INSTALL_VERIFIED_LOCAL_NOT_TAGGED"
    assert a["version"] == "1.0.0" and a["ambp_revision"] == "2026.12.23-r14"
    assert a["release_status"] == "PACKAGED_AND_INSTALL_VERIFIED_LOCAL_NOT_TAGGED"
    assert a["release_tag"] == "v1.0.0"
    assert a["r2_p8_status"] == "IMPLEMENTED_LOCAL_TESTED"
    assert "R2_P8_IMPLEMENTED_LOCAL_TESTED" in a["r2_target_status"]
    assert (AMBP / "OWNER-AUTHORIZATION-2026-12-21-r10.md").is_file()
    assert (AMBP / "OWNER-AUTHORIZATION-2026-12-21-r11.md").is_file()
    cr = _text(AMBP / "governance" / "CR-REGISTER.md")
    assert "CR-AES-025" in cr and "R2-P8" in cr and "CR-AES-026" in cr
    for fn in ("GOAL.md", "MASTER-BLUEPRINT.md", "README.md"):
        t = _text(AMBP / fn)
        assert "2026.12.23-r14" in t
        assert "AMBP_AUTHORIZED_FOR_CONSTRUCTION" in t
        assert "1.0.0" in t
        assert "PLANNED" not in t and "AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED" not in t


def test_r8_sources_and_acceptance():
    src = json.loads(_text(AMBP / "sources.json"))
    assert src["revision"] == "2026.12.23-r14"
    assert len(src["turns"]) == 32 and src["turns"][-1]["id"] == "U32"
    assert [r["id"] for r in src["requirements"]] == [f"REQ-AES-{i:03d}" for i in range(1, 131)]
    assert [t["task_id"] for t in src["dag"]] == [f"T{i:02d}" if i < 100 else f"T{i}" for i in range(1, 209)]
    assert [a["id"] for a in src["acceptance_cases"]] == [f"AC-AES-{i:02d}" if i < 100 else f"AC-AES-{i}" for i in range(1, 229)]
    spec = _text(AMBP / "openspec" / "changes" / "build-aes" / "specs" / "aes" / "spec.md")
    b02 = _text(AMBP / "blueprint" / "02-domain-requirements.md")
    p2 = _text(AMBP / "bundle" / "packs" / "02-domain-requirements.md")
    p4 = _text(AMBP / "bundle" / "packs" / "04-implementation-verification.md")
    for i in range(37, 73):
        rid = f"REQ-AES-{i:03d}"
        assert f"### {rid}" in spec
        assert rid in b02
        if i <= 48:
            assert rid in p2
    rows = _rows()
    assert len(rows) == 228
    doc_ids = {59, 69, 70, 71, 73, 76, 93, 112}
    for i in range(59, 118):
        aid = f"AC-AES-{i:02d}"
        assert rows[aid][5] in ("DOC_CONTRACT_TESTED", "PASS_TESTED")
        assert not rows[aid][4].startswith("PLANNED:")
    for i in (57, 58, 60, 61, 62, 63, 64, 65, 66, 67, 68, 72, 74, 75):
        assert rows[f"AC-AES-{i:02d}"][5] == "PASS_TESTED"
    for status in (r[5] for r in rows.values()):
        assert status in ("PASS_TESTED", "DOC_CONTRACT_TESTED")
    for a in src["acceptance_cases"]:
        assert a["expected"] == rows[a["id"]][3]
        if a["id"] <= "AC-AES-77":
            assert f"`{a['id']}`：{a['expected']}" in p4
    dag = _text(AMBP / "bundle" / "dag.tsv")
    for i in range(39, 84):
        assert f"T{i:02d}" in dag


def test_r8_blueprint_and_toolchain_coverage():
    r8 = AMBP / "r8"
    trace = _text(r8 / "BLUEPRINT-TRACEABILITY.tsv")
    for token in ("I00", "I11", "C00", "C10", "P0", "P9", "REQ-AES-037", "REQ-AES-048",
                  "T39", "T51", "AC-AES-59", "AC-AES-77", "PASS_TESTED", "IMPLEMENTED_LOCAL_TESTED"):
        assert token in trace, token
    tool = _text(r8 / "TOOLCHAIN-COVERAGE.tsv")
    for token in ("AES", "CKRS", "PA-ASES Blueprint Compiler", "FDE Stack", "QMD",
                  "pytest", "GitHub Actions", "gh CLI", "PLANNED_RUNTIME_GAP=0",
                  "0.7.0", "0.6.0", "0.4.0", "0.2.0", "6ec12a4d", "optional-todo"):
        assert token in tool, token
    selfcheck = _text(r8 / "SELF-CHECK-REPORT.md")
    for token in ("破壞性缺漏", "來源反向", "整合", "回歸", "飄移", "需求覆蓋", "工具",
                  "防降級", "可行", "治理", "單一 Owner", "Native", "無人值守"):
        assert token in selfcheck, token
    gap = json.loads(_text(r8 / "DESTRUCTIVE-GAP-TESTS.json"))
    assert gap["revision"] == "2026.12.21-r8" and len(gap["cases"]) >= 10
    assert gap["open_blocking"] == 0
    assert (r8 / "DRIFT-AND-COVERAGE-AUDIT.md").is_file()


def test_r8_anti_downgrade_and_status_discipline():
    lock = json.loads(_text(ROOT / "core" / "AES.lock.json"))
    assert lock["new_schedulers"] == 0 and lock["new_runtimes"] == 0
    assert lock["claim_boundaries"]["host_authenticity_verified"] is False
    assert lock["claim_boundaries"]["formal_release"] == "PACKAGED_AND_INSTALL_VERIFIED_LOCAL_NOT_TAGGED"
    current_docs = [
        ROOT / "README.md", ROOT / "AGENTS.md", AMBP / "README.md", AMBP / "GOAL.md",
        AMBP / "MASTER-BLUEPRINT.md", AMBP / "blueprint" / "01-intent-outcomes.md",
        AMBP / "blueprint" / "02-domain-requirements.md",
        AMBP / "blueprint" / "03-architecture-contracts.md",
        AMBP / "blueprint" / "04-implementation-verification.md",
        AMBP / "openspec" / "changes" / "build-aes" / "tasks.md",
    ]
    for p in current_docs:
        t = _text(p)
        assert "1+1>2" not in t
        assert "AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED" not in t, p
    combined = "\n".join(_text(p) for p in current_docs)
    assert "DESCRIPTIVE_ONLY" in combined
    assert "IMPLEMENTED_LOCAL_TESTED" in combined and "PACKAGED_AND_INSTALL_VERIFIED_LOCAL_NOT_TAGGED" in combined
    assert "1.0.0" in _text(ROOT / "README.md")
    assert "1.0.0" in _text(ROOT / "AGENTS.md")


def test_r8_bundle_lock_and_runtime_sync():
    bundle = ROOT / "AMBP" / "bundle"
    res = verify_bundle(bundle)
    assert res["ok"] is True and res["revision"] == "2026.12.23-r14"
    b = json.loads(_text(bundle / "bundle.json"))
    lock = json.loads(_text(ROOT / "core" / "AES.lock.json"))
    a = lock["components"]["AES"]
    assert a["ambp_bundle_digest"] == b["bundle_digest"]
    assert a["ambp_bundle_content_digest"] == b["content_digest"]
    rt = PLUGIN / "runtime"
    assert "1.0.0" in _text(rt / "src" / "aes" / "__init__.py")
    assert "2026.12.23-r14" in _text(rt / "src" / "aes" / "__init__.py")
    assert "2026.12.23-r14" in _text(rt / "core" / "profiles" / "aes-joint.json")
    assert json.loads(_text(rt / "core" / "AES.lock.json"))["components"]["AES"]["ambp_bundle_digest"] == b["bundle_digest"]
    assert (rt / "AMBP" / "bundle" / "bundle.json").read_bytes() == (bundle / "bundle.json").read_bytes()
    assert (rt / "AMBP" / "acceptance" / "cases.tsv").read_bytes() == (AMBP / "acceptance" / "cases.tsv").read_bytes()
    for name in ("paases_evidence.py", "paases_bridge.py", "research_adapter.py",
                 "ckrs_v050_bridge.py", "host_adapter.py", "orchestration.py",
                 "closure.py", "tool_realization.py", "capability_routing.py", "purpose.py"):
        assert (rt / "src" / "aes" / name).read_bytes() == (ROOT / "src" / "aes" / name).read_bytes()
    manifest = json.loads(_text(PLUGIN / "plugin.json"))
    assert manifest["version"] == "1.0.0"


def test_r8_tree_pin_reconciliation(ckrs_series_root):
    prof = load_profile(ROOT)
    assert prof["ckrs_plugin_tree_sha256"] == (
        "25df2984125a6f44b1acd0c569fd29b9d84ce276bb901ff2dc119f47c79e8a7a"
    )
    tool = _text(AMBP / "r8" / "TOOLCHAIN-COVERAGE.tsv")
    for token in ("6fbabda2", "0972acb7", "b5a4a6a7", "1ba016ff", "6ec12a4d"):
        assert token in tool, token
    notes = _text(ckrs_series_root / "plugin-dist" / "ckrs" / "skills" / "research" /
                  "references" / "handoff" / "TREE-PIN-NOTES.md")
    for token in ("6fbabda2", "0972acb7", "b5a4a6a7", "1ba016ff"):
        assert token in notes, token


def test_r8_evidence_artifacts_exist():
    for rel in ("evidence/r8/SELF-CHECK.json", "evidence/r8/LOOP-LOG-v0.7.0-r8.md",
                "evidence/r8/pytest-aes.txt", "evidence/r8/pytest-pa.txt",
                "evidence/r8/pytest-ckrs.txt", "evidence/r8/dogfood/dogfood-report.json",
                "evidence/r8/RELEASE-RECEIPT.json"):
        assert (ROOT / rel).is_file(), rel
    sc = json.loads(_text(ROOT / "evidence" / "r8" / "SELF-CHECK.json"))
    assert sc["revision"] == "2026.12.21-r8" and sc["status"] == "PASS"
    assert sc["p8_planned_count"] == 0
    assert sc["p8_runtime_pass_count"] >= 12
