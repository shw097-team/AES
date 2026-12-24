import hashlib
import json
from pathlib import Path

import pytest

from aes.ckrs_v050_bridge import CKRS_PLUGIN_TREE, verify_and_bind
from aes.orchestration import AESError


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def make_v050_run(tmp_path: Path) -> Path:
    run = tmp_path / "ckrs-v050-run"
    run.mkdir(parents=True)
    write_json(run / "brief.json", {
        "schema_version": 1, "kind": "ResearchBrief",
        "status": "READY_FOR_RESEARCH", "outcome_contract": {"kind": "OutcomeContract"},
    })
    report = "# CKRS v0.5 research report\n"
    (run / "research-report.md").write_text(report, encoding="utf-8")
    nodes = {n: {"id": n, "status": "DONE"} for n in
             ("O0", "O1", "O2", "O3", "O4", "O5", "O6", "O7", "O8")}
    write_json(run / "jit-state.json", {
        "schema_version": 1, "kind": "OutcomeJitDag", "status": "COMPLETE",
        "brief_sha256": sha(run / "brief.json"), "triggered": True,
        "required_missing": [], "nodes": nodes,
    })
    write_json(run / "query-summary.json", {
        "schema_version": 1, "kind": "QuerySummary", "ok": True,
        "computed_from_ledgers": True, "errors": [],
    })
    write_json(run / "report-audit.json", {
        "schema_version": 1, "kind": "ReportAudit", "ok": True,
        "report_ref": "research-report.md", "report_sha256": sha(run / "research-report.md"),
        "errors": [], "missing_dimensions": [],
    })
    paths = ["brief.json", "jit-state.json", "query-summary.json",
             "report-audit.json", "research-report.md"]
    entries = [{"path": p, "bytes": (run / p).stat().st_size, "sha256": sha(run / p)}
               for p in paths]
    write_json(run / "delivery-manifest.json", {
        "schema_version": 1, "kind": "DeliveryManifest", "ok": True,
        "root_ref": ".", "issues": [],
        "canonical_report": "research-report.md", "files": entries,
        "file_count": len(entries), "total_bytes": sum(e["bytes"] for e in entries),
    })
    return run


def test_v050_binding_ok(tmp_path):
    run = make_v050_run(tmp_path)
    receipt = verify_and_bind(run, "AES-v03", "a" * 64, "b" * 64)
    assert receipt["ok"] is True
    assert receipt["kind"] == "AES_CKRS_V050_BINDING_RECEIPT"
    assert receipt["contract_family"] == "ckrs-v0.5.0"
    assert receipt["plugin_binding"]["version"] == "0.7.0"
    assert receipt["plugin_binding"]["plugin_tree_sha256"] == CKRS_PLUGIN_TREE
    assert receipt["checks"]["manifest_verified"] is True
    assert receipt["checks"]["triggered_challenge_complete"] is True
    assert receipt["host_authenticity_verified"] is False
    assert receipt["acceptance_scope"] == "LOCAL_TEST_ENV_ONLY_STRUCTURAL"


@pytest.mark.parametrize("tamper", ["report", "manifest", "summary"])
def test_v050_binding_rejects_tamper(tmp_path, tamper):
    run = make_v050_run(tmp_path)
    if tamper == "report":
        (run / "research-report.md").write_text("tampered\n", encoding="utf-8")
    elif tamper == "manifest":
        m = json.loads((run / "delivery-manifest.json").read_text(encoding="utf-8"))
        m["files"][0]["bytes"] += 1
        write_json(run / "delivery-manifest.json", m)
    else:
        s = json.loads((run / "query-summary.json").read_text(encoding="utf-8"))
        s["errors"] = ["tamper"]
        write_json(run / "query-summary.json", s)
    with pytest.raises(AESError) as e:
        verify_and_bind(run, "AES-v03", "a" * 64, "b" * 64)
    assert e.value.code == "CKRS_V050_BINDING_INVALID"


def test_v050_binding_rejects_missing_o6_and_legacy_artifacts(tmp_path):
    run = make_v050_run(tmp_path / "o6")
    j = json.loads((run / "jit-state.json").read_text(encoding="utf-8"))
    j["nodes"]["O6"]["status"] = "NOT_TRIGGERED"
    write_json(run / "jit-state.json", j)
    with pytest.raises(AESError) as e:
        verify_and_bind(run, "AES-v03", "a" * 64, "b" * 64)
    assert e.value.code == "CKRS_V050_BINDING_INVALID"

    run2 = make_v050_run(tmp_path / "legacy")
    write_json(run2 / "goal-card.json", {"kind": "GoalCard"})
    with pytest.raises(AESError) as e:
        verify_and_bind(run2, "AES-v03", "a" * 64, "b" * 64)
    assert e.value.code == "CKRS_V050_BINDING_INVALID"


def test_v050_binding_rejects_bad_parent_digest(tmp_path):
    run = make_v050_run(tmp_path)
    with pytest.raises(AESError) as e:
        verify_and_bind(run, "AES-v03", "not-a-digest", "b" * 64)
    assert e.value.code == "CKRS_V050_BINDING_INVALID"


def test_v050_binding_rejects_unlisted_run_file(tmp_path):
    run = make_v050_run(tmp_path)
    (run / "unlisted.txt").write_text("not in manifest\n", encoding="utf-8")
    with pytest.raises(AESError) as e:
        verify_and_bind(run, "AES-v03", "a" * 64, "b" * 64)
    assert e.value.code == "CKRS_V050_BINDING_INVALID"


def test_v050_binding_rejects_nontriggered_o6_done_and_complete_brief(tmp_path):
    run = make_v050_run(tmp_path / "o6")
    j = json.loads((run / "jit-state.json").read_text(encoding="utf-8"))
    j["triggered"] = False
    write_json(run / "jit-state.json", j)
    with pytest.raises(AESError) as e:
        verify_and_bind(run, "AES-v03", "a" * 64, "b" * 64)
    assert e.value.code == "CKRS_V050_BINDING_INVALID"

    run2 = make_v050_run(tmp_path / "brief")
    b = json.loads((run2 / "brief.json").read_text(encoding="utf-8"))
    b["status"] = "COMPLETE"
    write_json(run2 / "brief.json", b)
    with pytest.raises(AESError) as e:
        verify_and_bind(run2, "AES-v03", "a" * 64, "b" * 64)
    assert e.value.code == "CKRS_V050_BINDING_INVALID"
