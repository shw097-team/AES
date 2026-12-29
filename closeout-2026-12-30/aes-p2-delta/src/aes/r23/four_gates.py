"""WP-PEV3-02: anti-ritual Gate R/A/I/V validators (real negative tests).

Each gate consumes real structured evidence (not prose "PASS" statements) and
returns its own machine-readable receipt.  Binding definitions live in
``AMBP/governance/GATE-POLICY-BINDINGS.json``; every gate has a dedicated
policy_class/rule/default_verdict/obligations and no generic AUTO.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

from . import CLAIM_CEILING, trust_anchors
from .signing import verify_object_signature

SCHEMA_VERSION = 1
ALLOWED_ALIGNMENTS = {"ALIGNED", "PARTIAL", "CONTRADICTED", "UNVERIFIED", "PROVENANCE_ONLY"}
SOURCE_UNAVAILABLE = {"SKIPPED", "NOT_CONFIGURED", "UNAVAILABLE"}
CV_COLUMNS = ("required", "passed", "failed", "skipped_unapproved", "could_not_verify", "not_applicable")


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def canonical_digest(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _blank(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, dict, tuple, set)):
        return len(value) == 0
    return False


def verifier_signature_payload(gate: str, doc: dict[str, Any]) -> dict[str, Any]:
    """Canonical payload that an independent verifier signs for a gate.

    Binds the gate, the subject digest, the classification digest of the
    document (without the signature containers) and the verifier metadata.
    F-04: flags alone are never trusted; signatures must verify against
    pinned keys and must match this recomputed payload.
    """
    if gate == "A":
        meta_src = doc.get("verifier") if isinstance(doc.get("verifier"), dict) else {}
        meta = {k: v for k, v in meta_src.items()
                if k not in ("signatures", "receipt")}
        body = {k: v for k, v in doc.items() if k != "verifier"}
    elif gate == "I":
        meta_src = doc.get("review") if isinstance(doc.get("review"), dict) else {}
        meta = {k: v for k, v in meta_src.items() if k != "signatures"}
        body = {k: v for k, v in doc.items() if k != "review"}
        body["review_meta"] = meta
    else:  # V
        meta_src = doc.get("verifier") if isinstance(doc.get("verifier"), dict) else {}
        meta = {k: v for k, v in meta_src.items() if k != "signatures"}
        body = {k: v for k, v in doc.items() if k != "verifier"}
        body["verifier_meta"] = meta
    return {
        "kind": "AES_PEV3_INDEPENDENT_VERIFIER_SIGNATURE",
        "gate": gate,
        "subject_digest": str(doc.get("subject_digest") or ""),
        "classification_digest": canonical_digest(body),
        "meta": meta,
    }


def verify_gate_verifier_signatures(gate: str, doc: dict[str, Any],
                                    signatures: Any) -> tuple[list[dict[str, Any]], list[str]]:
    """Cryptographically verify verifier signatures against pinned keys.

    Keys are loaded ONLY from the external workspace trust-anchors store
    (never from the document under test or a caller argument).
    """
    errors: list[str] = []
    try:
        rows = load_verifier_trust_store()
    except Exception:
        rows = []
    if not rows:
        return [], [f"{gate}_VERIFIER_KEYS_NOT_PINNED"]
    if not isinstance(signatures, list) or not signatures:
        return [], [f"{gate}_VERIFIER_SIGNATURE_MISSING"]
    expected = verifier_signature_payload(gate, doc)
    verified: list[dict[str, Any]] = []
    for s in signatures:
        if not isinstance(s, dict):
            errors.append(f"{gate}_VERIFIER_SIGNATURE_INVALID")
            continue
        principal = str(s.get("principal") or "")
        key_id = str(s.get("key_id") or "")
        if not principal or not key_id:
            errors.append(f"{gate}_VERIFIER_SIGNATURE_IDENTITY_MISSING")
            continue
        mismatched = False
        for field in ("kind", "gate", "subject_digest", "classification_digest", "meta"):
            if s.get(field) != expected[field]:
                mismatched = True
                break
        if mismatched:
            errors.append(f"{gate}_VERIFIER_SIGNATURE_PAYLOAD_MISMATCH:{principal}")
            continue
        matched_fp = None
        for row in rows:
            if row["key_id"] != key_id:
                continue
            if (str(row["principal"]).strip().casefold()
                    != principal.strip().casefold()):
                errors.append(f"{gate}_VERIFIER_SIGNATURE_PRINCIPAL_KEY_MISMATCH:{principal}")
                continue
            if verify_object_signature(s, public_key_pem=row["public_key_pem"]):
                matched_fp = row["fingerprint"]
                break
        if matched_fp is None:
            errors.append(f"{gate}_VERIFIER_SIGNATURE_UNVERIFIED:{principal}")
            continue
        verified.append({"principal": principal, "key_id": key_id,
                         "key_fingerprint": matched_fp})
    return verified, sorted(set(errors))


def load_verifier_trust_store() -> list[dict[str, Any]]:
    """Load pinned A/I/V verifier public keys from the external anchor store."""
    doc = trust_anchors.load_pinned_json("verifier-trust-store.json")
    if not isinstance(doc, dict) or doc.get("kind") != "AES_PEV3_VERIFIER_TRUST_STORE":
        return []
    from . import signing as _signing
    out: list[dict[str, Any]] = []
    seen_kids: set[str] = set()
    for row in (doc.get("keys") or []):
        if not isinstance(row, dict):
            continue
        kid = str(row.get("key_id") or "")
        principal = str(row.get("principal") or "")
        pem = row.get("public_key_pem")
        if not kid or not principal or not isinstance(pem, str) or "BEGIN PUBLIC KEY" not in pem:
            continue
        if kid in seen_kids:
            raise ValueError("VERIFIER_TRUST_STORE_DUPLICATE_KEY_ID:" + kid)
        seen_kids.add(kid)
        out.append({"key_id": kid, "principal": principal, "public_key_pem": pem,
                    "fingerprint": _signing.public_key_fingerprint(pem)})
    return out


def load_owner_trust_store() -> list[dict[str, Any]]:
    """Load and validate the pinned Owner decision trust store at load time."""
    owner_doc = trust_anchors.load_pinned_json("owner-decision-trust-store.json")
    if owner_doc.get("kind") != "AES_PEV3_OWNER_TRUST_STORE":
        raise ValueError("OWNER_TRUST_STORE_KIND_INVALID")
    rows: list[dict[str, Any]] = []
    seen_kids: set[str] = set()
    for r in owner_doc.get("keys") or []:
        if not isinstance(r, dict):
            raise ValueError("OWNER_TRUST_STORE_ROW_INVALID")
        kid = str(r.get("key_id") or "")
        if not kid or kid in seen_kids:
            raise ValueError("OWNER_TRUST_STORE_KEY_ID_INVALID_OR_DUPLICATE")
        principal = str(r.get("principal") or "").strip()
        if not principal:
            raise ValueError("OWNER_TRUST_STORE_PRINCIPAL_EMPTY")
        pem = r.get("public_key_pem")
        if not isinstance(pem, str) or not pem.strip() or "BEGIN PUBLIC KEY" not in pem:
            raise ValueError("OWNER_TRUST_STORE_PUBLIC_KEY_INVALID")
        from .signing import _load_public
        try:
            _load_public(pem)
        except Exception as exc:  # noqa: BLE001
            raise ValueError("OWNER_TRUST_STORE_PUBLIC_KEY_INVALID") from exc
        seen_kids.add(kid)
        rows.append(r)
    return rows


def load_gate_bindings(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    doc = json.loads(p.read_text(encoding="utf-8"))
    check = verify_gate_policy_bindings(doc)
    if not check["ok"]:
        raise ValueError("GATE_POLICY_BINDINGS_INVALID:" + ",".join(check["errors"]))
    return doc


def verify_gate_policy_bindings(doc: Any) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(doc, dict) or doc.get("kind") != "AES_PEV3_GATE_POLICY_BINDINGS":
        return {"ok": False, "errors": ["BINDINGS_KIND_INVALID"]}
    gates = doc.get("gates")
    if not isinstance(gates, dict) or set(gates) != {"R", "A", "I", "V"}:
        return {"ok": False, "errors": ["BINDINGS_GATE_SET_INVALID"]}
    seen_classes: set[str] = set()
    seen_rules: set[str] = set()
    for gid, b in gates.items():
        if not isinstance(b, dict):
            errors.append("BINDING_NOT_OBJECT:" + gid)
            continue
        for field in ("policy_class", "rule_id", "default_verdict", "unknown_verdict",
                      "obligations", "negative_fixture", "positive_fixture"):
            if _blank(b.get(field)):
                errors.append(f"BINDING_FIELD_MISSING:{gid}:{field}")
        if b.get("generic_auto") is not False:
            errors.append("GENERIC_AUTO_FORBIDDEN:" + gid)
        if b.get("default_verdict") not in ("FAIL", "HOLD", "ESCALATE"):
            errors.append("BINDING_DEFAULT_NOT_FAIL_CLOSED:" + gid)
        if not isinstance(b.get("obligations"), list) or len(b.get("obligations") or []) < 3:
            errors.append("BINDING_OBLIGATIONS_TOO_SMALL:" + gid)
        pc = str(b.get("policy_class") or "")
        rid = str(b.get("rule_id") or "")
        if pc in seen_classes:
            errors.append("BINDING_POLICY_CLASS_SHARED:" + gid)
        if rid in seen_rules:
            errors.append("BINDING_RULE_SHARED:" + gid)
        seen_classes.add(pc)
        seen_rules.add(rid)
    return {"ok": not errors, "errors": sorted(set(errors))}


def _receipt(gate: str, errors: list[str], extra: dict[str, Any] | None = None,
             binding: dict[str, Any] | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "kind": f"AES_PEV3_GATE_{gate}_RECEIPT",
        "gate": gate,
        "ok": not errors,
        "verdict": "PASS_TEST_ENV_ONLY" if not errors else "HOLD",
        "errors": sorted(set(errors)),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    if binding:
        for k in ("policy_class", "rule_id", "default_verdict", "obligations"):
            out[k] = binding.get(k)
    if extra:
        out.update(extra)
    out["receipt_digest"] = canonical_digest(out)
    return out


# --------------------------------------------------------------------------- R
def gate_r_research(doc: dict[str, Any], *, raw_sources: dict[str, str] | None = None,
                    binding: dict[str, Any] | None = None) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(doc, dict):
        return _receipt("R", ["R_DOC_NOT_OBJECT"], binding=binding)
    if not isinstance(raw_sources, dict) or not raw_sources:
        errors.append("R_RAW_SOURCES_REQUIRED_FOR_QUOTE_VERIFICATION")
    contract = doc.get("outcome_contract")
    if not isinstance(contract, dict):
        errors.append("R_NEEDS_SCOPE:OUTCOME_CONTRACT_MISSING")
        contract = {}
    for field in ("decision_question", "scope", "time_window", "authority",
                  "exclusions", "budget", "output_format"):
        if _blank(contract.get(field)):
            errors.append("R_NEEDS_SCOPE" if field == "scope" else "R_CONTRACT_FIELD_MISSING:" + field)
    sources = doc.get("source_ledger")
    if not isinstance(sources, list) or not sources:
        errors.append("R_SOURCE_LEDGER_EMPTY")
        sources = []
    source_map: dict[str, dict[str, Any]] = {}
    trusted_raw_sids: set[str] = set()
    for i, s in enumerate(sources):
        if not isinstance(s, dict) or _blank(s.get("source_id")):
            errors.append(f"R_SOURCE_ROW_INVALID:{i}")
            continue
        sid = str(s["source_id"])
        if sid in source_map:
            errors.append("R_SOURCE_DUPLICATE:" + sid)
        source_map[sid] = s
        for field in ("acquisition", "locator", "retrieved_at"):
            if _blank(s.get(field)):
                errors.append(f"R_SOURCE_FIELD_MISSING:{sid}:{field}")
        status = str(s.get("status") or "OK").upper()
        if status in SOURCE_UNAVAILABLE:
            if _blank(s.get("unavailable_reason")):
                errors.append(f"R_SOURCE_UNAVAILABLE_NO_REASON:{sid}")
            continue
        if _blank(s.get("raw_sha256")):
            errors.append(f"R_SOURCE_RAW_HASH_MISSING:{sid}")
        if s.get("bytes") is None and s.get("lines") is None:
            errors.append(f"R_SOURCE_BYTES_OR_LINES_MISSING:{sid}")
        if isinstance(raw_sources, dict):
            if sid not in raw_sources:
                errors.append(f"R_RAW_SOURCE_MISSING:{sid}")
            elif _blank(s.get("raw_sha256")) is False:
                raw_text = str(raw_sources.get(sid) or "")
                if sha256_text(raw_text) != s.get("raw_sha256"):
                    errors.append(f"R_SOURCE_RAW_HASH_MISMATCH:{sid}")
                else:
                    trusted_raw_sids.add(sid)
    claims = doc.get("claim_ledger")
    if not isinstance(claims, list) or not claims:
        errors.append("R_CLAIM_LEDGER_EMPTY")
        claims = []
    claim_ids: list[str] = []
    counter = doc.get("counterquery")
    if not isinstance(counter, list):
        counter = []
    cq_by_claim: dict[str, list[dict[str, Any]]] = {}
    for cq in counter:
        if isinstance(cq, dict) and not _blank(cq.get("claim_id")):
            cq_by_claim.setdefault(str(cq["claim_id"]), []).append(cq)
    for i, c in enumerate(claims):
        if not isinstance(c, dict) or _blank(c.get("claim_id")):
            errors.append(f"R_CLAIM_ROW_INVALID:{i}")
            continue
        cid = str(c["claim_id"])
        claim_ids.append(cid)
        quote = c.get("quote")
        locator = c.get("locator")
        status = str(c.get("status") or "UNVERIFIED").upper()
        if _blank(quote) or _blank(locator):
            errors.append(f"R_CLAIM_UNVERIFIED_MISSING_LOCATOR_OR_QUOTE:{cid}")
            if status != "UNVERIFIED":
                errors.append(f"R_MISSING_QUOTE_CANNOT_BE_VERIFIED:{cid}")
        if not _blank(quote):
            qsha = sha256_text(str(quote))
            if c.get("quote_sha256") != qsha:
                errors.append(f"R_QUOTE_HASH_MISMATCH:{cid}")
            sid = str(c.get("source_id") or "")
            src_row = source_map.get(sid)
            if not sid or src_row is None:
                errors.append(f"R_CLAIM_SOURCE_UNDECLARED:{cid}:{sid or 'MISSING'}")
            elif str(src_row.get("status") or "OK").upper() in SOURCE_UNAVAILABLE:
                errors.append(f"R_CLAIM_USES_UNAVAILABLE_SOURCE:{cid}:{sid}")
            elif sid not in trusted_raw_sids or not isinstance(raw_sources, dict):
                errors.append(f"R_CLAIM_SOURCE_RAW_NOT_VERIFIED:{cid}:{sid}")
            elif str(quote) not in str(raw_sources.get(sid) or ""):
                errors.append(f"R_QUOTE_NOT_FOUND_IN_RAW:{cid}")
            else:
                pass
        align = c.get("semantic_alignment")
        if align not in ALLOWED_ALIGNMENTS:
            errors.append(f"R_SEMANTIC_ALIGNMENT_INVALID:{cid}")
        if status == "VERIFIED" and align in (None, "PROVENANCE_ONLY", "UNVERIFIED"):
            errors.append(f"R_PROVENANCE_NOT_SEMANTIC_ALIGNMENT:{cid}")
        if c.get("no_search_result_treated_as_absent") is True:
            errors.append(f"R_NO_RESULT_TREATED_AS_ABSENT:{cid}")
        need_counter = bool(c.get("decision_flip") or c.get("high_risk")
                            or c.get("low_support") or align in ("UNVERIFIED", "CONTRADICTED"))
        if need_counter:
            entries = cq_by_claim.get(cid) or []
            if not entries:
                errors.append(f"R_COUNTERQUERY_MISSING:{cid}")
            for cq in entries:
                q = str(cq.get("query") or "").strip()
                if not q:
                    errors.append(f"R_COUNTERQUERY_EMPTY:{cid}")
                elif len(q) < 8 or q.casefold() in {"aes", "查一下", "search", "query"}:
                    errors.append(f"R_COUNTERQUERY_GENERIC:{cid}")
                cands = cq.get("candidates")
                if not isinstance(cands, list) or not cands:
                    errors.append(f"R_COUNTERQUERY_ZERO_CANDIDATES:{cid}")
                if cq.get("reviewed") is not True:
                    errors.append(f"R_COUNTERQUERY_NOT_REVIEWED:{cid}")
                rr = cq.get("rejected_reasons")
                if not isinstance(rr, list) or not rr:
                    errors.append(f"R_COUNTERQUERY_REJECT_REASONS_MISSING:{cid}")
                if cq.get("status") == "RESISTED" and (not cands or cq.get("reviewed") is not True):
                    errors.append(f"R_COUNTERQUERY_CANNOT_BE_RESISTED:{cid}")
        if c.get("research_pass_implies_implementation_pass") is True:
            errors.append(f"R_RESEARCH_PASS_NOT_IMPLEMENTATION_PASS:{cid}")
    # Denominator: every declared item must remain visible.
    denom = doc.get("denominator")
    if not isinstance(denom, dict):
        errors.append("R_DENOMINATOR_MISSING")
    else:
        items = denom.get("items")
        if not isinstance(items, list) or not items:
            errors.append("R_DENOMINATOR_EMPTY")
        else:
            ids = []
            for it in items:
                if isinstance(it, dict):
                    iid = it.get("id")
                    if _blank(iid):
                        errors.append("R_DENOMINATOR_ITEM_ID_MISSING")
                    ids.append(str(iid))
                    disp = str(it.get("disposition") or "").upper()
                    if disp not in ("ASSESSED", "UNASSESSED", "EXCLUDED"):
                        errors.append(f"R_DENOMINATOR_ITEM_UNJUDGED:{iid}")
                    if disp == "ASSESSED" and it.get("in_claim_ledger") is False:
                        errors.append(f"R_DENOMINATOR_ASSESSED_NOT_IN_CLAIMS:{iid}")
                else:
                    errors.append("R_DENOMINATOR_ITEM_INVALID")
            if len(set(ids)) != len(ids):
                errors.append("R_DENOMINATOR_DUPLICATE_ITEM")
            declared = denom.get("total")
            if declared is not None and declared != len(items):
                errors.append("R_DENOMINATOR_TOTAL_MISMATCH")
            if denom.get("hidden_items_dropped") is True:
                errors.append("R_DENOMINATOR_ITEM_DROPPED")
            if denom.get("coverage_recomputed_from_raw") is not True:
                errors.append("R_DENOMINATOR_NOT_RECOMPUTED_FROM_RAW")
        if not isinstance(denom.get("unassessed") or doc.get("unassessed"), list):
            errors.append("R_DENOMINATOR_UNASSESSED_NOT_DISCLOSED")
    audit = doc.get("report_audit")
    if not isinstance(audit, dict) or audit.get("ok") is not True:
        errors.append("R_REPORT_AUDIT_NOT_PASSED")
    else:
        checked = audit.get("checked_claim_ids")
        if isinstance(checked, list) and set(checked) != set(claim_ids):
            errors.append("R_REPORT_AUDIT_CLAIM_SET_MISMATCH")
        if audit.get("unreviewed_items_disappeared") is True:
            errors.append("R_REPORT_AUDIT_ITEMS_DISAPPEARED")
    return _receipt("R", errors, binding=binding,
                    extra={"source_count": len(sources), "claim_count": len(claims)})


# --------------------------------------------------------------------------- A
def gate_a_ambp(doc: dict[str, Any], *, authors: Iterable[str] = (),
                binding: dict[str, Any] | None = None,
                require_independent_verifier: bool = True) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(doc, dict):
        return _receipt("A", ["A_DOC_NOT_OBJECT"], binding=binding)
    authors = {str(a) for a in authors} | {"main", "aes-main", "aes_main"}
    atoms = doc.get("intent_atoms")
    if not isinstance(atoms, list) or not atoms:
        errors.append("A_INTENT_ATOMS_MISSING")
        atoms = []
    atom_map: dict[str, dict[str, Any]] = {}
    for a in atoms:
        if not isinstance(a, dict) or _blank(a.get("atom_id")) or _blank(a.get("text")):
            errors.append("A_INTENT_ATOM_INVALID")
            continue
        if str(a["atom_id"]) in atom_map:
            errors.append("A_INTENT_ATOM_DUPLICATE:" + str(a["atom_id"]))
        atom_map[str(a["atom_id"])] = a
    requirements = doc.get("requirements")
    wps = doc.get("work_packages")
    acs = doc.get("acceptance")
    oracles = doc.get("oracles")
    if not isinstance(requirements, list) or not requirements:
        errors.append("A_REQUIREMENTS_MISSING")
        requirements = []
    if not isinstance(wps, dict) or not wps:
        errors.append("A_WORK_PACKAGES_MISSING")
        wps = {}
    if not isinstance(acs, dict) or not acs:
        errors.append("A_ACCEPTANCE_MISSING")
        acs = {}
    if not isinstance(oracles, dict) or not oracles:
        errors.append("A_ORACLES_MISSING")
        oracles = {}
    active_req_ids = [str(r.get("req_id")) for r in requirements
                      if isinstance(r, dict) and r.get("active", True) and not _blank(r.get("req_id"))]
    all_req_ids = [str(r.get("req_id")) for r in requirements
                   if isinstance(r, dict) and not _blank(r.get("req_id"))]
    referenced_acs: set[str] = set()
    referenced_wps: set[str] = set()
    for r in requirements:
        if not isinstance(r, dict) or _blank(r.get("req_id")):
            errors.append("A_REQUIREMENT_ROW_INVALID")
            continue
        rid = str(r["req_id"])
        if r.get("optional") is True:
            errors.append(f"A_REQUIRED_ITEM_BECAME_OPTIONAL:{rid}")
        if r.get("moved_to_change_request") is True or r.get("deferred_to_p2") is True:
            errors.append(f"A_SCOPE_REDUCTION_THROUGH_CR_OR_P2:{rid}")
        atoms_for = r.get("source_atoms")
        if not isinstance(atoms_for, list) or not atoms_for:
            errors.append(f"A_ORPHAN_REQUIREMENT_NO_SOURCE_ATOM:{rid}")
            atoms_for = []
        for aid in atoms_for:
            if str(aid) not in atom_map:
                errors.append(f"A_UNKNOWN_SOURCE_ATOM:{rid}:{aid}")
        proj = r.get("projection")
        if not isinstance(proj, dict):
            errors.append(f"A_INTENT_PROJECTION_MISSING:{rid}")
        else:
            pst = str(proj.get("status") or "")
            ptext = proj.get("text")
            if pst == "PRESERVED":
                src_texts = [str(atom_map[str(a)]["text"]) for a in atoms_for if str(a) in atom_map]
                if not src_texts:
                    errors.append(f"A_PRESERVED_PROJECTION_NO_ATOM_TEXT:{rid}")
                else:
                    exact_join = "".join(src_texts)
                    exact_nl = "\n".join(src_texts)
                    if ptext not in (exact_join, exact_nl):
                        errors.append(f"A_PRESERVED_PROJECTION_NOT_VERBATIM:{rid}")
            elif pst in ("DERIVED", "AI_DERIVED", "SUMMARY"):
                if r.get("owner_explicit") is True or str(proj.get("authority") or "") == "OWNER_EXPLICIT":
                    errors.append(f"A_AI_DERIVED_UPGRADED_TO_OWNER_EXPLICIT:{rid}")
            elif pst not in ("CONFLICT_RETAINED",):
                errors.append(f"A_INTENT_PROJECTION_STATUS_INVALID:{rid}")
            if r.get("conflict_silently_merged") is True:
                errors.append(f"A_INTENT_CONFLICT_SILENTLY_MERGED:{rid}")
        wp_id = str(r.get("wp_id") or "")
        if wp_id not in wps:
            errors.append(f"A_REQUIREMENT_ORPHAN_WP:{rid}")
        else:
            referenced_wps.add(wp_id)
            wp = wps.get(wp_id) or {}
            if wp.get("owner") != r.get("owner"):
                errors.append(f"A_OWNER_CONFLICT:{rid}")
            if wp.get("write_scope") != r.get("write_scope"):
                errors.append(f"A_WRITE_SCOPE_MISMATCH:{rid}")
        for field in ("write_scope", "owner", "oracle", "evidence_schema", "rollback", "budget"):
            if _blank(r.get(field)):
                errors.append(f"A_REQUIREMENT_PLACEMENT_FIELD_MISSING:{rid}:{field}")
        if r.get("oracle") not in oracles:
            errors.append(f"A_UNKNOWN_ORACLE:{rid}:{r.get('oracle')}")
        ac_ids = r.get("ac_ids")
        if not isinstance(ac_ids, list) or not ac_ids:
            errors.append(f"A_REQUIREMENT_ORPHAN_AC:{rid}")
        else:
            for aid in ac_ids:
                referenced_acs.add(str(aid))
                if str(aid) not in acs:
                    errors.append(f"A_UNKNOWN_AC:{rid}:{aid}")
    # Orphan ACs/WPs/oracles (not referenced by any requirement).
    for aid, ac in acs.items():
        if str(aid) not in referenced_acs:
            errors.append(f"A_ORPHAN_ACCEPTANCE:{aid}")
        if not isinstance(ac, dict):
            errors.append(f"A_AC_NOT_OBJECT:{aid}")
            continue
        steps = ac.get("executable_steps")
        if not isinstance(steps, list) or not steps:
            errors.append(f"A_AC_NOT_EXECUTABLE:{aid}")
        for field in ("expected_outcome", "negative_control"):
            if _blank(ac.get(field)):
                errors.append(f"A_AC_FIELD_MISSING:{aid}:{field}")
        if ac.get("executable") is False:
            errors.append(f"A_AC_NOT_EXECUTABLE:{aid}")
    for wid in wps:
        if str(wid) not in referenced_wps:
            errors.append(f"A_ORPHAN_WORK_PACKAGE:{wid}")
    # Denominator frozen and complete.
    denom = doc.get("denominator")
    if not isinstance(denom, dict):
        errors.append("A_DENOMINATOR_MISSING")
    else:
        if denom.get("frozen") is not True:
            errors.append("A_DENOMINATOR_NOT_FROZEN")
        for flag in ("full_quantity_required", "scope_reduction_allowed", "partial_acceptance_allowed"):
            want = flag in ("full_quantity_required",)
            if denom.get(flag) is not want:
                errors.append(f"A_DENOMINATOR_FLAG_INVALID:{flag}")
        if denom.get("scope_reduction_allowed") is True:
            errors.append("A_SCOPE_REDUCTION_ALLOWED")
        if denom.get("partial_acceptance_allowed") is True:
            errors.append("A_PARTIAL_ACCEPTANCE_ALLOWED")
        freeze_set = {
            "requirements": sorted(str(x) for x in (denom.get("requirements") or [])),
            "work_packages": sorted(str(x) for x in (denom.get("work_packages") or [])),
            "acceptance": sorted(str(x) for x in (denom.get("acceptance") or [])),
            "oracles": sorted(str(x) for x in (denom.get("oracles") or [])),
        }
        if freeze_set["requirements"] != sorted(all_req_ids):
            errors.append("A_DENOMINATOR_REQUIREMENT_SET_MISMATCH")
        if freeze_set["work_packages"] != sorted(str(x) for x in wps):
            errors.append("A_DENOMINATOR_WP_SET_MISMATCH")
        if freeze_set["acceptance"] != sorted(str(x) for x in acs):
            errors.append("A_DENOMINATOR_AC_SET_MISMATCH")
        if freeze_set["oracles"] != sorted(str(x) for x in oracles):
            errors.append("A_DENOMINATOR_ORACLE_SET_MISMATCH")
        expected_hash = canonical_digest(freeze_set)
        if denom.get("hash") != expected_hash:
            errors.append("A_DENOMINATOR_HASH_MISMATCH")
        if denom.get("changed_without_receipt") is True:
            errors.append("A_DENOMINATOR_CHANGED_WITHOUT_RECEIPT")
        # Active atoms must all map to some requirement.
        mapped_atoms = set()
        for r in requirements:
            if isinstance(r, dict):
                mapped_atoms.update(str(x) for x in (r.get("source_atoms") or []))
        for aid, atom in atom_map.items():
            if atom.get("active", True) and aid not in mapped_atoms:
                errors.append(f"A_ACTIVE_INTENT_ATOM_UNMAPPED:{aid}")
    # DAG: all nodes exist; acyclic.
    dag = doc.get("dag")
    if not isinstance(dag, list) or not dag:
        errors.append("A_DAG_MISSING")
    else:
        adj: dict[str, list[str]] = {}
        nodes = set(str(x) for x in wps)
        for edge in dag:
            if not isinstance(edge, dict):
                errors.append("A_DAG_EDGE_INVALID")
                continue
            u, v = str(edge.get("from") or ""), str(edge.get("to") or "")
            if u not in nodes or v not in nodes or not u or not v:
                errors.append(f"A_DAG_UNKNOWN_NODE:{u}->{v}")
            adj.setdefault(u, []).append(v)
        visiting, visited = set(), set()
        def _dfs(n: str) -> bool:
            if n in visiting:
                return False
            if n in visited:
                return True
            visiting.add(n)
            for m in adj.get(n, []):
                if not _dfs(m):
                    return False
            visiting.discard(n)
            visited.add(n)
            return True
        for n in sorted(nodes):
            if not _dfs(n):
                errors.append("A_DAG_CYCLE")
                break
    # Per-gate dedicated policy bindings (no shared generic AUTO).
    gates = doc.get("hard_gates")
    if not isinstance(gates, list) or len(gates) < 4:
        errors.append("A_HARD_GATES_MISSING")
        gates = []
    else:
        seen_pc: set[str] = set()
        seen_rid: set[str] = set()
        seen_stage: set[str] = set()
        for g in gates:
            if not isinstance(g, dict):
                errors.append("A_HARD_GATE_INVALID")
                continue
            for field in ("policy_class", "rule_id", "default_verdict", "obligations",
                          "negative_fixture"):
                if _blank(g.get(field)):
                    errors.append(f"A_HARD_GATE_FIELD_MISSING:{field}")
            if g.get("default_verdict") == "AUTO":
                errors.append("A_HARD_GATE_GENERIC_AUTO_FORBIDDEN")
            pc, rid = str(g.get("policy_class") or ""), str(g.get("rule_id") or "")
            if pc in seen_pc:
                errors.append("A_HARD_GATE_SHARED_POLICY_CLASS:" + pc)
            if rid in seen_rid:
                errors.append("A_HARD_GATE_SHARED_RULE:" + rid)
            seen_pc.add(pc)
            seen_rid.add(rid)
            stage = str(g.get("stage") or g.get("gate") or "")
            seen_stage.add(stage)
        if not {"R", "A", "I", "V"}.issubset(seen_stage):
            errors.append("A_HARD_GATE_STAGES_INCOMPLETE")
    # Self-evaluation ban (always enforced, even for the structural
    # placeholder verifier).  Independent-verification strength + signatures
    # are required only when require_independent_verifier is set; the AMBP
    # r23 package validator separately requires a signed verifier receipt.
    verifier = doc.get("verifier")
    if isinstance(verifier, dict):
        vp = str(verifier.get("principal") or "")
        if verifier.get("is_author") is True or verifier.get("is_main") is True or vp in authors:
            errors.append("A_SELF_EVALUATION_FORBIDDEN")
    if require_independent_verifier:
        if not isinstance(verifier, dict):
            errors.append("A_INDEPENDENT_VERIFIER_MISSING")
        else:
            vp = str(verifier.get("principal") or "")
            if not vp:
                errors.append("A_VERIFIER_PRINCIPAL_MISSING")
            if verifier.get("fresh_read_only") is not True:
                errors.append("A_VERIFIER_NOT_FRESH_READ_ONLY")
            for flag in ("denominator_recomputed", "intent_projection_recomputed",
                         "ac_executability_recomputed"):
                if verifier.get(flag) is not True:
                    errors.append("A_VERIFIER_RECOMPUTE_MISSING:" + flag)
            verified, sig_errs = verify_gate_verifier_signatures(
                "A", doc, verifier.get("signatures"))
            errors.extend(sig_errs)
    if doc.get("author_self_evaluated") is True:
        errors.append("A_AUTHOR_SELF_EVALUATION_FORBIDDEN")
    return _receipt("A", errors, binding=binding,
                    extra={"active_requirements": len(active_req_ids),
                           "acceptance_count": len(acs),
                           "independent_verifier_required": bool(require_independent_verifier)})


# --------------------------------------------------------------------------- I
REQUIRED_NEGATIVE_MUTANTS = (
    "missing_receipt", "tampered_digest", "stale_subject", "skip",
    "wrong_route", "cache_replay", "env_override", "direct_write",
)


def gate_i_implementation(doc: dict[str, Any], *, authors: Iterable[str] = (),
                          binding: dict[str, Any] | None = None) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(doc, dict):
        return _receipt("I", ["I_DOC_NOT_OBJECT"], binding=binding)
    authors = {str(a) for a in authors} | {"main", "aes-main", "aes_main"}
    if _blank(doc.get("baseline_tree_digest")):
        errors.append("I_BASELINE_MISSING")
    if _blank(doc.get("subject_digest")):
        errors.append("I_SUBJECT_DIGEST_MISSING")
    if doc.get("facts_source") not in ("protected_probe", "state_probe", "pip_wrapper"):
        errors.append("I_FACTS_NOT_FROM_PROTECTED_PROBE")
    if doc.get("facts_caller_self_reported") is True:
        errors.append("I_CALLER_SELF_REPORTED_FACTS_FORBIDDEN")
    change_map = doc.get("change_mapping")
    if not isinstance(change_map, list) or not change_map:
        errors.append("I_CHANGE_MAPPING_MISSING")
    else:
        for m in change_map:
            if not isinstance(m, dict) or _blank(m.get("req_id")) or _blank(m.get("wp_id")):
                errors.append("I_CHANGE_MAPPING_ROW_INVALID")
    if not isinstance(doc.get("write_scope"), list) or not doc.get("write_scope"):
        errors.append("I_WRITE_SCOPE_MISSING")
    lkg = doc.get("lkg")
    if _blank(lkg):
        errors.append("I_LKG_MISSING")
    rollback = doc.get("rollback")
    if not isinstance(rollback, dict) or rollback.get("tested") is not True:
        errors.append("I_ROLLBACK_NOT_TESTED")
    elif _blank(rollback.get("readback_receipt")):
        errors.append("I_ROLLBACK_READBACK_MISSING")
    effects = doc.get("effects")
    if not isinstance(effects, list) or not effects:
        errors.append("I_EFFECTS_MISSING")
        effects = []
    for e in effects:
        if not isinstance(e, dict) or _blank(e.get("effect_id")):
            errors.append("I_EFFECT_ROW_INVALID")
            continue
        if e.get("wrapper") not in ("begin_effect", "protected_effect_wrapper"):
            errors.append(f"I_EFFECT_DIRECT_BYPASS:{e.get('effect_id')}")
        if _blank(e.get("receipt_digest")):
            errors.append(f"I_EFFECT_RECEIPT_MISSING:{e.get('effect_id')}")
        if e.get("policy_verdict") != "AUTO":
            errors.append(f"I_EFFECT_POLICY_NOT_AUTO:{e.get('effect_id')}")
    reqs = doc.get("requirements")
    if not isinstance(reqs, list) or not reqs:
        errors.append("I_REQUIREMENTS_MISSING")
        reqs = []
    for r in reqs:
        if not isinstance(r, dict) or _blank(r.get("req_id")):
            errors.append("I_REQUIREMENT_ROW_INVALID")
            continue
        rid = str(r["req_id"])
        for field in ("entrypoint", "trigger", "producer", "consumer",
                      "producer_digest", "consumer_digest", "observable_behavior"):
            if _blank(r.get(field)):
                if field == "trigger":
                    errors.append(f"I_REQ_NO_TRIGGER:{rid}")
                else:
                    errors.append(f"I_REQ_WIRING_FIELD_MISSING:{rid}:{field}")
        chain = r.get("call_chain")
        if not isinstance(chain, list) or len(chain) < 2:
            errors.append(f"I_REQ_CALL_CHAIN_NOT_WIRED:{rid}")
        elif not _blank(r.get("entrypoint")) and str(r["entrypoint"]) not in [str(x) for x in chain]:
            errors.append(f"I_REQ_ENTRYPOINT_NOT_IN_CHAIN:{rid}")
        inv = r.get("invocation")
        if not isinstance(inv, dict) or inv.get("exit_code") != 0:
            errors.append(f"I_REQ_NOT_INVOKED:{rid}")
        elif _blank(inv.get("argv")) or _blank(inv.get("observed_digest")):
            errors.append(f"I_REQ_INVOCATION_EVIDENCE_INCOMPLETE:{rid}")
        if r.get("only_file_exists") is True or r.get("mock_only") is True:
            errors.append(f"I_REQ_EXISTENCE_OR_MOCK_ONLY:{rid}")
        if r.get("trigger_absent") is True:
            errors.append(f"I_REQ_NO_TRIGGER:{rid}")
    muts = doc.get("negative_mutants")
    mut_map: dict[str, dict[str, Any]] = {}
    if isinstance(muts, list):
        for m in muts:
            if isinstance(m, dict) and m.get("control"):
                mut_map[str(m["control"])] = m
    for need in REQUIRED_NEGATIVE_MUTANTS:
        m = mut_map.get(need)
        if m is None:
            errors.append("I_NEGATIVE_MUTANT_MISSING:" + need)
        elif m.get("bad_red") is not True or m.get("good_green") is not True:
            errors.append("I_NEGATIVE_MUTANT_NOT_RED_GREEN:" + need)
    if doc.get("test_or_oracle_or_policy_changed") is True:
        if doc.get("grade") != "S":
            errors.append("I_PROTECTED_ORACLE_TEST_POLICY_CHANGE_NOT_S")
        if _blank(doc.get("subject_before")) or doc.get("subject_before") == doc.get("subject_digest"):
            errors.append("I_SUBJECT_NOT_REBUILT_AFTER_PROTECTED_CHANGE")
    inst = doc.get("installed")
    if not isinstance(inst, dict):
        errors.append("I_INSTALLED_PARITY_MISSING")
    else:
        if _blank(inst.get("source_digest")) or inst.get("source_digest") != inst.get("installed_digest"):
            errors.append("I_INSTALLED_SOURCE_DIGEST_MISMATCH")
        if inst.get("smoke_exit_code") != 0:
            errors.append("I_INSTALLED_SMOKE_FAILED")
        for field in ("installed_entry", "version", "plugin_pin", "deps_pin"):
            if _blank(inst.get(field)):
                errors.append("I_INSTALLED_FIELD_MISSING:" + field)
    grade = str(doc.get("grade") or "S")
    review = doc.get("review")
    if not isinstance(review, dict):
        errors.append("I_INDEPENDENT_REVIEW_MISSING")
    else:
        vp = str(review.get("principal") or "")
        if review.get("independent") is not True:
            errors.append("I_REVIEW_NOT_INDEPENDENT")
        if vp in authors or not vp:
            errors.append("I_REVIEW_BY_AUTHOR_OR_MAIN")
        if grade == "S":
            if review.get("fresh_read_only") is not True:
                errors.append("I_S_REVIEW_NOT_FRESH_READ_ONLY")
            sigs = review.get("signatures")
            verified, sig_errs = verify_gate_verifier_signatures(
                "I", doc, sigs)
            errors.extend(sig_errs)
            if (len({v["principal"] for v in verified}) < 2
                    or len({v["key_id"] for v in verified}) < 2
                    or len({v["key_fingerprint"] for v in verified}) < 2):
                errors.append("I_S_REQUIRES_TWO_INDEPENDENT_SIGNATURES")
        elif grade == "M" and vp in authors:
            errors.append("I_M_REVIEW_MISSING_INDEPENDENT_VERIFIER")
        if review.get("known_lie") is True:
            errors.append("I_REVIEW_KNOWN_LIE")
    if doc.get("facts_only_caller_summary") is True:
        errors.append("I_CALLER_SUMMARY_ONLY")
    return _receipt("I", errors, binding=binding)


# --------------------------------------------------------------------------- V
def gate_v_acceptance(doc: dict[str, Any], *, authors: Iterable[str] = (),
                      binding: dict[str, Any] | None = None) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(doc, dict):
        return _receipt("V", ["V_DOC_NOT_OBJECT"], binding=binding)
    authors = {str(a) for a in authors} | {"main", "aes-main", "aes_main"}
    denom = doc.get("denominator")
    pass_numerator = 0
    if not isinstance(denom, dict):
        errors.append("V_DENOMINATOR_MISSING")
        denom = {}
    for col in CV_COLUMNS:
        if col not in denom:
            errors.append("V_DENOMINATOR_COLUMN_MISSING:" + col)
        elif not isinstance(denom.get(col), int) or denom.get(col) < 0:
            errors.append("V_DENOMINATOR_COLUMN_INVALID:" + col)
    results = doc.get("results")
    skip_ids: set[str] = set()
    na_ids: set[str] = set()
    all_result_ids: set[str] = set()
    if isinstance(results, list) and results:
        counts = {k: 0 for k in CV_COLUMNS}
        seen_result_ids: set[str] = set()
        for r in results:
            if not isinstance(r, dict) or _blank(r.get("id")):
                errors.append("V_RESULT_ROW_INVALID")
                continue
            rid = str(r.get("id"))
            if rid in seen_result_ids:
                errors.append(f"V_DUPLICATE_RESULT_ID:{rid}")
            seen_result_ids.add(rid)
            outcome = str(r.get("outcome") or "").upper()
            all_result_ids.add(str(r.get("id")))
            if outcome == "PASS":
                counts["passed"] += 1
            elif outcome == "FAIL":
                counts["failed"] += 1
            elif outcome == "SKIP":
                counts["skipped_unapproved"] += 1
                skip_ids.add(str(r.get("id")))
                errors.append(f"V_SKIPPED_UNAPPROVED_OUTCOME:{r.get('id')}")
            elif outcome in ("CV", "COULD_NOT_VERIFY", "UNVERIFIED", "NOT_RUN", "TIMEOUT"):
                counts["could_not_verify"] += 1
            elif outcome in ("NA", "NOT_APPLICABLE"):
                counts["not_applicable"] += 1
                na_ids.add(str(r.get("id")))
            else:
                errors.append(f"V_RESULT_OUTCOME_INVALID:{r.get('id')}:{outcome}")
            if outcome == "PASS" and (r.get("counted_as_pass_while_cv") is True
                                      or r.get("could_not_verify") is True):
                errors.append(f"V_CV_IN_PASS_NUMERATOR:{r.get('id')}")
            if outcome == "PASS":
                if _blank(r.get("raw_ref")) or _blank(r.get("raw_sha256")):
                    errors.append(f"V_PASS_WITHOUT_RAW_LOG:{r.get('id')}")
                if r.get("recomputed_by_verifier") is not True:
                    errors.append(f"V_PASS_NOT_RECOMPUTED_FROM_RAW:{r.get('id')}")
            if r.get("old_subject_verdict") is True or r.get("stale_subject") is True:
                errors.append(f"V_OLD_SUBJECT_VERDICT_REUSED:{r.get('id')}")
        counts["required"] = sum(counts[k] for k in CV_COLUMNS if k != "required")
        for col in CV_COLUMNS:
            if col in denom and denom.get(col) != counts[col]:
                errors.append(f"V_DENOMINATOR_COUNT_MISMATCH:{col}:{denom.get(col)}!={counts[col]}")
        pass_numerator = counts["passed"]
        failed_count = counts["failed"]
        expected_ids = doc.get("required_ids")
        got_ids = [str(r.get("id")) for r in results if isinstance(r, dict)]
        if not isinstance(expected_ids, list) or not expected_ids:
            errors.append("V_REQUIRED_IDS_MISSING")
        else:
            want_ids = [str(x) for x in expected_ids]
            if any(not x.strip() for x in want_ids) or len(set(want_ids)) != len(want_ids):
                errors.append("V_REQUIRED_IDS_DUPLICATE_OR_EMPTY")
            if len(set(got_ids)) != len(got_ids):
                errors.append("V_DUPLICATE_RESULT_ID")
            if (len(want_ids) != len(got_ids)
                    or len(set(want_ids)) != len(set(got_ids))
                    or sorted(got_ids) != sorted(want_ids)):
                errors.append("V_DENOMINATOR_ITEM_SET_MISMATCH")
        cv_ids = {str(r.get("id")) for r in results if isinstance(r, dict)
                  and str(r.get("outcome") or "").upper() in ("CV", "COULD_NOT_VERIFY", "UNVERIFIED", "NOT_RUN", "TIMEOUT")}
    else:
        errors.append("V_RESULTS_REQUIRED_FOR_PASS")
        if denom.get("required") != sum(int(denom.get(k) or 0) for k in CV_COLUMNS if k != "required"):
            errors.append("V_DENOMINATOR_TOTAL_MISMATCH")
        pass_numerator = int(denom.get("passed") or 0)
        failed_count = int(denom.get("failed") or 0)
        cv_ids = set(str(x) for x in (doc.get("cv_ids") or []))
    if failed_count > 0:
        errors.append("V_REQUIRED_FAILURES_PRESENT")
        if doc.get("technical_pass") is True:
            errors.append("V_TECHNICAL_PASS_CONTRADICTS_FAILED_RESULTS")
    core_ids = set(str(x) for x in (doc.get("core_ids") or []))
    if not core_ids:
        errors.append("V_CORE_IDS_REQUIRED")
    elif all_result_ids and not core_ids.issubset(all_result_ids):
        errors.append("V_CORE_IDS_UNKNOWN_RESULTS")
    if core_ids & na_ids:
        errors.append("V_CORE_ITEM_MARKED_NOT_APPLICABLE")
    if core_ids & cv_ids:
        errors.append("V_CORE_COULD_NOT_VERIFY_HOLD")
    if cv_ids:
        non_core_refs = doc.get("non_core_cv_residual_refs") or {}
        for cid in sorted(cv_ids - core_ids):
            if not isinstance(non_core_refs, dict) or not non_core_refs.get(cid):
                errors.append(f"V_NON_CORE_CV_RESIDUAL_REF_MISSING:{cid}")
    if denom.get("could_not_verify_in_pass_numerator") is True:
        errors.append("V_CV_IN_PASS_NUMERATOR")
    if denom.get("denominator_shrunk") is True or doc.get("denominator_shrunk") is True:
        errors.append("V_DENOMINATOR_SHRUNK")
    if denom.get("removed_items"):
        errors.append("V_DENOMINATOR_REMOVED_ITEMS")
    # Raw recompute & subject binding.
    verifier = doc.get("verifier")
    if not isinstance(verifier, dict):
        errors.append("V_INDEPENDENT_VERIFIER_MISSING")
    else:
        vp = str(verifier.get("principal") or "")
        if not vp or vp in authors or verifier.get("is_author") is True or verifier.get("is_main") is True:
            errors.append("V_MAKER_CHECKER_NOT_SEPARATED")
        if verifier.get("recomputed_from_raw") is not True:
            errors.append("V_VERIFIER_DID_NOT_RECOMPUTE_RAW")
        if verifier.get("signed") is not True or _blank(verifier.get("key_id")) or _blank(verifier.get("nonce")):
            errors.append("V_VERIFIER_SIGNATURE_BINDING_MISSING")
        sigs = verifier.get("signatures")
        verified, sig_errs = verify_gate_verifier_signatures(
            "V", doc, sigs)
        errors.extend(sig_errs)
        grade = str(doc.get("grade") or "S")
        if grade == "S":
            if verifier.get("fresh_read_only") is not True:
                errors.append("V_S_VERIFIER_NOT_FRESH_READ_ONLY")
            if (len({v["principal"] for v in verified}) < 2
                    or len({v["key_id"] for v in verified}) < 2
                    or len({v["key_fingerprint"] for v in verified}) < 2):
                errors.append("V_S_REQUIRES_DOUBLE_INDEPENDENT_SIGNOFF")
    if not doc.get("subject_digest") or not doc.get("verified_subject_digest"):
        errors.append("V_SUBJECT_DIGEST_REQUIRED")
    if doc.get("subject_digest") != doc.get("verified_subject_digest"):
        errors.append("V_SUBJECT_DIGEST_MISMATCH_OR_OLD_VERDICT")
    if doc.get("used_old_verdict") is True:
        errors.append("V_OLD_VERDICT_REUSED")
    # Re-review scope / terminal completeness.
    rr = doc.get("re_review")
    if not isinstance(rr, dict):
        errors.append("V_RE_REVIEW_MISSING")
    else:
        if rr.get("dynamic_caller_unknown") is True or rr.get("shared_oracle_or_policy_or_trust") is True \
                or rr.get("too_wide") is True:
            if rr.get("scope") != "FULL":
                errors.append("V_DYNAMIC_OR_SHARED_IMPACT_MUST_BE_FULL")
        if rr.get("scope") == "AFFECTED":
            if rr.get("closure_computed_by") != "protected_verifier" or _blank(rr.get("fixed_sentinel")):
                errors.append("V_AFFECTED_CLOSURE_NOT_PROTECTED_OR_NO_SENTINEL")
    if doc.get("terminal_acceptance") is True:
        if rr.get("scope") != "FULL" or rr.get("full_suite_executed") is not True:
            errors.append("V_TERMINAL_ACCEPTANCE_MUST_RUN_FULL_SUITE")
    # Review attempts vs delivery rounds must be separate; renaming cannot reset.
    if not isinstance(doc.get("review_attempts"), int) or not isinstance(doc.get("delivery_rounds"), int):
        errors.append("V_LOOP_ACCOUNTING_MISSING")
    if doc.get("renamed_ledger_reset") is True or doc.get("review_attempts_reset_delivery_round") is True:
        errors.append("V_LOOP_ACCOUNTING_RENAMED_RESET")
    # technical_pass != owner_acceptance; no accepted=not errors.
    tech = doc.get("technical_pass")
    owner = str(doc.get("owner_acceptance") or "PENDING").upper()
    owner_verified = False
    if not isinstance(tech, bool):
        errors.append("V_TECHNICAL_PASS_MISSING")
    if owner not in ("PENDING", "ACCEPTED", "REJECTED"):
        errors.append("V_OWNER_ACCEPTANCE_INVALID")
    if owner in ("ACCEPTED", "REJECTED"):
        from .consequence_card import verify_consequence_card, verify_owner_decision_receipt
        if not doc.get("consequence_card_digest"):
            errors.append("V_CONSEQUENCE_CARD_DIGEST_REQUIRED")
        card = doc.get("consequence_card")
        if not isinstance(card, dict):
            errors.append("V_CONSEQUENCE_CARD_REQUIRED")
        else:
            ccheck = verify_consequence_card(card)
            if (not ccheck["ok"]
                    or card.get("card_digest") != doc.get("consequence_card_digest")):
                errors.append("V_CONSEQUENCE_CARD_INVALID_OR_DIGEST_MISMATCH")
        # R9-02 / R10-02: Owner key/identity comes only from the external
        # owner trust store; validate kind, duplicate key ids, and bind the
        # receipt's claimed key_id + owner principal to the pinned row.
        odr = doc.get("owner_decision_receipt")
        odr_check = {"ok": False, "errors": ["OWNER_DECISION_NO_PINNED_TRUST_KEY_FAIL_CLOSED"]}
        try:
            rows = load_owner_trust_store()
        except Exception:
            rows = []
        for row in rows:
            pem = row.get("public_key_pem")
            if not isinstance(pem, str):
                continue
            if not isinstance(odr, dict):
                break
            if str(row.get("key_id") or "") != str(odr.get("signature_key_id") or ""):
                continue
            if str(row.get("principal") or "") != str(odr.get("owner_ref") or ""):
                errors.append("V_OWNER_DECISION_PRINCIPAL_KEY_MISMATCH")
                continue
            cand = verify_owner_decision_receipt(
                odr, owner_public_key_pem=pem,
                expected_subject_digest=doc.get("subject_digest"),
                expected_consequence_card_digest=doc.get("consequence_card_digest"),
                expected_decision=("ACCEPT" if owner == "ACCEPTED" else "REJECT"),
                expected_scope="PRIVATE_DELIVERABLE")
            if cand["ok"]:
                odr_check = cand
                break
        if not odr_check["ok"]:
            errors.append("V_OWNER_ACCEPTANCE_UNVERIFIED")
            errors.extend("V_OWNER_ACCEPTANCE:" + e for e in odr_check["errors"])
            owner = "PENDING"
        else:
            owner_verified = True
    if doc.get("accepted_equals_not_errors") is True or doc.get("errors_empty_implies_accepted") is True:
        errors.append("V_ACCEPTED_EQUALS_NOT_ERRORS_FORBIDDEN")
    if doc.get("private_deliverable_accepted") is True and (tech is not True or owner != "ACCEPTED"):
        errors.append("V_PRIVATE_ACCEPTED_WITHOUT_TECHNICAL_PASS_AND_OWNER_ACCEPT")
    # Residual preflight validity.
    rp = doc.get("residual_preflight")
    if not isinstance(rp, dict):
        errors.append("V_RESIDUAL_PREFLIGHT_MISSING")
    else:
        if rp.get("ok") is not True:
            errors.append("V_RESIDUAL_PREFLIGHT_NOT_OK")
        if rp.get("expired"):
            errors.append("V_RESIDUAL_EXPIRED")
        if rp.get("forbidden_items"):
            errors.append("V_RESIDUAL_FORBIDDEN_ITEM_PRESENT")
        if rp.get("open_blockers"):
            errors.append("V_OPEN_BLOCKER_PRESENT")
    if doc.get("public_release") is True:
        errors.append("V_PRIVATE_GATE_CANNOT_SET_PUBLIC_RELEASE")
    extra = {
        "pass_numerator": int(pass_numerator),
        "pass_denominator_required": int(denom.get("required") or 0),
        "private_deliverable_accepted_derived": bool(
            tech is True and failed_count == 0 and not errors
            and owner == "ACCEPTED" and owner_verified
            and doc.get("private_deliverable_accepted") is True),
        "ready_for_owner_acceptance": bool(not errors and tech is True and failed_count == 0
                                           and owner == "PENDING"),
        "owner_acceptance": owner,
        "owner_acceptance_verified": owner_verified,
    }
    return _receipt("V", errors, binding=binding, extra=extra)


__all__ = [
    "ALLOWED_ALIGNMENTS", "CV_COLUMNS", "REQUIRED_NEGATIVE_MUTANTS",
    "gate_a_ambp", "gate_i_implementation", "gate_r_research",
    "gate_v_acceptance", "load_gate_bindings", "verify_gate_policy_bindings",
    "load_owner_trust_store",
]
