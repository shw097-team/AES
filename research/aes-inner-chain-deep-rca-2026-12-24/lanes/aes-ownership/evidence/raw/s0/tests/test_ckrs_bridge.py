import hashlib
import json

import pytest

from aes.ckrs_bridge import verify_and_bind
from aes.orchestration import AESError


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_run(tmp_path, completed=False):
    run = tmp_path / "ckrs-run"
    run.mkdir(parents=True)
    brief = {"schema_version": 1, "question": "demo", "status": "READY_FOR_RESEARCH"}
    (run / "brief.json").write_text(json.dumps(brief), encoding="utf-8")
    bsha = sha(run / "brief.json")
    (run / "goal-card.json").write_text(json.dumps({"goal_id": "g1", "brief_sha256": bsha}), encoding="utf-8")
    (run / "execplan.json").write_text(json.dumps({"plan_id": "p1", "brief_sha256": bsha}), encoding="utf-8")
    (run / "lane-1.md").write_text("# lane 1\n", encoding="utf-8")
    (run / "lane-2.md").write_text("# lane 2\n", encoding="utf-8")
    (run / "host-receipt-activation.json").write_text('{"receipt":"activation"}\n', encoding="utf-8")
    act_sha = sha(run / "host-receipt-activation.json")
    files = {n: sha(run / n) for n in ("brief.json", "goal-card.json", "execplan.json", "lane-1.md", "lane-2.md")}
    gate = {"kind": "ResearchGate", "status": "ACTIVE", "run_binding": {"files": files},
            "activation_receipt_sha256": act_sha, "completion_receipt_sha256": None}
    act = {"kind": "HostActivation", "phase": "activation", "structural_ok": True,
           "host_authenticity_verified": False,
           "receipt_ref": "host-receipt-activation.json", "receipt_sha256": act_sha}
    (run / "host-activation.json").write_text(json.dumps(act), encoding="utf-8")
    if completed:
        gate["status"] = "COMPLETED"
        (run / "host-receipt-completion.json").write_text('{"receipt":"completion"}\n', encoding="utf-8")
        comp_sha = sha(run / "host-receipt-completion.json")
        gate["completion_receipt_sha256"] = comp_sha
        comp = {"kind": "HostCompletion", "phase": "completion", "structural_ok": True,
                "host_authenticity_verified": False,
                "receipt_ref": "host-receipt-completion.json", "receipt_sha256": comp_sha}
        (run / "host-completion.json").write_text(json.dumps(comp), encoding="utf-8")
    (run / "research-gate.json").write_text(json.dumps(gate), encoding="utf-8")
    return run


def test_bind_active_gate_ok(tmp_path):
    run = make_run(tmp_path)
    res = verify_and_bind(run, "AES-1", "b" * 64, "d" * 64)
    assert res["ok"] is True and res["kind"] == "AES_CKRS_BINDING_RECEIPT"
    assert res["checks"]["run_binding_verified"] is True
    assert res["checks"]["completion_receipt_bound"] is False
    assert res["checks"]["activation_receipt_ref_verified"] is True
    assert res["host_authenticity_verified"] is False
    assert res["acceptance_scope"] == "LOCAL_TEST_ENV_ONLY_STRUCTURAL"
    assert res["child_ckrs_run"]["gate_status"] == "ACTIVE"


def test_bind_completed_gate_ok(tmp_path):
    run = make_run(tmp_path, completed=True)
    res = verify_and_bind(run, "AES-1", "b" * 64, "d" * 64)
    assert res["checks"]["completion_receipt_bound"] is True
    assert res["child_ckrs_run"]["gate_status"] == "COMPLETED"


def test_bind_rejects_tampered_run_binding(tmp_path):
    run = make_run(tmp_path)
    (run / "goal-card.json").write_text(json.dumps({"goal_id": "tampered", "brief_sha256": sha(run / "brief.json")}), encoding="utf-8")
    with pytest.raises(AESError) as e:
        verify_and_bind(run, "AES-1", "b" * 64, "d" * 64)
    assert e.value.code == "CKRS_BINDING_INVALID"


def test_bind_rejects_tampered_lane_and_activation(tmp_path):
    run = make_run(tmp_path)
    (run / "lane-2.md").write_text("# changed\n", encoding="utf-8")
    with pytest.raises(AESError):
        verify_and_bind(run, "AES-1", "b" * 64, "d" * 64)
    run2 = make_run(tmp_path / "second")
    act = json.loads((run2 / "host-activation.json").read_text(encoding="utf-8"))
    act["receipt_sha256"] = "e" * 64
    (run2 / "host-activation.json").write_text(json.dumps(act), encoding="utf-8")
    with pytest.raises(AESError):
        verify_and_bind(run2, "AES-1", "b" * 64, "d" * 64)


