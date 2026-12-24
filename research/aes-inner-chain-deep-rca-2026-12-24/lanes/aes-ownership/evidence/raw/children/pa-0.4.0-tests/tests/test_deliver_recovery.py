"""Install/rollback must protect the last good copy (LKG) and fail closed."""
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pa_ases.deliver import (build_dist, content_dist_digest, install, rollback,  # noqa: E402
                             verify_install)
from pa_ases.util import PaAsesError, canonical_json  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def _manifest(dist: Path) -> dict:
    """Read a dist manifest as the bytes were written (UTF-8, never the locale).

    On a cp950 host the default text encoding cannot decode the Chinese
    product name in this file, so the suite used to pass only under
    PYTHONUTF8=1.  Every read here is explicit.
    """
    return json.loads((dist / "dist-manifest.json").read_text(encoding="utf-8"))


def _mutate(dist: Path, tag: str) -> Path:
    target = dist / "core" / "manifest.json"
    target.write_bytes(target.read_bytes() + tag.encode("utf-8"))
    manifest = json.loads((dist / "dist-manifest.json").read_text(encoding="utf-8"))
    for item in manifest["files"]:
        if item["path"] == "core/manifest.json":
            item["sha256"] = hashlib.sha256(target.read_bytes()).hexdigest()
    if "content_digest" in manifest:
        manifest["content_digest"] = content_dist_digest(manifest)
    body = {k: v for k, v in manifest.items() if k != "dist_digest"}
    manifest["dist_digest"] = hashlib.sha256(
        canonical_json(body).encode("utf-8")).hexdigest()
    (dist / "dist-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return dist


@pytest.fixture()
def two_dists(tmp_path):
    d1 = tmp_path / "d1"
    d2 = tmp_path / "d2"
    build_dist(ROOT, d1)
    build_dist(ROOT, d2)
    _mutate(d2, "v2\n")
    return d1, d2


def _digest(dist):
    return _manifest(dist)["dist_digest"]


def test_reinstall_same_digest_keeps_the_lkg(tmp_path, two_dists):
    d1, d2 = two_dists
    home = tmp_path / "home"
    install(d1, home)
    install(d2, home)
    receipt = install(d2, home)
    assert receipt["same_digest_reinstall"] is True
    lkg = tmp_path / "home.lkg"
    assert lkg.is_dir() and verify_install(lkg)["ok"]
    assert _manifest(lkg)["dist_digest"] == _digest(d1)
    assert rollback(home)["dist_digest"] == _digest(d1)


def test_corrupt_dest_does_not_destroy_the_good_lkg(tmp_path, two_dists):
    d1, d2 = two_dists
    home = tmp_path / "home"
    install(d1, home)
    install(d2, home)
    member = home / "core" / "manifest.json"
    member.write_bytes(member.read_bytes() + b"CORRUPT")
    install(d2, home)
    lkg = tmp_path / "home.lkg"
    assert lkg.is_dir()
    assert _manifest(lkg)["dist_digest"] == _digest(d1)
    assert rollback(home)["dist_digest"] == _digest(d1)


def test_rollback_refuses_an_invalid_lkg_and_keeps_the_working_tree(tmp_path, two_dists):
    d1, d2 = two_dists
    home = tmp_path / "home"
    install(d1, home)
    install(d2, home)
    lkg_manifest = tmp_path / "home.lkg" / "dist-manifest.json"
    lkg_manifest.write_text("{", encoding="utf-8")
    with pytest.raises(PaAsesError) as exc:
        rollback(home)
    assert "LKG_INVALID" in str(exc.value)
    assert verify_install(home)["ok"]
    assert _manifest(home)["dist_digest"] == _digest(d2)


def test_rollback_recovers_the_interrupted_install_window(tmp_path, two_dists):
    d1, _ = two_dists
    home = tmp_path / "home"
    install(d1, home)
    # Simulate the crash between "dest -> lkg" and "staging -> dest".
    os.replace(home, tmp_path / "home.lkg")
    assert not home.exists()
    out = rollback(home)
    assert out["recovered_interrupted_install"] is True
    assert verify_install(home)["ok"]
    assert out["dist_digest"] == _digest(d1)


def test_install_refuses_an_undeclared_member(tmp_path, two_dists):
    d1, _ = two_dists
    (d1 / "extra.ps1").write_text("x", encoding="utf-8")
    with pytest.raises(PaAsesError) as exc:
        install(d1, tmp_path / "home")
    assert "UNEXPECTED_MEMBER" in str(exc.value)


def test_full_install_requires_a_final_phase_gate(tmp_path):
    dist = tmp_path / "d"
    commit = "a" * 40
    build_dist(ROOT, dist, commit)
    gate = {"verdict": "ADMIT", "releasable": True, "subject": commit,
            "phase": "PRE_CHECK", "scope": "product-x"}
    with pytest.raises(PaAsesError) as exc:
        install(dist, tmp_path / "home", release_gate=gate, release_class="full")
    assert "RELEASE_GATE_PHASE" in str(exc.value)


def _gate(commit, dist_digest, *, release_class="full", scope="product-r312-full",
          phase="FINAL", kind="RELEASE_GATE_VERDICT", prequal=True,
          evaluated_at=None, max_age_hours=72):
    gate = {
        "schema_version": 1,
        "kind": kind,
        "subject": commit,
        "phase": phase,
        "scope": scope,
        "release_class": release_class,
        "dist_digest": dist_digest,
        "evaluated_at": evaluated_at or datetime.now(timezone.utc).isoformat(),
        "max_age_hours": max_age_hours,
        "verdict": "ADMIT",
        "releasable": True,
    }
    if prequal:
        gate["full_prequal"] = {"cases": 291, "case_set_sha256": "f" * 64}
    body = {k: v for k, v in gate.items() if k != "gate_digest"}
    gate["gate_digest"] = hashlib.sha256(
        canonical_json(body).encode("utf-8")).hexdigest()
    return gate


def test_install_refuses_a_hand_written_final_gate(tmp_path):
    """A JSON file that merely says FINAL/ADMIT must not mint a formal install."""
    dist = tmp_path / "d"
    commit = "b" * 40
    build_dist(ROOT, dist, commit)
    forged = {"phase": "FINAL", "verdict": "ADMIT", "releasable": True,
              "subject": commit, "scope": "thin-226"}
    with pytest.raises(PaAsesError) as exc:
        install(dist, tmp_path / "home", release_gate=forged, release_class="full")
    assert exc.value.code == "RELEASE_GATE_KIND"
    assert not (tmp_path / "home").exists()


def test_install_refuses_a_scoped_gate_used_as_full(tmp_path):
    dist = tmp_path / "d"
    commit = "c" * 40
    manifest = build_dist(ROOT, dist, commit)
    gate = _gate(commit, manifest["dist_digest"], release_class="scoped",
                 scope="thin-226")
    with pytest.raises(PaAsesError) as exc:
        install(dist, tmp_path / "home", release_gate=gate, release_class="full")
    assert exc.value.code == "RELEASE_GATE_CLASS_MISMATCH"


def test_install_binds_the_gate_to_this_distribution(tmp_path):
    dist = tmp_path / "d"
    commit = "d" * 40
    build_dist(ROOT, dist, commit)
    gate = _gate(commit, "0" * 64)
    with pytest.raises(PaAsesError) as exc:
        install(dist, tmp_path / "home", release_gate=gate, release_class="full")
    assert exc.value.code == "RELEASE_GATE_DIST_MISMATCH"


def test_install_refuses_a_full_gate_without_the_291_prequal(tmp_path):
    dist = tmp_path / "d"
    commit = "e" * 40
    manifest = build_dist(ROOT, dist, commit)
    gate = _gate(commit, manifest["dist_digest"], prequal=False)
    with pytest.raises(PaAsesError) as exc:
        install(dist, tmp_path / "home", release_gate=gate, release_class="full")
    assert exc.value.code == "RELEASE_GATE_FULL_UNPROVEN"


def test_install_refuses_a_stale_gate(tmp_path):
    dist = tmp_path / "d"
    commit = "2" * 40
    manifest = build_dist(ROOT, dist, commit)
    old = (datetime.now(timezone.utc) - timedelta(hours=100)).isoformat()
    gate = _gate(commit, manifest["dist_digest"], evaluated_at=old)
    with pytest.raises(PaAsesError) as exc:
        install(dist, tmp_path / "home", release_gate=gate, release_class="full")
    assert exc.value.code == "RELEASE_GATE_STALE"


def test_install_refuses_a_gate_from_the_future(tmp_path):
    dist = tmp_path / "d"
    commit = "3" * 40
    manifest = build_dist(ROOT, dist, commit)
    future = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
    gate = _gate(commit, manifest["dist_digest"], evaluated_at=future)
    with pytest.raises(PaAsesError) as exc:
        install(dist, tmp_path / "home", release_gate=gate, release_class="full")
    assert exc.value.code == "RELEASE_GATE_FROM_THE_FUTURE"


def test_install_refuses_a_gate_without_a_freshness_bound(tmp_path):
    dist = tmp_path / "d"
    commit = "4" * 40
    manifest = build_dist(ROOT, dist, commit)
    gate = _gate(commit, manifest["dist_digest"], max_age_hours=None)
    with pytest.raises(PaAsesError) as exc:
        install(dist, tmp_path / "home", release_gate=gate, release_class="full")
    assert exc.value.code == "RELEASE_GATE_FRESHNESS_UNBOUND"


def test_install_refuses_a_gate_edited_after_sealing(tmp_path):
    dist = tmp_path / "d"
    commit = "f" * 40
    manifest = build_dist(ROOT, dist, commit)
    gate = _gate(commit, manifest["dist_digest"])
    gate["scope"] = "thin-226"
    with pytest.raises(PaAsesError) as exc:
        install(dist, tmp_path / "home", release_gate=gate, release_class="full")
    assert exc.value.code == "RELEASE_GATE_UNSEALED"


def test_install_accepts_a_sealed_full_gate_for_this_distribution(tmp_path):
    dist = tmp_path / "d"
    commit = "1" * 40
    manifest = build_dist(ROOT, dist, commit)
    gate = _gate(commit, manifest["dist_digest"])
    receipt = install(dist, tmp_path / "home", release_gate=gate, release_class="full")
    assert receipt["formal"] is True
    assert receipt["release_class"] == "full"
    assert receipt["gate_digest"] == gate["gate_digest"]
    assert receipt["gate_dist_digest"] == manifest["dist_digest"]


def test_install_refuses_a_member_that_escapes_the_tree(tmp_path):
    """A member path may not resolve to a sibling file outside the install."""
    dist = tmp_path / "dist"
    build_dist(ROOT, dist)
    victim = tmp_path / "victim.txt"
    victim.write_text("outside", encoding="utf-8")
    manifest = json.loads((dist / "dist-manifest.json").read_text(encoding="utf-8"))
    manifest["files"].append({
        "path": "../victim.txt",
        "sha256": hashlib.sha256(victim.read_bytes()).hexdigest(),
        "bytes": victim.stat().st_size})
    body = {k: v for k, v in manifest.items() if k != "dist_digest"}
    manifest["dist_digest"] = hashlib.sha256(
        canonical_json(body).encode("utf-8")).hexdigest()
    (dist / "dist-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(PaAsesError) as exc:
        install(dist, tmp_path / "home")
    assert exc.value.code == "UNSAFE_MEMBER_PATH"
    assert not (tmp_path / "home").exists()


def test_verify_install_reports_an_escaping_member_instead_of_ok(tmp_path):
    """The verifier must not certify a tree by reading a sibling of it."""
    dest = tmp_path / "home"
    dest.mkdir()
    victim = tmp_path / "victim.txt"
    victim.write_text("outside", encoding="utf-8")
    manifest = {"schema_version": 1, "product": "x", "version": "0.1.0",
                "files": [{"path": "../victim.txt",
                           "sha256": hashlib.sha256(victim.read_bytes()).hexdigest(),
                           "bytes": victim.stat().st_size}]}
    manifest["dist_digest"] = hashlib.sha256(
        canonical_json(manifest).encode("utf-8")).hexdigest()
    (dest / "dist-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    out = verify_install(dest)
    assert out["ok"] is False
    assert out["problem"] == "UNSAFE_MEMBER_PATH"


def test_build_refuses_to_replace_an_unrelated_directory(tmp_path):
    """--out is not a licence to delete whatever it names."""
    important = tmp_path / "important"
    important.mkdir()
    note = important / "notes.txt"
    note.write_text("user data", encoding="utf-8")
    with pytest.raises(PaAsesError) as exc:
        build_dist(ROOT, important)
    assert exc.value.code == "NOT_A_DISTRIBUTION"
    assert note.read_text(encoding="utf-8") == "user data"


def test_build_allows_replacing_a_previous_distribution(tmp_path):
    dist = tmp_path / "d"
    first = build_dist(ROOT, dist)
    second = build_dist(ROOT, dist)
    assert first["content_digest"] == second["content_digest"]
    assert (dist / "dist-manifest.json").is_file()


def test_build_refuses_a_protected_target():
    with pytest.raises(PaAsesError) as exc:
        build_dist(ROOT, Path.home())
    assert exc.value.code == "PROTECTED_PATH"


def test_install_refuses_a_directory_that_is_not_an_install(tmp_path):
    dist = tmp_path / "dist"
    build_dist(ROOT, dist)
    important = tmp_path / "important"
    important.mkdir()
    note = important / "notes.txt"
    note.write_text("user data", encoding="utf-8")
    with pytest.raises(PaAsesError) as exc:
        install(dist, important)
    assert exc.value.code == "NOT_A_DISTRIBUTION"
    assert note.read_text(encoding="utf-8") == "user data"


def test_same_digest_repair_never_creates_a_fake_lkg(tmp_path):
    """Re-installing to repair a damaged tree must not bless the damage."""
    dist = tmp_path / "dist"
    build_dist(ROOT, dist)
    home = tmp_path / "home"
    install(dist, home)
    member = home / "core" / "manifest.json"
    member.write_bytes(member.read_bytes() + b"CORRUPT")
    receipt = install(dist, home)
    assert receipt["same_digest_reinstall"] is False
    assert not (tmp_path / "home.lkg").exists()
    assert verify_install(home)["ok"]
    assert list(tmp_path.glob("home.corrupt-*"))


def test_repair_reinstall_keeps_the_real_lkg(tmp_path, two_dists):
    d1, d2 = two_dists
    home = tmp_path / "home"
    install(d1, home)
    install(d2, home)
    member = home / "core" / "manifest.json"
    member.write_bytes(member.read_bytes() + b"CORRUPT")
    install(d2, home)
    assert verify_install(home)["ok"]
    assert verify_install(tmp_path / "home.lkg")["ok"]
    assert rollback(home)["dist_digest"] == _digest(d1)
