import hashlib
import json
import tempfile
from pathlib import Path

import pytest

from aes.r21 import convergence as C


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _mini_root(tmp_path: Path) -> Path:
    root = tmp_path / "mini-repo"
    r20 = root / "AMBP" / "r20"
    (r20 / "validation").mkdir(parents=True)
    (r20 / "evidence").mkdir(parents=True)
    (r20 / "validation" / "validate_r20.py").write_text("def validate(root): return {'ok': True}\n",
                                                        encoding="utf-8")
    (r20 / "evidence" / "R20-NEGATIVE-TESTS.json").write_text('{"ok": true}\n', encoding="utf-8")
    (r20 / "README.md").write_text("r20 sealed fixture\n", encoding="utf-8")
    return root


class _FixtureRunner:
    def __init__(self, run_id: int = 1, mutate: bool = False):
        self.called = 0
        self.run_id = run_id
        self.mutate = mutate

    def __call__(self, root: Path):
        self.called += 1
        if self.mutate:
            (root / "AMBP" / "r20" / "README.md").write_text("MUTATED\n", encoding="utf-8")
        return {
            "mutants": 34,
            "all_rejected": True,
            "results": [{"mutation": "sources_missing", "rejected": True,
                         "detail": f"FileNotFoundError in {tempfile.gettempdir()}\\r20neg-abc123\\sources_missing"}],
            "temp_path": f"C:\\Temp\\run{self.run_id}",
            "duration_ms": 100 + self.run_id,
            "timestamp": f"2026-12-27T00:00:0{self.run_id}Z",
        }


def _run(mini: Path, out_path, runner, **kw):
    return C.run_readonly_negative_validator(
        mini,
        sealed_tree_rel="AMBP/r20",
        validator_rel="AMBP/r20/validation/validate_r20.py",
        out_path=out_path,
        runner=runner,
        pass_probe=lambda: True,
        **kw,
    )


def test_wp_wp_00c(tmp_path):
    mini = _mini_root(tmp_path)
    sealed_file = mini / "AMBP" / "r20" / "evidence" / "R20-NEGATIVE-TESTS.json"
    sealed_before = _sha(sealed_file)
    tree_before = C.tree_digest(mini / "AMBP" / "r20")
    out1 = tmp_path / "out1.json"
    out2 = tmp_path / "out2.json"
    r1 = _run(mini, out1, _FixtureRunner(1))
    r2 = _run(mini, out2, _FixtureRunner(2))
    # pre/post sealed tree identical; sealed evidence untouched
    assert r1["sealed_tree_hash_before"] == tree_before
    assert r1["sealed_tree_hash_before_equals_after"] is True
    assert r1["sealed_tree_hash_after"] == tree_before
    assert _sha(sealed_file) == sealed_before
    assert C.tree_digest(mini / "AMBP" / "r20") == tree_before
    # deterministic payload digest separate from volatile metadata
    assert r1["payload_digest"] == r2["payload_digest"]
    assert r1["payload_digest"] == C.canonical_digest(r1["payload"])
    assert C.verify_sealed_receipt(r1)
    assert C.verify_readonly_receipt(r1) == []
    # volatile fields removed from payload but present in metadata difference
    assert "temp_path" not in json.dumps(r1["payload"])
    assert "duration_ms" not in json.dumps(r1["payload"])
    assert r1["metadata"]["out_path"] != r2["metadata"]["out_path"]
    assert isinstance(r1["metadata"]["duration_ms"], (int, float))
    # missing out rejected BEFORE mutants
    boom = _FixtureRunner(3)
    with pytest.raises(C.ReadonlyWrapperError) as exc:
        _run(mini, None, boom)
    assert exc.value.code == "OUT_REQUIRED"
    assert boom.called == 0
    # unwritable/missing parent rejected before mutants
    with pytest.raises(C.ReadonlyWrapperError) as exc:
        _run(mini, tmp_path / "no-such-dir" / "out.json", boom)
    assert exc.value.code == "OUT_PARENT_MISSING"
    assert boom.called == 0
    # out inside sealed tree rejected before mutants
    with pytest.raises(C.ReadonlyWrapperError) as exc:
        _run(mini, mini / "AMBP" / "r20" / "out.json", boom)
    assert exc.value.code == "OUT_INSIDE_SEALED_TREE"
    assert boom.called == 0
    # explicit temp out allowed when opted in
    rt = _run(mini, None, _FixtureRunner(4), allow_temp=True)
    temp_out = Path(rt["metadata"]["out_path"])
    assert temp_out.is_file()
    temp_out.unlink(missing_ok=True)
    # mutation of sealed tree fails closed
    mini2 = _mini_root(tmp_path / "mut")
    rm = _run(mini2, tmp_path / "mut.json", _FixtureRunner(1, mutate=True))
    assert rm["ok"] is False
    assert rm["sealed_tree_hash_before_equals_after"] is False
    assert "SEALED_TREE_MUTATED" in rm["errors"]


def test_ac_aes_390(tmp_path):
    ws = C.workspace_root()
    aes = ws / "AES"
    r20_tree_before = C.tree_digest(aes / "AMBP" / "r20")
    sealed_neg = aes / "AMBP" / "r20" / "evidence" / "R20-NEGATIVE-TESTS.json"
    sealed_before = _sha(sealed_neg)
    sealed_bytes = sealed_neg.read_bytes()
    # real r20 validator still PASS (read-only)
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "r20_validator_for_readonly_test", aes / "AMBP" / "r20" / "validation" / "validate_r20.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.validate(aes).get("ok") is True
    # wrapper on an isolated copied mini-root: pre/post tree + pass identical
    mini = _mini_root(tmp_path)
    tree_before = C.tree_digest(mini / "AMBP" / "r20")
    outs = []
    for i in (1, 2):
        r = _run(mini, tmp_path / f"o{i}.json", _FixtureRunner(i))
        assert r["sealed_tree_hash_before"] == r["sealed_tree_hash_after"] == tree_before
        assert r["r20_validator_pass_before"] is True
        assert r["r20_validator_pass_after"] is True
        assert r["ok"] is True
        outs.append(r)
    assert outs[0]["payload_digest"] == outs[1]["payload_digest"]
    # sealed repository r20 tree and sealed R20-NEGATIVE-TESTS.json untouched
    assert C.tree_digest(aes / "AMBP" / "r20") == r20_tree_before
    assert _sha(sealed_neg) == sealed_before
    assert sealed_neg.read_bytes() == sealed_bytes
    # missing out fails before mutants execute
    r = _FixtureRunner(9)
    with pytest.raises(C.ReadonlyWrapperError):
        _run(mini, None, r)
    assert r.called == 0
