"""WP-PEV3-04/R7 tests: objective facts, external trust anchors, signed facts, grants, readback."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from aes.r23 import release_gate_pev3 as rg
from aes.r23 import signing
from aes.r23 import trust_anchors

NOW = "2026-12-28T00:00:00Z"
ORIGIN = "https://github.com/shw097-team/AES.git"


@pytest.fixture(autouse=True)
def _anchor_dir(tmp_path, monkeypatch):
    d = tmp_path / "anchors"
    d.mkdir()
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", d)
    return d


def _git(root: Path, *args: str) -> str:
    cp = subprocess.run(
        ["git", "-c", f"safe.directory={root.resolve()}", "-C", str(root), *args],
        capture_output=True, text=True, encoding="utf-8")
    assert cp.returncode == 0, cp.stderr
    return cp.stdout.strip()


def _write_store(keys: dict[str, list[str]]) -> None:
    roles = {}
    for role in ("owner", "visibility", "readback", "facts"):
        roles[role] = [{"key_id": f"{role}-{i}", "public_key_pem": pem}
                       for i, pem in enumerate(keys.get(role, []))]
    trust_anchors.write_pinned_json("release-trust-store.json", {
        "schema_version": 1, "kind": "AES_PEV3_RELEASE_TRUST_STORE",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "keys": roles})


def _make_root(tmp_path: Path, *, origin: str | None = None,
               keys: dict[str, list[str]] | None = None) -> tuple[Path, str]:
    root = tmp_path / "repo"
    root.mkdir(parents=True)
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "test@example.invalid")
    _git(root, "config", "user.name", "test")
    (root / "README.md").write_text("demo\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    _git(root, "branch", "-M", "main")
    _git(root, "branch", "p1-work")
    _git(root, "tag", "v1")
    if origin:
        _git(root, "remote", "add", "origin", origin)
    commit = _git(root, "rev-parse", "HEAD")
    _write_store(keys or {})
    return root, commit


def _vis(vpriv: str, origin: str = ORIGIN, *, visibility: str = "PRIVATE",
         owner: str = "OWNER", audience: str = "OWNER_ONLY") -> dict:
    return rg.make_visibility_receipt(
        remote_url_digest=hashlib.sha256(origin.encode()).hexdigest(),
        repository_visibility=visibility, remote_owner=owner,
        audience=audience, private_key_pem=vpriv)


def _facts(root: Path, target_ref: str, commit: str, fpriv: str, **kw) -> dict:
    return rg.make_facts_receipt(
        root, target_ref=target_ref, target_commit=commit,
        private_key_pem=fpriv, **kw)


def _eval(root, **kw):
    return rg.evaluate_release_action(root, **kw)


def test_missing_or_unknown_facts_hold_never_auto(tmp_path: Path):
    root, _commit = _make_root(tmp_path, origin=ORIGIN)
    r = _eval(root, target_ref="refs/heads/main", target_commit="c" * 40, now=NOW)
    assert r["verdict"] in ("HOLD", "ESCALATE_OWNER_GRANT_REQUIRED")
    assert r["ok"] is False and r["published"] is False
    assert "OBJECTIVE_FACT_UNKNOWN:repository_visibility" in r["errors"]
    r2 = _eval(tmp_path / "does-not-exist", now=NOW)
    assert r2["verdict"] == "HOLD" and r2["ok"] is False
    assert "RELEASE_ROOT_MISSING" in r2["errors"]
    r3 = _eval(None, now=NOW)  # type: ignore[arg-type]
    assert r3["verdict"] == "HOLD"


def test_local_only_never_public_and_private_acceptance_has_no_power(tmp_path: Path):
    root, _commit = _make_root(tmp_path)
    r = _eval(root, private_acceptance={"private_deliverable_accepted": True,
                                        "owner_acceptance": "ACCEPTED"}, now=NOW)
    assert r["verdict"] == "ALLOW_LOCAL" and r["published"] is False
    assert r["public_release"] is False
    assert r["private_acceptance_ignored"] is True
    assert r["private_deliverable_accepted_has_zero_release_authority"] is True
    r2 = _eval(root, target_ref="refs/heads/main", target_commit="c" * 40,
               private_acceptance={"private_deliverable_accepted": True}, now=NOW)
    assert r2["verdict"] in ("HOLD", "ESCALATE_OWNER_GRANT_REQUIRED")
    assert r2["published"] is False and r2["ok"] is False


def test_public_destination_requires_valid_owner_grant_and_signed_readback(tmp_path: Path):
    opriv, opub = signing.generate_keypair_pem()
    rpriv, rpub = signing.generate_keypair_pem()
    vpriv, vpub = signing.generate_keypair_pem()
    fpriv, fpub = signing.generate_keypair_pem()
    root, commit = _make_root(tmp_path, origin=ORIGIN,
                              keys={"owner": [opub], "readback": [rpub],
                                    "visibility": [vpub], "facts": [fpub]})
    vis = _vis(vpriv, visibility="PUBLIC", owner="OTHER", audience="PUBLIC")
    fr = _facts(root, "refs/heads/main", commit, fpriv, data_classification="PRIVATE",
                reversibility="REVERSIBLE", secret_scan_clean=True)
    no_grant = _eval(root, target_ref="refs/heads/main", target_commit=commit,
                     visibility_receipt=vis, facts_receipt=fr, now=NOW)
    assert no_grant["verdict"] == "ESCALATE_OWNER_GRANT_REQUIRED"
    assert "OWNER_GRANT_MISSING" in no_grant["errors"]
    fake = _eval(root, target_ref="refs/heads/main", target_commit=commit,
                 visibility_receipt=vis, facts_receipt=fr,
                 grant={"private_deliverable_accepted": True}, now=NOW)
    assert fake["verdict"] == "ESCALATE_OWNER_GRANT_REQUIRED"
    facts = rg.objective_facts_from_state(
        root, target_ref="refs/heads/main", visibility_receipt=vis,
        facts_receipt=fr, now=NOW)
    assert facts["destination_class"] == "EXTERNAL_PUBLIC"
    fd = rg.scope_digest_for_facts(facts)
    grant = rg.make_owner_grant(facts_digest=fd, destination_class="EXTERNAL_PUBLIC",
                                subject_digest=commit, expires_at="2027-01-01T00:00:00Z",
                                target_ref="refs/heads/main", target_commit=commit,
                                private_key_pem=opriv)
    unsigned = rg.make_owner_grant(facts_digest=fd, destination_class="EXTERNAL_PUBLIC",
                                   subject_digest=commit,
                                   expires_at="2027-01-01T00:00:00Z",
                                   target_ref="refs/heads/main", target_commit=commit)
    r_unsigned = _eval(root, target_ref="refs/heads/main", target_commit=commit,
                       visibility_receipt=vis, facts_receipt=fr, grant=unsigned, now=NOW)
    assert r_unsigned["verdict"] == "ESCALATE_OWNER_GRANT_REQUIRED"
    assert "OWNER_GRANT_SIGNATURE_INVALID_OR_MISSING" in r_unsigned["errors"]
    r_no_rb = _eval(root, target_ref="refs/heads/main", target_commit=commit,
                    visibility_receipt=vis, facts_receipt=fr, grant=grant, now=NOW)
    assert r_no_rb["verdict"] == "HOLD" and r_no_rb["published"] is False
    assert "REMOTE_READBACK_MISSING" in r_no_rb["errors"]
    rb = rg.make_readback_receipt(ref="refs/heads/main", commit=commit,
                                  remote_url_digest=hashlib.sha256(ORIGIN.encode()).hexdigest(),
                                  private_key_pem=rpriv)
    good = _eval(root, target_ref="refs/heads/main", target_commit=commit,
                 visibility_receipt=vis, facts_receipt=fr, grant=grant,
                 readback=rb, now=NOW)
    assert good["verdict"] == "ALLOW_OWNER_GRANTED_RELEASE"
    assert good["published"] is True and good["public_release"] is True and good["ok"] is True
    exp = _eval(root, target_ref="refs/heads/main", target_commit=commit,
                visibility_receipt=vis, facts_receipt=fr, grant=grant, readback=rb,
                now="2028-01-01T00:00:00Z")
    assert exp["verdict"] in ("HOLD", "ESCALATE_OWNER_GRANT_REQUIRED")
    assert exp["published"] is False
    bad_rb = _eval(root, target_ref="refs/heads/main", target_commit="d" * 40,
                   visibility_receipt=vis, facts_receipt=fr, grant=grant,
                   readback=rb, now=NOW)
    assert bad_rb["published"] is False
    assert any(e in bad_rb["errors"] for e in (
        "TARGET_COMMIT_DOES_NOT_MATCH_RESOLVED_REF",
        "OWNER_GRANT_TARGET_COMMIT_MISMATCH", "REMOTE_READBACK_COMMIT_MISMATCH"))
    # No caller-supplied public keys or caller facts booleans exist anymore.
    with pytest.raises(TypeError):
        _eval(root, owner_public_key_pem=opub)
    with pytest.raises(TypeError):
        _eval(root, secret_scan_clean=True)
    with pytest.raises(TypeError):
        _eval(root, is_release_artifact=False)
    # Missing facts receipt on an external action fails closed.
    r_nofr = _eval(root, target_ref="refs/heads/main", target_commit=commit,
                   visibility_receipt=vis, now=NOW)
    assert r_nofr["published"] is False and r_nofr["verdict"] == "HOLD"
    assert "RELEASE_FACTS_RECEIPT_MISSING" in r_nofr["errors"]


def test_owner_private_remote_auto_only_when_all_facts_and_readback_clean(tmp_path: Path, monkeypatch):
    rpriv, rpub = signing.generate_keypair_pem()
    vpriv, vpub = signing.generate_keypair_pem()
    fpriv, fpub = signing.generate_keypair_pem()
    root, commit = _make_root(tmp_path, origin=ORIGIN,
                              keys={"readback": [rpub], "visibility": [vpub],
                                    "facts": [fpub]})
    vis = _vis(vpriv)
    rb = rg.make_readback_receipt(
        ref="refs/heads/p1-work", commit=commit,
        remote_url_digest=hashlib.sha256(ORIGIN.encode()).hexdigest(),
        private_key_pem=rpriv)
    fr = _facts(root, "refs/heads/p1-work", commit, fpriv,
                data_classification="PRIVATE", reversibility="REVERSIBLE",
                secret_scan_clean=True)
    kw = dict(target_ref="refs/heads/p1-work", target_commit=commit,
              visibility_receipt=vis, facts_receipt=fr, readback=rb, now=NOW)
    ok = _eval(root, **kw)
    assert ok["verdict"] == "ALLOW_AUTO_PRIVATE_REMOTE" and ok["published"] is True
    # Plain tag name (v1) resolves to refs/tags/v1 and requires Owner grant.
    fr_tag = _facts(root, "v1", commit, fpriv, data_classification="PRIVATE",
                    reversibility="REVERSIBLE", secret_scan_clean=True)
    main = _eval(root, **{**kw, "target_ref": "v1", "facts_receipt": fr_tag})
    assert main["verdict"] == "ESCALATE_OWNER_GRANT_REQUIRED"
    assert main["published"] is False
    fr_main = _facts(root, "refs/heads/main", commit, fpriv,
                     data_classification="PRIVATE", reversibility="REVERSIBLE",
                     secret_scan_clean=True)
    main2 = _eval(root, **{**kw, "target_ref": "refs/heads/main", "facts_receipt": fr_main})
    assert main2["verdict"] == "ESCALATE_OWNER_GRANT_REQUIRED"
    force = _eval(root, **{**kw, "force": True})
    assert force["verdict"] == "HOLD" and "FORCE_PUSH_FORBIDDEN" in force["errors"]
    fr_dirty = _facts(root, "refs/heads/p1-work", commit, fpriv,
                      data_classification="PRIVATE", reversibility="REVERSIBLE",
                      secret_scan_clean=False)
    dirty = _eval(root, **{**kw, "facts_receipt": fr_dirty})
    assert dirty["verdict"] == "HOLD" and "SECRET_SCAN_NOT_CLEAN" in dirty["errors"]
    no_rb = _eval(root, **{**kw, "readback": None})
    assert no_rb["verdict"] == "HOLD" and no_rb["published"] is False
    # Empty external anchor store => nothing self-signed can pass.
    empty = tmp_path / "empty-anchors"; empty.mkdir()
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", empty)
    r_nokey = _eval(root, target_ref="refs/heads/p1-work", target_commit=commit,
                    visibility_receipt=vis, facts_receipt=fr, readback=rb, now=NOW)
    assert r_nokey["verdict"] in ("HOLD", "ESCALATE_OWNER_GRANT_REQUIRED")
    assert any("TRUST_ANCHOR" in e for e in r_nokey["errors"])


def test_public_artifact_private_path_leak_and_release_secret_scan(tmp_path: Path):
    opriv, opub = signing.generate_keypair_pem()
    rpriv, rpub = signing.generate_keypair_pem()
    vpriv, vpub = signing.generate_keypair_pem()
    fpriv, fpub = signing.generate_keypair_pem()
    root, commit = _make_root(tmp_path, origin=ORIGIN,
                              keys={"owner": [opub], "readback": [rpub],
                                    "visibility": [vpub], "facts": [fpub]})
    vis = _vis(vpriv, visibility="PUBLIC", owner="OTHER", audience="PUBLIC")
    fr = _facts(root, "refs/tags/v1", commit, fpriv, is_release_artifact=True,
                data_classification="PUBLIC", reversibility="REVERSIBLE",
                secret_scan_clean=True,
                artifact_paths=["dist/ok.txt", "core/policies/policy.json"])
    facts = rg.objective_facts_from_state(
        root, target_ref="refs/tags/v1", visibility_receipt=vis,
        facts_receipt=fr, now=NOW)
    assert facts["is_release_artifact"] is True
    fd = rg.scope_digest_for_facts(facts)
    grant = rg.make_owner_grant(facts_digest=fd, destination_class="EXTERNAL_PUBLIC",
                                subject_digest=commit, expires_at="2027-01-01T00:00:00Z",
                                target_ref="refs/tags/v1", target_commit=commit,
                                private_key_pem=opriv)
    rb = rg.make_readback_receipt(
        ref="refs/tags/v1", commit=commit,
        remote_url_digest=hashlib.sha256(ORIGIN.encode()).hexdigest(),
        private_key_pem=rpriv)
    kw = dict(target_ref="refs/tags/v1", target_commit=commit,
              visibility_receipt=vis, facts_receipt=fr, grant=grant,
              readback=rb, now=NOW)
    leak = _eval(root, **kw)
    assert leak["verdict"] == "HOLD" and leak["published"] is False
    assert any(e.startswith("PUBLIC_ARTIFACT_PRIVATE_PATH_LEAK") for e in leak["errors"])
    fr_dirty = _facts(root, "refs/tags/v1", commit, fpriv, is_release_artifact=True,
                      data_classification="PUBLIC", reversibility="REVERSIBLE",
                      secret_scan_clean=False, artifact_paths=["dist/ok.txt"])
    nosecret = _eval(root, **{**kw, "facts_receipt": fr_dirty})
    assert nosecret["verdict"] == "HOLD"
    assert "RELEASE_ARTIFACT_SECRET_SCAN_NOT_CLEAN" in nosecret["errors"]


def test_objective_facts_from_state_unknown_until_verified_receipt(tmp_path: Path, monkeypatch):
    repo = tmp_path / "objrepo"
    (repo / ".git").mkdir(parents=True)
    (repo / ".git" / "config").write_text(
        '[remote "origin"]\n\turl = https://github.com/shw097-team/AES.git\n',
        encoding="utf-8")
    f = rg.objective_facts_from_state(repo, target_ref="refs/heads/main")
    assert f["destination_class"] == "UNKNOWN"
    assert f["repository_visibility"] == "UNKNOWN"
    assert f["is_main_or_tag"] is True
    assert f["remote_url_digest"] == hashlib.sha256(ORIGIN.encode()).hexdigest()
    vpriv, vpub = signing.generate_keypair_pem()
    receipt = rg.make_visibility_receipt(
        remote_url_digest=f["remote_url_digest"],
        repository_visibility="PRIVATE", remote_owner="OWNER",
        audience="OWNER_ONLY", private_key_pem=vpriv)
    # No pinned trust anchor -> signed receipt cannot establish facts.
    assert rg.objective_facts_from_state(
        repo, visibility_receipt=receipt)["destination_class"] == "UNKNOWN"
    _write_store({"visibility": [vpub]})
    f2 = rg.objective_facts_from_state(
        repo, target_ref="refs/heads/p1", visibility_receipt=receipt)
    assert f2["destination_class"] == "OWNER_PRIVATE_REMOTE"
    assert f2["repository_visibility"] == "PRIVATE"
    bad = rg.make_visibility_receipt(
        remote_url_digest="x" * 64, repository_visibility="PUBLIC",
        remote_owner="OTHER", audience="PUBLIC", private_key_pem=vpriv)
    assert rg.objective_facts_from_state(
        repo, visibility_receipt=bad)["destination_class"] == "UNKNOWN"


def test_storyforge_boundary_unverified_vs_proven_post_boundary(tmp_path: Path):
    q = rg.qualify_storyforge_boundary([])
    assert q["status"] == "UNVERIFIED_CLAIM" and q["egress_allowed"] is False
    assert rg.post_boundary_gate(q)["egress_blocked"] is False
    doc = tmp_path / "evidence.txt"
    doc.write_text("no boundary token here", encoding="utf-8")
    assert rg.qualify_storyforge_boundary([doc])["status"] == "UNVERIFIED_CLAIM"
    doc2 = tmp_path / "post.json"
    doc2.write_text(json.dumps({"event": "POST_BOUNDARY_EVENT", "evidence_ref": "e1"}),
                    encoding="utf-8")
    q2 = rg.qualify_storyforge_boundary([doc, doc2])
    assert q2["status"] == "POST_BOUNDARY_EVENT" and q2["egress_allowed"] is False
    assert rg.post_boundary_gate(q2)["egress_blocked"] is True
    assert rg.qualify_storyforge_boundary([{"claim": "StoryForge crossed"}])["status"] == "UNVERIFIED_CLAIM"


def test_legacy_release_gate_r16_grant_path_is_disabled(tmp_path: Path):
    import sys
    from aes import release_gate_r16
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from r16_contract_helpers import make_release_workspace
    fx = make_release_workspace(tmp_path / "r16")
    fake_grant = {
        "authority": "OWNER", "grant_id": "forged-local-grant",
        "status": "GRANTED", "release_allowed": True,
        "release_scope": ["*"], "release_version": "1.1.2",
        "release_tag": "v1.1.2",
    }
    rec = release_gate_r16.evaluate_release_gate(
        fx["aes"], fx["workspace"], release_grant=fake_grant,
        claim_release=True, require_closure=False)
    assert rec["ok"] is False and rec["published"] is False
    assert rec["decision"] == "BLOCK"
    assert "LEGACY_RELEASE_GRANT_PATH_DISABLED_USE_R23_RELEASE_GATE" in rec["errors"]
    assert rec.get("legacy_release_grant_path") == "DISABLED_USE_R23_RELEASE_GATE"
