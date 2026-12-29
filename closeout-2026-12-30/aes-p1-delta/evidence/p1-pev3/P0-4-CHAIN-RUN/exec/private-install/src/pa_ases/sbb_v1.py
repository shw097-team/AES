"""AES v1.0.0 — ONE shared SBB decision-record registry (REQ-AES-111).

One immutable decision record (same ``decision_id`` / ``output_digest``) must
be consumed by:

* Blueprint Compiler design — PACK03 and PACK04, and
* FDE Execute / TRC tool realization.

The module is pure stdlib and side-effect free: SBB never installs a tool.
TRC installation/enablement requires an explicit grant; consumer receipts are
verified against the exact decision id and digest.  Synthetic local receipts
are clearly marked ``TEST_ENV_ONLY`` and never claim host authenticity.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCHEMA_VERSION = 1
REGISTRY_KIND = "AES_SBB_DECISION_REGISTRY"
REGISTRY_ID = "SBB-V1-SHARED"
DECISION_KIND = "SBB_DECISION_RECORD"
RECEIPT_KIND = "AES_SBB_CONSUMER_RECEIPT"
GRANT_KIND = "AES_TRC_CONSUMER_GRANT"

# Compatible with the legacy full_scope.validate_sbb_decision DECISIONS tuple.
DECISIONS = (
    "REUSE_AS_IS",
    "REUSE_WITH_ADAPTER",
    "REUSE_WITH_EXIT",
    "BUILD_MINIMUM",
    "DEFER_NOT_REQUIRED",
    "BLOCKED",
)
CANDIDATE_DISPOSITIONS = DECISIONS + ("ADOPT", "DEFER", "REJECT")
NON_SELECTED_DECISIONS = ("DEFER_NOT_REQUIRED", "BLOCKED", "DEFER", "REJECT")

STAGES = ("NAMED", "SELECTED", "QUALIFIED", "ACTIVE", "CONSUMED")
REQUIRED_CONSUMERS = ("PACK03", "PACK04", "FDE_TRC")
CONSUMER_STAGE = {
    "PACK03": "DESIGN_COMPILE",
    "PACK04": "DESIGN_COMPILE",
    "FDE_TRC": "EXECUTE_TRC",
}
CLAIM_CEILING = "TEST_ENV_ONLY"

_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
_PENDING_MARKERS = ("PENDING", "NOT_RUN", "TODO", "TBD")


def canonical_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def canonical_digest(obj) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def digest_without(obj: dict, key: str) -> str:
    return canonical_digest({k: v for k, v in obj.items() if k != key})


def seal_record(record: dict) -> dict:
    """Return a copy with ``output_digest`` recomputed over all other fields."""
    sealed = copy.deepcopy(record)
    sealed["output_digest"] = digest_without(sealed, "output_digest")
    return sealed


def _text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _nonempty_list(value) -> bool:
    return isinstance(value, list) and bool(value) and all(_text(v) for v in value)


def _is_hex64(value) -> bool:
    return isinstance(value, str) and bool(_HEX64_RE.match(value))


def _is_pending_str(value) -> bool:
    return isinstance(value, str) and any(m in value.upper() for m in _PENDING_MARKERS)


def parse_dt(value):
    """Parse ISO-8601 UTC timestamps used by evidence artifacts."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _now_dt(now) -> datetime | None:
    if now is None:
        return None
    if isinstance(now, datetime):
        return now if now.tzinfo is not None else now.replace(tzinfo=timezone.utc)
    return parse_dt(now)


def source_fingerprint(record: dict) -> str:
    """Deterministic fingerprint of the bound source refs + sha256 map."""
    return canonical_digest({
        "source_refs": record.get("source_refs", []),
        "source_sha256": record.get("source_sha256", {}),
    })


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: str | Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_registry(path: str | Path) -> dict:
    return load_json(path)


