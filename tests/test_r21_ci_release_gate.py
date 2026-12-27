import copy
import csv
import hashlib
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

from aes.r21 import convergence as C

WS = C.workspace_root()
AES = WS / "AES"
ART = C.r21_artifacts_root()
RUN = C.r21_run_root()

R20_TREE_PIN = "988ba7e40ba3a9d359763beaa1c21c3f71498945f89e5f665888bdfd28f0a053"
R20_SOURCES_PIN = "2cba42baae6034b10ed6c1d4b30266b963f9ba7d6bcba6a7fd1d784ea1d10e2a"
R20_BUNDLE_PIN = "c9447bcb4943ce7139f943f8ab351e102b9de14b12c1f692ab04662f2a8b2f30"
R20_SCOPE_PIN = "c8507af1d6b7c14a52ae51612c1bb2c3b615334932589f7da54e83b0c396687c"
R21_TREE_PIN = "cfe3464897bee77bbf07ea894baf4f30dfc0f0152fda12c13f5b81002bfd5f2a"
R21_EXCLUDED = {"MIRROR-SYNC.json", "R21-SELF-CHECK.json",
                "R21-NEGATIVE-TESTS.json", "R21-INDEPENDENT-REVIEW.json"}

_COLLECT_CACHE: dict = {}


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


def _collection():
    if not _COLLECT_CACHE:
        _COLLECT_CACHE["pin"] = C.pin_pytest_collection(AES)
    return _COLLECT_CACHE["pin"]


def _allowlist_checks():
    from aes import full_scope
    scope = C.read_json(ART / "full_scope" / "scope.json")
    # real scope contract passes with r21/r22 allowlist extension
    assert full_scope.validate_scope_contract(scope, root=AES) == []
    assert C.validate_authority_and_source_refs(scope, AES) == []
    ext = C.extend_governance_allowlist(["AMBP/r20/OWNER-AUTHORIZATION-2026-12-26.md"])
    assert "AMBP/r20/OWNER-AUTHORIZATION-2026-12-26.md" in ext
    assert "evidence/r21/AMBP/r21/OWNER-AUTHORIZATION-2026-12-27.md" in ext
    assert "evidence/r22/AMBP/r22/OWNER-AUTHORIZATION-2026-12-27.md" in ext
    # historical refs preserved and r21/r22 allowlisted in runtime seam
    for ref in ("AMBP/r20/OWNER-AUTHORIZATION-2026-12-26.md",
                "AMBP/r19/OWNER-AUTHORIZATION-2026-12-26.md",
                "evidence/r21/AMBP/r21/OWNER-AUTHORIZATION-2026-12-27.md",
                "evidence/r21/AMBP/r21/governance/CR-REGISTER.tsv"):
        assert full_scope._is_governance_ref(ref) is True, ref
    assert full_scope._is_governance_ref("evidence/r21/AMBP/r21/README.md") is False
    # wrong authority ref fails closed (existing non-allowlisted file)
    bad_auth = copy.deepcopy(scope)
    bad_auth["owner_authority_ref"] = "evidence/r21/AMBP/r21/README.md"
    bad_auth["owner_authority_sha256"] = _sha(ART / "README.md")
    errs_auth = full_scope.validate_scope_contract(bad_auth, root=AES)
    assert "AUTHORITY_PATH_NOT_APPROVED" in errs_auth
    assert "AUTHORITY_PATH_NOT_APPROVED" in C.validate_authority_and_source_refs(bad_auth, AES)
    # wrong source ref fails closed in extended source check + real sha/missing check
    bad_src = copy.deepcopy(scope)
    bad_src["source_manifest_ref"] = "evidence/r21/AMBP/r21/acceptance/cases.tsv"
    bad_src["source_manifest_sha256"] = _sha(ART / "acceptance" / "cases.tsv")
    assert "SOURCE_MANIFEST_REF_NOT_APPROVED" in C.validate_authority_and_source_refs(bad_src, AES)
    bad_src2 = copy.deepcopy(scope)
    bad_src2["source_manifest_ref"] = "evidence/r21/AMBP/r21/NOPE.json"
    assert any(e.startswith("AUTHORITY") or "SOURCE" in e
               for e in full_scope.validate_scope_contract(bad_src2, root=AES))
    bad_src3 = copy.deepcopy(scope)
    bad_src3["source_manifest_sha256"] = "0" * 64
    assert any("SHA" in e for e in full_scope.validate_scope_contract(bad_src3, root=AES))
    return True


