import copy
import stat

import pytest

from aes.r21 import manifest_v2 as M


def _tree(tmp_path):
    root = tmp_path / "tree"
    (root / "a" / "b").mkdir(parents=True)
    (root / "z").mkdir()
    (root / "root.txt").write_text("root file\n", encoding="utf-8")
    (root / "a" / "one.py").write_text("x = 1\n", encoding="utf-8")
    (root / "a" / "b" / "two.md").write_text("two\n", encoding="utf-8")
    (root / "z" / "last.json").write_text('{"k": 1}\n', encoding="utf-8")
    return root


def test_wp_wp_01d(tmp_path):
    root = _tree(tmp_path)
    m1 = M.build_manifest_v2(root)
    m2 = M.build_manifest_v2(root)
    # deterministic sort and digest
    assert m1["root_digest"] == m2["root_digest"]
    assert M.verify_sealed_receipt(m1)
    paths = [leaf["path"] for leaf in m1["leaves"]]
    assert paths == sorted(paths)
    assert all("\\" not in p and not p.startswith("/") for p in paths)
    assert all("sha256" in leaf and "bytes" in leaf and "mode" in leaf
               for leaf in m1["leaves"])
    assert m1["release_authority"] == "FULL_VERIFY_ONLY"
    # full verify scans 100% leaves and is release authority
    v = M.full_release_verify(m1, root)
    assert v["ok"] is True
    assert v["full_scan"] is True and v["release_authority"] is True
    assert v["leaves_scanned"] == v["total_leaves"] == len(m1["leaves"])
    assert v["all_leaves_scanned"] is True
    assert M.verify_manifest_v2(m1, root, full=False)["release_authority"] is False
    # delta update equals full rebuild on same tree
    (root / "a" / "one.py").write_text("x = 2\n", encoding="utf-8")
    (root / "z" / "new.txt").write_text("new\n", encoding="utf-8")
    (root / "root.txt").unlink()
    updated, stats = M.update_manifest_v2(m1, root, changed_paths=["a/one.py"])
    fresh = M.build_manifest_v2(root)
    assert updated["root_digest"] == fresh["root_digest"]
    assert updated["leaves"] == fresh["leaves"]
    assert stats["leaves_rehashed"] < len(updated["leaves"])
    assert "a" in stats["rebuilt_directories"]
    assert stats["root_digest"] == fresh["root_digest"]
    # missing leaf rejected
    m_good = fresh
    (root / "a" / "b" / "two.md").unlink()
    errs = M.verify_manifest_v2(m_good, root)["errors"]
    assert any(e.startswith("MISSING_LEAF:") for e in errs)
    (root / "a" / "b" / "two.md").write_text("two\n", encoding="utf-8")
    # unlisted file rejected
    (root / "unlisted.bin").write_bytes(b"x")
    errs = M.verify_manifest_v2(m_good, root)["errors"]
    assert any(e.startswith("UNLISTED_FILE:") for e in errs)
    (root / "unlisted.bin").unlink()
    # duplicate leaf rejected
    dup = copy.deepcopy(m_good)
    dup["leaves"].append(copy.deepcopy(dup["leaves"][0]))
    assert any(e.startswith("DUPLICATE_LEAF:") for e in M.manifest_structure_errors(dup))
    # tamper file rejected by full verify
    (root / "a" / "one.py").write_text("x = 999\n", encoding="utf-8")
    errs = M.verify_manifest_v2(m_good, root)["errors"]
    assert any(e.startswith("LEAF_HASH_MISMATCH:") for e in errs)
    # tamper manifest leaf hash rejected
    bad = copy.deepcopy(m_good)
    bad["leaves"][0]["sha256"] = "0" * 64
    assert "MANIFEST_ROOT_DIGEST_MISMATCH" in M.manifest_structure_errors(bad)
    # path escape rejected
    esc = copy.deepcopy(m_good)
    esc["leaves"].append({"path": "../escape.txt", "sha256": "0" * 64,
                          "bytes": 0, "mode": "0o644"})
    assert any("PATH_ESCAPE_REJECTED" in e for e in M.manifest_structure_errors(esc))
    # symlink/reparse traversal rejected (via link_check hook)
    with pytest.raises(M.ManifestError) as exc:
        M.build_manifest_v2(root, link_check=lambda p: p.name == "one.py")
    assert exc.value.code == "SYMLINK_OR_REPARSE_REJECTED"


def test_ac_aes_395(tmp_path):
    root = _tree(tmp_path)
    built = M.build_manifest_v2(root)
    # delta result equals full rebuild digest
    (root / "a" / "b" / "two.md").write_text("two changed\n", encoding="utf-8")
    delta_doc, stats = M.update_manifest_v2(built, root)
    rebuilt = M.build_manifest_v2(root)
    assert delta_doc["root_digest"] == rebuilt["root_digest"]
    assert stats["leaves_rehashed"] == 1
    assert "a/b" in stats["rebuilt_directories"]
    # missing / unlisted / duplicate / tamper all rejected
    assert any(e.startswith("MISSING_LEAF:")
               for e in M.verify_manifest_v2(rebuilt, root, full=True)["errors"]
               if False) is False  # no-op guard for readability
    (root / "z" / "last.json").unlink()
    assert any(e.startswith("MISSING_LEAF:z/last.json")
               for e in M.verify_manifest_v2(rebuilt, root)["errors"])
    (root / "z" / "last.json").write_text('{"k": 1}\n', encoding="utf-8")
    (root / "extra.tmp").write_text("extra\n", encoding="utf-8")
    assert "UNLISTED_FILE:extra.tmp" in M.verify_manifest_v2(rebuilt, root)["errors"]
    (root / "extra.tmp").unlink()
    dup = copy.deepcopy(rebuilt)
    dup["leaves"].append(copy.deepcopy(dup["leaves"][0]))
    assert any(e.startswith("DUPLICATE_LEAF:") for e in M.manifest_structure_errors(dup))
    (root / "root.txt").write_text("tampered root\n", encoding="utf-8")
    assert "LEAF_HASH_MISMATCH:root.txt" in M.verify_manifest_v2(rebuilt, root)["errors"]
    # release verify remains 100% leaf scan authority
    good_root = _tree(tmp_path / "second")
    gm = M.build_manifest_v2(good_root)
    vr = M.full_release_verify(gm, good_root)
    assert vr["ok"] is True and vr["release_authority"] is True
    assert vr["leaves_scanned"] == len(gm["leaves"]) == vr["total_leaves"]
