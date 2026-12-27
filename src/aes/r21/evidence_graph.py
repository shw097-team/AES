"""WP-01A executable evidence dependency graph (stdlib only).

Builds source -> requirement -> case -> oracle -> evidence nodes from
oracle-lock, traceability and cases.tsv + test file existence/imports.  Unknown
mapping always escalates to FULL; never skipped.
"""
from __future__ import annotations

import ast
import csv
import re
from pathlib import Path

from .convergence import (
    CLAIM_CEILING,
    canonical_digest,
    raw_semantic_digests,
    read_json,
    seal_receipt,
    sha256_bytes,
)

GRAPH_SCHEMA = "aes.evidence_graph.v1"
_TEST_REF_RE = re.compile(r"([A-Za-z0-9_./\-]+\.py)(?:::(test_[A-Za-z0-9_]+))?")
WIDE_CLOSURE_THRESHOLD = 0.8


def _norm_rel(path: str) -> str:
    return str(path).replace("\\", "/")


def _resolve_owner_path(repo_root: Path, candidate: str) -> Path | None:
    """Resolve a test/owner path relative to repo root or its workspace parent."""
    cand = _norm_rel(candidate)
    if not cand:
        return None
    if cand.startswith("../"):
        target = (repo_root / cand).resolve()
        if target.is_file():
            return target
        return None
    if ".." in Path(cand).parts or Path(cand).is_absolute():
        return None
    target = (repo_root / cand).resolve()
    try:
        target.relative_to(repo_root.resolve())
    except ValueError:
        return None
    return target if target.is_file() else None


def _rel_locator(repo_root: Path, target: Path) -> str:
    try:
        return target.resolve().relative_to(repo_root.resolve()).as_posix()
    except ValueError:
        try:
            return "../" + target.resolve().relative_to(repo_root.resolve().parent).as_posix()
        except ValueError:
            return target.name


