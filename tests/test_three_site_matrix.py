"""WP-05A three-site release and legacy verification matrix."""
import hashlib

import pytest

from aes.r21 import governance as gov
from aes.r21.common import R21Error, seal, verify_seal, write_json


def _all_pass(over=None):
    results = {
        mid: {"status": "PASS",
              "receipt_digest": hashlib.sha256(("receipt:" + mid).encode()).hexdigest()}
        for mid in gov.ALL_MEMBER_IDS
    }
    if over:
        results.update(over)
    return results


def _site(site, **over):
    meta = dict(host=f"host-{site}", commit="c" * 40, tree="t" * 40,
                version="1.1.2", date="2026-12-27")
    meta.update(over)
    return gov.record_site_receipt(site, results=_all_pass(), **meta)


def test_wp_wp_05a(tmp_path):
    plan = gov.build_site_matrix_plan()
    ids = [m["id"] for m in plan["members"]]
    for legacy in gov.LEGACY_MEMBER_IDS:
        assert legacy in ids
    assert "post_closeout_install_readback" in ids
    assert len(gov.LEGACY_MEMBER_IDS) == 6

    # per-site receipt must carry host/commit/tree/version/date and dedicated receipts
    with pytest.raises(R21Error) as exc:
        gov.record_site_receipt(
            "PC", host="h", commit="", tree="t", version="1", date="d", results=_all_pass())
    assert exc.value.code == "SITE_METADATA_REQUIRED"
    with pytest.raises(R21Error) as exc:
        gov.record_site_receipt(
            "PC", host="h", commit="c", tree="t", version="1", date="d",
            results=_all_pass({gov.LEGACY_MEMBER_IDS[0]: {"status": "PASS"}}))
    assert exc.value.code == "DEDICATED_RECEIPT_REQUIRED"

    pc = _site("PC")
    assert pc["status"] == "VERIFIED"
    assert pc["metrics"]["matrix_pass_rate"] == 1.0
    assert pc["metrics"]["legacy_defects_verified"] == 6
    assert pc["host"] == "host-PC" and pc["commit"] == "c" * 40
    verify_seal(pc)
    hermes = _site("Hermes")
    vm = gov.mark_site_unreachable("VM-Muse", reason="no live readback; not inferred from 12-24 baseline")
    assert vm["status"] == "NOT_VERIFIED"
    assert vm["inferred_from_memory"] is False
    assert vm["metrics"]["matrix_pass_rate"] is None
    assert vm["host"] is None

    aggregate = gov.compile_site_matrix_release([pc, hermes, vm])
    assert aggregate["ok"] is True
    assert aggregate["site_statuses"] == {
        "PC": "VERIFIED", "Hermes": "VERIFIED", "VM-Muse": "NOT_VERIFIED"}
    assert aggregate["not_verified_sites"] == ["VM-Muse"]
    rates = aggregate["metrics"]["matrix_pass_rate_by_site"]
    assert rates["PC"] == 1.0 and rates["Hermes"] == 1.0 and rates["VM-Muse"] is None
    assert aggregate["metrics"]["legacy_defects_with_dedicated_receipt"] == 6
    verify_seal(aggregate)
    # a tampered site receipt fails aggregate verification
    bad = dict(pc)
    bad["status"] = "FAILED"
    with pytest.raises(R21Error):
        gov.compile_site_matrix_release([bad, hermes, vm])

    # VM Muse preflight proof before upgrade + rollback dry-run receipt
    rollback = gov.rollback_dry_run(site="VM-Muse", from_version="1.1.2", to_version="1.0.0")
    assert rollback["dry_run"] is True and rollback["lkg"] is True
    assert rollback["executed"] is False
    verify_seal(rollback)
    unreachable = gov.vm_muse_preflight(reachable=False)
    assert unreachable["status"] == "NOT_VERIFIED" and unreachable["upgrade_allowed"] is False
    from_memory = gov.vm_muse_preflight(
        reachable=True, version="1.1.2", lkg_version="1.0.0",
        rollback_rehearsal=rollback, probe_source="MEMORY")
    assert from_memory["status"] == "NOT_VERIFIED" and from_memory["upgrade_allowed"] is False
    from_old_baseline = gov.vm_muse_preflight(
        reachable=True, version="1.1.2", lkg_version="1.0.0",
        rollback_rehearsal=rollback, probe_source="12-24-baseline")
    assert from_old_baseline["upgrade_allowed"] is False
    no_lkg = gov.vm_muse_preflight(
        reachable=True, version="1.1.2", lkg_version="0.9.0", rollback_rehearsal=rollback)
    assert no_lkg["upgrade_allowed"] is False
    no_rehearsal = gov.vm_muse_preflight(
        reachable=True, version="1.1.2", lkg_version="1.0.0", rollback_rehearsal=None)
    assert no_rehearsal["upgrade_allowed"] is False
    ok_preflight = gov.vm_muse_preflight(
        reachable=True, version="1.1.2", lkg_version="1.0.0", rollback_rehearsal=rollback)
    assert ok_preflight["status"] == "VERIFIED_REACHABLE"
    assert ok_preflight["upgrade_allowed"] is True

    # identical failing test cannot be hidden by version bump
    baseline = {"test_scope_case": "fail-digest-1", "test_task_id": "fail-digest-2"}
    candidate = {"test_scope_case": "fail-digest-1", "test_task_id": "fail-digest-2"}
    hidden = gov.detect_hidden_failure(
        baseline, candidate, version_bumped=True, candidate_claimed_pass=True)
    assert hidden["ok"] is False
    assert hidden["error_code"] == "IDENTICAL_FAILING_TEST_HIDDEN_BY_VERSION_BUMP"
    assert hidden["hidden_failures"] == ["test_scope_case", "test_task_id"]
    fixed = gov.detect_hidden_failure(
        baseline, {"test_scope_case": "fixed", "test_task_id": "fail-digest-2"},
        version_bumped=True, candidate_claimed_pass=True)
    assert fixed["ok"] is False and fixed["hidden_failures"] == ["test_task_id"]
    all_fixed = gov.detect_hidden_failure(
        baseline, {}, version_bumped=True, candidate_claimed_pass=True)
    assert all_fixed["ok"] is True
    write_json(tmp_path / "matrix-aggregate.json", aggregate)


