"""卡21 rule (4): mechanical baseline-patch gate negatives and positive."""
from __future__ import annotations

import copy
import json
from pathlib import Path

from aes import full_scope
from aes.r23 import baseline_patch_gate as bpg


def _sha(path: Path) -> str:
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _setup(tmp_path):
    ws = tmp_path
    aes = ws / "AES"
    (aes / "src").mkdir(parents=True)
    (aes / "src/a.py").write_text("VALUE = 1\n", encoding="utf-8")
    subj, count = full_scope._subject_from_root(aes)
    auth = ws / "OWNER-AUTHORIZATION.json"
    auth.write_text(json.dumps({
        "kind": "OWNER_AUTHORIZATION",
        "owner": "Owner",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "statement": "Only fake-completion-class baseline patch is authorized.",
    }), encoding="utf-8")
    delta = ws / "DELTA-REVALIDATION.json"
    delta.write_text(json.dumps({
        "ok": True, "blocking": 0, "subject_digest": subj,
        "negative_matrix_ok": True, "mutation_red": True,
    }), encoding="utf-8")
    plan = {
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "defect_class": "FAKE_COMPLETION",
        "defect_ids": ["HCS-S6-012"],
        "baseline_tag": bpg.FROZEN_BASELINE_TAG,
        "baseline_commit": bpg.FROZEN_BASELINE_COMMIT,
        "baseline_subject_digest": bpg.FROZEN_BASELINE_SUBJECT,
        "target_subject_digest": subj,
        "owner_authorization_ref": auth.relative_to(ws).as_posix(),
        "owner_authorization_sha256": _sha(auth),
        "delta_revalidation": {
            "ref": delta.relative_to(ws).as_posix(),
            "sha256": _sha(delta),
        },
        "changed_paths": ["src/a.py"],
    }
    return ws, aes, plan, auth, delta, subj


def test_gate_allows_only_fake_completion_with_full_delta(tmp_path):
    ws, aes, plan, _auth, _delta, _subj = _setup(tmp_path)
    # Build reseal metrics are a recorded build artifact inside the patch scope.
    plan["changed_paths"] = ["src/a.py", "evidence/p2/RESEAL-METRICS.json"]
    res = bpg.evaluate_patch(plan, aes_root=aes)
    assert res["allowed"] is True and res["ok"] is True
    assert res["rule"] == "ONLY_FAKE_COMPLETION_CLASS_PATCHES_BASELINE_WITH_DELTA_REVALIDATION"


def test_gate_rejects_non_fake_completion_and_invalid_class(tmp_path):
    ws, aes, plan, _a, _d, _s = _setup(tmp_path)
    for cls, code in (
        ("CAPABILITY_EXPANSION", "CAPABILITY_EXPANSION_REQUIRES_MAKER_ANGLE_NOT_BASELINE_PATCH"),
        ("MAINTENANCE", "ONLY_FAKE_COMPLETION_CLASS_PATCHES_BASELINE"),
        ("UNKNOWN", "ONLY_FAKE_COMPLETION_CLASS_PATCHES_BASELINE"),
        ("BOGUS", "PATCH_DEFECT_CLASS_INVALID"),
    ):
        p = copy.deepcopy(plan)
        p["defect_class"] = cls
        res = bpg.evaluate_patch(p, aes_root=aes)
        assert res["allowed"] is False
        assert code in res["errors"], (cls, res["errors"])


def test_gate_rejects_frozen_baseline_mismatch_and_target_subject_mismatch(tmp_path):
    ws, aes, plan, _a, _d, _s = _setup(tmp_path)
    for field, value, code in (
        ("baseline_tag", "v9", "FROZEN_BASELINE_TAG_MISMATCH"),
        ("baseline_commit", "0" * 40, "FROZEN_BASELINE_COMMIT_MISMATCH"),
        ("baseline_subject_digest", "0" * 64, "FROZEN_BASELINE_SUBJECT_MISMATCH"),
        ("target_subject_digest", "0" * 64, "TARGET_SUBJECT_DOES_NOT_MATCH_ACTUAL_TREE"),
    ):
        p = copy.deepcopy(plan)
        p[field] = value
        res = bpg.evaluate_patch(p, aes_root=aes)
        assert res["allowed"] is False and code in res["errors"]


def test_gate_rejects_missing_or_tampered_owner_and_delta_receipts(tmp_path):
    ws, aes, plan, auth, delta, subj = _setup(tmp_path)
    p = copy.deepcopy(plan)
    p["owner_authorization_sha256"] = "0" * 64
    assert "OWNER_AUTHORIZATION_SHA_MISMATCH" in bpg.evaluate_patch(p, aes_root=aes)["errors"]
    p = copy.deepcopy(plan)
    p["owner_authorization_ref"] = "missing.json"
    assert "OWNER_AUTHORIZATION_REF_MISSING" in bpg.evaluate_patch(p, aes_root=aes)["errors"]

    for patch_doc, code in (
        ({"ok": False}, "DELTA_REVALIDATION_NOT_GREEN"),
        ({"blocking": 1}, "DELTA_REVALIDATION_NOT_GREEN"),
        ({"subject_digest": "0" * 64}, "DELTA_REVALIDATION_SUBJECT_MISMATCH"),
        ({"negative_matrix_ok": False}, "DELTA_REVALIDATION_NEGATIVE_MATRIX_NOT_GREEN"),
        ({"mutation_red": False}, "DELTA_REVALIDATION_MUTATION_RED_NOT_PROVEN"),
    ):
        d = json.loads(delta.read_text(encoding="utf-8"))
        d.update(patch_doc)
        delta.write_text(json.dumps(d), encoding="utf-8")
        p = copy.deepcopy(plan)
        p["delta_revalidation"]["sha256"] = _sha(delta)
        res = bpg.evaluate_patch(p, aes_root=aes)
        assert res["allowed"] is False and code in res["errors"], (code, res["errors"])
        # restore and re-sign
        d = {"ok": True, "blocking": 0, "subject_digest": subj,
             "negative_matrix_ok": True, "mutation_red": True}
        delta.write_text(json.dumps(d), encoding="utf-8")
        plan["delta_revalidation"]["sha256"] = _sha(delta)


def test_gate_rejects_protected_history_and_out_of_scope_paths(tmp_path):
    ws, aes, plan, _a, _d, _s = _setup(tmp_path)
    for path, code in (
        ("AMBP/r20/foo.md", "PROTECTED_HISTORY_PATH_CHANGED"),
        ("evidence/r21/foo.json", "PROTECTED_HISTORY_PATH_CHANGED"),
        ("outside/foo.txt", "CHANGED_PATH_OUTSIDE_ALLOWED_PATCH_SCOPE"),
        ("../escape.py", "CHANGED_PATH_UNCONFINED"),
    ):
        p = copy.deepcopy(plan)
        p["changed_paths"] = [path]
        res = bpg.evaluate_patch(p, aes_root=aes)
        assert res["allowed"] is False and any(
            e.startswith(code) for e in res["errors"]), (path, res["errors"])
