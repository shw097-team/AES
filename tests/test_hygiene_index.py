"""WP-07A safe hygiene index: inventory, duplicate report, dry-run and cleanup."""
import hashlib
from pathlib import Path

import pytest

from aes.r21 import governance as gov
from aes.r21.common import R21Error, seal, sha256_file, verify_seal, write_json


def _build_workspace(tmp_path):
    root = tmp_path / "ws"
    (root / "tracked").mkdir(parents=True)
    (root / "history").mkdir(parents=True)
    (root / "evidence").mkdir(parents=True)
    (root / "pinned").mkdir(parents=True)
    (root / "active").mkdir(parents=True)
    (root / "worktrees" / "copy-a").mkdir(parents=True)
    (root / "worktrees" / "copy-b").mkdir(parents=True)
    files = {
        "tracked/app.zip": b"TRACKED-ZIP-BYTES",
        "history/r14.zip": b"HISTORY-ZIP-R14",
        "history/r20.zip": b"HISTORY-ZIP-R20",
        "evidence/e1.zip": b"EVIDENCE-ZIP-BYTES",
        "pinned/fixture.bin": b"PINNED-FIXTURE-BYTES",
        "active/live.zip": b"ACTIVE-ZIP-BYTES",
        "worktrees/copy-a/build.zip": b"DUPLICATE-ZIP-CONTENT",
        "worktrees/copy-b/build.zip": b"DUPLICATE-ZIP-CONTENT",
        "worktrees/copy-a/report.json": b'{"same": true}',
        "worktrees/copy-b/report.json": b'{"same": true}',
    }
    for rel, data in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    entries = []
    for rel, data in files.items():
        entry = {"path": rel, "bytes": len(data), "zip": rel.endswith(".zip"),
                 "sha256": hashlib.sha256(data).hexdigest()}
        if rel.startswith("worktrees/copy-b/"):
            entry["regeneration_command"] = (
                "python scripts/rebuild_worktree_copy.py --target worktrees/copy-b")
        entries.append(entry)
    pinned_digest = sha256_file(root / "pinned" / "fixture.bin")
    tracked = ["tracked/app.zip"]
    protected = ["history/r14.zip", "history/r20.zip"]
    evidence = ["evidence/e1.zip"]
    pinned = {"pinned/fixture.bin": pinned_digest}
    active = ["active/live.zip"]
    return root, entries, tracked, protected, evidence, pinned, active


def _index(root, entries, tracked, protected, evidence, pinned, active, active_writers=0):
    return gov.build_hygiene_index(
        files=entries, root=root, tracked=tracked, protected=protected,
        evidence=evidence, pinned=list(pinned.keys()), active=active,
        active_writers=active_writers,
    )


