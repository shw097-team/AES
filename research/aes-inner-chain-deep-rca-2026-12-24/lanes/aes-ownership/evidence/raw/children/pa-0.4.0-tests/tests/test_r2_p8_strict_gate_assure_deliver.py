"""R2-P8 strict gate/Assure/Deliver fail-closed negatives (REQ-AES-044)."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from pa_ases.assure import consume, run_exact_set, tree_digest
from pa_ases.deliver import (build_dist, content_dist_digest, install,
                             verify_install, verify_install_receipt)
from pa_ases.gate import AesGrantGate
from pa_ases.util import (PaAsesError, canonical_json, sha256_bytes,
                          sha256_file)

ROOT = Path(__file__).resolve().parents[1]

FAKE_AES_MAIN = r'''
import hashlib
import json
import os
import sys
from pathlib import Path

def canon(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

args = sys.argv[1:]
vals = {}
i = 0
while i < len(args):
    if args[i].startswith("--"):
        key = args[i][2:]
        if i + 1 < len(args) and not args[i + 1].startswith("--"):
            vals[key] = args[i + 1]
            i += 2
        else:
            vals[key] = True
            i += 1
    else:
        i += 1
grant = json.loads(Path(vals["grant"]).read_text(encoding="utf-8"))
log = os.environ.get("FAKE_AES_LOG")
if log:
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"task": vals.get("task-id"),
                             "lane": vals.get("lane-id"),
                             "state": vals.get("state")}) + "\n")
mode = os.environ.get("FAKE_AES_MODE", "ok")
scope = json.loads(vals["write-scope"])
body = {
    "schema_version": 1,
    "kind": "GRANT_VERIFICATION_RECEIPT",
    "verification_id": "gv-test",
    "grant_id": grant.get("grant_id"),
    "mission_id": "m",
    "task_id": vals.get("task-id"),
    "lane_id": vals.get("lane-id"),
    "role": "builder",
    "write_scope": scope,
    "lease_id": "lease-test",
    "attempt_id": "attempt-test",
    "fencing_token": grant.get("fencing_token", "fence-test"),
    "decision": "ALLOW",
    "reasons": [],
    "state_revision": 1,
    "inputs_digest": "inputs",
    "verified_at": "2026-01-01T00:00:00Z",
    "claim_ceiling": "local",
    "host_authenticity_verified": False,
}
if mode == "omit_lease":
    body.pop("lease_id")
elif mode == "omit_attempt":
    body.pop("attempt_id")
elif mode == "omit_fencing":
    body.pop("fencing_token")
elif mode == "wrong_scope":
    body["write_scope"] = ["other"]
elif mode == "wrong_fencing":
    body["fencing_token"] = "wrong"
elif mode == "deny":
    body["decision"] = "DENY"
    body["reasons"] = ["GRANT_NOT_FOUND"]
digest = hashlib.sha256(canon(body).encode("utf-8")).hexdigest()
receipt = dict(body)
receipt["digest"] = "0" * 64 if mode == "bad_digest" else digest
receipt["ok"] = receipt["decision"] == "ALLOW"
receipt["exit_code"] = 0 if receipt["decision"] == "ALLOW" else 2
print(json.dumps(receipt, ensure_ascii=False))
sys.exit(receipt["exit_code"])
'''


def fake_aes(tmp_path):
    root = tmp_path / "fake-aes"
    pkg = root / "src" / "aes"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "__main__.py").write_text(FAKE_AES_MAIN, encoding="utf-8")
    state_db = tmp_path / "state.db"
    state_db.write_text("sqlite-placeholder", encoding="utf-8")
    grant = {
        "kind": "EXECUTION_GRANT", "grant_id": "grant-1",
        "task_id": "T01", "lane_id": "lane-main",
        "write_scope": ["evidence/x"], "digest": "a" * 64,
        "aes_state_db": str(state_db), "fencing_token": "fence-test",
    }
    grant_file = tmp_path / "grant.json"
    grant_file.write_text(json.dumps(grant), encoding="utf-8")
    return root, state_db, grant_file


def make_gate(tmp_path, monkeypatch, mode="ok"):
    root, state_db, grant_file = fake_aes(tmp_path)
    log = tmp_path / "calls.jsonl"
    monkeypatch.setenv("FAKE_AES_MODE", mode)
    monkeypatch.setenv("FAKE_AES_LOG", str(log))
    gate = AesGrantGate(
        aes_root=root, grant_file=grant_file, state_dir=tmp_path / "gate",
        approved_state_db=state_db, approved_aes_root=root,
    )
    return gate, log


def test_gate_calls_verify_grant_for_every_phase_and_binds_fields(tmp_path, monkeypatch):
    gate, log = make_gate(tmp_path, monkeypatch)
    startup = gate.verify_startup()
    assert startup["lease_id"] and startup["attempt_id"] and startup["fencing_token"]
    gate.verify_startup()  # startup is not served from a cached "trusted" value
    row = {"task_id": "T01", "write_scope": ["evidence/x"]}
    task = gate.verify_task(row)
    effect = gate.verify_effect(row)
    assert task["fencing_token"] == "fence-test"
    assert effect["raw_receipt_ref"].startswith("strict/")
    calls = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert len(calls) == 4
    assert all(c["task"] == "T01" and c["lane"] == "lane-main" for c in calls)
    assert (tmp_path / "gate" / "strict.json").is_file()


@pytest.mark.parametrize("mode", ["omit_lease", "omit_attempt", "omit_fencing",
                                  "wrong_scope", "wrong_fencing", "bad_digest",
                                  "deny"])
def test_gate_rejects_missing_or_mismatched_receipt_binding(tmp_path, monkeypatch, mode):
    gate, _ = make_gate(tmp_path, monkeypatch, mode=mode)
    with pytest.raises(PaAsesError):
        gate.verify_startup()


def test_gate_rejects_row_scope_mismatch(tmp_path, monkeypatch):
    gate, log = make_gate(tmp_path, monkeypatch)
    with pytest.raises(PaAsesError) as exc:
        gate.verify_task({"task_id": "T01", "write_scope": ["other"]})
    assert exc.value.code == "AES_VERIFY_GRANT_DENIED"
    assert not log.exists()


def test_gate_rejects_group_world_writable_approved_paths(tmp_path, monkeypatch):
    root, state_db, grant_file = fake_aes(tmp_path)
    if os.name == "nt":
        # The Codex sandbox may absorb an actual icacls /grant, so exercise
        # the conservative parser against the exact ACE icacls emits for a
        # world-writable anchor while still running the real ownership check.
        original_run = subprocess.run
        for target in (root, state_db):
            def fake_run(argv, *args, _target=target, **kwargs):
                if (isinstance(argv, (list, tuple)) and argv
                        and argv[0] == "icacls"
                        and len(argv) > 1 and argv[1] == str(_target)):
                    return subprocess.CompletedProcess(
                        argv, 0,
                        stdout=f"{_target} Everyone:(OI)(CI)(F)\n",
                        stderr="",
                    )
                return original_run(argv, *args, **kwargs)
            monkeypatch.setattr(subprocess, "run", fake_run)
            with pytest.raises(PaAsesError) as exc:
                AesGrantGate(aes_root=root, grant_file=grant_file,
                             state_dir=tmp_path / "gate",
                             approved_state_db=state_db,
                             approved_aes_root=root)
            assert exc.value.code == "AES_VERIFY_GRANT_UNTRUSTED"
            monkeypatch.setattr(subprocess, "run", original_run)
    else:
        os.chmod(root, 0o777)
        with pytest.raises(PaAsesError) as exc:
            AesGrantGate(aes_root=root, grant_file=grant_file,
                         state_dir=tmp_path / "gate",
                         approved_state_db=state_db,
                         approved_aes_root=root)
        assert exc.value.code == "AES_VERIFY_GRANT_UNTRUSTED"
        os.chmod(root, 0o700)
        os.chmod(state_db, 0o777)
        with pytest.raises(PaAsesError) as exc2:
            AesGrantGate(aes_root=root, grant_file=grant_file,
                         state_dir=tmp_path / "gate",
                         approved_state_db=state_db,
                         approved_aes_root=root)
        assert exc2.value.code == "AES_VERIFY_GRANT_UNTRUSTED"


def _receipt_fixture(tmp_path):
    base = Path(tmp_path)
    base.mkdir(parents=True, exist_ok=True)
    subj = base / "subj"
    subj.mkdir()
    (subj / "f.txt").write_text("x", encoding="utf-8")
    oracle = {"A": "ok", "B": "ok"}
    receipt = run_exact_set(
        exact_ids=["A", "B"],
        runners={"A": lambda: {"ok": 1}, "B": lambda: {"ok": 1}},
        oracle=oracle, subject_dir=subj, out_dir=base / "out",
        raw_dir=base / "out" / "raw", scope="s",
    )
    path = base / "out" / f"receipt-{receipt['run_id']}.json"
    return subj, oracle, receipt, path


def _resign(path):
    doc = json.loads(path.read_text(encoding="utf-8"))
    body = {k: v for k, v in doc.items() if k != "receipt_digest"}
    doc["receipt_digest"] = sha256_bytes(canonical_json(body).encode("utf-8"))
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    return doc


def _tamper_raw_and_resign(receipt_path, mutate_raw):
    doc = json.loads(receipt_path.read_text(encoding="utf-8"))
    case = doc["cases"][0]
    raw_path = receipt_path.parent / case["raw_ref"]
    raw_doc = json.loads(raw_path.read_text(encoding="utf-8"))
    mutate_raw(raw_doc)
    raw_path.write_text(json.dumps(raw_doc, ensure_ascii=False), encoding="utf-8")
    case["raw_sha256"] = sha256_file(raw_path)
    body = {k: v for k, v in doc.items() if k != "receipt_digest"}
    doc["receipt_digest"] = sha256_bytes(canonical_json(body).encode("utf-8"))
    receipt_path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def test_consume_strict_rejects_raw_expected_and_subject_tamper(tmp_path):
    subj, oracle, receipt, path = _receipt_fixture(tmp_path)
    good = consume(path, expected_exact=["A", "B"],
                   expected_subject_digest=tree_digest(subj), oracle=oracle)
    assert good["verdict"] == "ACCEPTED"

    _tamper_raw_and_resign(path, lambda d: d.__setitem__("expected", "TAMPER"))
    out = consume(path, expected_exact=["A", "B"],
                  expected_subject_digest=tree_digest(subj), oracle=oracle)
    assert out["verdict"] == "REJECTED"
    assert "RAW_EXPECTED_MISMATCH:A" in out["problems"]

    subj2, oracle2, receipt2, path2 = _receipt_fixture(tmp_path / "two")
    _tamper_raw_and_resign(path2, lambda d: d.__setitem__("subject", "other"))
    out2 = consume(path2, expected_exact=["A", "B"],
                   expected_subject_digest=tree_digest(subj2), oracle=oracle2)
    assert out2["verdict"] == "REJECTED"
    assert "RAW_SUBJECT_LABEL_MISMATCH:A" in out2["problems"]


def test_consume_strict_requires_subject_tree_checked(tmp_path):
    subj, oracle, receipt, path = _receipt_fixture(tmp_path)
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["subject_tree_checked"] = False
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    _resign(path)
    out = consume(path, expected_exact=["A", "B"],
                  expected_subject_digest=tree_digest(subj), oracle=oracle)
    assert out["verdict"] == "REJECTED"
    assert "SUBJECT_TREE_UNVERIFIED" in out["problems"]


def test_consume_rejects_duplicate_expected_exact_and_malformed_receipts(tmp_path):
    subj, oracle, receipt, path = _receipt_fixture(tmp_path)
    out = consume(path, expected_exact=["A", "A"],
                  expected_subject_digest=tree_digest(subj), oracle=oracle)
    assert out["verdict"] == "REJECTED"
    assert "EXPECTED_EXACT_DUPLICATE" in out["problems"]

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{", encoding="utf-8")
    assert consume(bad_json, expected_exact=["A"], expected_subject_digest="x",
                   oracle=oracle)["problems"] == ["RECEIPT_UNREADABLE"]
    bad_shape = tmp_path / "shape.json"
    bad_shape.write_text("[]", encoding="utf-8")
    assert consume(bad_shape, expected_exact=["A"], expected_subject_digest="x",
                   oracle=oracle)["problems"] == ["RECEIPT_INVALID"]

    bad_case = json.loads(path.read_text(encoding="utf-8"))
    bad_case["cases"] = ["not-a-dict"]
    _resign_doc(path, bad_case)
    out2 = consume(path, expected_exact=["A", "B"],
                   expected_subject_digest=tree_digest(subj), oracle=oracle)
    assert out2["verdict"] == "REJECTED"
    assert "CASE_INVALID" in out2["problems"]


def _resign_doc(path, doc):
    body = {k: v for k, v in doc.items() if k != "receipt_digest"}
    doc["receipt_digest"] = sha256_bytes(canonical_json(body).encode("utf-8"))
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def test_deliver_verify_package_and_receipt_are_fail_closed(tmp_path):
    dist = tmp_path / "dist"
    manifest = build_dist(ROOT, dist)
    home = tmp_path / "home"
    install(dist, home)
    assert verify_install(home)["ok"] is True
    receipt = verify_install_receipt(home, expected_dist_digest=manifest["dist_digest"])
    assert receipt["ok"] is True

    # Extra undeclared file in the installed tree.
    (home / "undeclared.txt").write_text("injected", encoding="utf-8")
    tree = verify_install(home)
    assert tree["ok"] is False and tree["problem"] == "UNEXPECTED_MEMBER"
    assert "undeclared.txt" in tree["bad"]
    (home / "undeclared.txt").unlink()

    # Receipt readback exact set must match the manifest members.
    receipt_path = home / "install-receipt.json"
    original = json.loads(receipt_path.read_text(encoding="utf-8"))
    truncated = json.loads(json.dumps(original))
    truncated["readback"] = truncated["readback"][:-1]
    truncated["file_count"] = len(truncated["readback"])
    body = {k: v for k, v in truncated.items() if k != "receipt_digest"}
    truncated["receipt_digest"] = sha256_bytes(canonical_json(body).encode("utf-8"))
    receipt_path.write_text(json.dumps(truncated, ensure_ascii=False), encoding="utf-8")
    bad = verify_install_receipt(home)
    assert bad["ok"] is False
    assert bad["problem"] == "INSTALL_RECEIPT_READBACK_SET"

    # A self-consistent receipt with a foreign dist_digest is still refused
    # because it is bound to the manifest actually installed.
    foreign = json.loads(json.dumps(original))
    foreign["dist_digest"] = "0" * 64
    body = {k: v for k, v in foreign.items() if k != "receipt_digest"}
    foreign["receipt_digest"] = sha256_bytes(canonical_json(body).encode("utf-8"))
    receipt_path.write_text(json.dumps(foreign, ensure_ascii=False), encoding="utf-8")
    bad2 = verify_install_receipt(home)
    assert bad2["ok"] is False
    assert bad2["problem"] == "INSTALL_RECEIPT_DIST_MISMATCH"


def test_deliver_verify_install_detects_bad_content_digest_and_duplicate_member(tmp_path):
    dist = tmp_path / "dist"
    manifest = build_dist(ROOT, dist)
    home = tmp_path / "home"
    install(dist, home)
    installed_manifest_path = home / "dist-manifest.json"
    doc = json.loads(installed_manifest_path.read_text(encoding="utf-8"))
    bad_content = json.loads(json.dumps(doc))
    bad_content["content_digest"] = "0" * 64
    body = {k: v for k, v in bad_content.items() if k != "dist_digest"}
    bad_content["dist_digest"] = sha256_bytes(canonical_json(body).encode("utf-8"))
    installed_manifest_path.write_text(json.dumps(bad_content), encoding="utf-8")
    res = verify_install(home)
    assert res["ok"] is False and res["problem"] == "MANIFEST_CONTENT_DIGEST"

    dup = json.loads(json.dumps(doc))
    dup["files"].append(dict(dup["files"][0]))
    dup["file_count"] = len(dup["files"])
    dup["content_digest"] = content_dist_digest(dup)
    body = {k: v for k, v in dup.items() if k != "dist_digest"}
    dup["dist_digest"] = sha256_bytes(canonical_json(body).encode("utf-8"))
    installed_manifest_path.write_text(json.dumps(dup), encoding="utf-8")
    res2 = verify_install(home)
    assert res2["ok"] is False and res2["problem"] == "DUPLICATE_MEMBER"
