import copy
import csv
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

import pytest

from aes.r21 import convergence as C

WS = C.workspace_root()
AES = WS / "AES"
ART = C.r21_artifacts_root()
RUN = C.r21_run_root()


def _rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _skeleton(tmp_path: Path) -> Path:
    skel = tmp_path / "skel"
    if not skel.exists():
        C.build_validation_skeleton(WS, skel)
    return skel


def _mutated_validate(tmp_path: Path, name: str, mutate):
    skel = _skeleton(tmp_path)
    case = tmp_path / f"mut-{name}"
    shutil.copytree(skel, case)
    mutate(case / "AES")
    return C.run_r21_validator(case / "AES")


def _current_fixture(tmp_path: Path):
    root = tmp_path / "repo"
    (root / "releases" / "r21").mkdir(parents=True)
    (root / "runs").mkdir(parents=True)
    release = root / "releases" / "r21" / "release.json"
    release.write_text('{"revision":"2026.12.27-r21"}\n', encoding="utf-8")
    run = root / "runs" / "latest.json"
    run.write_text('{"run":"r21-final"}\n', encoding="utf-8")
    root.joinpath("GOAL.md").write_text("# GOAL active\n", encoding="utf-8")
    root.joinpath("PLAN.md").write_text("# PLAN active\n", encoding="utf-8")
    root.joinpath("TASKS.md").write_text("# TASKS active\n", encoding="utf-8")
    refs = [
        {"kind": "release", "target": "AMBP/r21",
         "path": "releases/r21/release.json", "sha256": _sha(release)},
        {"kind": "run", "target": "run:r21-final",
         "path": "runs/latest.json", "sha256": _sha(run)},
    ]
    return root, refs


def test_wp_wp_00a(tmp_path):
    root, refs = _current_fixture(tmp_path)
    active = {name: (root / name).read_bytes() for name in ("GOAL.md", "PLAN.md", "TASKS.md")}
    bad_ref = {"kind": "source", "target": "bad", "path": "missing.json", "sha256": "0" * 64}
    gen = C.generate_current(root, refs + [bad_ref], out_dir=root,
                             revision="2026.12.27-r21", generated_at="2026-12-27T00:00:00Z")
    assert C.verify_sealed_receipt(gen)
    assert gen["ok"] is True
    assert len(gen["verified_refs"]) == 2
    assert len(gen["rejected_refs"]) == 1
    assert gen["rejected_refs"][0]["reason"]
    # active root files byte-identical before/after pointer addition
    for name, data in active.items():
        assert (root / name).read_bytes() == data
    current = json.loads((root / "CURRENT.json").read_text(encoding="utf-8"))
    assert len(current["refs"]) == 2
    assert all(r["path"] != "missing.json" for r in current["refs"])
    assert (root / "CURRENT.md").is_file()
    # generated CURRENT resolves to exact release in <=1 hop
    res = C.resolve_current(root)
    assert res["ok"] is True and res["hop_count"] == 1 and res["resolved"] is True
    assert res["release"]["target"] == "AMBP/r21"
    assert res["release"]["sha256"] == _sha(root / "releases/r21/release.json")
    # manual edit rejected
    doc = json.loads((root / "CURRENT.json").read_text(encoding="utf-8"))
    manual = copy.deepcopy(doc)
    manual["revision"] = "edited-by-hand"
    (root / "CURRENT.json").write_text(json.dumps(manual), encoding="utf-8")
    bad = C.verify_current(root, root / "CURRENT.json")
    assert bad["ok"] is False and "CURRENT_POINTER_DIGEST_INVALID" in bad["errors"]
    assert C.resolve_current(root)["ok"] is False
    # stale pointer count detects stale pointer; regenerate refuses to overwrite manual
    assert C.count_stale_pointers(root)["stale_pointer_count"] == 1
    with pytest.raises(C.ConvergenceError) as exc:
        C.generate_current(root, refs, out_dir=root, revision="2026.12.27-r21",
                           generated_at="2026-12-27T00:00:00Z")
    assert exc.value.code == "EXISTING_POINTER_NOT_GENERATED"
    # restore generated pointer and measure timing
    (root / "CURRENT.json").unlink()
    C.generate_current(root, refs, out_dir=root, revision="2026.12.27-r21",
                       generated_at="2026-12-27T00:00:00Z")
    measured = C.measure_current_truth(root)
    assert measured["ok"] is True
    assert isinstance(measured["time_to_current_truth_s"], float)
    assert measured["time_to_current_truth_status"] == "MEASURED"
    assert C.count_stale_pointers(root)["stale_pointer_count"] == 0
    # unverified release ref fails closed (no pointer written)
    root2, refs2 = _current_fixture(tmp_path / "second")
    refs2[0]["sha256"] = "0" * 64
    with pytest.raises(C.ConvergenceError) as exc:
        C.generate_current(root2, refs2, out_dir=root2)
    assert exc.value.code == "NO_VERIFIED_RELEASE_REF"
    assert not (root2 / "CURRENT.json").exists()
    # archive dry-run requires lock=0 and zero unresolved references
    (root / "old_control.md").write_text("old control file\n", encoding="utf-8")
    (root / "PLAN.md").write_text("# PLAN active\nsee old_control.md\n", encoding="utf-8")
    dry_ref = C.archive_cutover_dry_run(root, ["old_control.md"], active_writers=0)
    assert dry_ref["ok"] is False
    assert dry_ref["unresolved_references"] >= 1
    assert "UNRESOLVED_REFERENCES" in dry_ref["reasons"]
    assert dry_ref["movable"] == []
    dry_lock = C.archive_cutover_dry_run(root, ["old_control.md"], active_writers=1)
    assert dry_lock["ok"] is False and "ACTIVE_WRITERS_NOT_ZERO" in dry_lock["reasons"]
    (root / "PLAN.md").write_text("# PLAN active\n", encoding="utf-8")
    dry_ok = C.archive_cutover_dry_run(root, ["old_control.md"], active_writers=0)
    assert dry_ok["ok"] is True and dry_ok["status"] == "DRY_RUN_READY"
    assert dry_ok["unresolved_references"] == 0 and dry_ok["active_writers"] == 0
    assert dry_ok["movable"] == ["old_control.md"]
    assert (root / "old_control.md").is_file()  # dry-run moves nothing
    with pytest.raises(C.ConvergenceError):
        C.archive_cutover(root, ["old_control.md"], "archive", active_writers=1)


