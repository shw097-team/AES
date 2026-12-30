"""Ticket 73 evidence lifecycle tests — TEST_ENV_ONLY."""
from __future__ import annotations

import json
import os
import stat
from pathlib import Path

import pytest

from aes import evidence_lifecycle as el


def _claim(cid="T73-C001", digest=None, text="demo claim"):
    d = digest or "a" * 64
    return {
        "claim_id": cid,
        "claim_text": text,
        "verdict": "VERIFIED",
        "counts": {"numerator": 1, "denominator": 1},
        "evidence_digest": "sha256:" + d,
        "store_id": "cas://sha256/" + d,
        "grade": "A",
        "residual_id": None,
        "producer": "pytest",
        "supersedes": None,
    }


def _repo(tmp_path: Path):
    repo = tmp_path / "repo"
    (repo / "evidence" / "r1").mkdir(parents=True)
    (repo / "evidence" / "r1" / "raw").mkdir(parents=True)
    (repo / "evidence" / "r1" / "raw" / "pytest.log").write_text(
        "1 passed\n", encoding="utf-8")
    (repo / "closeout-2026-12-30").mkdir(parents=True)
    (repo / "closeout-2026-12-30" / "P1-CLOSURE.json").write_text(
        '{"ok":true}\n', encoding="utf-8")
    (repo / "plugin-dist" / "aes" / "runtime").mkdir(parents=True)
    (repo / "plugin-dist" / "aes" / "runtime" / "x.py").write_text(
        "print('x')\n", encoding="utf-8")
    (repo / "AMBP" / "bundle").mkdir(parents=True)
    (repo / "AMBP" / "bundle" / "bundle.json").write_text(
        '{"bundle":true}\n', encoding="utf-8")
    (repo / "AMBP" / "README.md").write_text("readme\n", encoding="utf-8")
    (repo / "release").mkdir()
    (repo / "release" / "sealed.zip").write_bytes(b"sealed")
    return repo


def _extra(tmp_path: Path):
    ex = tmp_path / "extras"
    ex.mkdir()
    (ex / "claim-a.json").write_text('{"evidence":"a"}\n', encoding="utf-8")
    return ex


def _claim_for_file(path: Path, cid="T73-C001"):
    data = path.read_bytes()
    d = el.sha256_bytes(data)
    return _claim(cid, d)


def test_rule_self_check_and_hard_a_never_downgraded():
    res = el.rule_self_check()
    assert res["ok"] is True, res
    assert el.classify_ref("AMBP/sources.json")["grade"] == "A"
    assert el.classify_ref("AMBP/sources.json", builder_grade="C")[
        "builder_downgrade_rejected"] is True
    assert el.classify_ref("unknown/blob.bin")["rule_id"] == "U1_UNKNOWN_DEFAULT_A"
    assert el.classify_ref("unknown/blob.bin")["grade"] == "A"
    assert el.classify_ref("plugin-dist/aes/runtime/x.py",
                           digest_has_canonical=True)["grade"] == "C"


def test_canonical_json_sorted_compact_ascii():
    raw = el.canonical_json_bytes({"b": 1, "a": "中文"})
    assert raw.startswith(b'{"a":"\\u4e2d\\u6587","b":1}')
    assert b" " not in raw


def test_cas_whole_file_readonly_dedup_and_corrupt_detection(tmp_path):
    cas = tmp_path / "cas"
    data = b"same content"
    d = el.sha256_bytes(data)
    assert el.write_cas_object(cas, d, data) == "written"
    assert el.write_cas_object(cas, d, data) == "existing"
    p = el.cas_object_path(cas, d)
    assert p.is_file() and el._is_readonly(p)
    assert el.verify_cas_object(cas, d)["ok"] is True
    # Corrupt a non-readonly copy path to prove hash verification fail-closed.
    os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
    p.write_bytes(b"tampered")
    v = el.verify_cas_object(cas, d)
    assert v["ok"] is False and v["error"] == "CAS_HASH_MISMATCH"