def _good_release_args(digest="a" * 64):
    return dict(
        subject_digest=digest,
        full_scope={"ok": True, "subject_digest": digest, "round": "r21"},
        fsar={"verdict": "ACCEPT", "blocking": 0, "subject_digest": digest, "round": "r21"},
        anchor={"ok": True, "subject_digest": digest},
        manifest={"ok": True, "subject_digest": digest},
    )


def test_wp_wp_00d():
    # CI collect log lists tests/ and v1/tests counts + exact pinned collection
    pin = _collection()
    assert pin["ok"] is True, pin["errors"]
    assert pin["tests"] >= 300 and pin["v1/tests"] >= 257 and pin["total"] >= 557
    log = C.render_collect_log(pin)
    assert "tests/" in log and "v1/tests/" in log
    assert C.verify_collect_log(log) == []
    # a collection that omits v1/tests is rejected
    bad = C.pin_pytest_collection(AES, runner=lambda r: "tests/a.py::test_x\n1 test collected\n")
    assert bad["ok"] is False
    assert any("V1_TESTS" in e or "TOTAL_BELOW_PIN" in e for e in bad["errors"])
    # release gate negative: mutated subject without fresh FSAR => DENY
    assert C.evaluate_release_authority(**_good_release_args())["decision"] == "ALLOW"
    mutated = _good_release_args("b" * 64)
    mutated["fsar"]["subject_digest"] = "a" * 64
    d = C.evaluate_release_authority(**mutated)
    assert d["decision"] == "DENY"
    assert "SUBJECT_MUTATED_WITHOUT_FRESH_FSAR" in d["reasons"]
    for key in ("full_scope", "fsar", "anchor", "manifest"):
        args = _good_release_args()
        args[key] = None
        assert C.evaluate_release_authority(**args)["decision"] == "DENY"
    # current v1.1.2 release evidence remains reproducible
    hist = C.verify_historical_v112(AES)
    assert hist["ok"] is True, hist["errors"]
    assert len(hist["checked"]) == len(C.HISTORICAL_V112_FILES)
    # allowlist extension + wrong authority/source refs fail closed
    assert _allowlist_checks() is True
    assert C.read_json(ART / "full_scope" / "scope.json")["scope_revision"] == 21


def test_ac_aes_322():
    r20 = AES / "AMBP" / "r20"
    excl = {"MIRROR-SYNC.json", "R20-SELF-CHECK.json", "R20-NEGATIVE-TESTS.json"}
    files = [p for p in r20.rglob("*") if p.is_file()
             and "__pycache__" not in p.parts and p.name not in excl]
    assert len(files) == 59
    digest = C.tree_digest(r20, excluded_names=excl)
    assert digest == R20_TREE_PIN
    assert _sha(r20 / "sources.json") == R20_SOURCES_PIN
    assert C.read_json(r20 / "bundle" / "bundle.json")["bundle_digest"] == R20_BUNDLE_PIN
    assert C.read_json(r20 / "full_scope" / "scope.json")["contract_digest"] == R20_SCOPE_PIN
    closure = C.read_json(ART / "evidence" / "R21-CLOSURE-RECEIPT.json")
    mirror = C.read_json(ART / "MIRROR-SYNC.json")
    for doc in (closure, mirror):
        assert doc["r20_tree_digest"] == R20_TREE_PIN
        assert doc["r20_sources_sha256"] == R20_SOURCES_PIN
    assert closure["r20_bundle_digest"] == R20_BUNDLE_PIN
    # r20 validator confirms the pinned 59-file tree after r21 build
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "v20_pin_check", r20 / "validation" / "validate_r20.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    res = mod.validate(AES)
    assert res["ok"] is True
    assert res["r20_tree_digest"] == R20_TREE_PIN
    assert res["r20_tree_file_count"] == 59