def test_ac_aes_316():
    status = "AMBP_R21_ADMITTED_PRIMARY_EXECUTABLE_CONSTRUCTION_LOCAL_TEST_ENV_ONLY"
    readme = (ART / "README.md").read_text(encoding="utf-8")
    entry = (ART / "IMPLEMENTATION-ENTRY.md").read_text(encoding="utf-8")
    owner_auth = (ART / "OWNER-AUTHORIZATION-2026-12-27.md").read_text(encoding="utf-8")
    master = (ART / "MASTER-BLUEPRINT.md").read_text(encoding="utf-8")
    closure = C.read_json(ART / "evidence" / "R21-CLOSURE-RECEIPT.json")
    assert status in readme and status in entry
    assert closure["status"] == status
    assert closure["claim_ceiling"] == "TEST_ENV_ONLY"
    assert closure["host_authenticity_verified"] is False
    assert "主用" in owner_auth and ("可施工" in owner_auth or "可執行施工" in owner_auth)
    assert "TEST_ENV_ONLY" in owner_auth and "host_authenticity_verified=false" in owner_auth
    assert "主用" in master
    cr_rows = _rows(ART / "governance" / "CR-REGISTER.tsv")
    assert len(cr_rows) == 43
    assert all(r["status"] == "ADMITTED_FOR_CONSTRUCTION" for r in cr_rows)
    assert all(r["implementation_status"] == "NOT_STARTED" for r in cr_rows)
    # status docs carry the claim boundary
    assert "TEST_ENV_ONLY" in readme
    assert "host_authenticity_verified=false" in readme


def test_ac_aes_317():
    cr_rows = _rows(ART / "governance" / "CR-REGISTER.tsv")
    assert len(cr_rows) == 43
    for r in cr_rows:
        assert r["owner_decision_required"].strip().lower() == "false", r["cr_id"]
        assert r["ai_decision_authority"].strip(), r["cr_id"]
    decisions = C.read_json(ART / "governance" / "R21-DECISION-RECORDS.json")
    assert decisions["pending_owner_decisions"] == []
    assert decisions["owner_decision_required_count"] == 0
    admission = C.read_json(ART / "evidence" / "R21-POLICY-ADMISSION.json")
    assert admission["owner_decision_required"] is False
    assert admission["pending_owner_decisions"] == []
    wp_rows = _rows(ART / "governance" / "WP-COVERAGE.tsv")
    assert all(r["owner_decision_required"].strip().lower() == "false" for r in wp_rows)
    assert "PENDING_OWNER" not in json.dumps(decisions)


def test_ac_aes_318(tmp_path):
    # sealed negative harness records the same destructive test classes
    neg = C.read_json(ART / "R21-NEGATIVE-TESTS.json")
    by_mut = {r["mutation"]: r for r in neg["results"]}
    for name in ("cr_owner_decision", "authority_pending_owner",
                 "policy_owner_count_two", "runtime_version_bumped"):
        assert by_mut[name]["rejected"] is True

    def make_cr_pending(aes: Path):
        p = aes / "evidence/r21/AMBP/r21/governance/CR-REGISTER.tsv"
        rows = _rows(p)
        fields = list(rows[0].keys())
        rows[0]["owner_decision_required"] = "true"
        with p.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, delimiter="\t", lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    def remove_auth(aes: Path):
        (aes / "evidence/r21/AMBP/r21/OWNER-AUTHORIZATION-2026-12-27.md").unlink()

    def bump_runtime(aes: Path):
        p = aes / "src/aes/__init__.py"
        t = p.read_text(encoding="utf-8")
        p.write_text(t.replace('__version__ = "1.1.2"', '__version__ = "1.2.0"'),
                     encoding="utf-8", newline="\n")

    r1 = _mutated_validate(tmp_path, "cr-pending", make_cr_pending)
    assert r1["ok"] is False
    assert any("R21_CR_STATUS_OR_DECISION_INVALID" in e for e in r1["errors"])
    r2 = _mutated_validate(tmp_path, "no-auth", remove_auth)
    assert r2["ok"] is False
    assert any("R21_REQUIRED_MISSING" in e for e in r2["errors"])
    r3 = _mutated_validate(tmp_path, "runtime-bump", bump_runtime)
    assert r3["ok"] is False
    assert any("R21_RUNTIME_VERSION_OR_AMBP_REVISION_BUMPED" in e for e in r3["errors"])