def test_closeout_is_single_operation_and_builds_cas_bundle_state(tmp_path):
    repo = _repo(tmp_path)
    cas = tmp_path / "cas"
    bundle = tmp_path / "bundle"
    extra = _extra(tmp_path)
    claim = _claim_for_file(extra / "claim-a.json")
    receipt = el.closeout(
        repo, cas, bundle, [claim],
        sealed_version="dff052d9" + "0" * 32,
        extra_roots=[("ticket73", extra)],
        receipt_path=tmp_path / "receipt.json",
    )
    assert receipt["ok"] is True
    assert receipt["bundle"]["leaf_count"] == 1
    assert receipt["acceptance"]["batch_reconciliation_diff"] == 0
    assert (bundle / "bundle.jsonl").is_file()
    assert (bundle / "root.json").is_file()
    assert (bundle / "roots.jsonl").is_file()
    assert (bundle / "tombstones.jsonl").is_file()
    assert (bundle / "state-ledger.jsonl").is_file()
    assert (tmp_path / "receipt.json").is_file()
    v = el.verify_bundle(bundle, cas_root=cas, deep_cas=True)
    assert v["ok"] is True, v["errors"]
    # state ledger has repo records as VERIFIED and no extra record
    states = [json.loads(x) for x in
              (bundle / "state-ledger.jsonl").read_text(encoding="ascii").splitlines()]
    assert states and all(s["state"] == "VERIFIED" for s in states)
    assert all(not s["logical_path"].startswith("ticket73/") for s in states)
    # query one command resolves to CAS
    q = el.query_claim(bundle, claim["claim_id"], cas_root=cas)
    assert q["ok"] is True and q["evidence"]["verified"] is True


def test_closeout_failure_leaves_no_success_receipt(tmp_path):
    repo = _repo(tmp_path)
    cas = tmp_path / "cas"
    bundle = tmp_path / "bundle"
    extra = _extra(tmp_path)
    claim = _claim_for_file(extra / "claim-a.json")
    rpath = tmp_path / "receipt.json"
    el.closeout(repo, cas, bundle, [claim], sealed_version="sealed",
                extra_roots=[("ticket73", extra)], receipt_path=rpath)
    assert rpath.is_file()
    bad = dict(claim)
    bad["claim_id"] = ""  # invalid -> must fail before writing success receipt
    with pytest.raises(el.EvidenceLifecycleError):
        el.closeout(repo, cas, bundle, [bad], sealed_version="sealed",
                    extra_roots=[("ticket73", extra)], receipt_path=rpath)
    assert not rpath.exists()
    assert (tmp_path / "receipt.prev.json").is_file()


def test_root_hash_catches_changed_verdict_and_missing_row(tmp_path):
    repo = _repo(tmp_path)
    cas = tmp_path / "cas"
    bundle = tmp_path / "bundle"
    extra = _extra(tmp_path)
    c1 = _claim_for_file(extra / "claim-a.json", "T73-C001")
    c2 = _claim_for_file(repo / "AMBP" / "README.md", "T73-C002")
    el.closeout(repo, cas, bundle, [c1, c2], sealed_version="sealed",
                extra_roots=[("ticket73", extra)],
                receipt_path=tmp_path / "r.json")
    orig = (bundle / "bundle.jsonl").read_bytes()
    rid = el.verify_bundle(bundle)["root_hash"]
    # change a verdict without changing row count -> root mismatch
    lines = orig.splitlines()
    row = json.loads(lines[1].decode("ascii"))
    row["verdict"] = "UNVERIFIED"
    lines[1] = el.canonical_json_bytes(row)
    (bundle / "bundle.jsonl").write_bytes(b"\n".join(lines) + b"\n")
    v = el.verify_bundle(bundle)
    assert v["ok"] is False and any("ROOT_HASH_MISMATCH" in e for e in v["errors"])
    # restore, then drop one row -> expected_rows mismatch
    (bundle / "bundle.jsonl").write_bytes(orig)
    lines = orig.splitlines()
    (bundle / "bundle.jsonl").write_bytes(b"\n".join(lines[:-1]) + b"\n")
    v2 = el.verify_bundle(bundle)
    assert v2["ok"] is False and any("ROOT_HASH_MISMATCH" in e for e in v2["errors"])
    # Direct root.json tamper is also caught.
    (bundle / "bundle.jsonl").write_bytes(orig)
    root_obj = json.loads((bundle / "root.json").read_text(encoding="ascii"))
    root_obj["root_hash"] = "0" * 64
    (bundle / "root.json").write_bytes(
        el.canonical_json_bytes(root_obj) + b"\n")
    root_lines = (bundle / "roots.jsonl").read_bytes().splitlines()
    root_lines[-1] = el.canonical_json_bytes(root_obj)
    (bundle / "roots.jsonl").write_bytes(b"\n".join(root_lines) + b"\n")
    v3 = el.verify_bundle(bundle)
    assert v3["ok"] is False and any("ROOT_HASH_MISMATCH" in e for e in v3["errors"])