def test_ac_aes_323():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "v20_status_check", AES / "AMBP" / "r20" / "validation" / "validate_r20.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    res = mod.validate(AES)
    assert res["ok"] is True
    assert res["status"] == "PASS"
    assert res["errors"] == []
    assert res["counts"]["requirements"] == 159
    assert res["counts"]["dag"] == 238
    assert res["counts"]["acceptance"] == 315
    assert res["claim_ceiling"] == "TEST_ENV_ONLY"
    assert res["host_authenticity_verified"] is False


def test_ac_aes_324(tmp_path):
    neg = C.read_json(ART / "R21-NEGATIVE-TESTS.json")
    by_mut = {r["mutation"]: r for r in neg["results"]}
    for name in ("r20_sources_history", "r20_tree_history", "r19_tree_history"):
        assert by_mut[name]["rejected"] is True

    def append(path: Path, text: str):
        path.write_bytes(path.read_bytes() + text.encode("utf-8"))

    r1 = _mutated_validate(tmp_path, "r20-file", lambda a: append(
        a / "AMBP/r20/README.md", "\nTAMPER\n"))
    assert r1["ok"] is False
    assert any("R21_R20_TREE_MUTATED" in e for e in r1["errors"])
    r2 = _mutated_validate(tmp_path, "r20-sources", lambda a: append(
        a / "AMBP/r20/sources.json", " "))
    assert r2["ok"] is False
    assert any("R21_R20_SOURCES_MUTATED" in e for e in r2["errors"])
    r3 = _mutated_validate(tmp_path, "r19-file", lambda a: append(
        a / "AMBP/r19/README.md", "\nTAMPER\n"))
    assert r3["ok"] is False
    assert any("R21_R20_VALIDATOR" in e or "R19" in e for e in r3["errors"])


def test_ac_aes_325():
    wp_rows = _rows(ART / "governance" / "WP-COVERAGE.tsv")
    cr_rows = _rows(ART / "governance" / "CR-REGISTER.tsv")
    dag_rows = _rows(ART / "dag.tsv")
    assert len(wp_rows) == 43
    wps = [r["source_wp"] for r in wp_rows]
    tasks = [r["task_id"] for r in wp_rows]
    assert len(set(wps)) == 43 and len(set(tasks)) == 43
    assert {r["source_wp"] for r in cr_rows} == set(wps)
    assert len({r["cr_id"] for r in cr_rows}) == 43
    assert all(r["status"] == "ADMITTED_FOR_CONSTRUCTION" for r in wp_rows)
    assert all(r["implementation_status"] == "NOT_STARTED" for r in wp_rows)
    assert all(r["status"] == "ADMITTED_FOR_CONSTRUCTION" for r in cr_rows)
    assert all(r["implementation_status"] == "NOT_STARTED" for r in cr_rows)
    dag_ids = {r["task_id"] for r in dag_rows}
    assert set(tasks).issubset(dag_ids)
    assert len(set(tasks)) == 43
    phase = C.read_json(ART / "governance" / "WP-PHASE-PROJECTION.json")
    mappings = phase["mappings"]
    assert len(mappings) == 43
    assert {m["source_wp"] for m in mappings} == set(wps)
    assert {m["task_id"] for m in mappings} == set(tasks)


def test_ac_aes_326():
    dag_rows = _rows(ART / "dag.tsv")
    dag_by = {r["task_id"]: r for r in dag_rows}
    final = dag_by["T288"]
    final_deps = [d for d in final["depends_on"].replace(",", ";").split(";") if d]
    assert set(final_deps) == {f"T{i}" for i in range(282, 288)}
    wp_task_ids = {f"T{i}" for i in range(239, 282)}
    for i in range(282, 288):
        gate = dag_by[f"T{i}"]
        deps = [d for d in gate["depends_on"].replace(",", ";").split(";") if d]
        assert deps, gate["task_id"]
        assert set(deps).issubset(wp_task_ids | {f"T{j}" for j in range(282, 288)})
        if i > 282:
            assert f"T{i - 1}" in deps
        assert any(d in wp_task_ids for d in deps)
    contract = C.read_json(ART / "full_scope" / "FULL-IMPLEMENTATION-CONTRACT.json")
    assert contract["scope_reduction_allowed"] is False
    assert contract["partial_acceptance_allowed"] is False
    assert contract["full_quantity_required"] is True
    assert contract["final_task_id"] == "T288"
    assert set(contract["required_gate_task_ids"]) == {f"T{i}" for i in range(282, 288)}
    assert len(contract["required_wp_ids"]) == 43