def test_ac_aes_319():
    sm = C.read_json(ART / "evidence" / "R21-SOURCE-MANIFEST.json")
    assert sm["count"] == len(sm["sources"]) == 31
    refs = []
    for row in sm["sources"]:
        rel = row["path"]
        assert rel.startswith("evidence/r21/AMBP/r21/")
        target = AES / rel
        assert target.is_file(), rel
        assert target.stat().st_size == row["bytes"], rel
        assert _sha(target) == row["sha256"], rel
        refs.append(row["original_ref"])
    blob = "\n".join(refs)
    # both session HANDOFFs, main reports, RCA/policy pack and integration files
    assert refs.count("research/aes-owner-policy-pack-2026-12-26/HANDOFF.md") == 1
    assert refs.count("research/aes-convergence-link-optimization-2026-12-26/HANDOFF.md") == 1
    assert len([r for r in refs if r.endswith("research-report.md")]) >= 2
    assert "deliverables/RCA.md" in blob
    assert "policy_pack.v0.2.draft.json" in blob
    assert "policy_pack.schema.json" in blob
    assert "INTEGRATION_MAP.md" in blob
    assert "ARCHITECTURE_CONTRACT.md" in blob


def test_ac_aes_320():
    sources = C.read_json(ART / "sources.json")
    wp_rows = _rows(ART / "governance" / "WP-COVERAGE.tsv")
    cr_rows = _rows(ART / "governance" / "CR-REGISTER.tsv")
    dag_rows = _rows(ART / "dag.tsv")
    assert len(wp_rows) == 43 and len(cr_rows) == 43
    wps = [r["source_wp"] for r in wp_rows]
    assert len(set(wps)) == 43
    assert {r["source_wp"] for r in cr_rows} == set(wps)
    assert len({r["task_id"] for r in wp_rows}) == 43
    dag_by = {r["task_id"]: r for r in dag_rows}
    convergence_backlog = C.read_json(
        WS / "research" / "aes-convergence-link-optimization-2026-12-26" / "deliverables" / "UPGRADE_BACKLOG.json")
    policy_backlog = C.read_json(
        WS / "deliverables" / "aes-owner-policy-pack-2026-12-26" / "UPGRADE_BACKLOG.json")
    conv_ids = {w["id"] for w in convergence_backlog["work_packages"]}
    pol_ids = {w["id"] for w in policy_backlog["work_packages"]}
    for r in wp_rows:
        assert r["task_id"] in dag_by
        assert r["cr_id"] in {c["cr_id"] for c in cr_rows}
        src_ref = r["source_ref"].split("#", 1)[0]
        assert (WS / src_ref).is_file(), src_ref
        wp = r["source_wp"]
        if wp in conv_ids or wp in pol_ids:
            continue
        raise AssertionError(f"unmapped WP {wp}")
    # 24 new requirements have sources + source_refs
    reqs = {r["id"]: r for r in sources["requirements"]}
    trace = {t["requirement"]: t for t in sources["requirement_traceability"]}
    new_ids = [f"REQ-AES-{i}" for i in range(160, 184)]
    assert len(new_ids) == 24
    for rid in new_ids:
        assert rid in reqs
        assert reqs[rid]["text"].strip()
        tr = trace.get(rid)
        assert tr is not None, rid
        assert [x for x in str(tr.get("source_refs") or "").split(";") if x.strip()], rid
        assert [x for x in str(tr.get("tasks") or "").split(",") if x.strip()], rid
        assert [x for x in str(tr.get("acceptance_cases") or "").split(",") if x.strip()], rid


def test_ac_aes_321(tmp_path):
    neg = C.read_json(ART / "R21-NEGATIVE-TESTS.json")
    by_mut = {r["mutation"]: r for r in neg["results"]}
    for name in ("source_manifest_sha", "source_manifest_original_ref",
                 "source_manifest_count"):
        assert by_mut[name]["rejected"] is True
    # live mutation on temp skeleton: tamper one source row hash
    def tamper_source(aes: Path):
        p = aes / "evidence/r21/AMBP/r21/evidence/R21-SOURCE-MANIFEST.json"
        doc = json.loads(p.read_text(encoding="utf-8"))
        doc["sources"][0]["sha256"] = "0" * 64
        p.write_text(json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                     encoding="utf-8", newline="\n")

    r = _mutated_validate(tmp_path, "source-sha", tamper_source)
    assert r["ok"] is False
    assert any("R21_SOURCE_MANIFEST_ROW_INVALID" in e for e in r["errors"])


