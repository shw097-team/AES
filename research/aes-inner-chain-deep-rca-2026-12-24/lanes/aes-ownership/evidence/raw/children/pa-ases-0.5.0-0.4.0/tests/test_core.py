import json
import os
from pathlib import Path

import pytest

from pa_ases.assure import consume, readiness, run_exact_set, tree_digest
from pa_ases.bundle import (build_bundle, content_digest, import_bundle,
                                validate_bundle)
from pa_ases.chain import run_thin_chain
from pa_ases.compiler import compile_bundle, discover, revise
from pa_ases.execution import Budget, Executor, read_dag
from pa_ases.util import PaAsesError, canonical_json, sha256_bytes


def sources():
    return {
        "mission_id": "PA-ASES-NATIVE-CONSTRUCTION",
        "revision": "v1",
        "target_ref": "7e6478148e22c85668b54757c127175940950e3c7b4f5121fd4e7a9af42bf15c",
        "turns": [
            {"id": "T1", "role": "explicit", "text": "我需要一個私人文件庫，能匯入、搜尋、備份。"},
            {"id": "T2", "role": "rejected", "text": "不要公開任何私人內容。"},
            {"id": "T3", "role": "conflict", "conflict_id": "C1", "supersedes": ["T0"],
             "text": "先前選擇 A，後來改選 B。"},
        ],
        "attachments": [{"id": "A1", "name": "note.txt", "bytes": 6, "sha256": "a" * 64}],
        "requirements": [{"id": "REQ-026", "text": "合成文件管理器"}],
        "domain_terms": [{"term": "文件", "meaning": "受管理的 UTF-8 內容"}],
        "components": [{"name": "PoC0", "role": "本機文件庫"}],
        "contracts": [{"name": "bundle", "rule": "digest 綁定"}],
        "hosts": [{"host": "Codex", "role": "施工", "state": "VERIFIED"},
                  {"host": "Chat", "role": "部署", "state": "LIMITED"}],
        "acceptance_cases": [{"id": "SRC04:P0-01", "expected": "保存內容"}],
        "non_goals": ["公開產品"],
        "dag": [
            {"task_id": "S01", "depends_on": "", "write_scope": "evidence", "expected": "ledger"},
            {"task_id": "S02", "depends_on": "S01", "write_scope": "bundle", "expected": "bundle"},
            {"task_id": "S03", "depends_on": "S02", "write_scope": "exec", "expected": "import"},
        ],
    }


def write_sources(tmp_path, data=None):
    path = tmp_path / "sources.json"
    path.write_text(json.dumps(data or sources(), ensure_ascii=False), encoding="utf-8")
    return path


SPEC = "7e6478148e22c85668b54757c127175940950e3c7b4f5121fd4e7a9af42bf15c"


def authority():
    return (
        {"decision": "APPROVED_TARGET", "approval_id": "TEST-APPROVAL",
         "subject_sha256": SPEC, "scope": "test scope"},
        {"revision": "2026.12.09-local.6-engineering-r2a",
         "current": {"ref": "openspec/specs", "semantics": "empty Greenfield"},
         "ordered_active_deltas": [{"sha256": SPEC,
                                    "ref": "openspec/changes/build-private-ase-stack/specs/private-engineering/spec.md"}],
         "implementation_receipt": None},
    )


def test_discovery_classifies_and_blocks_on_blocking_missing():
    d = discover(sources())
    assert [i["role"] for i in d["items"]] == ["explicit", "rejected", "conflict"]
    assert d["blocked"] is False
    bad = sources()
    bad["turns"].append({"id": "T9", "role": "missing", "blocking": True, "text": "缺附件"})
    assert discover(bad)["blocked"] is True


def test_compile_creates_four_packs_and_valid_bundle(tmp_path):
    out = tmp_path / "bundle"
    result = compile_bundle(write_sources(tmp_path), out)
    assert (out / "packs/01-intent-outcomes.md").is_file()
    assert (out / "packs/04-implementation-verification.md").is_file()
    bundle = validate_bundle(out)
    assert bundle["bundle_digest"] == result["bundle"]["bundle_digest"]
    assert len(bundle["files"]) == 6


