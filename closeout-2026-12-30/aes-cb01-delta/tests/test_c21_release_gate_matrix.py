"""卡21 PATCH_BASE second production entry: release_gate_pev3 matrix.

Covers branch/tag/force/merge/release × visibility PUBLIC/PRIVATE/UNKNOWN/MISSING
using a real git repo, pinned test trust store and signed receipts.
"""
from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

import pytest

from aes.r23 import release_gate_pev3 as rg
from aes.r23 import signing
from aes.r23 import trust_anchors

NOW = "2026-12-28T00:00:00Z"
ORIGIN = "https://github.com/shw097-team/AES.git"
VARIANTS = ("branch", "tag", "force", "merge", "release")
VISIBILITIES = ("PUBLIC", "PRIVATE", "UNKNOWN", "MISSING")


def _git(root: Path, *args: str) -> str:
    cp = subprocess.run(
        ["git", "-c", f"safe.directory={root.resolve()}", "-C", str(root), *args],
        capture_output=True, text=True, encoding="utf-8")
    assert cp.returncode == 0, cp.stderr
    return cp.stdout.strip()


@pytest.fixture
def gate_env(tmp_path: Path, monkeypatch):
    anchors = tmp_path / "anchors"
    anchors.mkdir()
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", anchors)

    opriv, opub = signing.generate_keypair_pem()
    rpriv, rpub = signing.generate_keypair_pem()
    vpriv, vpub = signing.generate_keypair_pem()
    fpriv, fpub = signing.generate_keypair_pem()
    roles = {
        "owner": [{"key_id": "owner-0", "public_key_pem": opub}],
        "visibility": [{"key_id": "visibility-0", "public_key_pem": vpub}],
        "readback": [{"key_id": "readback-0", "public_key_pem": rpub}],
        "facts": [{"key_id": "facts-0", "public_key_pem": fpub}],
    }
    trust_anchors.write_pinned_json("release-trust-store.json", {
        "schema_version": 1,
        "kind": "AES_PEV3_RELEASE_TRUST_STORE",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "keys": roles,
    })

    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "test@example.invalid")
    _git(root, "config", "user.name", "test")
    (root / "README.md").write_text("demo\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    _git(root, "branch", "-M", "main")
    _git(root, "branch", "p1-work")
    _git(root, "tag", "v1")
    _git(root, "remote", "add", "origin", ORIGIN)
    commit = _git(root, "rev-parse", "HEAD")
    return {
        "root": root, "commit": commit,
        "opriv": opriv, "rpriv": rpriv, "vpriv": vpriv, "fpriv": fpriv,
        "origin_digest": hashlib.sha256(ORIGIN.encode()).hexdigest(),
    }


def _vis(env, visibility: str):
    if visibility in ("UNKNOWN", "MISSING"):
        return None
    if visibility == "PUBLIC":
        return rg.make_visibility_receipt(
            remote_url_digest=env["origin_digest"],
            repository_visibility="PUBLIC", remote_owner="OTHER",
            audience="PUBLIC", private_key_pem=env["vpriv"])
    return rg.make_visibility_receipt(
        remote_url_digest=env["origin_digest"],
        repository_visibility="PRIVATE", remote_owner="OWNER",
        audience="OWNER_ONLY", private_key_pem=env["vpriv"])


def test_release_gate_visibility_variant_matrix(gate_env):
    env = gate_env
    root = env["root"]
    commit = env["commit"]
    for variant in VARIANTS:
        target_ref = {
            "branch": "refs/heads/p1-work",
            "tag": "v1",
            "force": "refs/heads/p1-work",
            "merge": "refs/heads/main",
            "release": "refs/heads/main",
        }[variant]
        facts_receipt = rg.make_facts_receipt(
            root, target_ref=target_ref, target_commit=commit,
            is_release_artifact=(variant == "release"),
            data_classification="PRIVATE", reversibility="REVERSIBLE",
            secret_scan_clean=True, private_key_pem=env["fpriv"])
        resolved_ref = {
            "tag": "refs/tags/v1",
        }.get(variant, target_ref)
        readback = rg.make_readback_receipt(
            ref=resolved_ref, commit=commit,
            remote_url_digest=env["origin_digest"],
            private_key_pem=env["rpriv"])
        for visibility in VISIBILITIES:
            vis = _vis(env, visibility)
            res = rg.evaluate_release_action(
                root, target_ref=target_ref, target_commit=commit,
                target_kind="PUSH", visibility_receipt=vis,
                facts_receipt=facts_receipt, readback=readback,
                force=(variant == "force"), now=NOW,
            )
            key = (variant, visibility)
            if key == ("branch", "PRIVATE"):
                assert res["verdict"] == "ALLOW_AUTO_PRIVATE_REMOTE", (key, res)
                assert res["published"] is True
            else:
                assert res["verdict"] not in (
                    "ALLOW_AUTO_PRIVATE_REMOTE", "ALLOW_OWNER_GRANTED_RELEASE",
                ), (key, res)
                assert res["published"] is False, (key, res)
                if visibility in ("UNKNOWN", "MISSING"):
                    assert "OBJECTIVE_FACT_UNKNOWN:repository_visibility" in res["errors"], (key, res)
                if variant == "force" and visibility == "PRIVATE":
                    assert "FORCE_PUSH_FORBIDDEN" in res["errors"], (key, res)
                if visibility == "PUBLIC":
                    assert res["verdict"] == "ESCALATE_OWNER_GRANT_REQUIRED", (key, res)
                if variant in ("tag", "merge", "release") and visibility == "PRIVATE":
                    assert res["verdict"] == "ESCALATE_OWNER_GRANT_REQUIRED", (key, res)


def test_release_gate_rejects_tampered_self_filled_private_visibility_receipt(gate_env):
    env = gate_env
    public_vis = _vis(env, "PUBLIC")
    forged = dict(public_vis)
    # Caller tries to rewrite actual PUBLIC receipt to self-filled PRIVATE
    # without the pinned signer.
    forged["repository_visibility"] = "PRIVATE"
    forged["remote_owner"] = "OWNER"
    forged["audience"] = "OWNER_ONLY"
    facts_receipt = rg.make_facts_receipt(
        env["root"], target_ref="refs/heads/p1-work",
        target_commit=env["commit"], data_classification="PRIVATE",
        reversibility="REVERSIBLE", secret_scan_clean=True,
        private_key_pem=env["fpriv"])
    rb = rg.make_readback_receipt(
        ref="refs/heads/p1-work", commit=env["commit"],
        remote_url_digest=env["origin_digest"],
        private_key_pem=env["rpriv"])
    res = rg.evaluate_release_action(
        env["root"], target_ref="refs/heads/p1-work",
        target_commit=env["commit"], visibility_receipt=forged,
        facts_receipt=facts_receipt, readback=rb, now=NOW,
    )
    assert res["verdict"] != "ALLOW_AUTO_PRIVATE_REMOTE"
    assert res["published"] is False
    assert "OBJECTIVE_FACT_UNKNOWN:repository_visibility" in res["errors"]