def test_root_history_chains_previous_hash(tmp_path):
    repo = _repo(tmp_path)
    cas = tmp_path / "cas"
    bundle = tmp_path / "bundle"
    extra = _extra(tmp_path)
    c1 = _claim_for_file(extra / "claim-a.json")
    el.closeout(repo, cas, bundle, [c1], sealed_version="sealed",
                extra_roots=[("ticket73", extra)], receipt_path=tmp_path / "r1.json")
    r1 = json.loads((bundle / "root.json").read_text(encoding="ascii"))["root_hash"]
    c2 = _claim_for_file(repo / "AMBP" / "README.md", "T73-C002")
    el.closeout(repo, cas, bundle, [c1, c2], sealed_version="sealed",
                extra_roots=[("ticket73", extra)], receipt_path=tmp_path / "r2.json")
    roots = [json.loads(x) for x in
             (bundle / "roots.jsonl").read_text(encoding="ascii").splitlines()]
    assert len(roots) == 2
    assert roots[0]["prev_root_hash"] is None
    assert roots[1]["prev_root_hash"] == r1
    assert roots[1]["root_hash"] != r1


def test_cas_missing_or_corrupt_fails_verify_and_closure(tmp_path):
    repo = _repo(tmp_path)
    cas = tmp_path / "cas"
    bundle = tmp_path / "bundle"
    extra = _extra(tmp_path)
    claim = _claim_for_file(extra / "claim-a.json")
    el.closeout(repo, cas, bundle, [claim], sealed_version="sealed",
                extra_roots=[("ticket73", extra)], receipt_path=tmp_path / "r.json")
    d = el.parse_digest_ref(claim["evidence_digest"])
    p = el.cas_object_path(cas, d)
    os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
    p.unlink()
    v = el.verify_bundle(bundle, cas_root=cas, deep_cas=True)
    assert v["ok"] is False and any("CAS_MISSING" in e for e in v["errors"])
    # restore valid object, then corrupt it in place
    original = (tmp_path / "extras" / "claim-a.json").read_bytes()
    el.write_cas_object(cas, d, original)
    p = el.cas_object_path(cas, d)
    os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
    p.write_bytes(b"corrupt")
    v3 = el.verify_bundle(bundle, cas_root=cas, deep_cas=True)
    assert v3["ok"] is False and any("CAS_MISMATCH" in e for e in v3["errors"])
    # Closeout must fail closed rather than overwriting a corrupt CAS object.
    with pytest.raises(el.EvidenceLifecycleError) as exc:
        el.closeout(repo, cas, bundle, [claim], sealed_version="sealed",
                    extra_roots=[("ticket73", extra)],
                    receipt_path=tmp_path / "r2.json")
    assert exc.value.code == "CAS_CORRUPT"
    assert not (tmp_path / "r2.json").exists()


