"""R2-P8 strict_guard + aes-handoff exporter + tree-pin tests."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest


PLUGIN = Path(__file__).resolve().parents[1]
CLI = PLUGIN / "scripts" / "ckrs.py"
HANDOFF_DIR = PLUGIN / "skills" / "research" / "references" / "handoff"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def load_module(name: str, filename: str):
    path = HANDOFF_DIR / filename
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_cli(*args: str, timeout: int = 45):
    proc = subprocess.run(
        [sys.executable, "-B", str(CLI), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, check=False, env=ENV)
    try:
        body = json.loads(proc.stdout)
    except Exception:  # noqa: BLE001
        body = None
    return proc, body


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_json(path: Path, obj) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    return path


def build_run(tmp_path: Path, *, name: str = "run") -> Path:
    run = tmp_path / name
    run.mkdir(parents=True, exist_ok=True)
    brief = write_json(run / "brief.json", {
        "kind": "ResearchBrief", "status": "READY_FOR_RESEARCH",
        "scope": {"scope_id": "scope-r2p8"},
    })
    jit = {
        "kind": "OutcomeJitDag", "status": "COMPLETE",
        "brief_sha256": sha_bytes(brief.read_bytes()),
        "triggered": False, "required_missing": [],
        "nodes": {nid: {"status": "DONE"}
                  for nid in ("O0", "O1", "O2", "O3", "O4", "O5",
                              "O7", "O8")},
    }
    jit["nodes"]["O6"] = {"status": "NOT_TRIGGERED"}
    write_json(run / "jit-state.json", jit)
    report = run / "research-report.md"
    report.write_text(
        "# Report\n\nDimension: evidence\nFinding with locator file:spec.md:1\n",
        encoding="utf-8")
    ledger = write_json(run / "searches" / "q1" / "query-ledger.json", {
        "schema_version": 1, "kind": "QueryLedger",
        "query": "ALPHA", "scope_id": "scope-r2p8",
        "roots": [{"root_id": "r1", "result_count": 3}],
    })
    write_json(run / "query-summary.json", {
        "schema_version": 1, "kind": "QuerySummary",
        "ok": True, "errors": [],
        "ledger_count": 1, "total_hits": 3,
        "queries": [{
            "ledger_ref": "searches/q1/query-ledger.json",
            "findings_total": 3,
        }],
    })
    write_json(run / "report-audit.json", {
        "kind": "ReportAudit", "ok": True, "errors": [],
        "missing_dimensions": [],
        "report_ref": "research-report.md",
        "report_sha256": sha_bytes(report.read_bytes()),
    })
    proc, body = run_cli("manifest-build", "--run-dir", str(run),
                         "--out", str(run / "delivery-manifest.json"))
    assert proc.returncode == 0, (proc.stdout, proc.stderr)
    assert body["ok"] is True
    return run


def rebuild_manifest(run: Path):
    proc, body = run_cli("manifest-build", "--run-dir", str(run),
                         "--out", str(run / "delivery-manifest.json"))
    assert proc.returncode == 0, (proc.stdout, proc.stderr)
    assert body["ok"] is True


def test_strict_guard_helpers_reject_unsafe_paths_rows_json_binding(
        tmp_path, monkeypatch):
    guard = load_module("ckrs_test_strict_guard_r2p8", "strict_guard.py")
    root = tmp_path / "root"
    root.mkdir()
    (root / "ok.txt").write_text("ok\n", encoding="utf-8")
    assert guard.regular_child(root, "ok.txt").name == "ok.txt"
    for bad in ("../escape", "/abs", "C:/abs", "a\\b", "a/../b", "a//b",
                "./ok.txt", ""):
        assert guard.safe_rel(bad) is False
        with pytest.raises(ValueError):
            guard.regular_child(root, bad)
    with pytest.raises(ValueError):
        guard.regular_child(root, "missing.txt")
    with pytest.raises(ValueError):
        guard.regular_child(root, ".")

    rows = [{"id": "a", "n": 1}, {"id": "b", "n": 0}]
    assert guard.exact_rows(rows, rows, id_key="id", count_key="n",
                            declared_total=1) is True
    for bad_rows in (
        rows[:1],
        [rows[0], rows[0]],
        [{"id": "a", "n": True}, rows[1]],
        [{"id": "a", "n": -1}, rows[1]],
    ):
        with pytest.raises(ValueError):
            guard.exact_rows(rows, bad_rows, id_key="id", count_key="n",
                             declared_total=1)

    manifest_files = [
        {"path": "delivery-manifest.json"},
        {"path": "searches/q1/query-ledger.json"},
    ]
    ledger_rows = [{"ref": "searches/q1/query-ledger.json"}]
    assert guard.verify_exact_ledger_rows(
        manifest_files, ledger_rows)["ok"] is True
    for bad_rows in (
        [],
        ledger_rows + ledger_rows,
        [{"ref": "../evil.json"}],
        [{"ref": "searches/q2/query-ledger.json"}],
    ):
        with pytest.raises(ValueError):
            guard.verify_exact_ledger_rows(manifest_files, bad_rows)

    assert guard.verify_manifest_no_duplicate_json(
        [("a.json", b'{"x":1,"nested":{"y":[1,2]}}')])["ok"] is True
    for bad_json in (b'{"x":1,"x":2}', b'{"a":{"k":1,"k":2}}',
                     b'{"x":NaN}'):
        with pytest.raises(ValueError):
            guard.verify_manifest_no_duplicate_json([("a.json", bad_json)])
    with pytest.raises(ValueError):
        guard.read_json_strict('{"x":1,"x":2}')

    assert guard.bind_fields({"request_id": "r1"}, {"request_id": "r1"},
                             ["request_id"]) is True
    with pytest.raises(ValueError):
        guard.bind_fields({"request_id": "r1"}, {"request_id": "r2"},
                          ["request_id"])
    with pytest.raises(ValueError):
        guard.bind_fields({}, {"request_id": "r1"}, ["request_id"])
    assert guard.require_digest("a" * 64) == "a" * 64
    with pytest.raises(ValueError):
        guard.require_digest("not-a-digest")


def test_strict_guard_rejects_symlink_reparse_before_resolve(tmp_path,
                                                             monkeypatch):
    guard = load_module("ckrs_test_strict_guard_link_r2p8", "strict_guard.py")
    root = tmp_path / "root"
    root.mkdir()
    (root / "ok.txt").write_text("ok\n", encoding="utf-8")
    (root / "link.txt").write_text("pretend link\n", encoding="utf-8")
    (root / "linkdir").mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("secret outside\n", encoding="utf-8")
    real_lstat = guard._lstat

    def fake_lstat(path):
        p = Path(path)
        if p.name in ("link.txt", "linkdir"):
            class FakeStat:
                st_mode = (stat.S_IFLNK | 0o0777) if p.name == "link.txt" \
                    else (stat.S_IFLNK | 0o0777)
                st_nlink = 1
                st_file_attributes = guard.REPARSE_ATTRIBUTE
            return FakeStat()
        return real_lstat(path)

    monkeypatch.setattr(guard, "_lstat", fake_lstat)
    with pytest.raises(ValueError) as exc:
        guard.regular_child(root, "link.txt")
    assert "LINK_OR_REPARSE" in str(exc.value)
    with pytest.raises(ValueError):
        guard.regular_child(root, "linkdir/escape.txt")
    with pytest.raises(ValueError):
        guard.snapshot(root)

    # If the platform permits real symlink/junction creation, verify that too.
    monkeypatch.setattr(guard, "_lstat", real_lstat)
    real_root = tmp_path / "real-link-root"
    real_root.mkdir()
    (real_root / "ok.txt").write_text("ok\n", encoding="utf-8")
    link_created = False
    try:
        os.symlink(outside, real_root / "real-link.txt")
        link_created = True
    except OSError:
        link_created = False
    if link_created:
        with pytest.raises(ValueError):
            guard.snapshot(real_root)


def test_exporter_uses_strict_guard_for_reparse_entry(tmp_path, monkeypatch):
    run = build_run(tmp_path)
    # Add a fake reparse member; manifest verification must never accept it.
    (run / "link.txt").write_text("x\n", encoding="utf-8")
    scripts = str(PLUGIN / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    handoff = load_module("ckrs_test_handoff_inproc", "ckrs_module.py")
    real_lstat = handoff._GUARD._lstat

    def fake_lstat(path):
        if Path(path).name == "link.txt":
            class FakeStat:
                st_mode = stat.S_IFLNK | 0o0777
                st_nlink = 1
                st_file_attributes = handoff._GUARD.REPARSE_ATTRIBUTE
            return FakeStat()
        return real_lstat(path)

    monkeypatch.setattr(handoff._GUARD, "_lstat", fake_lstat)
    with pytest.raises(Exception) as exc:
        handoff.cmd_aes_handoff(["--run-dir", str(run)],
                                {"plugin_root": str(PLUGIN)})
    assert "LINK_OR_REPARSE" in str(exc.value)


def test_aes_handoff_valid_run_and_binding_backward_compatible(tmp_path):
    run = build_run(tmp_path)
    proc, body = run_cli("aes-handoff", "--run-dir", str(run))
    assert proc.returncode == 0, (proc.stdout, proc.stderr)
    assert body["ok"] is True
    assert body["kind"] == "AES_CKRS_V050_HANDOFF"
    assert body["schema_version"] == 1
    assert body["contract_family"] == "ckrs-v0.5.0"
    assert body["plugin_binding"]["id"] == "ckrs"
    assert body["plugin_binding"]["version"] == "0.6.0"
    assert len(body["plugin_binding"]["plugin_tree_sha256"]) == 64
    assert body["canonical_report"] == "research-report.md"
    assert body["checks"]["strict_guard_verified"] is True
    assert body["checks"]["manifest_verified"] is True
    assert body["digests"]["query_ledgers"][0]["ref"] == (
        "searches/q1/query-ledger.json")
    # Backward compatible: binding args optional -> null, not errors.
    for field in ("request_id", "plan_id", "scope_id", "task_id",
                  "plan_digest", "task_input_digest"):
        assert body[field] is None
    assert body["binding"]["status"] == "NOT_PROVIDED"
    assert body["binding"]["complete"] is False
    assert body["binding"]["strict_mode"] is False

    binding_args = [
        "--request-id", "req-1",
        "--mission-id", "mission-1",
        "--goal-digest", "a" * 64,
        "--plan-id", "plan-1",
        "--plan-revision", "rev-2",
        "--plan-digest", "b" * 64,
        "--scope-id", "scope-r2p8",
        "--scope-digest", "c" * 64,
        "--task-id", "task-1",
        "--lane-id", "lane-1",
        "--task-input-digest", "d" * 64,
        "--task-expected-digest", "e" * 64,
    ]
    proc2, body2 = run_cli("aes-handoff", "--run-dir", str(run), *binding_args)
    assert proc2.returncode == 0, (proc2.stdout, proc2.stderr)
    assert body2["request_id"] == "req-1"
    assert body2["plan_id"] == "plan-1"
    assert body2["scope_id"] == "scope-r2p8"
    assert body2["task_id"] == "task-1"
    assert body2["binding"]["status"] == "COMPLETE"
    assert body2["binding"]["complete"] is True
    assert body2["binding"]["missing_fields"] == []
    proc3, body3 = run_cli(
        "aes-handoff", "--run-dir", str(run), *binding_args,
        "--strict-binding")
    assert proc3.returncode == 0, (proc3.stdout, proc3.stderr)
    assert body3["binding"]["strict_mode"] is True
    assert body3["checks"]["binding_strict"] is True

    # Strict mode rejects missing binding values.
    proc4, body4 = run_cli(
        "aes-handoff", "--run-dir", str(run), "--strict-binding")
    assert proc4.returncode != 0
    assert body4["ok"] is False
    assert body4["error"]["code"] == "CKRS_BINDING_MISSING"
    assert "request_id" in body4["binding_missing"]
    # Malformed digest is rejected even in non-strict mode.
    proc5, body5 = run_cli(
        "aes-handoff", "--run-dir", str(run), "--plan-digest", "xyz")
    assert proc5.returncode != 0
    assert body5["error"]["code"] == "CKRS_BINDING_INVALID"


def _handoff_reject(run: Path, expected_guard_code: str,
                    expected_error: str | None = None):
    proc, body = run_cli("aes-handoff", "--run-dir", str(run))
    assert proc.returncode != 0, proc.stdout
    assert body["ok"] is False
    if expected_error:
        assert body["error"]["code"] == expected_error
    assert body.get("guard_code") == expected_guard_code, body


def test_aes_handoff_rejects_tamper_rows_duplicate_json_unlisted_extension(
        tmp_path):
    # Tampered manifest member hash.
    run = build_run(tmp_path, name="tamper-hash")
    mp = run / "delivery-manifest.json"
    manifest = json.loads(mp.read_text(encoding="utf-8"))
    for row in manifest["files"]:
        if row["path"] == "research-report.md":
            row["sha256"] = "0" * 64
    write_json(mp, manifest)
    _handoff_reject(run, "MEMBER_SHA256_MISMATCH", "CKRS_STRICT_GUARD")

    # Tampered row type / count.
    run2 = build_run(tmp_path, name="tamper-count")
    mp2 = run2 / "delivery-manifest.json"
    manifest2 = json.loads(mp2.read_text(encoding="utf-8"))
    manifest2["file_count"] = 999
    write_json(mp2, manifest2)
    _handoff_reject(run2, "MANIFEST_FILE_COUNT_MISMATCH",
                    "CKRS_STRICT_GUARD")

    # Duplicate JSON key in the manifest itself.
    run3 = build_run(tmp_path, name="dup-manifest-json")
    mp3 = run3 / "delivery-manifest.json"
    raw3 = mp3.read_text(encoding="utf-8")
    raw3 = raw3.replace(
        '"kind": "DeliveryManifest",',
        '"kind": "DeliveryManifest",\n  "kind": "DeliveryManifest",', 1)
    mp3.write_text(raw3, encoding="utf-8")
    _handoff_reject(run3, "DUPLICATE_JSON_KEY", "CKRS_STRICT_GUARD")

    # Duplicate JSON key in a manifest member artifact (manifest rehashed).
    run4 = build_run(tmp_path, name="dup-member-json")
    (run4 / "brief.json").write_text(
        '{"kind":"ResearchBrief","kind":"ResearchBrief",'
        '"status":"READY_FOR_RESEARCH"}\n', encoding="utf-8")
    rebuild_manifest(run4)
    _handoff_reject(run4, "DUPLICATE_JSON_KEY", "CKRS_STRICT_GUARD")

    # Unlisted extra member.
    run5 = build_run(tmp_path, name="unlisted")
    (run5 / "extra.md").write_text("unlisted\n", encoding="utf-8")
    _handoff_reject(run5, "UNLISTED_MANIFEST_MEMBER", "CKRS_STRICT_GUARD")

    # Missing listed member.
    run6 = build_run(tmp_path, name="missing")
    (run6 / "research-report.md").unlink()
    _handoff_reject(run6, "MISSING_MANIFEST_MEMBER", "CKRS_STRICT_GUARD")

    # Illegal extension (listed correctly and rehashed, still rejected).
    run7 = build_run(tmp_path, name="bad-ext")
    (run7 / "payload.exe").write_text("MZ-not-allowed\n", encoding="utf-8")
    rebuild_manifest(run7)
    _handoff_reject(run7, "EXTENSION_NOT_ALLOWED", "CKRS_STRICT_GUARD")

    # Unsafe manifest path rejects before resolve.
    run8 = build_run(tmp_path, name="unsafe-path")
    mp8 = run8 / "delivery-manifest.json"
    manifest8 = json.loads(mp8.read_text(encoding="utf-8"))
    for row in manifest8["files"]:
        if row["path"] == "research-report.md":
            row["path"] = "../escape.md"
    write_json(mp8, manifest8)
    _handoff_reject(run8, "UNSAFE_PATH", "CKRS_UNSAFE_PATH")

    # Duplicate manifest row.
    run9 = build_run(tmp_path, name="dup-row")
    mp9 = run9 / "delivery-manifest.json"
    manifest9 = json.loads(mp9.read_text(encoding="utf-8"))
    manifest9["files"].append(dict(manifest9["files"][0]))
    write_json(mp9, manifest9)
    _handoff_reject(run9, "DUPLICATE_MANIFEST_PATH", "CKRS_STRICT_GUARD")


def test_tree_pin_registry_prefix_full_and_caller_pin(tmp_path):
    tree_pin = load_module("ckrs_test_tree_pin_r2p8", "tree_pin.py")
    expected_full = {
        "1ba016ff": "1ba016ff9d32002b1c898bc53298ba5c5cf1c13cc970fa59670689e3b80faccc",
        "6fbabda": "6fbabda2abf9252a32d7660966f5b33d1d688dfbab92f238068c3cab8e7ce82f",
        "0972acb": "0972acb7e8ae8826b9db09bcdbfe8804aaa884639c4253bbabb6e785a6215d47",
        "b5a4a6a": "b5a4a6a76879428db96eade135d549db1b48099142bd1b8b840dacc1594feecf",
        "dd09fa97": "dd09fa9781ac95799029e62146067bb0e8102e2dee8d8f1c565732ac5446c204",
    }
    for prefix, full in expected_full.items():
        resolved = tree_pin.resolve_pin(prefix)
        assert resolved["pin"] == full
        assert resolved["registry_known"] is True
    assert tree_pin.resolve_pin("previous_release")["pin"] == expected_full["1ba016ff"]
    assert tree_pin.resolve_pin("baseline")["pin"] == expected_full["6fbabda"]
    assert tree_pin.resolve_pin("candidate")["pin"] == expected_full["0972acb"]
    assert tree_pin.resolve_pin("remote")["pin"] == expected_full["b5a4a6a"]
    for bad in ("deadbeef", "not-a-pin", "12"):
        with pytest.raises(ValueError):
            tree_pin.resolve_pin(bad)

    # Build a small synthetic tree and verify full/prefix CLI behavior.
    mini = tmp_path / "mini-plugin"
    mini.mkdir()
    (mini / "plugin.json").write_text('{"name":"mini"}\n', encoding="utf-8")
    (mini / "skills").mkdir()
    (mini / "skills" / "s.md").write_text("hello\n", encoding="utf-8")
    actual = tree_pin.plugin_tree_sha256(mini)
    proc, body = run_cli(
        "tree-pin-verify", "--root", str(mini), "--expected", actual)
    assert proc.returncode == 0, (proc.stdout, proc.stderr)
    assert body["ok"] is True
    assert body["result"]["matches"] is True
    assert body["result"]["registry_known"] is False
    assert body["result"]["actual_tree_sha256"] == actual
    mism = "0" * 64
    proc2, body2 = run_cli(
        "tree-pin-verify", "--root", str(mini), "--expected", mism)
    assert proc2.returncode == 1
    assert body2["ok"] is False
    assert body2["result"]["matches"] is False
    # Known registry prefix resolves even when the synthetic tree mismatches.
    proc3, body3 = run_cli(
        "tree-pin-verify", "--root", str(mini), "--expected", "1ba016ff")
    assert proc3.returncode == 1
    assert body3["result"]["resolved_pin_sha256"] == expected_full["1ba016ff"]
    assert body3["result"]["prefix_input"] is True
    assert body3["result"]["registry_known"] is True
    # Unknown prefix rejected (not guessed as a fabricated hash).
    proc4, body4 = run_cli(
        "tree-pin-verify", "--root", str(mini), "--expected", "deadbeef")
    assert proc4.returncode != 0
    assert body4["error"]["code"] == "PIN_UNKNOWN_PREFIX"
    # Helper algorithm matches ckrs.py version's plugin_tree_sha256.
    proc_v, body_v = run_cli("version")
    assert proc_v.returncode == 0
    assert tree_pin.plugin_tree_sha256(PLUGIN) == body_v[
        "plugin_tree_sha256"]


def test_capabilities_expose_r2p8_states_without_overclaim():
    proc, body = run_cli("capabilities")
    assert proc.returncode == 0
    caps = {row["capability"]: row for row in body["capabilities"]}
    for name in ("aikd_runtime", "aikd_nrtv_external_verdict",
                 "evidence_semantic_challenge_gate",
                 "strict_handoff_guard", "tree_pin_verification"):
        assert name in caps
    assert caps["aikd_runtime"]["status"] == (
        "AVAILABLE_CANDIDATE_PARTIAL_PREVIEW")
    assert caps["aikd_nrtv_external_verdict"]["status"] == (
        "INTERFACE_AVAILABLE_EXTERNAL_SIGNATURE_REQUIRED")
    assert "unsigned" in caps["aikd_nrtv_external_verdict"]["basis"]
    for name in ("aikd_runtime", "aikd_nrtv_external_verdict",
                 "evidence_semantic_challenge_gate",
                 "strict_handoff_guard", "tree_pin_verification"):
        assert "PASS_TESTED" not in caps[name]["status"]
        assert caps[name]["status"] != "AVAILABLE_FORMAL"
