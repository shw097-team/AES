"""Negative-first tests for the harness+adjudication merge (291-case denominator)."""
import hashlib
import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import adjudication_merge as am  # noqa: E402
import adjudication_record as ar  # noqa: E402

NOW = datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc)
SUBJECT = "9c54cdf3d8a61fdc2c3117399e3a933308180ff1"
TREE = "73e2f9aa1836e52dac2c93d734e43ed61a3c9d3e"
REVIEWER = "independent-reviewer-01"
CASES = {f"C{i:03d}": f"expected-{i}" for i in range(10)}
HARNESS_IDS = list(CASES)[:7]
ADJ_IDS = list(CASES)[7:]
POLICY = {"kind": "PAASES_RELEASE_POLICY", "maker": "maker-pa-ases",
          "max_age_hours": 72, "trusted_principals": [REVIEWER]}
# A PASS merge is a claim about observed bytes, so the default records carry a
# real observation file under a real root.
OBS_ROOT = Path(tempfile.mkdtemp(prefix="adj-merge-obs-"))


def obs_for(cid):
    path = OBS_ROOT / f"{cid}.json"
    if not path.exists():
        path.write_text(json.dumps({"ok": True, "case": cid}), encoding="utf-8")
    return path


def harness(**over):
    doc = {"verdict": "PASS", "candidate_sha": SUBJECT,
           "case_details": {cid: "ACCEPTED" for cid in HARNESS_IDS}}
    doc.update(over)
    return doc


def record(cid, **over):
    obs = obs_for(cid)
    doc = {"case_id": cid, "subject": SUBJECT, "tree": TREE,
           "kind": ar.KIND,
           "expected_sha256": ar.sha_text(CASES[cid]),
           "verdict": "PASS", "signer": REVIEWER,
           "signed_at": (NOW - timedelta(hours=1)).isoformat(),
           "procedure": "host-trigger:run",
           "observation_ref": f"{cid}.json",
           "observation_sha256": ar.sha_file(obs),
           "observation_bytes": obs.stat().st_size}
    doc.update(over)
    doc["record_sha256"] = ar._record_digest(doc)
    return doc


def merge(records=None, h=None, **over):
    args = {"expected": CASES, "harness_manifest": h or harness(),
            "adjudications": records if records is not None
            else [record(c) for c in ADJ_IDS],
            "policy": POLICY, "subject": SUBJECT, "tree": TREE, "now": NOW,
            "observation_root": OBS_ROOT}
    args.update(over)
    return am.merge(**args)


def codes(out):
    return {p["code"] for p in out["problems"]}


