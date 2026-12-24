"""The documented project-registry seam must load a chat-compiled DAG."""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from pa_ases.tasks import TaskContext, load_registry  # noqa: E402
from pa_ases.util import PaAsesError  # noqa: E402

REGISTRY = REPO / "examples" / "chat-bundle-registry.py"


def test_registry_covers_every_chat_dag_task(tmp_path):
    tc = TaskContext(tmp_path / "exec", {"turns": []})
    tasks = load_registry(REGISTRY, tc)
    assert sorted(tasks) == ["D01", "D02", "D03", "D04", "D05", "D06"]
    assert all(callable(fn) for fn in tasks.values())


def test_registry_refuses_to_invent_a_missing_bundle(tmp_path):
    tc = TaskContext(tmp_path / "exec", {"turns": []})
    tasks = load_registry(REGISTRY, tc)
    assert tasks["D02"]({})["ok"] is False
    assert tasks["D02"]({})["reason"] == "NO_BUNDLE"


def test_registry_reports_absent_revision_instead_of_faking_one(tmp_path):
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    tc = TaskContext(tmp_path / "exec", {"turns": []}, bundle_dir=bundle)
    out = load_registry(REGISTRY, tc)["D04"]({})
    assert out["ok"] is True
    assert out["revision_present"] is False
    assert out["reason"] == "NO_REVISION_IN_CHAT_BUNDLE"