def test_ac_aes_327(tmp_path):
    neg = C.read_json(ART / "R21-NEGATIVE-TESTS.json")
    by_mut = {r["mutation"]: r for r in neg["results"]}
    for name in ("wp_drop", "wp_done_claim", "final_missing_gate", "wp_ac_unbound"):
        assert by_mut[name]["rejected"] is True

    def drop_wp(aes: Path):
        p = aes / "evidence/r21/AMBP/r21/governance/WP-COVERAGE.tsv"
        rows = _rows(p)
        fields = list(rows[0].keys())
        rows = rows[:-1]
        with p.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, delimiter="\t", lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    def mark_done(aes: Path):
        p = aes / "evidence/r21/AMBP/r21/governance/WP-COVERAGE.tsv"
        rows = _rows(p)
        fields = list(rows[0].keys())
        rows[0]["implementation_status"] = "DONE"
        with p.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, delimiter="\t", lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    def optional_wp(aes: Path):
        p = aes / "evidence/r21/AMBP/r21/governance/WP-COVERAGE.tsv"
        rows = _rows(p)
        fields = list(rows[0].keys())
        rows[0]["status"] = "OPTIONAL"
        with p.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, delimiter="\t", lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    def drop_final_gate(aes: Path):
        p = aes / "evidence/r21/AMBP/r21/dag.tsv"
        rows = _rows(p)
        fields = list(rows[0].keys())
        for r in rows:
            if r["task_id"] == "T288":
                r["depends_on"] = ";".join(
                    d for d in r["depends_on"].split(";") if d != "T287")
        with p.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, delimiter="\t", lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    r1 = _mutated_validate(tmp_path, "wp-drop", drop_wp)
    assert r1["ok"] is False and any("R21_WP_COVERAGE_INVALID" in e for e in r1["errors"])
    r2 = _mutated_validate(tmp_path, "wp-done", mark_done)
    assert r2["ok"] is False and any("R21_WP_STATUS_OR_DECISION_INVALID" in e
                                     for e in r2["errors"])
    r3 = _mutated_validate(tmp_path, "wp-optional", optional_wp)
    assert r3["ok"] is False and any("R21_WP_STATUS_OR_DECISION_INVALID" in e
                                     for e in r3["errors"])
    r4 = _mutated_validate(tmp_path, "final-gate", drop_final_gate)
    assert r4["ok"] is False and any("R21_FINAL_TASK_GATE_DEPENDENCY_INVALID" in e
                                     for e in r4["errors"])


