"""Tests for the stricter D01-D18 matrix."""
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("d_report_new", ROOT / "scripts" / "d-report.py")
d_report = importlib.util.module_from_spec(spec)
sys.modules["d_report_new"] = d_report
spec.loader.exec_module(d_report)


@pytest.fixture()
def tmp(tmp_path):
    # pytest's sandbox temp path is too long for the spec fixture on Windows.
    d = Path(tempfile.mkdtemp(prefix="dr-"))
    yield d
    shutil.rmtree(d, ignore_errors=True)


def make(tmp, functional=False):
    p = tmp / "product"
    (p / "delivery").mkdir(parents=True)
    for name in ("START-HERE.md", "USER-GUIDE.md", "ACCEPTANCE-REPORT.md",
                 "KNOWN-LIMITATIONS.md", "ROLLBACK.md", "CLOSURE-REPORT.md"):
        (p / "delivery" / name).write_text("x\n", encoding="utf-8")
    for n in ("blueprint-compiler", "fde-stack"):
        (p / "packages" / n).mkdir(parents=True)
        (p / "packages" / n / "manifest.json").write_text("{}", encoding="utf-8")
    (p / "core").mkdir()
    (p / "core/manifest.json").write_text("{}", encoding="utf-8")
    (p / "openspec/changes/build-private-ase-stack/specs/private-engineering").mkdir(parents=True)
    (p / "openspec/changes/build-private-ase-stack/specs/private-engineering/spec.md").write_text(
        "x\n", encoding="utf-8")
    (p / "LICENSE").write_text("x\n", encoding="utf-8")
    (p / "NOTICE").write_text("x\n", encoding="utf-8")

    e = tmp / "evidence"
    e.mkdir()
    flag = True if functional else False
    cw = {"plugins": [
        {"name": "PA-ASES Blueprint Compiler", "surface": "chat", "installed": True,
         "triggered": True, "functional_evidence": flag},
        {"name": "PA-ASES FDE Stack", "surface": "work", "installed": True,
         "triggered": True, "functional_evidence": flag}]}
    (e / "CHAT-WORK-INSTALL.json").write_text(json.dumps(cw), encoding="utf-8")
    (e / "GUIDE-CHECK.json").write_text(json.dumps({"verdict": "PASS"}), encoding="utf-8")
    (e / "SKILL-INSTALL.json").write_text(json.dumps([{"readback_ok": True}]),
                                          encoding="utf-8")
    (e / "QUALIFICATION-B3-FORMAL.json").write_text(json.dumps({"verdict": "PASS"}),
                                                    encoding="utf-8")
    (e / "QUALIFICATION-B5-FORMAL.json").write_text(
        json.dumps({"verdict": "PASS", "vn_plus_one": {"verdict": "PASS"}}),
        encoding="utf-8")
    (e / "BX-D-CROSSWALK.json").write_text("{}", encoding="utf-8")
    (e / "DELIVERY-CLOSURE.json").write_text(json.dumps({"verdict": "PASS"}),
                                             encoding="utf-8")
    (e / "DELIVER-R22-LOCAL.json").write_text(json.dumps({"verdict": "PASS"}),
                                              encoding="utf-8")
    return p, e


def test_metadata_only_is_partial(tmp):
    p, e = make(tmp, functional=False)
    rec = d_report.build(p, e)["items"]
    assert rec["D01"]["status"] == "PARTIAL"
    assert rec["D02"]["status"] == "PARTIAL"
    assert rec["D05"]["status"] == "PARTIAL"
    assert rec["D13"]["status"] == "PROVEN"
    assert rec["D14"]["status"] == "PROVEN"


def test_functional_evidence_promotes(tmp):
    p, e = make(tmp, functional=True)
    rec = d_report.build(p, e)["items"]
    assert rec["D01"]["status"] == "PROVEN"
    assert rec["D02"]["status"] == "PROVEN"
    assert rec["D05"]["status"] == "PROVEN"


def test_guide_without_check_is_partial(tmp):
    p, e = make(tmp)
    (e / "GUIDE-CHECK.json").unlink()
    rec = d_report.build(p, e)["items"]
    assert rec["D13"]["status"] == "PARTIAL"
    assert rec["D14"]["status"] == "PARTIAL"