def test_tombstone_append_only_chain_and_no_absolute_path(tmp_path):
    repo = _repo(tmp_path)
    cas = tmp_path / "cas"
    bundle = tmp_path / "bundle"
    extra = _extra(tmp_path)
    claim = _claim_for_file(extra / "claim-a.json")
    el.closeout(repo, cas, bundle, [claim], sealed_version="sealed",
                extra_roots=[("ticket73", extra)], receipt_path=tmp_path / "r.json")
    d = "sha256:" + "b" * 64
    t1 = el.append_tombstone(bundle, deleted_what="plugin-dist/aes/runtime/x.py",
                             rule="R-TEST", original_digest=d,
                             approval_gate="gate3-test")["tombstone"]
    t2 = el.append_tombstone(bundle, deleted_what="plugin-dist/aes/runtime/y.py",
                             rule="R-TEST", original_digest=d,
                             approval_gate="gate3-test")["tombstone"]
    assert t2["prev_hash"] == t1["entry_hash"]
    with pytest.raises(el.EvidenceLifecycleError):
        el.append_tombstone(bundle, deleted_what="/abs/path", rule="r",
                            original_digest=d, approval_gate="g")
    v = el.verify_bundle(bundle)
    assert v["ok"] is True and v["tombstones_count"] == 2


def test_a_grade_manifest_offsite_restore_and_retire_guard(tmp_path):
    repo = _repo(tmp_path)
    cas = tmp_path / "cas"
    bundle = tmp_path / "bundle"
    extra = _extra(tmp_path)
    claim = _claim_for_file(extra / "claim-a.json")
    el.closeout(repo, cas, bundle, [claim], sealed_version="sealed",
                extra_roots=[("ticket73", extra)], receipt_path=tmp_path / "r.json")
    manifest = tmp_path / "manifest-a.json"
    m = el.build_a_manifest(bundle, cas, manifest)
    assert m["a_digest_count"] >= 1
    off = tmp_path / "offsite-analog"
    st = el.stage_offsite(manifest, cas, off, offsite_label="TEST_TRUE_OFFSITE")
    assert st["ok"] is True and st["offsite_complete"] is True
    assert st["source_is_true_offsite"] is True
    # A local-analog labeled copy is not allowed to satisfy gate③ A-grade eligibility.
    local_analog = tmp_path / "offsite-local-only"
    st_local = el.stage_offsite(manifest, cas, local_analog,
                                offsite_label="LOCAL_ANALOG_ONLY_NOT_OFFSITE")
    assert st_local["offsite_complete"] is False
    # root compare passes
    assert el.compare_root(manifest, bundle)["ok"] is True
    # restore drill with CAS argument absent
    rd = tmp_path / "restore"
    drill = el.restore_drill(manifest, off, rd,
                             offsite_label="LOCAL_ANALOG_ONLY_NOT_OFFSITE")
    assert drill["ok"] is True
    assert drill["verified_a_digests"] == drill["expected_a_digests"]
    # A-grade missing CAS or offsite blocks retirement
    target = "AMBP/bundle/bundle.json"  # H6 -> A
    ok_with_copies = el.retirement_check(
        bundle, cas, off, target, repo_root=repo,
        gate3_owner_approval=True, offsite_is_true_offsite=True)
    assert ok_with_copies["effective_grade"] == "A"
    assert ok_with_copies["eligible"] is True, ok_with_copies
    local_only = el.retirement_check(
        bundle, cas, local_analog, target, repo_root=repo,
        gate3_owner_approval=True, offsite_is_true_offsite=False)
    assert "A_GRADE_OFFSITE_NOT_TRUE_OFFSITE" in local_only["blocked_reasons"]
    missing_off = el.retirement_check(bundle, cas, tmp_path / "no-offsite",
                                       target, repo_root=repo,
                                       gate3_owner_approval=True,
                                       offsite_is_true_offsite=True)
    assert missing_off["eligible"] is False
    assert "A_GRADE_MISSING_OFFSITE" in missing_off["blocked_reasons"]
    missing_cas = el.retirement_check(bundle, tmp_path / "empty-cas", off,
                                      target, repo_root=repo,
                                      gate3_owner_approval=True,
                                      offsite_is_true_offsite=True)
    assert "A_GRADE_MISSING_CAS" in missing_cas["blocked_reasons"]
    missing_reop = el.retirement_check(bundle, cas, off, target,
                                        repo_root=tmp_path / "empty-repo",
                                        gate3_owner_approval=True,
                                        offsite_is_true_offsite=True)
    assert "A_GRADE_MISSING_REPO_ORIGINAL" in missing_reop["blocked_reasons"]
    # B-grade retention undefined blocks; C-grade regeneration unverified is residual
    b = el.retirement_check(bundle, cas, off, "AMBP/README.md",
                            repo_root=repo, gate3_owner_approval=True,
                            offsite_is_true_offsite=True)
    assert b["effective_grade"] == "B"
    assert "B_RETENTION_UNDEFINED" in b["blocked_reasons"]
    c = el.retirement_check(bundle, cas, off, "plugin-dist/aes/runtime/x.py",
                            repo_root=repo, gate3_owner_approval=True,
                            offsite_is_true_offsite=True)
    assert "C_REGENERATION_UNVERIFIED_RESIDUAL" in c["blocked_reasons"]


