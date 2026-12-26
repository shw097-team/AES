"""Shared deterministic intent-fidelity fixtures (TEST_ENV_ONLY)."""
from __future__ import annotations

import copy
import hashlib
import json
import os
import tempfile
from pathlib import Path

from aes.orchestration import canonical_digest


def sha_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def materialize_intent_evidence(anchors: list[dict], root: Path | None = None):
    """Write real raw evidence and trusted pins for hand-built test anchors."""
    root = Path(root) if root is not None else (
        Path(tempfile.gettempdir()) / "aes-intent-handbuilt-fixture-evidence")
    root.mkdir(parents=True, exist_ok=True)
    pins = {}
    for a in anchors:
        text = str(a.get("verbatim_text") or "")
        ev = a.setdefault("evidence", {})
        rel = str(ev.get("path") or "raw.txt")
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        data = (text + "\n").encode("utf-8")
        p.write_bytes(data)
        ev["sha256"] = hashlib.sha256(data).hexdigest()
        pins[ev.get("locator") or a.get("locator") or a.get("source_locator")] = {
            "text_sha256": sha_text(text),
            "evidence_sha256": ev["sha256"],
            "session_id": ev.get("session_id") or a.get("session_id"),
            "turn_index": ev.get("turn_index", a.get("turn_index")),
        }
    pins_p = root / "TRUSTED-PINS.json"
    pins_p.write_text(json.dumps(pins, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")
    os.environ["AES_INTENT_EVIDENCE_ROOT"] = str(root)
    os.environ["AES_INTENT_TRUSTED_PINS"] = str(pins_p)
    return root, pins


def make_ledger(*, owner_role: str = "explicit", include_required: bool = True,
                ledger_digest: str | None = None,
                evidence_root: Path | None = None) -> dict:
    anchor_text = (
        "Owner MUST preserve exact intent and MUST NOT silently narrow scope."
    )
    anchor2_text = "Owner MUST keep legacy history immutable."
    owner1_text = anchor_text + " Owner authorizes lossy-approved narrowing."
    root = Path(evidence_root) if evidence_root is not None else (
        Path(tempfile.gettempdir()) / "aes-intent-fixture-evidence")
    (root / "raw").mkdir(parents=True, exist_ok=True)
    raw1 = (owner1_text + "\n").encode("utf-8")
    raw2 = (anchor2_text + "\n").encode("utf-8")
    (root / "raw/S-FIXTURE-turn-1.txt").write_bytes(raw1)
    (root / "raw/S-FIXTURE-turn-2.txt").write_bytes(raw2)
    raw1_sha = hashlib.sha256(raw1).hexdigest()
    raw2_sha = hashlib.sha256(raw2).hexdigest()
    pins = {
        "session:S-FIXTURE/turn:1": {
            "text_sha256": sha_text(owner1_text),
            "evidence_sha256": raw1_sha,
            "session_id": "S-FIXTURE", "turn_index": 1,
        },
        "session:S-FIXTURE/turn:2": {
            "text_sha256": sha_text(anchor2_text),
            "evidence_sha256": raw2_sha,
            "session_id": "S-FIXTURE", "turn_index": 2,
        },
    }
    pins_path = root / "TRUSTED-PINS.json"
    pins_path.write_text(json.dumps(pins, ensure_ascii=False, indent=2) + "\n",
                         encoding="utf-8")
    os.environ["AES_INTENT_EVIDENCE_ROOT"] = str(root)
    os.environ["AES_INTENT_TRUSTED_PINS"] = str(pins_path)
    verified = owner_role == "explicit"
    anchor = {
        "anchor_id": "O-CUR-01",
        "role": owner_role,
        "speaker": "Owner",
        "authority": "OWNER_EXPLICIT" if verified else "UNVERIFIED_LEGACY",
        "source_kind": "VERIFIED_OWNER_TURN" if verified else "LEGACY_UNVERIFIED",
        "verified_owner_explicit": verified,
        "session_id": "S-FIXTURE", "turn_index": 1,
        "timestamp_utc": "2026-12-24T00:00:01Z",
        "locator": "session:S-FIXTURE/turn:1",
        "verbatim_text": owner1_text,
        "verbatim_sha256": sha_text(owner1_text),
        "text_sha256": sha_text(owner1_text),
        "evidence": {"path": "raw/S-FIXTURE-turn-1.txt", "sha256": raw1_sha,
                     "locator": "session:S-FIXTURE/turn:1",
                     "session_id": "S-FIXTURE", "turn_index": 1},
    }
    anchor2 = {
        "anchor_id": "O-CUR-02",
        "role": owner_role,
        "speaker": "Owner",
        "authority": "OWNER_EXPLICIT" if verified else "UNVERIFIED_LEGACY",
        "source_kind": "VERIFIED_OWNER_TURN" if verified else "LEGACY_UNVERIFIED",
        "verified_owner_explicit": verified,
        "session_id": "S-FIXTURE", "turn_index": 2,
        "timestamp_utc": "2026-12-24T00:00:02Z",
        "locator": "session:S-FIXTURE/turn:2",
        "verbatim_text": "Owner MUST keep legacy history immutable.",
        "verbatim_sha256": sha_text("Owner MUST keep legacy history immutable."),
        "text_sha256": sha_text("Owner MUST keep legacy history immutable."),
        "evidence": {"path": "raw/S-FIXTURE-turn-2.txt", "sha256": raw2_sha,
                     "locator": "session:S-FIXTURE/turn:2",
                     "session_id": "S-FIXTURE", "turn_index": 2},
    }
    atoms = [
        {
            "atom_id": "A1", "anchor_id": "O-CUR-01",
            "quote": "Owner MUST preserve exact intent",
            "modality": "MUST", "priority": "P0", "authority": "OWNER_EXPLICIT",
            "status": "ACTIVE",
        },
        {
            "atom_id": "A2", "anchor_id": "O-CUR-01",
            "quote": " and MUST NOT silently narrow scope.",
            "modality": "MUST_NOT", "priority": "P0", "authority": "OWNER_EXPLICIT",
            "status": "ACTIVE",
        },
        {
            "atom_id": "A3", "anchor_id": "O-CUR-02",
            "quote": "Owner MUST keep legacy history immutable.",
            "modality": "MUST", "priority": "P0", "authority": "OWNER_EXPLICIT",
            "status": "ACTIVE",
        },
    ]
    projections = [
        {
            "projection_id": "P-GOAL",
            "downstream_kind": "GOAL_CARD_OBJECTIVE",
            "downstream_id": "G-1",
            "text": "Owner MUST preserve exact intent and MUST NOT silently narrow scope.",
            "source_atom_ids": ["A1", "A2"],
            "disposition": "PRESERVED",
        },
        {
            "projection_id": "P-LEGACY",
            "downstream_kind": "AMBP_REQUIREMENT",
            "downstream_id": "REQ-HISTORY",
            "text": "Owner MUST keep legacy history immutable.",
            "source_atom_ids": ["A3"],
            "disposition": "PRESERVED",
        },
    ]
    ledger = {
        "schema_version": 1,
        "kind": "AES_V1_OIRP_LEDGER",
        "contract": "AES_INTENT_FIDELITY_LEDGER_V1",
        "owner_intent_anchors": [anchor, anchor2],
        "atoms": atoms,
        "projections": projections,
        "required_locators": (
            ["session:S-FIXTURE/turn:1", "session:S-FIXTURE/turn:2"]
            if include_required and verified else []),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    if ledger_digest is not None:
        ledger["ledger_digest"] = ledger_digest
    else:
        ledger["ledger_digest"] = canonical_digest(ledger)
    return ledger


def make_goal_card(ledger: dict, **overrides) -> dict:
    card = {
        "goal_id": "G-1",
        "mission_id": "M-INTENT",
        "objective": "Owner MUST preserve exact intent and MUST NOT silently narrow scope.",
        "acceptance_ref": "acceptance/cases.tsv",
        "scope_ref": "scope:test",
        "constraints": ["must preserve intent"],
        "verification": ["pytest"],
        "stop_conditions": ["all cases pass"],
        "source": "PORTABLE_GOAL",
        "intent_ledger_digest": ledger["ledger_digest"],
        "intent_projection_id": "P-GOAL",
    }
    card.update(overrides)
    return card


def make_plan(ledger: dict, **overrides) -> dict:
    plan = {
        "plan_id": "PLAN-1",
        "goal_id": "G-1",
        "plan_version": 1,
        "status": "ACTIVE",
        "change_reason": "fixture",
        "intent_ledger_digest": ledger["ledger_digest"],
        "intent_projection_id": "P-GOAL",
        "intent_delta_digest": canonical_digest({"delta": "none"}),
        "tasks": [{
            "task_id": "T1",
            "id": "T1",
            "lane_id": "main",
            "lane": "main",
            "depends_on": [],
            "write_scope": ["src/aes/a.py"],
            "expected": "implement",
            "input_digest": "a" * 64,
            "acceptance_ref": "acceptance/cases.tsv",
            "rollback_ref": "rollback.md",
            "intent_ledger_digest": ledger["ledger_digest"],
            "intent_projection_id": "P-GOAL",
            "intent_delta_digest": canonical_digest({"delta": "none"}),
        }],
    }
    plan.update(overrides)
    return plan


def make_request(ledger: dict, **overrides) -> dict:
    req = {
        "schema_version": 1,
        "kind": "CKRSResearchRequest",
        "request_id": "req-intent-1",
        "mission_id": "M-INTENT",
        "question": "Owner MUST preserve exact intent and MUST NOT silently narrow scope.",
        "intent_ledger_digest": ledger["ledger_digest"],
        "intent_projection_id": "P-GOAL",
    }
    req.update(overrides)
    return req


def copy_obj(obj):
    return copy.deepcopy(obj)


def write_json(path: Path, obj) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")
    return path


def redigest(ledger: dict) -> dict:
    ledger = copy.deepcopy(ledger)
    ledger.pop("ledger_digest", None)
    ledger.pop("receipt_digest", None)
    ledger.pop("created_at", None)
    ledger["ledger_digest"] = canonical_digest(ledger)
    return ledger


def make_mutants(ledger: dict) -> list[tuple[str, callable, str]]:
    """Return 19 discriminating negative mutants with exact expected codes."""
    from aes import intent_binding_v1, intent_handoff_v1, stages_v1

    def ledger_digest_mismatch():
        bad = copy.deepcopy(ledger)
        bad["atoms"][0]["modality"] = "MAY"
        return lambda: intent_binding_v1.validate_intent_ledger(bad)

    def unverified_anchor():
        bad = copy.deepcopy(ledger)
        bad["owner_intent_anchors"][0].pop("verified_owner_explicit", None)
        return lambda: intent_binding_v1.validate_intent_ledger(redigest(bad))

    def non_verbatim_quote():
        bad = copy.deepcopy(ledger)
        bad["atoms"][0]["quote"] = "Owner MAY ignore everything"
        return lambda: intent_binding_v1.validate_intent_ledger(redigest(bad))

    def silent_paraphrase():
        bad = copy.deepcopy(ledger)
        bad["projections"][0]["text"] = "Owner wants to preserve intent."
        return lambda: intent_binding_v1.validate_intent_ledger(redigest(bad))

    def preserved_contradiction():
        bad = copy.deepcopy(ledger)
        bad["projections"][0]["text"] += " Owner MAY instead drop it."
        return lambda: intent_binding_v1.validate_intent_ledger(redigest(bad))

    def orphan_atom():
        bad = copy.deepcopy(ledger)
        bad["atoms"].append({
            "atom_id": "A9", "anchor_id": "O-CUR-01",
            "quote": "Owner MUST preserve exact intent", "modality": "MUST",
            "authority": "OWNER_EXPLICIT", "status": "ACTIVE",
        })
        return lambda: intent_binding_v1.validate_intent_ledger(redigest(bad))

    def lossy_unauthorized():
        bad = copy.deepcopy(ledger)
        bad["projections"][0] = {
            "projection_id": "P-GOAL", "downstream_kind": "GOAL_CARD_OBJECTIVE",
            "downstream_id": "G-1", "text": "Owner wants intent.",
            "source_atom_ids": ["A1", "A2"], "disposition": "NARROWED",
            "loss_descriptor": {
                "change_kind": "WEAKENED",
                "drift_codes": ["MUST_WEAKENED"],
                "rationale": "shortened", "semantic_review_ref": "review:1",
            },
        }
        return lambda: intent_binding_v1.validate_intent_ledger(redigest(bad))

    def drift_not_declared():
        bad = copy.deepcopy(ledger)
        bad["projections"][0] = {
            "projection_id": "P-GOAL", "downstream_kind": "GOAL_CARD_OBJECTIVE",
            "downstream_id": "G-1", "text": "Owner wants intent.",
            "source_atom_ids": ["A1", "A2"], "disposition": "NARROWED",
            "owner_authority_ref": "O-CUR-01", "semantic_review_ref": "review:1",
            "loss_descriptor": {"change_kind": "NARROWED", "drift_codes": [],
                                "rationale": "short", "semantic_review_ref": "r"},
        }
        return lambda: intent_binding_v1.validate_intent_ledger(redigest(bad))

    def drift_code_unknown():
        bad = copy.deepcopy(ledger)
        bad["projections"][0] = {
            "projection_id": "P-GOAL", "downstream_kind": "GOAL_CARD_OBJECTIVE",
            "downstream_id": "G-1", "text": "Owner wants intent.",
            "source_atom_ids": ["A1", "A2"], "disposition": "NARROWED",
            "owner_authority_ref": "O-CUR-01", "semantic_review_ref": "review:1",
            "loss_descriptor": {
                "change_kind": "NARROWED", "drift_codes": ["UNKNOWN_DRIFT"],
                "rationale": "short", "semantic_review_ref": "r",
            },
        }
        return lambda: intent_binding_v1.validate_intent_ledger(redigest(bad))

    def bad_disposition():
        bad = copy.deepcopy(ledger)
        bad["projections"][1]["disposition"] = "INVENTED"
        return lambda: intent_binding_v1.validate_intent_ledger(redigest(bad))

    def authority_laundered():
        bad = copy.deepcopy(ledger)
        bad["atoms"][0]["authority"] = "OWNER_EXPLICIT"
        bad["owner_intent_anchors"][0]["role"] = "inferred"
        return lambda: intent_binding_v1.validate_intent_ledger(redigest(bad))

    def supersedes_unknown():
        bad = copy.deepcopy(ledger)
        bad["atoms"][0]["status"] = "SUPERSEDED"
        bad["atoms"][0]["superseded_by"] = "A-UNKNOWN"
        return lambda: intent_binding_v1.validate_intent_ledger(redigest(bad))

    def exclusion_unauthorized():
        bad = copy.deepcopy(ledger)
        bad["atoms"][0]["status"] = "EXCLUDED"
        return lambda: intent_binding_v1.validate_intent_ledger(redigest(bad))

    def missing_current_locator():
        bad = copy.deepcopy(ledger)
        bad["required_locators"] = ["turn:MISSING"]
        return lambda: intent_binding_v1.validate_intent_ledger(redigest(bad))

    def goal_text_mismatch():
        goal = make_goal_card(ledger, objective="Owner MAY ignore all obligations.")
        return lambda: intent_binding_v1.validate_goal_card_intent(goal, ledger)

    def plan_superseded():
        goal = make_goal_card(ledger)
        plan = make_plan(ledger, status="SUPERSEDED")
        return lambda: intent_binding_v1.validate_plan_intent(plan, goal, ledger)

    def request_unbound():
        req = make_request(ledger)
        for k in ("intent_ledger_digest", "intent_projection_id"):
            req.pop(k)
        return lambda: intent_binding_v1.validate_research_request_intent(req, ledger)

    def handoff_link_only():
        return lambda: intent_handoff_v1.validate_handoff_intent(
            {"kind": "CKRSResearchHandoff", "links": ["only-link"]}, strict=True)

    def review_axis_not_performed():
        review = {"axes": [{"axis": "intent_fidelity", "status": "NOT_PERFORMED"}]}
        return lambda: stages_v1.validate_intent_fidelity_axis(review, required=True)

    return [
        ("ledger_digest_mismatch", ledger_digest_mismatch(), "INTENT_LEDGER_DIGEST_MISMATCH"),
        ("unverified_anchor", unverified_anchor(), "INTENT_SOURCE_UNVERIFIED"),
        ("non_verbatim_quote", non_verbatim_quote(), "INTENT_QUOTE_NOT_VERBATIM"),
        ("silent_paraphrase", silent_paraphrase(), "INTENT_SILENT_PARAPHRASE"),
        ("preserved_contradiction", preserved_contradiction(), "INTENT_PRESERVED_CONTRADICTION"),
        ("orphan_atom", orphan_atom(), "INTENT_OBLIGATION_UNMAPPED"),
        ("lossy_unauthorized", lossy_unauthorized(), "INTENT_LOSSY_PROJECTION_UNAUTHORIZED"),
        ("drift_not_declared", drift_not_declared(), "INTENT_DRIFT_NOT_DECLARED"),
        ("drift_code_unknown", drift_code_unknown(), "INTENT_DRIFT_CODE_UNKNOWN"),
        ("bad_disposition", bad_disposition(), "INTENT_PROJECTION_DISPOSITION_INVALID"),
        ("authority_laundered", authority_laundered(), "INTENT_AUTHORITY_LAUNDERED"),
        ("supersedes_unknown", supersedes_unknown(), "INTENT_SUPERSEDES_UNKNOWN"),
        ("exclusion_unauthorized", exclusion_unauthorized(), "INTENT_EXCLUSION_UNAUTHORIZED"),
        ("missing_current_locator", missing_current_locator(), "CURRENT_OWNER_INTENT_MISSING"),
        ("goal_text_mismatch", goal_text_mismatch(), "INTENT_GOAL_PROJECTION_TEXT_MISMATCH"),
        ("plan_superseded", plan_superseded(), "INTENT_PLAN_SUPERSEDED"),
        ("request_unbound", request_unbound(), "INTENT_RESEARCH_REQUEST_UNBOUND"),
        ("handoff_link_only", handoff_link_only(), "HANDOFF_INTENT_CAPSULE_MISSING"),
        ("review_axis_not_performed", review_axis_not_performed(), "INTENT_FIDELITY_NOT_PERFORMED"),
    ]


def make_lossy_positive_ledger() -> dict:
    ledger = make_ledger()
    ledger["projections"][0] = {
        "projection_id": "P-GOAL",
        "downstream_kind": "GOAL_CARD_OBJECTIVE",
        "downstream_id": "G-1",
        "text": "Owner wants to preserve exact intent.",
        "source_atom_ids": ["A1", "A2"],
        "disposition": "NARROWED",
        "owner_authority_ref": "O-CUR-01#lossy-approved",
        "semantic_review_ref": "review:owner-lossy-1",
        "loss_descriptor": {
            "change_kind": "NARROWED",
            "drift_codes": ["MUST_WEAKENED", "SCOPE_NARROWED"],
            "rationale": "Owner authorized a summarized outer goal",
            "semantic_review_ref": "review:owner-lossy-1",
        },
    }
    ledger = redigest(ledger)
    ev_root = os.environ.get("AES_INTENT_EVIDENCE_ROOT")
    if ev_root:
        reviews = Path(ev_root) / "reviews"
        reviews.mkdir(parents=True, exist_ok=True)
        (reviews / "owner-lossy-1.json").write_text(
            json.dumps({"ok": True, "projection_id": "P-GOAL",
                        "ledger_digest": ledger["ledger_digest"],
                        "verdict": "PASS"}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    return ledger