def dump_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def validate_decision(record: dict, *, now=None, root: str | Path | None = None,
                      registry: dict | None = None) -> list[str]:
    """Validate one shared SBB decision record.

    Checks decision_id, output_digest integrity, reuse validity, freshness,
    expiry, selection ladder, candidate fit-gap / why-reject, owner/consumer
    binding and rollback.
    """
    if not isinstance(record, dict):
        return ["SBB_DECISION_NOT_OBJECT"]
    errors: set[str] = set()
    if record.get("kind") != DECISION_KIND or record.get("schema_version") != SCHEMA_VERSION:
        errors.add("SBB_DECISION_SCHEMA_INVALID")

    for key in ("decision_id", "outcome_id", "trigger_basis", "decision",
                "fit_gap", "evidence_kind", "pin", "authority",
                "consumer_phase", "consumer_task_id", "expires_at"):
        if not _text(record.get(key)):
            errors.add(f"SBB_FIELD_MISSING:{key}")
    if not _text(record.get("owner")):
        errors.add("SBB_OWNER_MISSING")
    if not _text(record.get("rollback")):
        errors.add("SBB_ROLLBACK_MISSING")

    decision = record.get("decision")
    if decision not in DECISIONS:
        errors.add("SBB_DECISION_INVALID")

    # Digest integrity.
    out_digest = record.get("output_digest")
    if not _is_hex64(out_digest):
        errors.add("SBB_OUTPUT_DIGEST_MISSING")
    elif out_digest != digest_without(record, "output_digest"):
        errors.add("SBB_DIGEST_MISMATCH")

    # Source refs + pinned sha256.
    refs = record.get("source_refs")
    source_sha = record.get("source_sha256")
    if not isinstance(refs, list) or not refs:
        errors.add("SBB_FIELD_MISSING:source_refs")
        refs = []
    if not isinstance(source_sha, dict):
        errors.add("SBB_SOURCE_SHA_MISSING")
        source_sha = {}
    base_root = Path(root) if root is not None else None
    for ref in refs:
        if not _text(ref):
            errors.add("SBB_SOURCE_REF_INVALID")
            continue
        rel = ref.split("#", 1)[0]
        if rel.startswith(("owner:", "turn:")):
            continue
        if not Path(rel).suffix:
            errors.add(f"SBB_SOURCE_REF_INVALID:{ref}")
            continue
        bound = source_sha.get(ref)
        if not _is_hex64(bound):
            errors.add(f"SBB_SOURCE_SHA_MISSING:{ref}")
            continue
        if base_root is not None:
            target = base_root / rel
            if not target.is_file():
                errors.add(f"SBB_SOURCE_MISSING:{ref}")
            elif _sha256_file(target) != bound:
                errors.add(f"SBB_SOURCE_SHA_MISMATCH:{ref}")

    # Candidate fit-gap / why-reject evaluation.
    candidates = record.get("candidates")
    if not isinstance(candidates, list) or len(candidates) < 2:
        errors.add("SBB_CANDIDATE_COUNT_INSUFFICIENT")
        candidates = candidates if isinstance(candidates, list) else []
    cand_disps: list[str] = []
    for idx, cand in enumerate(candidates):
        if not isinstance(cand, dict):
            errors.add(f"SBB_CANDIDATE_NOT_OBJECT:{idx}")
            continue
        for field in ("name", "disposition", "fit_gap", "why_or_reject"):
            if not _text(cand.get(field)):
                if field == "fit_gap":
                    errors.add(f"SBB_CANDIDATE_FIT_GAP_MISSING:{idx}")
                elif field == "why_or_reject":
                    errors.add(f"SBB_CANDIDATE_WHY_REJECT_MISSING:{idx}")
                else:
                    errors.add(f"SBB_CANDIDATE_FIELD_MISSING:{idx}:{field}")
        disp = cand.get("disposition")
        if _text(disp):
            cand_disps.append(disp)
            if disp not in CANDIDATE_DISPOSITIONS:
                errors.add(f"SBB_CANDIDATE_DISPOSITION_INVALID:{idx}:{disp}")
    if decision not in NON_SELECTED_DECISIONS and decision in CANDIDATE_DISPOSITIONS:
        if decision not in cand_disps:
            errors.add("SBB_DECISION_CANDIDATE_MISMATCH")
        elif not any(d not in ("REJECT", "DEFER") for d in cand_disps):
            errors.add("SBB_NO_VIABLE_CANDIDATE")

    # Owner / consumer binding.
    consumers = record.get("consumers")
    if not isinstance(consumers, list):
        errors.add("SBB_CONSUMERS_MISSING")
        consumers = []
    if len(set(consumers)) != len(consumers):
        errors.add("SBB_CONSUMER_DUPLICATE")
    for required in REQUIRED_CONSUMERS:
        if required not in consumers:
            errors.add(f"SBB_CONSUMER_MISSING:{required}")
    if record.get("consumer_phase") != "DESIGN_COMPILE":
        errors.add("SBB_CONSUMER_PHASE_INVALID")

    # Selection ladder.
    ladder = record.get("selection_ladder")
    current_stage = record.get("current_stage")
    if not isinstance(ladder, list) or not ladder:
        errors.add("SBB_SELECTION_LADDER_MISSING")
    else:
        idxs: list[int] = []
        for stage in ladder:
            if stage not in STAGES:
                errors.add(f"SBB_LADDER_STAGE_INVALID:{stage}")
                continue
            idxs.append(STAGES.index(stage))
        if len(set(ladder)) != len(ladder):
            errors.add("SBB_LADDER_DUPLICATE")
        if idxs != sorted(idxs):
            errors.add("SBB_LADDER_ORDER_INVALID")
        if not ladder or ladder[0] != "NAMED":
            errors.add("SBB_LADDER_START_INVALID")
        if "SELECTED" not in ladder:
            errors.add("SBB_LADDER_SELECTION_MISSING")
        if current_stage not in ladder:
            errors.add("SBB_CURRENT_STAGE_NOT_IN_LADDER")
    if current_stage not in STAGES:
        errors.add("SBB_CURRENT_STAGE_INVALID")

    # Reuse validity / freshness / expiry.
    reuse = record.get("reuse_validity")
    validity_from = None
    validity_until = None
    if not isinstance(reuse, dict):
        errors.add("SBB_REUSE_VALIDITY_MISSING")
        reuse = {}
    if not isinstance(reuse.get("reusable"), bool):
        errors.add("SBB_REUSE_VALIDITY_INVALID:reusable")
    if not _nonempty_list(reuse.get("scope")):
        errors.add("SBB_REUSE_VALIDITY_INVALID:scope")
    if not _text(reuse.get("source_version")):
        errors.add("SBB_REUSE_VALIDITY_INVALID:source_version")
    if not _nonempty_list(reuse.get("revalidate_on")):
        errors.add("SBB_REUSE_VALIDITY_INVALID:revalidate_on")
    validity_from = parse_dt(reuse.get("valid_from"))
    validity_until = parse_dt(reuse.get("expires_at"))
    if validity_from is None:
        errors.add("SBB_REUSE_VALIDITY_INVALID:valid_from")
    if validity_until is None:
        errors.add("SBB_REUSE_VALIDITY_INVALID:expires_at")
    if validity_from is not None and validity_until is not None and validity_until <= validity_from:
        errors.add("SBB_REUSE_VALIDITY_INVALID:window")

    top_expiry = parse_dt(record.get("expires_at"))
    if top_expiry is None:
        errors.add("SBB_EXPIRY_INVALID")
    elif validity_until is not None and top_expiry != validity_until:
        errors.add("SBB_EXPIRY_MISMATCH")

    freshness = record.get("freshness")
    evaluated_at = None
    max_age_days = None
    if not isinstance(freshness, dict):
        errors.add("SBB_FRESHNESS_MISSING")
        freshness = {}
    evaluated_at = parse_dt(freshness.get("evaluated_at"))
    if evaluated_at is None:
        errors.add("SBB_FRESHNESS_INVALID:evaluated_at")
    if not _is_hex64(freshness.get("source_digest")):
        errors.add("SBB_FRESHNESS_INVALID:source_digest")
    elif freshness.get("source_digest") != source_fingerprint(record):
        errors.add("SBB_FRESHNESS_SOURCE_MISMATCH")
    max_age = freshness.get("max_age_days")
    if isinstance(max_age, int) and not isinstance(max_age, bool) and max_age > 0:
        max_age_days = max_age
    else:
        errors.add("SBB_FRESHNESS_INVALID:max_age_days")

    now_dt = _now_dt(now)
    if now_dt is not None:
        if validity_from is not None and now_dt < validity_from:
            errors.add("SBB_DECISION_NOT_YET_VALID")
        if validity_until is not None and now_dt >= validity_until:
            errors.add("SBB_STALE_DECISION:EXPIRED")
        if top_expiry is not None and now_dt >= top_expiry:
            errors.add("SBB_STALE_DECISION:EXPIRED")
        if evaluated_at is not None and now_dt < evaluated_at:
            errors.add("SBB_FRESHNESS_INVALID:future")
        if (evaluated_at is not None and max_age_days is not None
                and now_dt - evaluated_at > timedelta(days=max_age_days)):
            errors.add("SBB_STALE_DECISION:FRESHNESS_MAX_AGE")

    # SBB is design-only and must never self-authorize installation.
    if record.get("install_authorized") not in (False, None):
        errors.add("SBB_DESIGN_RECORD_CLAIMS_INSTALL")

    if registry is not None:
        decisions = registry.get("decisions", []) if isinstance(registry, dict) else []
        found = next((d for d in decisions
                      if isinstance(d, dict)
                      and d.get("decision_id") == record.get("decision_id")), None)
        if found is None:
            errors.add("SBB_DECISION_NOT_IN_REGISTRY")
        elif (found.get("output_digest") != record.get("output_digest")
              or found.get("decision") != record.get("decision")):
            errors.add("SBB_REGISTRY_RECORD_MISMATCH")

    return sorted(errors)


