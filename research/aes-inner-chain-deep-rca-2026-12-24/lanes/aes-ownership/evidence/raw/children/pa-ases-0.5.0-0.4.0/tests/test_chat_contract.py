"""The Chat skill and the receiver must agree on the four PACK filenames.

R47: the skill described "four PACKs" without naming them, while
``delivery/tools/chat_bundle.py`` requires canonical paths.  A Chat that followed
the skill literally produced ``packs/01-intent.md`` and the receiver refused the
whole bundle.  This test pins the contract in both places.
"""
from pathlib import Path

import importlib.util
import sys

ROOT = Path(__file__).resolve().parents[1]
PACKS = [
    "packs/01-intent-outcomes.md",
    "packs/02-domain-requirements.md",
    "packs/03-architecture-contracts.md",
    "packs/04-implementation-verification.md",
]


def test_skill_names_the_receiver_paths():
    skill = (ROOT / "core" / "skills" / "blueprint-compile" / "SKILL.md").read_text(
        encoding="utf-8")
    for path in PACKS:
        assert path in skill, path
    assert "dag.tsv" in skill


def test_receiver_and_compiler_use_the_same_paths():
    receiver = (ROOT / "delivery" / "tools" / "chat_bundle.py").read_text(encoding="utf-8")
    compiler = (ROOT / "src" / "pa_ases" / "bundle.py").read_text(encoding="utf-8")
    for path in PACKS:
        assert path in receiver, path
        assert path in compiler, path


def _chat_bundle_module():
    path = ROOT / "delivery" / "tools" / "chat_bundle.py"
    spec = importlib.util.spec_from_file_location("chat_bundle_r48", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_chat_bundle_envelope_passes_the_importer(tmp_path):
    """R48: the envelope chat_bundle writes must be importable as-is."""
    module = _chat_bundle_module()
    for path in PACKS:
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("# " + path + "\n", encoding="utf-8")
    (tmp_path / "dag.tsv").write_text("task_id\tdepends_on\nD01\t\nD02\tD01\n",
                                      encoding="utf-8")
    module.build(tmp_path, "r1", "m", "s")
    from pa_ases.bundle import validate_bundle

    bundle = validate_bundle(tmp_path)
    assert bundle["scope_state"] == "OPEN"
    assert all(item.get("role") for item in bundle["files"])
    assert len(bundle["files"]) == 5
