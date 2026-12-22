"""DOP — purpose-driven governance routing (AMBP r9, REQ-AES-049)."""

from __future__ import annotations

PURPOSE_PERSONAL = "PERSONAL_PRIVATE_COMMUNITY"
NONBLOCKING_DEFAULT = (
    "OWNER_WORK_LICENSE_SELECTION",
    "EXTERNAL_INDEPENDENT_EVALUATION",
    "J5_HOST_SIGNATURE",
)
ADVISORY_ITEMS = set(NONBLOCKING_DEFAULT)


def governance_route(item: dict) -> dict:
    """Route a governance item by purpose/impact, not by blanket HOLD.

    Non-blocking owner-decided items become ADVISORY and never block unrelated
    work.  Real safety/authorization effects still block the affected scope.
    """
    if not isinstance(item, dict):
        return {"ok": False, "error": "ITEM_NOT_OBJECT"}
    kind = str(item.get("kind") or "").strip()
    purpose = str(item.get("purpose") or PURPOSE_PERSONAL)
    affected = item.get("affected_scope") or []
    if kind in ADVISORY_ITEMS and purpose == PURPOSE_PERSONAL:
        return {"disposition": "ADVISORY_NONBLOCKING", "blocks": [], "kind": kind,
                "reason": "owner-decided optional qualification; status preserved, no repeated ask"}
    if kind in ("SAFETY", "SECRET", "UNAPPROVED_PUBLIC_RELEASE", "IRREVERSIBLE_EFFECT",
                "UNAUTHORIZED_SCOPE", "THIRD_PARTY_LICENSE_RISK"):
        return {"disposition": "BLOCK_AFFECTED_SCOPE", "blocks": list(affected), "kind": kind,
                "reason": "real safety/authorization boundary remains enforced"}
    if kind in ("MISSING_REQUIRED_TOOL", "CI_FAILURE", "REAL_TEST_FAILURE"):
        return {"disposition": "REPAIR_INTERNAL", "blocks": list(affected), "kind": kind,
                "reason": "internally repairable; affected consumers only; other work continues"}
    if kind in ("MISSING_SIGNATURE", "HOST_CAPABILITY_ABSENT"):
        return {"disposition": "DEGRADE_SCOPED_LIMITED", "blocks": list(affected), "kind": kind,
                "reason": "preserve honest false; portable/limited path where allowed"}
    if kind in ("QUALIFICATION_PENDING",):
        return {"disposition": "NONBLOCKING_WITH_FACT_RETAINED", "blocks": [], "kind": kind,
                "reason": "formal qualification is not a local-use precondition"}
    return {"disposition": "OWNER_DECISION_IF_SCOPE_CHANGES", "blocks": list(affected), "kind": kind,
            "reason": "scope change requires explicit owner authorization"}


def owner_decisions(items: list[dict]) -> list[dict]:
    """Return only genuinely scope-changing items needing an Owner decision.

    Advisory/non-blocking owner-decided items are dropped here so callers do
    not repeatedly ask the Owner about already-decided optional matters.
    """
    out: list[dict] = []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        route = governance_route(item)
        if route.get("disposition") == "OWNER_DECISION_IF_SCOPE_CHANGES":
            out.append({"kind": item.get("kind"), "reason": route.get("reason"),
                        "affected_scope": route.get("blocks", [])})
    return out