def test_wp_wp_07a(tmp_path):
    root, entries, tracked, protected, evidence, pinned, active = _build_workspace(tmp_path)
    index = _index(root, entries, tracked, protected, evidence, pinned, active)
    verify_seal(index)
    by_path = {e["path"]: e for e in index["entries"]}
    assert by_path["tracked/app.zip"]["class"] == "TRACKED"
    assert by_path["history/r14.zip"]["class"] == "PROTECTED"
    assert by_path["evidence/e1.zip"]["class"] == "EVIDENCE"
    assert by_path["pinned/fixture.bin"]["class"] == "PROTECTED"
    assert by_path["pinned/fixture.bin"]["pinned"] is True
    assert by_path["active/live.zip"]["class"] == "ACTIVE"
    assert by_path["worktrees/copy-b/build.zip"]["class"] == "REGENERABLE"
    assert by_path["worktrees/copy-b/report.json"]["class"] == "REGENERABLE"
    assert by_path["worktrees/copy-b/build.zip"]["duplicate_of"] == "worktrees/copy-a/build.zip"
    # unique copy is kept, duplicate report lists content groups
    assert by_path["worktrees/copy-a/build.zip"]["class"] == "OTHER"
    assert len(index["duplicate_report"]) >= 2
    zip_counts = index["zip_count_by_class"]
    assert zip_counts["TRACKED"] == 1 and zip_counts["PROTECTED"] == 2
    assert zip_counts["EVIDENCE"] == 1 and zip_counts["REGENERABLE"] == 1

    # dry-run delete list contains zero tracked/historical/pinned/evidence paths
    dry = gov.hygiene_dry_run(index)
    assert dry["ok"] is True
    assert dry["invariant_tracked_in_delete_list"] == 0
    candidate_paths = {c["path"] for c in dry["candidates"]}
    assert candidate_paths == {
        "worktrees/copy-b/build.zip", "worktrees/copy-b/report.json"}
    for forbidden in ("tracked/app.zip", "history/r14.zip", "history/r20.zip",
                      "evidence/e1.zip", "pinned/fixture.bin", "active/live.zip"):
        assert forbidden not in candidate_paths
    assert all(c["sha256"] and c["regeneration_command"] for c in dry["candidates"])
    assert dry["metrics"]["dry_run_delete_count"] == 2
    assert dry["metrics"]["dry_run_delete_bytes"] > 0

    # active writer present at execution blocks all removal
    manifest_path = root / "CLEANUP-MANIFEST.json"
    redirect_path = root / "CLEANUP-REDIRECT.json"
    with pytest.raises(R21Error) as exc:
        gov.hygiene_execute(root, index, dry, active_writers=1,
                            manifest_path=manifest_path, redirect_path=redirect_path)
    assert exc.value.code == "ACTIVE_WRITER_EXISTS"
    assert (root / "worktrees/copy-b/build.zip").is_file()
    assert not manifest_path.exists()

    before_tracked = sha256_file(root / "tracked/app.zip")
    before_hist = sha256_file(root / "history/r14.zip")
    before_pinned = sha256_file(root / "pinned/fixture.bin")
    manifest = gov.hygiene_execute(
        root, index, dry, active_writers=0, manifest_path=manifest_path,
        redirect_path=redirect_path)
    assert manifest["kind"] == "AES_R21_HYGIENE_CLEANUP_MANIFEST"
    assert {r["path"] for r in manifest["removed"]} == candidate_paths
    for item in manifest["removed"]:
        assert item["sha256"] and item["regeneration_command"]
    assert not (root / "worktrees/copy-b/build.zip").exists()
    assert not (root / "worktrees/copy-b/report.json").exists()
    # kept copies, tracked/history/evidence/pinned untouched
    assert (root / "worktrees/copy-a/build.zip").is_file()
    assert (root / "tracked/app.zip").is_file()
    assert sha256_file(root / "tracked/app.zip") == before_tracked
    assert sha256_file(root / "history/r14.zip") == before_hist
    assert sha256_file(root / "pinned/fixture.bin") == before_pinned
    assert (root / "evidence/e1.zip").is_file()
    # manifest and redirect preserved
    assert manifest_path.is_file() and redirect_path.is_file()
    redirect = Path(redirect_path).read_text(encoding="utf-8")
    assert "worktrees/copy-b/build.zip" in redirect
    assert "worktrees/copy-a/build.zip" in redirect
    gov.validate_hygiene_manifest(manifest)
    # post-cleanup pinned fixtures still verify
    pinned_check = gov.verify_pinned_fixtures(root, pinned)
    assert pinned_check["ok"] is True
    assert pinned_check["pinned_paths_untouched"] == 1
    # metrics present
    for key in ("zip_count_by_class", "regenerable_bytes", "pinned_paths_untouched"):
        assert key in manifest["metrics"] and manifest["metrics"][key] is not None
    assert manifest["metrics"]["regenerable_bytes"] == sum(r["bytes"] for r in manifest["removed"])

    # active-writer index refuses to schedule candidates
    active_index = _index(root, entries, tracked, protected, evidence, pinned, active,
                          active_writers=1)
    active_dry = gov.hygiene_dry_run(active_index)
    assert active_dry["candidates"] == []
    assert any(r["reason"] == "ACTIVE_WRITER" for r in active_dry["refused"])

    # forced dry-run targeting a tracked path is refused (defense in depth)
    forged_dry = seal({
        "kind": "AES_R21_HYGIENE_DRY_RUN", "schema_version": 1,
        "index_digest": index["digest"],
        "candidates": [{"path": "tracked/app.zip", "sha256": before_tracked,
                        "bytes": 10, "duplicate_of": "worktrees/copy-a/build.zip",
                        "regeneration_command": "echo rebuild"}],
    })
    refused_manifest = gov.hygiene_execute(
        root, index, forged_dry, active_writers=0,
        manifest_path=root / "forged-manifest.json",
        redirect_path=root / "forged-redirect.json")
    assert refused_manifest["removed"] == []
    assert (root / "tracked/app.zip").is_file()
    assert any(r["reason"] == "NOT_REGENERABLE_IN_INDEX"
               for r in refused_manifest["refused"])

    # tampered manifest/index/dry-run fail closed
    with pytest.raises(R21Error):
        gov.validate_hygiene_manifest(dict(manifest, removed=[]))
    bad_index = dict(index)
    bad_index["active_writers"] = 0
    bad_index["entries"] = []
    with pytest.raises(R21Error):
        gov.hygiene_dry_run(bad_index)
    write_json(tmp_path / "manifest-copy.json", manifest)