def _import_closure(repo_root: Path, test_file: Path) -> list[str]:
    """Best-effort local import closure (AES src modules) for owner file set."""
    closure: list[str] = []
    try:
        tree = ast.parse(test_file.read_text(encoding="utf-8", errors="ignore"))
    except Exception:  # noqa: BLE001
        return closure
    mods: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                mods.append(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.append(node.module)
    seen = set()
    for mod in sorted(mods):
        if not mod.startswith("aes"):
            continue
        parts = mod.split(".")
        if len(parts) >= 2 and parts[0] == "aes":
            rel = Path("src/aes") / Path(*parts[1:])
        else:
            continue
        candidates = [repo_root / (str(rel) + ".py"), repo_root / rel / "__init__.py"]
        for c in candidates:
            if c.is_file():
                loc = _rel_locator(repo_root, c)
                if loc not in seen and loc != _rel_locator(repo_root, test_file):
                    seen.add(loc)
                    closure.append(loc)
                break
    return sorted(closure)


def _extract_test_refs(text: str) -> list[dict]:
    refs = []
    seen = set()
    for m in _TEST_REF_RE.finditer(str(text or "")):
        path, node = m.group(1), m.group(2)
        key = (path, node)
        if key in seen:
            continue
        seen.add(key)
        refs.append({"path": _norm_rel(path), "node": node})
    return refs


def _load_tsv(path: str | Path) -> list[dict]:
    with Path(path).open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def build_evidence_graph(
    repo_root: str | Path,
    *,
    oracle_lock: dict | None = None,
    case_rows: list[dict] | None = None,
    traceability_rows: list[dict] | None = None,
    case_id_field: str = "case_id",
) -> dict:
    """Build deterministic evidence graph from oracle/cases/traceability."""
    root = Path(repo_root).resolve()
    oracle_cases = list((oracle_lock or {}).get("cases") or [])
    cases_by_id: dict[str, dict] = {}
    for row in case_rows or []:
        cid = row.get("case_id") or row.get("id")
        if isinstance(cid, str) and cid:
            cases_by_id[cid] = row
    for c in oracle_cases:
        cid = c.get("id")
        if not isinstance(cid, str):
            continue
        row = cases_by_id.setdefault(cid, {})
        row.setdefault("case_id", cid)
        row["_oracle_test_node"] = c.get("test_node")
        row["_oracle_assertion_id"] = c.get("assertion_id")
        row["_oracle_outcome_id"] = c.get("outcome_id")
    nodes: list[dict] = []
    edges: list[dict] = []
    case_nodes: dict[str, dict] = {}
    unknown_nodes: list[str] = []
    import_cache: dict[str, list[str]] = {}
    digest_cache: dict[str, tuple[str, str]] = {}
    case_ids = sorted(cases_by_id)
    for cid in case_ids:
        row = cases_by_id[cid]
        verification = row.get("verification") or row.get("_oracle_test_node") or ""
        refs = _extract_test_refs(verification)
        if row.get("_oracle_test_node"):
            node_txt = str(row["_oracle_test_node"])
            if "::" in node_txt:
                fp, fn = node_txt.split("::", 1)
                refs.insert(0, {"path": _norm_rel(fp), "node": fn})
        owner_files: list[str] = []
        direct_files: list[str] = []
        import_files: list[str] = []
        seen_paths: set[str] = set()
        missing_paths: list[str] = []
        for ref in refs:
            target = _resolve_owner_path(root, ref["path"])
            if target is None:
                missing_paths.append(ref["path"])
                continue
            loc = _rel_locator(root, target)
            if loc not in seen_paths:
                seen_paths.add(loc)
                direct_files.append(loc)
            if loc not in import_cache:
                import_cache[loc] = _import_closure(root, target)
            for imp in import_cache[loc]:
                if imp not in seen_paths:
                    seen_paths.add(imp)
                    import_files.append(imp)
        owner_files = sorted(direct_files + import_files)
        status = "MAPPED" if owner_files else "UNKNOWN"
        unknown_reason = None
        if not owner_files:
            unknown_reason = "NO_OWNER_FILE" if not refs else "OWNER_FILE_MISSING"
        raw_digest = semantic_digest = None
        if direct_files:
            first = root / direct_files[0]
            if first.is_file():
                if direct_files[0] not in digest_cache:
                    dig = raw_semantic_digests(first)
                    digest_cache[direct_files[0]] = (dig["raw_sha256"], dig["semantic_sha256"])
                raw_digest, semantic_digest = digest_cache[direct_files[0]]
        node = {
            "id": f"case:{cid}",
            "kind": "CASE",
            "case_id": cid,
            "requirement": row.get("requirement"),
            "status": status,
            "unknown_reason": unknown_reason,
            "owner_files": owner_files,
            "direct_owner_files": sorted(direct_files),
            "import_closure_files": sorted(import_files),
            "missing_refs": sorted(set(missing_paths)),
            "test_refs": refs,
            "oracle_assertion_id": row.get("_oracle_assertion_id"),
            "outcome_id": row.get("_oracle_outcome_id"),
            "raw_digest": raw_digest,
            "semantic_digest": semantic_digest,
        }
        case_nodes[cid] = node
        nodes.append(node)
        if status == "UNKNOWN":
            unknown_nodes.append(node["id"])
        req = row.get("requirement")
        if isinstance(req, str) and req.strip():
            edges.append({"from": node["id"], "to": f"requirement:{req}", "relation": "satisfies"})
        for owner in owner_files:
            edges.append({"from": f"file:{owner}", "to": node["id"], "relation": "exercises"})
    req_nodes: dict[str, dict] = {}
    trace_cases: dict[str, list[str]] = {}
    for row in traceability_rows or []:
        req = row.get("requirement")
        if not isinstance(req, str) or not req.strip():
            continue
        req_id = f"requirement:{req}"
        refs = [x.strip() for x in str(row.get("source_refs") or "").split(";") if x.strip()]
        if req_id not in req_nodes:
            req_nodes[req_id] = {
                "id": req_id, "kind": "REQUIREMENT", "requirement": req,
                "source_refs": refs, "tasks": row.get("tasks", ""),
            }
            nodes.append(req_nodes[req_id])
            for src in refs:
                edges.append({"from": req_id, "to": f"source:{src}", "relation": "derived_from"})
        cases_field = row.get("acceptance_cases") or ""
        for cid in [x.strip() for x in re.split(r"[,;]", cases_field) if x.strip()]:
            trace_cases.setdefault(req, []).append(cid)
            if cid not in case_nodes:
                nodes.append({
                    "id": f"case:{cid}", "kind": "CASE", "case_id": cid,
                    "requirement": req, "status": "UNKNOWN",
                    "unknown_reason": "TRACEABILITY_CASE_WITHOUT_ROW",
                    "owner_files": [], "direct_owner_files": [], "import_closure_files": [],
                    "missing_refs": [], "test_refs": [], "raw_digest": None,
                    "semantic_digest": None,
                })
                unknown_nodes.append(f"case:{cid}")
                case_nodes[cid] = nodes[-1]
            edges.append({"from": f"case:{cid}", "to": req_id, "relation": "covers"})
    nodes_sorted = sorted(nodes, key=lambda n: n["id"])
    edges_sorted = sorted(edges, key=lambda e: (e["from"], e["to"], e["relation"]))
    unknown_nodes = sorted(set(unknown_nodes))
    mapped = sum(1 for c in case_nodes.values() if c.get("status") == "MAPPED")
    total = len(case_nodes)
    body = {
        "schema": GRAPH_SCHEMA,
        "nodes": nodes_sorted,
        "edges": edges_sorted,
        "unknown_nodes": unknown_nodes,
        "unknown_policy": "FULL_SCOPE",
        "case_ids": sorted(case_nodes),
        "total_cases": total,
        "mapped_cases": mapped,
        "mapped_case_coverage": (mapped / total) if total else None,
    }
    body["graph_digest"] = canonical_digest(
        {"nodes": nodes_sorted, "edges": edges_sorted, "unknown_nodes": unknown_nodes})
    return seal_receipt(body)


def build_graph_from_artifacts(repo_root: str | Path, *, artifacts_root: str | Path,
                               oracle_rel: str = "full_scope/oracle-lock.json",
                               cases_rel: str = "acceptance/cases.tsv",
                               trace_rel: str = "TRACEABILITY.tsv") -> dict:
    root = Path(repo_root).resolve()
    art = Path(artifacts_root).resolve()
    oracle = read_json(art / oracle_rel)
    case_rows = _load_tsv(art / cases_rel)
    trace_rows = _load_tsv(art / trace_rel)
    return build_evidence_graph(root, oracle_lock=oracle, case_rows=case_rows,
                                traceability_rows=trace_rows)


def _case_owner_map(graph: dict) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for node in graph.get("nodes", []):
        if node.get("kind") == "CASE":
            out[node.get("case_id")] = set(node.get("owner_files") or [])
    return out


def route_affected_cases(graph: dict | None, changed_paths: list[str], *,
                         removed_cases: list[str] | None = None,
                         oracle_changed: bool = False,
                         unmapped_sources: list[str] | None = None,
                         current_case_ids: list[str] | None = None) -> dict:
    """Deterministic affected-case closure; unknown/unmapped/oracle -> FULL."""
    forced_full: list[str] = []
    reasons: dict[str, list[str]] = {}
    if not isinstance(graph, dict) or not graph.get("graph_digest"):
        forced_full.append("UNKNOWN_GRAPH")
        graph = {"nodes": [], "case_ids": [], "unknown_nodes": []}
    if oracle_changed:
        forced_full.append("ORACLE_CHANGED")
    for cid in sorted(removed_cases or []):
        forced_full.append(f"CASE_REMOVED:{cid}")
    for src in sorted(unmapped_sources or []):
        forced_full.append(f"UNMAPPED_SOURCE:{src}")
    if graph.get("unknown_nodes"):
        forced_full.append("UNKNOWN_GRAPH_NODES")
    if current_case_ids is not None:
        known = set(graph.get("case_ids") or [])
        removed = sorted(known - set(current_case_ids))
        for cid in removed:
            forced_full.append(f"CASE_REMOVED:{cid}")
    norm_changed = sorted({_norm_rel(p) for p in changed_paths if isinstance(p, str) and p})
    owners = _case_owner_map(graph)
    all_files = {f for files in owners.values() for f in files}
    for path in norm_changed:
        if path not in all_files:
            forced_full.append(f"UNMAPPED_SOURCE:{path}")
    selected: list[str] = []
    excluded: list[dict] = []
    if norm_changed:
        for cid in sorted(owners):
            hit = sorted(owners[cid].intersection(norm_changed))
            if hit:
                selected.append(cid)
                reasons[cid] = [f"owner_file_changed:{h}" for h in hit]
            else:
                excluded.append({"id": cid, "reason": "not_in_affected_closure"})
    else:
        excluded = [{"id": cid, "reason": "no_changed_paths"} for cid in sorted(owners)]
    total = len(owners)
    if total and selected and (len(selected) / total) > WIDE_CLOSURE_THRESHOLD:
        forced_full.append("WIDE_CLOSURE")
    if not norm_changed and not forced_full:
        forced_full.append("NO_CHANGED_PATHS")
    tier = "FULL" if forced_full else "AFFECTED"
    if tier == "FULL":
        # FULL backstop selects everything; exclusions are still explained.
        final_selected = sorted(owners)
        final_excluded: list[dict] = []
    else:
        final_selected = selected
        final_excluded = excluded
    decision = {
        "schema": "aes.evidence_graph_route.v1",
        "graph_digest": graph.get("graph_digest"),
        "tier": tier,
        "forced_full_reasons": sorted(set(forced_full)),
        "changed_paths": norm_changed,
        "selected_cases": final_selected,
        "excluded_cases": final_excluded,
        "reasons": reasons,
        "selected_count": len(final_selected),
        "total_cases": total,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    return seal_receipt(decision)


def explain_route(decision: dict) -> str:
    """Deterministic human/machine explain listing selected/excluded IDs + reasons."""
    lines = [
        f"tier={decision.get('tier')}",
        f"graph_digest={decision.get('graph_digest')}",
        "forced_full_reasons=" + ",".join(decision.get("forced_full_reasons") or []),
        "selected_cases:",
    ]
    for cid in decision.get("selected_cases") or []:
        why = decision.get("reasons", {}).get(cid)
        lines.append(f"  + {cid}" + (f" ({'; '.join(why)})" if why else " (full_backstop)"))
    lines.append("excluded_cases:")
    for item in decision.get("excluded_cases") or []:
        lines.append(f"  - {item.get('id')}: {item.get('reason')}")
    return "\n".join(lines)


def graph_node_digests(graph: dict, case_id: str) -> dict:
    for node in graph.get("nodes", []):
        if node.get("kind") == "CASE" and node.get("case_id") == case_id:
            return {"raw_digest": node.get("raw_digest"),
                    "semantic_digest": node.get("semantic_digest")}
    return {"raw_digest": None, "semantic_digest": None}