def test_ac_aes_331(tmp_path):
    # G0 implementation list, ownership, deps, rollback + receipt schemas exist
    wp_rows = {r["source_wp"]: r for r in _rows(ART / "governance" / "WP-COVERAGE.tsv")}
    dag_by = {r["task_id"]: r for r in _rows(ART / "dag.tsv")}
    for wp in ("WP-00A", "WP-00B", "WP-00C", "WP-00D"):
        row = wp_rows[wp]
        assert row["owner_repo"] and row["primary_requirement"]
        assert row["status"] == "ADMITTED_FOR_CONSTRUCTION"
        task = dag_by[row["task_id"]]
        assert task["write_scope"] and task["rollback"] and task["expected"] and task["acceptance"]
    assert (ART / "evidence" / "R21-SOURCE-MANIFEST.json").is_file()
    scope = C.read_json(ART / "full_scope" / "scope.json")
    assert scope["source_manifest_ref"] == "evidence/r21/AMBP/r21/sources.json"
    # CURRENT generator only outputs verified refs; root move lock-protected
    root, refs = _current_fixture(tmp_path)
    bad_ref = {"kind": "source", "path": "missing.json", "target": "missing"}
    gen = C.generate_current(root, [refs[0], bad_ref], out_dir=root,
                             revision="2026.12.27-r21", generated_at="2026-12-27T00:00:00Z")
    assert len(gen["verified_refs"]) == 1 and len(gen["rejected_refs"]) == 1
    current = json.loads((root / "CURRENT.json").read_text(encoding="utf-8"))
    assert len(current["refs"]) == 1 and current["refs"][0]["kind"] == "release"
    (root / "old.md").write_text("old\n", encoding="utf-8")
    assert C.archive_cutover_dry_run(root, ["old.md"], active_writers=1)["ok"] is False
    assert C.archive_cutover_dry_run(root, ["old.md"], active_writers=0)["ok"] is True


def test_ac_aes_332(tmp_path):
    # CI collection log lists both tests/ and v1/tests with pinned counts
    pin = C.pin_pytest_collection(AES)
    assert pin["ok"] is True, pin["errors"]
    assert pin["tests"] >= 300 and pin["v1/tests"] >= 257 and pin["total"] >= 557
    log = C.render_collect_log(pin)
    assert "tests/" in log and "v1/tests/" in log
    assert C.verify_collect_log(log) == []
    # release gate negative: mutated subject without fresh FSAR -> DENY
    digest = "a" * 64
    ok_args = dict(
        subject_digest=digest,
        full_scope={"ok": True, "subject_digest": digest, "round": "r21"},
        fsar={"verdict": "ACCEPT", "blocking": 0, "subject_digest": digest, "round": "r21"},
        anchor={"ok": True, "subject_digest": digest},
        manifest={"ok": True, "subject_digest": digest},
    )
    assert C.evaluate_release_authority(**ok_args)["decision"] == "ALLOW"
    mutated = dict(ok_args)
    mutated["subject_digest"] = "b" * 64
    neg = C.evaluate_release_authority(**mutated)
    assert neg["decision"] == "DENY"
    assert "SUBJECT_MUTATED_WITHOUT_FRESH_FSAR" in neg["reasons"]
    missing_fsar = dict(ok_args, fsar=None)
    assert C.evaluate_release_authority(**missing_fsar)["decision"] == "DENY"
    # read-only negative wrapper leaves pre/post r20 tree/sources hash unchanged
    mini = tmp_path / "mini"
    (mini / "AMBP" / "r20" / "validation").mkdir(parents=True)
    (mini / "AMBP" / "r20" / "evidence").mkdir(parents=True)
    (mini / "AMBP" / "r20" / "validation" / "validate_r20.py").write_text("ok\n", encoding="utf-8")
    (mini / "AMBP" / "r20" / "evidence" / "R20-NEGATIVE-TESTS.json").write_text("{}\n", encoding="utf-8")
    tree_before = C.tree_digest(mini / "AMBP" / "r20")
    real_tree_before = C.tree_digest(AES / "AMBP" / "r20")
    real_sources_before = _sha(AES / "AMBP" / "r20" / "sources.json")
    rec = C.run_readonly_negative_validator(
        mini, sealed_tree_rel="AMBP/r20", validator_rel="AMBP/r20/validation/validate_r20.py",
        out_path=tmp_path / "wrapper.json",
        runner=lambda root: {"mutants": 1, "all_rejected": True, "temp_path": "C:/Temp/x"},
        pass_probe=lambda: True)
    assert rec["ok"] is True
    assert rec["sealed_tree_hash_before"] == rec["sealed_tree_hash_after"] == tree_before
    assert C.tree_digest(AES / "AMBP" / "r20") == real_tree_before
    assert _sha(AES / "AMBP" / "r20" / "sources.json") == real_sources_before