def validate_registry(registry: dict, *, now=None,
                      root: str | Path | None = None) -> list[str]:
    """Validate the single shared SBB decision registry."""
    if not isinstance(registry, dict):
        return ["SBB_REGISTRY_NOT_OBJECT"]
    errors: set[str] = set()
    if registry.get("schema_version") != SCHEMA_VERSION:
        errors.add("SBB_REGISTRY_SCHEMA_INVALID")
    if registry.get("kind") != REGISTRY_KIND:
        errors.add("SBB_REGISTRY_KIND_INVALID")
    if registry.get("registry_id") != REGISTRY_ID:
        errors.add("SBB_REGISTRY_IDENTITY_INVALID")
    if not _text(registry.get("claim_ceiling")):
        errors.add("SBB_CLAIM_CEILING_MISSING")
    decisions = registry.get("decisions")
    if not isinstance(decisions, list) or not decisions:
        return sorted(errors | {"SBB_REGISTRY_DECISIONS_MISSING"})

    seen_ids: set[str] = set()
    seen_concepts: dict[str, tuple] = {}
    for idx, record in enumerate(decisions):
        if not isinstance(record, dict):
            errors.add(f"SBB_DECISION_NOT_OBJECT:{idx}")
            continue
        did = record.get("decision_id")
        if _text(did):
            if did in seen_ids:
                errors.add(f"SBB_DECISION_ID_DUPLICATE:{did}")
            seen_ids.add(did)
        rec_errors = validate_decision(record, now=now, root=root)
        errors.update(rec_errors)
        # One concept/outcome may have only one digest/selection.
        concept = record.get("outcome_id") or record.get("selected_tool_id") or did
        if _text(concept):
            sig = (record.get("decision"), record.get("output_digest"))
            if concept in seen_concepts and seen_concepts[concept] != sig:
                errors.add(f"SBB_CONCEPT_CONFLICT:{concept}")
            seen_concepts[concept] = sig
    return sorted(errors)