def test_secret_scan_quarantines_file_and_continues(tmp_path):
    repo = _repo(tmp_path)
    # Add a synthetic-looking real token shape to make the scanner hit.
    (repo / "evidence" / "r1" / "raw" / "leak.log").write_text(
        "token ghp_" + "A" * 36 + "\n", encoding="utf-8")
    cas = tmp_path / "cas"
    bundle = tmp_path / "bundle"
    extra = _extra(tmp_path)
    claim = _claim_for_file(extra / "claim-a.json")
    el.closeout(repo, cas, bundle, [claim], sealed_version="sealed",
                extra_roots=[("ticket73", extra)], receipt_path=tmp_path / "r.json")
    manifest = tmp_path / "manifest-a.json"
    el.build_a_manifest(bundle, cas, manifest)
    off = tmp_path / "offsite"
    st = el.stage_offsite(manifest, cas, off)
    assert st["quarantined_count"] >= 1
    assert st["offsite_complete"] is False
    # the quarantined digest was not copied; other clean objects were
    qd = el.parse_digest_ref(st["quarantined"][0]["digest"])
    assert not el.cas_object_path(off, qd).exists()
    assert st["objects_copied"] + st["objects_existing"] >= 1


def test_protected_tree_digest_stable_and_detects_change(tmp_path):
    repo = _repo(tmp_path)
    d1 = el.protected_tree_digest(repo, ["release", "evidence"])
    assert d1["ok"] is True
    (repo / "release" / "sealed.zip").write_bytes(b"changed")
    d2 = el.protected_tree_digest(repo, ["release", "evidence"])
    assert d1["tree_digest"] != d2["tree_digest"]


def test_dangling_reference_resolver_non_gating(tmp_path):
    repo = _repo(tmp_path)
    cas = tmp_path / "cas"
    bundle = tmp_path / "bundle"
    extra = _extra(tmp_path)
    claim = _claim_for_file(extra / "claim-a.json")
    el.closeout(repo, cas, bundle, [claim], sealed_version="sealed",
                extra_roots=[("ticket73", extra)], receipt_path=tmp_path / "r.json")
    # Delete a repo original after closeout: resolver reports UNVERIFIED, not a gate.
    (repo / "AMBP" / "README.md").unlink()
    res = el.dangling_references(repo, bundle, cas)
    assert res["ok"] is True and res["non_gating"] is True
    assert res["dangling_count"] >= 1
