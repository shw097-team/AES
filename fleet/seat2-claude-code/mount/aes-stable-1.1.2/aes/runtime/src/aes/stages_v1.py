"""RRR / ABAR / FSAR review separation and thin commander contracts (v1.0)."""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

from .control_ledger import canonical_digest
from .orchestration import AESError

PROFILES = ("RRR", "ABAR", "FSAR")
ABAR_AXES = (
    "source_authority",
    "scope_completeness",
    "requirements_traceability",
    "dag_integrity",
    "acceptance_oracle",
    "architecture_contracts",
    "tool_realization",
    "jit_context",
    "governance_cr",
    "security_secrets",
    "native_host_honesty",
    "delivery_release",
)
ABAR_AXES_REQUIRED = ABAR_AXES + ("intent_fidelity",)
ABAR_AXES_V2 = ABAR_AXES_REQUIRED
CLAIM_CEILING = "TEST_ENV_ONLY"
REVIEW_AUTHORITY = "REVIEW_ONLY_NO_REPAIR_NO_TERMINAL"


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_ts(value) -> float | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text).timestamp()
    except ValueError as exc:
        raise AESError("REVIEW_RECEIPT_INVALID", f"時間格式無效：{value}") from exc


def issue_review_receipt(
    profile: str,
    *,
    reviewer_context_id: str,
    maker_context_id: str,
    subject_digest: str,
    plan_digest: str,
    oracle_digest: str,
    revision: str,
    axes: list[dict],
    raw_ref: str,
    raw_digest: str | None = None,
    snapshot_digest: str | None = None,
    verdict: str = "ACCEPT",
    blocking_findings: list | None = None,
    advisory_findings: list | None = None,
    expires_at: str | None = None,
    issued_at: str | None = None,
    authority_flags: dict | None = None,
) -> dict:
    if profile not in PROFILES:
        raise AESError("REVIEW_PROFILE_INVALID", f"未知 review profile：{profile}")
    for name, val in (("reviewer_context_id", reviewer_context_id),
                      ("maker_context_id", maker_context_id),
                      ("subject_digest", subject_digest), ("plan_digest", plan_digest),
                      ("oracle_digest", oracle_digest), ("revision", revision),
                      ("raw_ref", raw_ref)):
        if not isinstance(val, str) or not val.strip():
            raise AESError("REVIEW_RECEIPT_INVALID", f"{name} 必須是非空字串")
    if reviewer_context_id == maker_context_id:
        raise AESError("REVIEW_SELF_REVIEW", "reviewer context 不得等於 maker context")
    if verdict not in ("ACCEPT", "REJECT"):
        raise AESError("REVIEW_RECEIPT_INVALID", "verdict 必須是 ACCEPT 或 REJECT")
    if not isinstance(axes, list) or not axes:
        raise AESError("REVIEW_RECEIPT_INVALID", "axes 必須是非空陣列")
    axis_ids = [a.get("axis") if isinstance(a, dict) else None for a in axes]
    if any(not isinstance(x, str) or not x for x in axis_ids) or len(axis_ids) != len(set(axis_ids)):
        raise AESError("REVIEW_RECEIPT_INVALID", "axes 必須唯一且具名")
    if profile == "ABAR":
        axis_set = set(axis_ids)
        if not set(ABAR_AXES_REQUIRED).issubset(axis_set) or not axis_set.issubset(set(ABAR_AXES_V2)):
            raise AESError("ABAR_AXES_INCOMPLETE",
                           "ABAR 必須有 13 個指定軸（含 intent_fidelity）")
    raw_path = Path(raw_ref)
    if not raw_path.is_file():
        raise AESError("REVIEW_RAW_MISSING", "review 必須提供存在的 raw 檔")
    import hashlib
    actual_raw = hashlib.sha256(raw_path.read_bytes()).hexdigest()
    if raw_digest is not None and raw_digest != actual_raw:
        raise AESError("REVIEW_RAW_MISMATCH", "raw_digest 不符")
    raw_digest = actual_raw
    if not isinstance(raw_digest, str) or len(raw_digest) != 64:
        raise AESError("REVIEW_RECEIPT_INVALID", "raw_digest 必須是 64 hex（或提供存在的 raw 檔）")
    flags = {
        "fresh_context": True,
        "read_only": True,
        "no_repair": True,
        "no_terminal": True,
        "authority": REVIEW_AUTHORITY,
    }
    if authority_flags:
        flags.update(authority_flags)
    if flags.get("fresh_context") is not True or flags.get("read_only") is not True \
            or flags.get("no_repair") is not True or flags.get("no_terminal") is not True:
        raise AESError("REVIEW_AUTHORITY_VIOLATION", "reviewer 必須 fresh/read_only/no_repair/no_terminal")
    blocking = list(blocking_findings or [])
    if verdict == "ACCEPT" and blocking:
        raise AESError("REVIEW_BLOCKING_PRESENT", "ACCEPT 不得帶 blocking findings")
    receipt = {
        "schema_version": 1,
        "kind": "AES_V1_REVIEW_RECEIPT",
        "profile": profile,
        "reviewer_context_id": reviewer_context_id,
        "maker_context_id": maker_context_id,
        "subject_digest": subject_digest,
        "plan_digest": plan_digest,
        "oracle_digest": oracle_digest,
        "revision": revision,
        "snapshot_digest": snapshot_digest,
        "axes": axes,
        "raw_ref": raw_ref,
        "raw_digest": raw_digest,
        "verdict": verdict,
        "blocking_findings": blocking,
        "advisory_findings": list(advisory_findings or []),
        "authority": flags,
        "issued_at": issued_at or _now_iso(),
        "expires_at": expires_at,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    receipt["receipt_digest"] = canonical_digest(receipt)
    return receipt


def verify_review_receipt(
    receipt: dict,
    *,
    expected_profile: str,
    expected_subject_digest: str,
    expected_plan_digest: str,
    expected_oracle_digest: str,
    stale: bool = False,
    now: float | None = None,
    base_dir: str | Path | None = None,
) -> dict:
    if not isinstance(receipt, dict) or receipt.get("kind") != "AES_V1_REVIEW_RECEIPT":
        raise AESError("REVIEW_RECEIPT_INVALID", "需要 AES_V1_REVIEW_RECEIPT")
    body = {k: v for k, v in receipt.items() if k != "receipt_digest"}
    if receipt.get("receipt_digest") != canonical_digest(body):
        raise AESError("REVIEW_RECEIPT_INVALID", "review receipt digest 不符")
    if expected_profile not in PROFILES or expected_profile not in PROFILES:
        raise AESError("REVIEW_PROFILE_INVALID", "expected_profile 無效")
    if receipt.get("profile") != expected_profile:
        raise AESError("REVIEW_PROFILE_MISMATCH",
                       f"不得以 {receipt.get('profile')} 冒充 {expected_profile}")
    if receipt.get("verdict") != "ACCEPT" or receipt.get("blocking_findings"):
        raise AESError("REVIEW_NOT_ACCEPTED", "review 不是無 blocking 的 ACCEPT")
    if stale or receipt.get("stale") is True:
        raise AESError("REVIEW_STALE", "review 已標記 stale/invalidated")
    if receipt.get("subject_digest") != expected_subject_digest:
        raise AESError("REVIEW_SUBJECT_MISMATCH", "review subject digest 不符")
    if receipt.get("plan_digest") != expected_plan_digest:
        raise AESError("REVIEW_PLAN_MISMATCH", "review plan digest 不符")
    if receipt.get("oracle_digest") != expected_oracle_digest:
        raise AESError("REVIEW_ORACLE_MISMATCH", "review oracle digest 不符")
    if receipt.get("reviewer_context_id") == receipt.get("maker_context_id"):
        raise AESError("REVIEW_SELF_REVIEW", "reviewer 與 maker context 相同")
    auth = receipt.get("authority") or {}
    if not (auth.get("fresh_context") is True and auth.get("read_only") is True
            and auth.get("no_repair") is True and auth.get("no_terminal") is True
            and auth.get("authority") == REVIEW_AUTHORITY):
        raise AESError("REVIEW_AUTHORITY_VIOLATION", "reviewer authority 不符")
    if receipt.get("terminal_written") is True or receipt.get("repaired") is True:
        raise AESError("REVIEW_AUTHORITY_VIOLATION", "reviewer 不得修補或寫 terminal")
    if expected_profile == "ABAR":
        axes = {a.get("axis") for a in receipt.get("axes") or [] if isinstance(a, dict)}
        if not set(ABAR_AXES_REQUIRED).issubset(axes) or not axes.issubset(set(ABAR_AXES_V2)):
            raise AESError("ABAR_AXES_INCOMPLETE", "ABAR 13 軸不完整")
    if receipt.get("expires_at"):
        exp = _parse_ts(receipt["expires_at"])
        if exp is not None and (now if now is not None else time.time()) >= exp:
            raise AESError("REVIEW_EXPIRED", "review 已過期")
    raw_ref = receipt.get("raw_ref")
    if not isinstance(raw_ref, str) or not raw_ref:
        raise AESError("REVIEW_RAW_MISSING", "review raw 檔不存在")
    raw_path = Path(raw_ref)
    if not raw_path.is_absolute() and base_dir is not None:
        candidate = Path(base_dir) / raw_path
        if candidate.is_file():
            raw_path = candidate
    if not raw_path.is_file():
        raise AESError("REVIEW_RAW_MISSING", "review raw 檔不存在")
    import hashlib
    if hashlib.sha256(raw_path.read_bytes()).hexdigest() != receipt.get("raw_digest"):
        raise AESError("REVIEW_RAW_MISMATCH", "review raw digest 不符")
    return receipt


def stage_admission(profile: str, receipt: dict, *, expected_subject_digest: str,
                    expected_plan_digest: str, expected_oracle_digest: str,
                    stale: bool = False, now: float | None = None) -> dict:
    verified = verify_review_receipt(
        receipt, expected_profile=profile,
        expected_subject_digest=expected_subject_digest,
        expected_plan_digest=expected_plan_digest,
        expected_oracle_digest=expected_oracle_digest,
        stale=stale, now=now,
    )
    stage = {
        "RRR": {"gate": "RRR_ADMITTED", "next": "COMPILER_AMBP"},
        "ABAR": {"gate": "ABAR_ADMITTED", "next": "EXECUTION_GRANT"},
        "FSAR": {"gate": "FSAR_ACCEPTED", "next": "MISSION_TERMINAL_EVIDENCE"},
    }[profile]
    return {
        "schema_version": 1,
        "kind": "AES_V1_STAGE_ADMISSION",
        "ok": True,
        "profile": profile,
        "gate": stage["gate"],
        "next": stage["next"],
        "subject_digest": expected_subject_digest,
        "plan_digest": expected_plan_digest,
        "oracle_digest": expected_oracle_digest,
        "review_digest": verified["receipt_digest"],
        "claim_ceiling": CLAIM_CEILING,
    }


def persist_invalidation(store_path: str | Path, *, reason: str, subject_digest: str | None = None,
                         plan_digest: str | None = None, profiles: list[str] | None = None) -> dict:
    """Persist stale state for review receipts (never read-time-only)."""
    path = Path(store_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file():
        try:
            store = json.loads(path.read_text(encoding="utf-8-sig"))
        except Exception:  # noqa: BLE001
            store = {"schema_version": 1, "receipts": []}
    else:
        store = {"schema_version": 1, "receipts": []}
    changed = 0
    for item in store.get("receipts") or []:
        if not isinstance(item, dict):
            continue
        match_subject = subject_digest is None or item.get("subject_digest") == subject_digest
        match_plan = plan_digest is None or item.get("plan_digest") == plan_digest
        match_profile = not profiles or item.get("profile") in profiles
        if match_subject and match_plan and match_profile and item.get("stale") is not True:
            item["stale"] = True
            item["stale_reason"] = reason
            item["stale_at"] = _now_iso()
            changed += 1
    store["updated_at"] = _now_iso()
    path.write_text(json.dumps(store, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "store": str(path), "stale_marked": changed, "reason": reason}


def propose_plan(proposal: dict) -> dict:
    """Thin commander proposal: never writes canonical state."""
    if not isinstance(proposal, dict):
        raise AESError("PLAN_PROPOSAL_INVALID", "proposal 必須是物件")
    for key in ("proposal_id", "mission_id", "plan_id", "base_revision", "base_digest"):
        if not proposal.get(key):
            raise AESError("PLAN_PROPOSAL_INVALID", f"proposal 缺少 {key}")
    if "operations" not in proposal or not isinstance(proposal.get("operations"), list):
        raise AESError("PLAN_PROPOSAL_INVALID", "proposal.operations 必須是陣列")
    return {
        "schema_version": 1,
        "kind": "AES_V1_THIN_COMMANDER_PROPOSAL",
        "ok": True,
        "proposal_id": proposal["proposal_id"],
        "canonical_write": False,
        "requires_cas": True,
        "requires_main_apply": True,
        "base_revision": proposal["base_revision"],
        "base_digest": proposal["base_digest"],
        "proposal_digest": canonical_digest(proposal),
        "claim_ceiling": CLAIM_CEILING,
    }


def verify_active_children(windows: list[dict], *, max_children: int = 3) -> dict:
    """Validate ≤3 active children, disjoint scopes and time overlap."""
    if not isinstance(windows, list) or len(windows) > max_children:
        raise AESError("ACTIVE_CHILDREN_EXCEEDED", "active children 不得超過 3")
    from .orchestration import _normalize_scope, _scope_overlap
    errors = []
    ids = set()
    worktrees = set()
    scopes = {}
    for w in windows:
        if not isinstance(w, dict) or not w.get("child_id"):
            errors.append("CHILD_ID_MISSING")
            continue
        cid = w["child_id"]
        if cid in ids:
            errors.append(f"CHILD_DUPLICATE:{cid}")
        ids.add(cid)
        wt = str(w.get("worktree") or "")
        if not wt:
            errors.append(f"WORKTREE_MISSING:{cid}")
        elif wt.casefold() in worktrees:
            errors.append(f"WORKTREE_DUPLICATE:{cid}")
        worktrees.add(wt.casefold())
        scope = w.get("write_scope")
        if isinstance(scope, str):
            scope = [x for x in scope.split(",") if x.strip()]
        if not isinstance(scope, list) or not scope:
            errors.append(f"WRITE_SCOPE_MISSING:{cid}")
            scope = []
        scopes[cid] = [_normalize_scope(x) for x in scope]
    cids = sorted(scopes)
    for i in range(len(cids)):
        for j in range(i + 1, len(cids)):
            for a in scopes[cids[i]]:
                for b in scopes[cids[j]]:
                    if _scope_overlap(a, b):
                        errors.append(f"WRITE_SCOPE_OVERLAP:{cids[i]}:{cids[j]}")
    # require at least one overlapping time pair when 2+ children
    if len(windows) >= 2:
        starts = [_parse_ts(w.get("started_at")) for w in windows]
        ends = [_parse_ts(w.get("ended_at")) for w in windows]
        if any(x is None for x in starts + ends):
            errors.append("TIME_WINDOW_INVALID")
        elif min(ends) <= max(starts):
            errors.append("NO_TIME_OVERLAP")
    return {
        "schema_version": 1,
        "kind": "AES_V1_ACTIVE_CHILDREN_RECEIPT",
        "ok": not errors,
        "children": sorted(ids),
        "errors": sorted(set(errors)),
        "claim_ceiling": CLAIM_CEILING,
    }


def validate_intent_fidelity_axis(receipt: dict, *, required: bool = True,
                                  ledger: dict | None = None) -> dict:
    """Validate the additive review intent_fidelity axis (REQ-AES-151)."""
    if not isinstance(receipt, dict):
        if required:
            raise AESError("REVIEW_RECEIPT_INVALID", "review receipt 必須是物件")
        return {"ok": False, "status": "UNVERIFIED_LEGACY",
                "errors": ["REVIEW_RECEIPT_INVALID"]}
    axes = receipt.get("axes") if isinstance(receipt.get("axes"), list) else []
    axis = next((a for a in axes if isinstance(a, dict)
                 and a.get("axis") == "intent_fidelity"), None)
    if axis is None:
        if required:
            raise AESError("INTENT_FIDELITY_NOT_PERFORMED",
                           "review 缺少 intent_fidelity 軸")
        return {"ok": False, "status": "UNVERIFIED_LEGACY",
                "errors": ["INTENT_FIDELITY_NOT_PERFORMED"]}
    status = str(axis.get("status") or axis.get("result") or "").upper()
    if status in ("NOT_PERFORMED", "INSUFFICIENT", "SKIPPED", "UNVERIFIED"):
        raise AESError(f"INTENT_FIDELITY_{status}",
                       "intent_fidelity 不能以 NOT_PERFORMED/INSUFFICIENT 取得 ACCEPT")
    if status not in ("OK", "PASS", "VALID", "ALIGNED"):
        raise AESError("INTENT_FIDELITY_INVALID",
                       f"intent_fidelity status 無效：{status!r}")
    alignment = axis.get("semantic_alignment")
    if alignment is None and isinstance(axis.get("evidence"), dict):
        alignment = axis["evidence"].get("semantic_alignment")
    if not isinstance(alignment, dict):
        raise AESError("INTENT_FIDELITY_NOT_PERFORMED",
                       "semantic_alignment 必須是具名已執行結果")
    ast = str(alignment.get("status") or "").upper()
    if ast in ("NOT_PERFORMED", "INSUFFICIENT", "SKIPPED", "UNVERIFIED", ""):
        raise AESError("INTENT_FIDELITY_NOT_PERFORMED",
                       "semantic_alignment 尚未執行")
    if ast not in ("OK", "PASS", "ALIGNED"):
        raise AESError("INTENT_FIDELITY_INVALID", "semantic_alignment 無效")
    if required and not (str(alignment.get("basis") or "").strip()
                         or str(alignment.get("evidence_ref") or "").strip()):
        raise AESError("INTENT_FIDELITY_EVIDENCE_MISSING",
                       "semantic_alignment 缺 basis/evidence_ref")
    atom_map = axis.get("atom_to_projection") or axis.get("atoms")
    if required and not isinstance(atom_map, dict):
        raise AESError("INTENT_FIDELITY_EVIDENCE_MISSING",
                       "review intent_fidelity 缺 atom_to_projection 物件對照")
    if isinstance(atom_map, dict) and any(
            not isinstance(k, str) or not k.strip()
            or not isinstance(v, str) or not v.strip()
            for k, v in atom_map.items()):
        raise AESError("INTENT_ORPHAN_ACTIVE_ATOM", "review 有 atom 未映射 projection")
    if isinstance(atom_map, dict) and ledger is not None:
        from .intent_binding_v1 import validate_intent_ledger, _atoms, _projections, _atom_id, _projection_id
        validate_intent_ledger(ledger)
        active = {_atom_id(a) for a in _atoms(ledger)
                  if a.get("status", "ACTIVE") == "ACTIVE"}
        projections = {_projection_id(p) for p in _projections(ledger)}
        if not active.issubset(set(atom_map)):
            raise AESError("INTENT_FIDELITY_EVIDENCE_MISSING",
                           "atom_to_projection 未覆蓋全部 active atoms")
        if set(atom_map) - active or any(v not in projections for v in atom_map.values()):
            raise AESError("INTENT_FIDELITY_INVALID",
                           "atom_to_projection 指向未知 atom/projection")
    return {"ok": True, "status": "VALID", "axis": axis}
