"""AMBP r16 construction-baseline validator (TEST_ENV_ONLY).

Run from the AES repo root:
  python -B AMBP/r16/validation/validate_r16.py --root . --out AMBP/r16/evidence/R16-SELF-CHECK.json
  python -B AMBP/r16/validation/validate_r16.py --root . --negative-tests --out AMBP/r16/evidence/R16-NEGATIVE-TESTS.json

This validates an additive construction baseline. New r16/r15 acceptance cases
must remain PLANNED_FOR_CONSTRUCTION until implemented; it never converts them
to PASS_TESTED.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
REPO_FROM_FILE = HERE.parents[3] if len(HERE.parents) > 3 else Path.cwd()

EXPECTED = {
    "requirements": 156, "dag": 235, "acceptance": 306, "acceptance_source": 306,
    "legacy_requirements": 130, "legacy_dag": 208, "legacy_acceptance": 228,
    "additive_requirements": 26, "additive_dag": 27, "additive_acceptance": 78,
    "tools": 229, "adr": 30, "named_workstreams": 78, "workstream_rows": 89,
    "legacy_crs": 20, "construction_crs": 26,
}
REVISION = "2026.12.24-r16-fullstack-intent-fidelity-construction"
CLAIM = "TEST_ENV_ONLY"
ANCHOR_FILE = "evidence/OWNER-INTENT-ANCHORS.json"
SOURCE_MANIFEST = "evidence/R16-SOURCE-MANIFEST.json"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(p: Path) -> str:
    return _sha(p.read_bytes())


def read_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def write_json(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def read_tsv(p: Path) -> list[dict]:
    with p.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def canonical_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(obj) -> str:
    return _sha(canonical_json(obj).encode("utf-8"))


def _ids(s: str) -> list[str]:
    return [x.strip() for x in str(s or "").replace(";", ",").split(",") if x.strip()]


def _safe_rel(token: str) -> bool:
    if not isinstance(token, str) or not token or "\\" in token or token.startswith(("/", "./", "../")):
        return False
    if ":" in token.split("/")[0] or "//" in token:
        return False
    parts = token.replace("\\", "/").split("/")
    if any(p in ("", ".", "..") or p.endswith((" ", ".")) for p in parts):
        return False
    return True


def _planned_test(verification: str) -> tuple[str | None, str | None]:
    v = str(verification or "").strip()
    if not v.startswith("planned:"):
        return None, "PLANNED_PREFIX_MISSING"
    body = v[len("planned:"):].strip()
    if "::" not in body:
        return None, "PLANNED_NODE_FORMAT_INVALID"
    path, func = body.split("::", 1)
    if not path or not func or not path.endswith(".py") or not func.startswith("test_"):
        return None, "PLANNED_NODE_FORMAT_INVALID"
    if not _safe_rel(path):
        return None, "PLANNED_NODE_UNSAFE"
    return body, None


def _bundle_check(repo: Path, r16: Path, src: dict) -> dict:
    errors: list[str] = []
    bdir = r16 / "bundle"
    bundle_p = bdir / "bundle.json"
    if not bundle_p.is_file():
        return {"ok": False, "errors": ["BUNDLE_JSON_MISSING"]}
    try:
        bundle = read_json(bundle_p)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "errors": [f"BUNDLE_JSON_INVALID:{exc}"]}
    for k in ("schema_version", "mission_id", "revision", "base_ref", "target_ref",
              "acceptance_ref", "scope_ref", "scope_state", "files",
              "bundle_digest", "content_digest"):
        if k not in bundle or bundle.get(k) in (None, "", []):
            errors.append(f"BUNDLE_FIELD_MISSING:{k}")
    if bundle.get("schema_version") != 1:
        errors.append("BUNDLE_SCHEMA_INVALID")
    if bundle.get("scope_state") != "OPEN":
        errors.append("BUNDLE_SCOPE_NOT_OPEN")
    if bundle.get("revision") != src.get("revision") or bundle.get("revision") != REVISION:
        errors.append("BUNDLE_REVISION_MISMATCH")
    roles_expected = {
        "pack01": "packs/01-intent-outcomes.md",
        "pack02": "packs/02-domain-requirements.md",
        "pack03": "packs/03-architecture-contracts.md",
        "pack04": "packs/04-implementation-verification.md",
        "dag": "dag.tsv",
        "discovery": "discovery.json",
    }
    files = bundle.get("files") if isinstance(bundle.get("files"), list) else []
    roles: dict[str, str] = {}
    listed: set[str] = set()
    for row in files:
        if not isinstance(row, dict):
            errors.append("BUNDLE_MEMBER_INVALID")
            continue
        rel, role, want = row.get("path"), row.get("role"), row.get("sha256")
        if not isinstance(rel, str) or not _safe_rel(rel):
            errors.append(f"BUNDLE_MEMBER_PATH_INVALID:{rel}")
            continue
        if rel in listed:
            errors.append(f"BUNDLE_MEMBER_DUPLICATE:{rel}")
        listed.add(rel)
        roles[role] = rel
        p = bdir / rel
        if not p.is_file():
            errors.append(f"BUNDLE_MEMBER_MISSING:{rel}")
        elif not isinstance(want, str) or len(want) != 64 or sha_file(p) != want:
            errors.append(f"BUNDLE_MEMBER_HASH_MISMATCH:{rel}")
    if len(files) != 6 or roles != roles_expected:
        errors.append("BUNDLE_EXACT_SIX_ROLES_MISMATCH")
    actual = sorted(p.relative_to(bdir).as_posix() for p in bdir.rglob("*") if p.is_file())
    if actual != sorted(listed | {"bundle.json"}):
        errors.append("BUNDLE_UNEXPECTED_OR_MISSING_FILE")
    body = {k: v for k, v in bundle.items() if k != "bundle_digest"}
    if bundle.get("bundle_digest") != digest(body):
        errors.append("BUNDLE_DIGEST_MISMATCH")
    content = {k: v for k, v in bundle.items() if k not in ("bundle_digest", "content_digest", "created_at")}
    if bundle.get("content_digest") != digest(content):
        errors.append("BUNDLE_CONTENT_DIGEST_MISMATCH")
    # DAG parity across bundle/source/root TSV.
    bundle_dag_p = bdir / "dag.tsv"
    bundle_dag = read_tsv(bundle_dag_p) if bundle_dag_p.is_file() else []
    root_dag = read_tsv(r16 / "dag.tsv") if (r16 / "dag.tsv").is_file() else []
    src_dag = src.get("dag") or []
    def sig(rows):
        return sorted((str(r.get("task_id") or ""), str(r.get("depends_on") or ""),
                       str(r.get("write_scope") or ""), str(r.get("expected") or ""))
                      for r in rows if isinstance(r, dict))
    if sig(bundle_dag) != sig(root_dag) or sig(root_dag) != sig(src_dag):
        errors.append("BUNDLE_SOURCES_ROOT_DAG_DRIFT")
    if len(root_dag) != EXPECTED["dag"]:
        errors.append(f"ROOT_DAG_COUNT:{len(root_dag)}")
    # DAG dependency existence and acyclic.
    ids = {r.get("task_id") for r in src_dag if isinstance(r, dict)}
    if len(ids) != len(src_dag):
        errors.append("DAG_DUPLICATE_OR_EMPTY_TASK_ID")
    graph = {}
    for r in src_dag:
        deps = _ids(r.get("depends_on") or "")
        graph[r.get("task_id")] = deps
        for d in deps:
            if d not in ids:
                errors.append(f"DAG_UNKNOWN_DEPENDENCY:{r.get('task_id')}:{d}")
    visiting, visited = set(), set()
    def dfs(n):
        if n in visiting:
            errors.append(f"DAG_CYCLE:{n}")
            return
        if n in visited:
            return
        visiting.add(n)
        for d in graph.get(n, []):
            if d in graph:
                dfs(d)
        visiting.discard(n)
        visited.add(n)
    for n in graph:
        dfs(n)
    return {
        "ok": not errors, "errors": sorted(set(errors)),
        "bundle_digest": bundle.get("bundle_digest"),
        "content_digest": bundle.get("content_digest"),
        "member_count": len(files), "dag_tasks": len(src_dag),
        "roots": sorted(graph)[:3], "root_count": len(graph),
    }


def _lineage_and_counts(repo: Path, r16: Path, r14: Path, src: dict, d14: dict,
                        accept_rows: list[dict], trace_rows: list[dict]) -> dict:
    errors: list[str] = []
    reqs = src.get("requirements") or []
    dag = src.get("dag") or []
    acs = src.get("acceptance_cases") or []
    traces = src.get("requirement_traceability") or []
    counts = {
        "requirements": len(reqs), "dag": len(dag), "acceptance": len(accept_rows),
        "acceptance_source": len(acs), "trace": len(traces),
    }
    for key, val in (("requirements", counts["requirements"]), ("dag", counts["dag"]),
                     ("acceptance", counts["acceptance"]),
                     ("acceptance_source", counts["acceptance_source"])):
        if val != EXPECTED[key]:
            errors.append(f"COUNT_MISMATCH:{key}:{val}!={EXPECTED[key]}")
    if counts["trace"] != EXPECTED["requirements"]:
        errors.append(f"TRACE_COUNT:{counts['trace']}")
    if src.get("revision") != REVISION:
        errors.append("SOURCES_REVISION_MISMATCH")
    if src.get("mission_id") != "AES":
        errors.append("SOURCES_MISSION_INVALID")
    if src.get("acceptance_ref") != "AMBP/r16/acceptance/cases.tsv":
        errors.append("ACCEPTANCE_REF_INVALID")
    # r14 byte-level files/manifest.
    man_p = r16 / "evidence/R14-BASELINE-MANIFEST.json"
    if not man_p.is_file():
        errors.append("R14_BASELINE_MANIFEST_MISSING")
    else:
        man = read_json(man_p)
        rows = man.get("files") if isinstance(man, dict) else None
        if not isinstance(rows, list) or not rows:
            errors.append("R14_BASELINE_MANIFEST_INVALID")
        else:
            got = {}
            for p in sorted(r14.rglob("*")):
                if p.is_file():
                    got[p.relative_to(r14).as_posix()] = sha_file(p)
            want = {r.get("path"): r.get("sha256") for r in rows if isinstance(r, dict)}
            if got != want:
                errors.append("R14_BASELINE_SNAPSHOT_CHANGED")
    # r14 content preserved inside r16 sources.
    for key, field in (("requirements", "id"), ("dag", "task_id"), ("acceptance_cases", "id")):
        old = d14.get(key) or []
        cur = src.get(key) or []
        if cur[:len(old)] != old:
            errors.append(f"LEGACY_{key.upper()}_CHANGED")
    if (src.get("non_goals") or [])[:len(d14.get("non_goals") or [])] != d14.get("non_goals"):
        errors.append("LEGACY_NON_GOALS_CHANGED")
    # r12 106 requirement text lineage via r14 lineage-preserved r12 history.
    r12s_p = r16 / "evidence/R12-LINEAGE.json"
    if r12s_p.is_file():
        r12line = read_json(r12s_p)
        r12_reqs = r12line.get("requirements") or []
        by16 = {r["id"]: r.get("text") for r in reqs}
        if len(r12_reqs) != 106 or any(by16.get(r["id"]) != r.get("text") for r in r12_reqs):
            errors.append("R12_LINEAGE_CHANGED")
    else:
        errors.append("R12_LINEAGE_MISSING")
    old_ac = read_tsv(r14 / "acceptance/cases.tsv")
    if accept_rows[:len(old_ac)] != old_ac:
        errors.append("LEGACY_ACCEPTANCE_TSV_CHANGED")
    # IDs.
    req_ids = [r.get("id") for r in reqs]
    if len(req_ids) != len(set(req_ids)) or req_ids != [f"REQ-AES-{i:03d}" for i in range(1, 157)]:
        errors.append("REQUIREMENT_ID_SET_INVALID")
    dag_ids = [d.get("task_id") for d in dag]
    if len(dag_ids) != len(set(dag_ids)) or dag_ids != [f"T{i:02d}" for i in range(1, 236)]:
        errors.append("DAG_ID_SET_INVALID")
    ac_ids = [c.get("id") for c in acs]
    if len(ac_ids) != len(set(ac_ids)):
        errors.append("AC_DUPLICATE_IDS")
    expected_ac = ([f"AC-AES-{i:02d}" if i < 100 else f"AC-AES-{i}" for i in range(1, 100)] +
                   [f"AC-AES-{i}" for i in range(100, 307)])
    if ac_ids != expected_ac:
        errors.append("AC_ID_SEQUENCE_INVALID")
    return {"ok": not errors, "errors": sorted(set(errors)), "counts": counts,
            "legacy_preserved": not any(e.startswith("LEGACY_") for e in errors) and "R14_BASELINE_SNAPSHOT_CHANGED" not in errors}


def _ref_exists(repo: Path, r16: Path, workspace_root: Path, ref: str) -> bool:
    p = str(ref or "").split("#", 1)[0].strip().replace("\\", "/")
    if not p:
        return False
    if p.startswith("AMBP/r16/"):
        return (r16 / p[len("AMBP/r16/"):]).exists()
    candidates = [repo / p, repo.parent / p]
    if p.startswith("AES/"):
        candidates += [repo / p[4:], repo.parent / p]
    if p.startswith(("source/", "research/")):
        candidates += [workspace_root / p]
    return any(c.exists() for c in candidates)


def _source_reverse(repo: Path, r16: Path, workspace_root: Path, src: dict,
                    accept_rows: list[dict], trace_rows: list[dict]) -> dict:
    errors: list[str] = []
    reqs = {r["id"]: r for r in src.get("requirements") or []}
    cases = {c["id"]: c for c in src.get("acceptance_cases") or []}
    tasks = {d["task_id"] for d in src.get("dag") or []}
    trace = {r.get("requirement"): r for r in src.get("requirement_traceability") or []}
    if set(trace) != set(reqs) or len(trace_rows) != len(reqs):
        errors.append("TRACE_REQUIREMENT_COVERAGE_MISMATCH")
    task_union, ac_union = set(), set()
    unresolved: list[str] = []
    for rid, row in trace.items():
        tids = _ids(row.get("tasks"))
        cids = _ids(row.get("acceptance_cases"))
        task_union.update(tids)
        ac_union.update(cids)
        for t in tids:
            if t not in tasks:
                errors.append(f"TRACE_UNKNOWN_TASK:{rid}:{t}")
        for c in cids:
            if c not in cases:
                errors.append(f"TRACE_UNKNOWN_CASE:{rid}:{c}")
        for ref in str(row.get("source_refs") or "").split(";"):
            ref = ref.strip()
            if not ref:
                continue
            if ref.startswith("sources.json "):
                # legacy r14 self-reference: resolve turn ids against this sources file.
                refs = [x.strip() for x in ref[len("sources.json "):].split("/") if x.strip()]
                if all(any(t.get("id") == x for t in (src.get("turns") or [])) for x in refs):
                    continue
            if not _ref_exists(repo, r16, workspace_root, ref):
                unresolved.append(ref)
        if int(str(rid).split("-")[-1]) >= 131:
            # additive requirements must cite trusted Owner anchors + r16 evidence.
            if "OWNER-INTENT-ANCHORS.json#O-" not in str(row.get("source_refs") or ""):
                errors.append(f"ADDITIVE_REQ_OWNER_ANCHOR_MISSING:{rid}")
            if "AMBP/r16/evidence/" not in str(row.get("source_refs") or ""):
                errors.append(f"ADDITIVE_REQ_R16_EVIDENCE_MISSING:{rid}")
    if task_union != tasks:
        errors.append("TRACE_TASK_UNION_MISMATCH")
    if ac_union != set(cases):
        errors.append("TRACE_AC_UNION_MISMATCH")
    # acceptance TSV consistency
    tsv_ids = {r.get("case_id") for r in accept_rows}
    if tsv_ids != set(cases):
        errors.append("ACCEPTANCE_TSV_SOURCE_MISMATCH")
    by_case_tsv = {r.get("case_id"): r for r in accept_rows}
    for cid, c in cases.items():
        row = by_case_tsv.get(cid)
        if row is None:
            continue
        if row.get("requirement") != c.get("requirement"):
            errors.append(f"ACCEPTANCE_REQ_MISMATCH:{cid}")
    if unresolved:
        errors.append("UNRESOLVED_SOURCE_REFS:" + ",".join(sorted(set(unresolved))[:8]))
    return {"ok": not errors, "errors": sorted(set(errors)),
            "trace_rows": len(trace), "tasks_covered": len(task_union),
            "cases_covered": len(ac_union), "unresolved_refs": sorted(set(unresolved))[:20]}


def _scope_check(repo: Path, r16: Path, src: dict) -> dict:
    errors: list[str] = []
    rows = src.get("dag") or []
    # inherited T138-T208 strict existing scope validation through AES validator
    try:
        from aes import v1_audit
        inherited = [r for r in rows if int(str(r.get("task_id", "T0"))[1:]) <= 208]
        errors.extend(f"INHERITED:{e}" for e in v1_audit.validate_v1_write_scopes(repo, inherited))
    except Exception as exc:  # noqa: BLE001
        errors.append(f"SCOPE_VALIDATOR_IMPORT_ERROR:{type(exc).__name__}:{exc}")
    broad = {"AMBP", "core", "tests", "v1/tests", "scripts", "release", "plugin-dist",
             "AES-CKRS", "AES-PA-ASES", "evidence", "evidence/v1", "checks", "delivery",
             "src/aes", "AES", "src", "."}
    new_rows = [r for r in rows if int(str(r.get("task_id", "T0"))[1:]) >= 209]
    allowed_owners = {"Main", "AES Owner", "PA-ASES Owner", "CKRS Owner"}
    valid_repos = {"AES", "AES-PA-ASES", "AES-CKRS"}
    root_rows = {r.get("task_id"): r for r in read_tsv(r16 / "dag.tsv")} if (r16 / "dag.tsv").is_file() else {}
    bundle_rows = {r.get("task_id"): r for r in (read_tsv(r16 / "bundle/dag.tsv") if (r16 / "bundle/dag.tsv").is_file() else [])}

    def _parse_tok(t: str, default_repo: str = "AES"):
        if "::" in t:
            repo, path = t.split("::", 1)
            return repo, path
        for repo in ("AES-PA-ASES", "AES-CKRS", "AES"):
            if t.startswith(repo + "/"):
                return repo, t[len(repo) + 1:]
        return default_repo, t

    for r in new_rows:
        tid = r.get("task_id")
        toks = [x.strip() for x in str(r.get("write_scope") or "").split(";") if x.strip()]
        owner = str(r.get("owner") or "").strip()
        owner_repo = str(r.get("owner_repo") or "").strip()
        if owner not in allowed_owners or "+" in owner or "/" in owner:
            errors.append(f"R16_OWNER_COMPOSITE_OR_INVALID:{tid}:{owner!r}")
        if owner_repo not in valid_repos:
            errors.append(f"R16_OWNER_REPO_MISSING_OR_INVALID:{tid}:{owner_repo!r}")
        if not toks:
            errors.append(f"R16_SCOPE_EMPTY:{tid}")
            continue
        if len(toks) != len(set(toks)):
            errors.append(f"R16_SCOPE_DUPLICATE:{tid}")
        if any(t in broad or "*" in t or "<" in t or ">" in t for t in toks):
            errors.append(f"R16_SCOPE_BROAD_OR_PLACEHOLDER:{tid}")
        parsed_repos: set[str] = set()
        for t in toks:
            if "::" not in t:
                errors.append(f"R16_SCOPE_NOT_OWNER_QUALIFIED:{tid}:{t}")
                continue
            trepo, path = t.split("::", 1)
            if trepo not in valid_repos:
                errors.append(f"R16_SCOPE_REPO_INVALID:{tid}:{t}")
                continue
            if owner_repo in valid_repos and trepo != owner_repo:
                errors.append(f"R16_SCOPE_OWNER_REPO_MISMATCH:{tid}:{trepo}!={owner_repo}")
            if path.startswith(trepo + "/"):
                errors.append(f"R16_SCOPE_DUPLICATE_REPO_PREFIX:{tid}:{t}")
            if not _safe_rel(path) or path in (".", ""):
                errors.append(f"R16_SCOPE_NON_CANONICAL:{tid}:{t}")
            if path in broad or any(ch in path for ch in ("*", "<", ">")):
                errors.append(f"R16_SCOPE_BROAD_OR_PLACEHOLDER:{tid}:{t}")
            parsed_repos.add(trepo)
        has_pa = "AES-PA-ASES" in parsed_repos
        has_ckrs = "AES-CKRS" in parsed_repos
        has_aes = "AES" in parsed_repos
        if has_pa and has_ckrs:
            errors.append(f"R16_SCOPE_BOTH_CHILDREN:{tid}")
        if len(parsed_repos) > 1 or ((has_pa or has_ckrs) and has_aes):
            errors.append(f"R16_SCOPE_CHILD_AES_MIXED:{tid}")
        if not (has_pa or has_ckrs or has_aes):
            errors.append(f"R16_SCOPE_UNKNOWN_OWNER:{tid}")
        if not str(r.get("owner") or "").strip():
            errors.append(f"R16_TASK_OWNER_MISSING:{tid}")
        if not str(r.get("expected") or "").strip():
            errors.append(f"R16_TASK_EXPECTED_MISSING:{tid}")
        if not str(r.get("rollback") or "").strip():
            errors.append(f"R16_TASK_ROLLBACK_MISSING:{tid}")
        rr = root_rows.get(tid)
        if rr is None:
            errors.append(f"R16_ROOT_DAG_ROW_MISSING:{tid}")
        else:
            if str(rr.get("owner") or "").strip() != owner or str(rr.get("owner_repo") or "").strip() != owner_repo:
                errors.append(f"R16_ROOT_DAG_OWNER_DRIFT:{tid}")
            if str(rr.get("write_scope") or "").strip() != str(r.get("write_scope") or "").strip():
                errors.append(f"R16_ROOT_DAG_SCOPE_DRIFT:{tid}")
        br = bundle_rows.get(tid)
        if br is None:
            errors.append(f"R16_BUNDLE_DAG_ROW_MISSING:{tid}")
        else:
            btoks = [x.strip() for x in str(br.get("write_scope") or "").split(";") if x.strip()]
            if any("::" not in x for x in btoks) or btoks != toks:
                errors.append(f"R16_BUNDLE_DAG_SCOPE_NOT_QUALIFIED_OR_DRIFT:{tid}")
    # Every planned: test path (r15 + r16) must be claimed by at least one task
    # scope in the same repository (exact file, or a non-broad directory prefix).
    claimed: dict[str, list[str]] = {}
    for r in rows:
        tid = r.get("task_id")
        for t in [x.strip() for x in str(r.get("write_scope") or "").split(";") if x.strip()]:
            trepo, tpath = _parse_tok(t, default_repo=str(r.get("owner_repo") or "AES"))
            claimed.setdefault(trepo, []).append((tpath.rstrip("/"), tid))
    planned_paths: dict[str, list[str]] = {}
    for ac in src.get("acceptance_cases") or []:
        v = str(ac.get("verification") or "").strip()
        if not v.startswith("planned:"):
            continue
        path, err = _planned_test(v)
        if err:
            continue
        ppath = path.split("::", 1)[0]
        planned_paths.setdefault(ppath, []).append(str(ac.get("id")))
    orphan_planned: list[str] = []
    multi_owner_planned: list[str] = []
    for ppath in sorted(planned_paths):
        owners = []
        for trepo, items in claimed.items():
            if trepo not in valid_repos:
                continue
            for spath, tid in items:
                if ppath == spath or ppath.startswith(spath + "/"):
                    owners.append(f"{trepo}:{tid}")
        if not owners:
            orphan_planned.append(ppath)
            errors.append(f"PLANNED_TEST_PATH_UNOWNED:{ppath}")
        elif len(owners) > 1:
            multi_owner_planned.append(ppath)
            errors.append(f"PLANNED_TEST_PATH_MULTIPLE_OWNERS:{ppath}:{','.join(owners)}")
    # Tokens are repo-qualified (repo::path). Fall back to legacy AES/ or
    # bare repo-relative paths only for inherited rows; new rows were already
    # rejected above when unqualified. Different repositories never overlap.
    def _qual(t):
        t = str(t).strip().replace("\\", "/")
        if "::" in t:
            repo, path = t.split("::", 1)
            return repo, path.rstrip("/")
        for repo in ("AES-PA-ASES", "AES-CKRS", "AES"):
            if t == repo:
                return repo, ""
            if t.startswith(repo + "/"):
                return repo, t[len(repo) + 1:].rstrip("/")
        return "AES", t.rstrip("/")
    def _ov(a, b):
        ra, pa = _qual(a)
        rb, pb = _qual(b)
        if ra != rb:
            return False
        if pa == "" or pb == "":
            return True
        return pa == pb or pa.startswith(pb + "/") or pb.startswith(pa + "/")
    scopes = {r["task_id"]: [x.strip() for x in str(r.get("write_scope") or "").split(";") if x.strip()]
              for r in rows}
    for i, a in enumerate([r["task_id"] for r in rows if 209 <= int(r["task_id"][1:]) <= 225]):
        for b in [r["task_id"] for r in rows if 209 <= int(r["task_id"][1:]) <= 225 and r["task_id"] != a]:
            if a < b and any(_ov(x, y) for x in scopes[a] for y in scopes[b]):
                errors.append(f"R15_SCOPE_OVERLAP:{a}:{b}")
    # reachability for all new tasks (209+): overlap allowed only if ordered by DAG.
    graph = {r["task_id"]: _ids(r.get("depends_on") or "") for r in rows}
    def reach(src_id, dst_id):
        seen, stack = set(), [src_id]
        while stack:
            cur = stack.pop()
            if cur == dst_id:
                return True
            for d in graph.get(cur, []):
                if d not in seen:
                    seen.add(d)
                    stack.append(d)
        return False
    new_ids = [r["task_id"] for r in new_rows]
    for i, a in enumerate(new_ids):
        for b in new_ids[i + 1:]:
            if any(_ov(x, y) for x in scopes.get(a, []) for y in scopes.get(b, [])):
                if not (reach(a, b) or reach(b, a)):
                    errors.append(f"R16_UNORDERED_SCOPE_OVERLAP:{a}:{b}")
    prior_ids = [tid for tid in scopes if 138 <= int(tid[1:]) <= 225]
    for a in [tid for tid in new_ids if int(tid[1:]) >= 226]:
        for b in prior_ids:
            if any(_ov(x, y) for x in scopes.get(a, []) for y in scopes.get(b, [])):
                if not (reach(a, b) or reach(b, a)):
                    errors.append(f"R16_UNORDERED_PRIOR_SCOPE_OVERLAP:{a}:{b}")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "inherited_rows_checked": len(rows) - len(new_rows),
            "new_rows_checked": len(new_rows),
            "planned_test_paths_checked": len(planned_paths),
            "planned_test_paths_orphan": sorted(orphan_planned),
            "planned_test_paths_multi_owner": sorted(multi_owner_planned),
            "planned_test_paths_exactly_one_owner": not orphan_planned and not multi_owner_planned,
            "composite_owner_rejected": True,
            "owner_repo_required": True}


def _intent_check(repo: Path, r16: Path, workspace_root: Path, src: dict) -> dict:
    errors: list[str] = []
    ap = r16 / ANCHOR_FILE
    if not ap.is_file():
        return {"ok": False, "errors": ["OWNER_ANCHORS_FILE_MISSING"]}
    doc = read_json(ap)
    anchors = doc.get("owner_intent_anchors")
    if not isinstance(anchors, list) or len(anchors) < 9:
        errors.append("OWNER_ANCHORS_COUNT_INSUFFICIENT")
        anchors = []
    by_id = {}
    for a in anchors:
        if not isinstance(a, dict):
            errors.append("OWNER_ANCHOR_ROW_INVALID")
            continue
        aid = a.get("anchor_id")
        if not isinstance(aid, str) or not aid or aid in by_id:
            errors.append(f"OWNER_ANCHOR_ID_INVALID:{aid}")
            continue
        by_id[aid] = a
        if a.get("role") != "explicit" or a.get("speaker") != "Owner":
            errors.append(f"OWNER_ANCHOR_AUTHORITY_INVALID:{aid}")
        if not str(a.get("locator") or "").startswith("session:"):
            errors.append(f"OWNER_ANCHOR_LOCATOR_INVALID:{aid}")
        raw = a.get("verbatim_text")
        if not isinstance(raw, str) or not raw.strip():
            errors.append(f"OWNER_ANCHOR_TEXT_MISSING:{aid}")
        elif _sha(raw.encode("utf-8")) != a.get("redacted_text_sha256"):
            errors.append(f"OWNER_ANCHOR_REDACTED_SHA_MISMATCH:{aid}")
        for k in ("source_raw_text_sha256", "source_line_sha256", "rollout_file_sha256",
                  "source_raw_text_bytes", "line_no", "ordinal", "timestamp_utc"):
            if a.get(k) in (None, ""):
                errors.append(f"OWNER_ANCHOR_PROVENANCE_MISSING:{aid}:{k}")
    if any(a.get("anchor_id", "").startswith("O-R15") for a in anchors):
        errors.append("R15_FAKE_OWNER_ANCHOR_PRESENT")
    if doc.get("r15_synthetic_owner_marker_check", {}).get("r15_text_exactly_present_in_any_owner_anchor") is not False:
        errors.append("R15_SYNTHETIC_TEXT_NOT_REJECTED")
    # sources turns must include all anchors exactly, with role/speaker/locator/hash.
    turns = {t.get("id"): t for t in src.get("turns") or [] if isinstance(t, dict)}
    for aid, a in by_id.items():
        t = turns.get(aid)
        if t is None:
            errors.append(f"SOURCE_TURN_ANCHOR_MISSING:{aid}")
            continue
        if t.get("role") != "explicit" or t.get("speaker") != "Owner":
            errors.append(f"SOURCE_TURN_NOT_OWNER_EXPLICIT:{aid}")
        if t.get("text") != a.get("verbatim_text"):
            errors.append(f"SOURCE_TURN_TEXT_MISMATCH:{aid}")
        if t.get("sha256") != a.get("redacted_text_sha256") or t.get("locator") != a.get("locator"):
            errors.append(f"SOURCE_TURN_PROVENANCE_MISMATCH:{aid}")
        if t.get("source_raw_sha256") != a.get("source_raw_text_sha256"):
            errors.append(f"SOURCE_TURN_RAW_SHA_MISMATCH:{aid}")
    if any(str(tid).startswith("O-R15") for tid in turns):
        errors.append("SOURCE_TURN_O_R15_FAKE_OWNER_PRESENT")
    cur_ids = [aid for aid, a in by_id.items() if a.get("session_id") == "01a2a774-4b45-7ec1-a860-ef85989263eb"]
    if "O-CUR-01" not in cur_ids or len(cur_ids) < 2:
        errors.append("CURRENT_OWNER_PROMPT_ANCHOR_MISSING")
    il = src.get("intent_ledger") or {}
    if il.get("evidence_ref") != "AMBP/r16/evidence/OWNER-INTENT-ANCHORS.json":
        errors.append("INTENT_LEDGER_REF_INVALID")
    if il.get("evidence_sha256") != sha_file(ap):
        errors.append("INTENT_LEDGER_FILE_SHA_MISMATCH")
    required = set(il.get("required_anchor_ids") or [])
    if required != set(by_id):
        errors.append("INTENT_LEDGER_REQUIRED_ANCHORS_MISMATCH")
    if not {"O-CUR-01", "O-CUR-02"}.issubset(required):
        errors.append("INTENT_LEDGER_CURRENT_ANCHORS_MISSING")
    # new R16 147-156 must cite current anchors specifically.
    trace = {r.get("requirement"): r for r in src.get("requirement_traceability") or []}
    for n in range(147, 157):
        ref = str((trace.get(f"REQ-AES-{n}") or {}).get("source_refs") or "")
        if "OWNER-INTENT-ANCHORS.json#O-CUR-0" not in ref:
            errors.append(f"R16_REQ_CURRENT_ANCHOR_MISSING:REQ-AES-{n}")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "owner_anchor_count": len(by_id), "sessions": len({a.get("session_id") for a in by_id.values()}),
            "current_anchor_ids": sorted(cur_ids),
            "r15_fake_owner_absent": not any(str(tid).startswith("O-R15") for tid in turns)}


def _status_honesty(repo: Path, r16: Path, src: dict, accept_rows: list[dict]) -> dict:
    errors: list[str] = []
    new_rows = [r for r in accept_rows if int(re.sub(r"\D", "", r.get("case_id", "0") or "0")) >= 229]
    if len(new_rows) != 78:
        errors.append(f"NEW_ACCEPTANCE_COUNT:{len(new_rows)}")
    old_rows = accept_rows[:228]
    if any(r.get("status") not in ("PASS_TESTED", "DOC_CONTRACT_TESTED", "TESTED") for r in old_rows):
        errors.append("LEGACY_ACCEPTANCE_STATUS_INVALID")
    for r in new_rows:
        cid = r.get("case_id")
        if r.get("status") != "PLANNED_FOR_CONSTRUCTION":
            errors.append(f"PLANNED_AC_FALSELY_PASS:{cid}:{r.get('status')}")
        if r.get("phase") not in ("R15", "R16"):
            errors.append(f"NEW_AC_PHASE_INVALID:{cid}:{r.get('phase')}")
        node, err = _planned_test(r.get("verification", ""))
        if err:
            errors.append(f"{err}:{cid}")
        elif (repo / node.split("::", 1)[0]).exists():
            errors.append(f"PLANNED_TEST_ALREADY_EXISTS:{cid}:{node}")
    src_new = {c["id"]: c for c in src.get("acceptance_cases") or []
               if int(str(c["id"]).split("-")[-1]) >= 229}
    for cid, c in src_new.items():
        if c.get("status") != "PLANNED_FOR_CONSTRUCTION":
            errors.append(f"SOURCE_PLANNED_STATUS_INVALID:{cid}")
    # every additive requirement has exactly 3 distinct new cases: positive/negative/audit
    by_req = {}
    for c in src_new.values():
        by_req.setdefault(c.get("requirement"), []).append(c)
    for n in range(131, 157):
        rid = f"REQ-AES-{n:03d}"
        cs = by_req.get(rid, [])
        kinds = {c.get("kind") for c in cs}
        if len(cs) != 3 or kinds != {"positive", "negative", "audit"}:
            errors.append(f"REQ_AC_TRIPLET_INVALID:{rid}:{len(cs)}:{sorted(k for k in kinds if k)}")
    # no planned rows in workstream-evidence
    we = read_tsv(r16 / "WORKSTREAMS-EVIDENCE.tsv")
    if len(we) != 89 or any(r.get("status") != "IMPLEMENTED_LOCAL_TESTED" for r in we):
        errors.append("WORKSTREAM_EVIDENCE_CHANGED_OR_FALSE_PASS")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "new_planned_cases": len(new_rows), "legacy_cases": len(old_rows)}


def _scope_oracle(repo: Path, r16: Path, src: dict, accept_rows: list[dict]) -> dict:
    errors: list[str] = []
    from aes import full_scope
    spec_p = r16 / "full_scope_spec.json"
    scope_p = r16 / "full_scope/scope.json"
    oracle_p = r16 / "full_scope/oracle-lock.json"
    if not spec_p.is_file() or not scope_p.is_file() or not oracle_p.is_file():
        return {"ok": False, "errors": ["FULL_SCOPE_FILES_MISSING"]}
    spec, scope, oracle = read_json(spec_p), read_json(scope_p), read_json(oracle_p)
    try:
        errors.extend(f"full_scope.validate_scope_contract(root=repo)" + str(e) for e in full_scope.validate_scope_contract(scope, root=repo))
    except Exception as exc:  # noqa: BLE001
        errors.append(f"FULL_SCOPE_VALIDATION_ERROR:{type(exc).__name__}:{exc}")
    try:
        errors.extend(f"full_scope.validate_oracle_lock:" + str(e) for e in full_scope.validate_oracle_lock(oracle, scope))
    except Exception as exc:  # noqa: BLE001
        errors.append(f"ORACLE_VALIDATION_ERROR:{type(exc).__name__}:{exc}")
    if spec.get("scope_revision") != 14:
        errors.append(f"R16_SCOPE_REVISION:{spec.get('scope_revision')}")
    if scope.get("committed_outcome_count") != 156:
        errors.append("COMMITTED_OUTCOME_COUNT_NOT_156")
    if len(scope.get("outcomes") or []) != 26 or len(scope.get("inherited_outcomes") or []) != 130:
        errors.append("SCOPE_OUTCOME_SPLIT_NOT_26_130")
    if len(oracle.get("cases") or []) != 78:
        errors.append(f"ORACLE_CASES_NOT_78:{len(oracle.get('cases') or [])}")
    if len(spec.get("cases") or []) != 78:
        errors.append("SPEC_CASES_NOT_78")
    new_ids = {c["id"] for c in src.get("acceptance_cases") or [] if int(str(c["id"]).split("-")[-1]) >= 229}
    if {c.get("id") for c in oracle.get("cases") or []} != new_ids:
        errors.append("ORACLE_CASE_SET_MISMATCH")
    # statement and task binding from sources
    req_by = {r["id"]: r["text"] for r in src.get("requirements") or []}
    tr_by = {t["requirement"]: t for t in src.get("requirement_traceability") or []}
    for o in scope.get("outcomes") or []:
        rid = str(o.get("id", "")).replace("OUT-", "")
        if o.get("statement") != req_by.get(rid):
            errors.append(f"SCOPE_STATEMENT_MISMATCH:{rid}")
        if set(o.get("task_ids") or []) != set(_ids((tr_by.get(rid) or {}).get("tasks"))):
            errors.append(f"SCOPE_TASK_MISMATCH:{rid}")
    # r16 parent lineage / authority hash
    if scope.get("parent_scope_digest") != full_scope.scope_digest(read_json(repo / "AMBP/full_scope/scope.json")):
        errors.append("PARENT_SCOPE_DIGEST_MISMATCH")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "scope_digest": full_scope.scope_digest(scope),
            "oracle_digest": full_scope.oracle_digest(oracle),
            "outcomes_new": len(scope.get("outcomes") or []),
            "outcomes_inherited": len(scope.get("inherited_outcomes") or []),
            "oracle_cases": len(oracle.get("cases") or [])}


def _tool_governance_check(repo: Path, r16: Path, src: dict) -> dict:
    errors: list[str] = []
    from aes import governance_v1, tools_v1, v1_audit, scope_v1
    reg = read_json(r16 / "TOOLCHAIN-REGISTRY.json")
    errors.extend(f"tools.validate_registry:{e}" for e in tools_v1.validate_registry(reg))
    live_tc_p = repo / "core/toolchains/r14-toolchain.json"
    live_tc = read_json(live_tc_p) if live_tc_p.is_file() else None
    cov = tools_v1.build_coverage_receipt(reg, qualified_toolchain=live_tc, toolchain_base_dir=repo)
    checks = {
        "tool_count": (cov.get("tool_count"), EXPECTED["tools"]),
        "adr_count": (cov.get("adr_definitions_count"), EXPECTED["adr"]),
        "mandatory_consumed": (cov.get("mandatory_qualified_consumed"), 8),
        "rejected_preserved": (cov.get("r12_rejected_preserved"), True),
    }
    for k, (got, want) in checks.items():
        if got != want:
            errors.append(f"TOOL_COVERAGE:{k}:{got}")
    for k, field in (("missing_adr", "tools_missing_adr"), ("alias_collisions", "alias_collisions"),
                     ("named_union_missing", "r12_named_union_missing")):
        if cov.get(field):
            errors.append(f"TOOL_COVERAGE:{k}:{cov.get(field)}")
    # existing runtime capability audits (unchanged r14 runtime)
    e2e = v1_audit.audit_native_e2e_autonomy(repo)
    unatt = v1_audit.audit_unattended_resume(repo)
    if not e2e.get("ok"):
        errors.extend("NATIVE_E2E:" + x for x in e2e.get("blocking_findings", []))
    if not unatt.get("ok"):
        errors.extend("UNATTENDED:" + x for x in unatt.get("blocking_findings", []))
    prof = read_json(repo / "core/profiles/aes-joint.json")
    lock = read_json(repo / "core/AES.lock.json")
    thin = scope_v1.validate_thin_control_plane(prof, lock)
    if not thin.get("ok"):
        errors.extend("THIN_CONTROL:" + x for x in thin.get("errors", []))
    # Governance / CR link
    crs16 = read_tsv(r16 / "governance/R16-CHANGE-REQUESTS.tsv")
    trace = {r["requirement"]: r for r in src.get("requirement_traceability") or []}
    all_new_reqs = {f"REQ-AES-{i:03d}" for i in range(131, 157)}
    req_owner = {r.get("id"): r.get("owner") for r in src.get("requirements") or []}
    linked = set()
    for row in crs16:
        cid = row.get("cr_id")
        if row.get("status") != "OPEN_FOR_CONSTRUCTION":
            errors.append(f"R16_CR_STATUS_INVALID:{cid}")
        req = row.get("requirement")
        if req not in all_new_reqs or req in linked:
            errors.append(f"R16_CR_REQ_LINK_INVALID:{cid}:{req}")
        linked.add(req)
        tr = trace.get(req) or {}
        if set(_ids(row.get("tasks"))) != set(_ids(tr.get("tasks"))):
            errors.append(f"R16_CR_TASK_LINK_MISMATCH:{cid}")
        if set(_ids(row.get("acceptance_cases"))) != set(_ids(tr.get("acceptance_cases"))):
            errors.append(f"R16_CR_AC_LINK_MISMATCH:{cid}")
        ref = str(row.get("owner_decision_ref") or "")
        if ref != "AMBP/r16/OWNER-AUTHORIZATION-2026-12-24-r16.md" or not (repo / ref).is_file():
            errors.append(f"R16_CR_OWNER_AUTH_INVALID:{cid}")
        for key in ("owner", "closure_gate", "closure_required", "rollback"):
            if not str(row.get(key) or "").strip():
                errors.append(f"R16_CR_FIELD_MISSING:{cid}:{key}")
        cr_owner = str(row.get("owner") or "").strip()
        if cr_owner not in {"Main", "AES Owner", "PA-ASES Owner", "CKRS Owner"} or any(
                ch in cr_owner for ch in "+/&,"):
            errors.append(f"R16_CR_OWNER_NOT_SINGLE:{cid}:{cr_owner!r}")
        if req_owner.get(req) and cr_owner != req_owner.get(req):
            errors.append(f"R16_CR_OWNER_REQ_MISMATCH:{cid}:{cr_owner!r}!={req_owner.get(req)!r}")
    if linked != all_new_reqs:
        errors.append(f"R16_CR_REQ_COVERAGE:{len(linked)}")
    if len(crs16) != 26:
        errors.append(f"R16_CR_COUNT:{len(crs16)}")
    # Legacy CR register remains valid (20 closed)
    legacy_crs = governance_v1.load_cr_register(r16 / "governance/CR-REGISTER.tsv")
    if governance_v1.validate_cr_register(legacy_crs):
        errors.append("LEGACY_CR_REGISTER_INVALID")
    # Ownership map validate with existing AES validator, then check r16 additions.
    own = read_json(r16 / "governance/OWNERSHIP-ENFORCEMENT.json")
    try:
        errors.extend("OWNERSHIP:" + e for e in v1_audit.validate_ownership_map(repo, own))
    except Exception as exc:  # noqa: BLE001
        errors.append(f"OWNERSHIP_VALIDATION_ERROR:{type(exc).__name__}:{exc}")
    for cap, owner in {
        "intent_fidelity_v1": "AES-PA-ASES",
        "intent_evidence_store_v1": "AES-CKRS",
        "intent_binding_gate_v1": "AES",
    }.items():
        if (own.get("capability_owners") or {}).get(cap) != owner:
            errors.append(f"R16_OWNERSHIP_CAPABILITY_MISSING:{cap}:{owner}")
    weight = governance_v1.compute_governance_overhead(
        requirement_count=EXPECTED["requirements"], cr_count=len(crs16),
        named_workstreams=EXPECTED["named_workstreams"],
        tool_count=cov.get("tool_count"), gate_count=11,
        alias_disposition_conflicts=len(cov.get("alias_collisions") or []),
        tools_missing_adr=len(cov.get("tools_missing_adr") or []),
    )
    if weight.get("flags"):
        errors.extend("GOV_WEIGHT:" + f for f in weight["flags"])
    # decision records: AI proposal never mandatory expected; required states only
    dr_p = r16 / "governance/R16-DECISION-RECORDS.json"
    dr = read_json(dr_p) if dr_p.is_file() else {}
    decisions = dr.get("decisions") if isinstance(dr, dict) else None
    if not isinstance(decisions, list) or not decisions:
        errors.append("R16_DECISION_RECORDS_MISSING")
    else:
        for d in decisions:
            if not isinstance(d, dict) or not d.get("decision_id") or not d.get("question") or not d.get("chosen"):
                errors.append("R16_DECISION_ROW_INVALID")
                continue
            if d.get("state") not in ("OWNER_APPROVED", "FROZEN_CANDIDATE", "PROPOSED"):
                errors.append(f"R16_DECISION_STATE_INVALID:{d.get('decision_id')}")
            if d.get("authority") not in ("OWNER", "OWNER_DELEGATED", "AI_PROPOSAL", "HISTORICAL"):
                errors.append(f"R16_DECISION_AUTHORITY_INVALID:{d.get('decision_id')}")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "tool_count": cov.get("tool_count"), "mandatory_consumed": cov.get("mandatory_qualified_consumed"),
            "r16_crs": len(crs16), "governance_weight": weight.get("metrics"),
            "native_e2e_ok": bool(e2e.get("ok")), "unattended_ok": bool(unatt.get("ok"))}


def validate(root: str | Path = ".", r16_dir: str | Path | None = None,
             r14_dir: str | Path | None = None) -> dict:
    repo = Path(root).resolve()
    r16 = Path(r16_dir).resolve() if r16_dir else repo / "AMBP/r16"
    r14 = Path(r14_dir).resolve() if r14_dir else repo / "AMBP/r14"
    workspace_root = repo.parents[2] if len(repo.parents) > 2 else repo.parent
    if str(repo / "src") not in sys.path:
        sys.path.insert(0, str(repo / "src"))
    errors: list[str] = []
    checks = {}
    try:
        src = read_json(r16 / "sources.json")
        d14 = read_json(repo / "AMBP/sources.json")
        accept_rows = read_tsv(r16 / "acceptance/cases.tsv")
        trace_rows = read_tsv(r16 / "TRACEABILITY.tsv")
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "errors": [f"R16_INPUT_LOAD_ERROR:{type(exc).__name__}:{exc}"], "checks": {}}
    checks["bundle"] = _bundle_check(repo, r16, src)
    checks["lineage_and_counts"] = _lineage_and_counts(repo, r16, r14, src, d14, accept_rows, trace_rows)
    checks["source_reverse"] = _source_reverse(repo, r16, workspace_root, src, accept_rows, trace_rows)
    checks["scope_and_ownership"] = _scope_check(repo, r16, src)
    checks["intent_fidelity"] = _intent_check(repo, r16, workspace_root, src)
    checks["status_honesty"] = _status_honesty(repo, r16, src, accept_rows)
    try:
        checks["scope_oracle_contract"] = _scope_oracle(repo, r16, src, accept_rows)
    except Exception as exc:  # noqa: BLE001
        checks["scope_oracle_contract"] = {"ok": False, "errors": [f"EXCEPTION:{type(exc).__name__}:{exc}"]}
    try:
        checks["tool_governance_anti_degradation"] = _tool_governance_check(repo, r16, src)
    except Exception as exc:  # noqa: BLE001
        checks["tool_governance_anti_degradation"] = {"ok": False, "errors": [f"EXCEPTION:{type(exc).__name__}:{exc}"]}
    for name, rec in checks.items():
        if not rec.get("ok"):
            errors.extend(f"{name}:{e}" for e in rec.get("errors", []))
    out = {
        "schema_version": 1,
        "kind": "AES_AMBP_R16_SELF_CHECK",
        "ok": not errors,
        "status": "PASS" if not errors else "FAIL_CLOSED",
        "revision": src.get("revision"),
        "expected_counts": EXPECTED,
        "checks": checks,
        "errors": sorted(set(errors)),
        "claim_ceiling": CLAIM,
        "host_authenticity_verified": False,
        "construction_baseline_note": "All new additive acceptance cases remain PLANNED_FOR_CONSTRUCTION; this is AMBP validation, not product implementation evidence.",
    }
    out["receipt_digest"] = digest(out)
    return out


def _copy_r16(repo: Path, r16: Path, td: Path) -> tuple[Path, Path]:
    dest = td / "r16"
    shutil.copytree(r16, dest)
    return repo, dest


def _mutate_bundle_drop(d: Path):
    (d / "bundle/packs/03-architecture-contracts.md").unlink()


def _mutate_bundle_digest(d: Path):
    p = d / "bundle/bundle.json"
    b = read_json(p); b["bundle_digest"] = "0" * 64; write_json(p, b)


def _mutate_bundle_hold(d: Path):
    p = d / "bundle/bundle.json"
    b = read_json(p); b["scope_state"] = "HOLD"; write_json(p, b)


def _mutate_drop_trace(d: Path):
    p = d / "sources.json"; s = read_json(p)
    s["requirement_traceability"] = [r for r in s["requirement_traceability"] if r["requirement"] != "REQ-AES-156"]
    write_json(p, s)


def _mutate_unknown_task(d: Path):
    p = d / "sources.json"; s = read_json(p)
    for r in s["requirement_traceability"]:
        if r["requirement"] == "REQ-AES-156":
            r["tasks"] = r["tasks"] + ",T999"
    write_json(p, s)


def _mutate_legacy_text(d: Path):
    p = d / "sources.json"; s = read_json(p)
    s["requirements"][0]["text"] = "TAMPERED LEGACY REQUIREMENT"
    write_json(p, s)


def _mutate_fake_pass(d: Path):
    p = d / "acceptance/cases.tsv"
    text = p.read_text(encoding="utf-8")
    text = text.replace("AC-AES-229\tR15\tREQ-AES-131", "AC-AES-229\tR15\tREQ-AES-131", 1)
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if ln.startswith("AC-AES-229\t"):
            cols = ln.split("\t"); cols[-1] = "PASS_TESTED"; lines[i] = "\t".join(cols)
            break
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _mutate_fake_owner(d: Path):
    p = d / ANCHOR_FILE; doc = read_json(p)
    doc["owner_intent_anchors"] = [a for a in doc["owner_intent_anchors"] if a.get("anchor_id") != "O-CUR-01"]
    write_json(p, doc)


def _mutate_mixed_scope(d: Path):
    p = d / "sources.json"; s = read_json(p)
    for t in s["dag"]:
        if t["task_id"] == "T226":
            t["write_scope"] += ";AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py"
    write_json(p, s)


def _mutate_broad_scope(d: Path):
    p = d / "sources.json"; s = read_json(p)
    for t in s["dag"]:
        if t["task_id"] == "T226":
            t["write_scope"] = "AES-PA-ASES"
    write_json(p, s)


def _mutate_missing_cr(d: Path):
    p = d / "governance/R16-CHANGE-REQUESTS.tsv"
    lines = p.read_text(encoding="utf-8").splitlines()
    p.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")


def _mutate_r14_manifest(d: Path):
    p = d / "evidence/R14-BASELINE-MANIFEST.json"; m = read_json(p)
    m["files"][0]["sha256"] = "0" * 64
    write_json(p, m)


def _write_tsv(p: Path, rows: list[dict], fields: list[str]) -> None:
    with p.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def _edit_source_task(d: Path, tid: str, edit) -> None:
    p = d / "sources.json"
    s = read_json(p)
    for t in s["dag"]:
        if t.get("task_id") == tid:
            edit(t)
    write_json(p, s)


def _edit_dag_rows(path: Path, tid: str, edit) -> None:
    rows = read_tsv(path)
    fields = list(rows[0].keys())
    for r in rows:
        if r.get("task_id") == tid:
            edit(r)
    _write_tsv(path, rows, fields)


def _replace_scope_token(d: Path, tid: str, old: str, new: str | None) -> None:
    def edit(row: dict) -> None:
        toks = [x.strip() for x in str(row.get("write_scope") or "").split(";") if x.strip()]
        out = []
        for x in toks:
            if x == old:
                if new is not None:
                    out.append(new)
            else:
                out.append(x)
        row["write_scope"] = ";".join(out)

    _edit_source_task(d, tid, edit)
    _edit_dag_rows(d / "dag.tsv", tid, edit)
    _edit_dag_rows(d / "bundle/dag.tsv", tid, edit)


def _mutate_composite_owner(d: Path):
    def edit(row: dict):
        row["owner"] = "PA-ASES Owner+Main"
    _edit_source_task(d, "T226", edit)
    _edit_dag_rows(d / "dag.tsv", "T226", edit)


def _mutate_missing_owner_repo(d: Path):
    def edit(row: dict):
        row["owner_repo"] = ""
    _edit_source_task(d, "T226", edit)
    _edit_dag_rows(d / "dag.tsv", "T226", edit)


def _mutate_prefixed_child_path(d: Path):
    _replace_scope_token(
        d, "T226", "AES-PA-ASES::src/pa_ases/oirp_v1.py",
        "AES-PA-ASES/src/pa_ases/oirp_v1.py")


def _mutate_unqualified_scope(d: Path):
    _replace_scope_token(
        d, "T226", "AES-PA-ASES::src/pa_ases/oirp_v1.py",
        "src/pa_ases/oirp_v1.py")


def _mutate_duplicate_repo_prefix(d: Path):
    _replace_scope_token(
        d, "T226", "AES-PA-ASES::src/pa_ases/oirp_v1.py",
        "AES-PA-ASES::AES-PA-ASES/src/pa_ases/oirp_v1.py")


def _mutate_orphan_planned_test(d: Path):
    _replace_scope_token(
        d, "T235", "AES::v1/tests/test_ambp_r16_final_audit.py", None)


def _append_scope_token(d: Path, tid: str, token: str) -> None:
    def edit(row: dict) -> None:
        cur = str(row.get("write_scope") or "").strip()
        row["write_scope"] = (cur + ";" + token) if cur else token

    _edit_source_task(d, tid, edit)
    _edit_dag_rows(d / "dag.tsv", tid, edit)
    _edit_dag_rows(d / "bundle/dag.tsv", tid, edit)


def _mutate_multi_owner_planned_test(d: Path):
    _append_scope_token(d, "T235", "AES::v1/tests/test_req_136_positive.py")


def _set_cr_owner(d: Path, cr_id: str, owner: str) -> None:
    p = d / "governance/R16-CHANGE-REQUESTS.tsv"
    rows = read_tsv(p)
    fields = list(rows[0].keys())
    for r in rows:
        if r.get("cr_id") == cr_id:
            r["owner"] = owner
    _write_tsv(p, rows, fields)


def _mutate_cr_composite_owner(d: Path):
    _set_cr_owner(d, "CR-R16-17", "PA-ASES Owner+Main")


def _mutate_cr_owner_req_mismatch(d: Path):
    _set_cr_owner(d, "CR-R16-17", "AES Owner")


NEGATIVE_MUTANTS = {
    "bundle_drop_member": _mutate_bundle_drop,
    "bundle_tamper_digest": _mutate_bundle_digest,
    "bundle_scope_hold": _mutate_bundle_hold,
    "drop_new_trace": _mutate_drop_trace,
    "unknown_task_ref": _mutate_unknown_task,
    "legacy_req_text_changed": _mutate_legacy_text,
    "planned_ac_marked_pass": _mutate_fake_pass,
    "current_owner_anchor_removed": _mutate_fake_owner,
    "mixed_child_scope": _mutate_mixed_scope,
    "broad_scope": _mutate_broad_scope,
    "missing_r16_cr": _mutate_missing_cr,
    "r14_manifest_tamper": _mutate_r14_manifest,
    "composite_owner": _mutate_composite_owner,
    "missing_owner_repo": _mutate_missing_owner_repo,
    "prefixed_child_path": _mutate_prefixed_child_path,
    "unqualified_scope": _mutate_unqualified_scope,
    "duplicate_repo_prefix": _mutate_duplicate_repo_prefix,
    "orphan_planned_test": _mutate_orphan_planned_test,
    "multi_owner_planned_test": _mutate_multi_owner_planned_test,
    "cr_composite_owner": _mutate_cr_composite_owner,
    "cr_owner_req_mismatch": _mutate_cr_owner_req_mismatch,
}


def run_negative_tests(root: str | Path = ".", r16_dir: str | Path | None = None) -> dict:
    repo = Path(root).resolve()
    r16 = Path(r16_dir).resolve() if r16_dir else repo / "AMBP/r16"
    # Baseline positive signal before mutation: don't run full validator repeatedly perhaps.
    cases = {}
    with tempfile.TemporaryDirectory(prefix="aes-r16-neg-") as td:
        td = Path(td)
        for name, fn in NEGATIVE_MUTANTS.items():
            repo2, d2 = _copy_r16(repo, r16, td / name)
            fn(d2)
            res = validate(repo2, d2)
            cases[name] = {
                "rejected": res.get("ok") is False,
                "error_count": len(res.get("errors", [])),
                "sample_errors": res.get("errors", [])[:4],
            }
    ok = all(v["rejected"] for v in cases.values())
    out = {
        "schema_version": 1, "kind": "AES_AMBP_R16_NEGATIVE_TESTS",
        "ok": ok, "status": "PASS" if ok else "FAIL_CLOSED",
        "mutant_count": len(cases), "all_rejected": ok, "cases": cases,
        "claim_ceiling": CLAIM, "host_authenticity_verified": False,
    }
    out["receipt_digest"] = digest(out)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(REPO_FROM_FILE))
    ap.add_argument("--r16-dir", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--negative-tests", action="store_true")
    args = ap.parse_args()
    repo = Path(args.root).resolve()
    if args.negative_tests:
        res = run_negative_tests(repo, args.r16_dir)
    else:
        res = validate(repo, args.r16_dir)
    if args.out:
        write_json(Path(args.out), res)
    print(json.dumps({
        "ok": res.get("ok"), "status": res.get("status"),
        "kind": res.get("kind"), "error_count": len(res.get("errors", [])),
        "errors": res.get("errors", [])[:12],
        "out": args.out, "receipt_digest": res.get("receipt_digest"),
    }, ensure_ascii=False, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