def test_bind_rejects_bad_digest_and_missing_gate(tmp_path):
    run = make_run(tmp_path)
    with pytest.raises(AESError):
        verify_and_bind(run, "AES-1", "not-a-digest", "d" * 64)
    (run / "research-gate.json").unlink()
    with pytest.raises(AESError):
        verify_and_bind(run, "AES-1", "b" * 64, "d" * 64)


def test_bind_rejects_completed_without_completion_receipt(tmp_path):
    run = make_run(tmp_path, completed=True)
    (run / "host-completion.json").unlink()
    with pytest.raises(AESError):
        verify_and_bind(run, "AES-1", "b" * 64, "d" * 64)


def test_bind_rejects_missing_or_tampered_receipt_ref_files(tmp_path):
    run = make_run(tmp_path)
    (run / "host-receipt-activation.json").unlink()
    with pytest.raises(AESError):
        verify_and_bind(run, "AES-1", "b" * 64, "d" * 64)
    run2 = make_run(tmp_path / "tampered", completed=True)
    (run2 / "host-receipt-completion.json").write_text('{"receipt":"tampered"}\n', encoding="utf-8")
    with pytest.raises(AESError):
        verify_and_bind(run2, "AES-1", "b" * 64, "d" * 64)


def test_bind_rejects_missing_brief_binding_on_card(tmp_path):
    run = make_run(tmp_path)
    card = json.loads((run / "goal-card.json").read_text(encoding="utf-8"))
    card.pop("brief_sha256", None)
    (run / "goal-card.json").write_text(json.dumps(card), encoding="utf-8")
    # tamper also breaks run_binding; must still reject
    with pytest.raises(AESError):
        verify_and_bind(run, "AES-1", "b" * 64, "d" * 64)


def test_bind_rejects_non_object_json_and_drive_or_traversal_names(tmp_path):
    run = make_run(tmp_path / "nonobject")
    (run / "goal-card.json").write_text("[]", encoding="utf-8")
    with pytest.raises(AESError) as e:
        verify_and_bind(run, "AES-1", "b" * 64, "d" * 64)
    assert e.value.code == "CKRS_BINDING_INVALID"

    run2 = make_run(tmp_path / "drive-receipt")
    act = json.loads((run2 / "host-activation.json").read_text(encoding="utf-8"))
    act["receipt_ref"] = "C:/Windows/win.ini"
    (run2 / "host-activation.json").write_text(json.dumps(act), encoding="utf-8")
    with pytest.raises(AESError) as e:
        verify_and_bind(run2, "AES-1", "b" * 64, "d" * 64)
    assert e.value.code == "CKRS_BINDING_INVALID"

    run3 = make_run(tmp_path / "binding-drive")
    gate = json.loads((run3 / "research-gate.json").read_text(encoding="utf-8"))
    gate["run_binding"]["files"]["D:evil.json"] = "a" * 64
    (run3 / "research-gate.json").write_text(json.dumps(gate), encoding="utf-8")
    with pytest.raises(AESError) as e:
        verify_and_bind(run3, "AES-1", "b" * 64, "d" * 64)
    assert e.value.code == "CKRS_BINDING_INVALID"

    run4 = make_run(tmp_path / "traversal-ref")
    act4 = json.loads((run4 / "host-activation.json").read_text(encoding="utf-8"))
    act4["receipt_ref"] = "../host-receipt-activation.json"
    (run4 / "host-activation.json").write_text(json.dumps(act4), encoding="utf-8")
    with pytest.raises(AESError) as e:
        verify_and_bind(run4, "AES-1", "b" * 64, "d" * 64)
    assert e.value.code == "CKRS_BINDING_INVALID"


def test_bind_rejects_malformed_run_binding_and_nonbool_host_authenticity(tmp_path):
    run = make_run(tmp_path / "malformed-binding")
    gate = json.loads((run / "research-gate.json").read_text(encoding="utf-8"))
    gate["run_binding"] = ["not", "dict"]
    (run / "research-gate.json").write_text(json.dumps(gate), encoding="utf-8")
    with pytest.raises(AESError) as e:
        verify_and_bind(run, "AES-1", "b" * 64, "d" * 64)
    assert e.value.code == "CKRS_BINDING_INVALID"

    run2 = make_run(tmp_path / "nonbool-auth")
    act = json.loads((run2 / "host-activation.json").read_text(encoding="utf-8"))
    act["host_authenticity_verified"] = 1
    (run2 / "host-activation.json").write_text(json.dumps(act), encoding="utf-8")
    with pytest.raises(AESError) as e:
        verify_and_bind(run2, "AES-1", "b" * 64, "d" * 64)
    assert e.value.code == "CKRS_BINDING_INVALID"
