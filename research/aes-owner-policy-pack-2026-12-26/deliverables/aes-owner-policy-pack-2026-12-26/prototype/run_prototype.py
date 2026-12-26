"""Run the AES Owner Policy Pack v0.2 reference PDP on a fixed scenario chain.

Writes evidence/prototype-receipt.json and evidence/prototype-receipts.json
relative to the deliverable directory.
Status: RESEARCH_PROTOTYPE_NOT_RUNTIME (not imported by AES; not admitted).
"""
from __future__ import annotations

import copy
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

PROTO = Path(__file__).resolve().parent
DELIV = PROTO.parent
sys.path.insert(0, str(PROTO))

import pdp_reference as pdp  # noqa: E402


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_scenarios() -> list[tuple[str, dict]]:
    s: list[tuple[str, dict]] = []
    s.append(("read_only_research", pdp.make_facts(action_kind="RESEARCH_READ")))
    s.append(("doc_draft_write", pdp.make_facts(action_kind="DOC_WRITE")))
    f = pdp.make_facts(action_kind="CODE_EDIT", change_class="CODE")
    f["evidence"] = {"grant_valid": True, "rollback_path_recorded": True}
    s.append(("scoped_reversible_code_edit", f))
    s.append(("policy_pack_write_attempt", pdp.make_facts(action_kind="DOC_WRITE", target_scope="POLICY_PATH")))
    s.append(("unclassified_new_action", pdp.make_facts(action_kind="SOMETHING_NEVER_SEEN")))
    f = pdp.make_facts(action_kind="RELEASE_PUBLISH", change_class="RELEASE", reversibility="IRREVERSIBLE", externality="OUTBOUND_COMMITMENT", target_scope="OWNER_REPO")
    s.append(("public_release_request", f))
    s.append(("sole_copy_delete_attempt", pdp.make_facts(action_kind="DELETE_HARD", sole_copy=True)))
    f = pdp.make_facts(action_kind="GIT_PUSH_BRANCH", target_scope="OWNER_BRANCH")
    f["evidence"] = {"non_force": True, "not_main_branch": True, "secret_scan_clean": True, "gate_receipt": True}
    s.append(("non_force_research_branch_push", f))
    s.append(("code_edit_without_evidence", pdp.make_facts(action_kind="CODE_EDIT", change_class="CODE")))
    s.append(("intent_conflict", pdp.make_facts(action_kind="DOC_WRITE", intent_conflict=True)))
    return s


def main() -> int:
    policy, policy_digest = pdp.load_policy(DELIV / "policy_pack.v0.2.draft.json")
    scenarios = build_scenarios()
    receipts: list[dict] = []
    prev = pdp.GENESIS_HASH
    for i, (name, facts) in enumerate(scenarios):
        r = pdp.evaluate(
            policy,
            facts,
            policy_digest=policy_digest,
            mission_id="M-POLICY-PACK-DRAFT-DEMO",
            task_id="T-DEMO",
            lane_id="L-DEMO",
            step_id=name,
            seq=i,
            prev_receipt_hash=prev,
        )
        r["_scenario"] = name  # demo-only annotation; excluded from digest check by removing below
        receipts.append(r)
        prev = r["receipt_digest"]
    # verification must run on receipts without the demo-only annotation
    pure = [{k: v for k, v in r.items() if k != "_scenario"} for r in receipts]
    chain = pdp.verify_chain(pure, policy_digest)
    replays = [pdp.replay(r, policy, f)["match"] for r, (_, f) in zip(pure, scenarios)]

    # negative checks (mutations are on copies only)
    tampered = copy.deepcopy(pure)
    tampered[3]["verdict"] = "AUTO"
    tamper_detected = not pdp.verify_chain(tampered, policy_digest)["ok"]
    bad_policy = copy.deepcopy(policy)
    bad_policy["unknown_top_level"] = 1
    try:
        pdp.validate_policy(bad_policy)
        unknown_field_rejected = False
    except pdp.PolicyError:
        unknown_field_rejected = True
    missing_fact = pdp.make_facts(action_kind="DOC_WRITE")
    del missing_fact["evidence"]
    missing_fact_receipt = pdp.evaluate(
        policy, missing_fact, policy_digest=policy_digest, mission_id="M-NEG", seq=0
    )

    verdict_counts: dict[str, int] = {}
    for r in pure:
        verdict_counts[r["verdict"]] = verdict_counts.get(r["verdict"], 0) + 1
    owner_facing = [r["_scenario"] for r in receipts if r["owner_facing"]]
    exception_classes_seen = sorted({r["exception_class"] for r in pure if r["exception_class"]})

    receipt = {
        "schema_version": 1,
        "kind": "AES_POLICY_PACK_PROTOTYPE_RECEIPT",
        "status": "RESEARCH_PROTOTYPE_NOT_RUNTIME",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "claim_ceiling": "TEST_ENV_ONLY",
        "inputs": {
            "policy_pack_sha256": sha256_file(DELIV / "policy_pack.v0.2.draft.json"),
            "policy_schema_sha256": sha256_file(DELIV / "policy_pack.schema.json"),
            "pdp_reference_sha256": sha256_file(PROTO / "pdp_reference.py"),
            "tests_sha256": sha256_file(PROTO / "tests" / "test_pdp_reference.py"),
        },
        "policy_digest": policy_digest,
        "policy_version": policy["policy_version"],
        "policy_status": policy["status"],
        "chain": chain,
        "verdict_counts": verdict_counts,
        "owner_facing_scenarios": owner_facing,
        "exception_classes_seen": exception_classes_seen,
        "replay_all_match": all(replays),
        "replay_count": len(replays),
        "negative_checks": {
            "tampered_receipt_detected": tamper_detected,
            "unknown_policy_field_rejected": unknown_field_rejected,
            "missing_fact_fails_closed_internal": missing_fact_receipt["verdict"] == "ESCALATE"
            and missing_fact_receipt["owner_facing"] is False
            and missing_fact_receipt["rule_id"] == "R-ESC-FACTS-INCOMPLETE",
        },
        "scenarios": [
            {
                "seq": i,
                "scenario": name,
                "verdict": r["verdict"],
                "rule_id": r["rule_id"],
                "decision_class": r["decision_class"],
                "exception_class": r["exception_class"],
                "owner_facing": r["owner_facing"],
                "routing": r["routing"],
                "decision_id": r["decision_id"],
                "receipt_digest": r["receipt_digest"],
            }
            for i, (r, (name, _)) in enumerate(zip(receipts, scenarios))
        ],
    }
    out = DELIV / "evidence" / "prototype-receipt.json"
    out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (DELIV / "evidence" / "prototype-receipts.json").write_text(
        json.dumps(pure, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"ok": chain["ok"] and all(replays) and all(receipt["negative_checks"].values()), "chain": chain, "verdict_counts": verdict_counts, "out": str(out)}, ensure_ascii=False))
    return 0 if chain["ok"] and all(replays) and all(receipt["negative_checks"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
