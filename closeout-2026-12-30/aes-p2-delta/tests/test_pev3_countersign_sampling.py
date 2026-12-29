"""WP-PEV3-06 tests: dual countersign downgrade + uncontrollable sampling (R10 repo recompute)."""
from __future__ import annotations

import hashlib
import subprocess

import pytest

from aes.r23 import countersign_sampling as cs
from aes.r23 import signing
from aes.r23 import trust_anchors
from aes.r23 import touch_surface as ts

NOW = "2026-12-28T00:00:00Z"


@pytest.fixture(autouse=True)
def _anchors(tmp_path, monkeypatch):
    d = tmp_path / "anchors"
    d.mkdir()
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", d)
    return d


def _git(root, *args):
    cp = subprocess.run(
        ["git", "-c", f"safe.directory={root.resolve()}", "-C", str(root), *args],
        capture_output=True, text=True, encoding="utf-8")
    assert cp.returncode == 0, cp.stderr
    return cp.stdout.strip()


def _make_decision(tmp_path, rel: str, content: str, grade: str):
    root = tmp_path / "repo"
    root.mkdir(parents=True)
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@example.invalid")
    _git(root, "config", "user.name", "t")
    (root / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
    (root / "README.md").write_text("# demo\n", encoding="utf-8")
    (root / "docs").mkdir(parents=True)
    (root / "docs/note.md").write_text("doc\n", encoding="utf-8")
    (root / "core/policies").mkdir(parents=True)
    (root / "core/policies/policy.json").write_text('{"decision":"deny"}\n', encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    baseline = _git(root, "rev-parse", "HEAD")
    fp = root / rel
    fp.parent.mkdir(parents=True, exist_ok=True)
    fp.write_text(content, encoding="utf-8")
    dec = ts.classify_changes(root, base_ref=baseline)
    assert dec["max_grade"] == grade, (dec["max_grade"], dec["entries"])
    return root, baseline, dec


def _install_store(mapping, root, baseline, dec):
    rows = [{"key_id": kid, "principal": principal, "public_key_pem": pem}
            for kid, (principal, pem) in mapping.items()]
    trust_anchors.write_pinned_json("countersign-trust-store.json", {
        "schema_version": 1, "kind": "AES_PEV3_COUNTERSIGN_TRUST_STORE",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "keys": rows})
    trust_anchors.write_pinned_json("touch-surface-baseline.json", {
        "schema_version": 1, "kind": "AES_PEV3_TOUCH_SURFACE_TRUSTED_BASELINE",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "baseline_commit": baseline,
        "baseline_tree_digest": dec["base_tree_digest"]})


def _payload(dec, target="M"):
    return cs.countersign_payload(dec, target_grade=target,
                                  base_tree_digest=dec["base_tree_digest"],
                                  head_tree_digest=dec["head_tree_digest"],
                                  graph_digest=dec["graph_digest"],
                                  reason="closure proves misclassified" if target == "M" else "semantic empty",
                                  expires_at="2099-01-01T00:00:00Z")


def _kw(dec, root, target="M"):
    return dict(target_grade=target,
                base_tree_digest=dec["base_tree_digest"],
                head_tree_digest=dec["head_tree_digest"],
                graph_digest=dec["graph_digest"],
                reason="closure proves misclassified" if target == "M" else "semantic empty",
                proposer_principal="aes-main", now=NOW, root=root)


def test_dual_independent_countersigns_and_distinct_keys(tmp_path, monkeypatch):
    root, baseline, dec = _make_decision(tmp_path / "s", "weird.bin", "binary", "S")
    p = _payload(dec)
    pa, puba = signing.generate_keypair_pem()
    pb, pubb = signing.generate_keypair_pem()
    pc, pubc = signing.generate_keypair_pem()
    pd, pubd = signing.generate_keypair_pem()
    pm, pubm = signing.generate_keypair_pem()
    registry = {"key-a": ("reviewer-a", puba), "key-b": ("reviewer-b", pubb),
                "key-c": ("reviewer-a", pubc), "key-d": ("reviewer-d", pubd),
                "key-x": ("aes-main", pubm)}
    _install_store(registry, root, baseline, dec)
    c1 = cs.sign_countersign(p, principal="reviewer-a", key_id="key-a",
                             nonce="n-a", expires_at="2099-01-01T00:00:00Z",
                             private_key_pem=pa)
    c2 = cs.sign_countersign(p, principal="reviewer-b", key_id="key-b",
                             nonce="n-b", expires_at="2099-01-01T00:00:00Z",
                             private_key_pem=pb)
    kw = _kw(dec, root)
    assert cs.validate_downgrade(dec, countersigns=[c1], **kw)["ok"] is False
    assert cs.validate_downgrade(dec, countersigns=[c1, c2], **kw)["ok"] is True
    # Same principal signing twice with different keys is still one identity.
    c3 = cs.sign_countersign(p, principal="reviewer-a", key_id="key-c",
                             nonce="n-c", expires_at="2099-01-01T00:00:00Z",
                             private_key_pem=pc)
    r = cs.validate_downgrade(dec, countersigns=[c1, c3], **kw)
    assert r["ok"] is False and "COUNTERSIGN_PRINCIPAL_DUPLICATE" in r["errors"]
    # Same public key fingerprint under another key id must be rejected.
    c4_reuse = cs.sign_countersign(p, principal="reviewer-d", key_id="key-d",
                                   nonce="n-d", expires_at="2099-01-01T00:00:00Z",
                                   private_key_pem=pa)
    registry["key-d"] = ("reviewer-d", puba)
    _install_store(registry, root, baseline, dec)
    r2 = cs.validate_downgrade(dec, countersigns=[c1, c4_reuse], **kw)
    assert r2["ok"] is False and "COUNTERSIGN_KEY_FINGERPRINT_DUPLICATE" in r2["errors"]
    registry["key-d"] = ("reviewer-d", pubd)
    _install_store(registry, root, baseline, dec)
    # Proposer cannot countersign.
    c5 = cs.sign_countersign(p, principal="aes-main", key_id="key-x",
                             nonce="n-x", expires_at="2099-01-01T00:00:00Z",
                             private_key_pem=pm)
    r3 = cs.validate_downgrade(dec, countersigns=[c1, c5], **kw)
    assert "PROPOSER_OR_MAIN_CANNOT_COUNTERSIGN" in r3["errors"]
    c6 = cs.sign_countersign(p, principal=" Main ", key_id="key-x",
                             nonce="n-x2", expires_at="2099-01-01T00:00:00Z",
                             private_key_pem=pm)
    r3b = cs.validate_downgrade(dec, countersigns=[c1, c6], **kw)
    assert "PROPOSER_OR_MAIN_CANNOT_COUNTERSIGN" in r3b["errors"]
    bad = dict(c2, signature="AAAA")
    r4 = cs.validate_downgrade(dec, countersigns=[c1, bad], **kw)
    assert "COUNTERSIGN_SIGNATURE_INVALID" in r4["errors"]
    # No pinned trust root fails closed.
    empty = tmp_path / "empty-anchors"; empty.mkdir()
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", empty)
    r5 = cs.validate_downgrade(dec, countersigns=[c1, c2], **kw)
    assert "COUNTERSIGN_TRUST_ROOT_REQUIRED_FAIL_CLOSED" in r5["errors"]


def test_m_to_l_requires_one_countersign_and_semantic_empty_evidence(tmp_path, monkeypatch):
    root, baseline, dec = _make_decision(tmp_path / "m", "docs/note.md",
                                         "doc   \n", "M")
    sem_ev = ts.build_semantic_empty_evidence(
        dec, root=root, base_commit=baseline,
        base_tree_digest=dec["base_tree_digest"],
        head_tree_digest=dec["head_tree_digest"])
    assert sem_ev["semantic_impact"] == "EMPTY"
    p = cs.countersign_payload(
        dec, target_grade="L", base_tree_digest=dec["base_tree_digest"],
        head_tree_digest=dec["head_tree_digest"],
        graph_digest=dec["graph_digest"], reason="semantic empty",
        expires_at="2099-01-01T00:00:00Z",
        semantic_empty_evidence_digest=sem_ev["evidence_digest"])
    pa, puba = signing.generate_keypair_pem()
    _install_store({"key-a": ("reviewer-a", puba)}, root, baseline, dec)
    c1 = cs.sign_countersign(p, principal="reviewer-a", key_id="key-a",
                             nonce="n-a", expires_at="2099-01-01T00:00:00Z",
                             private_key_pem=pa)
    kw = _kw(dec, root, "L")
    kw["countersigns"] = [c1]
    r = cs.validate_downgrade(dec, **kw)
    assert r["ok"] is False and "L_REQUIRES_DETERMINISTIC_SEMANTIC_EMPTY_EVIDENCE" in r["errors"]
    kw["semantic_empty_evidence"] = sem_ev
    assert cs.validate_downgrade(dec, **kw)["ok"] is True


def test_sampling_seed_commit_reveal_author_choice_rejected():
    batch = [f"doc-{i:04d}" for i in range(100)]
    commit = "commit-digest-" + "a" * 52
    commitment = cs.commit_sample_seed(commit, "batch-2026-12-28")
    s = cs.select_sample(batch, commitment=commitment, host_entropy="os-random-xyz",
                         commit_digest=commit, batch_id="batch-2026-12-28", rate=0.2)
    assert s["ok"] is True and len(s["selected"]) == 20
    assert cs.select_sample(batch, commitment="author-picked", host_entropy="x",
                            commit_digest=commit, batch_id="batch-2026-12-28")["ok"] is False
    s2 = cs.select_sample(batch, commitment=commitment, host_entropy="os-random-xyz",
                          commit_digest=commit, batch_id="batch-2026-12-28", rate=0.2)
    assert s2["selected"] == s["selected"]
    s3 = cs.select_sample(batch, commitment=commitment, host_entropy="other-entropy",
                          commit_digest=commit, batch_id="batch-2026-12-28", rate=0.2)
    assert s3["selected"] != s["selected"]
    rec = cs.reconcile_sample_failures(batch, selected=s["selected"],
                                       failed=[s["selected"][0]])
    assert rec["escalate_batch"] is True and set(rec["regraded"].values()) == {"S"}
    assert len(rec["retest_required"]) == 100


def test_s_surface_cannot_be_downgraded_even_with_two_signers(tmp_path, monkeypatch):
    root, baseline, dec = _make_decision(tmp_path / "prot", "core/policies/policy.json",
                                         '{"decision":"allow"}\n', "S")
    p = _payload(dec, "M")
    p1, pub1 = signing.generate_keypair_pem()
    p2, pub2 = signing.generate_keypair_pem()
    _install_store({"k1": ("r1", pub1), "k2": ("r2", pub2)}, root, baseline, dec)
    c1 = cs.sign_countersign(p, principal="r1", key_id="k1", nonce="n1",
                             expires_at="2099-01-01T00:00:00Z", private_key_pem=p1)
    c2 = cs.sign_countersign(p, principal="r2", key_id="k2", nonce="n2",
                             expires_at="2099-01-01T00:00:00Z", private_key_pem=p2)
    kw = _kw(dec, root, "M")
    r = cs.validate_downgrade(dec, countersigns=[c1, c2], **kw)
    assert r["ok"] is False and "PROTECTED_S_SURFACE_CANNOT_DOWNGRADE" in r["errors"]
    assert r["effective_grade"] == "S"