def test_bundle_rejects_tamper_duplicate_and_escape(tmp_path):
    out = tmp_path / "bundle"
    compile_bundle(write_sources(tmp_path), out)
    (out / "packs/01-intent-outcomes.md").write_text("tampered", encoding="utf-8")
    with pytest.raises(PaAsesError) as exc:
        validate_bundle(out)
    assert exc.value.code == "DIGEST_MISMATCH"

    out2 = tmp_path / "bundle2"
    compile_bundle(write_sources(tmp_path), out2)
    b = json.loads((out2 / "bundle.json").read_text(encoding="utf-8"))
    b["files"].append(dict(b["files"][0]))
    (out2 / "bundle.json").write_text(json.dumps(b, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(PaAsesError) as exc:
        validate_bundle(out2)
    assert exc.value.code in ("DUPLICATE_MEMBER", "DIGEST_MISMATCH")

    out3 = tmp_path / "bundle3"
    compile_bundle(write_sources(tmp_path), out3)
    b = json.loads((out3 / "bundle.json").read_text(encoding="utf-8"))
    b["files"][0]["path"] = "../escape.md"
    (out3 / "bundle.json").write_text(json.dumps(b, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(PaAsesError) as exc:
        validate_bundle(out3)
    assert exc.value.code == "PATH_DENIED"


def test_import_is_atomic_on_rejection(tmp_path):
    out = tmp_path / "bundle"
    compile_bundle(write_sources(tmp_path), out)
    root = tmp_path / "root"
    root.mkdir()
    (out / "packs/02-domain-requirements.md").write_text("x", encoding="utf-8")
    with pytest.raises(PaAsesError):
        import_bundle(out, root, formal=False)
    assert not (root / "current.json").exists()
    assert list(root.iterdir()) == []


def test_import_and_current_pointer(tmp_path):
    out = tmp_path / "bundle"
    compile_bundle(write_sources(tmp_path), out)
    root = tmp_path / "root"
    res = import_bundle(out, root, formal=False)
    current = json.loads((root / "current.json").read_text(encoding="utf-8"))
    assert current["bundle_digest"] == res["bundle_digest"]
    assert current["formal"] is False
    assert (root / current["dag_ref"]).is_file()


def test_formal_import_requires_approval_and_snapshot(tmp_path):
    out = tmp_path / "bundle"
    compile_bundle(write_sources(tmp_path), out)
    root = tmp_path / "root"
    with pytest.raises(PaAsesError) as exc:
        import_bundle(out, root, formal=True)
    assert exc.value.code == "AUTHORITY_REQUIRED"
    assert not (root / "current.json").exists()


def test_no_authority_import_is_candidate_and_marked_nonformal(tmp_path):
    out = tmp_path / "bundle"
    compile_bundle(write_sources(tmp_path), out)
    res = import_bundle(out, tmp_path / "root")
    current = json.loads((tmp_path / "root" / "current.json").read_text(encoding="utf-8"))
    assert current["formal"] is False and current["bundle_digest"] == res["bundle_digest"]


def test_snapshot_without_approval_is_refused(tmp_path):
    out = tmp_path / "bundle"
    compile_bundle(write_sources(tmp_path), out)
    _, snapshot = authority()
    with pytest.raises(PaAsesError) as exc:
        import_bundle(out, tmp_path / "root", snapshot=snapshot)
    assert exc.value.code == "AUTHORITY_REQUIRED"


def test_approval_only_is_admitted_as_formal(tmp_path):
    out = tmp_path / "bundle"
    compile_bundle(write_sources(tmp_path), out)
    approval, _ = authority()
    res = import_bundle(out, tmp_path / "root", approval=approval)
    current = json.loads((tmp_path / "root" / "current.json").read_text(encoding="utf-8"))
    assert current["formal"] is True and current["bundle_digest"] == res["bundle_digest"]


def test_formal_import_binds_base_and_target(tmp_path):
    out = tmp_path / "bundle"
    compile_bundle(write_sources(tmp_path), out)
    approval, snapshot = authority()
    res = import_bundle(tmp_path / "bundle", tmp_path / "root",
                        approval=approval, snapshot=snapshot)
    current = json.loads((tmp_path / "root" / "current.json").read_text(encoding="utf-8"))
    assert current["formal"] is True
    assert current["bundle_digest"] == res["bundle_digest"]


def test_formal_import_rejects_missing_approval_subject(tmp_path):
    out = tmp_path / "bundle"
    compile_bundle(write_sources(tmp_path), out)
    approval, snapshot = authority()
    approval.pop("subject_sha256")
    with pytest.raises(PaAsesError) as exc:
        import_bundle(out, tmp_path / "root", approval=approval, snapshot=snapshot)
    assert exc.value.code == "AUTHORITY_REQUIRED"


def test_formal_import_rejects_target_mismatch(tmp_path):
    out = tmp_path / "bundle"
    compile_bundle(write_sources(tmp_path), out)
    approval, snapshot = authority()
    approval["subject_sha256"] = "a" * 64
    with pytest.raises(PaAsesError) as exc:
        import_bundle(out, tmp_path / "root", approval=approval, snapshot=snapshot)
    assert exc.value.code == "BASE_MISMATCH"


def test_formal_import_rejects_foreign_base_ref(tmp_path):
    data = sources()
    data["base_ref"] = "someone-else-bundle"
    out = tmp_path / "bundle"
    compile_bundle(write_sources(tmp_path, data), out)
    approval, snapshot = authority()
    with pytest.raises(PaAsesError) as exc:
        import_bundle(out, tmp_path / "root", approval=approval, snapshot=snapshot)
    assert exc.value.code == "BASE_MISMATCH"


def test_formal_revise_admits_when_snapshot_records_base_digest(tmp_path):
    base = tmp_path / "v1"
    compile_bundle(write_sources(tmp_path), base)
    base_digest = validate_bundle(base)["bundle_digest"]
    out = tmp_path / "v2"
    revise(base, {"reason": "fix", "affected_cases": ["X"], "revision": "v2"}, out)
    approval, snapshot = authority()
    snapshot["implementation_receipt"] = {"bundle_digest": base_digest}
    res = import_bundle(out, tmp_path / "root", approval=approval, snapshot=snapshot)
    assert res["bundle_digest"] == validate_bundle(out)["bundle_digest"]


def test_revise_keeps_base_and_records_affected_cases(tmp_path):
    base = tmp_path / "v1"
    compile_bundle(write_sources(tmp_path), base)
    change = {"reason": "修正搜尋", "affected_cases": ["SRC04:P0-11"], "revision": "v2"}
    out = tmp_path / "v2"
    result = revise(base, change, out)
    assert result["revision_record"]["base_digest"] == validate_bundle(base)["bundle_digest"]
    assert validate_bundle(out)["revision"] == "v2"
    assert validate_bundle(base)["revision"] == "v1"


def test_revise_a_revised_bundle_yields_the_next_generation(tmp_path):
    """A second REVISE is a normal operation, not a duplicate member.

    The first generation copies a bundle that has no revision.json; every later
    generation copies one that does.  The copy loop must not carry the old
    record into the new file list and append a second one.
    """
    base = tmp_path / "v1"
    compile_bundle(write_sources(tmp_path), base)
    v2 = tmp_path / "v2"
    revise(base, {"reason": "fix", "affected_cases": ["X"], "revision": "v2"}, v2)
    v3 = tmp_path / "v3"
    result = revise(v2, {"reason": "second fix", "affected_cases": ["X"],
                         "revision": "v3"}, v3)
    assert result["revision_record"]["base_digest"] == validate_bundle(v2)["bundle_digest"]
    assert validate_bundle(v3)["revision"] == "v3"
    paths = [f["path"] for f in validate_bundle(v3)["files"]]
    assert paths.count("revision.json") == 1
    assert len(paths) == len(set(paths))
    assert validate_bundle(v2)["revision"] == "v2"


def test_dag_rejects_cycles(tmp_path):
    p = tmp_path / "d.tsv"
    p.write_text("task_id\tdepends_on\nA\tB\nB\tA\n", encoding="utf-8")
    with pytest.raises(PaAsesError):
        read_dag(p)


def test_dag_refuses_an_empty_task_set(tmp_path):
    p = tmp_path / "d.tsv"
    p.write_text("task_id\tdepends_on\n", encoding="utf-8")
    with pytest.raises(PaAsesError) as exc:
        read_dag(p)
    assert exc.value.code == "DAG_EMPTY"


def test_compile_requires_a_target_ref(tmp_path):
    data = sources()
    data.pop("target_ref")
    out = tmp_path / "v"
    with pytest.raises(PaAsesError) as exc:
        compile_bundle(write_sources(tmp_path, data), out)
    assert exc.value.code == "INVALID_REFERENCE"
    assert not out.exists()


def test_compile_validates_its_own_output(tmp_path):
    """A stale member left in the output directory is caught, not blessed."""
    out = tmp_path / "v"
    out.mkdir()
    (out / "revision.json").write_text("{}", encoding="utf-8")
    with pytest.raises(PaAsesError) as exc:
        compile_bundle(write_sources(tmp_path), out)
    assert "UNEXPECTED_MEMBER" in str(exc.value)


def test_compile_into_the_same_output_twice_is_still_valid(tmp_path):
    out = tmp_path / "v"
    first = compile_bundle(write_sources(tmp_path), out)
    second = compile_bundle(write_sources(tmp_path), out)
    assert first["bundle"]["content_digest"] == second["bundle"]["content_digest"]
    assert validate_bundle(out)["bundle_digest"] == second["bundle"]["bundle_digest"]


def test_revise_cannot_replace_the_dag(tmp_path):
    base = tmp_path / "v1"
    compile_bundle(write_sources(tmp_path), base)
    with pytest.raises(PaAsesError) as exc:
        revise(base, {"reason": "r", "affected_cases": ["SRC04:P0-01"],
                      "packs": {"dag.tsv": "task_id\tdepends_on\twrite_scope\texpected\n"}},
               tmp_path / "v2")
    assert exc.value.code == "REVISE_MEMBER_FORBIDDEN"
    assert not (tmp_path / "v2").exists()


def test_revise_bad_pack_type_is_named_and_leaves_no_directory(tmp_path):
    base = tmp_path / "v1"
    compile_bundle(write_sources(tmp_path), base)
    bundle = json.loads((base / "bundle.json").read_text(encoding="utf-8"))
    pack = next(f["path"] for f in bundle["files"] if f["path"].startswith("packs/"))
    out = tmp_path / "v2"
    with pytest.raises(PaAsesError) as exc:
        revise(base, {"reason": "r", "affected_cases": ["SRC04:P0-01"],
                      "packs": {pack: {"not": "text"}}}, out)
    assert exc.value.code == "INVALID_REFERENCE"
    assert not out.exists()


def test_chain_refuses_a_directory_that_is_not_a_chain_root(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    note = root / "notes.txt"
    note.write_text("user data", encoding="utf-8")
    with pytest.raises(PaAsesError) as exc:
        run_thin_chain(root, sources())
    assert exc.value.code == "ROOT_NOT_A_CHAIN_ROOT"
    assert note.read_text(encoding="utf-8") == "user data"


def test_executor_stops_and_resumes_without_redo(tmp_path):
    p = tmp_path / "d.tsv"
    p.write_text("task_id\tdepends_on\nA\t\nB\tA\n", encoding="utf-8")
    hits = {"A": 0, "B": 0}
    reg = {"A": lambda r: hits.__setitem__("A", hits["A"] + 1) or {"ok": 1},
           "B": lambda r: hits.__setitem__("B", hits["B"] + 1) or {"ok": 2}}
    rows = read_dag(p)
    state = tmp_path / "state"
    first = Executor(state, reg, Budget(5, 60)).run(rows, "in", stop_after=1)
    assert first["status"] == "STOPPED_FOR_INTERRUPT"
    second = Executor(state, reg, Budget(5, 60)).run(rows, "in")
    assert second["status"] == "COMPLETE" and hits == {"A": 1, "B": 1}
    # different input invalidates the checkpoint and re-runs
    Executor(state, reg, Budget(5, 60)).run(rows, "in-2")
    assert hits == {"A": 2, "B": 2}


def test_executor_refuses_a_falsy_postcondition(tmp_path):
    """``{"ok": 0}`` is not success; it used to be checkpointed APPLIED."""
    p = tmp_path / "d.tsv"
    p.write_text("task_id\tdepends_on\nA\t\n", encoding="utf-8")
    rows = read_dag(p)
    for value in (0, None, ""):
        state = tmp_path / f"state-{value!r}".replace("/", "_")
        out = Executor(state, {"A": lambda r, v=value: {"ok": v}},
                       Budget(5, 60)).run(rows, f"in-{value!r}")
        assert out["status"] == "FAILED", (value, out)
        cp = json.loads((state / "task-A.json").read_text(encoding="utf-8"))
        assert cp["status"] == "FAILED"


def test_exact_set_rejects_missing_and_duplicates(tmp_path):
    subj = tmp_path / "subj"
    subj.mkdir()
    (subj / "f").write_text("x", encoding="utf-8")
    out = tmp_path / "out"
    with pytest.raises(PaAsesError) as exc:
        run_exact_set(exact_ids=[], runners={}, oracle={}, subject_dir=subj,
                      out_dir=out, raw_dir=out / "raw", scope="s")
    assert exc.value.code == "EXACT_SET_EMPTY"
    with pytest.raises(PaAsesError) as exc:
        run_exact_set(exact_ids=["A", "A"], runners={"A": lambda: {"ok": 1}}, oracle={"A": "x"},
                      subject_dir=subj, out_dir=out, raw_dir=out / "raw", scope="s")
    assert exc.value.code == "EXACT_SET_DUPLICATE"
    with pytest.raises(PaAsesError) as exc:
        run_exact_set(exact_ids=["A", "B"], runners={"A": lambda: {"ok": 1}}, oracle={},
                      subject_dir=subj, out_dir=out, raw_dir=out / "raw", scope="s")
    assert exc.value.code == "RUNNER_INCOMPLETE"


def test_exact_set_refuses_ids_that_collide_only_by_case(tmp_path):
    """NTFS folds case: two ids must not share (and overwrite) one raw file."""
    subj = tmp_path / "subj"
    subj.mkdir()
    (subj / "f").write_text("x", encoding="utf-8")
    with pytest.raises(PaAsesError) as exc:
        run_exact_set(
            exact_ids=["SRC04:T22", "src04:t22"],
            runners={"SRC04:T22": lambda: {"ok": 1},
                     "src04:t22": lambda: {"ok": 1}},
            oracle={"SRC04:T22": "x", "src04:t22": "x"},
            subject_dir=subj, out_dir=tmp_path / "out",
            raw_dir=tmp_path / "out" / "raw", scope="s")
    assert exc.value.code == "EXACT_SET_NAME_COLLISION"


def test_verdict_and_consumer_detects_stale_and_tamper(tmp_path):
    subj = tmp_path / "subj"
    subj.mkdir()
    (subj / "f").write_text("x", encoding="utf-8")
    oracle = {"A": "ok", "B": "ok"}
    receipt = run_exact_set(exact_ids=["A", "B"], runners={"A": lambda: {"ok": 1}, "B": lambda: {"ok": 1}},
                            oracle=oracle, subject_dir=subj, out_dir=tmp_path / "out",
                            raw_dir=tmp_path / "out" / "raw", scope="s")
    path = tmp_path / "out" / f"receipt-{receipt['run_id']}.json"
    good = consume(path, expected_exact=["A", "B"],
                   expected_subject_digest=tree_digest(subj), oracle=oracle)
    assert good["verdict"] == "ACCEPTED"
    stale = consume(path, expected_exact=["A", "B"], expected_subject_digest="0" * 64, oracle=oracle)
    assert "STALE_OR_FOREIGN_SUBJECT" in stale["problems"]
    data = json.loads(path.read_text(encoding="utf-8"))
    data["cases"][0]["observed"] = {"ok": True, "tampered": True}
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    assert consume(path, expected_exact=["A", "B"],
                   expected_subject_digest=tree_digest(subj), oracle=oracle)["verdict"] == "REJECTED"


def _resign(receipt_path: Path) -> None:
    doc = json.loads(receipt_path.read_text(encoding="utf-8"))
    body = {k: v for k, v in doc.items() if k != "receipt_digest"}
    doc["receipt_digest"] = sha256_bytes(canonical_json(body).encode("utf-8"))
    receipt_path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def test_consumer_refuses_a_receipt_from_the_future(tmp_path):
    """A post-dated created_at must not extend freshness forever."""
    subj = tmp_path / "subj"
    subj.mkdir()
    (subj / "f").write_text("x", encoding="utf-8")
    oracle = {"A": "ok"}
    receipt = run_exact_set(exact_ids=["A"], runners={"A": lambda: {"ok": 1}},
                            oracle=oracle, subject_dir=subj,
                            out_dir=tmp_path / "out",
                            raw_dir=tmp_path / "out" / "raw", scope="s")
    path = tmp_path / "out" / f"receipt-{receipt['run_id']}.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["created_at"] = "2099-01-01T00:00:00+00:00"
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    _resign(path)
    out = consume(path, expected_exact=["A"], expected_subject_digest=tree_digest(subj),
                  oracle=oracle, max_age_seconds=60)
    assert out["verdict"] == "REJECTED"
    assert "RECEIPT_FROM_THE_FUTURE" in out["problems"]


def test_consumer_honours_the_raw_root_pin(tmp_path):
    """A caller-supplied evidence root must be the root that is read."""
    subj = tmp_path / "subj"
    subj.mkdir()
    (subj / "f").write_text("x", encoding="utf-8")
    oracle = {"A": "ok"}
    receipt = run_exact_set(exact_ids=["A"], runners={"A": lambda: {"ok": 1}},
                            oracle=oracle, subject_dir=subj,
                            out_dir=tmp_path / "out",
                            raw_dir=tmp_path / "out" / "raw", scope="s")
    path = tmp_path / "out" / f"receipt-{receipt['run_id']}.json"
    empty_root = tmp_path / "pinned"
    empty_root.mkdir()
    out = consume(path, expected_exact=["A"], expected_subject_digest=tree_digest(subj),
                  oracle=oracle, raw_root=empty_root)
    assert out["verdict"] == "REJECTED"
    assert any(p.startswith("RAW_") for p in out["problems"])


def test_readiness_holds_when_oracle_inside_subject(tmp_path):
    bundle = tmp_path / "b"
    compile_bundle(write_sources(tmp_path), bundle)
    subj = tmp_path / "subj"
    subj.mkdir()
    oracle = subj / "oracle.json"
    oracle.write_text(json.dumps({"A": "x"}), encoding="utf-8")
    res = readiness(bundle_dir=bundle, oracle_path=oracle, exact_ids=["A"],
                    subject_dir=subj, runner_ids=["A"])
    assert res["verdict"] == "HOLD"
    assert "ORACLE_WRITABLE_BY_SUBJECT" in res["blocking"]


def test_thin_chain_end_to_end(tmp_path):
    import socket
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
            srv.bind(("127.0.0.1", 0))
            srv.listen(1)
            port = srv.getsockname()[1]
        with socket.create_connection(("127.0.0.1", port), timeout=3):
            pass
    except OSError:
        pytest.skip("loopback socket denied by sandbox; chain runs in escalated acceptance")
    result = run_thin_chain(tmp_path / "chain", sources())
    assert result["status"] == "COMPLETE", result
    summary = result["summary"]
    assert summary["assurance_verdict"] == "PASS"
    assert summary["installed_version"]
    chain = json.loads((tmp_path / "chain" / "chain.json").read_text(encoding="utf-8"))
    steps = [s["step"] for s in chain["steps"]]
    assert steps[:3] == ["compiler", "import", "execute"]
    assert "assure" in steps and "deliver-promote" in steps


def _minimal_bundle(path):
    build_bundle(path, mission_id="M", revision="v1", base_ref="empty",
                 target_ref="t", acceptance_ref="a", scope_ref="s",
                 packs={f"pack0{i}": f"# {i}\n" for i in range(1, 5)},
                 dag_rows=[{"task_id": "S01"}],
                 source_refs=[{"turn": "T1", "role": "explicit"}])
    return path


def _rewrite(path, mutate, fix_content=True):
    from pa_ases.util import canonical_json, sha256_bytes
    doc = json.loads((path / "bundle.json").read_text(encoding="utf-8"))
    mutate(doc)
    if fix_content and "content_digest" in doc:
        doc["content_digest"] = content_digest(doc)
    doc.pop("bundle_digest", None)
    doc["bundle_digest"] = sha256_bytes(canonical_json(doc).encode("utf-8"))
    (path / "bundle.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def test_revise_inherits_a_hold_and_cannot_launder_it(tmp_path):
    data = sources()
    data["attachments"] = [{"id": "A1", "name": "note.txt"}]  # no bytes/sha
    base = tmp_path / "v1"
    compile_bundle(write_sources(tmp_path, data), base)
    assert validate_bundle(base)["scope_state"] == "HOLD"
    out = tmp_path / "v2"
    revise(base, {"reason": "r", "affected_cases": ["X"], "revision": "v2"}, out)
    assert validate_bundle(out)["scope_state"] == "HOLD"


def test_revise_refuses_new_or_escaping_pack_paths(tmp_path):
    base = tmp_path / "v1"
    compile_bundle(write_sources(tmp_path), base)
    with pytest.raises(PaAsesError) as exc:
        revise(base, {"reason": "r", "affected_cases": ["X"],
                      "packs": {"packs/05-new.md": "x"}}, tmp_path / "v2")
    assert "UNEXPECTED_MEMBER" in str(exc.value)
    with pytest.raises(PaAsesError):
        revise(base, {"reason": "r", "affected_cases": ["X"],
                      "packs": {"../escape.md": "x"}}, tmp_path / "v3")
    assert not (tmp_path / "escape.md").exists()


def test_revise_rejected_change_leaves_no_output(tmp_path):
    base = tmp_path / "v1"
    compile_bundle(write_sources(tmp_path), base)
    out = tmp_path / "v2"
    with pytest.raises(PaAsesError):
        revise(base, {"revision": "v2"}, out)
    assert not out.exists()
    revise(base, {"reason": "r", "affected_cases": ["X"], "revision": "v2"}, out)
    assert validate_bundle(out)["revision"] == "v2"


def test_import_requires_a_dag_member(tmp_path):
    bundle = _minimal_bundle(tmp_path / "b")
    (bundle / "dag.tsv").unlink()

    def drop(doc):
        doc["files"] = [f for f in doc["files"] if f["path"] != "dag.tsv"]
    _rewrite(bundle, drop)
    with pytest.raises(PaAsesError) as exc:
        import_bundle(bundle, tmp_path / "root", formal=False)
    assert "DAG_MISSING" in str(exc.value)


def test_import_refuses_a_false_content_digest(tmp_path):
    bundle = _minimal_bundle(tmp_path / "b")
    _rewrite(bundle, lambda doc: doc.__setitem__("content_digest", "0" * 64),
             fix_content=False)
    with pytest.raises(PaAsesError) as exc:
        import_bundle(bundle, tmp_path / "root", formal=False)
    assert "DIGEST_MISMATCH" in str(exc.value)


def test_reimport_is_a_noop_and_keeps_the_live_copy(tmp_path):
    bundle = _minimal_bundle(tmp_path / "b")
    root = tmp_path / "root"
    first = import_bundle(bundle, root, formal=False)
    live = root / "imports" / first["bundle_digest"][:16]
    assert live.is_dir()
    second = import_bundle(bundle, root, formal=False)
    assert second["bundle_digest"] == first["bundle_digest"]
    assert live.is_dir() and (root / second["dag_ref"]).is_file()


@pytest.mark.skipif(os.name != "nt", reason="case-insensitive filesystem only")
def test_case_insensitive_duplicate_members_are_refused(tmp_path):
    bundle = _minimal_bundle(tmp_path / "b")

    def dup(doc):
        entry = next(f for f in doc["files"] if f["path"].startswith("packs/"))
        doc["files"].append({"path": entry["path"].upper(), "role": entry["role"],
                             "sha256": entry["sha256"]})
    _rewrite(bundle, dup)
    with pytest.raises(PaAsesError) as exc:
        validate_bundle(bundle)
    assert "DUPLICATE_MEMBER" in str(exc.value)


def test_non_object_file_entry_is_a_named_refusal(tmp_path):
    bundle = _minimal_bundle(tmp_path / "b")
    _rewrite(bundle, lambda doc: doc.__setitem__("files", ["packs/01-intent-outcomes.md"]))
    with pytest.raises(PaAsesError) as exc:
        validate_bundle(bundle)
    assert "SCHEMA_UNSUPPORTED" in str(exc.value)


def _resign(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    body = {k: v for k, v in data.items() if k != "receipt_digest"}
    data["receipt_digest"] = sha256_bytes(canonical_json(body).encode("utf-8"))
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def test_oracle_must_cover_every_exact_id(tmp_path):
    subj = tmp_path / "subj"
    subj.mkdir()
    (subj / "f").write_text("x", encoding="utf-8")
    out = tmp_path / "out"
    with pytest.raises(PaAsesError) as exc:
        run_exact_set(exact_ids=["A", "B"],
                      runners={"A": lambda: {"ok": 1}, "B": lambda: {"ok": 1}},
                      oracle={"A": "x"}, subject_dir=subj, out_dir=out,
                      raw_dir=out / "raw", scope="s")
    assert exc.value.code == "ORACLE_INCOMPLETE"


def test_raw_filenames_must_not_collide(tmp_path):
    subj = tmp_path / "subj"
    subj.mkdir()
    (subj / "f").write_text("x", encoding="utf-8")
    out = tmp_path / "out"
    with pytest.raises(PaAsesError) as exc:
        run_exact_set(exact_ids=["A:B", "A_B"],
                      runners={"A:B": lambda: {"ok": 1}, "A_B": lambda: {"ok": 1}},
                      oracle={"A:B": "x", "A_B": "x"}, subject_dir=subj,
                      out_dir=out, raw_dir=out / "raw", scope="s")
    assert exc.value.code == "EXACT_SET_NAME_COLLISION"


def test_consume_rejects_a_failed_summary_even_with_green_cases(tmp_path):
    subj = tmp_path / "subj"
    subj.mkdir()
    (subj / "f").write_text("x", encoding="utf-8")
    oracle = {"A": "ok"}
    receipt = run_exact_set(exact_ids=["A"], runners={"A": lambda: {"ok": 1}},
                            oracle=oracle, subject_dir=subj, out_dir=tmp_path / "out",
                            raw_dir=tmp_path / "out" / "raw", scope="s")
    path = tmp_path / "out" / f"receipt-{receipt['run_id']}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["verdict"] = "FAIL"
    data["failures"] = ["A"]
    body = {k: v for k, v in data.items() if k != "receipt_digest"}
    data["receipt_digest"] = sha256_bytes(canonical_json(body).encode())
    path.write_text(json.dumps(data), encoding="utf-8")
    out = consume(path, expected_exact=["A"], expected_subject_digest=tree_digest(subj),
                  oracle=oracle)
    assert out["verdict"] == "REJECTED"
    assert "SUMMARY_NOT_PASS" in out["problems"]


def test_consume_refuses_a_foreign_generator(tmp_path):
    """A receipt shape must not choose its own strictness (R38)."""
    subj = tmp_path / "subj"
    subj.mkdir()
    (subj / "f").write_text("x", encoding="utf-8")
    oracle = {"A": "ok"}
    receipt = run_exact_set(exact_ids=["A"], runners={"A": lambda: {"ok": 1}},
                            oracle=oracle, subject_dir=subj, out_dir=tmp_path / "out",
                            raw_dir=tmp_path / "out" / "raw", scope="s")
    path = tmp_path / "out" / f"receipt-{receipt['run_id']}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["generator"] = "some.other.tool"
    body = {k: v for k, v in data.items() if k != "receipt_digest"}
    data["receipt_digest"] = sha256_bytes(canonical_json(body).encode())
    path.write_text(json.dumps(data), encoding="utf-8")
    out = consume(path, expected_exact=["A"], expected_subject_digest=tree_digest(subj),
                  oracle=oracle)
    assert "FOREIGN_GENERATOR" in out["problems"]
    admitted = consume(path, expected_exact=["A"], expected_subject_digest=tree_digest(subj),
                       oracle=oracle, allow_legacy=True)
    assert admitted["verdict"] == "ACCEPTED"


def test_legacy_generator_cannot_launder_a_failed_verdict(tmp_path):
    """``allow_legacy`` relaxes the generator name, never the verdict."""
    subj = tmp_path / "subj"
    subj.mkdir()
    (subj / "f").write_text("x", encoding="utf-8")
    oracle = {"A": "ok"}
    receipt = run_exact_set(exact_ids=["A"], runners={"A": lambda: {"ok": 1}},
                            oracle=oracle, subject_dir=subj, out_dir=tmp_path / "out",
                            raw_dir=tmp_path / "out" / "raw", scope="s")
    path = tmp_path / "out" / f"receipt-{receipt['run_id']}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["generator"] = "some.other.tool"
    data["verdict"] = "FAIL"
    data["failures"] = ["A"]
    body = {k: v for k, v in data.items() if k != "receipt_digest"}
    data["receipt_digest"] = sha256_bytes(canonical_json(body).encode())
    path.write_text(json.dumps(data), encoding="utf-8")
    out = consume(path, expected_exact=["A"], expected_subject_digest=tree_digest(subj),
                  oracle=oracle, allow_legacy=True)
    assert out["verdict"] == "REJECTED"
    assert "SUMMARY_NOT_PASS" in out["problems"]
    # An incomplete oracle cannot launder either: every case's expected echo is
    # re-read against the oracle, so a missing entry is a tamper.
    out = consume(path, expected_exact=["A"], expected_subject_digest=tree_digest(subj),
                  oracle={}, allow_legacy=True)
    assert "EXPECTED_TAMPER:A" in out["problems"]


def test_legacy_shape_without_generator_is_accepted_only_when_green(tmp_path):
    """The frozen pre-R38 shape omits ``generator``; it may pass, never a FAIL."""
    subj = tmp_path / "subj"
    subj.mkdir()
    (subj / "f").write_text("x", encoding="utf-8")
    oracle = {"A": "ok"}
    receipt = run_exact_set(exact_ids=["A"], runners={"A": lambda: {"ok": 1}},
                            oracle=oracle, subject_dir=subj, out_dir=tmp_path / "out",
                            raw_dir=tmp_path / "out" / "raw", scope="s")
    path = tmp_path / "out" / f"receipt-{receipt['run_id']}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data.pop("generator")
    body = {k: v for k, v in data.items() if k != "receipt_digest"}
    data["receipt_digest"] = sha256_bytes(canonical_json(body).encode())
    path.write_text(json.dumps(data), encoding="utf-8")
    assert consume(path, expected_exact=["A"], expected_subject_digest=tree_digest(subj),
                   oracle=oracle)["verdict"] == "ACCEPTED"
    data["verdict"] = "FAIL"
    body = {k: v for k, v in data.items() if k != "receipt_digest"}
    data["receipt_digest"] = sha256_bytes(canonical_json(body).encode())
    path.write_text(json.dumps(data), encoding="utf-8")
    assert consume(path, expected_exact=["A"], expected_subject_digest=tree_digest(subj),
                   oracle=oracle)["problems"] == ["SUMMARY_NOT_PASS"]


def test_consume_binds_each_case_to_the_receipt_header(tmp_path):
    subj = tmp_path / "subj"
    subj.mkdir()
    (subj / "f").write_text("x", encoding="utf-8")
    oracle = {"A": "ok"}
    receipt = run_exact_set(exact_ids=["A"], runners={"A": lambda: {"ok": 1}},
                            oracle=oracle, subject_dir=subj, out_dir=tmp_path / "out",
                            raw_dir=tmp_path / "out" / "raw", scope="s")
    path = tmp_path / "out" / f"receipt-{receipt['run_id']}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["cases"][0]["subject_digest"] = "0" * 64
    body = {k: v for k, v in data.items() if k != "receipt_digest"}
    data["receipt_digest"] = sha256_bytes(canonical_json(body).encode())
    path.write_text(json.dumps(data), encoding="utf-8")
    out = consume(path, expected_exact=["A"], expected_subject_digest=tree_digest(subj),
                  oracle=oracle)
    assert "CASE_SUBJECT_MISMATCH:A" in out["problems"]


def test_consume_rejects_a_cross_case_raw_swap(tmp_path):
    subj = tmp_path / "subj"
    subj.mkdir()
    (subj / "f").write_text("x", encoding="utf-8")
    oracle = {"A": "ok", "B": "ok"}
    receipt = run_exact_set(
        exact_ids=["A", "B"],
        runners={"A": lambda: {"ok": 1, "n": 1}, "B": lambda: {"ok": 1, "n": 2}},
        oracle=oracle, subject_dir=subj, out_dir=tmp_path / "out",
        raw_dir=tmp_path / "out" / "raw", scope="s")
    path = tmp_path / "out" / f"receipt-{receipt['run_id']}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    a, b = data["cases"]
    a["raw_ref"], b["raw_ref"] = b["raw_ref"], a["raw_ref"]
    a["raw_sha256"], b["raw_sha256"] = b["raw_sha256"], a["raw_sha256"]
    a["observed"], b["observed"] = b["observed"], a["observed"]
    body = {k: v for k, v in data.items() if k != "receipt_digest"}
    data["receipt_digest"] = sha256_bytes(canonical_json(body).encode())
    path.write_text(json.dumps(data), encoding="utf-8")
    out = consume(path, expected_exact=["A", "B"],
                  expected_subject_digest=tree_digest(subj), oracle=oracle)
    assert "RAW_CASE_MISMATCH:A" in out["problems"]


def test_consume_checks_run_and_attempt(tmp_path):
    subj = tmp_path / "subj"
    subj.mkdir()
    (subj / "f").write_text("x", encoding="utf-8")
    oracle = {"A": "ok"}
    receipt = run_exact_set(exact_ids=["A"], runners={"A": lambda: {"ok": 1}},
                            oracle=oracle, subject_dir=subj, out_dir=tmp_path / "out",
                            raw_dir=tmp_path / "out" / "raw", scope="s")
    path = tmp_path / "out" / f"receipt-{receipt['run_id']}.json"
    out = consume(path, expected_exact=["A"], expected_subject_digest=tree_digest(subj),
                  oracle=oracle, expected_run_id="other")
    assert "RUN_MISMATCH" in out["problems"]
    out = consume(path, expected_exact=["A"], expected_subject_digest=tree_digest(subj),
                  oracle=oracle, expected_attempt=2)
    assert "ATTEMPT_MISMATCH" in out["problems"]


def test_subject_must_exist_and_be_non_empty(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    for subject in (tmp_path / "missing", empty):
        with pytest.raises(PaAsesError) as exc:
            run_exact_set(exact_ids=["A"], runners={"A": lambda: {"ok": 1}},
                          oracle={"A": "x"}, subject_dir=subject,
                          out_dir=tmp_path / "out", raw_dir=tmp_path / "out" / "raw",
                          scope="s")
        assert exc.value.code == "SUBJECT_MISSING_OR_EMPTY"