def test_ac_aes_333(tmp_path):
    # convergence receipt returns null/NOT_MEASURED for missing values
    receipt = C.build_convergence_receipt({"tier": "FULL", "source_hashes": {}})
    assert receipt["oracle_selected"] is None and receipt["cache_hit"] is None
    assert receipt["telemetry_status"]["oracle_selected"] == "NOT_MEASURED"
    assert all(v is None for v in receipt["metrics"].values())
    # hygiene dry-run: 0 removed tracked/history/sole-copy paths
    root = tmp_path / "hyg"
    (root / "sub").mkdir(parents=True)
    (root / "tracked.txt").write_text("tracked\n", encoding="utf-8")
    (root / "sub" / "history.json").write_text("{}\n", encoding="utf-8")
    (root / "sub" / "sole.bin").write_bytes(b"sole")
    dry = C.hygiene_dry_run(
        root, tracked_paths=["tracked.txt"], history_paths=["sub/history.json"],
        unique_copy_paths=["sub/sole.bin"])
    assert dry["dry_run"] is True
    assert dry["removable"] == []
    assert dry["tracked_removed"] == 0 and dry["history_removed"] == 0
    assert dry["unique_copy_removed"] == 0 and dry["removed"] == []
    # G0 baseline registration: unmeasured stays null/PENDING_G0, fabrication rejected
    base = C.register_g0_convergence_baseline({})
    assert base["status"] == "REGISTERED_PARTIAL_PENDING_G0"
    assert set(base["pending_g0_fields"]) == set(C.G0_BASELINE_FIELDS)
    assert all(v is None for v in base["baseline"].values())
    assert C.verify_g0_convergence_baseline(base) == []
    with pytest.raises(C.ConvergenceError) as exc:
        C.register_g0_convergence_baseline({"re_seal_wall_seconds": 600})
    assert exc.value.code == "G0_BASELINE_FABRICATED"
    with pytest.raises(C.ConvergenceError):
        C.register_g0_convergence_baseline({"re_seal_wall_seconds": "bad"},
                                           source_hashes={"re_seal_wall_seconds": "a" * 64})
    measured = C.register_g0_convergence_baseline(
        {"re_seal_wall_seconds": 600, "zero_change_reseal_count": 2,
         "fsar_blocking_capture_rate": 0.9, "blocking_rounds_series": [3, 2, 1]},
        source_hashes={f: "b" * 64 for f in C.G0_BASELINE_FIELDS})
    assert measured["status"] == "REGISTERED_COMPLETE"
    assert measured["pending_g0_fields"] == []
    assert C.verify_g0_convergence_baseline(measured) == []
    tampered = dict(measured)
    tampered["baseline"] = dict(measured["baseline"], zero_change_reseal_count=0)
    assert "BASELINE_DIGEST_INVALID" in C.verify_g0_convergence_baseline(tampered)


def test_ac_aes_373():
    wp_rows = _rows(ART / "governance" / "WP-COVERAGE.tsv")
    cr_rows = _rows(ART / "governance" / "CR-REGISTER.tsv")
    dag_rows = _rows(ART / "dag.tsv")
    assert len(wp_rows) == 43
    for r in wp_rows:
        assert r["owner_repo"].strip()
        assert r["owner_decision_required"].strip().lower() == "false"
    for r in cr_rows:
        assert r["owner_repo"].strip() and r["owner"].strip()
    closure = C.read_json(ART / "evidence" / "R21-CLOSURE-RECEIPT.json")
    assert closure["canonical_writer"] == "Main"
    assert closure["owner_count"] == 1
    wp_task_ids = {r["task_id"] for r in wp_rows}
    assert len(wp_task_ids) == 43
    for r in dag_rows:
        if r["task_id"] in wp_task_ids or r["task_id"] in {f"T{i}" for i in range(282, 289)}:
            assert r["owner_repo"].strip() and r["owner"].strip()
            assert r["write_scope"].strip()
    # parallel lanes with overlapping write_scope are rejected (r21 WP set has none)
    r21_rows = [r for r in dag_rows if int(r["task_id"][1:]) >= 239]
    assert C.find_parallel_write_scope_overlaps(r21_rows) == []


def test_ac_aes_374():
    closure = C.read_json(ART / "evidence" / "R21-CLOSURE-RECEIPT.json")
    assert closure["new_runtimes"] == 0
    assert closure["new_schedulers"] == 0
    assert closure["new_daemons"] == 0
    assert closure["new_registries"] == 0
    assert closure["owner_count"] == 1
    assert closure["canonical_writer"] == "Main"
    # our r21 modules do not create schedulers/daemons/runtimes
    r21_src = AES / "src" / "aes" / "r21"
    banned = ("threading", "multiprocessing", "asyncio", "sched", "apscheduler")
    for p in sorted(r21_src.glob("*.py")):
        if p.name.startswith("policy_"):
            continue
        if p.name == "__init__.py":
            continue
        text = p.read_text(encoding="utf-8")
        for mod in banned:
            assert f"import {mod}" not in text, (p.name, mod)
            assert f"from {mod}" not in text, (p.name, mod)


def test_ac_aes_375():
    dag_rows = [r for r in _rows(ART / "dag.tsv") if int(r["task_id"][1:]) >= 239]
    closure = C.read_json(ART / "evidence" / "R21-CLOSURE-RECEIPT.json")
    good = {k: closure[k] for k in ("owner_count", "canonical_writer",
                                    "new_runtimes", "new_schedulers",
                                    "new_daemons", "new_registries")}
    assert C.validate_architecture_claims(good, dag_rows) == []
    # second canonical writer rejected
    second = dict(good, canonical_writer="OtherWriter")
    assert "SECOND_CANONICAL_WRITER" in C.validate_architecture_claims(second, dag_rows)
    # fourth runtime claim rejected
    runtime = dict(good, new_runtimes=1)
    assert any("FORBIDDEN_NEW_INFRASTRUCTURE:new_runtimes" in e
               for e in C.validate_architecture_claims(runtime, dag_rows))
    # overlapping parallel write scope rejected
    rows = [dict(r) for r in dag_rows]
    t245 = next(r for r in rows if r["task_id"] == "T245")
    t250 = next(r for r in rows if r["task_id"] == "T250")
    t250["write_scope"] = t245["write_scope"]
    overlaps = C.find_parallel_write_scope_overlaps(rows)
    assert any({o["task_a"], o["task_b"]} == {"T245", "T250"} for o in overlaps)
    errs = C.validate_architecture_claims(good, rows)
    assert any("PARALLEL_WRITE_SCOPE_OVERLAP" in e for e in errs)