def validate_registry_collection(registries) -> list[str]:
    """Reject a second SBB registry (single registry is an invariant)."""
    if not isinstance(registries, (list, tuple)):
        return ["SBB_REGISTRY_COLLECTION_INVALID"]
    if len(registries) == 0:
        return ["SBB_REGISTRY_MISSING"]
    if len(registries) > 1:
        return ["SBB_SECOND_REGISTRY"]
    only = registries[0]
    if not isinstance(only, dict):
        return ["SBB_REGISTRY_NOT_OBJECT"]
    errors: set[str] = set()
    if only.get("kind") != REGISTRY_KIND:
        errors.add("SBB_REGISTRY_KIND_INVALID")
    if only.get("registry_id") != REGISTRY_ID:
        errors.add("SBB_REGISTRY_IDENTITY_INVALID")
    return sorted(errors)


def discover_registry_files(root: str | Path) -> list[Path]:
    """Find every JSON file under ``root`` claiming to be an SBB registry."""
    base = Path(root)
    found: list[Path] = []
    if not base.exists():
        return found
    for path in sorted(base.rglob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(data, dict) and data.get("kind") == REGISTRY_KIND:
            found.append(path)
    return found


def validate_registry_directory(root: str | Path, *, now=None,
                                require_decision: bool = True) -> list[str]:
    """Validate that a directory tree contains exactly ONE SBB registry."""
    files = discover_registry_files(root)
    if len(files) == 0:
        return ["SBB_REGISTRY_MISSING"]
    if len(files) > 1:
        return ["SBB_SECOND_REGISTRY"]
    registry = load_json(files[0])
    errors = validate_registry_collection([registry])
    errors.extend(validate_registry(registry, now=now))
    return sorted(set(errors))


def validate_consumer_receipt(receipt: dict, record: dict, *, now=None) -> list[str]:
    """Validate one consumer receipt against the exact shared decision record."""
    if not isinstance(receipt, dict):
        return ["SBB_CONSUMER_RECEIPT_MISSING"]
    errors: set[str] = set()
    if receipt.get("kind") != RECEIPT_KIND:
        errors.add("SBB_CONSUMER_RECEIPT_KIND_INVALID")
    consumer = receipt.get("consumer")
    if consumer not in REQUIRED_CONSUMERS:
        errors.add(f"SBB_CONSUMER_UNKNOWN:{consumer}")
        return sorted(errors)

    for key in ("receipt_id", "decision_id", "output_digest", "registry_ref",
                "consumed_at", "effect", "claim_ceiling", "consumer_stage"):
        if not _text(receipt.get(key)):
            errors.add(f"SBB_CONSUMER_RECEIPT_FIELD_MISSING:{consumer}:{key}")
    if consumer == "FDE_TRC":
        if receipt.get("consumer_stage") != "EXECUTE_TRC":
            errors.add(f"SBB_CONSUMER_STAGE_MISMATCH:{consumer}")
    elif receipt.get("consumer_stage") != "DESIGN_COMPILE":
        errors.add(f"SBB_CONSUMER_STAGE_MISMATCH:{consumer}")

    decision_id = record.get("decision_id") if isinstance(record, dict) else None
    out_digest = record.get("output_digest") if isinstance(record, dict) else None
    if receipt.get("decision_id") != decision_id:
        errors.add(f"SBB_CONSUMER_DECISION_MISMATCH:{consumer}")
    if receipt.get("output_digest") != out_digest or not _is_hex64(receipt.get("output_digest")):
        errors.add(f"SBB_CONSUMER_DIGEST_MISMATCH:{consumer}")

    # Pending/incomplete consumer receipt is not an actual receipt.
    if receipt.get("pending") is True:
        errors.add(f"SBB_CONSUMER_RECEIPT_PENDING:{consumer}")
    for key in ("receipt_id", "effect", "registry_ref", "consumed_at"):
        if _is_pending_str(receipt.get(key)):
            errors.add(f"SBB_CONSUMER_RECEIPT_PENDING:{consumer}")

    consumed_at = parse_dt(receipt.get("consumed_at"))
    if consumed_at is None:
        errors.add(f"SBB_CONSUMER_RECEIPT_FIELD_MISSING:{consumer}:consumed_at")
    now_dt = _now_dt(now)
    reuse = record.get("reuse_validity", {}) if isinstance(record, dict) else {}
    valid_from = parse_dt(reuse.get("valid_from")) if isinstance(reuse, dict) else None
    valid_until = parse_dt(reuse.get("expires_at")) if isinstance(reuse, dict) else None
    if consumed_at is not None:
        if now_dt is not None and consumed_at > now_dt:
            errors.add(f"SBB_CONSUMER_RECEIPT_FUTURE:{consumer}")
        if valid_from is not None and consumed_at < valid_from:
            errors.add(f"SBB_CONSUMER_RECEIPT_BEFORE_VALIDITY:{consumer}")
        if valid_until is not None and consumed_at >= valid_until:
            errors.add(f"SBB_CONSUMER_RECEIPT_AFTER_EXPIRY:{consumer}")

    # Honest claim boundary.
    if receipt.get("claim_ceiling") != CLAIM_CEILING:
        errors.add(f"SBB_CLAIM_CEILING_INVALID:{consumer}")
    if receipt.get("host_authenticity_verified") is True:
        errors.add(f"SBB_HOST_AUTHENTICITY_OVERCLAIM:{consumer}")
    if receipt.get("synthetic") is True:
        if not _text(receipt.get("receipt_origin")):
            errors.add(f"SBB_SYNTHETIC_RECEIPT_ORIGIN_MISSING:{consumer}")
        if receipt.get("claim_ceiling") != CLAIM_CEILING:
            errors.add(f"SBB_SYNTHETIC_RECEIPT_OVERCLAIM:{consumer}")

    # An install claim without even a grant reference is rejected here.
    if (receipt.get("installed") is True or receipt.get("install_attempted") is True) \
            and not _text(receipt.get("grant_id")):
        errors.add("SBB_INSTALL_WITHOUT_GRANT:FDE_TRC")
    return sorted(errors)


def verify_dual_consumption(record: dict, receipts, *, now=None,
                            root: str | Path | None = None) -> list[str]:
    """Require the SAME decision_id/output_digest in Compiler PACK03/PACK04
    AND the FDE TRC consumer receipt.
    """
    if not isinstance(receipts, list):
        return ["SBB_CONSUMER_RECEIPT_MISSING"]
    errors: list[str] = list(validate_decision(record, now=now, root=root))
    reuse = record.get("reuse_validity", {}) if isinstance(record, dict) else {}
    if isinstance(reuse, dict) and reuse.get("reusable") is not True:
        errors.append("SBB_DECISION_NOT_REUSABLE")

    by_consumer: dict[str, list[dict]] = {c: [] for c in REQUIRED_CONSUMERS}
    for receipt in receipts:
        if isinstance(receipt, dict) and receipt.get("consumer") in by_consumer:
            by_consumer[receipt["consumer"]].append(receipt)

    digests: set = set()
    decision_ids: set = set()
    for consumer in REQUIRED_CONSUMERS:
        entries = by_consumer[consumer]
        if not entries:
            errors.append(f"SBB_CONSUMER_RECEIPT_MISSING:{consumer}")
            continue
        for receipt in entries:
            errors.extend(validate_consumer_receipt(receipt, record, now=now))
            digests.add(receipt.get("output_digest"))
            decision_ids.add(receipt.get("decision_id"))

    record_digest = record.get("output_digest") if isinstance(record, dict) else None
    record_id = record.get("decision_id") if isinstance(record, dict) else None
    if digests and (len(digests) > 1 or record_digest not in digests):
        errors.append("SBB_DUAL_CONSUMER_DIGEST_MISMATCH")
    if decision_ids and (len(decision_ids) > 1 or record_id not in decision_ids):
        errors.append("SBB_DUAL_CONSUMER_DECISION_MISMATCH")
    return sorted(set(errors))


def validate_install_grant(record: dict, grant: dict, *, now=None) -> list[str]:
    """Validate a TRC consumer/install grant bound to the exact decision record."""
    if not isinstance(grant, dict) or not grant:
        return ["SBB_INSTALL_WITHOUT_GRANT"]
    errors: set[str] = set()
    if grant.get("kind") != GRANT_KIND:
        errors.add("SBB_GRANT_KIND_INVALID")
    for key in ("grant_id", "decision_id", "output_digest", "tool_id",
                "owner", "scope", "issued_at", "expires_at", "status"):
        if not _text(grant.get(key)):
            errors.add(f"SBB_GRANT_FIELD_MISSING:{key}")
    if grant.get("decision_id") != record.get("decision_id"):
        errors.add("SBB_GRANT_DECISION_MISMATCH")
    if grant.get("output_digest") != record.get("output_digest"):
        errors.add("SBB_GRANT_DIGEST_MISMATCH")
    selected = record.get("selected_tool_id")
    if _text(selected) and grant.get("tool_id") != selected:
        errors.add("SBB_GRANT_TOOL_MISMATCH")
    if grant.get("status") not in ("ACTIVE", "GRANTED"):
        errors.add(f"SBB_GRANT_NOT_ACTIVE:{grant.get('status')}")
    actions = grant.get("authorized_actions")
    if not isinstance(actions, list) or not actions:
        errors.add("SBB_GRANT_ACTIONS_MISSING")
    elif "CONSUME_DECISION" not in actions:
        errors.add("SBB_GRANT_ACTION_MISSING:CONSUME_DECISION")
    issued = parse_dt(grant.get("issued_at"))
    expires = parse_dt(grant.get("expires_at"))
    if issued is None:
        errors.add("SBB_GRANT_FIELD_INVALID:issued_at")
    if expires is None:
        errors.add("SBB_GRANT_FIELD_INVALID:expires_at")
    if issued is not None and expires is not None and expires <= issued:
        errors.add("SBB_GRANT_FIELD_INVALID:window")
    reuse_until = parse_dt(record.get("expires_at")) if isinstance(record, dict) else None
    if expires is not None and reuse_until is not None and expires > reuse_until:
        errors.add("SBB_GRANT_OUTLIVES_DECISION")
    now_dt = _now_dt(now)
    if now_dt is not None:
        if issued is not None and now_dt < issued:
            errors.add("SBB_GRANT_NOT_YET_VALID")
        if expires is not None and now_dt >= expires:
            errors.add("SBB_GRANT_EXPIRED")
    return sorted(errors)


def validate_trc_install(record: dict, *, grant=None, receipt=None,
                         now=None, root: str | Path | None = None) -> list[str]:
    """FDE TRC realization gate: no install/activation without a valid grant,
    and the actual consumer receipt must bind the same decision id/digest.
    """
    errors: list[str] = list(validate_decision(record, now=now, root=root))
    if not isinstance(grant, dict) or not grant:
        errors.append("SBB_INSTALL_WITHOUT_GRANT")
        grant_ok = False
    else:
        grant_errors = validate_install_grant(record, grant, now=now)
        errors.extend(grant_errors)
        grant_ok = not grant_errors

    if receipt is None:
        errors.append("SBB_CONSUMER_RECEIPT_MISSING:FDE_TRC")
        return sorted(set(errors))
    errors.extend(validate_consumer_receipt(receipt, record, now=now))
    if receipt.get("consumer") != "FDE_TRC":
        errors.append("SBB_TRC_RECEIPT_CONSUMER_INVALID")

    wants_install = (
        receipt.get("installed") is True
        or receipt.get("install_attempted") is True
        or receipt.get("install_state") in ("INSTALLED", "ACTIVE")
    )
    if wants_install:
        actions = grant.get("authorized_actions") if isinstance(grant, dict) else None
        if not grant_ok or not isinstance(actions, list) or "INSTALL" not in actions:
            errors.append("SBB_INSTALL_WITHOUT_GRANT:ACTION_NOT_GRANTED")
    if (isinstance(grant, dict) and grant
            and _text(receipt.get("grant_id"))
            and receipt.get("grant_id") != grant.get("grant_id")):
        errors.append("SBB_INSTALL_GRANT_REF_MISMATCH")
    if wants_install and not _text(receipt.get("grant_id")):
        errors.append("SBB_INSTALL_WITHOUT_GRANT:GRANT_REF_MISSING")
    return sorted(set(errors))