def test_ac_aes_413():
    # same matrix passes on each reachable site with full identity metadata
    receipts = []
    for site in ("PC", "Hermes"):
        r = _site(site)
        assert r["status"] == "VERIFIED"
        for field in ("host", "commit", "tree", "version", "date"):
            assert r[field]
        for member in gov.LEGACY_MEMBER_IDS:
            found = next(m for m in r["members"] if m["id"] == member)
            assert found["status"] == "PASS" and found["receipt_digest"]
        receipts.append(r)
    # unavailable site marked NOT_VERIFIED (never inferred)
    vm = gov.mark_site_unreachable("VM-Muse", reason="unreachable live probe")
    assert vm["status"] == "NOT_VERIFIED"
    receipts.append(vm)
    agg = gov.compile_site_matrix_release(receipts)
    assert agg["site_statuses"]["VM-Muse"] == "NOT_VERIFIED"
    assert agg["metrics"]["legacy_defects_with_dedicated_receipt"] == 6
    assert agg["metrics"]["matrix_pass_rate_by_site"]["PC"] == 1.0
    assert agg["metrics"]["matrix_pass_rate_by_site"]["VM-Muse"] is None

    # rollback dry-run receipt exists
    rollback = gov.rollback_dry_run(site="VM-Muse", from_version="1.1.2", to_version="1.0.0")
    assert rollback["kind"] == "AES_R21_ROLLBACK_DRY_RUN_RECEIPT"
    assert rollback["dry_run"] is True and rollback["to_version"] == "1.0.0"
    verify_seal(rollback)

    # VM Muse proof before upgrade
    preflight = gov.vm_muse_preflight(
        reachable=True, version="1.1.2", lkg_version="1.0.0", rollback_rehearsal=rollback)
    assert preflight["status"] == "VERIFIED_REACHABLE"
    assert preflight["upgrade_allowed"] is True

    # identical failing test cannot be hidden by version bump
    same_fail = {"test_binding_v1_lf": "abc123"}
    res = gov.detect_hidden_failure(
        same_fail, dict(same_fail), version_bumped=True, candidate_claimed_pass=True)
    assert res["ok"] is False
    assert res["error_code"] == "IDENTICAL_FAILING_TEST_HIDDEN_BY_VERSION_BUMP"
    # a version bump with the test actually fixed passes
    assert gov.detect_hidden_failure(
        same_fail, {}, version_bumped=True, candidate_claimed_pass=True)["ok"] is True
    # site failure rate reflects failing member; no version bump hides it
    failing = gov.record_site_receipt(
        "PC", host="host-PC", commit="c" * 40, tree="t" * 40, version="1.1.2",
        date="2026-12-27",
        results=_all_pass({gov.LEGACY_MEMBER_IDS[1]: {"status": "FAIL",
                                                       "receipt_digest": None}}))
    assert failing["status"] == "FAILED"
    assert failing["metrics"]["matrix_pass_rate"] < 1.0
    assert gov.LEGACY_MEMBER_IDS[1] in failing["failed_members"]