def test_ac_aes_376():
    entry = (ART / "IMPLEMENTATION-ENTRY.md").read_text(encoding="utf-8")
    master = (ART / "MASTER-BLUEPRINT.md").read_text(encoding="utf-8")
    contract = C.read_json(ART / "full_scope" / "FULL-IMPLEMENTATION-CONTRACT.json")
    dag_rows = _rows(ART / "dag.tsv")
    dag_by = {r["task_id"]: r for r in dag_rows}
    # all 43 WP tasks mapped in runbook and DAG
    for i in range(239, 282):
        assert f"T{i}" in entry
        row = dag_by[f"T{i}"]
        for key in ("write_scope", "expected", "acceptance", "rollback"):
            assert str(row[key]).strip(), (i, key)
    for gate in ("T282", "T283", "T284", "T285", "T286", "T287", "T288"):
        assert gate in entry
    assert "Gate" in entry or "gate" in entry
    assert "resume" in entry and "rollback" in entry
    assert "Native" in master and "stop" in master.lower()
    dag_text = "\n".join(str(v) for row in dag_rows for v in row.values())
    assert "Native Goal" in dag_text and "Native Plan" in dag_text
    assert contract["full_quantity_required"] is True
    assert contract["scope_reduction_allowed"] is False
    assert contract["partial_acceptance_allowed"] is False
    assert contract["final_task_id"] == "T288"


def test_ac_aes_377(tmp_path):
    from aes.round_guard import GuardError, RoundGuard
    from aes.orchestration import canonical_digest

    def act_receipt(mission, plan="a" * 64, mode="M1"):
        computed = "act-" + canonical_digest({
            "mission": mission, "mode": mode, "goal": None, "plan": plan,
            "host": None, "lanes": "c" * 64, "ckrs": None})[:16]
        return {
            "schema_version": 1, "kind": "AES_ACTIVATION_RECEIPT", "ok": True,
            "status": "LOCAL_TEST_ENV_ONLY", "activation_id": computed,
            "mission_id": mission, "mode": mode, "profile": "aes-joint",
            "goal_digest": None, "plan_digest": plan, "lane_matrix_digest": "c" * 64,
            "host_capability_digest": None, "ckrs_binding_digest": None,
            "host_authenticity_verified": False, "created_at": "2026-12-19T00:00:00Z",
        }

    db = tmp_path / "state.db"
    g = RoundGuard(db)
    deadline = time.time() + 600
    g.init("m1", "bind-A", deadline, max_rounds=3, goal_key="1" * 64)
    g.register_activation("m1", act_receipt("m1"))
    assert g.begin("m1", "bind-A")["round"] == 1
    assert g.finish("m1", "bind-A", 1, "cand-1", "FAILED")["state"] == "READY"
    assert g.effect_begin("eff-1", "m1", "a1")["state"] == "IN_FLIGHT"
    g.effect_unknown("eff-1", "a1", reason="timeout", mission_id="m1")
    # resume must not reset rounds, active effect, budget or family count
    g2 = RoundGuard(db)
    g2.init("m1", "bind-A", deadline, max_rounds=3, goal_key="1" * 64)
    status = g2.status("m1")
    assert status["mission"]["rounds_used"] == 1
    assert g2.effect_status("eff-1", "m1")["state"] == "UNKNOWN"
    with pytest.raises(GuardError) as exc:
        g2.effect_begin("eff-1", "m1", "a2")
    assert exc.value.code == "UNKNOWN_BLOCKS_RECONCILE"
    assert g2.begin("m1", "bind-A")["round"] == 2
    # persisted budget/family counters survive resume
    budget = C.PersistedCounter(tmp_path / "ledger.json", "budget")
    budget.increment("spent_tool_calls", 4)
    budget2 = C.PersistedCounter(tmp_path / "ledger.json", "budget")
    assert budget2.get("spent_tool_calls") == 4
    fam = C.PersistedCounter(tmp_path / "ledger.json", "family")
    fam.increment("FAM-1", 1)
    assert C.PersistedCounter(tmp_path / "ledger.json", "family").get("FAM-1") == 1
    # only four exception classes interrupt Owner; timeout/missing evidence auto HOLD
    for code in ("INTENT_CONFLICT", "IRREVERSIBLE_ACTION", "BUDGET_OVERRUN",
                 "POLICY_NOT_COVERED"):
        assert C.owner_interaction_required(code) is True
    for code in ("ROUTINE_FAILURE", "STYLE_FIX", "CACHE_MISS", "PLAN_STEP"):
        assert C.owner_interaction_required(code) is False
    assert C.auto_hold_decision(deadline_passed=True)["decision"] == "HOLD"
    assert C.auto_hold_decision(evidence_missing=True)["decision"] == "HOLD"
    assert C.auto_hold_decision(unknown_effect=True)["decision"] == "HOLD"
    assert C.auto_hold_decision()["decision"] == "READY"


