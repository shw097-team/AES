#!/usr/bin/env python3
"""Executable fail-closed release gate (SRC04:T22 / SRC05:G8).

T22's frozen rule is "an unresolved finding must not be masked by a newer
PASS".  A JSON board that merely says so is not a gate.  This tool turns the
rule into an exit code:

  * every applicable gate must carry an independent adjudication of exactly
    ``PASS`` -- for exactly this subject -- by a principal on the admitted
    allowlist, signed recently enough;
  * an unresolved (non-FIXED) finding refuses the release even when every gate
    reads PASS;
  * a JQ conjunction that is not PASS refuses the release;
  * a promotion readiness that is not GO refuses the release;
  * empty input, missing signatures, self-signing, stale or mismatched
    subjects, skipped/cancelled/renamed verdicts all refuse.

Exit 0 = ADMIT, 1 = REFUSE, 2 = error.  REFUSE is the default.

Ordering (2026-12-10, CR-QUALIFICATION-PHASE-CONTRACT): the promotion input
is *phased*, because the required check cannot exist before a gate admits and
the gate cannot require a check it is used to create.  A ``PREFLIGHT``
record proves the structural prerequisites only (ruleset, ancestry, frozen
scope, artifacts, freshness) and may never claim a check success; it makes
this verdict ``PRE_CHECK``, which is the only phase a check run may be built
from.  A ``GO`` record is the post-check promotion readiness and makes the
verdict ``FINAL``.  The two phases are never interchangeable.

  python release_gate.py --gates GATES.json --subject <sha1> \
         --adjudication SIGNOFF.json --findings FINDINGS.json --jq JQ.json \
         --promotion PROMOTION.json --policy RELEASE-POLICY.json \
         [--evidence-root R] [--out RELEASE-GATE.json]

``--policy`` is required: the admitted principals, the exact required gate
set, the maker identity and the freshness bound come from trusted
configuration, never from caller flags.

Every evidence ref is opened and hashed.  A ref must carry ``sha256``; a
relative ref needs ``--evidence-root`` (an omitted root is an unverified
claim, not "no opinion").  Absolute ``abs`` refs are verified as they are.
"""
import argparse
import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

