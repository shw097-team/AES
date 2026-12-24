"""A bundle must declare its scope and every member's role."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pa_ases.bundle import build_bundle, import_bundle, validate_bundle  # noqa: E402
from pa_ases.util import PaAsesError  # noqa: E402

PACKS = {f"pack0{i}": f"# pack {i}\n" for i in range(1, 5)}
DAG = [{"task_id": "S01", "depends_on": "", "write_scope": "a", "expected": "x"}]


def make(out: Path, scope_state="OPEN"):
    return build_bundle(
        out, mission_id="M", revision="r1", base_ref="empty", target_ref="t",
        acceptance_ref="a", scope_ref="s", packs=PACKS, dag_rows=DAG,
        source_refs=[{"turn": "T1", "role": "explicit"}], scope_state=scope_state)


def rewrite(out: Path, mutate):
    meta = out / "bundle.json"
    doc = json.loads(meta.read_text(encoding="utf-8"))
    mutate(doc)
    meta.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def test_native_bundle_declares_scope_and_roles(tmp_path):
    make(tmp_path / "b")
    bundle = validate_bundle(tmp_path / "b")
    assert bundle["scope_state"] == "OPEN"
    assert all(item["role"] for item in bundle["files"])


def test_bundle_without_scope_state_is_refused(tmp_path):
    make(tmp_path / "b")
    rewrite(tmp_path / "b", lambda d: d.pop("scope_state", None))
    with pytest.raises(PaAsesError) as exc:
        validate_bundle(tmp_path / "b")
    assert exc.value.code == "MISSING_SCOPE_STATE"


def test_unknown_scope_state_is_refused(tmp_path):
    make(tmp_path / "b")
    rewrite(tmp_path / "b", lambda d: d.__setitem__("scope_state", "MAYBE"))
    with pytest.raises(PaAsesError) as exc:
        validate_bundle(tmp_path / "b")
    assert exc.value.code == "MISSING_SCOPE_STATE"


def test_member_without_role_is_refused(tmp_path):
    make(tmp_path / "b")
    rewrite(tmp_path / "b", lambda d: d["files"][0].pop("role", None))
    with pytest.raises(PaAsesError) as exc:
        validate_bundle(tmp_path / "b")
    assert exc.value.code == "MISSING_MEMBER_ROLE"


def test_hold_scope_is_carried_into_the_execution_root(tmp_path):
    make(tmp_path / "b", scope_state="HOLD")
    import_bundle(tmp_path / "b", tmp_path / "root", formal=False)
    current = json.loads((tmp_path / "root" / "current.json").read_text(encoding="utf-8"))
    assert current["scope_state"] == "HOLD"
