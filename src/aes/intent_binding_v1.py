"""AES intent-binding contracts for AMBP r15/r16 closure (REQ-AES-148..151).

This is the thin AES consumer of the PA-owned intent ledger.  AES never
parses user prose into a second ledger and never upgrades unverified legacy
artifacts: it only validates JSON receipts, exact quote/projection text,
bindings, and fail-closed state transitions.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .orchestration import AESError, canonical_digest

CLAIM_CEILING = "TEST_ENV_ONLY"
PROJECTION_DISPOSITIONS = (
    "PRESERVED", "NARROWED", "BROADENED", "TRANSFORMED", "DEFERRED", "OMITTED",
)
ACTIVE_ATOM_STATUSES = ("ACTIVE",)
ALL_NON_PRESERVED = tuple(x for x in PROJECTION_DISPOSITIONS if x != "PRESERVED")
KNOWN_DRIFT_CODES = {
    "MUST_WEAKENED", "MUST_NOT_WEAKENED", "MUST_DROPPED", "MUST_NOT_DROPPED",
    "OBLIGATION_ADDED", "OBLIGATION_STRENGTHENED", "OBLIGATION_DROPPED",
    "POLARITY_REVERSED", "PRIORITY_CHANGED", "SCOPE_NARROWED",
    "SCOPE_BROADENED", "NON_GOAL_DROPPED", "AUTHORITY_OMITTED",
    "ACCEPTANCE_WEAKENED", "PROCESS_DROPPED", "DEFINITION_CHANGED",
}
MODALITIES = ("MUST", "MUST_NOT", "SHOULD", "MAY")


def _sha(text: str) -> str:
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()


def _hex64(value) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(c in "0123456789abcdef" for c in value.lower()))


def _nonempty_str(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _as_list(value) -> list:
    return value if isinstance(value, list) else []


def _anchors(ledger: dict) -> list[dict]:
    for key in ("owner_intent_anchors", "anchors", "intent_anchors"):
        rows = ledger.get(key)
        if isinstance(rows, list):
            return [r for r in rows if isinstance(r, dict)]
    return []


def _atoms(ledger: dict) -> list[dict]:
    for key in ("atoms", "intent_atoms"):
        rows = ledger.get(key)
        if isinstance(rows, list):
            return [r for r in rows if isinstance(r, dict)]
    return []


def _projections(ledger: dict) -> list[dict]:
    for key in ("projections", "intent_projections"):
        rows = ledger.get(key)
        if isinstance(rows, list):
            return [r for r in rows if isinstance(r, dict)]
    return []


def _anchor_id(row: dict):
    return row.get("anchor_id") or row.get("id")


def _atom_id(row: dict):
    return row.get("atom_id") or row.get("id")


def _projection_id(row: dict):
    return row.get("projection_id") or row.get("id")


def _anchor_text(row: dict) -> str:
    for key in ("verbatim_text", "quote", "text"):
        if isinstance(row.get(key), str):
            return row[key]
    return ""


def _anchor_sha(row: dict):
    for key in ("verbatim_sha256", "quote_sha256", "redacted_text_sha256", "sha256"):
        if isinstance(row.get(key), str):
            return row[key]
    return None


def _normalize_newlines(text: str) -> str:
    return str(text).replace("\r\n", "\n").replace("\r", "\n")


def _ledger_without_digest(ledger: dict) -> dict:
    return {k: v for k, v in ledger.items()
            if k not in ("ledger_digest", "receipt_digest", "created_at")}


def validate_intent_ledger(ledger: dict, *, required_locators: list[str] | None = None,
                           trusted_evidence: list[str] | None = None) -> dict:
    """Validate a PA-owned ledger receipt without creating a second ledger.

    Returns a deterministic validation receipt on success and raises
    ``AESError`` with a named intent code on the first fail-closed violation.
    """
    if not isinstance(ledger, dict):
        raise AESError("INTENT_LEDGER_MISSING", "intent ledger 必須是 JSON 物件")
    digest = ledger.get("ledger_digest") or ledger.get("digest")
    if not _hex64(digest):
        raise AESError("INTENT_LEDGER_DIGEST_MISSING", "intent ledger 缺少 64-hex digest")
    actual = canonical_digest(_ledger_without_digest(ledger))
    if actual != digest.lower():
        raise AESError("INTENT_LEDGER_DIGEST_MISMATCH", "intent ledger digest 不符")
    if ledger.get("host_authenticity_verified") is True:
        raise AESError("INTENT_LEDGER_OVERCLAIM", "ledger 不得宣稱 host_authenticity_verified")
    if ledger.get("claim_ceiling") not in (None, CLAIM_CEILING):
        raise AESError("INTENT_LEDGER_OVERCLAIM", "ledger claim_ceiling 必須為 TEST_ENV_ONLY")

    anchors = _anchors(ledger)
    anchor_map: dict[str, dict] = {}
    for row in anchors:
        aid = _anchor_id(row)
        if not _nonempty_str(aid):
            raise AESError("INTENT_ANCHOR_ID_MISSING", "anchor 缺少 anchor_id")
        if aid in anchor_map:
            raise AESError("INTENT_ANCHOR_DUPLICATE", f"anchor 重複：{aid}")
        text = _anchor_text(row)
        if not text.strip():
            raise AESError("INTENT_ANCHOR_QUOTE_MISSING", f"anchor {aid} 缺原文")
        declared = _anchor_sha(row)
        if declared is not None and declared != _sha(text):
            raise AESError("INTENT_ANCHOR_SHA_MISMATCH", f"anchor {aid} 原文 SHA 不符")
        if row.get("role") in ("explicit", "OWNER_EXPLICIT"):
            # Owner-explicit must have a verifiable locator.  A locally
            # synthesized block is never enough for OWNER_EXPLICIT.
            loc = row.get("locator") or row.get("source_locator")
            if not _nonempty_str(loc):
                raise AESError("INTENT_SOURCE_UNVERIFIED", f"anchor {aid} 缺 Owner locator")
            if trusted_evidence is not None and loc not in set(trusted_evidence):
                raise AESError("INTENT_EVIDENCE_NOT_TRUSTED",
                               f"anchor {aid} locator 不在 trusted pin")
        anchor_map[aid] = row

    atoms = _atoms(ledger)
    atom_map: dict[str, dict] = {}
    for row in atoms:
        atom_id = _atom_id(row)
        if not _nonempty_str(atom_id):
            raise AESError("INTENT_ATOM_ID_MISSING", "atom 缺少 atom_id")
        if atom_id in atom_map:
            raise AESError("INTENT_ATOM_DUPLICATE", f"atom 重複：{atom_id}")
        anchor_id = row.get("anchor_id")
        if anchor_id not in anchor_map:
            raise AESError("INTENT_ANCHOR_UNKNOWN", f"atom {atom_id} 指向未知 anchor")
        quote = row.get("quote")
        if not _nonempty_str(quote):
            raise AESError("INTENT_QUOTE_NOT_VERBATIM", f"atom {atom_id} 缺 quote")
        verbatim = _anchor_text(anchor_map[anchor_id])
        if _normalize_newlines(quote) not in _normalize_newlines(verbatim):
            raise AESError("INTENT_QUOTE_NOT_VERBATIM", f"atom {atom_id} quote 非原文連續子串")
        modality = row.get("modality")
        if modality is not None and modality not in MODALITIES:
            raise AESError("INTENT_MODALITY_INVALID", f"atom {atom_id} modality 無效")
        status = row.get("status", "ACTIVE")
        if status not in ("ACTIVE", "SUPERSEDED", "EXCLUDED"):
            raise AESError("INTENT_ATOM_STATUS_INVALID", f"atom {atom_id} status 無效")
        if status == "SUPERSEDED":
            target = row.get("superseded_by")
            if not _nonempty_str(target) or target not in {
                    _atom_id(a) for a in atoms if isinstance(a, dict)}:
                raise AESError("INTENT_SUPERSEDES_UNKNOWN",
                               f"atom {atom_id} superseded_by 未知")
        if status == "EXCLUDED" and not _nonempty_str(
                row.get("owner_authority_ref") or row.get("authority_ref")):
            raise AESError("INTENT_EXCLUSION_UNAUTHORIZED",
                           f"atom {atom_id} 排除缺 Owner authority")
        authority = row.get("authority")
        if authority == "OWNER_EXPLICIT":
            # Only a verified Owner anchor can confer OWNER_EXPLICIT.
            if anchor_map[anchor_id].get("role") not in ("explicit", "OWNER_EXPLICIT"):
                raise AESError("INTENT_AUTHORITY_LAUNDERED",
                               f"atom {atom_id} 從未驗證 anchor 升格 OWNER_EXPLICIT")
        atom_map[atom_id] = row

    active_atoms = {k for k, v in atom_map.items()
                    if v.get("status", "ACTIVE") == "ACTIVE"}
    if not active_atoms and atoms:
        raise AESError("INTENT_ACTIVE_ATOMS_MISSING", "ledger 無 active atoms")

    projections = _projections(ledger)
    projection_map: dict[str, dict] = {}
    covered: set[str] = set()
    for row in projections:
        pid = _projection_id(row)
        if not _nonempty_str(pid):
            raise AESError("INTENT_PROJECTION_ID_MISSING", "projection 缺少 id")
        if pid in projection_map:
            raise AESError("INTENT_PROJECTION_DUPLICATE", f"projection 重複：{pid}")
        source_ids = row.get("source_atom_ids")
        if (not isinstance(source_ids, list) or not source_ids
                or any(not isinstance(x, str) for x in source_ids)):
            raise AESError("INTENT_PROJECTION_ATOMS_MISSING",
                           f"projection {pid} 缺 source_atom_ids")
        for sid in source_ids:
            if sid not in atom_map:
                raise AESError("INTENT_PROJECTION_ATOM_UNKNOWN",
                               f"projection {pid} 指向未知 atom {sid}")
        text = row.get("text")
        if not isinstance(text, str) or not text.strip():
            raise AESError("INTENT_PROJECTION_TEXT_MISSING",
                           f"projection {pid} 缺 text")
        disposition = row.get("disposition")
        if disposition not in PROJECTION_DISPOSITIONS:
            raise AESError("INTENT_PROJECTION_DISPOSITION_INVALID",
                           f"projection {pid} disposition 無效")
        expected = "".join(str(atom_map[sid].get("quote", "")) for sid in source_ids)
        if disposition == "PRESERVED":
            if _normalize_newlines(text) == _normalize_newlines(expected):
                pass
            elif (_normalize_newlines(expected) in _normalize_newlines(text)
                  and _normalize_newlines(text).strip() != _normalize_newlines(expected).strip()):
                raise AESError("INTENT_PRESERVED_CONTRADICTION",
                               f"projection {pid} 在原文外加入額外義務/矛盾")
            else:
                raise AESError("INTENT_SILENT_PARAPHRASE",
                               f"projection {pid} PRESERVED 非原文精確串接")
        else:
            if disposition == "OMITTED":
                covered.update(source_ids)
            else:
                covered.update(source_ids)
            loss = row.get("loss_descriptor")
            if not isinstance(loss, dict):
                raise AESError("INTENT_DRIFT_NOT_DECLARED",
                               f"projection {pid} 非 PRESERVED 缺 loss_descriptor")
            if not _nonempty_str(loss.get("change_kind")) or not _nonempty_str(
                    loss.get("rationale")) or not _nonempty_str(
                    loss.get("semantic_review_ref")):
                raise AESError("INTENT_LOSSLESS_DETAIL_MISSING",
                               f"projection {pid} loss_descriptor 欄位不完整")
            drift_codes = loss.get("drift_codes")
            if not isinstance(drift_codes, list) or not drift_codes:
                raise AESError("INTENT_DRIFT_NOT_DECLARED",
                               f"projection {pid} drift_codes 空")
            for code in drift_codes:
                if code not in KNOWN_DRIFT_CODES:
                    raise AESError("INTENT_DRIFT_CODE_UNKNOWN",
                                   f"projection {pid} 未知 drift code {code!r}")
            source_modalities = {str(atom_map[sid].get("modality") or "")
                                 for sid in source_ids}
            needs_authority = bool(
                source_modalities.intersection({"MUST", "MUST_NOT"})
                or set(drift_codes).intersection({
                    "MUST_WEAKENED", "MUST_NOT_WEAKENED", "POLARITY_REVERSED",
                    "OBLIGATION_ADDED", "OBLIGATION_STRENGTHENED",
                })
            )
            if needs_authority and not _nonempty_str(row.get("owner_authority_ref")):
                raise AESError("INTENT_LOSSY_PROJECTION_UNAUTHORIZED",
                               f"projection {pid} 無 Owner authority")
            if not _nonempty_str(row.get("semantic_review_ref")):
                raise AESError("INTENT_LOSSY_PROJECTION_UNAUTHORIZED",
                               f"projection {pid} 無 semantic review")
        projection_map[pid] = row
    # Preserved projections cover their source atoms; a PRESERVED functional
    # mapping projection may map multiple atoms.  Every active atom must be
    # referenced by at least one projection.
    referenced = {sid for p in projections
                  for sid in (p.get("source_atom_ids") or [])
                  if isinstance(sid, str)}
    missing = sorted(active_atoms - referenced)
    if missing:
        raise AESError(f"INTENT_OBLIGATION_UNMAPPED:{missing[0]}",
                       f"active atom 未被 projection 覆蓋：{missing[0]}")
    # required_locators can live in the ledger or be supplied by host/config.
    req_locs = required_locators
    if req_locs is None:
        req_locs = ledger.get("required_locators")
    if req_locs is not None:
        if not isinstance(req_locs, list) or any(not _nonempty_str(x) for x in req_locs):
            raise AESError("INTENT_REQUIRED_LOCATORS_INVALID",
                           "required_locators 必須是非空字串陣列")
        known_locs = {str(a.get("locator") or a.get("source_locator"))
                      for a in anchors}
        missing_locs = [x for x in req_locs if x not in known_locs]
        if missing_locs:
            raise AESError(f"CURRENT_OWNER_INTENT_MISSING:{missing_locs[0]}",
                           f"缺少 current Owner locator：{missing_locs[0]}")
    return {
        "schema_version": 1,
        "kind": "AES_INTENT_LEDGER_VALIDATION",
        "ok": True,
        "ledger_digest": digest.lower(),
        "anchor_count": len(anchor_map),
        "atom_count": len(atom_map),
        "active_atom_count": len(active_atoms),
        "projection_count": len(projection_map),
        "active_atom_ids": sorted(active_atoms),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def _projection_for(ledger: dict, projection_id: str) -> tuple[dict, dict]:
    val = validate_intent_ledger(ledger)
    for row in _projections(ledger):
        if _projection_id(row) == projection_id:
            return row, val
    raise AESError("INTENT_PROJECTION_UNKNOWN", f"projection 不存在：{projection_id}")


def validate_goal_card_intent(goal_card: dict, ledger: dict, *,
                              strict: bool = True) -> dict:
    """Bind a GoalCard objective to an exact PA projection (AC-AES-286..288)."""
    if not isinstance(goal_card, dict):
        raise AESError("GOAL_CARD_INVALID", "GoalCard 必須是物件")
    ledger_digest = goal_card.get("intent_ledger_digest")
    projection_id = goal_card.get("intent_projection_id")
    objective = goal_card.get("objective")
    if not (_nonempty_str(ledger_digest) and _nonempty_str(projection_id)
            and _nonempty_str(objective)):
        if strict:
            raise AESError("INTENT_BINDING_MISSING",
                           "GoalCard 缺少 intent_ledger_digest/intent_projection_id/objective")
        return {"ok": False, "status": "UNVERIFIED_LEGACY",
                "errors": ["INTENT_BINDING_MISSING"]}
    if not _hex64(ledger_digest):
        raise AESError("INTENT_LEDGER_DIGEST_INVALID", "GoalCard intent_ledger_digest 無效")
    validation = validate_intent_ledger(ledger)
    if validation["ledger_digest"] != ledger_digest.lower():
        raise AESError("INTENT_LEDGER_DIGEST_MISMATCH", "GoalCard 指向 stale/不同 ledger digest")
    projection, _ = _projection_for(ledger, projection_id)
    if projection.get("text") != objective:
        raise AESError("INTENT_GOAL_PROJECTION_TEXT_MISMATCH",
                       "GoalCard objective 與 projection.text 不精確相等")
    # Trace objective -> projection -> atoms -> anchors.
    anchor_ids = {_anchor_id(a) for a in _anchors(ledger)}
    atom_map = {_atom_id(a): a for a in _atoms(ledger)}
    source_ids = projection.get("source_atom_ids") or []
    for sid in source_ids:
        atom = atom_map.get(sid)
        if atom is None or atom.get("anchor_id") not in anchor_ids:
            raise AESError("INTENT_TRACE_BROKEN", f"projection {projection_id} atom/anchor 斷鏈")
    body = {
        "schema_version": 1,
        "kind": "AES_INTENT_GOAL_BINDING",
        "ok": True,
        "goal_id": goal_card.get("goal_id"),
        "objective": objective,
        "ledger_digest": ledger_digest.lower(),
        "projection_id": projection_id,
        "source_atom_ids": list(source_ids),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    body["binding_digest"] = canonical_digest(body)
    return body


def validate_plan_intent(plan: dict, goal_card: dict, ledger: dict, *,
                         strict: bool = True) -> dict:
    """Validate PlanRevision/TaskSpec intent bindings and staleness."""
    if not isinstance(plan, dict):
        raise AESError("PLAN_INVALID", "Plan 必須是物件")
    if plan.get("status") == "SUPERSEDED":
        raise AESError("INTENT_PLAN_SUPERSEDED", "SUPERSEDED plan 不得再取得 acceptance")
    required = ("intent_ledger_digest", "intent_projection_id")
    if any(not _nonempty_str(plan.get(k)) for k in required):
        if strict:
            raise AESError("INTENT_PLAN_BINDING_MISSING",
                           "PlanRevision 缺少 intent_ledger_digest/intent_projection_id")
        return {"ok": False, "status": "UNVERIFIED_LEGACY",
                "errors": ["INTENT_PLAN_BINDING_MISSING"]}
    goal_binding = validate_goal_card_intent(goal_card, ledger, strict=strict)
    if goal_binding.get("ok") is not True:
        return goal_binding
    if plan["intent_ledger_digest"].lower() != goal_binding["ledger_digest"]:
        raise AESError("INTENT_LEDGER_DIGEST_MISMATCH", "Plan ledger digest 與 GoalCard 不符")
    if plan["intent_projection_id"] != goal_binding["projection_id"]:
        raise AESError("INTENT_PLAN_PROJECTION_MISMATCH",
                       "Plan projection 與 GoalCard projection 不符")
    delta_digest = plan.get("intent_delta_digest")
    if delta_digest is not None and not _hex64(delta_digest):
        raise AESError("INTENT_DELTA_DIGEST_INVALID", "intent_delta_digest 必須是 64 hex")
    tasks = plan.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        raise AESError("PLAN_INVALID", "Plan tasks 不可空")
    for task in tasks:
        if not isinstance(task, dict):
            raise AESError("PLAN_INVALID", "task 必須是物件")
        tid = task.get("task_id") or task.get("id") or "?"
        if _nonempty_str(task.get("intent_ledger_digest")):
            if task["intent_ledger_digest"].lower() != goal_binding["ledger_digest"]:
                raise AESError("INTENT_TASK_LEDGER_MISMATCH", f"{tid} ledger digest 不符")
        elif strict and task.get("intent_legacy") is not True:
            raise AESError("INTENT_TASK_BINDING_MISSING", f"{tid} 缺 intent binding")
        if _nonempty_str(task.get("intent_projection_id")) and \
                task["intent_projection_id"] != goal_binding["projection_id"]:
            raise AESError("INTENT_TASK_PROJECTION_MISMATCH",
                           f"{tid} projection id 不符")
    body = {
        "schema_version": 1,
        "kind": "AES_INTENT_PLAN_BINDING",
        "ok": True,
        "plan_id": plan.get("plan_id"),
        "revision": plan.get("revision", plan.get("plan_version")),
        "ledger_digest": goal_binding["ledger_digest"],
        "projection_id": goal_binding["projection_id"],
        "delta_digest": delta_digest,
        "task_binding_count": len(tasks),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    body["binding_digest"] = canonical_digest(body)
    return body


def validate_research_request_intent(request: dict, ledger: dict, *,
                                     strict: bool = True) -> dict:
    """Require a ResearchRequest to be projection-bound or explicit derived-from."""
    if not isinstance(request, dict):
        raise AESError("RESEARCH_REQUEST_INVALID", "ResearchRequest 必須是物件")
    question = request.get("question")
    if not _nonempty_str(question):
        raise AESError("RESEARCH_REQUEST_INVALID", "question 必須是非空字串")
    ledger_digest = request.get("intent_ledger_digest")
    projection_id = request.get("intent_projection_id")
    derived = request.get("derived_from")
    if not (_nonempty_str(ledger_digest) and _nonempty_str(projection_id)):
        if derived is None:
            if strict:
                raise AESError("INTENT_RESEARCH_REQUEST_UNBOUND",
                               "ResearchRequest 缺 ledger/projection binding")
            return {"ok": False, "status": "UNVERIFIED_LEGACY",
                    "errors": ["INTENT_RESEARCH_REQUEST_UNBOUND"]}
        if not isinstance(derived, dict):
            raise AESError("INTENT_RESEARCH_REQUEST_UNBOUND",
                           "derived_from 必須是物件")
        for key in ("projection_id", "loss_descriptor", "owner_authority_ref"):
            if key == "loss_descriptor":
                if not isinstance(derived.get(key), dict) or not _nonempty_str(
                        derived[key].get("rationale")):
                    raise AESError("INTENT_RESEARCH_DERIVED_UNQUALIFIED",
                                   "derived_from 缺 loss_descriptor")
            elif not _nonempty_str(derived.get(key)):
                raise AESError("INTENT_RESEARCH_DERIVED_UNQUALIFIED",
                               f"derived_from 缺 {key}")
        ledger_digest = request.get("intent_ledger_digest") or derived.get("ledger_digest")
        projection_id = derived.get("projection_id")
        if not _nonempty_str(ledger_digest):
            # derived_from may point at a projection whose ledger digest is
            # obtained only by validating ledger; require explicit digest.
            raise AESError("INTENT_RESEARCH_DERIVED_UNQUALIFIED",
                           "derived_from 缺 ledger_digest")
    validation = validate_intent_ledger(ledger)
    if validation["ledger_digest"] != ledger_digest.lower():
        raise AESError("INTENT_LEDGER_DIGEST_MISMATCH",
                       "ResearchRequest ledger digest 不符")
    projection, _ = _projection_for(ledger, projection_id)
    if derived is None:
        if question != projection.get("text"):
            raise AESError("INTENT_RESEARCH_QUESTION_MISMATCH",
                           "ResearchRequest question 必須等於 projection.text")
    else:
        # Derived questions need an explicit loss/authority already checked.
        if question == projection.get("text") and not derived.get("loss_descriptor"):
            raise AESError("INTENT_RESEARCH_DERIVED_UNQUALIFIED",
                           "derived_from 缺 loss descriptor")
    body = {
        "schema_version": 1,
        "kind": "AES_INTENT_RESEARCH_BINDING",
        "ok": True,
        "request_id": request.get("request_id"),
        "ledger_digest": ledger_digest.lower(),
        "projection_id": projection_id,
        "derived": derived is not None,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    body["binding_digest"] = canonical_digest(body)
    return body


def trace_intent_chain(goal_card: dict | None, plan: dict | None,
                       request: dict | None, ledger: dict) -> dict:
    """Recompute full Goal -> Plan -> ResearchRequest intent chain (AC-AES-288)."""
    out = {"schema_version": 1, "kind": "AES_INTENT_TRACE", "ok": True,
           "problems": [], "nodes": {}, "claim_ceiling": CLAIM_CEILING}
    if not isinstance(ledger, dict):
        return {**out, "ok": False, "problems": ["INTENT_LEDGER_MISSING"]}
    try:
        v = validate_intent_ledger(ledger)
    except AESError as exc:
        return {**out, "ok": False, "problems": [exc.code]}
    out["nodes"]["ledger"] = v["ledger_digest"]
    if goal_card is not None:
        try:
            g = validate_goal_card_intent(goal_card, ledger)
            out["nodes"]["goal"] = g
        except AESError as exc:
            out["problems"].append(exc.code)
    if plan is not None and goal_card is not None:
        try:
            p = validate_plan_intent(plan, goal_card, ledger)
            out["nodes"]["plan"] = p
        except AESError as exc:
            out["problems"].append(exc.code)
    if request is not None:
        try:
            r = validate_research_request_intent(request, ledger)
            out["nodes"]["request"] = r
        except AESError as exc:
            out["problems"].append(exc.code)
    out["ok"] = not out["problems"]
    out["trace_digest"] = canonical_digest(out)
    return out


def classify_artifact_intent(artifact: dict) -> dict:
    """Classify an artifact for legacy compatibility without upgrading it."""
    if not isinstance(artifact, dict):
        return {"status": "INVALID", "errors": ["ARTIFACT_NOT_OBJECT"]}
    if artifact.get("intent_ledger_digest") or artifact.get("intent_projection_id"):
        return {"status": "INTENT_BOUND", "errors": []}
    return {"status": "UNVERIFIED_LEGACY", "errors": ["INTENT_BINDING_MISSING"]}


def load_intent_ledger(path: str | Path) -> dict:
    p = Path(path)
    if not p.is_file():
        raise AESError("INTENT_LEDGER_MISSING", f"找不到 intent ledger：{p}")
    try:
        doc = json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise AESError("INTENT_LEDGER_INVALID", f"intent ledger JSON 無效：{exc}") from exc
    if not isinstance(doc, dict):
        raise AESError("INTENT_LEDGER_INVALID", "intent ledger 必須是 JSON 物件")
    return doc
