"""OIRP: Owner Intent Reconstruction & Preservation (REQ-AES-039 / AC-61).

The module is deliberately fail-closed on the two things a compiler must never
invent: the authority role of a turn and a closure chain from source evidence
to an executable acceptance case.  Discovery is allowed to preview an
incomplete graph; admission is not.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from .util import (PaAsesError, atomic_write_text, canonical_json, read_json,
                   sha256_bytes, write_json)

ROLES = ("explicit", "inferred", "missing", "conflict", "rejected", "delegation")

AI_TOKENS = {
    "ai", "assistant", "suggestion", "suggestions", "suggested",
    "llm", "model", "bot",
}

ADMISSION_THRESHOLDS = {
    "strict_role": True,
    "nonempty_sources": True,
    "nonempty_atoms": True,
    "nonempty_bodies": True,
    "nonempty_requirements": True,
    "nonempty_cases": True,
    "reverse_closure": True,
    "no_missing_role_atoms": True,
}

PREVIEW_THRESHOLDS = {
    "strict_role": True,
    "reverse_closure": False,
    "may_report_partial": True,
}


def _tokens(value) -> set[str]:
    if not isinstance(value, str):
        return set()
    return set(re.findall(r"[a-z0-9]+", value.lower()))


def _is_ai_identity(turn: dict) -> str | None:
    """Return the offending field name when speaker/origin is an AI identity."""
    for key in ("speaker", "origin"):
        if _tokens(turn.get(key)) & AI_TOKENS:
            return key
    return None


def strict_role(turn: dict) -> str:
    """Project one turn's role without ever defaulting to ``explicit``.

    Missing, empty and unknown roles are named refusals.  An AI/assistant
    suggestion can never be projected as an Owner ``explicit`` turn.
    """
    if not isinstance(turn, dict):
        raise PaAsesError("SCHEMA_UNSUPPORTED", "來源回合必須是物件")
    turn_id = turn.get("id", "<unknown>")
    if "role" not in turn or turn.get("role") is None:
        raise PaAsesError(
            "ROLE_MISSING",
            f"回合 {turn_id} 缺少 role；不得默認 explicit",
        )
    role = turn.get("role")
    if not isinstance(role, str):
        raise PaAsesError("ROLE_INVALID", f"回合 {turn_id} 的 role 必須是文字")
    if not role.strip():
        raise PaAsesError("ROLE_EMPTY", f"回合 {turn_id} 的 role 為空")
    if role != role.strip() or role not in ROLES:
        raise PaAsesError(
            "ROLE_INVALID",
            f"回合 {turn_id} 的 role 不合法：{role!r}",
        )
    bad_field = _is_ai_identity(turn)
    if role == "explicit" and bad_field:
        raise PaAsesError(
            "AI_ESCALATION_FORBIDDEN",
            f"回合 {turn_id} 的 {bad_field} 為 AI/assistant/suggestion，"
            "不得升格為 explicit",
        )
    return role


# A descriptive alias used by callers that speak about role projection.
project_role = strict_role


def _id_list(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return []
        if text.startswith("["):
            try:
                value = json.loads(text)
            except Exception as exc:  # noqa: BLE001
                raise PaAsesError("INVALID_REFERENCE", f"ID 清單 JSON 無效：{exc}") from exc
        else:
            return [part.strip() for part in text.split(",") if part.strip()]
    if not isinstance(value, (list, tuple, set)):
        raise PaAsesError("INVALID_REFERENCE", "ID 清單必須是字串或陣列")
    out = []
    for item in value:
        if not isinstance(item, (str, int)) or not str(item).strip():
            raise PaAsesError("INVALID_REFERENCE", "ID 清單含空值")
        out.append(str(item).strip())
    return out


def discover_atoms(sources: dict) -> list[dict]:
    """Build one strict-role intent atom for every source turn."""
    if not isinstance(sources, dict):
        raise PaAsesError("SCHEMA_UNSUPPORTED", "sources 必須是物件")
    turns = sources.get("turns") or []
    if not isinstance(turns, list) or not turns:
        raise PaAsesError("MISSING_MEMBER", "沒有可重建原意的對話來源")
    atoms = []
    seen_atoms = set()
    seen_turns = set()
    seen_conflicts = set()
    for turn in turns:
        if not isinstance(turn, dict):
            raise PaAsesError("SCHEMA_UNSUPPORTED", "來源回合必須是物件")
        turn_id = turn.get("id")
        if not isinstance(turn_id, str) or not turn_id.strip():
            raise PaAsesError("INVALID_REFERENCE", "每個來源回合需有 id")
        if turn_id in seen_turns:
            raise PaAsesError("DUPLICATE_TURN_ID", f"來源回合 id 重複：{turn_id}")
        seen_turns.add(turn_id)
        role = strict_role(turn)
        if role == "conflict":
            conflict_id = str(turn.get("conflict_id") or turn_id)
            if conflict_id in seen_conflicts:
                raise PaAsesError("SCHEMA_UNSUPPORTED", "衝突識別重複")
            seen_conflicts.add(conflict_id)
        atom_id = str(turn.get("atom_id") or f"ATOM-{turn_id}")
        if atom_id in seen_atoms:
            raise PaAsesError("DUPLICATE_ATOM_ID", f"原意原子 id 重複：{atom_id}")
        seen_atoms.add(atom_id)
        quote = turn.get("text", "")
        if quote is None:
            quote = ""
        claim = turn.get("claim") if turn.get("claim") is not None else quote
        body = turn.get("body") if turn.get("body") is not None else claim
        atom = {
            "schema_version": 1,
            "atom_id": atom_id,
            "id": atom_id,
            "turn_id": turn_id,
            "source_id": str(turn.get("source_id") or turn_id),
            "locator": str(turn.get("locator") or f"turn:{turn_id}"),
            "quote": str(quote),
            "claim": str(claim),
            "owner_role": role,
            "role": role,
            "speaker": turn.get("speaker", "Owner"),
            "origin": turn.get("origin", ""),
            "kind": turn.get("kind", "turn"),
            "strength": turn.get("strength", role),
            "scope": turn.get("scope", "mission"),
            "valid_from": turn.get("valid_from", ""),
            "supersedes": _id_list(turn.get("supersedes")),
            "status": {
                "explicit": "EXPLICIT",
                "delegation": "DELEGATED",
                "inferred": "INFERRED",
                "conflict": "CONFLICTED",
                "rejected": "REJECTED",
                "missing": "MISSING",
            }[role],
            "confidence": turn.get(
                "confidence", 1.0 if role in ("explicit", "delegation") else 0.0
            ),
            "body_id": str(turn.get("body_id") or f"BODY-{turn_id}"),
            "requirement_ids": _id_list(
                turn.get("requirement_ids")
                if turn.get("requirement_ids") is not None
                else (turn.get("requirements") or turn.get("req_ids"))
            ),
            "source_digest": sha256_bytes(str(quote).encode("utf-8")),
            "_body_text": str(body),
        }
        atoms.append(atom)
    return atoms


def _normalize_body(item: dict, atom: dict | None = None) -> dict:
    body_id = str(item.get("id") or item.get("body_id") or "")
    if not body_id:
        raise PaAsesError("INVALID_REFERENCE", "body 缺少 id")
    req_ids = _id_list(
        item.get("requirement_ids")
        if "requirement_ids" in item
        else (item.get("requirements") or item.get("req_ids"))
    )
    return {
        "id": body_id,
        "atom_id": str(item.get("atom_id") or (atom["atom_id"] if atom else "")),
        "text": str(item.get("text") if item.get("text") is not None
                    else (atom["claim"] if atom else "")),
        "requirement_ids": req_ids,
    }


def build_oirp(sources: dict) -> dict:
    """Normalize sources into the source→atom→body→REQ→case graph."""
    if not isinstance(sources, dict):
        raise PaAsesError("SCHEMA_UNSUPPORTED", "sources 必須是物件")
    atoms = discover_atoms(sources)
    source_nodes: list[dict] = []
    seen_sources = set()
    turn_by_id = {}
    for turn in sources.get("turns") or []:
        turn_by_id[str(turn["id"])] = turn
    for atom in atoms:
        sid = atom["source_id"]
        if sid not in seen_sources:
            seen_sources.add(sid)
            turn = turn_by_id.get(atom["turn_id"], {})
            source_nodes.append({
                "id": sid,
                "locator": atom["locator"],
                "digest": sha256_bytes(
                    str(turn.get("text", "")).encode("utf-8")
                ),
            })

    explicit_bodies = sources.get("bodies")
    atom_by_body_id = {}
    for atom in atoms:
        atom_by_body_id.setdefault(atom["body_id"], atom)
    if explicit_bodies is not None:
        if not isinstance(explicit_bodies, list):
            raise PaAsesError("SCHEMA_UNSUPPORTED", "bodies 必須是陣列")
        bodies = []
        seen_body_ids = set()
        for item in explicit_bodies:
            if not isinstance(item, dict):
                raise PaAsesError("SCHEMA_UNSUPPORTED", "body 必須是物件")
            body = _normalize_body(item)
            if body["id"] in seen_body_ids:
                raise PaAsesError("DUPLICATE_BODY_ID", f"body id 重複：{body['id']}")
            seen_body_ids.add(body["id"])
            if not body["atom_id"]:
                atom = atom_by_body_id.get(body["id"])
                if atom is not None:
                    body["atom_id"] = atom["atom_id"]
            if not body["text"]:
                atom = atom_by_body_id.get(body["id"])
                if atom is not None:
                    body["text"] = atom["claim"]
            bodies.append(body)
    else:
        bodies = [
            {
                "id": atom["body_id"],
                "atom_id": atom["atom_id"],
                "text": atom["_body_text"],
                "requirement_ids": list(atom["requirement_ids"]),
            }
            for atom in atoms
        ]

    requirements = []
    seen_req = set()
    for item in sources.get("requirements") or []:
        if not isinstance(item, dict):
            raise PaAsesError("SCHEMA_UNSUPPORTED", "requirement 必須是物件")
        rid = item.get("id")
        if not isinstance(rid, str) or not rid.strip():
            raise PaAsesError("INVALID_REFERENCE", "requirement 需有 id")
        if rid in seen_req:
            raise PaAsesError("DUPLICATE_REQUIREMENT_ID", f"requirement id 重複：{rid}")
        seen_req.add(rid)
        requirements.append({
            "id": rid,
            "text": str(item.get("text") or item.get("expected") or ""),
            "body_ids": _id_list(item.get("body_ids") or item.get("bodies")),
            "atom_ids": _id_list(item.get("atom_ids") or item.get("atoms")),
            "turn_ids": _id_list(item.get("turn_ids") or item.get("turns")),
            "case_ids": _id_list(
                item.get("case_ids")
                if item.get("case_ids") is not None
                else (item.get("acceptance_cases") or item.get("cases"))
            ),
        })

    cases = []
    seen_cases = set()
    for item in sources.get("acceptance_cases") or []:
        if not isinstance(item, dict):
            raise PaAsesError("SCHEMA_UNSUPPORTED", "acceptance_case 必須是物件")
        cid = item.get("id")
        if not isinstance(cid, str) or not cid.strip():
            raise PaAsesError("INVALID_REFERENCE", "acceptance_case 需有 id")
        if cid in seen_cases:
            raise PaAsesError("DUPLICATE_CASE_ID", f"case id 重複：{cid}")
        seen_cases.add(cid)
        cases.append({
            "id": cid,
            "expected": str(item.get("expected") or item.get("text") or ""),
            "requirement_ids": _id_list(
                item.get("requirement_ids")
                if item.get("requirement_ids") is not None
                else (item.get("requirements") or item.get("req_ids"))
            ),
        })

    # Public atoms must not leak the private helper key.
    public_atoms = [
        {k: v for k, v in atom.items() if not k.startswith("_")}
        for atom in atoms
    ]
    doc = {
        "schema_version": 1,
        "kind": "OIRP_GRAPH",
        "mission_id": sources.get("mission_id", "PA-ASES-NATIVE-CONSTRUCTION"),
        "sources": source_nodes,
        "atoms": public_atoms,
        "bodies": bodies,
        "requirements": requirements,
        "cases": cases,
    }
    return doc


def _index_items(items, label: str, problems: list[str]) -> dict[str, dict]:
    if items is None:
        items = []
    if not isinstance(items, list):
        problems.append(f"{label}_LIST_INVALID")
        return {}
    out = {}
    for item in items:
        if not isinstance(item, dict):
            problems.append(f"{label}_ITEM_INVALID")
            continue
        node_id = item.get("id")
        if node_id is None and label == "ATOM":
            node_id = item.get("atom_id")
        if not isinstance(node_id, str) or not node_id.strip():
            problems.append(f"{label}_ID_MISSING")
            continue
        if node_id in out:
            problems.append(f"{label}_DUPLICATE:{node_id}")
            continue
        out[node_id] = item
    return out


def check_closure(doc: dict) -> dict:
    """Verify source→atom→body→REQ→case both forward and in reverse.

    Returning a structured verdict keeps preview/inspection useful; admission
    callers must require ``ok is True`` and reject otherwise.
    """
    problems: list[str] = []
    if not isinstance(doc, dict):
        return {"ok": False, "closed": False, "problems": ["OIRP_GRAPH_INVALID"],
                "counts": {}}
    sources = _index_items(doc.get("sources"), "SOURCE", problems)
    atoms = _index_items(doc.get("atoms"), "ATOM", problems)
    bodies = _index_items(doc.get("bodies"), "BODY", problems)
    reqs = _index_items(doc.get("requirements"), "REQ", problems)
    cases = _index_items(doc.get("cases"), "CASE", problems)

    for label, indexed in (("SOURCE", sources), ("ATOM", atoms), ("BODY", bodies),
                           ("REQ", reqs), ("CASE", cases)):
        if not indexed:
            problems.append(f"{label}_SET_EMPTY")

    atom_by_source: dict[str, list[str]] = {sid: [] for sid in sources}
    atoms_by_body: dict[str, list[str]] = {bid: [] for bid in bodies}
    body_reqs: dict[str, set[str]] = {bid: set() for bid in bodies}
    req_bodies: dict[str, set[str]] = {rid: set() for rid in reqs}
    req_cases: dict[str, set[str]] = {rid: set() for rid in reqs}
    case_reqs: dict[str, set[str]] = {cid: set() for cid in cases}

    for aid, atom in atoms.items():
        sid = atom.get("source_id")
        if not isinstance(sid, str) or not sid.strip():
            problems.append(f"ATOM_SOURCE_MISSING:{aid}")
        elif sid not in sources:
            problems.append(f"ATOM_SOURCE_UNKNOWN:{aid}:{sid}")
        else:
            atom_by_source[sid].append(aid)

        bid = atom.get("body_id")
        if not isinstance(bid, str) or not bid.strip():
            problems.append(f"ATOM_BODY_MISSING:{aid}")
        elif bid not in bodies:
            problems.append(f"ATOM_BODY_UNKNOWN:{aid}:{bid}")
        else:
            atoms_by_body[bid].append(aid)
            body = bodies[bid]
            declared_atom = body.get("atom_id")
            if declared_atom and declared_atom != aid:
                problems.append(f"BODY_ATOM_MISMATCH:{bid}")
            for rid in _id_list(atom.get("requirement_ids")):
                body_reqs[bid].add(rid)
            if not str(atom.get("quote") or atom.get("claim") or "").strip():
                problems.append(f"ATOM_CLAIM_MISSING:{aid}")

    for bid, body in bodies.items():
        declared_atom = body.get("atom_id")
        if not declared_atom:
            problems.append(f"BODY_ATOM_MISSING:{bid}")
        elif declared_atom not in atoms:
            problems.append(f"BODY_ATOM_UNKNOWN:{bid}:{declared_atom}")
        if not atoms_by_body.get(bid) and not declared_atom:
            problems.append(f"BODY_WITHOUT_ATOM:{bid}")
        if not str(body.get("text") or "").strip():
            problems.append(f"BODY_TEXT_MISSING:{bid}")
        for rid in _id_list(body.get("requirement_ids")):
            body_reqs[bid].add(rid)

    for rid, req in reqs.items():
        for bid in _id_list(req.get("body_ids")):
            if bid not in bodies:
                problems.append(f"REQUIREMENT_BODY_UNKNOWN:{rid}:{bid}")
            else:
                body_reqs[bid].add(rid)
                req_bodies[rid].add(bid)
        for aid in _id_list(req.get("atom_ids")):
            if aid not in atoms:
                problems.append(f"REQUIREMENT_ATOM_UNKNOWN:{rid}:{aid}")
            else:
                bid = atoms[aid].get("body_id")
                if isinstance(bid, str) and bid in bodies:
                    body_reqs[bid].add(rid)
                    req_bodies[rid].add(bid)
        for tid in _id_list(req.get("turn_ids")):
            matched = [a for a in atoms.values() if a.get("turn_id") == tid]
            if not matched:
                problems.append(f"REQUIREMENT_TURN_UNKNOWN:{rid}:{tid}")
            for atom in matched:
                bid = atom.get("body_id")
                if isinstance(bid, str) and bid in bodies:
                    body_reqs[bid].add(rid)
                    req_bodies[rid].add(bid)
        for cid in _id_list(req.get("case_ids")):
            if cid not in cases:
                problems.append(f"REQUIREMENT_CASE_UNKNOWN:{rid}:{cid}")
            else:
                req_cases[rid].add(cid)
                case_reqs[cid].add(rid)

    for cid, case in cases.items():
        for rid in _id_list(case.get("requirement_ids")):
            if rid not in reqs:
                problems.append(f"CASE_REQUIREMENT_UNKNOWN:{cid}:{rid}")
            else:
                case_reqs[cid].add(rid)
                req_cases[rid].add(cid)

    # Every body must point to at least one existing requirement.
    for bid in bodies:
        valid_reqs = set()
        for rid in body_reqs[bid]:
            if rid not in reqs:
                problems.append(f"BODY_REQUIREMENT_UNKNOWN:{bid}:{rid}")
            else:
                valid_reqs.add(rid)
                req_bodies[rid].add(bid)
        if not valid_reqs:
            problems.append(f"BODY_WITHOUT_REQUIREMENT:{bid}")

    for sid in sources:
        if not atom_by_source.get(sid):
            problems.append(f"SOURCE_WITHOUT_ATOM:{sid}")
    for bid in bodies:
        if not atoms_by_body.get(bid):
            problems.append(f"BODY_WITHOUT_ATOM:{bid}")
    for rid in reqs:
        if not req_bodies.get(rid):
            problems.append(f"REQUIREMENT_WITHOUT_BODY:{rid}")
        if not req_cases.get(rid):
            problems.append(f"REQUIREMENT_WITHOUT_CASE:{rid}")
    for cid in cases:
        if not case_reqs.get(cid):
            problems.append(f"CASE_WITHOUT_REQUIREMENT:{cid}")

    # Reverse closure: trace every case back to REQ → body → atom → source.
    forward_req_bodies = req_bodies
    body_atoms = atoms_by_body
    atom_sources = {}
    for aid, atom in atoms.items():
        atom_sources[aid] = atom.get("source_id")
    reachable = {"source": set(), "atom": set(), "body": set(),
                 "requirement": set(), "case": set()}
    for cid in cases:
        reach_cases = {cid}
        reach_reqs = set(case_reqs.get(cid, set()))
        reach_bodies = set()
        for rid in reach_reqs:
            reach_bodies |= forward_req_bodies.get(rid, set())
        reach_atoms = set()
        for bid in reach_bodies:
            reach_atoms |= set(body_atoms.get(bid, []))
        reach_sources = {
            atom_sources.get(aid) for aid in reach_atoms
            if atom_sources.get(aid) in sources
        }
        if not reach_sources:
            problems.append(f"CASE_CHAIN_UNCLOSED:{cid}")
        else:
            reachable["case"] |= reach_cases
            reachable["requirement"] |= reach_reqs
            reachable["body"] |= reach_bodies
            reachable["atom"] |= reach_atoms
            reachable["source"] |= reach_sources
    for label, indexed, key in (
        ("SOURCE", sources, "source"),
        ("ATOM", atoms, "atom"),
        ("BODY", bodies, "body"),
        ("REQ", reqs, "requirement"),
        ("CASE", cases, "case"),
    ):
        for node_id in indexed:
            if node_id not in reachable[key]:
                problems.append(f"NODE_NOT_REVERSE_CLOSED:{label}:{node_id}")

    unique = sorted(set(problems))
    return {
        "ok": not unique,
        "closed": not unique,
        "problems": unique,
        "counts": {
            "sources": len(sources),
            "atoms": len(atoms),
            "bodies": len(bodies),
            "requirements": len(reqs),
            "cases": len(cases),
        },
    }


def _coverage(doc: dict, closure: dict) -> dict:
    sources = doc.get("sources") or []
    atoms = doc.get("atoms") or []
    bodies = doc.get("bodies") or []
    reqs = doc.get("requirements") or []
    cases = doc.get("cases") or []
    source_ids = {s.get("id") for s in sources}
    atom_ids = {a.get("id") for a in atoms}
    body_ids = {b.get("id") for b in bodies}
    req_ids = {r.get("id") for r in reqs}
    case_ids = {c.get("id") for c in cases}

    src_with_atom = {a.get("source_id") for a in atoms}
    atoms_by_body: dict[str, set[str]] = {}
    body_req_any: dict[str, set[str]] = {}
    for a in atoms:
        bid = a.get("body_id")
        atoms_by_body.setdefault(bid, set()).add(a.get("id"))
        body_req_any.setdefault(bid, set()).update(_id_list(a.get("requirement_ids")))
    for b in bodies:
        body_req_any.setdefault(b.get("id"), set()).update(
            _id_list(b.get("requirement_ids"))
        )
    for r in reqs:
        for bid in _id_list(r.get("body_ids")):
            body_req_any.setdefault(bid, set()).add(r.get("id"))

    case_reqs: dict[str, set[str]] = {}
    for c in cases:
        case_reqs.setdefault(c.get("id"), set()).update(
            _id_list(c.get("requirement_ids"))
        )
    for r in reqs:
        for cid in _id_list(r.get("case_ids")):
            case_reqs.setdefault(cid, set()).add(r.get("id"))

    covered_atoms = sum(
        1 for a in atoms
        if a.get("source_id") in source_ids and a.get("body_id") in body_ids
    )
    covered_reqs = sum(
        1 for r in reqs
        if any(
            b.get("id") in body_ids
            for b in bodies
            if r.get("id") in body_req_any.get(b.get("id"), set())
            or b.get("id") in _id_list(r.get("body_ids"))
        )
        and any(
            c.get("id") in case_ids
            for c in cases
            if r.get("id") in case_reqs.get(c.get("id"), set())
        )
    )
    covered_cases = sum(
        1 for c in cases
        if any(rid in req_ids for rid in case_reqs.get(c.get("id"), set()))
    )
    covered_bodies = sum(
        1 for b in bodies
        if b.get("id") in body_ids
        and b.get("id") in atoms_by_body
        and bool(body_req_any.get(b.get("id"), set()) & req_ids)
    )
    covered_sources = sum(1 for s in sources if s.get("id") in src_with_atom)

    missing_semantic = []
    for a in atoms:
        if a.get("source_id") not in source_ids or a.get("body_id") not in body_ids:
            missing_semantic.append(a.get("id"))
    for r in reqs:
        if not (body_req_any and any(
            r.get("id") in s for s in body_req_any.values()
        )) or not any(
            r.get("id") in case_reqs.get(c.get("id"), set()) for c in cases
        ):
            missing_semantic.append(r.get("id"))
    for c in cases:
        if not (case_reqs.get(c.get("id"), set()) & req_ids):
            missing_semantic.append(c.get("id"))

    source_total = len(sources)
    semantic_total = len(atoms) + len(reqs) + len(cases)
    body_total = len(bodies)
    return {
        "schema_version": 1,
        "kind": "OIRP_COVERAGE",
        "mission_id": doc.get("mission_id"),
        "denominators": {
            "source": source_total,
            "semantic": semantic_total,
            "body": body_total,
        },
        "covered": {
            "source": covered_sources,
            "semantic": covered_atoms + covered_reqs + covered_cases,
            "body": covered_bodies,
        },
        "ratios": {
            "source": (covered_sources / source_total) if source_total else 0.0,
            "semantic": (
                (covered_atoms + covered_reqs + covered_cases) / semantic_total
                if semantic_total else 0.0
            ),
            "body": (covered_bodies / body_total) if body_total else 0.0,
        },
        "missing": {
            "source": sorted(
                s.get("id") for s in sources if s.get("id") not in src_with_atom
            ),
            "semantic": sorted(set(missing_semantic)),
            "body": sorted(
                b.get("id") for b in bodies
                if b.get("id") not in atoms_by_body
                or not (body_req_any.get(b.get("id"), set()) & req_ids)
            ),
        },
        "closure": {
            "closed": bool(closure.get("closed")),
            "problems": list(closure.get("problems") or []),
        },
    }


def _result(doc: dict, *, mode: str) -> dict:
    closure = check_closure(doc)
    coverage = _coverage(doc, closure)
    missing_role_atoms = [
        a.get("id") for a in doc.get("atoms") or []
        if a.get("owner_role") == "missing"
    ]
    admission_ready = bool(
        closure.get("closed")
        and not missing_role_atoms
        and all(doc.get(k) for k in
                ("sources", "atoms", "bodies", "requirements", "cases"))
    )
    return {
        "schema_version": 1,
        "kind": "OIRP_RECORD",
        "mission_id": doc.get("mission_id"),
        "mode": mode,
        "atoms": list(doc.get("atoms") or []),
        "graph": {
            "sources": list(doc.get("sources") or []),
            "bodies": list(doc.get("bodies") or []),
            "requirements": list(doc.get("requirements") or []),
            "cases": list(doc.get("cases") or []),
        },
        "closure": closure,
        "coverage": coverage,
        "admission_ready": admission_ready,
        "missing_role_atoms": missing_role_atoms,
        "thresholds": {
            "preview": dict(PREVIEW_THRESHOLDS),
            "admission": dict(ADMISSION_THRESHOLDS),
        },
        "verdict": "ADMITTED" if mode == "admission" and admission_ready
        else ("HOLD" if mode == "admission" else "PREVIEW"),
        "ok": admission_ready if mode == "admission" else True,
    }


def oirp_discover(sources: dict) -> dict:
    """DISCOVERY/COMPILE preview: strict roles, partial closure is visible."""
    doc = build_oirp(sources)
    return _result(doc, mode="preview")


def oirp_check(sources: dict) -> dict:
    """Return an admission verdict without raising for incomplete closure."""
    doc = build_oirp(sources)
    result = _result(doc, mode="admission")
    problems = list(result["closure"].get("problems") or [])
    if result["missing_role_atoms"]:
        problems.append(
            "MISSING_ROLE_ATOMS:" + ",".join(result["missing_role_atoms"])
        )
    result["problems"] = sorted(set(problems))
    result["ok"] = bool(result["admission_ready"] and not result["problems"])
    result["verdict"] = "ADMITTED" if result["ok"] else "HOLD"
    return result


def oirp_admit(sources: dict) -> dict:
    """Admission threshold: reject incomplete closure or missing roles."""
    result = oirp_check(sources)
    if not result.get("ok"):
        detail = ", ".join(result.get("problems") or [])
        raise PaAsesError(
            "OIRP_ADMISSION_DENIED",
            f"OIRP admission 拒絕：{detail or '證據不足'}",
            detail=detail,
        )
    return result


def write_oirp(result: dict, out_dir: Path) -> dict:
    """Write OIRP-ATOMS.jsonl and OIRP-COVERAGE.json for a result."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    atoms_path = out_dir / "OIRP-ATOMS.jsonl"
    coverage_path = out_dir / "OIRP-COVERAGE.json"
    lines = [
        json.dumps(atom, ensure_ascii=False, sort_keys=True)
        for atom in (result.get("atoms") or [])
    ]
    atomic_write_text(atoms_path, "\n".join(lines) + ("\n" if lines else ""))
    write_json(coverage_path, result.get("coverage") or {})
    return {
        "atoms_path": str(atoms_path),
        "coverage_path": str(coverage_path),
    }


def discover_from_file(sources_path: Path) -> dict:
    return oirp_discover(read_json(Path(sources_path)))