def test_ac_aes_416(tmp_path):
    root, entries, tracked, protected, evidence, pinned, active = _build_workspace(tmp_path)
    index = _index(root, entries, tracked, protected, evidence, pinned, active)
    classes = {e["path"]: e["class"] for e in index["entries"]}
    # inventory shows protected vs candidate classes
    assert classes["tracked/app.zip"] == "TRACKED"
    assert classes["history/r14.zip"] == "PROTECTED"
    assert classes["evidence/e1.zip"] == "EVIDENCE"
    assert classes["pinned/fixture.bin"] == "PROTECTED"
    assert classes["worktrees/copy-b/report.json"] == "REGENERABLE"
    assert index["zip_count_by_class"]["TRACKED"] == 1
    assert index["zip_count_by_class"]["REGENERABLE"] == 1
    # dry-run delete list has zero tracked/historical paths
    dry = gov.hygiene_dry_run(index)
    for candidate in dry["candidates"]:
        assert classes[candidate["path"]] == "REGENERABLE"
        assert candidate["path"] not in tracked and candidate["path"] not in protected
        assert candidate["path"] not in evidence and candidate["path"] not in pinned
        assert candidate["sha256"] and candidate["regeneration_command"]
    assert dry["invariant_tracked_in_delete_list"] == 0
    # only non-tracked regenerable non-evidence copies cleaned after dry-run + active-writer=0
    manifest_path = root / "manifest.json"
    redirect_path = root / "redirect.json"
    with pytest.raises(R21Error):
        gov.hygiene_execute(root, index, dry, active_writers=2,
                            manifest_path=manifest_path, redirect_path=redirect_path)
    manifest = gov.hygiene_execute(root, index, dry, active_writers=0,
                                   manifest_path=manifest_path, redirect_path=redirect_path)
    assert all("regeneration_command" in r and len(r["sha256"]) == 64
               for r in manifest["removed"])
    assert manifest["metrics"]["regenerable_bytes"] > 0
    # preserve manifest/redirect and unique/tracked/history/evidence copies
    assert manifest_path.is_file() and redirect_path.is_file()
    assert (root / "worktrees/copy-a/build.zip").is_file()
    assert (root / "tracked/app.zip").is_file()
    assert (root / "history/r20.zip").is_file()
    assert (root / "evidence/e1.zip").is_file()
    # post-cleanup pinned fixtures still verify
    post = gov.verify_pinned_fixtures(root, pinned)
    assert post["ok"] is True
    assert post["pinned_paths_untouched"] == 1
    assert manifest["metrics"]["pinned_paths_untouched"] == 1
    assert manifest["metrics"]["zip_count_by_class"]["PROTECTED"] == 2
    gov.validate_hygiene_manifest(manifest)
    verify_seal(manifest)
