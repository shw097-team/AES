import subprocess
from pathlib import Path

import pytest

from aes import delegation
from aes.orchestration import AESError, canonical_digest


def git(cwd, *args):
    p = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, timeout=30)
    assert p.returncode == 0, f"git {args} failed: {p.stderr}"
    return p.stdout.strip()


def make_repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init")
    git(repo, "config", "user.email", "test@example.invalid")
    git(repo, "config", "user.name", "AES Test")
    (repo / "README.md").write_text("base\n", encoding="utf-8")
    git(repo, "add", "README.md")
    git(repo, "commit", "-m", "base")
    base = git(repo, "rev-parse", "HEAD")
    for n in (1, 2):
        git(repo, "worktree", "add", "-b", f"lane-{n}", str(tmp_path / f"wt-{n}"), base)
    return repo, base


def delegation_receipt(did, child, lane, wt, start, end, scope, base, *,
                       evidence_class="HOST_RAW_VERIFIED_LOCAL"):
    r = {
        "schema_version": 1, "kind": "DELEGATION_RECEIPT", "delegation_id": did,
        "mission_id": "m", "plan_id": "p", "plan_revision": 1, "plan_digest": "1" * 64,
        "ticket_id": f"t-{did}", "lane_id": lane, "task_id": did,
        "parent_agent_id": "main", "child_agent_id": child,
        "started_at": start, "ended_at": end,
        "worktree_path": str(wt), "base_commit": base, "head_commit": base,
        "write_scope": [scope], "output_digest": "2" * 64,
        "verification_refs": [{"verification_id": f"v-{did}", "event_id": f"e-{did}"}],
        "evidence_class": evidence_class,
        "host_authenticity_verified": False, "claim_ceiling": "TEST_ENV_ONLY_NOT_ATTESTATION",
        "status": "ACTIVE", "created_at": start,
    }
    r["digest"] = canonical_digest(r)
    return r


def test_real_worktree_parallelism_and_negative(tmp_path):
    repo, base = make_repo(tmp_path)
    d1 = delegation_receipt(
        "d1", "child-1", "lane-1", tmp_path / "wt-1",
        "2026-12-20T01:00:00Z", "2026-12-20T01:00:10Z", "src/a", base)
    d2 = delegation_receipt(
        "d2", "child-2", "lane-2", tmp_path / "wt-2",
        "2026-12-20T01:00:02Z", "2026-12-20T01:00:12Z", "src/b", base)
    res = delegation.verify_native_parallelism([d1, d2], check_git=True)
    assert res["ok"] is True and res["child_count"] == 2
    assert res["overlap_seconds"] == 8.0
    # worktree inspection checks path, base ancestry and write scope
    info = delegation.inspect_worktree(tmp_path / "wt-1", base_commit=base,
                                       head_commit=base, write_scope=["src/a"])
    assert info["ok"] is True and info["head_commit"] == base
    (tmp_path / "wt-1" / "evil.txt").write_text("outside scope", encoding="utf-8")
    with pytest.raises(AESError) as e:
        delegation.inspect_worktree(tmp_path / "wt-1", base_commit=base,
                                    write_scope=["src/a"])
    assert e.value.code == "WORKTREE_SCOPE_VIOLATION"
    # sequential overlap zero rejected
    d2_seq = delegation_receipt(
        "d2", "child-2", "lane-2", tmp_path / "wt-2",
        "2026-12-20T01:00:10Z", "2026-12-20T01:00:12Z", "src/b", base)
    with pytest.raises(AESError) as e:
        delegation.verify_native_parallelism([d1, d2_seq])
    assert e.value.code == "PARALLEL_NO_TIME_OVERLAP"
    # same child id rejected
    d2_same_child = dict(d2, child_agent_id="child-1")
    d2_same_child.pop("digest")
    d2_same_child["digest"] = canonical_digest(d2_same_child)
    with pytest.raises(AESError) as e:
        delegation.verify_native_parallelism([d1, d2_same_child])
    assert e.value.code == "PARALLEL_CHILDREN_REQUIRED"
    # cooperative evidence rejected in strict threshold
    d2_coop = delegation_receipt(
        "d2", "child-2", "lane-2", tmp_path / "wt-2",
        "2026-12-20T01:00:02Z", "2026-12-20T01:00:12Z", "src/b", base,
        evidence_class="COOPERATIVE_OBSERVATION")
    with pytest.raises(AESError) as e:
        delegation.verify_native_parallelism([d1, d2_coop])
    assert e.value.code == "PARALLEL_RAW_REQUIRED"
    # overlapping scope rejected
    d2_overlap = delegation_receipt(
        "d2", "child-2", "lane-2", tmp_path / "wt-2",
        "2026-12-20T01:00:02Z", "2026-12-20T01:00:12Z", "src/a", base)
    with pytest.raises(AESError) as e:
        delegation.verify_native_parallelism([d1, d2_overlap])
    assert e.value.code == "PARALLEL_SCOPE_OVERLAP"
