"""R57: the FDE skills route through native capability, not a fake executor.

These are behaviour assertions on the shipped skill text, not prose review:
a host that follows the text must not treat ``APPLIED`` as a product, must
prefer project-native tests, must mark local evidence ``TEST_ENV_ONLY`` and
must keep the digest-bound install/LKG contract.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "core" / "skills"


def _text(name: str) -> str:
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


def test_execute_routes_to_native_plan_and_rejects_applied_as_product():
    text = _text("fde-execute")
    assert "Native Goal" in text
    assert "不代表業務成品" in text
    assert "真正執行測試與入口" in text
    assert "唯一施工 Writer" in text


def test_assure_prefers_project_tests_and_labels_local_evidence():
    text = _text("fde-assure")
    assert "專案原生測試" in text
    assert "fresh-context" in text
    assert "TEST_ENV_ONLY" in text
    assert "不得自簽正式 verdict" in text
    assert "tamper" in text and "stale" in text


def test_deliver_keeps_digest_readback_and_lkg():
    text = _text("fde-deliver")
    assert "install-receipt.json" in text
    assert "LKG" in text
    assert "rollback" in text
    assert "繁中入口" in text
    assert "<dest>.lkg" in text


def test_packaged_skills_match_core():
    for name in ("fde-execute", "fde-assure", "fde-deliver"):
        core = (SKILLS / name / "SKILL.md").read_bytes()
        packaged = (ROOT / "plugin-dist" / "pa-ases-fde-stack" / "skills" / name
                    / "SKILL.md").read_bytes()
        assert core == packaged, name
