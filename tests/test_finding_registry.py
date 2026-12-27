"""WP-03C finding registry set reconciliation and disposition proof."""
import hashlib
from pathlib import Path

import pytest

from aes.r21 import governance as gov
from aes.r21.common import R21Error, read_json, seal, sha256_bytes, verify_seal, write_json

ROOT = Path(__file__).resolve().parents[1]
R20_REGISTER = ROOT / "AMBP" / "r20" / "evidence" / "R20-GAP-REGISTER.json"


def _rows(*ids):
    return [
        {"id": fid, "disposition": "FIXED",
         "evidence_digest": hashlib.sha256(fid.encode()).hexdigest()}
        for fid in ids
    ]


def test_wp_wp_03c(tmp_path):
    lanes = {"lane-a": ["F1", "F2"], "lane-b": ["F2", "F3"]}
    rows = [
        {"id": "F1", "disposition": "FIXED", "evidence_digest": "1" * 64},
        {"id": "F2", "disposition": "NOT_APPLICABLE", "evidence_digest": "2" * 64},
        {"id": "F3", "disposition": "DEFERRED_OWNER", "owner_decision": "OWNER-2026-12-27"},
    ]
    # F2 repeated across lanes is truly repeated only with provenance or same digest.
    lanes_proven = {
        "lane-a": [{"id": "F1"}, {"id": "F2", "provenance": ["lane-a", "lane-b"]}],
        "lane-b": [{"id": "F2", "provenance": ["lane-a", "lane-b"]}, {"id": "F3"}],
    }
    ok = gov.reconcile_finding_sets(lanes_proven, rows)
    assert ok["ok"] is True
    assert ok["expected_count"] == 3
    assert ok["missing_findings"] == []
    assert ok["extra_findings"] == []
    assert ok["metrics"] == {
        "missing_findings": 0, "unresolved_findings": 0, "disposition_proof_coverage": 1.0,
    }

    # drop a row -> missing finding fails
    dropped = gov.reconcile_finding_sets(lanes_proven, rows[:2])
    assert dropped["ok"] is False and dropped["missing_findings"] == ["F3"]
    assert dropped["metrics"]["missing_findings"] == 1
    # add an extra row -> fails
    added = gov.reconcile_finding_sets(lanes_proven, rows + [
        {"id": "F9", "disposition": "FIXED", "evidence_digest": "9" * 64}])
    assert added["ok"] is False and added["extra_findings"] == ["F9"]
    # duplicate register row -> fails
    dup = gov.reconcile_finding_sets(lanes_proven, rows + [rows[0]])
    assert dup["ok"] is False and dup["duplicate_register_ids"] == ["F1"]
    # unknown disposition -> fails
    unknown = gov.reconcile_finding_sets(lanes_proven, [
        rows[0], {"id": "F2", "disposition": "OPEN", "evidence_digest": "2" * 64}, rows[2]])
    assert unknown["ok"] is False and unknown["unknown_dispositions"] == ["F2"]
    # terminal disposition without proof -> unresolved
    no_proof = gov.reconcile_finding_sets(lanes_proven, [rows[0], {"id": "F2", "disposition": "FIXED"}, rows[2]])
    assert no_proof["ok"] is False
    assert no_proof["metrics"]["unresolved_findings"] == 1
    assert no_proof["metrics"]["disposition_proof_coverage"] < 1.0

    # register versions are append-only and prior digests immutable
    v1 = gov.append_register_version([], rows)
    before = v1["digest"]
    v2 = gov.append_register_version([v1], rows + [
        {"id": "F4", "disposition": "FIXED", "evidence_digest": "4" * 64}])
    assert v2["version"] == 2 and v2["previous_version_digest"] == before
    assert v1["digest"] == before
    assert gov.verify_register_history([v1, v2]) is True
    tampered_v1 = dict(v1)
    tampered_v1["rows"] = rows[:1]
    with pytest.raises(R21Error):
        gov.verify_register_history([seal(tampered_v1), v2])

    # receipt tamper fails closed
    bad = dict(ok)
    bad["missing_findings"] = ["F10"]
    with pytest.raises(R21Error):
        verify_seal(bad)
    write_json(tmp_path / "reconcile.json", ok)
    assert read_json(tmp_path / "reconcile.json")["ok"] is True


def test_ac_aes_404(tmp_path):
    assert R20_REGISTER.is_file(), "r20 gap register must exist for additive proof view"
    original_bytes = R20_REGISTER.read_bytes()
    original_digest = sha256_bytes(original_bytes)
    register = read_json(R20_REGISTER)
    findings = register["findings"]
    assert len(findings) == 37
    lane_ids = [row["id"] for row in findings]
    raw_reconcile = gov.reconcile_finding_sets({"r20-lanes": lane_ids}, findings)
    # Raw r20 rows have no terminal disposition/evidence proof, so set reconcile fails.
    assert raw_reconcile["ok"] is False
    assert raw_reconcile["metrics"]["unresolved_findings"] == len(findings)

    proofs = {
        row["id"]: {
            "disposition": "FIXED",
            "evidence_digest": hashlib.sha256(
                ("r20-additive-proof:" + row["id"]).encode()).hexdigest(),
        }
        for row in findings
    }
    out = tmp_path / "R20-GAP-REGISTER.additive-proof.json"
    meta = gov.build_additive_proof_view(R20_REGISTER, proofs, out)
    assert meta["ok"] is True and meta["source_sha256"] == original_digest
    # original bytes and digest remain byte-identical
    assert sha256_bytes(R20_REGISTER.read_bytes()) == original_digest
    assert R20_REGISTER.read_bytes() == original_bytes
    verify = gov.verify_additive_proof_view(R20_REGISTER, out)
    assert verify["ok"] is True and verify["rows"] == 37
    view = read_json(out)
    view_reconcile = gov.reconcile_finding_sets({"r20-lanes": lane_ids}, view["findings"])
    assert view_reconcile["ok"] is True
    assert view_reconcile["missing_findings"] == []
    assert view_reconcile["metrics"]["disposition_proof_coverage"] == 1.0

    # dropping a proof from the additive view fails again (per-row proof required)
    drop_view = tmp_path / "drop-proof-view.json"
    partial = dict(proofs)
    partial.pop(lane_ids[0])
    with pytest.raises(R21Error) as exc:
        gov.build_additive_proof_view(R20_REGISTER, partial, drop_view)
    assert exc.value.code == "DISPOSITION_PROOF_REQUIRED"

    # count cannot compensate for a set mismatch: same row count, swapped ID
    mutated = [dict(r) for r in view["findings"]]
    mutated[0] = dict(mutated[0])
    mutated[0]["id"] = "FAKE-REPLACEMENT"
    swap = gov.reconcile_finding_sets({"r20-lanes": lane_ids}, mutated)
    assert swap["counts_match"] is True
    assert swap["ok"] is False
    assert swap["missing_findings"] == [lane_ids[0]]
    assert swap["extra_findings"] == ["FAKE-REPLACEMENT"]

    # duplicate ID fails
    dup_rows = [dict(r) for r in view["findings"]]
    dup_rows.append(dict(dup_rows[0]))
    dup = gov.reconcile_finding_sets({"r20-lanes": lane_ids}, dup_rows)
    assert dup["ok"] is False
    assert dup["duplicate_register_ids"] == [lane_ids[0]]

    # original bytes still unchanged after all mutations/reads
    assert sha256_bytes(R20_REGISTER.read_bytes()) == original_digest
