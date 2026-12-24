"""S10/S12 must package the product, not the execution root."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pa_ases.tasks import TaskContext, registry  # noqa: E402


def make_product(root: Path) -> Path:
    product = root / "product"
    (product / "core").mkdir(parents=True)
    (product / "core" / "note.md").write_text("core\n", encoding="utf-8")
    (product / "src").mkdir()
    (product / "src" / "mod.py").write_text("x = 1\n", encoding="utf-8")
    (product / "delivery").mkdir()
    (product / "delivery" / "LICENSE").write_text("mit\n", encoding="utf-8")
    return product


def test_s10_builds_from_the_product_root(tmp_path):
    product = make_product(tmp_path)
    figures = {"hosts": [], "dag": [{"task_id": "S10"}]}
    tc = TaskContext(tmp_path / "exec", figures, product_root=product)
    out = registry(tc)["S10"](figures["dag"][0])
    assert out["ok"] is True
    assert (tmp_path / "exec" / "dist" / "core" / "note.md").is_file()
    assert (tmp_path / "exec" / "dist" / "src" / "mod.py").is_file()


def test_s12_uses_the_product_root_too(tmp_path):
    product = make_product(tmp_path)
    figures = {"hosts": []}
    tc = TaskContext(tmp_path / "exec", figures, product_root=product)
    out = registry(tc)["S12"]({})
    assert out["rebuilt"] is True
    assert (tmp_path / "exec" / "dist-vn1" / "core" / "note.md").is_file()


def test_execution_root_without_product_content_is_refused(tmp_path):
    figures = {"hosts": []}
    tc = TaskContext(tmp_path / "exec", figures)
    try:
        registry(tc)["S10"]({})
    except Exception as exc:  # PaAsesError
        assert "NO_DISTRIBUTION_CONTENT" in str(exc) or "EMPTY_DISTRIBUTION" in str(exc)
    else:
        raise AssertionError("S10 packaged an empty execution root")