def test_ac_aes_382():
    res = C.run_r21_validator(AES)
    assert res["ok"] is True, res["errors"][:10]
    assert res["status"] == "PASS"
    assert res["errors"] == []
    assert res["counts"]["requirements"] == 183
    assert res["counts"]["dag"] == 288
    assert res["counts"]["acceptance"] == 441
    assert res["counts"]["oracle_cases"] == 126
    assert res["claim_ceiling"] == "TEST_ENV_ONLY"
    assert res["host_authenticity_verified"] is False
    # r20 validator still PASS
    spec = importlib.util.spec_from_file_location(
        "v20_for_382", AES / "AMBP" / "r20" / "validation" / "validate_r20.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.validate(AES)["ok"] is True
    # scope/oracle, policy schema, bundle, intent ledger all pass
    from aes import full_scope
    scope = C.read_json(ART / "full_scope" / "scope.json")
    oracle = C.read_json(ART / "full_scope" / "oracle-lock.json")
    assert full_scope.validate_scope_contract(scope, root=AES) == []
    assert full_scope.validate_oracle_lock(oracle, scope) == []
    pack = C.read_json(ART / "policy" / "policy_pack.v1.0.admitted.json")
    schema = C.read_json(ART / "policy" / "policy_pack.schema.json")
    assert C.validate_closed_schema(pack, schema)["ok"] is True
    from aes import paases_bridge
    assert paases_bridge.verify_bundle(ART / "bundle")["ok"] is True
    if str(WS / "AES-PA-ASES" / "src") not in sys.path:
        sys.path.insert(0, str(WS / "AES-PA-ASES" / "src"))
    from aes import intent_binding_v1
    ev = ART / "evidence"
    ledger = C.read_json(ev / "INTENT-LEDGER.json")
    pins = C.read_json(ev / "TRUSTED-PINS.json")
    assert intent_binding_v1.validate_intent_ledger(
        ledger, trusted_pins=pins, evidence_root=ev)["ok"] is True
    sealed = C.read_json(ART / "R21-SELF-CHECK.json")
    assert sealed["ok"] is True and sealed["errors"] == []


def test_ac_aes_383(tmp_path):
    neg = C.read_json(ART / "R21-NEGATIVE-TESTS.json")
    assert neg["ok"] is True and neg["all_rejected"] is True
    assert neg["mutant_count"] == neg["rejected_count"] >= 100
    assert neg["temp_only"] is True and neg["status"] == "PASS"
    assert C.verify_sealed_receipt(neg)
    harness = (ART / "validation" / "validate_r21_negative.py").read_text(encoding="utf-8")
    assert "TemporaryDirectory" in harness
    assert "shutil.copytree" in harness
    assert "if args.out" in harness
    # sealed r21 tree and negative receipt bytes are unchanged by read-only checks
    tree = C.tree_digest(ART, excluded_names=R21_EXCLUDED)
    assert tree == R21_TREE_PIN
    mirror = C.read_json(ART / "MIRROR-SYNC.json")
    assert mirror["r21_tree_digest"] == R21_TREE_PIN
    assert mirror["r21_tree_file_count"] == 89
    # AES full pytest baseline receipt: 554 passed, 3 skipped, exit 0
    receipts = C.read_json(RUN / "evidence" / "pytest-receipts.json")["receipts"]
    full = receipts["pytest-aes-full.txt"]
    assert full["exit_code"] == 0 and full["failed"] == 0 and full["errors"] == 0
    assert full["passed"] == 554 and full["skipped"] == 3
    log_path = WS / full["log"]
    assert log_path.is_file()
    assert _sha(log_path) == full["sha256"]
    assert "554 passed, 3 skipped" in log_path.read_text(encoding="utf-8")
    assert (RUN / "evidence" / "pytest-aes-full.exit.txt").read_text(encoding="utf-8").strip() == "0"
    # collection pin proves the 300/557 omission defect is closed
    pin = _collection()
    assert pin["ok"] is True and pin["v1/tests"] >= 257 and pin["total"] >= 557


def test_ac_aes_384():
    review = C.read_json(ART / "evidence" / "R21-INDEPENDENT-REVIEW.json")
    assert len(review["reviewers"]) >= 2
    for rv in review["reviewers"]:
        assert rv["verdict"] == "ACCEPT"
        assert rv["blocking_count"] == 0
        verdict_path = WS / rv["verdict_ref"]
        assert verdict_path.is_file(), verdict_path
        v = C.read_json(verdict_path)
        assert v["verdict"] == "ACCEPT"
        assert v["blocking_findings"] == []
    assert review["r21_tree_digest"] == R21_TREE_PIN
    assert C.tree_digest(ART, excluded_names=R21_EXCLUDED) == review["r21_tree_digest"]
    assert review["r21_tree_file_count"] == 89
    self_check = C.read_json(ART / "R21-SELF-CHECK.json")
    assert review["self_check_receipt_digest"] == self_check["receipt_digest"]
    neg = C.read_json(ART / "R21-NEGATIVE-TESTS.json")
    assert review["negative_receipt_digest"] == neg["receipt_digest"]
    gap = C.read_json(ART / "evidence" / "R21-GAP-REGISTER.json")
    assert gap["blocking_for_ambp"] == []
    gaps = {g["id"]: g for g in gap["downstream_implementation_gaps"]}
    assert gaps["GAP-R21-001"]["status"] == "NOT_STARTED"
    assert "43" in gaps["GAP-R21-001"]["statement"]
    assert gaps["GAP-R21-002"]["status"] == "HOST_NOT_ENFORCEABLE"
    assert gaps["GAP-R21-003"]["status"] == "NULL_PENDING_G0"
    assert "null" in gaps["GAP-R21-003"]["statement"].lower()
    assert any("optional" in str(g).lower() for g in gap["downstream_implementation_gaps"])


def test_ac_aes_385():
    manifest = C.read_json(RUN / "delivery" / "delivery-manifest.json")
    files = manifest["files"]
    assert manifest["file_count"] == len(files) == 145
    assert manifest["claim_ceiling"] == "TEST_ENV_ONLY"
    assert manifest["host_authenticity_verified"] is False
    for row in files:
        p = WS / row["path"]
        assert p.is_file(), row["path"]
        assert p.stat().st_size == row["bytes"], row["path"]
        assert _sha(p) == row["sha256"], row["path"]
    paths = [r["path"] for r in files]
    assert any("/AMBP/r21/" in p for p in paths)
    assert any("/evidence/" in p for p in paths)
    assert any("/review/" in p for p in paths)
    assert any("/policy/policy_pack.v1.0.admitted.json" in p for p in paths)
    sums = (RUN / "delivery" / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
    sums = [line for line in sums if line.strip()]
    assert len(sums) == len(files)
    by_path = {r["path"]: r for r in files}
    for line in sums:
        digest, path = line.split("  ", 1)
        assert by_path[path]["sha256"] == digest


def test_ac_aes_386():
    scan = C.read_json(RUN / "delivery" / "secret-scan.json")
    assert scan["findings_count"] == 0 and scan["findings"] == []
    assert scan["ok"] is True and scan["exact_token_checked"] is True
    assert scan["scanned_text_files"] > 0
    bad_patterns = [
        re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
        re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
        re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"),
    ]
    scanned = 0
    for base in (ART, RUN / "delivery", RUN / "review"):
        for p in base.rglob("*"):
            if not p.is_file() or p.suffix.lower() not in (".md", ".json", ".txt", ".tsv", ".py"):
                continue
            text = p.read_text(encoding="utf-8", errors="ignore")
            scanned += 1
            for pat in bad_patterns:
                assert not pat.search(text), (p.name, pat.pattern)
    assert scanned > 50
    push = (RUN / "scripts" / "push_and_readback.py").read_text(encoding="utf-8")
    assert "--force" not in push
    assert "ruleset" not in push
    assert 'run(["git", "push", "origin", "HEAD:main"]' in push
    readback = C.read_json(RUN / "delivery" / "remote-readback.json")
    assert readback["non_force"] is True
    assert readback["credential_value_never_logged"] is True
    hist = C.verify_historical_v112(AES)
    assert hist["ok"] is True


def test_ac_aes_387():
    readback = C.read_json(RUN / "delivery" / "remote-readback.json")
    assert readback["head_match"] is True
    assert readback["local_head"] == readback["remote_head"]
    assert readback["branch"] == "main"
    assert readback["non_force"] is True
    assert readback["worktree_clean_before_readback"] is True
    assert readback["credential_value_never_logged"] is True
    assert len(readback["local_tree"]) == 40
    closeout = (RUN / "CLOSEOUT.md").read_text(encoding="utf-8")
    handoff = (RUN / "HANDOFF.md").read_text(encoding="utf-8")
    for token in ("43/43", "NOT_STARTED", "What this delivery is / is not",
                  "Non-blocking", "TEST_ENV_ONLY"):
        assert token in closeout, token
    for token in ("Next construction entry", "Known limits", "43", "TEST_ENV_ONLY",
                  "host_authenticity_verified=false"):
        assert token in handoff, token
    assert "WHAT THIS DELIVERY IS NOT" in closeout.upper() or "Is not:" in closeout


def test_ac_aes_391():
    # CI collect log lists tests/ and v1/tests counts with exact pin
    pin = _collection()
    assert pin["ok"] is True
    assert pin["tests"] >= 300 and pin["v1/tests"] >= 257 and pin["total"] >= 557
    log = C.render_collect_log(pin)
    assert C.verify_collect_log(log) == []
    # gate negative: mutated subject without fresh FSAR -> DENY
    good = _good_release_args()
    assert C.evaluate_release_authority(**good)["decision"] == "ALLOW"
    bad = _good_release_args()
    bad["fsar"]["subject_digest"] = "c" * 64
    res = C.evaluate_release_authority(**bad)
    assert res["decision"] == "DENY"
    assert "SUBJECT_MUTATED_WITHOUT_FRESH_FSAR" in res["reasons"]
    bad2 = _good_release_args()
    bad2["anchor"] = {"ok": False, "subject_digest": bad2["subject_digest"]}
    assert C.evaluate_release_authority(**bad2)["decision"] == "DENY"
    # v1.1.2 evidence reproducible
    assert C.verify_historical_v112(AES)["ok"] is True
    # full_scope/trust_anchors allowlist extension + wrong refs fail closed
    assert _allowlist_checks() is True
    from aes import full_scope
    scope = C.read_json(ART / "full_scope" / "scope.json")
    assert full_scope.validate_scope_contract(scope, root=AES) == []


def test_ac_aes_437():
    contract = C.read_json(ART / "full_scope" / "FULL-IMPLEMENTATION-CONTRACT.json")
    defs = contract["closure_definitions"]
    assert set(defs) >= {"ENFORCEMENT_CLOSURE", "ACCEPTANCE_CLOSURE", "NON_IMPLICATION"}
    assert "host" in defs["ENFORCEMENT_CLOSURE"].lower() or "wrapper" in defs["ENFORCEMENT_CLOSURE"].lower()
    assert "outcome predicate" in defs["ACCEPTANCE_CLOSURE"].lower()
    assert "ENFORCEMENT_CLOSURE does not imply ACCEPTANCE_CLOSURE" in defs["NON_IMPLICATION"]
    assert "ACCEPTANCE_CLOSURE does not imply ENFORCEMENT_CLOSURE" in defs["NON_IMPLICATION"]
    # ENFORCEMENT_CLOSURE valid receipt -> PASS
    enf = {
        "closure": "ENFORCEMENT_CLOSURE", "host_enforced": True,
        "gate_receipt_digest": "a" * 64, "executed_steps": 3,
    }
    assert C.validate_closure_claim(enf)["ok"] is True
    # absent enforceable host hook is HOST_NOT_ENFORCEABLE, not PASS
    enf_no_host = dict(enf, host_enforced=False)
    r = C.validate_closure_claim(enf_no_host)
    assert r["ok"] is False and r["status"] == "HOST_NOT_ENFORCEABLE"
    # enforcement cannot be derived from acceptance claim receipt
    enf_cross = {"closure": "ENFORCEMENT_CLOSURE", "host_enforced": True,
                 "executed_steps": 1, "claim_receipt_digest": "b" * 64}
    r = C.validate_closure_claim(enf_cross)
    assert r["ok"] is False
    assert "ENFORCEMENT_CLOSURE_REQUIRES_GATE_RECEIPT" in r["errors"]
    # ACCEPTANCE_CLOSURE valid -> PASS
    acc = {"closure": "ACCEPTANCE_CLOSURE", "outcome_predicate_verified": True,
           "claim_receipt_digest": "b" * 64, "subject_digest": "c" * 64}
    assert C.validate_closure_claim(acc)["ok"] is True
    # acceptance cannot be derived from enforcement gate receipt
    acc_wrong = {"closure": "ACCEPTANCE_CLOSURE", "outcome_predicate_verified": True,
                 "subject_digest": "c" * 64, "gate_receipt_digest": "a" * 64}
    r = C.validate_closure_claim(acc_wrong)
    assert r["ok"] is False
    assert "ACCEPTANCE_CLOSURE_REQUIRES_CLAIM_RECEIPT" in r["errors"]
    # explicit cross-closure derivation rejected
    cross = dict(acc, derived_from="ENFORCEMENT_CLOSURE")
    r = C.validate_closure_claim(cross)
    assert "CROSS_CLOSURE_DERIVATION_REJECTED" in r["errors"]
    # contract negative test recorded in sealed harness
    neg = C.read_json(ART / "R21-NEGATIVE-TESTS.json")
    by_mut = {m["mutation"]: m for m in neg["results"]}
    assert by_mut["closure_definition_drop"]["rejected"] is True


# Oracle-lock verification node for AC-AES-437 is named test_control_437.
test_control_437 = test_ac_aes_437