SHA1 = re.compile(r"^[0-9a-f]{40}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
ONLY_PASS = "PASS"
CLOSED_FINDING = "FIXED"


def _load(path):
    if not path:
        return None
    p = Path(path)
    if not p.is_file():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def _parse_time(value):
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _canonical_digest(obj):
    return hashlib.sha256(json.dumps(
        obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")).hexdigest()


def evaluate(*, gates_doc, subject, signoff, findings_doc, jq_doc, promotion_doc,
             trusted_principals=None, maker="maker-pa-ases", max_age_hours=72.0,
             now=None, evidence_root=None, policy=None, phase_contract=None,
             dist_digest=None):
    """Return the release verdict.  Every branch defaults to REFUSE."""
    reasons = []
    per_gate = []

    def refuse(code, detail):
        reasons.append({"code": code, "detail": detail})

    now = now or datetime.now(timezone.utc)
    principals = {p for p in (trusted_principals or []) if isinstance(p, str) and p.strip()}
    required_gate_ids = None
    policy_digest = None
    if policy is None:
        # The formal entry never accepts its allowlist, clock or required set
        # from the caller (r2 §5.7.2 step 4).  A missing trusted policy is a
        # refusal, not an implicit default.
        refuse("POLICY_MISSING", "trusted release policy was not supplied")
        principals = set()
    elif not isinstance(policy, dict) or policy.get("kind") != "PAASES_RELEASE_POLICY":
        refuse("POLICY_MALFORMED", "release policy kind/schema is not admitted")
        principals = set()
    else:
        policy_digest = hashlib.sha256(json.dumps(
            policy, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")).hexdigest()
        admitted = {p for p in (policy.get("trusted_principals") or [])
                    if isinstance(p, str) and p.strip()}
        if not admitted:
            refuse("NO_TRUSTED_PRINCIPAL",
                   "trusted policy does not admit any independent principal")
        principals = admitted
        maker = policy.get("maker") or maker
        policy_age = policy.get("max_age_hours")
        if isinstance(policy_age, (int, float)) and 0 < policy_age <= 168:
            max_age_hours = float(policy_age)
        else:
            refuse("POLICY_MAX_AGE_INVALID", "policy max_age_hours must be 0<x<=168")
        req = policy.get("required_gates")
        if not isinstance(req, list) or not req or not all(
                isinstance(x, str) and x.strip() for x in req):
            refuse("POLICY_REQUIRED_GATES_MISSING",
                   "policy must freeze the exact required gate ids")
        else:
            required_gate_ids = set(req)
    if not isinstance(subject, str) or not SHA1.match(subject):
        refuse("SUBJECT_MALFORMED", "candidate subject is not a 40-hex commit")

    # When the trusted policy freezes the exact 291-case set, the only lawful
    # source of that digest is an approved phase contract.  A hand-set digest
    # without the contract is refused (CR-QUALIFICATION-PHASE-CONTRACT).
    frozen_set = (policy or {}).get("full_prequal_case_set_sha256") \
        if isinstance(policy, dict) else None
    if frozen_set is not None:
        contract = phase_contract if isinstance(phase_contract, dict) else None
        if contract is None:
            refuse("PHASE_CONTRACT_MISSING",
                   "policy freezes the case set but no contract was supplied")
        elif contract.get("kind") != "QUALIFICATION_PHASE_CONTRACT":
            refuse("PHASE_CONTRACT_MALFORMED", "unexpected contract kind")
        else:
            if contract.get("approved") is not True or contract.get("verdict") != "APPROVED":
                refuse("PHASE_CONTRACT_NOT_APPROVED",
                       "the 65/226 partition has no approval record")
            union = contract.get("union") or {}
            if union.get("case_set_sha256") != frozen_set:
                refuse("PHASE_CONTRACT_DIGEST_MISMATCH",
                       "policy digest is not the approved union digest")
            if union.get("count") != (policy or {}).get("full_prequal_cases"):
                refuse("PHASE_CONTRACT_COUNT_MISMATCH",
                       f"union={union.get('count')!r} policy="
                       f"{(policy or {}).get('full_prequal_cases')!r}")

    gates = []
    if isinstance(gates_doc, dict):
        raw_gates = gates_doc.get("gates") or []
        if isinstance(raw_gates, dict):
            # The shipped template uses {gate_id: {...}}; never let a mapping
            # silently skip every gate.
            gates = [{"gate": gid, **(row if isinstance(row, dict) else {})}
                     for gid, row in raw_gates.items()]
        elif isinstance(raw_gates, list):
            gates = raw_gates
    if not gates:
        refuse("GATES_EMPTY", "no applicable gate list; an empty board may never admit a release")
    if required_gate_ids is not None and gates:
        got = {g.get("gate") for g in gates if isinstance(g, dict)}
        missing = sorted(required_gate_ids - got)
        extra = sorted(x for x in (got - required_gate_ids) if isinstance(x, str))
        if missing:
            refuse("REQUIRED_GATES_MISSING", ", ".join(missing))
        if extra:
            refuse("GATE_SET_EXTRA", ", ".join(extra))

    entries = {}
    if isinstance(signoff, dict):
        raw = signoff.get("gates") or signoff.get("entries") or {}
        if isinstance(raw, dict):
            for key, item in raw.items():
                if isinstance(item, dict) and item.get("gate") not in (None, key):
                    refuse("ADJUDICATION_KEY_MISMATCH", key)
                    continue
                entries[key] = item
        elif isinstance(raw, list):
            for item in raw:
                if isinstance(item, dict) and isinstance(item.get("gate"), str):
                    if item["gate"] in entries:
                        refuse("DUPLICATE_ADJUDICATION", item["gate"])
                        continue
                    entries[item["gate"]] = item
    if gates and not entries:
        refuse("NO_ADJUDICATION", "no independent adjudication record for any gate")

    max_age = timedelta(hours=float(max_age_hours))
    for gate in gates:
        if not isinstance(gate, dict):
            continue
        gid = gate.get("gate")
        if not isinstance(gid, str) or not gid:
            refuse("GATE_UNNAMED", "gate entry without an id")
            continue
        row = {"gate": gid, "verdict": "HOLD", "problems": []}
        if gate.get("evidence_complete") is False:
            row["problems"].append("EVIDENCE_INCOMPLETE")
            refuse("GATE_EVIDENCE_INCOMPLETE",
                   f"{gid} board record still marks its evidence incomplete")
        entry = entries.get(gid)
        if not isinstance(entry, dict):
            row["problems"].append("NO_ADJUDICATION")
            refuse("GATE_NOT_ADJUDICATED", gid)
            per_gate.append(row)
            continue

        verdict = entry.get("verdict")
        row["verdict"] = verdict if isinstance(verdict, str) else "HOLD"
        if verdict != ONLY_PASS:
            row["problems"].append(f"VERDICT_{verdict!r}_NOT_PASS")
            refuse("GATE_NOT_PASS", f"{gid} verdict={verdict!r}")

        signer = entry.get("signer")
        row["signer"] = signer if isinstance(signer, str) else None
        if not isinstance(signer, str) or not signer.strip():
            row["problems"].append("NO_SIGNER")
            refuse("GATE_UNSIGNED", gid)
        else:
            if signer == maker:
                row["problems"].append("SELF_SIGNED")
                refuse("GATE_SELF_SIGNED", f"{gid} signed by the maker")
            if signer not in principals:
                row["problems"].append("UNTRUSTED_SIGNER")
                refuse("GATE_UNTRUSTED_SIGNER", f"{gid} signer {signer!r} not admitted")

        entry_subject = entry.get("subject")
        if entry_subject != subject:
            row["problems"].append("SUBJECT_MISMATCH")
            refuse("GATE_SUBJECT_MISMATCH", f"{gid} subject={entry_subject!r}")

        signed_at = _parse_time(entry.get("signed_at"))
        if signed_at is None:
            row["problems"].append("NO_TIMESTAMP")
            refuse("GATE_UNDATED", gid)
        else:
            age = now - signed_at
            if age > max_age:
                row["problems"].append("STALE")
                refuse("GATE_STALE", f"{gid} signed {age.total_seconds() / 3600:.1f}h ago")
            if age < timedelta(minutes=-5):
                row["problems"].append("FUTURE_TIMESTAMP")
                refuse("GATE_FUTURE_TIMESTAMP", gid)

        refs = entry.get("evidence")
        if not isinstance(refs, list) or not refs:
            row["problems"].append("NO_EVIDENCE")
            refuse("GATE_NO_EVIDENCE", gid)
        else:
            # Evidence is verified on every path.  A ref whose bytes were
            # never checked is not evidence: an omitted --evidence-root or a
            # ref without a digest used to be "no opinion", which let a
            # signed sheet point anywhere (or nowhere) and still admit.
            root = Path(evidence_root).resolve() if evidence_root is not None else None
            for ref in refs:
                if not isinstance(ref, (str, dict)):
                    row["problems"].append("EVIDENCE_MALFORMED")
                    refuse("GATE_EVIDENCE_MALFORMED", gid)
                    continue
                if isinstance(ref, str):
                    rel, digest, absolute = ref, None, False
                else:
                    rel, digest = ref.get("ref"), ref.get("sha256")
                    absolute = bool(ref.get("abs"))
                    if absolute:
                        rel = ref.get("abs")
                if not isinstance(rel, str) or not rel:
                    row["problems"].append("EVIDENCE_MALFORMED")
                    refuse("GATE_EVIDENCE_MALFORMED", gid)
                    continue
                if digest is None:
                    row["problems"].append("EVIDENCE_UNDIGESTED")
                    refuse("GATE_EVIDENCE_UNDIGESTED", f"{gid} {rel}")
                    continue
                if not isinstance(digest, str) or not SHA256.match(digest):
                    row["problems"].append("EVIDENCE_DIGEST_MALFORMED")
                    refuse("GATE_EVIDENCE_DIGEST_MALFORMED", f"{gid} {rel}")
                    continue
                if absolute:
                    path = Path(rel)
                else:
                    if root is None:
                        row["problems"].append("EVIDENCE_UNVERIFIED")
                        refuse("GATE_EVIDENCE_UNVERIFIED",
                               f"{gid} {rel}: relative evidence needs --evidence-root")
                        continue
                    path = (root / rel).resolve()
                    try:
                        path.relative_to(root)
                    except ValueError:
                        row["problems"].append("EVIDENCE_ESCAPES_ROOT")
                        refuse("GATE_EVIDENCE_ESCAPES_ROOT", f"{gid} {rel}")
                        continue
                if not path.is_file():
                    row["problems"].append("EVIDENCE_MISSING")
                    refuse("GATE_EVIDENCE_MISSING", f"{gid} {rel}")
                    continue
                if _sha256_file(path) != digest:
                    row["problems"].append("EVIDENCE_DIGEST_MISMATCH")
                    refuse("GATE_EVIDENCE_DIGEST_MISMATCH", f"{gid} {rel}")
        per_gate.append(row)

    # Unresolved findings block regardless of how many gates read PASS.
    open_ids = set()
    if isinstance(findings_doc, dict):
        if not (isinstance(findings_doc.get("rows"), list)
                or isinstance(findings_doc.get("open"), list)) \
                and findings_doc.get("complete") is not True:
            refuse("FINDINGS_SCHEMA_UNSUPPORTED",
                   "register has neither a rows list nor an open list")
        for index, row in enumerate(findings_doc.get("rows") or []):
            if not isinstance(row, dict):
                # A register row that is not an object is not a FIXED finding.
                refuse("FINDINGS_ROW_MALFORMED", f"row {index}")
                continue
            status = row.get("status")
            current = row.get("current")
            if isinstance(current, dict) and "status" in current:
                status = current.get("status")
            if status != CLOSED_FINDING:
                # An unresolved finding must block even when its id column is
                # missing or malformed; dropping such a row laundered an OPEN
                # finding into a release.
                fid = row.get("id")
                open_ids.add(fid if isinstance(fid, str) and fid.strip()
                             else f"<unnamed-finding-row-{index}>")
        for item in findings_doc.get("open") or []:
            if isinstance(item, str):
                open_ids.add(item)
    else:
        refuse("FINDINGS_MISSING", "no findings register supplied")
    for fid in sorted(open_ids):
        refuse("OPEN_FINDING", f"{fid} is not FIXED and cannot be masked by a newer PASS")

    jq_ok = isinstance(jq_doc, dict) and jq_doc.get("conjunction") == "PASS"
    if not jq_ok:
        got = jq_doc.get("conjunction") if isinstance(jq_doc, dict) else None
        refuse("JQ_NOT_PASS", f"five-dimension conjunction={got!r}")

    gate_phase = None
    promo = promotion_doc if isinstance(promotion_doc, dict) else {}
    promo_verdict = promo.get("verdict")
    promo_phase = promo.get("phase")
    if promo_verdict == "PREFLIGHT_READY":
        # Pre-check readiness: structural proof only.  It must never borrow a
        # check success (the check is what this verdict is used to create).
        gate_phase = "PRE_CHECK"
        if promo_phase != "PREFLIGHT":
            refuse("PROMOTION_PHASE_MISSING",
                   f"PREFLIGHT_READY requires phase=PREFLIGHT, got {promo_phase!r}")
        if promo.get("formal") is not False or promo.get("promotable") is not False:
            refuse("PROMOTION_PREFLIGHT_CLAIMS_FORMAL",
                   "a preflight record may not be formal or promotable")
        if promo.get("candidate_sha") != subject:
            refuse("PROMOTION_PREFLIGHT_SUBJECT",
                   f"preflight candidate={promo.get('candidate_sha')!r}")
        if policy_digest is not None and promo.get("policy_sha256") != policy_digest:
            refuse("PROMOTION_PREFLIGHT_POLICY",
                   "preflight record is not bound to this trusted policy")
        if isinstance(policy, dict) and policy.get("full_prequal_scope") is not None \
                and promo.get("approved_scope") != policy.get("full_prequal_scope"):
            refuse("PROMOTION_PREFLIGHT_SCOPE",
                   f"preflight scope={promo.get('approved_scope')!r}")
        claimed = promo.get("required_check") or {}
        if claimed.get("conclusion") == "success" or claimed.get("enforced") is True:
            refuse("PROMOTION_PREFLIGHT_CLAIMS_CHECK",
                   "a pre-check gate may not be built from a claimed check success")
    elif promo_verdict == "GO":
        gate_phase = "FINAL"
        if promo_phase not in (None, "FINAL"):
            refuse("PROMOTION_PHASE_MISMATCH",
                   f"GO readiness cannot carry phase={promo_phase!r}")
        if promo.get("candidate_sha") != subject:
            refuse("PROMOTION_SUBJECT", f"promotion candidate={promo.get('candidate_sha')!r}")
        if promo.get("formal") is not True or promo.get("promotable") is not True:
            refuse("PROMOTION_NOT_FORMAL", "a non-formal planning record is not a GO")
        if policy_digest is not None and promo.get("policy_sha256") != policy_digest:
            refuse("PROMOTION_POLICY",
                   "GO readiness is not bound to this trusted policy")
        if isinstance(policy, dict) and policy.get("full_prequal_scope") \
                and promo.get("scope") != policy.get("full_prequal_scope"):
            refuse("PROMOTION_SCOPE", f"GO scope={promo.get('scope')!r}")
        if promo.get("run_id") is None or promo.get("attempt") is None:
            refuse("PROMOTION_RUN_MISSING", "GO readiness lacks run/attempt")
    else:
        refuse("PROMOTION_NOT_GO", f"promotion readiness verdict={promo_verdict!r}")

    if dist_digest is not None:
        if not isinstance(dist_digest, str) or not SHA256.match(dist_digest):
            refuse("DIST_DIGEST_MALFORMED", "dist digest is not a 64-hex sha256")
            dist_digest = None
    admitted = not reasons
    # The consumer (``pa_ases.deliver``) must be able to tell a scoped admission
    # from a full one.  Until R38 the class was whatever the caller typed, so a
    # thin FINAL gate could mint a ``formal: true`` full install.  The class is
    # now derived here from the trusted policy and travels with the verdict.
    full_scope = policy.get("full_prequal_scope") if isinstance(policy, dict) else None
    pinned_cases = policy.get("full_prequal_cases") if isinstance(policy, dict) else None
    pinned_set = policy.get("full_prequal_case_set_sha256") \
        if isinstance(policy, dict) else None
    promo_scope = promo.get("scope") if isinstance(promo, dict) else None
    approved_scope = promo.get("approved_scope") if isinstance(promo, dict) else None
    scope_value = promo_scope or approved_scope
    release_class = None
    full_prequal = None
    if gate_phase == "FINAL" and admitted:
        if (isinstance(full_scope, str) and full_scope.strip()
                and promo_scope == full_scope
                and pinned_cases == 291
                and isinstance(pinned_set, str) and SHA256.match(pinned_set)):
            release_class = "full"
            full_prequal = {"cases": pinned_cases, "case_set_sha256": pinned_set}
        elif isinstance(scope_value, str) and scope_value.strip():
            release_class = "scoped"
    result = {
        "schema_version": 1,
        "kind": "RELEASE_GATE_VERDICT",
        "evaluated_at": now.isoformat(),
        "subject": subject,
        "phase": gate_phase,
        "scope": scope_value,
        "release_class": release_class,
        "full_prequal": full_prequal,
        "dist_digest": dist_digest,
        "policy_sha256": policy_digest,
        "trusted_principals": sorted(principals),
        "maker": maker,
        "max_age_hours": max_age_hours,
        "gates_evaluated": len(per_gate),
        "gates_not_pass": [r["gate"] for r in per_gate if r["verdict"] != ONLY_PASS
                           or r["problems"]],
        "open_findings": sorted(open_ids),
        "jq_conjunction": jq_doc.get("conjunction") if isinstance(jq_doc, dict) else None,
        "promotion_verdict": promo_verdict,
        "promotion_phase": promo_phase,
        "reasons": reasons,
        "releasable": admitted,
        "verdict": "ADMIT" if admitted else "REFUSE",
        "rule": "fail-closed: no unresolved finding, unsigned, stale, self-signed or "
                "subject-mismatched adjudication may be masked by a newer PASS",
        "per_gate": per_gate,
    }
    # A verdict that can be edited by hand is not a verdict.  The seal covers
    # every substantive field; the consumer recomputes it before trusting any.
    result["gate_digest"] = _canonical_digest(result)
    return result


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--gates", required=True)
    ap.add_argument("--subject", required=True)
    ap.add_argument("--adjudication", default="")
    ap.add_argument("--findings", default="")
    ap.add_argument("--jq", default="")
    ap.add_argument("--promotion", default="")
    ap.add_argument("--policy", default="")
    ap.add_argument("--phase-contract", default="")
    ap.add_argument("--evidence-root", default="")
    ap.add_argument("--dist-digest", default="")
    ap.add_argument("--out", default="RELEASE-GATE.json")
    args = ap.parse_args(argv)

    now = datetime.now(timezone.utc)
    result = evaluate(
        gates_doc=_load(args.gates),
        subject=args.subject,
        signoff=_load(args.adjudication),
        findings_doc=_load(args.findings),
        jq_doc=_load(args.jq),
        promotion_doc=_load(args.promotion),
        now=now,
        evidence_root=args.evidence_root or None,
        policy=_load(args.policy),
        phase_contract=_load(args.phase_contract),
        dist_digest=args.dist_digest or None,
    )
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    print(result["verdict"], len(result["reasons"]), "reasons")
    return 0 if result["verdict"] == "ADMIT" else 1


if __name__ == "__main__":
    raise SystemExit(main())
