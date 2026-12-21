"""R2-P8 AIKD runtime-reference contract + strict guard checks."""
import importlib.util
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]


def _load_strict_guard():
    p = PLUGIN / "skills" / "research" / "references" / "handoff" / "strict_guard.py"
    spec = importlib.util.spec_from_file_location("ckrs_strict_guard", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_aikd_reference_pack_present_and_bounded():
    p = PLUGIN / "skills" / "research" / "references" / "knowledge" / "AIKD.md"
    text = p.read_text(encoding="utf-8")
    for token in ("DOC-00", "EEE", "12-slot", "NRTV", "PARTIAL_PREVIEW",
                  "replacement", "consent", "R2-P8 runtime"):
        assert token in text, token
    assert "PLANNED" not in text and "candidate runtime" not in text
    assert "不宣稱語意真值或 external qualification" in text


def test_strict_guard_exact_rows_and_duplicate_json():
    m = _load_strict_guard()
    files = [{"path": "delivery-manifest.json"}, {"path": "searches/q01/query-ledger.json"}]
    rows = [{"ref": "searches/q01/query-ledger.json"}]
    assert m.verify_exact_ledger_rows(files, rows)["ok"] is True
    for bad in ([], rows + rows, [{"ref": "../evil.json"}]):
        try:
            m.verify_exact_ledger_rows(files, bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected reject: {bad}")
    assert m.verify_manifest_no_duplicate_json([("a.json", b'{"x":1}')])["ok"] is True
    try:
        m.verify_manifest_no_duplicate_json([("a.json", b'{"x":1,"x":2}')])
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate json key must reject")