def test_ac_aes_378():
    import re
    claim_keys = ("host_authenticity_verified", "production_release",
                  "formal_qualification", "J5")
    scanned = 0

    def walk_json(obj, path):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k in claim_keys and v is True:
                    raise AssertionError(f"overclaim {k}=true in {path}")
                walk_json(v, f"{path}.{k}")
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                walk_json(v, f"{path}[{i}]")

    for p in sorted(ART.rglob("*")):
        if not p.is_file() or "evidence/sources" in p.as_posix():
            continue
        if p.suffix.lower() == ".json":
            walk_json(json.loads(p.read_text(encoding="utf-8-sig")), p.name)
            scanned += 1
    # docs/status text must not affirm overclaims (negative clauses are fine)
    for name in ("README.md", "MASTER-BLUEPRINT.md", "IMPLEMENTATION-ENTRY.md",
                 "CLOSEOUT.md", "HANDOFF.md", "evidence/R21-AUDIT-REPORT.md"):
        p = ART / name
        if p.is_file():
            text = p.read_text(encoding="utf-8", errors="ignore")
            for m in re.finditer(r"(host_authenticity_verified|production_release|"
                                 r"formal_qualification)\s*[=:]\s*true", text, re.I):
                ctx = text[max(0, m.start() - 30):m.end() + 10]
                assert any(tok in ctx.lower() for tok in ("no ", "not ", "never", "不得", "不")), ctx
            scanned += 1
    assert scanned > 30
    closure = C.read_json(ART / "evidence" / "R21-CLOSURE-RECEIPT.json")
    assert closure["host_authenticity_verified"] is False
    assert closure["claim_ceiling"] == "TEST_ENV_ONLY"
    assert closure["runtime_version_bumped"] is False
    self_check = C.read_json(ART / "R21-SELF-CHECK.json")
    assert self_check["host_authenticity_verified"] is False
    assert self_check["runtime_version_bumped"] is False
    # optional todos are listed and non-blocking
    gap = C.read_json(ART / "evidence" / "R21-GAP-REGISTER.json")
    assert gap["blocking_for_ambp"] == []
    assert any("optional" in json.dumps(g, ensure_ascii=False).lower()
               for g in gap["downstream_implementation_gaps"])
    master = (ART / "MASTER-BLUEPRINT.md").read_text(encoding="utf-8")
    assert "non-blocking" in master and "overclaimed" in master
    # all 43 WPs remain NOT_STARTED (no product implementation overclaim)
    wp_rows = _rows(ART / "governance" / "WP-COVERAGE.tsv")
    assert all(r["implementation_status"] == "NOT_STARTED" for r in wp_rows)
    assert closure["all_wps_admitted_not_started"] is True


def test_ac_aes_379():
    if str(WS / "AES-PA-ASES" / "src") not in sys.path:
        sys.path.insert(0, str(WS / "AES-PA-ASES" / "src"))
    from aes import intent_binding_v1
    from pa_ases import compiler_v1
    ev = ART / "evidence"
    ledger = C.read_json(ev / "INTENT-LEDGER.json")
    pins = C.read_json(ev / "TRUSTED-PINS.json")
    val = intent_binding_v1.validate_intent_ledger(
        ledger, trusted_pins=pins, evidence_root=ev)
    assert val["ok"] is True
    assert val["anchor_count"] >= 1 and val["atom_count"] >= 1
    assert val["projection_count"] >= 1
    bundle = compiler_v1.validate_bundle_v1(ART / "bundle")
    assert bundle["ok"] is True
    assert bundle["intent_binding"]["pack01_pack02_bound"] is True
    assert bundle["intent_binding"]["ledger_digest"] == ledger["ledger_digest"]
    scope = C.read_json(ART / "full_scope" / "scope.json")
    bdoc = C.read_json(ART / "bundle" / "bundle.json")
    closure = C.read_json(ev / "R21-CLOSURE-RECEIPT.json")
    for doc in (bdoc, scope, closure):
        assert doc["intent_ledger_digest"] == ledger["ledger_digest"]
    assert val["ledger_digest"] == ledger["ledger_digest"]


def test_ac_aes_380():
    ev = ART / "evidence"
    ledger = C.read_json(ev / "INTENT-LEDGER.json")
    scope = C.read_json(ART / "full_scope" / "scope.json")
    atoms = [a for a in ledger["atoms"] if a.get("status") == "ACTIVE"]
    active_ids = sorted(a["atom_id"] for a in atoms)
    quote = atoms[0]["quote"]
    proj = next(p for p in ledger["projections"] if p["projection_id"] == scope["intent_projection_id"])
    assert proj["disposition"] == "PRESERVED"
    assert proj["text"] == quote
    assert scope["intent_active_atoms"] == active_ids
    assert scope["intent_projection_text"] == proj["text"]
    assert scope["intent_projection_id"] == proj["projection_id"]
    # PACK01 and PACK02 contain active atom quote + projection text
    for rel in ("packs/01-intent-outcomes.md", "packs/02-domain-requirements.md"):
        text = (ART / "bundle" / rel).read_text(encoding="utf-8")
        assert quote in text, rel
        assert proj["text"] in text, rel


