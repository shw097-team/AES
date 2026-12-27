"""WP-03A chore lane and post-closeout scope fence."""
from aes.r21 import governance as gov
from aes.r21.common import R21Error, write_json


def test_wp_wp_03a(tmp_path):
    # Classification separates product changes, evidence rebuilds and non-shipped chores.
    assert gov.classify_change_paths(["src/aes/cli.py"]) == gov.PRODUCT_CHANGE
    assert gov.classify_change_paths(["README.md"]) == gov.PRODUCT_CHANGE
    assert gov.classify_change_paths(["plugin-dist/ckrs/README.md"]) == gov.PRODUCT_CHANGE
    assert gov.classify_change_paths(["evidence/r21/run.json"]) == gov.EVIDENCE_REBUILD
    assert gov.classify_change_paths(["research/notes/idea.md"]) == gov.NON_SHIPPED_CHORE

    # Shipped-doc edit is a PRODUCT_CHANGE, not a chore.
    shipped_doc = gov.classify_change_request({
        "paths": ["AGENTS.md"], "operation": "edit", "after_closeout": False,
    })
    assert shipped_doc["classification"] == gov.PRODUCT_CHANGE
    assert shipped_doc["product_change"] is True
    assert bool(shipped_doc["product_change"]) is True
    gov.validate_chore_receipt(shipped_doc)

    # Post-closeout install/readback/cleanup is operational follow-up, no version bump.
    install = gov.classify_change_request({
        "paths": ["evidence/r21/install-log.json"],
        "operation": "install",
        "after_closeout": True,
    })
    assert install["allowed"] is True
    assert install["classification"] == gov.OPERATIONAL_FOLLOWUP
    assert install["version_bump"] is False
    assert install["metrics"]["post_closeout_calls"] == 1
    assert install["metrics"]["unplanned_version_bumps"] == 0
    assert install["metrics"]["chore_gate_time"] is not None

    # Non-shipped docs/evidence follow-up cannot bump the version.
    bump = gov.classify_change_request({
        "paths": ["research/notes/followup.md", "evidence/r21/followup.json"],
        "operation": "edit",
        "after_closeout": True,
        "request_version_bump": True,
    })
    assert bump["allowed"] is False
    assert bump["error_code"] == "UNPLANNED_VERSION_BUMP"
    assert bump["version_bump"] is False
    assert bump["metrics"]["unplanned_version_bumps"] == 1

    # Post-closeout product change requires an owner/authorized turn receipt.
    denied = gov.classify_change_request({
        "paths": ["src/aes/cli.py"],
        "operation": "edit",
        "after_closeout": True,
    })
    assert denied["allowed"] is False
    assert denied["error_code"] == "AUTH_TURN_REQUIRED"

    owner = gov.issue_owner_turn_receipt("owner-turn-2026-12-27-r21")
    authorized = gov.classify_change_request({
        "paths": ["src/aes/cli.py"],
        "operation": "edit",
        "after_closeout": True,
        "owner_turn_receipt": owner,
    })
    assert authorized["allowed"] is True
    assert authorized["classification"] == gov.PRODUCT_CHANGE

    # Tampered or metric-less receipts fail closed.
    tampered = dict(install)
    tampered["allowed"] = False
    try:
        gov.validate_chore_receipt(tampered)
        raise AssertionError("tampered chore receipt must fail")
    except R21Error as exc:
        assert exc.code == "CHORE_RECEIPT_TAMPERED"
    missing_metrics = dict(install)
    missing_metrics.pop("digest")
    missing_metrics["metrics"] = {"post_closeout_calls": 1}
    from aes.r21.common import seal
    missing_metrics = seal(missing_metrics)
    try:
        gov.validate_chore_receipt(missing_metrics)
        raise AssertionError("missing metric must fail closed")
    except R21Error as exc:
        assert exc.code in ("CHORE_RECEIPT_INVALID", "CHORE_RECEIPT_TAMPERED")
    write_json(tmp_path / "chore-receipt.json", install)
    assert (tmp_path / "chore-receipt.json").is_file()


def test_ac_aes_402(tmp_path):
    # post-closeout chore consumes no new product revision
    receipt = gov.classify_change_request({
        "paths": ["evidence/r21/readback.json"],
        "operation": "readback",
        "after_closeout": True,
    })
    assert receipt["allowed"] is True
    assert receipt["version_bump"] is False
    assert receipt["product_change"] is False
    assert receipt["metrics"]["unplanned_version_bumps"] == 0
    assert receipt["metrics"]["post_closeout_calls"] == 1
    assert receipt["metrics"]["chore_gate_time"] is not None
    assert isinstance(receipt["metrics"]["chore_gate_time"], float)

    # new goal requires owner/authorized turn receipt
    no_owner = gov.classify_change_request({
        "operation": "new_goal",
        "paths": ["research/goal-2.md"],
    })
    assert no_owner["allowed"] is False
    assert no_owner["classification"] == gov.FOLLOWUP_NEW_GOAL
    owner = gov.issue_owner_turn_receipt("owner-authorized-new-goal")
    with_owner = gov.classify_change_request({
        "operation": "new_goal",
        "paths": ["research/goal-2.md"],
        "owner_turn_receipt": owner,
    })
    assert with_owner["allowed"] is True

    # shipped-doc edit classified PRODUCT_CHANGE
    for rel in ("README.md", "AMBP/r21/GOAL.md", "release/NOTES.md"):
        assert gov.is_shipped_path(rel)
        assert gov.classify_change_paths([rel]) == gov.PRODUCT_CHANGE

    # install/uninstall recorded as operational follow-up, not product change
    uninstall = gov.classify_change_request({
        "paths": ["install/uninstall-log.json"],
        "operation": "uninstall",
        "after_closeout": True,
    })
    assert uninstall["classification"] == gov.OPERATIONAL_FOLLOWUP
    assert uninstall["version_bump"] is False
    gov.validate_chore_receipt(uninstall)
    write_json(tmp_path / "ac402.json", uninstall)
