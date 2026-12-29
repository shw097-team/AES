"""WP-PEV3-01 negative/positive tests for generated touch-surface routing."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from aes.r23 import signing
from aes.r23 import touch_surface as ts
from aes.r23 import trust_anchors


def _git(root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-c", f"safe.directory={root.resolve()}", "-C", str(root), *args],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def _init_repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "test@example.invalid")
    _git(root, "config", "user.name", "test")
    (root / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
    (root / "README.md").write_text("# demo\n", encoding="utf-8")
    (root / "docs" / "prose").mkdir(parents=True)
    (root / "docs" / "prose" / "note.md").write_text("plain prose\n", encoding="utf-8")
    (root / "docs" / "note.md").write_text("governed doc\n", encoding="utf-8")
    (root / "src" / "pkg").mkdir(parents=True)
    (root / "src" / "pkg" / "a.py").write_text("VALUE = 1\n", encoding="utf-8")
    (root / "src" / "pkg" / "b.py").write_text("from pkg import a\n", encoding="utf-8")
    (root / "core" / "policies").mkdir(parents=True)
    (root / "core" / "policies" / "policy.json").write_text(
        '{"decision":"deny"}\n', encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    return root


def test_manifest_generated_recomputable_and_hand_edit_rejected(tmp_path: Path, monkeypatch):
    root = _init_repo(tmp_path)
    baseline = _git(root, "rev-parse", "HEAD").strip()
    anchors = tmp_path / "anchors"; anchors.mkdir()
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", anchors)
    trust_anchors.write_pinned_json("touch-surface-baseline.json", {
        "schema_version": 1, "kind": "AES_PEV3_TOUCH_SURFACE_TRUSTED_BASELINE",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "baseline_commit": baseline})
    p = root / "docs" / "prose" / "note.md"
    p.write_text("plain prose changed\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "docs only")
    man = ts.generate_manifest(root, base_ref="HEAD~1", head_ref="HEAD",
                               now="2026-12-28T00:00:00Z")
    v = ts.verify_manifest(man, root=root, check_worktree=True)
    assert v["ok"] is True, v
    assert man["entries"][0]["path"] == "docs/prose/note.md"
    assert man["entries"][0]["grade"] == "L"
    assert man["max_grade"] == "L"
    assert man["table_self_grade"] == "S"
    # Hand editing the table must invalidate it.
    hacked = json.loads(json.dumps(man))
    hacked["entries"][0]["grade"] = "S"
    assert ts.verify_manifest(hacked)["ok"] is False
    assert "MANIFEST_TABLE_DIGEST_MISMATCH_OR_HAND_EDIT" in ts.verify_manifest(hacked)["errors"]


def test_unknown_dynamic_symlink_crossrepo_fail_up_to_s(tmp_path: Path):
    root = _init_repo(tmp_path)
    assert ts.grade_path("weird-new-dir/blob.bin")["grade"] == "S"
    assert "UNKNOWN_SURFACE_FAIL_UP" in ts.grade_path("weird-new-dir/blob.bin")["reason_codes"]
    assert ts.grade_path("crossrepo:AES-CKRS/plugin-dist/x.py")["grade"] == "S"
    # Dynamic import anywhere in closure -> S.
    (root / "src" / "pkg" / "a.py").write_text(
        "import importlib\nVALUE = 1\ndef f(n):\n    return importlib.import_module(n)\n",
        encoding="utf-8",
    )
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "dynamic")
    graph = ts.build_repo_graph(root)
    assert graph["dynamic_markers"]
    cls = ts.classify_changes(root, changed_paths=["src/pkg/b.py"])
    assert cls["max_grade"] == "S"
    assert "DYNAMIC_IMPORT_OR_EXEC_UNKNOWN_CLOSURE" in cls["entries"][0]["reason_codes"]
    # Symlink/reparse must be rejected by canonicalisation (fail-up S).
    link = root / "src" / "pkg" / "link.py"
    try:
        link.symlink_to(root / "src" / "pkg" / "a.py")
    except OSError:
        link = None
    if link is not None:
        with pytest.raises(ts.TouchSurfaceError) as exc:
            ts.canonicalize_rel_path(root, "src/pkg/link.py")
        assert exc.value.code == "SYMLINK_REPARSE_OR_HARDLINK"
        cls2 = ts.classify_changes(root, changed_paths=["src/pkg/link.py"])
        assert cls2["max_grade"] == "S"


def test_policy_single_line_is_s_full_and_microticket_rejects(tmp_path: Path):
    root = _init_repo(tmp_path)
    p = root / "core" / "policies" / "policy.json"
    p.write_text('{"decision":"allow"}\n', encoding="utf-8")
    cls = ts.classify_changes(root, changed_paths=["core/policies/policy.json"])
    e = cls["entries"][0]
    assert e["grade"] == "S"
    assert cls["max_grade"] == "S"
    assert cls["routing_tier"] == "FULL"
    mt = ts.microticket_grade(root, [{**e, "added_lines": 1, "deleted_lines": 1}])
    assert mt["ok"] is False and mt["grade"] == "S"


@pytest.mark.parametrize("path", [
    ".codex/agents/verifier.toml",
    ".agents/skills/x/SKILL.md",
    "trust-store/pin.json",
    ".github/workflows/ci.yml",
    "plugin-dist/aes/plugin.json",
    "release/aes-plugin.zip",
    "scripts/review_gate.ps1",
    "tests/test_x.py",
    "AGENTS.md",
    "src/aes/r23/validator.py",
    "bootstrap/bootstrap.ps1",
])
def test_protected_surfaces_are_s(path: str):
    assert ts.grade_path(path)["grade"] == "S"


def test_caller_fake_diff_and_caller_facts_are_ignored(tmp_path: Path):
    root = _init_repo(tmp_path)
    p = root / "core" / "policies" / "policy.json"
    p.write_text('{"decision":"allow"}\n', encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "policy flip")
    cls = ts.classify_changes(
        root, base_ref="HEAD~1", head_ref="HEAD",
        changed_paths=["docs/prose/note.md"],
        caller_facts={"changed_files": [], "critical_change": False, "graph_digest": "fake"},
    )
    assert cls["max_grade"] == "S"
    assert cls["entries"][0]["path"] == "core/policies/policy.json"
    assert set(["changed_files", "critical_change", "graph_digest"]).issubset(
        set(cls["ignored_caller_facts"]))
    assert cls["caller_facts_trusted"] is False


def test_classify_changes_without_base_ref_fails_up_to_s(tmp_path: Path):
    root = _init_repo(tmp_path)
    cls = ts.classify_changes(root, changed_paths=["docs/prose/note.md"])
    assert cls["max_grade"] == "S" and cls["routing_tier"] == "FULL"
    assert "CALLER_SUPPLIED_CHANGED_PATHS_UNTRUSTED_NO_BASE_REF" in \
        cls["entries"][0]["reason_codes"]
    # Empty/omitted changed set without base_ref still fails to S/FULL (not L).
    cls_empty = ts.classify_changes(root, changed_paths=[])
    assert cls_empty["max_grade"] == "S" and cls_empty["routing_tier"] == "FULL"
    assert cls_empty["entries"] and cls_empty["entries"][0]["reason_codes"] == [
        "NO_BASE_REF_EMPTY_DIFF_UNTRUSTED_FAIL_UP"]
    man_no_base = ts.generate_manifest(root, base_ref="", head_ref="HEAD")
    assert man_no_base["max_grade"] == "S"
    # Falsy non-None base_ref also fails to S/FULL.
    cls_falsy = ts.classify_changes(root, base_ref="", changed_paths=[])
    assert cls_falsy["max_grade"] == "S" and cls_falsy["routing_tier"] == "FULL"


def test_untracked_and_dirty_worktree_changes_fail_up_to_s(tmp_path: Path):
    root = _init_repo(tmp_path)
    (root / "src" / "aes").mkdir(parents=True, exist_ok=True)
    (root / "src" / "aes" / "new_untracked.py").write_text("VALUE = 1\n", encoding="utf-8")
    cls = ts.classify_changes(root, base_ref="HEAD")
    assert cls["max_grade"] == "S"
    assert any(e["path"] == "src/aes/new_untracked.py" for e in cls["entries"])
    # Dirty tracked worktree change vs HEAD (uncommitted) is also included.
    (root / "src" / "pkg" / "a.py").write_text("VALUE = 2\n", encoding="utf-8")
    cls2 = ts.classify_changes(root, base_ref="HEAD")
    assert any(e["path"] == "src/pkg/a.py" for e in cls2["entries"])
    assert cls2["max_grade"] == "S"


def test_verify_manifest_rejects_recomputed_relabeled_surface(tmp_path: Path, monkeypatch):
    """F-08: a self-consistent recomputed table that relabels S as L is
    rejected because verification recomputes entries/max_grade from the repo."""
    root = _init_repo(tmp_path)
    baseline = _git(root, "rev-parse", "HEAD").strip()
    anchors = tmp_path / "anchors"; anchors.mkdir()
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", anchors)
    trust_anchors.write_pinned_json("touch-surface-baseline.json", {
        "schema_version": 1, "kind": "AES_PEV3_TOUCH_SURFACE_TRUSTED_BASELINE",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "baseline_commit": baseline})
    (root / "src" / "pkg" / "b.py").write_text("from pkg import a\nVALUE = 2\n",
                                               encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "S change")
    man = ts.generate_manifest(root, base_ref="HEAD~1", head_ref="HEAD",
                               now="2026-12-28T00:00:00Z")
    assert man["max_grade"] == "S"
    hacked = json.loads(json.dumps(man))
    hacked["entries"][0]["grade"] = "L"
    hacked["entries"][0]["reason_codes"] = ["UNKNOWN_SURFACE_FAIL_UP"]
    hacked["max_grade"] = "L"
    hacked.pop("table_digest", None)
    hacked["table_digest"] = ts.canonical_digest(hacked)
    v = ts.verify_manifest(hacked, root=root, check_worktree=True)
    assert v["ok"] is False
    assert any("MANIFEST_RECOMPUTE_MISMATCH" in e for e in v["errors"])
    # Verification also requires the repo root (no table-only trust).
    assert "MANIFEST_RECOMPUTE_ROOT_REQUIRED" in ts.verify_manifest(hacked)["errors"]


def _decision_repo(tmp_path: Path, rel: str, content: str, grade: str):
    tmp_path.mkdir(parents=True, exist_ok=True)
    root = _init_repo(tmp_path)
    baseline = _git(root, "rev-parse", "HEAD").strip()
    fp = root / rel
    fp.parent.mkdir(parents=True, exist_ok=True)
    fp.write_text(content, encoding="utf-8")
    dec = ts.classify_changes(root, base_ref=baseline)
    assert dec["max_grade"] == grade, (dec["max_grade"], dec["entries"])
    return root, baseline, dec


def test_downgrade_countersign_rules_and_expiry(tmp_path: Path, monkeypatch):
    anchors = tmp_path / "anchors"
    anchors.mkdir()
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", anchors)
    sroot, sbase, dec = _decision_repo(tmp_path / "s", "weird.bin", "x", "S")
    base_dg = dec["base_tree_digest"]
    head_dg = dec["head_tree_digest"]
    graph = dec["graph_digest"]
    trust_anchors.write_pinned_json("touch-surface-baseline.json", {
        "schema_version": 1, "kind": "AES_PEV3_TOUCH_SURFACE_TRUSTED_BASELINE",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "baseline_commit": sbase, "baseline_tree_digest": base_dg})
    payload = ts.countersign_payload(
        dec, target_grade="M", base_tree_digest=base_dg, head_tree_digest=head_dg,
        graph_digest=graph, reason="closure proves not S",
        expires_at="2099-01-01T00:00:00Z")
    priv1, pub1 = signing.generate_keypair_pem()
    priv2, pub2 = signing.generate_keypair_pem()
    priv3, pub3 = signing.generate_keypair_pem()
    privm, pubm = signing.generate_keypair_pem()
    c1 = ts.sign_countersign(payload, principal="reviewer-1", key_id="k1", nonce="n1",
                             expires_at="2099-01-01T00:00:00Z", private_key_pem=priv1)
    c2 = ts.sign_countersign(payload, principal="reviewer-2", key_id="k2", nonce="n2",
                             expires_at="2099-01-01T00:00:00Z", private_key_pem=priv2)
    kw = dict(target_grade="M", base_tree_digest=base_dg, head_tree_digest=head_dg,
              graph_digest=graph, reason="closure proves not S", root=sroot,
              now="2026-12-28T00:00:00Z", proposer_principal="main")
    # Absent pinned trust root fails closed.
    assert "COUNTERSIGN_TRUST_ROOT_REQUIRED_FAIL_CLOSED" in ts.validate_downgrade(
        dec, root=sroot, target_grade="M", base_tree_digest=base_dg,
        head_tree_digest=head_dg, graph_digest=graph,
        reason="closure proves not S",
        countersigns=[c1, c2], now="2026-12-28T00:00:00Z")["errors"]
    rows = [
        {"key_id": "k1", "principal": "reviewer-1", "public_key_pem": pub1},
        {"key_id": "k2", "principal": "reviewer-2", "public_key_pem": pub2},
        {"key_id": "k3", "principal": "reviewer-1", "public_key_pem": pub3},
        {"key_id": "k4", "principal": "reviewer-4", "public_key_pem": pub3},
        {"key_id": "km", "principal": "main", "public_key_pem": pubm},
        {"key_id": "kl", "principal": "reviewer-1", "public_key_pem": pub1},
        {"key_id": "pk1", "principal": "r1", "public_key_pem": pub1},
        {"key_id": "pk2", "principal": "r2", "public_key_pem": pub2},
    ]
    trust_anchors.write_pinned_json("countersign-trust-store.json", {
        "schema_version": 1, "kind": "AES_PEV3_COUNTERSIGN_TRUST_STORE",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "keys": rows})
    r1 = ts.validate_downgrade(dec, countersigns=[c1], **kw)
    assert r1["ok"] is False and r1["effective_grade"] == "S"
    assert "S_DOWNGRADE_REQUIRES_TWO_INDEPENDENT_COUNTERSIGNS" in r1["errors"]
    dup_p = ts.sign_countersign(payload, principal="reviewer-1", key_id="k3", nonce="n3",
                                expires_at="2099-01-01T00:00:00Z", private_key_pem=priv3)
    assert ts.validate_downgrade(dec, countersigns=[c1, dup_p], **kw)["ok"] is False
    dup_k = ts.sign_countersign(payload, principal="reviewer-3", key_id="k1", nonce="n4",
                                expires_at="2099-01-01T00:00:00Z", private_key_pem=priv1)
    assert ts.validate_downgrade(dec, countersigns=[c1, dup_k], **kw)["ok"] is False
    c_main = ts.sign_countersign(payload, principal="main", key_id="km", nonce="nm",
                                 expires_at="2099-01-01T00:00:00Z", private_key_pem=privm)
    assert ts.validate_downgrade(dec, countersigns=[c1, c_main], **kw)["ok"] is False
    forged = dict(c2)
    forged["signature"] = "AAAA"
    assert ts.validate_downgrade(dec, countersigns=[c1, forged], **kw)["ok"] is False
    ok = ts.validate_downgrade(dec, countersigns=[c1, c2], **kw)
    assert ok["ok"] is True and ok["effective_grade"] == "M"
    exp = ts.validate_downgrade(dec, countersigns=[c1, c2], **{**kw, "now": "2100-01-01T00:00:00Z"})
    assert exp["ok"] is False and exp["effective_grade"] == "S"
    assert "DOWNGRADE_EXPIRED_OR_NO_EXPIRY" in exp["errors"]
    # M->L requires one countersign + deterministic semantic-empty evidence.
    mroot, mbase, dec_m = _decision_repo(
        tmp_path / "m", "docs/note.md", "governed doc   \n", "M")
    m_base_dg = dec_m["base_tree_digest"]
    m_head_dg = dec_m["head_tree_digest"]
    m_graph = dec_m["graph_digest"]
    trust_anchors.write_pinned_json("touch-surface-baseline.json", {
        "schema_version": 1, "kind": "AES_PEV3_TOUCH_SURFACE_TRUSTED_BASELINE",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "baseline_commit": mbase, "baseline_tree_digest": m_base_dg})
    sem_ev = ts.build_semantic_empty_evidence(
        dec_m, root=mroot, base_commit=mbase,
        base_tree_digest=m_base_dg, head_tree_digest=m_head_dg)
    assert sem_ev["semantic_impact"] == "EMPTY"
    payload_l = ts.countersign_payload(
        dec_m, target_grade="L", base_tree_digest=m_base_dg, head_tree_digest=m_head_dg,
        graph_digest=m_graph, reason="semantic empty",
        expires_at="2099-01-01T00:00:00Z",
        semantic_empty_evidence_digest=sem_ev["evidence_digest"])
    cl = ts.sign_countersign(payload_l, principal="reviewer-1", key_id="kl", nonce="nl",
                             expires_at="2099-01-01T00:00:00Z", private_key_pem=priv1)
    kw_l = dict(target_grade="L", base_tree_digest=m_base_dg, head_tree_digest=m_head_dg,
                graph_digest=m_graph, reason="semantic empty", root=mroot,
                now="2026-12-28T00:00:00Z")
    assert ts.validate_downgrade(dec_m, countersigns=[cl], **kw_l)["ok"] is False
    fake_ev = {"semantic_impact": "EMPTY", "evidence_digest": "e" * 64}
    kw_l["semantic_empty_evidence"] = fake_ev
    fake_res = ts.validate_downgrade(dec_m, countersigns=[cl], **kw_l)
    assert fake_res["ok"] is False
    assert any(e.startswith("L_SEMANTIC_EMPTY_EVIDENCE_NOT_RECOMPUTED")
               for e in fake_res["errors"])
    kw_l["semantic_empty_evidence"] = sem_ev
    assert ts.validate_downgrade(dec_m, countersigns=[cl], **kw_l)["ok"] is True
    # Protected S surfaces never downgrade.
    proot, pbase, prot = _decision_repo(
        tmp_path / "prot", "core/policies/policy.json", '{"decision":"allow"}\n', "S")
    p_base_dg = prot["base_tree_digest"]
    p_head_dg = prot["head_tree_digest"]
    p_graph = prot["graph_digest"]
    trust_anchors.write_pinned_json("touch-surface-baseline.json", {
        "schema_version": 1, "kind": "AES_PEV3_TOUCH_SURFACE_TRUSTED_BASELINE",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "baseline_commit": pbase, "baseline_tree_digest": p_base_dg})
    ppayload = ts.countersign_payload(
        prot, target_grade="M", base_tree_digest=p_base_dg, head_tree_digest=p_head_dg,
        graph_digest=p_graph, reason="try", expires_at="2099-01-01T00:00:00Z")
    p1 = ts.sign_countersign(ppayload, principal="r1", key_id="pk1", nonce="pn1",
                             expires_at="2099-01-01T00:00:00Z", private_key_pem=priv1)
    p2 = ts.sign_countersign(ppayload, principal="r2", key_id="pk2", nonce="pn2",
                             expires_at="2099-01-01T00:00:00Z", private_key_pem=priv2)
    bad = ts.validate_downgrade(prot, target_grade="M", base_tree_digest=p_base_dg,
                                head_tree_digest=p_head_dg, graph_digest=p_graph,
                                reason="try", countersigns=[p1, p2], root=proot,
                                now="2026-12-28T00:00:00Z")
    assert bad["ok"] is False
    assert "PROTECTED_S_SURFACE_CANNOT_DOWNGRADE" in bad["errors"]


def test_sampling_commitment_and_failure_escalates_whole_batch():
    ids = [f"item-{i:03d}" for i in range(55)]
    commit = "a" * 64
    commitment = ts.commit_sample_seed(commit, "batch-1")
    sel = ts.select_sample(ids, commitment=commitment, host_entropy="host-entropy",
                           commit_digest=commit, batch_id="batch-1", rate=0.2)
    assert sel["ok"] is True
    assert len(sel["selected"]) >= 11
    assert ts.select_sample(ids, commitment="bad", host_entropy="host-entropy",
                            commit_digest=commit, batch_id="batch-1")["ok"] is False
    assert ts.select_sample(ids, commitment=commitment, host_entropy="",
                            commit_digest=commit, batch_id="batch-1")["ok"] is False
    res = ts.reconcile_sample_failures(ids, selected=sel["selected"],
                                       failed=[sel["selected"][0]])
    assert res["escalate_batch"] is True
    assert set(res["regraded"].values()) == {"S"}
    assert len(res["regraded"]) == 55
    assert ts.reconcile_sample_failures(ids, selected=sel["selected"],
                                        failed=["item-not-selected"])["ok"] is False
    assert ts.reconcile_sample_failures(ids, selected=sel["selected"], failed=[])["ok"] is True


def test_microticket_limit_and_l_only(tmp_path: Path):
    root = _init_repo(tmp_path)
    l_entries = [
        {"path": "docs/prose/note.md", "grade": "L", "added_lines": 5, "deleted_lines": 5},
        {"path": "docs/prose/note2.md", "grade": "L", "added_lines": 5, "deleted_lines": 5},
    ]
    assert ts.microticket_grade(root, l_entries)["grade"] == "L"
    too_many = l_entries + [{"path": "docs/prose/x.md", "grade": "L", "added_lines": 0, "deleted_lines": 0}]
    assert ts.microticket_grade(root, too_many)["grade"] == "M"
    too_long = [dict(l_entries[0], added_lines=15, deleted_lines=10)]
    assert ts.microticket_grade(root, too_long)["grade"] == "M"
    assert ts.grade_path("docs/prose/note.md")["grade"] == "L"


def test_governed_agents_and_skill_are_not_l():
    for p in ("AGENTS.md", "skills/x/SKILL.md", "core/policies/a.json"):
        assert ts.grade_path(p)["grade"] == "S"