def test_ac_aes_381(tmp_path):
    if str(WS / "AES-PA-ASES" / "src") not in sys.path:
        sys.path.insert(0, str(WS / "AES-PA-ASES" / "src"))
    from aes.intent_binding_v1 import validate_intent_ledger
    from aes.orchestration import AESError
    ev = ART / "evidence"
    ledger = C.read_json(ev / "INTENT-LEDGER.json")
    pins = C.read_json(ev / "TRUSTED-PINS.json")
    raw_path = ev / "RAW-OWNER-TURN-2026-12-27.txt"

    def redigest(doc):
        out = dict(doc)
        out["ledger_digest"] = C.canonical_digest({k: v for k, v in out.items() if k != "ledger_digest"})
        return out

    def expect_reject(led, pins_doc=None, ev_dir=ev, label=""):
        with pytest.raises(AESError) as exc:
            validate_intent_ledger(led, trusted_pins=pins_doc or pins, evidence_root=ev_dir)
        assert exc.value.code, label
        return exc.value.code

    # baseline passes
    assert validate_intent_ledger(ledger, trusted_pins=pins, evidence_root=ev)["ok"] is True
    # changed quote rejected
    q = copy.deepcopy(ledger)
    q["atoms"][0]["quote"] = "tampered quote"
    code = expect_reject(redigest(q), label="quote")
    assert "QUOTE" in code
    # changed projection rejected
    p = copy.deepcopy(ledger)
    p["projections"][0]["text"] = "different projection text"
    code = expect_reject(redigest(p), label="projection")
    assert "PROJECTION" in code or "PARAPHRASE" in code or "CONTRADICTION" in code
    # changed trusted pin rejected
    bad_pins = copy.deepcopy(pins)
    first = next(iter(bad_pins))
    bad_pins[first]["text_sha256"] = "0" * 64
    code = expect_reject(ledger, pins_doc=bad_pins, label="trusted pin")
    assert "DIGEST_MISMATCH" in code
    # changed raw evidence sha rejected (copy evidence dir, append bytes to raw turn)
    ev_copy = tmp_path / "evidence"
    ev_copy.mkdir()
    shutil.copyfile(ev / "TRUSTED-PINS.json", ev_copy / "TRUSTED-PINS.json")
    shutil.copyfile(ev / "INTENT-LEDGER.json", ev_copy / "INTENT-LEDGER.json")
    (ev_copy / "RAW-OWNER-TURN-2026-12-27.txt").write_bytes(
        raw_path.read_bytes() + b"\nTAMPER\n")
    code = expect_reject(ledger, pins_doc=pins, ev_dir=ev_copy, label="raw sha")
    assert "DIGEST_MISMATCH" in code or "SHA" in code
    # promoting a legacy/unverified anchor to OWNER_EXPLICIT rejected
    l = copy.deepcopy(ledger)
    l["owner_intent_anchors"][0]["source_kind"] = "LEGACY_UNVERIFIED"
    l["owner_intent_anchors"][0]["verified_owner_explicit"] = False
    code = expect_reject(redigest(l), label="launder")
    assert code in ("INTENT_SOURCE_UNVERIFIED", "INTENT_AUTHORITY_LAUNDERED")


def test_ac_aes_388(tmp_path):
    root, refs = _current_fixture(tmp_path)
    active_before = {n: (root / n).read_bytes() for n in ("GOAL.md", "PLAN.md", "TASKS.md")}
    gen = C.generate_current(root, refs, out_dir=root, revision="2026.12.27-r21",
                             generated_at="2026-12-27T00:00:00Z")
    assert C.verify_sealed_receipt(gen)
    for n, data in active_before.items():
        assert (root / n).read_bytes() == data
    # new session reading CURRENT.json resolves exact release in <=1 hop
    resolved = C.resolve_current(root)
    assert resolved["ok"] is True and resolved["hop_count"] == 1
    assert resolved["release"]["target"] == "AMBP/r21"
    assert resolved["revision"] == "2026.12.27-r21"
    # metrics are measured or null, never fabricated
    assert gen["time_to_current_truth_s"] is None
    assert gen["time_to_current_truth_status"] == "NOT_MEASURED"
    assert gen["stale_pointer_count"] is None
    measured = C.measure_current_truth(root)
    assert isinstance(measured["time_to_current_truth_s"], float)
    assert C.count_stale_pointers(root)["stale_pointer_count"] == 0
    # manual edit rejected
    doc = C.read_json(root / "CURRENT.json")
    doc["refs"] = doc["refs"][:1]
    doc["refs"][0]["target"] = "AMBP/evil"
    (root / "CURRENT.json").write_text(json.dumps(doc), encoding="utf-8")
    assert C.verify_current(root, root / "CURRENT.json")["ok"] is False
    assert C.verify_current(root, root / "CURRENT.json")["errors"]
    # archive dry-run lists 0 unresolved references and 0 active writers only when clean
    (root / "arch.md").write_text("archive me\n", encoding="utf-8")
    good = C.archive_cutover_dry_run(root, ["arch.md"], active_writers=0)
    assert good["ok"] is True and good["unresolved_references"] == 0
    assert good["active_writers"] == 0 and good["movable"] == ["arch.md"]
    (root / "TASKS.md").write_text("see arch.md\n", encoding="utf-8")
    blocked = C.archive_cutover_dry_run(root, ["arch.md"], active_writers=0)
    assert blocked["ok"] is False and blocked["unresolved_references"] >= 1
    (root / "TASKS.md").write_text("# TASKS active\n", encoding="utf-8")
    locked = C.archive_cutover_dry_run(root, ["arch.md"], active_writers=1)
    assert locked["ok"] is False and "ACTIVE_WRITERS_NOT_ZERO" in locked["reasons"]
    # tampered/missing receipt fails closed
    broken = dict(gen)
    broken["verified_refs"] = []
    assert C.verify_sealed_receipt(broken) is False
