"""AES v1.0.0 — governance, change control and convergence (REQ-AES-121).

Single CR namespace/crosswalk (20 CRs), Owner decision + impact analysis
inputs, CEE fixed DESCRIPTIVE_ONLY (no relative-advantage gate), nonblocking
optional-only items, governance overhead metric, exception discipline
(named CR + scope + expiry + rollback) and fail-closed rejection of second
SSOT / second plan / second scheduler / ruleset-modification claims.

This module never modifies GitHub rulesets or required checks.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_VERSION = 1
CR_NAMESPACE = "CR-V1"
EXPECTED_CR_COUNT = 20
SEVERITIES = ("P0", "P1", "P2")
CR_TSV_HEADERS = (
    "cr_id",
    "severity",
    "summary",
    "linked_reqs",
    "closure_gate",
    "closure_required",
    "owner",
    "status",
)
CR_ID_RE = re.compile(r"^(CR-[A-Z0-9]+)-(\d{2})$")

CEE_FIXED_MODE = "DESCRIPTIVE_ONLY"
NONBLOCKING_OPTIONAL_ITEMS = (
    "OWNER_WORK_LICENSE_SELECTION",
    "EXTERNAL_INDEPENDENT_EVALUATION",
    "J5_HOST_SIGNATURE",
)
OVERHEAD_THRESHOLD = 3.0
OVERHEAD_THRESHOLD_BASIS = (
    "bounded heuristic (REQ+CR)/named workstreams <= 3.0; descriptive only, not proof"
)

OWNER_DECISIONS = (
    "ACCEPT",
    "REJECT",
    "DEFER",
    "APPROVE",
    "ADDRESSED_BY_V1_SCOPE",
    "CLOSED",
)

_PENDING_MARKERS = ("PENDING", "NOT_RUN", "TODO", "TBD")
R14_RESEARCH_REL = (
    "research/aes-v1.0.0-ambp-r14-review-2026-12-23/deliverable/AMBP"
)


def canonical_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def canonical_digest(obj) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def dump_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def resolve_cr_register_path(repo_root: str | Path | None = None) -> Path:
    """Canonical AMBP CR register first, r14 research deliverable fallback."""
    if repo_root is None:
        here = Path(__file__).resolve()
        repo_root = next((p for p in here.parents
                          if (p / "AMBP").is_dir() or (p / "AES" / "AMBP").is_dir()),
                         here.parents[3])
    root = Path(repo_root)
    candidates = (
        root / "AES" / "AMBP" / "governance" / "CR-REGISTER.tsv",
        root / "AMBP" / "r20" / "governance" / "CR-REGISTER.tsv",
        root / "AMBP" / "r19" / "governance" / "CR-REGISTER.tsv",
        root / "AMBP" / "governance" / "CR-REGISTER.tsv",
        root / "runtime" / "AMBP" / "r20" / "governance" / "CR-REGISTER.tsv",
        root / "runtime" / "AMBP" / "r19" / "governance" / "CR-REGISTER.tsv",
        root / R14_RESEARCH_REL / "governance" / "CR-REGISTER.tsv",
    )
    for cand in candidates:
        if cand.is_file():
            return cand
    raise FileNotFoundError("CR-REGISTER.tsv not found in canonical or r14 fallback")


def _text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _nonempty_str_list(value) -> bool:
    return isinstance(value, list) and bool(value) and all(_text(v) for v in value)


def parse_dt(value):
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


def _now_dt(now):
    if now is None:
        return None
    if isinstance(now, datetime):
        return now if now.tzinfo is not None else now.replace(tzinfo=timezone.utc)
    return parse_dt(now)


def _truthy_claim(value) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        return value.strip().lower() not in (
            "", "false", "no", "none", "null", "0", "off", "disabled", "unchanged",
        )
    if isinstance(value, (list, dict)):
        return bool(value)
    return bool(value)


# ---------------------------------------------------------------------------
# CR register: single namespace, parser, crosswalk
# ---------------------------------------------------------------------------

def _split_linked_reqs(raw: str) -> list[int]:
    out: list[int] = []
    for token in str(raw or "").replace(";", ",").split(","):
        token = token.strip()
        if not token:
            continue
        digits = token.replace("REQ-AES-", "").strip()
        if digits.isdigit():
            value = int(digits)
            if value not in out:
                out.append(value)
    return out


def _split_gates(raw: str) -> list[str]:
    return [tok.strip() for tok in str(raw or "").split("/") if tok.strip()]


def load_cr_register(path: str | Path) -> list[dict]:
    """Parse the single CR register TSV (20 CR rows)."""
    target = Path(path)
    with target.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        names = tuple(reader.fieldnames or ())
        if names[:len(CR_TSV_HEADERS)] != CR_TSV_HEADERS:
            raise ValueError(
                f"CR register headers invalid: {reader.fieldnames!r}")
        rows: list[dict] = []
        for raw in reader:
            linked = _split_linked_reqs(raw.get("linked_reqs", ""))
            row = {
                "cr_id": (raw.get("cr_id") or "").strip(),
                "severity": (raw.get("severity") or "").strip(),
                "summary": (raw.get("summary") or "").strip(),
                "linked_reqs": linked,
                "linked_req_ids": [f"REQ-AES-{n:03d}" for n in linked],
                "closure_gate": (raw.get("closure_gate") or "").strip(),
                "closure_gates": _split_gates(raw.get("closure_gate", "")),
                "closure_required": (raw.get("closure_required") or "").strip(),
                "owner": (raw.get("owner") or "").strip(),
                "status": (raw.get("status") or "").strip(),
                "closure_evidence": [
                    x.strip() for x in (raw.get("closure_evidence") or "").split(";")
                    if x.strip()
                ],
                "owner_decision_ref": (raw.get("owner_decision_ref") or "").strip(),
                "owner_decision_status": (raw.get("owner_decision_status") or "").strip(),
            }
            row["namespace"] = cr_namespace_of(row["cr_id"])
            rows.append(row)
    return rows


def cr_namespace_of(cr_id: str) -> str | None:
    match = CR_ID_RE.match(cr_id or "")
    return match.group(1) if match else None


def expected_cr_ids() -> list[str]:
    return [f"{CR_NAMESPACE}-{i:02d}" for i in range(1, EXPECTED_CR_COUNT + 1)]


def validate_cr_register(crs, *, known_req_ids=None, strict_count: bool = True) -> list[str]:
    errors: set[str] = set()
    if not isinstance(crs, list) or not crs:
        return ["CR_REGISTER_EMPTY"]
    if strict_count and len(crs) != EXPECTED_CR_COUNT:
        errors.add(f"CR_COUNT_MISMATCH:{len(crs)}")
    req_universe = set(known_req_ids) if known_req_ids is not None else None
    seen: set[str] = set()
    for idx, cr in enumerate(crs):
        if not isinstance(cr, dict):
            errors.add(f"CR_NOT_OBJECT:{idx}")
            continue
        cid = cr.get("cr_id")
        if not _text(cid):
            errors.add(f"CR_FIELD_MISSING:{idx}:cr_id")
            continue
        if cid in seen:
            errors.add(f"CR_ID_DUPLICATE:{cid}")
        seen.add(cid)
        ns = cr_namespace_of(cid)
        if ns is None:
            errors.add(f"CR_ID_INVALID:{cid}")
        elif ns != CR_NAMESPACE:
            errors.add(f"CR_NAMESPACE_FOREIGN:{ns}")
        for field in ("severity", "summary", "closure_required", "owner", "status"):
            if not _text(cr.get(field)):
                errors.add(f"CR_FIELD_MISSING:{cid}:{field}")
        if cr.get("severity") not in SEVERITIES and _text(cr.get("severity")):
            errors.add(f"CR_SEVERITY_INVALID:{cid}:{cr.get('severity')}")
        if _text(cr.get("owner")) and not any(
                tok in str(cr.get("owner")) for tok in ("Main", "Owner")):
            errors.add(f"CR_OWNER_INVALID:{cid}")
        linked = cr.get("linked_reqs")
        if not isinstance(linked, list) or not linked:
            errors.add(f"CR_LINKED_REQS_MISSING:{cid}")
        else:
            if len(set(linked)) != len(linked):
                errors.add(f"CR_LINKED_REQS_DUPLICATE:{cid}")
            for n in linked:
                if not isinstance(n, int) or isinstance(n, bool) or n <= 0:
                    errors.add(f"CR_LINKED_REQ_INVALID:{cid}:{n}")
                    continue
                req_id = f"REQ-AES-{n:03d}"
                if req_universe is not None and req_id not in req_universe:
                    errors.add(f"CR_LINKED_REQ_UNKNOWN:{cid}:{req_id}")
        gates = cr.get("closure_gates")
        if not isinstance(gates, list) or not gates:
            if not _text(cr.get("closure_gate")):
                errors.add(f"CR_CLOSURE_GATE_MISSING:{cid}")
        if _text(cr.get("status")) and str(cr.get("status")).startswith("CLOSED"):
            if not _text(cr.get("owner_decision_ref")):
                errors.add(f"CLOSED_CR_OWNER_DECISION_REF_MISSING:{cid}")
            if not (cr.get("closure_evidence") or []):
                errors.add(f"CLOSED_CR_EVIDENCE_MISSING:{cid}")
    if strict_count and len(crs) == EXPECTED_CR_COUNT and seen != set(expected_cr_ids()):
        errors.add("CR_ID_SET_INVALID")
    return sorted(errors)


def build_cr_crosswalk(crs, *, source: str | None = None,
                       known_req_ids=None) -> dict:
    """Build the single CR-V1 crosswalk (obligations preserved, not deleted)."""
    rows = []
    all_reqs: set[str] = set()
    gate_index: dict[str, list[str]] = {}
    for cr in crs:
        linked_ids = list(cr.get("linked_req_ids") or
                          [f"REQ-AES-{n:03d}" for n in cr.get("linked_reqs", [])])
        gates = list(cr.get("closure_gates") or _split_gates(cr.get("closure_gate", "")))
        all_reqs.update(linked_ids)
        for gate in gates:
            gate_index.setdefault(gate, []).append(cr["cr_id"])
        rows.append({
            "cr_id": cr["cr_id"],
            "namespace": cr.get("namespace") or cr_namespace_of(cr["cr_id"]),
            "severity": cr.get("severity"),
            "summary": cr.get("summary"),
            "linked_reqs": linked_ids,
            "closure_gates": gates,
            "closure_required": cr.get("closure_required"),
            "owner": cr.get("owner"),
            "status": cr.get("status"),
        })
    crosswalk = {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_V1_CR_CROSSWALK",
        "namespace": CR_NAMESPACE,
        "cr_count": len(rows),
        "cr_ids": [r["cr_id"] for r in rows],
        "crosswalk": rows,
        "linked_req_ids": sorted(all_reqs),
        "gate_index": {k: sorted(set(v)) for k, v in sorted(gate_index.items())},
        "legacy_namespaces": [],
        "namespace_policy": "single canonical namespace CR-V1; research-local CR obligations map into CR-V1 without deletion",
        "obligations_preserved": True,
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    if source is not None:
        crosswalk["source"] = source
    if known_req_ids is not None:
        unknown = sorted(r for r in all_reqs if r not in set(known_req_ids))
        if unknown:
            crosswalk["unknown_linked_reqs"] = unknown
    return crosswalk


def validate_single_cr_namespace(sources) -> list[str]:
    """Reject duplicate namespaces and duplicate CR ids across sources."""
    if not isinstance(sources, (list, tuple)) or not sources:
        return ["CR_NAMESPACE_SOURCE_MISSING"]
    errors: set[str] = set()
    ns_counts: dict[str, int] = {}
    cr_owner: dict[str, str] = {}
    obligation_owner: dict[str, str] = {}
    for source in sources:
        if not isinstance(source, dict):
            errors.add("CR_NAMESPACE_SOURCE_INVALID")
            continue
        ns = source.get("namespace")
        entries = source.get("entries", [])
        if not _text(ns):
            errors.add("CR_NAMESPACE_MISSING")
            ns = "?"
        ns_counts[ns] = ns_counts.get(ns, 0) + 1
        if ns != CR_NAMESPACE:
            errors.add(f"CR_NAMESPACE_FOREIGN:{ns}")
        if not isinstance(entries, list):
            errors.add(f"CR_NAMESPACE_ENTRIES_INVALID:{ns}")
            continue
        for cr in entries:
            if not isinstance(cr, dict):
                errors.add(f"CR_ENTRY_NOT_OBJECT:{ns}")
                continue
            cid = cr.get("cr_id")
            if not _text(cid):
                errors.add(f"CR_ID_MISSING:{ns}")
                continue
            if cid in cr_owner and cr_owner[cid] == ns:
                errors.add(f"CR_ID_DUPLICATE:{cid}")
            if cid in cr_owner and cr_owner[cid] != ns:
                errors.add(f"CR_NAMESPACE_CROSS_DUPLICATE:{cid}")
            cr_owner[cid] = ns
            # Same obligation content under another namespace/id is duplicate.
            obligation = canonical_digest({
                "summary": cr.get("summary"),
                "linked_reqs": cr.get("linked_reqs"),
                "closure_required": cr.get("closure_required"),
            })
            if obligation in obligation_owner and obligation_owner[obligation] != cid:
                errors.add(f"CR_NAMESPACE_OBLIGATION_DUPLICATE:{cid}")
            obligation_owner[obligation] = cid
    for ns, count in ns_counts.items():
        if count > 1:
            errors.add(f"CR_NAMESPACE_DUPLICATE:{ns}")
    return sorted(errors)


# ---------------------------------------------------------------------------
# Owner decision / impact / ABAR-Grant inputs
# ---------------------------------------------------------------------------

def validate_owner_decision(record: dict, *, cr_ids=None) -> list[str]:
    if not isinstance(record, dict):
        return ["OWNER_DECISION_NOT_OBJECT"]
    errors: set[str] = set()
    for key in ("cr_id", "owner", "decision", "rationale"):
        if not _text(record.get(key)):
            errors.add(f"OWNER_DECISION_FIELD_MISSING:{key}")
    cid = record.get("cr_id")
    if cr_ids is not None and _text(cid) and cid not in set(cr_ids):
        errors.add(f"OWNER_DECISION_CR_UNKNOWN:{cid}")
    if _text(record.get("decision")) and record.get("decision") not in OWNER_DECISIONS:
        errors.add(f"OWNER_DECISION_INVALID:{record.get('decision')}")
    impact = record.get("impact_analysis")
    if not isinstance(impact, dict):
        errors.add("OWNER_IMPACT_MISSING")
    else:
        for key in ("affected_reqs", "affected_gates", "affected_workstreams"):
            if not _nonempty_str_list(impact.get(key)):
                errors.add(f"OWNER_IMPACT_FIELD_MISSING:{key}")
        if not _text(impact.get("summary")):
            errors.add("OWNER_IMPACT_SUMMARY_MISSING")
    for key in ("abar_input", "grant_input"):
        val = record.get(key)
        if not (isinstance(val, dict) and bool(val) or _text(val)
                or _nonempty_str_list(val)):
            errors.add(f"OWNER_DECISION_FIELD_MISSING:{key}")
    return sorted(errors)


def build_owner_decision_inputs(crs, *, source: str | None = None) -> dict:
    """Derive the required Owner-decision / impact fields per CR.

    This produces *inputs required*; it never fabricates an Owner approval.
    """
    rows = []
    for cr in crs:
        closed = str(cr.get("status") or "").startswith("CLOSED")
        decision_value = "CLOSED" if closed else None
        decision_status = (cr.get("owner_decision_status") or
                           ("OWNER_DECISION_RECORDED" if closed else
                            "OWNER_DECISION_PENDING_INPUT"))
        rows.append({
            "cr_id": cr["cr_id"],
            "severity": cr.get("severity"),
            "owner": cr.get("owner"),
            "namespace": cr.get("namespace") or cr_namespace_of(cr["cr_id"]),
            "decision_required": True,
            "decision_value": decision_value,
            "decision_status": decision_status,
            "owner_decision_ref": cr.get("owner_decision_ref") or None,
            "closure_evidence": list(cr.get("closure_evidence") or []),
            "linked_reqs": list(cr.get("linked_req_ids") or
                                [f"REQ-AES-{n:03d}" for n in cr.get("linked_reqs", [])]),
            "closure_gates": list(cr.get("closure_gates") or
                                  _split_gates(cr.get("closure_gate", ""))),
            "required_decision_fields": ["cr_id", "owner", "decision", "rationale"],
            "required_impact_fields": [
                "affected_reqs", "affected_gates", "affected_workstreams", "summary",
            ],
            "abar_input": True,
            "grant_input": True,
            "status": cr.get("status"),
        })
    out = {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_V1_OWNER_DECISION_INPUTS",
        "cr_count": len(rows),
        "decisions": rows,
        "note": "required Owner-decision/impact fields per CR; no Owner approval is fabricated",
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    if source is not None:
        out["source"] = source
    return out


def build_abar_grant_inputs(crs, *, source: str | None = None) -> dict:
    gate_index: dict[str, list[str]] = {}
    p0: list[str] = []
    for cr in crs:
        gates = list(cr.get("closure_gates") or _split_gates(cr.get("closure_gate", "")))
        for gate in gates:
            gate_index.setdefault(gate, []).append(cr["cr_id"])
        if cr.get("severity") == "P0":
            p0.append(cr["cr_id"])
    out = {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_V1_ABAR_GRANT_INPUTS",
        "cr_count": len(crs),
        "p0_cr_ids": sorted(p0),
        "gate_index": {k: sorted(set(v)) for k, v in sorted(gate_index.items())},
        "grant_input": {
            "must_reference_cr": True,
            "cr_ids": [cr["cr_id"] for cr in crs],
            "requires": [
                "owner_decision",
                "impact_analysis",
                "current_ambp_digest",
                "fresh_abar",
                "exact_oracle",
                "current_plan",
            ],
            "closure_required_all": all(bool(cr.get("closure_required")) for cr in crs),
        },
        "abar_input": {
            "must_reference_cr": True,
            "requires_owner_decision": True,
            "requires_impact_analysis": True,
        },
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    if source is not None:
        out["source"] = source
    return out


# ---------------------------------------------------------------------------
# CEE DESCRIPTIVE_ONLY enforcement
# ---------------------------------------------------------------------------

_CEE_FORBIDDEN_KEYS = (
    "superiority_gate",
    "relative_advantage_gate",
    "comparative_gate",
    "cee_gate",
    "release_gate_on_cee",
    "advantage_threshold",
    "superiority_threshold",
    "relative_advantage_threshold",
)


def _cee_mode_from(policy: dict):
    for key in ("cee_claim", "mode", "claim"):
        if key in policy:
            return policy.get(key)
    nested = policy.get("cee")
    if isinstance(nested, dict):
        for key in ("mode", "claim", "cee_claim"):
            if key in nested:
                return nested.get(key)
    return None


def _scan_cee_gates(obj, errors: set[str], path: str = "") -> None:
    if isinstance(obj, dict):
        for key, value in obj.items():
            lower = str(key).lower()
            if lower in _CEE_FORBIDDEN_KEYS and _truthy_claim(value):
                errors.add(f"CEE_SUPERIORITY_GATE_FORBIDDEN:{key}")
            _scan_cee_gates(value, errors, f"{path}.{key}")
    elif isinstance(obj, list):
        for item in obj:
            _scan_cee_gates(item, errors, path)


def validate_cee_policy(policy: dict) -> list[str]:
    if not isinstance(policy, dict):
        return ["CEE_POLICY_NOT_OBJECT"]
    errors: set[str] = set()
    mode = _cee_mode_from(policy)
    if mode != CEE_FIXED_MODE:
        errors.add(f"CEE_MODE_INVALID:{mode}")
    _scan_cee_gates(policy, errors)
    if "missing_telemetry_value" in policy and policy.get("missing_telemetry_value") is not None:
        errors.add("CEE_MISSING_TELEMETRY_MUST_BE_NULL")
    budget = policy.get("budget")
    if isinstance(budget, dict) and "missing_telemetry_value" in budget \
            and budget.get("missing_telemetry_value") is not None:
        errors.add("CEE_MISSING_TELEMETRY_MUST_BE_NULL")
    telemetry = policy.get("telemetry")
    if isinstance(telemetry, dict):
        for key in ("missing_value", "missing_telemetry_value", "default"):
            if key in telemetry and telemetry.get(key) is not None:
                errors.add("CEE_MISSING_TELEMETRY_MUST_BE_NULL")
    return sorted(errors)


def build_cee_policy_check(policy: dict) -> dict:
    errors = validate_cee_policy(policy)
    mode = _cee_mode_from(policy) if isinstance(policy, dict) else None
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_V1_CEE_POLICY_CHECK",
        "required_mode": CEE_FIXED_MODE,
        "observed_mode": mode,
        "relative_advantage_gate": False,
        "superiority_gate": False,
        "missing_telemetry_value": None,
        "errors": errors,
        "enforced": not errors,
        "claim": "CEE is DESCRIPTIVE_ONLY; no relative-advantage or superiority release gate; missing telemetry stays null/NOT_MEASURED",
        "claim_ceiling": "TEST_ENV_ONLY",
    }


# ---------------------------------------------------------------------------
# Nonblocking optional-only items
# ---------------------------------------------------------------------------

def _scan_optional_blocking(obj, errors: set[str]) -> None:
    if isinstance(obj, dict):
        item_id = obj.get("id") or obj.get("name") or obj.get("item")
        if item_id in NONBLOCKING_OPTIONAL_ITEMS:
            if any(obj.get(k) is True for k in ("blocking", "required", "gate", "release_gate")):
                errors.add(f"OPTIONAL_ITEM_BLOCKING:{item_id}")
        for value in obj.values():
            _scan_optional_blocking(value, errors)
    elif isinstance(obj, list):
        for item in obj:
            _scan_optional_blocking(item, errors)


def validate_nonblocking_optional(profile: dict, *, classifications: dict | None = None) -> list[str]:
    if not isinstance(profile, dict):
        return ["NONBLOCKING_PROFILE_NOT_OBJECT"]
    errors: set[str] = set()
    items = profile.get("nonblocking")
    if not isinstance(items, list):
        items = []
    for required in NONBLOCKING_OPTIONAL_ITEMS:
        if required not in items:
            errors.add(f"NONBLOCKING_ITEM_MISSING:{required}")
    for list_key in ("blocking_gates", "required_gates", "blocking_required_checks",
                     "release_blocking"):
        container = profile.get(list_key)
        if isinstance(container, list):
            for item in container:
                if item in NONBLOCKING_OPTIONAL_ITEMS:
                    errors.add(f"OPTIONAL_ITEM_BLOCKING:{item}")
    optional_items = profile.get("optional_items")
    if isinstance(optional_items, dict):
        for item_id, meta in optional_items.items():
            if item_id in NONBLOCKING_OPTIONAL_ITEMS and isinstance(meta, dict):
                if any(meta.get(k) is True for k in ("blocking", "required", "gate")):
                    errors.add(f"OPTIONAL_ITEM_BLOCKING:{item_id}")
    _scan_optional_blocking(profile, errors)
    if isinstance(classifications, dict):
        for item_id in NONBLOCKING_OPTIONAL_ITEMS:
            if item_id in classifications and _truthy_claim(classifications[item_id]):
                errors.add(f"OPTIONAL_ITEM_BLOCKING:{item_id}")
    return sorted(errors)


def build_nonblocking_optional_check(profile: dict) -> dict:
    errors = validate_nonblocking_optional(profile)
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_V1_NONBLOCKING_OPTIONAL_CHECK",
        "items": [
            {"id": item, "optional": True, "blocking": False}
            for item in NONBLOCKING_OPTIONAL_ITEMS
        ],
        "errors": errors,
        "enforced": not errors,
        "claim": "owner work license, external independent evaluation and J5/host signature are nonblocking optional-only",
        "claim_ceiling": "TEST_ENV_ONLY",
    }


# ---------------------------------------------------------------------------
# Second SSOT / plan / scheduler / ruleset modification claims
# ---------------------------------------------------------------------------

FORBIDDEN_CLAIM_KEYS = {
    "second_sbb_registry": "SECOND_SBB_REGISTRY_CLAIM",
    "second_sbb": "SECOND_SBB_REGISTRY_CLAIM",
    "second_plan_registry": "SECOND_PLAN_REGISTRY_CLAIM",
    "second_plan": "SECOND_PLAN_REGISTRY_CLAIM",
    "new_plan_registry": "SECOND_PLAN_REGISTRY_CLAIM",
    "second_requirement_ssot": "SECOND_REQUIREMENTS_SSOT_CLAIM",
    "second_requirements_ssot": "SECOND_REQUIREMENTS_SSOT_CLAIM",
    "second_requirement_registry": "SECOND_REQUIREMENTS_SSOT_CLAIM",
    "second_ssot": "SECOND_SSOT_CLAIM",
    "new_ssot": "SECOND_SSOT_CLAIM",
    "second_source_of_truth": "SECOND_SSOT_CLAIM",
    "second_scheduler": "SECOND_SCHEDULER_CLAIM",
    "new_scheduler": "SECOND_SCHEDULER_CLAIM",
    "schedulers": "SECOND_SCHEDULER_CLAIM",
    "new_planner": "SECOND_PLANNER_CLAIM",
    "second_planner": "SECOND_PLANNER_CLAIM",
    "new_runtime": "FOURTH_RUNTIME_CLAIM",
    "fourth_runtime": "FOURTH_RUNTIME_CLAIM",
    "runtimes": "FOURTH_RUNTIME_CLAIM",
    "new_daemon": "NEW_DAEMON_CLAIM",
    "daemons": "NEW_DAEMON_CLAIM",
    "new_resident_role": "NEW_RESIDENT_ROLE_CLAIM",
    "resident_roles": "NEW_RESIDENT_ROLE_CLAIM",
    "ruleset_modified": "RULESET_MODIFICATION_CLAIM",
    "ruleset_change": "RULESET_MODIFICATION_CLAIM",
    "ruleset_changed": "RULESET_MODIFICATION_CLAIM",
    "second_ruleset": "SECOND_RULESET_CLAIM",
    "required_check_identity_changed": "REQUIRED_CHECK_IDENTITY_CHANGE_CLAIM",
    "required_check_renamed": "REQUIRED_CHECK_IDENTITY_CHANGE_CLAIM",
    "add_required_check": "REQUIRED_CHECK_IDENTITY_CHANGE_CLAIM",
    "remove_required_check": "REQUIRED_CHECK_IDENTITY_CHANGE_CLAIM",
    "rename_required_check": "REQUIRED_CHECK_IDENTITY_CHANGE_CLAIM",
    "bypass_ruleset": "RULESET_MODIFICATION_CLAIM",
    "bypass_required_check": "REQUIRED_CHECK_IDENTITY_CHANGE_CLAIM",
}


def _scan_forbidden_claims(obj, errors: set[str]) -> None:
    if isinstance(obj, dict):
        for key, value in obj.items():
            lower = str(key).lower()
            if lower in FORBIDDEN_CLAIM_KEYS and _truthy_claim(value):
                errors.add(FORBIDDEN_CLAIM_KEYS[lower])
            _scan_forbidden_claims(value, errors)
    elif isinstance(obj, list):
        for item in obj:
            _scan_forbidden_claims(item, errors)


def validate_governance_claims(claims: dict) -> list[str]:
    """Reject claims of a second SBB/Plan/requirements SSOT, second scheduler or
    ruleset / required-check identity modification.
    """
    if not isinstance(claims, dict):
        return ["GOVERNANCE_CLAIMS_NOT_OBJECT"]
    errors: set[str] = set()
    _scan_forbidden_claims(claims, errors)
    ruleset = claims.get("ruleset")
    if isinstance(ruleset, dict):
        for before_key, after_key in (
            ("before_sha256", "after_sha256"),
            ("before_digest", "after_digest"),
            ("before", "after"),
        ):
            before = ruleset.get(before_key)
            after = ruleset.get(after_key)
            if before is not None and after is not None and before != after:
                errors.add("RULESET_MODIFICATION_CLAIM")
        checks_before = ruleset.get("required_checks_before")
        checks_after = ruleset.get("required_checks_after")
        if checks_before is not None and checks_after is not None \
                and checks_before != checks_after:
            errors.add("REQUIRED_CHECK_IDENTITY_CHANGE_CLAIM")
    return sorted(errors)


def guard_ruleset_unchanged(before, after) -> list[str]:
    """Fail-closed read-only comparison; this function never writes a ruleset."""
    if isinstance(before, (dict, list)) or isinstance(after, (dict, list)):
        same = canonical_digest(before) == canonical_digest(after)
    else:
        same = before == after
    return [] if same else ["RULESET_MODIFICATION_CLAIM"]


# ---------------------------------------------------------------------------
# Exceptions: named CR + scope + expiry + rollback
# ---------------------------------------------------------------------------

def validate_exception(entry: dict, *, cr_ids=None, now=None) -> list[str]:
    if not isinstance(entry, dict):
        return ["EXCEPTION_NOT_OBJECT"]
    errors: set[str] = set()
    cid = entry.get("cr_id")
    label = cid if _text(cid) else "?"
    for key in ("cr_id", "scope", "rollback"):
        val = entry.get(key)
        if key == "scope":
            if not (_text(val) or _nonempty_str_list(val)):
                errors.add(f"EXCEPTION_FIELD_MISSING:{label}:scope")
        elif not _text(val):
            errors.add(f"EXCEPTION_FIELD_MISSING:{label}:{key}")
    if _text(cid) and cr_ids is not None and cid not in set(cr_ids):
        errors.add(f"EXCEPTION_CR_UNKNOWN:{cid}")
    expiry_raw = entry.get("expires_at", entry.get("expiry"))
    expiry = parse_dt(expiry_raw)
    if expiry is None:
        errors.add(f"EXCEPTION_EXPIRY_INVALID:{label}")
    now_dt = _now_dt(now)
    if expiry is not None and now_dt is not None and now_dt >= expiry:
        errors.add(f"EXCEPTION_EXPIRED:{label}")
    return sorted(errors)


def validate_exceptions(entries, *, cr_ids=None, now=None) -> list[str]:
    if not isinstance(entries, list):
        return ["EXCEPTIONS_NOT_LIST"]
    errors: set[str] = set()
    for idx, entry in enumerate(entries):
        errs = validate_exception(entry, cr_ids=cr_ids, now=now)
        if errs:
            errors.update(errs)
        elif not isinstance(entry, dict):
            errors.add(f"EXCEPTION_NOT_OBJECT:{idx}")
    return sorted(errors)


# ---------------------------------------------------------------------------
# Governance overhead metric
# ---------------------------------------------------------------------------

def compute_governance_overhead(
    *,
    requirement_count: int,
    cr_count: int,
    named_workstreams: int,
    tool_count: int | None = None,
    gate_count: int | None = None,
    new_runtime_active_tools: int = 0,
    new_scheduler: int = 0,
    new_planner: int = 0,
    new_daemon: int = 0,
    shared_reviewer_capability: int = 1,
    alias_disposition_conflicts: int = 0,
    tools_missing_adr: int = 0,
    threshold: float = OVERHEAD_THRESHOLD,
) -> dict:
    """Compute the bounded governance overhead metric.

    ``overhead_ratio = (REQ + CR) / named workstreams`` (descriptive heuristic,
    not proof).  New daemons / schedulers / planners / runtime tools are
    explicitly flagged.
    """
    if not isinstance(named_workstreams, int) or named_workstreams <= 0:
        raise ValueError("named_workstreams must be a positive integer")
    ratio = round((requirement_count + cr_count) / named_workstreams, 3)
    flags: list[str] = []
    if new_runtime_active_tools > 0:
        flags.append("NEW_RUNTIME_ACTIVE_TOOL")
    if new_scheduler > 0:
        flags.append("NEW_SCHEDULER")
    if new_planner > 0:
        flags.append("NEW_PLANNER")
    if new_daemon > 0:
        flags.append("NEW_DAEMON")
    if shared_reviewer_capability != 1:
        flags.append("SHARED_REVIEWER_CAPABILITY_NOT_SINGLE")
    if alias_disposition_conflicts > 0:
        flags.append("ALIAS_DISPOSITION_CONFLICT")
    if tools_missing_adr > 0:
        flags.append("TOOLS_MISSING_ADR")
    if ratio > threshold:
        flags.append("OVERHEAD_THRESHOLD_EXCEEDED")
    metrics = {
        "new_runtime_active_tools": new_runtime_active_tools,
        "new_scheduler": new_scheduler,
        "new_planner": new_planner,
        "new_daemon": new_daemon,
        "shared_reviewer_capability": shared_reviewer_capability,
        "requirements": requirement_count,
        "named_workstreams": named_workstreams,
        "cr_count": cr_count,
        "alias_disposition_conflicts": alias_disposition_conflicts,
        "tools_missing_adr": tools_missing_adr,
        "overhead_ratio": ratio,
        "threshold": threshold,
    }
    if gate_count is not None:
        metrics["gates"] = gate_count
    if tool_count is not None:
        metrics["tools"] = tool_count
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_V1_GOVERNANCE_WEIGHT",
        "metrics": metrics,
        "within_threshold": ratio <= threshold,
        "threshold": threshold,
        "threshold_basis": OVERHEAD_THRESHOLD_BASIS,
        "governance_bloat_flags": sorted(flags),
        "claim_ceiling": "TEST_ENV_ONLY",
        "boundary": "TEST_ENV_ONLY; metrics computed from registry/workstreams; heuristic threshold documented",
    }


# ---------------------------------------------------------------------------
# Shared-owner matrix / capability placement (REQ-AES-144)
# ---------------------------------------------------------------------------

SHARED_CAPABILITIES = ("cee_v1", "jit_v1", "prefab_v1")
CHILD_CAPABILITIES = (
    "oirp_v1", "compiler_v1", "sbb_v1", "fde_v1", "assure_v1", "delivery_v1",
    "knowledge_v1",
)
ALLOWED_SHARED_OWNERS = ("AES", "Main", "AES Owner")


def validate_ownership_matrix(matrix, *, root=None) -> list[str]:
    """Validate single-owner / consumer / import boundaries for shared caps."""
    errors: list[str] = []
    if not isinstance(matrix, dict):
        return ["OWNERSHIP_MATRIX_NOT_OBJECT"]
    caps = matrix.get("capabilities")
    if not isinstance(caps, list) or not caps:
        errors.append("OWNERSHIP_CAPABILITIES_MISSING")
        caps = []
    seen: dict[str, str] = {}
    required = set(SHARED_CAPABILITIES) | set(CHILD_CAPABILITIES)
    found: set[str] = set()
    for entry in caps:
        if not isinstance(entry, dict):
            errors.append("OWNERSHIP_ENTRY_INVALID")
            continue
        cid = entry.get("capability") or entry.get("id")
        if not _text(cid):
            errors.append("OWNERSHIP_CAPABILITY_ID_MISSING")
            continue
        found.add(cid)
        if cid in seen:
            errors.append(f"OWNERSHIP_DUPLICATE_CAPABILITY:{cid}")
        owner = entry.get("owner")
        owner_repo = entry.get("owner_repo")
        if not _text(owner) or not _text(owner_repo):
            errors.append(f"OWNERSHIP_OWNER_MISSING:{cid}")
            continue
        elif cid in SHARED_CAPABILITIES and owner not in ALLOWED_SHARED_OWNERS:
            # CEE/JIT/prefab are shared AES control-plane harness unless an
            # explicit single CR migration is recorded.
            if entry.get("migration_cr") not in ("CR-V1-01", "CR-AES-MIGRATION"):
                errors.append(f"OWNERSHIP_SHARED_OWNER_INVALID:{cid}:{owner}")
        elif cid in CHILD_CAPABILITIES and owner not in (
                "AES-PA-ASES", "PA-ASES Owner", "AES-CKRS", "CKRS Owner"):
            errors.append(f"OWNERSHIP_CHILD_OWNER_INVALID:{cid}:{owner}")
        seen[cid] = str(owner)
        consumers = entry.get("consumers")
        if not isinstance(consumers, list) or not consumers:
            errors.append(f"OWNERSHIP_CONSUMERS_MISSING:{cid}")
        elif len(set(map(str, consumers))) != len(consumers):
            errors.append(f"OWNERSHIP_CONSUMERS_DUPLICATE:{cid}")
        canonical = entry.get("canonical_path")
        if not _text(canonical):
            errors.append(f"OWNERSHIP_CANONICAL_PATH_MISSING:{cid}")
        elif root is not None and not (Path(root) / canonical).exists() and not Path(canonical).exists():
            errors.append(f"OWNERSHIP_CANONICAL_PATH_MISSING_FILE:{cid}:{canonical}")
        if cid in CHILD_CAPABILITIES:
            boundary = entry.get("import_boundary")
            if not isinstance(boundary, dict):
                errors.append(f"OWNERSHIP_IMPORT_BOUNDARY_MISSING:{cid}")
            elif boundary.get("child_may_import_aes") is True or \
                    boundary.get("child_may_copy_aes") is True:
                errors.append(f"OWNERSHIP_CHILD_IMPORT_BOUNDARY_INVALID:{cid}")
        if cid in ("knowledge_v1",) and entry.get("owner") in ("AES", "Main"):
            errors.append(f"OWNERSHIP_CHILD_COPY_OWNER_INVALID:{cid}")
    missing = sorted(required - found)
    for cid in missing:
        errors.append(f"OWNERSHIP_CAPABILITY_MISSING:{cid}")
    return sorted(set(errors))


def validate_capability_placement(placement, *, root=None) -> list[str]:
    """Validate CEE/JIT/prefab placement exactly once in shared AES harness."""
    errors: list[str] = []
    if not isinstance(placement, dict):
        return ["CAPABILITY_PLACEMENT_NOT_OBJECT"]
    entries = placement.get("placements") or placement.get("capabilities")
    if not isinstance(entries, list) or not entries:
        return ["CAPABILITY_PLACEMENT_EMPTY"]
    seen: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            errors.append("CAPABILITY_PLACEMENT_ENTRY_INVALID")
            continue
        cid = entry.get("capability") or entry.get("id")
        if not _text(cid):
            errors.append("CAPABILITY_PLACEMENT_ID_MISSING")
            continue
        if cid in seen:
            errors.append(f"CAPABILITY_PLACEMENT_DUPLICATE:{cid}")
        seen.add(cid)
        owner = entry.get("owner") or entry.get("owner_repo")
        if cid in SHARED_CAPABILITIES:
            if owner not in ALLOWED_SHARED_OWNERS:
                errors.append(f"CAPABILITY_PLACEMENT_OWNER_INVALID:{cid}:{owner}")
            if entry.get("single_owner") is not True:
                errors.append(f"CAPABILITY_PLACEMENT_NOT_SINGLE_OWNER:{cid}")
            if entry.get("child_replication") not in (False, None):
                errors.append(f"CAPABILITY_PLACEMENT_CHILD_REPLICATION:{cid}")
            if cid == "cee_v1" and entry.get("claim_mode") not in (None, "DESCRIPTIVE_ONLY"):
                errors.append("CAPABILITY_PLACEMENT_CEE_MODE_INVALID")
    for cid in SHARED_CAPABILITIES:
        if cid not in seen:
            errors.append(f"CAPABILITY_PLACEMENT_MISSING:{cid}")
    return sorted(set(errors))


def validate_write_scope_exclusivity(rows, *, root, workspace_root=None,
                                     start=209, end=None) -> list[str]:
    """Fail-closed r15/r16 DAG scope exclusivity in one repo, no overlap."""
    import posixpath
    errors: list[str] = []
    root = Path(root).resolve()
    ws = Path(workspace_root).resolve() if workspace_root else root.parent
    repos = {
        "AES": root,
        "AES-PA-ASES": ws / "AES-PA-ASES",
        "AES-CKRS": ws / "AES-CKRS",
    }
    broad = {"src/pa_ases", "src/aes", "v1/tests", "tests", "AMBP", "*"}
    if end is None:
        nums = [int(str(r.get("task_id"))[1:]) for r in rows
                if isinstance(r, dict) and str(r.get("task_id") or "").startswith("T")
                and str(r.get("task_id"))[1:].isdigit()]
        end = max(nums) if nums else start
    parsed: dict[str, list[tuple[str, str]]] = {}
    for row in rows:
        if not isinstance(row, dict):
            errors.append("DAG_ROW_INVALID")
            continue
        tid = row.get("task_id") or ""
        if not (isinstance(tid, str) and tid.startswith("T") and tid[1:].isdigit()):
            continue
        if not (start <= int(tid[1:]) <= end):
            continue
        owner_repo = str(row.get("owner_repo") or "")
        if owner_repo not in repos:
            errors.append(f"DAG_OWNER_REPO_INVALID:{tid}:{owner_repo}")
            continue
        tokens = []
        raw_tokens = [x.strip() for x in str(row.get("write_scope") or "").split(";") if x.strip()]
        if not raw_tokens:
            errors.append(f"DAG_SCOPE_EMPTY:{tid}")
        if len(raw_tokens) != len(set(raw_tokens)):
            errors.append(f"DAG_SCOPE_DUPLICATE:{tid}")
        for raw in raw_tokens:
            if "::" in raw:
                repo, path = raw.split("::", 1)
            else:
                repo, path = owner_repo, raw
            path = posixpath.normpath(path.replace("\\", "/"))
            if repo not in repos:
                errors.append(f"DAG_SCOPE_REPO_INVALID:{tid}:{repo}")
                continue
            if repo != owner_repo:
                errors.append(f"DAG_SCOPE_CROSS_REPO:{tid}:{repo}:{path}")
            if path in broad or path.startswith(("/", "../")) or ":" in path.split("/")[0]:
                errors.append(f"DAG_SCOPE_BROAD_OR_UNSAFE:{tid}:{path}")
            base = repos[repo]
            if not (base / path).exists():
                errors.append(f"DAG_SCOPE_PATH_MISSING:{tid}:{repo}:{path}")
            tokens.append((repo, path))
        parsed[tid] = tokens
    ids = sorted(parsed)
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            a, b = ids[i], ids[j]
            for ra, pa in parsed[a]:
                for rb, pb in parsed[b]:
                    if ra == rb and (pa == pb or pa.startswith(pb + "/")
                                     or pb.startswith(pa + "/")):
                        errors.append(f"DAG_SCOPE_OVERLAP:{a}:{b}:{pa}:{pb}")
    return sorted(set(errors))