def set_digest(ids):
    text = json.dumps(sorted(ids), ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def contract(harness_ids=None, adjudicated_ids=None, **over):
    h = sorted(harness_ids if harness_ids is not None else HARNESS_IDS)
    a = sorted(adjudicated_ids if adjudicated_ids is not None else ADJ_IDS)
    doc = {
        "schema_version": 1,
        "kind": "QUALIFICATION_PHASE_CONTRACT",
        "case_count": 10,
        "harness": {"count": len(h), "case_set_sha256": set_digest(h),
                    "case_ids": h},
        "adjudicated": {"count": len(a), "case_set_sha256": set_digest(a),
                        "case_ids": a},
        "problems": [],
        "approved": True,
        "verdict": "APPROVED",
    }
    doc.update(over)
    return doc


def test_union_is_complete_and_passes():
    out = merge()
    assert out["verdict"] == "PASS", out["problems"]
    assert out["cases"] == 10
    assert out["inputs"] == {"harness_cases": 7, "adjudicated_cases": 3}
    assert out["formal"] is False


def test_empty_denominator_is_never_a_pass():
    out = am.merge(expected={}, harness_manifest={"verdict": "PASS"},
                   adjudications=[], policy=POLICY, subject=SUBJECT,
                   tree=TREE, now=NOW)
    assert out["verdict"] == "FAIL"
    assert "CASE_SET_EMPTY" in {p["code"] for p in out["problems"]}


def test_missing_adjudication_is_a_missing_case_not_a_smaller_denominator():
    out = merge(records=[record(ADJ_IDS[0])])
    assert out["verdict"] == "FAIL"
    assert "CASE_MISSING" in codes(out)
    missing = [p["detail"] for p in out["problems"] if p["code"] == "CASE_MISSING"]
    assert missing == sorted(ADJ_IDS[1:])


def test_a_fail_verdict_makes_the_manifest_fail_not_pass():
    records = [record(c) for c in ADJ_IDS]
    records[0]["verdict"] = "FAIL"
    records[0]["record_sha256"] = ar._record_digest(records[0])
    out = merge(records=records)
    assert out["cases"] == 10
    assert out["verdict"] == "FAIL"
    assert not out["problems"]


def test_undecided_verdict_is_refused():
    out = merge(records=[record(c) for c in ADJ_IDS[:2]] + [record(ADJ_IDS[2], verdict="HOLD")])
    assert "VERDICT_NOT_DECIDED" in codes(out)
    assert "CASE_MISSING" in codes(out)


def test_foreign_case_is_refused():
    out = merge(records=[record(c) for c in ADJ_IDS]
                + [record(ADJ_IDS[0], case_id="NOT-A-CASE")])
    assert "FOREIGN_CASE" in codes(out)


def test_duplicate_decision_is_refused():
    out = merge(records=[record(c) for c in ADJ_IDS] + [record(ADJ_IDS[0])])
    assert "DUPLICATE_CASE" in codes(out)


def test_expected_drift_is_refused():
    out = merge(records=[record(c) for c in ADJ_IDS[:-1]]
                + [record(ADJ_IDS[-1], expected_sha256="0" * 64)])
    assert "FROZEN_EXPECTATION_DRIFT" in codes(out)


def test_subject_and_tree_must_match():
    out = merge(records=[record(c) for c in ADJ_IDS[:-1]]
                + [record(ADJ_IDS[-1], subject="b" * 40)])
    assert "CASE_SUBJECT_MISMATCH" in codes(out)
    out = merge(records=[record(c) for c in ADJ_IDS[:-1]]
                + [record(ADJ_IDS[-1], tree="c" * 40)])
    assert "CASE_TREE_MISMATCH" in codes(out)


def test_maker_signature_is_not_independent():
    out = merge(records=[record(c) for c in ADJ_IDS[:-1]]
                + [record(ADJ_IDS[-1], signer="maker-pa-ases")])
    assert "SIGNER_NOT_INDEPENDENT" in codes(out)


def test_unadmitted_signer_is_refused():
    out = merge(records=[record(c) for c in ADJ_IDS[:-1]]
                + [record(ADJ_IDS[-1], signer="stranger")])
    assert "SIGNER_NOT_ADMITTED" in codes(out)


def test_stale_record_is_refused():
    old = (NOW - timedelta(hours=100)).isoformat()
    out = merge(records=[record(c) for c in ADJ_IDS[:-1]]
                + [record(ADJ_IDS[-1], signed_at=old)])
    assert "RECORD_STALE" in codes(out)


def test_observation_must_exist():
    out = merge(records=[record(c) for c in ADJ_IDS[:-1]]
                + [record(ADJ_IDS[-1], observation_sha256="")])
    assert "OBSERVATION_MISSING" in codes(out)


def test_harness_subject_must_match():
    out = merge(h=harness(candidate_sha="d" * 40))
    assert "HARNESS_SUBJECT_MISMATCH" in codes(out)


def test_empty_principal_list_is_refused():
    out = merge(policy={**POLICY, "trusted_principals": []})
    assert "NO_TRUSTED_PRINCIPAL" in codes(out)


def test_cli_exit_codes(tmp_path):
    # The CLI uses the real wall clock unless a caller supplies records.  Keep
    # this fixture fresh so the test exercises CLI exit/output behavior rather
    # than becoming a scheduled failure when NOW passes the 72-hour policy.
    fresh_signed_at = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    cases = tmp_path / "cases.tsv"
    cases.write_text("case_id\texpected\n" + "".join(f"{c}\t{v}\n" for c, v in CASES.items()),
                     encoding="utf-8")
    hm = tmp_path / "harness.json"
    hm.write_text(json.dumps(harness()), encoding="utf-8")
    pol = tmp_path / "policy.json"
    pol.write_text(json.dumps(POLICY), encoding="utf-8")
    adj = tmp_path / "adj.json"
    adj.write_text(json.dumps([
        record(c, signed_at=fresh_signed_at) for c in ADJ_IDS
    ]), encoding="utf-8")
    out = tmp_path / "out.json"
    rc = am.main(["merge", "--cases", str(cases), "--harness-manifest", str(hm),
                  "--adjudications", str(adj), "--policy", str(pol),
                  "--subject", SUBJECT, "--tree", TREE,
                  "--observation-root", str(OBS_ROOT), "--out", str(out)])
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert rc == 0
    assert payload["cases"] == 10
    assert payload["verdict"] == "PASS", payload["problems"]


# --- the real producer -> consumer seam (F01) -------------------------------

def test_record_written_by_the_record_tool_is_accepted(tmp_path):
    """A record must survive the trip from adjudication_record to merge.

    Each tool's own suite is green while they disagree on the digest field
    name; only a real cross-tool record exposes it.
    """
    # Built without a root, so the ref is the bare file name: it has to live
    # under the root the merge verifies against.
    obs = OBS_ROOT / "record-tool-obs.json"
    obs.write_text('{"ok": true, "case": "tool"}', encoding="utf-8")
    real = ar.build_record(
        expected=CASES, case_id=ADJ_IDS[0], subject=SUBJECT, tree=TREE,
        observation=obs, procedure="host-trigger:run", verdict="PASS",
        signer=REVIEWER, signed_at=(NOW - timedelta(hours=1)).isoformat())
    out = merge(records=[real] + [record(c) for c in ADJ_IDS[1:]])
    assert out["verdict"] == "PASS", out["problems"]


def test_missing_expected_digest_field_is_refused():
    bad = record(ADJ_IDS[-1])
    del bad["expected_sha256"]
    bad["record_sha256"] = ar._record_digest(bad)
    out = merge(records=[record(c) for c in ADJ_IDS[:-1]] + [bad])
    assert "FROZEN_EXPECTATION_DRIFT" in codes(out)


# --- a record that says it is a record, but is not (F02/F03) ----------------

def test_tampered_record_is_refused_by_merge():
    bad = record(ADJ_IDS[-1])
    bad["verdict"] = "FAIL"          # digest now stale
    out = merge(records=[record(c) for c in ADJ_IDS[:-1]] + [bad])
    assert "RECORD_DIGEST_MISMATCH" in codes(out)


def test_record_of_the_wrong_kind_is_refused():
    bad = record(ADJ_IDS[-1], kind="SOMETHING_ELSE")
    out = merge(records=[record(c) for c in ADJ_IDS[:-1]] + [bad])
    assert "RECORD_MALFORMED" in codes(out)


# --- harness input is not trusted just because it says PASS (F05) -----------

def test_unknown_harness_verdict_is_refused():
    h = harness()
    h["case_details"][HARNESS_IDS[0]] = "MAYBE"
    out = merge(h=h)
    assert "HARNESS_VERDICT_UNKNOWN" in codes(out)
    assert out["verdict"] == "FAIL"


def test_harness_subject_is_mandatory():
    h = harness()
    del h["candidate_sha"]
    out = merge(h=h)
    assert "HARNESS_SUBJECT_MISSING" in codes(out)


def test_harness_rejection_makes_the_manifest_fail():
    h = harness()
    h["case_details"][HARNESS_IDS[0]] = "REJECTED"
    out = merge(h=h)
    assert out["verdict"] == "FAIL"
    assert not out["problems"]


# --- the approved partition is enforced when supplied (F05) -----------------

def test_partition_is_enforced_when_contract_is_given():
    out = merge(phase_contract=contract())
    assert out["verdict"] == "PASS", out["problems"]


def test_adjudication_of_a_harness_case_is_a_partition_mismatch():
    # Put a harness-owned case into the adjudication input.
    moved = HARNESS_IDS[0]
    h = harness()
    del h["case_details"][moved]
    h["case_details"][ADJ_IDS[0]] = "ACCEPTED"
    out = merge(records=[record(c) for c in ADJ_IDS] + [record(moved)],
                h=h, phase_contract=contract())
    assert "PARTITION_MISMATCH" in codes(out)


def test_unapproved_phase_contract_is_refused():
    out = merge(phase_contract=contract(approved=False, verdict="NOT_APPROVED"))
    assert "PHASE_CONTRACT_NOT_APPROVED" in codes(out)


def test_phase_contract_digest_drift_is_refused():
    c = contract()
    c["adjudicated"]["case_set_sha256"] = "0" * 64
    out = merge(phase_contract=c)
    assert "PHASE_CONTRACT_DIGEST_MISMATCH" in codes(out)


def test_cli_accepts_the_real_record_file(tmp_path):
    cases = tmp_path / "cases.tsv"
    cases.write_text("case_id\texpected\n" + "".join(
        f"{c}\t{v}\n" for c, v in CASES.items()), encoding="utf-8")
    hm = tmp_path / "harness.json"
    hm.write_text(json.dumps(harness()), encoding="utf-8")
    pol = tmp_path / "policy.json"
    pol.write_text(json.dumps(POLICY), encoding="utf-8")
    obs = tmp_path / "obs.json"
    obs.write_text('{"ok": true}', encoding="utf-8")
    rec = ar.build_record(
        expected=CASES, case_id=ADJ_IDS[0], subject=SUBJECT, tree=TREE,
        observation=obs, procedure="host-trigger:run", verdict="PASS",
        signer=REVIEWER, signed_at=(NOW - timedelta(hours=1)).isoformat())
    adj = tmp_path / "adj.json"
    adj.write_text(json.dumps([rec] + [record(c) for c in ADJ_IDS[1:]]),
                   encoding="utf-8")
    out = tmp_path / "out.json"
    rc = am.main(["merge", "--cases", str(cases), "--harness-manifest", str(hm),
                  "--adjudications", str(adj), "--policy", str(pol),
                  "--subject", SUBJECT, "--tree", TREE,
                  "--phase-contract", str(tmp_path / "pc.json"),
                  "--out", str(out)])
    assert rc == 1  # no contract file on disk yet: explicit refusal, not a pass
    assert "PHASE_CONTRACT_UNREADABLE" in {
        p["code"] for p in json.loads(out.read_text(encoding="utf-8"))["problems"]}


# --- the observation bytes must be real when a root is supplied (F03) -------

def real_records(tmp_path):
    obs_dir = tmp_path / "obs"
    obs_dir.mkdir()
    records = []
    for i, cid in enumerate(ADJ_IDS):
        obs = obs_dir / f"obs-{i}.json"
        obs.write_text(json.dumps({"ok": True, "case": cid}), encoding="utf-8")
        records.append(ar.build_record(
            expected=CASES, case_id=cid, subject=SUBJECT, tree=TREE,
            observation=obs, procedure="host-trigger:run", verdict="PASS",
            signer=REVIEWER, signed_at=(NOW - timedelta(hours=1)).isoformat(),
            observation_root=obs_dir))
    return obs_dir, records


def test_merge_checks_observation_bytes_when_a_root_is_given(tmp_path):
    obs_dir, records = real_records(tmp_path)
    out = merge(records=records, observation_root=obs_dir)
    assert out["verdict"] == "PASS", out["problems"]


def test_changed_observation_bytes_fail_the_merge(tmp_path):
    obs_dir, records = real_records(tmp_path)
    # Same length, different content: only a digest check can catch it.
    original = (obs_dir / "obs-0.json").read_text(encoding="utf-8")
    mutated = original.replace(ADJ_IDS[0], ADJ_IDS[1])
    assert len(mutated) == len(original) and mutated != original
    (obs_dir / "obs-0.json").write_text(mutated, encoding="utf-8")
    out = merge(records=records, observation_root=obs_dir)
    assert "OBSERVATION_DIGEST_MISMATCH" in codes(out)
    assert out["verdict"] == "FAIL"


def test_missing_observation_file_fails_the_merge(tmp_path):
    obs_dir, records = real_records(tmp_path)
    (obs_dir / "obs-0.json").unlink()
    out = merge(records=records, observation_root=obs_dir)
    assert "OBSERVATION_NOT_FOUND" in codes(out)


def test_record_without_a_ref_fails_when_a_root_is_given(tmp_path):
    obs_dir, records = real_records(tmp_path)
    records[0].pop("observation_ref")
    records[0]["record_sha256"] = ar._record_digest(records[0])
    out = merge(records=records, observation_root=obs_dir)
    assert "OBSERVATION_REF_MISSING" in codes(out)


def test_ref_cannot_escape_the_observation_root(tmp_path):
    obs_dir, records = real_records(tmp_path)
    records[0]["observation_ref"] = "../outside.json"
    records[0]["record_sha256"] = ar._record_digest(records[0])
    out = merge(records=records, observation_root=obs_dir)
    assert "OBSERVATION_PATH_ESCAPE" in codes(out)


def test_without_a_root_the_merge_refuses_rather_than_guessing():
    """'No root' used to mean 'no opinion' and still read PASS (F-R35-02)."""
    out = merge(observation_root=None)
    assert out["verdict"] == "FAIL"
    assert "OBSERVATION_ROOT_REQUIRED" in codes(out)


def test_one_observation_blob_cannot_underwrite_two_cases():
    records = [record(c) for c in ADJ_IDS]
    shared = ar.sha_file(obs_for(ADJ_IDS[0]))
    records[1]["observation_sha256"] = shared
    records[1]["record_sha256"] = ar._record_digest(records[1])
    out = merge(records=records)
    assert "OBSERVATION_REUSED_ACROSS_CASES" in codes(out)
    assert out["verdict"] == "FAIL"


def test_future_dated_record_is_refused():
    ahead = (NOW + timedelta(days=30)).isoformat()
    records = [record(c) for c in ADJ_IDS]
    records[0]["signed_at"] = ahead
    records[0]["record_sha256"] = ar._record_digest(records[0])
    out = merge(records=records)
    assert "FUTURE_TIMESTAMP" in codes(out)
    assert out["verdict"] == "FAIL"


def test_missing_maker_cannot_admit_its_own_name():
    pol = dict(POLICY)
    pol.pop("maker")
    pol["trusted_principals"] = ["maker-pa-ases"]
    out = merge(records=[record(c, signer="maker-pa-ases") for c in ADJ_IDS],
                policy=pol)
    assert "POLICY_MAKER_MISSING" in codes(out)
    assert out["verdict"] == "FAIL"


def test_harness_case_id_that_needs_stripping_is_refused():
    details = {f" {HARNESS_IDS[0]} ": "ACCEPTED"}
    details.update({c: "ACCEPTED" for c in HARNESS_IDS[1:]})
    out = merge(h=harness(case_details=details))
    assert "HARNESS_CASE_ID_NOT_NORMALIZED" in codes(out)
