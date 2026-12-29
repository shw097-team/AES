#!/usr/bin/env python3
"""Create additive active policy v1.1 with visibility fail-closed facts and pin it."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "AES/src"))
from ledger_lib import sha256_file, utcnow, write_json  # noqa: E402
from aes.r21 import policy_engine as pe  # noqa: E402

WS = Path(__file__).resolve().parents[2]
AES = WS / "AES"
CARD = WS / "CARD21-B-LEDGER-2026-12-29"

OLD_POLICY = AES / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json"
OLD_SCHEMA = AES / "evidence/r21/AMBP/r21/policy/policy_pack.schema.json"
NEW_POLICY = AES / "core/policies/aes-owner-policy-pack.v1.1.json"
NEW_SCHEMA = AES / "core/policies/policy_pack.v1.1.schema.json"
NEW_ADMISSION = AES / "evidence/p2/CARD21-POLICY-ADMISSION-2026-12-29.json"

PUSH_OBLIGATIONS = [
    "AUTHORITATIVE_REMOTE_FACTS_REQUIRED",
    "REMOTE_PRIVATE_OWNER_ONLY",
    "REMOTE_READBACK_AFTER_PUSH",
    "NO_FORCE",
    "EVIDENCE_COMPLETE",
]


def main() -> int:
    policy = json.loads(OLD_POLICY.read_text(encoding="utf-8-sig"))
    schema = json.loads(OLD_SCHEMA.read_text(encoding="utf-8-sig"))
    old_digest = pe.policy_digest_of(policy)
    old_raw = sha256_file(OLD_POLICY)
    old_schema = sha256_file(OLD_SCHEMA)

    new = copy.deepcopy(policy)
    new["policy_version"] = "1.1.0"
    new["provenance"]["status_note_zh"] = (
        "v1.0 經 Owner 2026-12-27 授權升格；2026-12-29 卡21 假完成級安全修補 "
        "v1.1.0（TIGHTEN）：發布／push facts 增 visibility/remote_owner/audience/"
        "push_variant；缺值、未知、衝突、過期或呼叫端自填不採信，永不 AUTO；"
        "active routing／四轉換點／public release 仍未啟用。"
    )
    fm = new["facts_model"]
    for key in ("visibility", "remote_owner", "audience", "push_variant"):
        if key not in fm["optional_fields"]:
            fm["optional_fields"].append(key)
    fm["enums"].update({
        "visibility": ["PUBLIC", "PRIVATE", "UNKNOWN"],
        "remote_owner": ["OWNER", "OTHER", "UNKNOWN"],
        "audience": ["OWNER_ONLY", "THIRD_PARTY", "PUBLIC", "UNKNOWN"],
        "push_variant": ["branch", "tag", "force", "merge", "release"],
    })
    fm["note"] = (
        "Facts are supplied by the execution wrapper / policy information point (PIP), "
        "never self-reported by the implementing agent. For GIT_PUSH_BRANCH, raw "
        "visibility/remote_owner/audience declarations are NOT trusted; only "
        "authoritatively probed, fresh, conflict-free facts may satisfy the push class. "
        "Missing, unknown, conflicting, expired, non-private, non-owner, non-owner-only, "
        "tag, merge, release, or force variants never AUTO."
    )
    for cls in new["decision_classes"]:
        if cls["class_id"] == "DC-PUSH-RESEARCH-BRANCH":
            cls["obligations"] = PUSH_OBLIGATIONS
            cls["notes_zh"] = (
                "僅限 Owner 私有 remote、visibility=PRIVATE、remote_owner=OWNER、"
                "audience=OWNER_ONLY、非 force、非 main/tag/merge/release、且由權威實查"
                "新鮮 facts 證明無衝突的分支推送才可 AUTO；缺值/UNKNOWN/衝突/過期/"
                "自填 private 實際 public 一律不得 AUTO。公開 release 永遠升級 Owner。"
            )

    pe.validate_policy(new)
    raw_bytes = (json.dumps(new, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    NEW_POLICY.parent.mkdir(parents=True, exist_ok=True)
    NEW_POLICY.write_bytes(raw_bytes)
    new_digest = pe.policy_digest_of(new)
    new_raw = sha256_file(NEW_POLICY)

    # Update the closed schema for the new optional facts/enums without altering
    # any historical r21 schema file.
    sch = copy.deepcopy(schema)
    sch["$id"] = "urn:aes:owner-policy-pack:v1.1-card21:schema"
    sch["title"] = "AES Owner Policy Pack v1.1 card21 visibility patch — closed schema"
    props = sch["properties"]["facts_model"]["properties"]
    opt_enum = props["optional_fields"]["items"]["enum"]
    for key in ("visibility", "remote_owner", "audience", "push_variant"):
        if key not in opt_enum:
            opt_enum.append(key)
    en = props["enums"]["properties"]
    en["visibility"] = {"type": "array", "items": {"enum": ["PUBLIC", "PRIVATE", "UNKNOWN"]}}
    en["remote_owner"] = {"type": "array", "items": {"enum": ["OWNER", "OTHER", "UNKNOWN"]}}
    en["audience"] = {"type": "array", "items": {"enum": [
        "OWNER_ONLY", "THIRD_PARTY", "PUBLIC", "UNKNOWN"]}}
    en["push_variant"] = {"type": "array", "items": {"enum": [
        "branch", "tag", "force", "merge", "release"]}}
    new_schema_bytes = (json.dumps(sch, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    NEW_SCHEMA.write_bytes(new_schema_bytes)
    new_schema = sha256_file(NEW_SCHEMA)
    schema_errors = pe.validate_json_schema(new, sch)
    if schema_errors:
        raise SystemExit("NEW_POLICY_SCHEMA_INVALID:" + ",".join(schema_errors[:8]))

    admission = {
        "schema_version": 1,
        "kind": "AES_OWNER_POLICY_ADMISSION",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "status": "ADMITTED_PRIMARY_POLICY_PACK_R21",
        "effective": True,
        "policy_id": new["policy_id"],
        "policy_version": new["policy_version"],
        "policy_pack_digest": new_digest,
        "policy_raw_sha256": new_raw,
        "schema_sha256": new_schema,
        "prior_policy_version": policy["policy_version"],
        "prior_policy_digest": old_digest,
        "prior_policy_raw_sha256": old_raw,
        "prior_schema_sha256": old_schema,
        "change_class": "TIGHTEN",
        "change_reason": (
            "HCS-S6-012/HCS-S6-040 fake-completion-class visibility gap: add "
            "visibility/remote_owner/audience/push_variant facts and fail-closed "
            "meaning; missing/unknown/conflict/expired/self-filled never AUTO."
        ),
        "owner_authority": "Owner 2026-12-29 direct 卡21 instruction: only fake-completion-class defects patch the baseline",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "public_release": False,
    }
    write_json(NEW_ADMISSION, admission)

    lock = {
        "schema_version": 1,
        "kind": "AES_OWNER_POLICY_LOCK",
        "policy_id": new["policy_id"],
        "policy_version": new["policy_version"],
        "status": "ADMITTED_PRIMARY_POLICY_PACK_R21",
        "policy_digest": new_digest,
        "raw_file_sha256": new_raw,
        "schema_sha256": new_schema,
        "policy_ref": "core/policies/aes-owner-policy-pack.v1.1.json",
        "schema_ref": "core/policies/policy_pack.v1.1.schema.json",
        "policy_copy_ref": "core/policies/aes-owner-policy-pack.v1.1.json",
        "sealed_r21_ref": "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json",
        "sealed_r21_digest": old_digest,
        "admission_ref": "evidence/p2/CARD21-POLICY-ADMISSION-2026-12-29.json",
        "source_draft_ref": "deliverables/aes-owner-policy-pack-2026-12-26/policy_pack.v0.2.draft.json",
        "source_draft_sha256": "654e712d836e9f1818c6e5aa82bfacf4b36deb2b8bdc3f1fdff6766d7819eba5",
        "effective": True,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "additive": True,
        "note": (
            "Additive card21 patch of the active policy; historical r21 policy/schema bytes "
            "remain unchanged. Task lanes are read-only; writes to the policy path yield FB-01 FORBID."
        ),
    }
    write_json(AES / "core/OWNER_POLICY.lock.json", lock)
    receipt = {
        "schema_version": 1,
        "kind": "CARD21_POLICY_PATCH_RECEIPT",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "policy_ref": NEW_POLICY.relative_to(WS).as_posix(),
        "schema_ref": NEW_SCHEMA.relative_to(WS).as_posix(),
        "admission_ref": NEW_ADMISSION.relative_to(WS).as_posix(),
        "lock_ref": "AES/core/OWNER_POLICY.lock.json",
        "prior_policy_digest": old_digest,
        "policy_digest": new_digest,
        "policy_raw_sha256": new_raw,
        "schema_sha256": new_schema,
        "lock_sha256": sha256_file(AES / "core/OWNER_POLICY.lock.json"),
        "old_r21_bytes_untouched": {
            "policy": sha256_file(OLD_POLICY) == old_raw,
            "schema": sha256_file(OLD_SCHEMA) == old_schema,
        },
        "schema_errors": schema_errors,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write_json(CARD / "policy-patch/POLICY-PATCH-RECEIPT.json", receipt)
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
