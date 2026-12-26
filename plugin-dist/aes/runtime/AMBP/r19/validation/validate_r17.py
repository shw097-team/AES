"""AMBP r17 construction-baseline validator (TEST_ENV_ONLY).

Run from the AES repo root:
  python -B AMBP/r17/validation/validate_r17.py --root . --out AMBP/r17/evidence/R17-SELF-CHECK.json
  python -B AMBP/r17/validation/validate_r17.py --root . --negative-tests --out AMBP/r17/evidence/R17-NEGATIVE-TESTS.json

This validates an additive construction baseline. New r17/r15 acceptance cases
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
    "requirements": 159, "dag": 238, "acceptance": 315, "acceptance_source": 315,
    "legacy_requirements": 130, "legacy_dag": 208, "legacy_acceptance": 228,
    "r16_requirements": 156, "r16_dag": 235, "r16_acceptance": 306,
    "additive_requirements": 29, "additive_dag": 30, "additive_acceptance": 87,
    "r17_additive_requirements": 3, "r17_additive_dag": 3, "r17_additive_acceptance": 9,
    "planned_product_acceptance": 78, "r17_blueprint_acceptance": 9,
    "tools": 229, "adr": 30, "named_workstreams": 78, "workstream_rows": 89,
    "legacy_crs": 20, "construction_crs": 29, "r16_construction_crs": 26,
    "r17_construction_crs": 3,
}
R14_TREE_DIGEST = "4810d96279cd1f74201db01e38ba4cb9622ac0ba68668bf7a33040340be5867f"
R16_TREE_DIGEST = "17e7077e768fa0b9c474cbd24cfc5617e998474af0d9100c1b0e06a2962c1ba1"
ANCHOR_FILE_SHA256 = "e9f21354f6e752d64009791067cc17676bdceaa9eae4883fa470dae27f12fed0"
R17_REVISION = "2026.12.25-r17-fullstack-audit-remediated-construction"
R17_AC_FIRST = 307
BUNDLE_FILE_PINS = {'bundle/bundle.json': 'f1fd47aeb9d361094c252c64625be7fb1c5d0ea89df525db7ef425bea71aad38', 'bundle/dag.tsv': '7126e3c422202ec9576791527e3984fd826515d3b281a64e9c536e560be0bd17', 'bundle/discovery.json': '0812ac11ed48c8249d7998b19fc80b444d1c288b9fbf72027e9f53b529534837', 'bundle/packs/01-intent-outcomes.md': '83e88e8c59e60f1ee6659e8644cc578fc97a7989a6b94523f2ee2c8cf350519f', 'bundle/packs/02-domain-requirements.md': '9d49b0f3beaf573be75170502923a8cd333cf8e58d09f45c2c0ec2230fde0dd2', 'bundle/packs/03-architecture-contracts.md': 'e3b30e8bdd3ae8ba1472aa7e9ba9761ccd606528e6b3333fb46f2964f8704eb7', 'bundle/packs/04-implementation-verification.md': '4c20d9d21b890a912ca603890d56812c629c58c1fe685bcea3d65e8cf34d82f8'}

REVISION = "2026.12.25-r17-fullstack-audit-remediated-construction"
CLAIM = "TEST_ENV_ONLY"
ANCHOR_FILE = "evidence/OWNER-INTENT-ANCHORS.json"
SOURCE_MANIFEST = "evidence/R17-SOURCE-MANIFEST.json"


def _workspace_root(repo: Path) -> Path:
    """Locate the workspace root without assuming a worktree depth."""
    import os
    override = os.environ.get("AES_WORKSPACE_ROOT")
    if override:
        p = Path(override).resolve()
        if p.is_dir():
            return p
    for candidate in [repo.parent, *repo.parents]:
        if (candidate / "research").is_dir() and (candidate / "source").is_dir():
            return candidate
    return repo.parent


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file_bytes(data: bytes) -> str:
    return _sha(data)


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


def _tree_digest(root: Path) -> tuple[str, int]:
    h = hashlib.sha256()
    files = [p for p in root.rglob("*") if p.is_file()
             and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts]
    for p in sorted(files):
        h.update(p.relative_to(root).as_posix().encode("utf-8"))
        h.update(b"\0")
        h.update(hashlib.sha256(p.read_bytes()).digest())
        h.update(b"\n")
    return h.hexdigest(), len(files)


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


def _bundle_check(repo: Path, r17: Path, src: dict) -> dict:
    errors: list[str] = []
    bdir = r17 / "bundle"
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
    if bundle.get("revision") != src.get("revision") or bundle.get("revision") != R17_REVISION:
        errors.append("BUNDLE_REVISION_MISMATCH")
    for field in ("mission_id", "base_ref", "target_ref", "acceptance_ref", "scope_ref"):
        if bundle.get(field) != src.get(field):
            errors.append(f"BUNDLE_METADATA_DRIFT:{field}")
    if bundle.get("scope_state") != "OPEN":
        errors.append("BUNDLE_SCOPE_HOLD_OR_MISSING")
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
    for rel, want_sha in BUNDLE_FILE_PINS.items():
        p = r17 / rel
        if not p.is_file() or sha_file(p) != want_sha:
            errors.append(f"BUNDLE_PINNED_BYTES_MISMATCH:{rel}")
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
    root_dag = read_tsv(r17 / "dag.tsv") if (r17 / "dag.tsv").is_file() else []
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


def _lineage_and_counts(repo: Path, r17: Path, r14: Path, src: dict, d14: dict, d16: dict,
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
                     ("acceptance", counts["acceptance"]), ("acceptance_source", counts["acceptance_source"])):
        if val != EXPECTED[key]:
            errors.append(f"COUNT_MISMATCH:{key}:{val}!={EXPECTED[key]}")
    if counts["trace"] != EXPECTED["requirements"]:
        errors.append(f"TRACE_COUNT:{counts['trace']}")
    for field, want in (
        ("revision", R17_REVISION),
        ("mission_id", "AES"),
        ("acceptance_ref", "AMBP/r17/acceptance/cases.tsv"),
        ("target_ref", "refs/heads/ambp-r17-20261225"),
        ("authorization_ref", "AMBP/r17/OWNER-AUTHORIZATION-2026-12-25-r17.md"),
    ):
        if src.get(field) != want:
            errors.append(f"SOURCES_{field.upper()}_INVALID")

    # External immutable tree pins: self-consistent regenerated manifests cannot bypass.
    for label, path, want_tree, want_count in (
        ("R14", repo / "AMBP/r14", R14_TREE_DIGEST, 34),
        ("R16", repo / "AMBP/r16", R16_TREE_DIGEST, 84),
    ):
        got_tree, got_count = _tree_digest(path)
        if got_tree != want_tree or got_count != want_count:
            errors.append(f"{label}_TREE_PIN_MISMATCH:{got_tree[:12]}:{got_count}!={want_tree[:12]}:{want_count}")
    for label in ("R14", "R16"):
        mp = r17 / f"evidence/{label}-BASELINE-MANIFEST.json"
        if not mp.is_file():
            errors.append(f"{label}_BASELINE_MANIFEST_MISSING")
        else:
            man = read_json(mp)
            want_tree = R14_TREE_DIGEST if label == "R14" else R16_TREE_DIGEST
            if man.get("tree_digest") != want_tree or man.get("file_count") not in (34, 84):
                errors.append(f"{label}_BASELINE_MANIFEST_PIN_MISMATCH")

    # Exact ancestry: r14 prefix inside r16, and immutable r16 prefix inside r17.
    for key, field in (("requirements", "id"), ("dag", "task_id"), ("acceptance_cases", "id")):
        old = d14.get(key) or []
        r16_arr = d16.get(key) or []
        cur = src.get(key) or []
        if r16_arr[:len(old)] != old:
            errors.append(f"R16_ANCESTRY_R14_{key.upper()}_CHANGED")
        if key == "dag":
            amendments = src.get("r17_dag_amendments") or {}
            if len(cur) < len(r16_arr):
                errors.append("LEGACY_DAG_CHANGED")
            else:
                for old_row, cur_row in zip(r16_arr, cur):
                    tid = old_row.get("task_id")
                    if cur_row == old_row:
                        continue
                    want = dict(old_row)
                    if tid in amendments:
                        want["depends_on"] = amendments[tid].get("new_depends_on")
                    if cur_row != want:
                        errors.append(f"LEGACY_DAG_UNDECLARED_AMENDMENT:{tid}")
        elif cur[:len(r16_arr)] != r16_arr:
            errors.append(f"LEGACY_{key.upper()}_CHANGED")
    if (src.get("requirement_traceability") or [])[:156] != (d16.get("requirement_traceability") or []):
        errors.append("R16_TRACEABILITY_PREFIX_CHANGED")
    if (src.get("non_goals") or [])[:len(d16.get("non_goals") or [])] != (d16.get("non_goals") or []):
        errors.append("LEGACY_NON_GOALS_CHANGED")

    # r12 106 requirement lineage.
    r12s_p = r17 / "evidence/R12-LINEAGE.json"
    if not r12s_p.is_file():
        errors.append("R12_LINEAGE_MISSING")
    else:
        r12line = read_json(r12s_p)
        r12_reqs = r12line.get("requirements") or []
        by17 = {r["id"]: r.get("text") for r in reqs}
        if len(r12_reqs) != 106 or any(by17.get(r["id"]) != r.get("text") for r in r12_reqs):
            errors.append("R12_LINEAGE_CHANGED")

    old_ac = read_tsv(r14 / "acceptance/cases.tsv")
    if accept_rows[:len(old_ac)] != old_ac:
        errors.append("LEGACY_ACCEPTANCE_TSV_CHANGED")
    r16_ac = read_tsv(repo / "AMBP/r16/acceptance/cases.tsv")
    if accept_rows[:len(r16_ac)] != r16_ac:
        errors.append("R16_ACCEPTANCE_TSV_PREFIX_CHANGED")

    req_ids = [r.get("id") for r in reqs]
    if len(req_ids) != len(set(req_ids)) or req_ids != [f"REQ-AES-{i:03d}" for i in range(1, 160)]:
        errors.append("REQUIREMENT_ID_SET_INVALID")
    dag_ids = [d.get("task_id") for d in dag]
    if len(dag_ids) != len(set(dag_ids)) or dag_ids != [f"T{i:02d}" for i in range(1, 239)]:
        errors.append("DAG_ID_SET_INVALID")
    ac_ids = [c.get("id") for c in acs]
    expected_ac = ([f"AC-AES-{i:02d}" if i < 100 else f"AC-AES-{i}" for i in range(1, 100)] +
                   [f"AC-AES-{i}" for i in range(100, 316)])
    if len(ac_ids) != len(set(ac_ids)) or ac_ids != expected_ac:
        errors.append("AC_ID_SEQUENCE_INVALID")
    lin = src.get("lineage") or {}
    if lin.get("parent_revision") != d16.get("revision") or lin.get("parent_tree_digest") != R16_TREE_DIGEST:
        errors.append("R17_LINEAGE_PARENT_MISMATCH")
    return {
        "ok": not errors, "errors": sorted(set(errors)), "counts": counts,
        "legacy_preserved": not any(e.startswith("LEGACY_") or e.startswith("R16_") for e in errors),
        "immutable_trees": {"r14": R14_TREE_DIGEST, "r16": R16_TREE_DIGEST},
    }


def _ref_exists(repo: Path, r17: Path, workspace_root: Path, ref: str) -> bool:
    raw = str(ref or "").strip()
    if not raw or raw.startswith(("/", "\\")):
        return False
    base, _, frag = raw.partition("#")
    base = base.strip().replace("\\", "/")
    if not _safe_rel(base):
        return False
    if base.startswith("AMBP/r17/"):
        p = r17 / base[len("AMBP/r17/"):]
    elif base.startswith("AES/"):
        p = repo / base[4:]
    elif base.startswith(("source/", "research/")):
        p = workspace_root / base
    else:
        p = repo / base
    if not p.is_file():
        return False
    if frag and base.endswith("OWNER-INTENT-ANCHORS.json"):
        doc = read_json(p)
        return frag in {a.get("anchor_id") for a in doc.get("owner_intent_anchors") or []}
    return True


def _source_reverse(repo: Path, r17: Path, workspace_root: Path, src: dict,
                    accept_rows: list[dict], trace_rows: list[dict]) -> dict:
    errors: list[str] = []
    reqs = {r["id"]: r for r in src.get("requirements") or []}
    cases = {c["id"]: c for c in src.get("acceptance_cases") or []}
    tasks_arr = src.get("dag") or []
    tasks = {d["task_id"] for d in tasks_arr}
    trace = {r.get("requirement"): r for r in src.get("requirement_traceability") or []}
    if set(trace) != set(reqs) or len(trace_rows) != len(reqs) or len(trace) != len(src.get("requirement_traceability") or []):
        errors.append("TRACE_REQUIREMENT_COVERAGE_MISMATCH")
    # Authoritative requirement mappings from task.requirement_refs and AC.requirement.
    d16 = read_json(repo / "AMBP/r16/sources.json")
    trace16 = {r.get("requirement"): r for r in d16.get("requirement_traceability") or []}
    task_map: dict[str, set[str]] = {rid: set() for rid in reqs}
    explicit_task_ids: set[str] = set()
    for t in tasks_arr:
        refs = _ids(t.get("requirement_refs") or "")
        if refs:
            explicit_task_ids.add(t.get("task_id"))
        for rid in refs:
            if rid not in task_map:
                errors.append(f"TASK_UNKNOWN_REQUIREMENT:{t.get('task_id')}:{rid}")
            else:
                task_map[rid].add(t.get("task_id"))
    ac_map: dict[str, set[str]] = {rid: set() for rid in reqs}
    for cid, c in cases.items():
        for rid in _ids(c.get("requirement") or ""):
            if rid not in ac_map:
                errors.append(f"AC_UNKNOWN_REQUIREMENT:{cid}:{rid}")
            else:
                ac_map[rid].add(cid)
    task_union, ac_union = set(), set()
    unresolved: list[str] = []
    for rid, row in trace.items():
        tids = set(_ids(row.get("tasks")))
        cids = set(_ids(row.get("acceptance_cases")))
        task_union.update(tids)
        ac_union.update(cids)
        nrid = int(str(rid).split("-")[-1])
        want_tids = set(_ids((trace16.get(rid) or {}).get("tasks"))) if nrid <= 156 else task_map.get(rid, set())
        if tids != want_tids:
            errors.append(f"TRACE_TASK_MAPPING_MISMATCH:{rid}:{sorted(tids)}!={sorted(task_map.get(rid, set()))}")
        if cids != ac_map.get(rid, set()):
            errors.append(f"TRACE_AC_MAPPING_MISMATCH:{rid}:{sorted(cids)}!={sorted(ac_map.get(rid, set()))}")
        for t in tids:
            if t not in tasks:
                errors.append(f"TRACE_UNKNOWN_TASK:{rid}:{t}")
        for c in cids:
            if c not in cases:
                errors.append(f"TRACE_UNKNOWN_CASE:{rid}:{c}")
        for ref in [x.strip() for x in str(row.get("source_refs") or "").split(";") if x.strip()]:
            if ref.startswith("sources.json "):
                refs = [x.strip() for x in ref[len("sources.json "):].split("/") if x.strip()]
                if all(any(t.get("id") == x for t in (src.get("turns") or [])) for x in refs):
                    continue
            if not _ref_exists(repo, r17, workspace_root, ref):
                unresolved.append(ref)
        n = nrid
        if 131 <= n <= 156:
            if "OWNER-INTENT-ANCHORS.json#O-" not in str(row.get("source_refs") or ""):
                errors.append(f"R16_REQ_OWNER_ANCHOR_MISSING:{rid}")
            if "AMBP/r16/evidence/" not in str(row.get("source_refs") or ""):
                errors.append(f"R16_REQ_EVIDENCE_MISSING:{rid}")
        if n >= 157:
            if "OWNER-INTENT-ANCHORS.json#O-R17-01" not in str(row.get("source_refs") or ""):
                errors.append(f"R17_REQ_CURRENT_OWNER_ANCHOR_MISSING:{rid}")
            if "AMBP/r17/evidence/" not in str(row.get("source_refs") or ""):
                errors.append(f"R17_REQ_EVIDENCE_MISSING:{rid}")
    if task_union != tasks:
        errors.append("TRACE_TASK_UNION_MISMATCH")
    if ac_union != set(cases):
        errors.append("TRACE_AC_UNION_MISMATCH")

    # Exact TSV/source parity for every acceptance field (not only id/requirement).
    tsv_ids = {r.get("case_id") for r in accept_rows}
    if len(accept_rows) != len(tsv_ids) or tsv_ids != set(cases):
        errors.append("ACCEPTANCE_TSV_SOURCE_MISMATCH")
    by_case_tsv = {r.get("case_id"): r for r in accept_rows}
    for cid, c in cases.items():
        row = by_case_tsv.get(cid)
        if row is None:
            continue
        fields = [("requirement", "requirement"), ("expected", "expected"),
                  ("verification", "verification")]
        if int(str(cid).split("-")[-1]) >= 229:
            fields += [("status", "status")]
        for src_key, tsv_key in fields:
            if str(row.get(tsv_key) or "") != str(c.get(src_key) or ""):
                errors.append(f"ACCEPTANCE_FIELD_DRIFT:{cid}:{tsv_key}")
        if int(str(cid).split("-")[-1]) >= 229 and str(row.get("phase") or "") != str(c.get("phase") or ""):
            errors.append(f"ACCEPTANCE_FIELD_DRIFT:{cid}:phase")
    # Trace TSV must equal sources trace exactly.
    tsv_trace = {r.get("requirement"): r for r in trace_rows}
    for rid, row in trace.items():
        tr = tsv_trace.get(rid)
        if not tr:
            continue
        for k in ("tasks", "acceptance_cases", "source_refs", "workstreams"):
            a = ",".join(sorted(_ids(row.get(k)))) if k in ("tasks", "acceptance_cases", "workstreams") else str(row.get(k) or "")
            b = ",".join(sorted(_ids(tr.get(k)))) if k in ("tasks", "acceptance_cases", "workstreams") else str(tr.get(k) or "")
            if a != b:
                errors.append(f"TRACE_TSV_SOURCE_DRIFT:{rid}:{k}")
    if unresolved:
        errors.append("UNRESOLVED_SOURCE_REFS:" + ",".join(sorted(set(unresolved))[:8]))
    return {"ok": not errors, "errors": sorted(set(errors)),
            "trace_rows": len(trace), "tasks_covered": len(task_union),
            "cases_covered": len(ac_union), "unresolved_refs": sorted(set(unresolved))[:20]}


def _scope_check(repo: Path, r17: Path, src: dict) -> dict:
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
    root_rows = {r.get("task_id"): r for r in read_tsv(r17 / "dag.tsv")} if (r17 / "dag.tsv").is_file() else {}
    bundle_rows = {r.get("task_id"): r for r in (read_tsv(r17 / "bundle/dag.tsv") if (r17 / "bundle/dag.tsv").is_file() else [])}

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
            errors.append(f"R17_OWNER_COMPOSITE_OR_INVALID:{tid}:{owner!r}")
        if owner_repo not in valid_repos:
            errors.append(f"R17_OWNER_REPO_MISSING_OR_INVALID:{tid}:{owner_repo!r}")
        if not toks:
            errors.append(f"R17_SCOPE_EMPTY:{tid}")
            continue
        if len(toks) != len(set(toks)):
            errors.append(f"R17_SCOPE_DUPLICATE:{tid}")
        if any(t in broad or "*" in t or "<" in t or ">" in t for t in toks):
            errors.append(f"R17_SCOPE_BROAD_OR_PLACEHOLDER:{tid}")
        parsed_repos: set[str] = set()
        for t in toks:
            if "::" not in t:
                errors.append(f"R17_SCOPE_NOT_OWNER_QUALIFIED:{tid}:{t}")
                continue
            trepo, path = t.split("::", 1)
            if trepo not in valid_repos:
                errors.append(f"R17_SCOPE_REPO_INVALID:{tid}:{t}")
                continue
            if owner_repo in valid_repos and trepo != owner_repo:
                errors.append(f"R17_SCOPE_OWNER_REPO_MISMATCH:{tid}:{trepo}!={owner_repo}")
            if path.startswith(trepo + "/"):
                errors.append(f"R17_SCOPE_DUPLICATE_REPO_PREFIX:{tid}:{t}")
            if not _safe_rel(path) or path in (".", ""):
                errors.append(f"R17_SCOPE_NON_CANONICAL:{tid}:{t}")
            if path in broad or any(ch in path for ch in ("*", "<", ">")):
                errors.append(f"R17_SCOPE_BROAD_OR_PLACEHOLDER:{tid}:{t}")
            parsed_repos.add(trepo)
        has_pa = "AES-PA-ASES" in parsed_repos
        has_ckrs = "AES-CKRS" in parsed_repos
        has_aes = "AES" in parsed_repos
        if has_pa and has_ckrs:
            errors.append(f"R17_SCOPE_BOTH_CHILDREN:{tid}")
        if len(parsed_repos) > 1 or ((has_pa or has_ckrs) and has_aes):
            errors.append(f"R17_SCOPE_CHILD_AES_MIXED:{tid}")
        if not (has_pa or has_ckrs or has_aes):
            errors.append(f"R17_SCOPE_UNKNOWN_OWNER:{tid}")
        if not str(r.get("owner") or "").strip():
            errors.append(f"R17_TASK_OWNER_MISSING:{tid}")
        if not str(r.get("expected") or "").strip():
            errors.append(f"R17_TASK_EXPECTED_MISSING:{tid}")
        if not str(r.get("rollback") or "").strip():
            errors.append(f"R17_TASK_ROLLBACK_MISSING:{tid}")
        rr = root_rows.get(tid)
        if rr is None:
            errors.append(f"R17_ROOT_DAG_ROW_MISSING:{tid}")
        else:
            if str(rr.get("owner") or "").strip() != owner or str(rr.get("owner_repo") or "").strip() != owner_repo:
                errors.append(f"R17_ROOT_DAG_OWNER_DRIFT:{tid}")
            if str(rr.get("write_scope") or "").strip() != str(r.get("write_scope") or "").strip():
                errors.append(f"R17_ROOT_DAG_SCOPE_DRIFT:{tid}")
        br = bundle_rows.get(tid)
        if br is None:
            errors.append(f"R17_BUNDLE_DAG_ROW_MISSING:{tid}")
        else:
            btoks = [x.strip() for x in str(br.get("write_scope") or "").split(";") if x.strip()]
            if any("::" not in x for x in btoks) or btoks != toks:
                errors.append(f"R17_BUNDLE_DAG_SCOPE_NOT_QUALIFIED_OR_DRIFT:{tid}")
    # Every planned: test path (r15 + r17) must be claimed by at least one task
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
                    errors.append(f"R17_UNORDERED_SCOPE_OVERLAP:{a}:{b}")
    prior_ids = [tid for tid in scopes if 138 <= int(tid[1:]) <= 225]
    for a in [tid for tid in new_ids if int(tid[1:]) >= 226]:
        for b in prior_ids:
            if any(_ov(x, y) for x in scopes.get(a, []) for y in scopes.get(b, [])):
                if not (reach(a, b) or reach(b, a)):
                    errors.append(f"R17_UNORDERED_PRIOR_SCOPE_OVERLAP:{a}:{b}")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "inherited_rows_checked": len(rows) - len(new_rows),
            "new_rows_checked": len(new_rows),
            "planned_test_paths_checked": len(planned_paths),
            "planned_test_paths_orphan": sorted(orphan_planned),
            "planned_test_paths_multi_owner": sorted(multi_owner_planned),
            "planned_test_paths_exactly_one_owner": not orphan_planned and not multi_owner_planned,
            "composite_owner_rejected": True,
            "owner_repo_required": True}


def _intent_check(repo: Path, r17: Path, workspace_root: Path, src: dict) -> dict:
    errors: list[str] = []
    ap = r17 / ANCHOR_FILE
    if not ap.is_file():
        return {"ok": False, "errors": ["OWNER_ANCHORS_FILE_MISSING"]}
    if sha_file(ap) != ANCHOR_FILE_SHA256:
        errors.append("OWNER_ANCHORS_TRUSTED_PIN_MISMATCH")
    doc = read_json(ap)
    anchors = doc.get("owner_intent_anchors")
    if not isinstance(anchors, list) or len(anchors) != 11:
        errors.append(f"OWNER_ANCHORS_COUNT_INVALID:{len(anchors) if isinstance(anchors, list) else None}")
        anchors = anchors if isinstance(anchors, list) else []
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
        loc = str(a.get("locator") or "")
        want_loc = f"session:{a.get('session_id')}/{a.get('timestamp_utc')}/line:{a.get('line_no')}"
        if not loc.startswith("session:") or loc != want_loc:
            errors.append(f"OWNER_ANCHOR_LOCATOR_INVALID:{aid}")
        raw = a.get("verbatim_text")
        if not isinstance(raw, str) or not raw.strip():
            errors.append(f"OWNER_ANCHOR_TEXT_MISSING:{aid}")
        elif sha_file_bytes(raw.encode("utf-8")) != a.get("redacted_text_sha256"):
            errors.append(f"OWNER_ANCHOR_REDACTED_SHA_MISMATCH:{aid}")
        for k in ("source_raw_text_sha256", "source_line_sha256", "rollout_file_sha256"):
            if not isinstance(a.get(k), str) or len(a.get(k)) != 64 or any(c not in "0123456789abcdef" for c in a.get(k)):
                errors.append(f"OWNER_ANCHOR_PROVENANCE_INVALID:{aid}:{k}")
        for k in ("source_raw_text_bytes", "line_no", "ordinal"):
            if not isinstance(a.get(k), int) or a.get(k) < 0:
                errors.append(f"OWNER_ANCHOR_PROVENANCE_INVALID:{aid}:{k}")
        if not str(a.get("timestamp_utc") or "").endswith("Z"):
            errors.append(f"OWNER_ANCHOR_TIMESTAMP_INVALID:{aid}")
        ev = str(a.get("source_evidence_ref") or "")
        if not all(x in ev for x in (f"#L{a.get('line_no')}", f"line_sha256={a.get('source_line_sha256')}",
                                    f"rollout_sha256={a.get('rollout_file_sha256')}")):
            errors.append(f"OWNER_ANCHOR_EVIDENCE_REF_MISMATCH:{aid}")
    want_ids = {
        "O-PREV-01", "O-PREV-02", "O-PREV-03", "O-PREV-04", "O-PREV-05", "O-PREV-06", "O-PREV-07",
        "O-CUR-01", "O-CUR-02", "O-CUR-03", "O-R17-01",
    }
    if set(by_id) != want_ids:
        errors.append(f"OWNER_ANCHOR_ID_SET_INVALID:{sorted(set(by_id) ^ want_ids)}")
    if any(a.get("anchor_id", "").startswith("O-R15") for a in anchors):
        errors.append("R15_FAKE_OWNER_ANCHOR_PRESENT")
    if doc.get("r15_synthetic_owner_marker_check", {}).get("r15_text_exactly_present_in_any_owner_anchor") is not False:
        errors.append("R15_SYNTHETIC_TEXT_NOT_REJECTED")
    turns_all = src.get("turns") or []
    turns = {t.get("id"): t for t in turns_all if isinstance(t, dict)}
    for aid, a in by_id.items():
        t = turns.get(aid)
        if t is None:
            errors.append(f"SOURCE_TURN_ANCHOR_MISSING:{aid}")
            continue
        for tk, av in (("role", "explicit"), ("speaker", "Owner"), ("text", a.get("verbatim_text")),
                       ("sha256", a.get("redacted_text_sha256")), ("locator", a.get("locator")),
                       ("source_raw_sha256", a.get("source_raw_text_sha256")),
                       ("session_id", a.get("session_id")), ("line_no", a.get("line_no"))):
            if t.get(tk) != av:
                errors.append(f"SOURCE_TURN_FIELD_MISMATCH:{aid}:{tk}")
    if any(str(tid).startswith("O-R15") for tid in turns):
        errors.append("SOURCE_TURN_O_R15_FAKE_OWNER_PRESENT")
    if len(turns_all) != 43:
        errors.append(f"SOURCE_TURNS_COUNT:{len(turns_all)}!=43")
    legacy_turns = [t for t in turns_all if t.get("authority") == "UNVERIFIED_LEGACY"]
    if len(legacy_turns) != 28:
        errors.append(f"LEGACY_TURN_COUNT:{len(legacy_turns)}!=28")
    for t in legacy_turns:
        if t.get("role") != "inferred" or t.get("speaker") != "UNVERIFIED_LEGACY" or t.get("authority") != "UNVERIFIED_LEGACY":
            errors.append(f"LEGACY_TURN_FALSELY_VERIFIED:{t.get('id')}")
            break
    for t in turns_all:
        if not str(t.get("id", "")).startswith(("O-PREV-", "O-CUR-", "O-R17-")):
            if t.get("role") == "explicit":
                errors.append(f"LEGACY_TURN_STILL_EXPLICIT:{t.get('id')}")
                break
    il = src.get("intent_ledger") or {}
    if il.get("evidence_ref") != "AMBP/r17/evidence/OWNER-INTENT-ANCHORS.json":
        errors.append("INTENT_LEDGER_REF_INVALID")
    if il.get("evidence_sha256") != sha_file(ap):
        errors.append("INTENT_LEDGER_FILE_SHA_MISMATCH")
    if set(il.get("required_anchor_ids") or []) != set(by_id):
        errors.append("INTENT_LEDGER_REQUIRED_ANCHORS_MISMATCH")
    if set(il.get("required_locators") or []) != {a.get("locator") for a in anchors}:
        errors.append("INTENT_LEDGER_LOCATORS_MISMATCH")
    if il.get("current_owner_anchor_ids") != ["O-R17-01"] or "O-R17-01" not in by_id:
        errors.append("CURRENT_OWNER_PROMPT_ANCHOR_MISSING")
    trace = {r.get("requirement"): r for r in src.get("requirement_traceability") or []}
    for n in range(157, 160):
        ref = str((trace.get(f"REQ-AES-{n}") or {}).get("source_refs") or "")
        if "OWNER-INTENT-ANCHORS.json#O-R17-01" not in ref:
            errors.append(f"R17_REQ_CURRENT_ANCHOR_MISSING:REQ-AES-{n}")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "owner_anchor_count": len(by_id), "sessions": len({a.get("session_id") for a in anchors}),
            "current_anchor_ids": ["O-R17-01"], "trusted_anchor_pin": ANCHOR_FILE_SHA256,
            "r15_fake_owner_absent": not any(str(tid).startswith("O-R15") for tid in turns)}


def _status_honesty(repo: Path, r17: Path, src: dict, accept_rows: list[dict]) -> dict:
    errors: list[str] = []
    if len(accept_rows) != 315:
        return {"ok": False, "errors": [f"ACCEPTANCE_ROWS_NOT_315:{len(accept_rows)}"]}
    old_rows = accept_rows[:228]
    planned_rows = accept_rows[228:306]
    r17_rows = accept_rows[306:]
    if any(r.get("status") not in ("PASS_TESTED", "DOC_CONTRACT_TESTED", "TESTED") for r in old_rows):
        errors.append("LEGACY_ACCEPTANCE_STATUS_INVALID")
    if len(planned_rows) != 78:
        errors.append(f"PLANNED_AC_COUNT:{len(planned_rows)}")
    for r in planned_rows:
        cid = r.get("case_id")
        if r.get("status") != "PLANNED_FOR_CONSTRUCTION":
            errors.append(f"PLANNED_AC_FALSELY_PASS:{cid}:{r.get('status')}")
        if r.get("phase") not in ("R15", "R16"):
            errors.append(f"PLANNED_AC_PHASE_INVALID:{cid}:{r.get('phase')}")
        node, err = _planned_test(r.get("verification", ""))
        if err:
            errors.append(f"{err}:{cid}")
        elif (repo / node.split("::", 1)[0]).exists():
            errors.append(f"PLANNED_TEST_ALREADY_EXISTS:{cid}:{node}")
    if len(r17_rows) != 9:
        errors.append(f"R17_AC_ROWS_COUNT:{len(r17_rows)}")
    test_file = "v1/tests/test_ambp_r17_validation.py"
    if not (repo / test_file).is_file():
        errors.append("R17_TEST_FILE_MISSING")
    for r in r17_rows:
        cid = r.get("case_id")
        if r.get("status") != "PASS_TESTED" or r.get("phase") != "R17":
            errors.append(f"R17_AC_STATUS_OR_PHASE_INVALID:{cid}:{r.get('status')}:{r.get('phase')}")
        v = str(r.get("verification") or "")
        if not v.startswith(test_file + "::test_"):
            errors.append(f"R17_AC_VERIFICATION_NOT_EXISTING_TEST:{cid}")
        else:
            fn = v.split("::", 1)[1]
            test_path = repo / test_file
            if not test_path.is_file() or f"def {fn}(" not in test_path.read_text(encoding="utf-8"):
                errors.append(f"R17_AC_TEST_FUNCTION_MISSING:{cid}:{fn}")
    src_planned = [c for c in src.get("acceptance_cases") or []
                   if int(str(c["id"]).split("-")[-1]) <= 306 and int(str(c["id"]).split("-")[-1]) >= 229]
    if len(src_planned) != 78 or any(c.get("status") != "PLANNED_FOR_CONSTRUCTION" for c in src_planned):
        errors.append("SOURCE_PLANNED_STATUS_INVALID")
    by_req = {}
    for c in src.get("acceptance_cases") or []:
        n = int(str(c["id"]).split("-")[-1])
        if 229 <= n <= 306:
            by_req.setdefault(c.get("requirement"), []).append(c)
    for n in range(131, 157):
        rid = f"REQ-AES-{n:03d}"
        cs = by_req.get(rid, [])
        kinds = {c.get("kind") for c in cs}
        if len(cs) != 3 or kinds != {"positive", "negative", "audit"}:
            errors.append(f"REQ_AC_TRIPLET_INVALID:{rid}:{len(cs)}:{sorted(k for k in kinds if k)}")
    for n in range(157, 160):
        rid = f"REQ-AES-{n:03d}"
        cs = [c for c in src.get("acceptance_cases") or [] if c.get("requirement") == rid]
        kinds = {c.get("kind") for c in cs}
        if len(cs) != 3 or kinds != {"positive", "negative", "audit"}:
            errors.append(f"R17_REQ_AC_TRIPLET_INVALID:{rid}")
        if any(c.get("status") != "PASS_TESTED" for c in cs):
            errors.append(f"R17_AC_STATUS_NOT_TESTED:{rid}")
    req_by_id = {r.get("id"): r for r in src.get("requirements") or []}
    for n in range(131, 157):
        r = req_by_id.get(f"REQ-AES-{n:03d}") or {}
        if r.get("status") != "PLANNED_FOR_CONSTRUCTION":
            errors.append(f"PLANNED_REQUIREMENT_FALSELY_PASS:REQ-AES-{n:03d}:{r.get('status')}")
    for n in range(157, 160):
        r = req_by_id.get(f"REQ-AES-{n:03d}") or {}
        if r.get("status") != "PASS_TESTED":
            errors.append(f"R17_REQUIREMENT_STATUS_NOT_TESTED:REQ-AES-{n:03d}")
    we = read_tsv(r17 / "WORKSTREAMS-EVIDENCE.tsv")
    if len(we) != 89 or any(r.get("status") != "IMPLEMENTED_LOCAL_TESTED" for r in we):
        errors.append("WORKSTREAM_EVIDENCE_CHANGED_OR_FALSE_PASS")
    # r17 is allowed to state "12→21" as provenance, but must not keep the stale label.
    stale = []
    for rel in ("README.md", "GOAL.md", "IMPLEMENTATION-ENTRY.md", "MASTER-BLUEPRINT.md",
                "blueprint/03-architecture-contracts.md", "bundle/packs/03-architecture-contracts.md"):
        if not (r17 / rel).is_file():
            continue
        txt = (r17 / rel).read_text(encoding="utf-8")
        if re.search(r"12\s*類?\s*(negative mutants|負測)", txt):
            stale.append(rel)
    if stale:
        errors.append("R17_STALE_12_NEGATIVE_MUTANTS_TEXT:" + ",".join(stale))
    return {"ok": not errors, "errors": sorted(set(errors)),
            "new_planned_cases": len(planned_rows), "legacy_cases": len(old_rows),
            "r17_blueprint_tested_cases": len(r17_rows)}


def _scope_oracle(repo: Path, r17: Path, src: dict, accept_rows: list[dict]) -> dict:
    errors: list[str] = []
    from aes import full_scope
    spec_p = r17 / "full_scope_spec.json"
    scope_p = r17 / "full_scope/scope.json"
    oracle_p = r17 / "full_scope/oracle-lock.json"
    if not spec_p.is_file() or not scope_p.is_file() or not oracle_p.is_file():
        return {"ok": False, "errors": ["FULL_SCOPE_FILES_MISSING"]}
    spec, scope, oracle = read_json(spec_p), read_json(scope_p), read_json(oracle_p)
    try:
        errors.extend("full_scope.validate_scope_contract:" + str(e)
                      for e in full_scope.validate_scope_contract(scope, root=repo)
                      if not str(e).startswith("INTENT_SCOPE_"))
    except Exception as exc:  # noqa: BLE001
        errors.append(f"FULL_SCOPE_VALIDATION_ERROR:{type(exc).__name__}:{exc}")
    try:
        errors.extend("full_scope.validate_oracle_lock:" + str(e)
                      for e in full_scope.validate_oracle_lock(oracle, scope)
                      if not str(e).startswith("INTENT_SCOPE_"))
    except Exception as exc:  # noqa: BLE001
        errors.append(f"ORACLE_VALIDATION_ERROR:{type(exc).__name__}:{exc}")
    if spec.get("scope_revision") != 17 or scope.get("scope_revision") != 17:
        errors.append("R17_SCOPE_REVISION_NOT_17")
    if scope.get("committed_outcome_count") != 159:
        errors.append("COMMITTED_OUTCOME_COUNT_NOT_159")
    if len(scope.get("outcomes") or []) != 29 or len(scope.get("inherited_outcomes") or []) != 130:
        errors.append("SCOPE_OUTCOME_SPLIT_NOT_29_130")
    if len(oracle.get("cases") or []) != 87:
        errors.append(f"ORACLE_CASES_NOT_87:{len(oracle.get('cases') or [])}")
    if len(spec.get("cases") or []) != 87:
        errors.append("SPEC_CASES_NOT_87")

    # Exact parity between oracle/spec case objects and authoritative sources.
    ac_by = {c["id"]: c for c in src.get("acceptance_cases") or []}
    new_ids = {cid for cid in ac_by if int(str(cid).split("-")[-1]) >= 229}
    for label, rows in (("oracle", oracle.get("cases") or []), ("spec", spec.get("cases") or [])):
        got = {c.get("id") for c in rows}
        if got != new_ids or len(rows) != len(new_ids):
            errors.append(f"{label.upper()}_CASE_SET_MISMATCH")
        for c in rows:
            a = ac_by.get(c.get("id"))
            if not a:
                continue
            req = str(a.get("requirement"))
            node = str(a.get("verification") or "").removeprefix("planned:")
            want = {
                "outcome_id": f"OUT-{req}",
                "kind": "EXECUTION",
                "assertion_id": f"{node}#{a.get('id')}",
                "test_node": node.split("::", 1)[0],
            }
            for k, v in want.items():
                if c.get(k) != v:
                    errors.append(f"{label.upper()}_CASE_FIELD_DRIFT:{a.get('id')}:{k}")
    req_by = {r["id"]: r["text"] for r in src.get("requirements") or []}
    tr_by = {t["requirement"]: t for t in src.get("requirement_traceability") or []}
    for o in scope.get("outcomes") or []:
        rid = str(o.get("id", "")).replace("OUT-", "")
        if o.get("statement") != req_by.get(rid):
            errors.append(f"SCOPE_STATEMENT_MISMATCH:{rid}")
        if set(o.get("task_ids") or []) != set(_ids((tr_by.get(rid) or {}).get("tasks"))):
            errors.append(f"SCOPE_TASK_MISMATCH:{rid}")
        auth_cases = sorted(cid for cid, c in ac_by.items() if c.get("requirement") == rid)
        if sorted(o.get("cases") or []) != auth_cases:
            errors.append(f"SCOPE_CASE_MISMATCH:{rid}")
    r16_scope = read_json(repo / "AMBP/r16/full_scope/scope.json")
    if scope.get("parent_scope_digest") != full_scope.scope_digest(r16_scope):
        errors.append("PARENT_SCOPE_DIGEST_MISMATCH")
    if spec.get("source_manifest_sha256") != sha_file(r17 / "evidence/R17-SOURCE-MANIFEST.json"):
        errors.append("SPEC_SOURCE_MANIFEST_SHA_MISMATCH")
    if spec.get("owner_authority_sha256") != sha_file(r17 / "OWNER-AUTHORIZATION-2026-12-25-r17.md"):
        errors.append("SPEC_OWNER_AUTHORITY_SHA_MISMATCH")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "scope_digest": full_scope.scope_digest(scope),
            "oracle_digest": full_scope.oracle_digest(oracle),
            "outcomes_new": len(scope.get("outcomes") or []),
            "outcomes_inherited": len(scope.get("inherited_outcomes") or []),
            "oracle_cases": len(oracle.get("cases") or []),
            "scope_revision": scope.get("scope_revision")}


def _tool_governance_check(repo: Path, r17: Path, src: dict) -> dict:
    errors: list[str] = []
    from aes import governance_v1, tools_v1, v1_audit, scope_v1
    reg = read_json(r17 / "TOOLCHAIN-REGISTRY.json")
    errors.extend(f"tools.validate_registry:{e}" for e in tools_v1.validate_registry(reg))
    live_tc_p = repo / "core/toolchains/r14-toolchain.json"
    live_tc = read_json(live_tc_p) if live_tc_p.is_file() else None
    cov = tools_v1.build_coverage_receipt(reg, qualified_toolchain=live_tc, toolchain_base_dir=repo)
    if cov.get("tool_count") != 229:
        errors.append(f"TOOL_COUNT:{cov.get('tool_count')}")
    if cov.get("adr_definitions_count") != 30:
        errors.append(f"ADR_COUNT:{cov.get('adr_definitions_count')}")
    if cov.get("mandatory_qualified_consumed") != 8:
        errors.append("MANDATORY_CONSUMED_NOT_8")
    if cov.get("r12_rejected_preserved") is not True:
        errors.append("R12_REJECTED_NOT_PRESERVED")
    for field in ("tools_missing_adr", "alias_collisions", "r12_named_union_missing"):
        if cov.get(field):
            errors.append(f"TOOL_COVERAGE:{field}:{cov.get(field)}")
    # Anti-degradation: r17 tool/workstream static registries remain byte-exact r16 copies.
    for rel in ("TOOLCHAIN-REGISTRY.json", "TOOL-COVERAGE.md", "WORKSTREAMS.tsv", "WORKSTREAMS-EVIDENCE.tsv",
                "governance/CR-REGISTER.tsv", "governance/CR-REGISTER.md"):
        if sha_file(r17 / rel) != sha_file(repo / "AMBP/r16" / rel):
            errors.append(f"TOOL_OR_WORKSTREAM_REGISTRY_DRIFT:{rel}")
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
    trace = {r["requirement"]: r for r in src.get("requirement_traceability") or []}
    req_owner = {r.get("id"): r.get("owner") for r in src.get("requirements") or []}
    # r16 26 CR rows remain exact OPEN prefix.
    crs17 = read_tsv(r17 / "governance/R17-CHANGE-REQUESTS.tsv")
    crs16 = read_tsv(repo / "AMBP/r16/governance/R16-CHANGE-REQUESTS.tsv")
    if len(crs17) != 29 or crs17[:26] != crs16:
        errors.append("R17_CR_R16_PREFIX_DRIFT")
    linked_open = set()
    for row in crs17[:26]:
        rid = row.get("requirement")
        if row.get("status") != "OPEN_FOR_CONSTRUCTION":
            errors.append(f"R16_CR_STATUS_INVALID:{row.get('cr_id')}")
        cr_owner = str(row.get("owner") or "").strip()
        if cr_owner not in {"Main", "AES Owner", "PA-ASES Owner", "CKRS Owner"} or any(ch in cr_owner for ch in "+/&,"):
            errors.append(f"R16_CR_OWNER_NOT_SINGLE:{row.get('cr_id')}:{cr_owner!r}")
        if req_owner.get(rid) and cr_owner != req_owner.get(rid):
            errors.append(f"R16_CR_OWNER_REQ_MISMATCH:{row.get('cr_id')}")
        linked_open.add(rid)
        tr = trace.get(rid) or {}
        if set(_ids(row.get("tasks"))) != set(_ids(tr.get("tasks"))):
            errors.append(f"R16_CR_TASK_LINK_MISMATCH:{row.get('cr_id')}")
        if set(_ids(row.get("acceptance_cases"))) != set(_ids(tr.get("acceptance_cases"))):
            errors.append(f"R16_CR_AC_LINK_MISMATCH:{row.get('cr_id')}")
    if linked_open != {f"REQ-AES-{i:03d}" for i in range(131, 157)}:
        errors.append("R16_CR_REQ_COVERAGE_MISMATCH")
    for row in crs17[26:]:
        rid = row.get("requirement")
        if rid not in {f"REQ-AES-{n:03d}" for n in range(157, 160)}:
            errors.append(f"R17_CR_REQ_LINK_INVALID:{row.get('cr_id')}:{rid}")
        if row.get("status") != "CLOSED_R17_BLUEPRINT_VERIFIED":
            errors.append(f"R17_CR_STATUS_INVALID:{row.get('cr_id')}")
        tr = trace.get(rid) or {}
        if set(_ids(row.get("tasks"))) != set(_ids(tr.get("tasks"))):
            errors.append(f"R17_CR_TASK_LINK_MISMATCH:{row.get('cr_id')}")
        if set(_ids(row.get("acceptance_cases"))) != set(_ids(tr.get("acceptance_cases"))):
            errors.append(f"R17_CR_AC_LINK_MISMATCH:{row.get('cr_id')}")
        cr_owner = str(row.get("owner") or "").strip()
        if cr_owner not in {"Main", "AES Owner", "PA-ASES Owner", "CKRS Owner"} or any(ch in cr_owner for ch in "+/&,"):
            errors.append(f"R17_CR_OWNER_NOT_SINGLE:{row.get('cr_id')}")
        if req_owner.get(rid) and cr_owner != req_owner.get(rid):
            errors.append(f"R17_CR_OWNER_REQ_MISMATCH:{row.get('cr_id')}")
        ref = str(row.get("owner_decision_ref") or "")
        if ref != "AMBP/r17/OWNER-AUTHORIZATION-2026-12-25-r17.md" or not (repo / ref).is_file():
            errors.append(f"R17_CR_OWNER_AUTH_INVALID:{row.get('cr_id')}")
    legacy_crs = governance_v1.load_cr_register(r17 / "governance/CR-REGISTER.tsv")
    if governance_v1.validate_cr_register(legacy_crs):
        errors.append("LEGACY_CR_REGISTER_INVALID")
    own = read_json(r17 / "governance/OWNERSHIP-ENFORCEMENT.json")
    try:
        errors.extend("OWNERSHIP:" + e for e in v1_audit.validate_ownership_map(repo, own))
    except Exception as exc:  # noqa: BLE001
        errors.append(f"OWNERSHIP_VALIDATION_ERROR:{type(exc).__name__}:{exc}")
    for cap, owner in {
        "intent_fidelity_v1": "AES-PA-ASES", "intent_evidence_store_v1": "AES-CKRS",
        "intent_binding_gate_v1": "AES", "ambp_r17_validator_v1": "AES",
        "ambp_r17_blueprint_audit_v1": "AES",
    }.items():
        if (own.get("capability_owners") or {}).get(cap) != owner:
            errors.append(f"R17_OWNERSHIP_CAPABILITY_MISSING:{cap}:{owner}")
    weight = governance_v1.compute_governance_overhead(
        requirement_count=EXPECTED["requirements"], cr_count=EXPECTED["construction_crs"],
        named_workstreams=EXPECTED["named_workstreams"], tool_count=cov.get("tool_count"), gate_count=11,
        alias_disposition_conflicts=len(cov.get("alias_collisions") or []),
        tools_missing_adr=len(cov.get("tools_missing_adr") or []),
    )
    if weight.get("flags"):
        errors.extend("GOV_WEIGHT:" + f for f in weight["flags"])
    dr = read_json(r17 / "governance/R17-DECISION-RECORDS.json")
    decisions = dr.get("decisions") if isinstance(dr, dict) else None
    if not isinstance(decisions, list) or len(decisions) != 3:
        errors.append("R17_DECISION_RECORDS_INVALID")
    else:
        for d in decisions:
            if d.get("state") not in ("OWNER_APPROVED", "FROZEN_CANDIDATE", "PROPOSED"):
                errors.append(f"R17_DECISION_STATE_INVALID:{d.get('decision_id')}")
            if d.get("authority") not in ("OWNER", "OWNER_DELEGATED", "AI_PROPOSAL", "HISTORICAL"):
                errors.append(f"R17_DECISION_AUTHORITY_INVALID:{d.get('decision_id')}")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "tool_count": cov.get("tool_count"), "mandatory_consumed": cov.get("mandatory_qualified_consumed"),
            "r16_open_crs": len(crs17[:26]), "r17_closed_crs": len(crs17[26:]),
            "governance_weight": weight.get("metrics"), "native_e2e_ok": bool(e2e.get("ok")),
            "unattended_ok": bool(unatt.get("ok"))}


def _conflict_blocker_workstream_check(repo: Path, r17: Path, src: dict) -> dict:
    errors: list[str] = []
    turns = {t.get("id"): t for t in src.get("turns") or []}
    c01 = turns.get("C01") or {}
    if c01.get("role") != "conflict" or "R02" not in (c01.get("supersedes") or []):
        errors.append("CONFLICT_C01_MISSING_OR_SUPERSEDES_DRIFT")
    req_ids = {r.get("id") for r in src.get("requirements") or []}
    legacy_crs = read_tsv(r17 / "governance/CR-REGISTER.tsv")
    if len(legacy_crs) != 20:
        errors.append(f"LEGACY_CR_COUNT:{len(legacy_crs)}")
    for row in legacy_crs:
        for n in _ids(row.get("linked_reqs") or ""):
            try:
                rid = f"REQ-AES-{int(n):03d}"
            except ValueError:
                rid = ""
            if rid not in req_ids:
                errors.append(f"LEGACY_CR_UNKNOWN_REQ:{row.get('cr_id')}:{n}")
    wss = read_tsv(r17 / "WORKSTREAMS.tsv")
    wes = read_tsv(r17 / "WORKSTREAMS-EVIDENCE.tsv")
    if len(wss) != 89 or len(wes) != 89:
        errors.append(f"WORKSTREAM_COUNTS:{len(wss)}:{len(wes)}")
    ws_ids = {r.get("id") for r in wss}
    we_ids = {r.get("workstream_id") for r in wes}
    if ws_ids != we_ids or len(ws_ids) != 89:
        errors.append("WORKSTREAM_EVIDENCE_ID_MISMATCH")
    for row in wss:
        for n in _ids(row.get("required_reqs") or ""):
            if f"REQ-AES-{int(n):03d}" not in req_ids:
                errors.append(f"WORKSTREAM_UNKNOWN_REQ:{row.get('id')}:{n}")
    for tr in src.get("requirement_traceability") or []:
        for wid in _ids(tr.get("workstreams") or ""):
            if wid not in ws_ids:
                errors.append(f"TRACE_UNKNOWN_WORKSTREAM:{tr.get('requirement')}:{wid}")
    ws_root = _workspace_root(repo)
    def ref_ok(token: str) -> bool:
        rel = str(token or "").split("#", 1)[0].replace("\\", "/")
        if not _safe_rel(rel):
            return False
        if rel.startswith("AES/"):
            return (repo / rel[4:]).exists()
        if rel.startswith(("AES-PA-ASES/", "AES-CKRS/")):
            return (repo.parent / rel).exists()
        return (repo / rel).exists() or (ws_root / rel).exists()
    for row in wes:
        for field in ("implementation_ref", "evidence_ref"):
            for ref in [x.strip() for x in str(row.get(field) or "").split(";") if x.strip()]:
                if not ref_ok(ref):
                    errors.append(f"WORKSTREAM_EVIDENCE_REF_MISSING:{row.get('workstream_id')}:{field}:{ref}")
        for node in str(row.get("test_node") or "").split(";"):
            path = node.split("::", 1)[0].strip()
            if path and not (repo / path).is_file():
                errors.append(f"WORKSTREAM_TEST_NODE_MISSING:{row.get('workstream_id')}:{path}")
    root_rows = {r.get("task_id"): r for r in read_tsv(r17 / "dag.tsv")}
    for row in src.get("dag") or []:
        rr = root_rows.get(row.get("task_id"))
        if not rr:
            errors.append(f"ROOT_DAG_ROW_MISSING:{row.get('task_id')}")
            continue
        for k in ("depends_on", "owner_repo", "owner", "write_scope", "expected", "acceptance", "rollback"):
            if str(rr.get(k) or "") != str(row.get(k) or ""):
                errors.append(f"ROOT_DAG_FIELD_DRIFT:{row.get('task_id')}:{k}")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "legacy_crs": len(legacy_crs), "workstreams": len(wss)}


def validate(root: str | Path = ".", r17_dir: str | Path | None = None,
             r14_dir: str | Path | None = None) -> dict:
    repo = Path(root).resolve()
    r17 = Path(r17_dir).resolve() if r17_dir else repo / "AMBP/r17"
    r14 = Path(r14_dir).resolve() if r14_dir else repo / "AMBP/r14"
    workspace_root = _workspace_root(repo)
    repo_src = (repo / "src").resolve()
    sys.path[:] = [p for p in sys.path
                   if not (p and Path(p).resolve() == repo_src)]
    sys.path.insert(0, str(repo_src))
    for mod_name in [m for m in list(sys.modules) if m == "aes" or m.startswith("aes.")]:
        mod_file = getattr(sys.modules.get(mod_name), "__file__", "")
        try:
            if not Path(mod_file).resolve().is_relative_to(repo_src):
                sys.modules.pop(mod_name, None)
        except (OSError, ValueError):
            sys.modules.pop(mod_name, None)
    errors: list[str] = []
    checks = {}
    try:
        src = read_json(r17 / "sources.json")
        d14 = read_json(repo / "AMBP/sources.json")
        d16 = read_json(repo / "AMBP/r16/sources.json")
        accept_rows = read_tsv(r17 / "acceptance/cases.tsv")
        trace_rows = read_tsv(r17 / "TRACEABILITY.tsv")
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "errors": [f"R17_INPUT_LOAD_ERROR:{type(exc).__name__}:{exc}"], "checks": {}}
    checks["bundle"] = _bundle_check(repo, r17, src)
    checks["lineage_and_counts"] = _lineage_and_counts(repo, r17, r14, src, d14, d16, accept_rows, trace_rows)
    checks["source_reverse"] = _source_reverse(repo, r17, workspace_root, src, accept_rows, trace_rows)
    checks["scope_and_ownership"] = _scope_check(repo, r17, src)
    checks["intent_fidelity"] = _intent_check(repo, r17, workspace_root, src)
    checks["status_honesty"] = _status_honesty(repo, r17, src, accept_rows)
    try:
        checks["scope_oracle_contract"] = _scope_oracle(repo, r17, src, accept_rows)
    except Exception as exc:  # noqa: BLE001
        checks["scope_oracle_contract"] = {"ok": False, "errors": [f"EXCEPTION:{type(exc).__name__}:{exc}"]}
    try:
        checks["tool_governance_anti_degradation"] = _tool_governance_check(repo, r17, src)
    except Exception as exc:  # noqa: BLE001
        checks["tool_governance_anti_degradation"] = {"ok": False, "errors": [f"EXCEPTION:{type(exc).__name__}:{exc}"]}
    checks["evidence_and_source_manifest_hashes"] = _evidence_manifest_check(repo, r17, src)
    checks["drift_and_mirror"] = _drift_and_mirror_check(repo, r17, src)
    checks["conflict_blocker_workstream"] = _conflict_blocker_workstream_check(repo, r17, src)
    for name, rec in checks.items():
        if not rec.get("ok"):
            errors.extend(f"{name}:{e}" for e in rec.get("errors", []))
    out = {
        "schema_version": 1, "kind": "AES_AMBP_R17_SELF_CHECK",
        "ok": not errors, "status": "PASS" if not errors else "FAIL_CLOSED",
        "revision": src.get("revision"), "expected_counts": EXPECTED, "checks": checks,
        "errors": sorted(set(errors)), "claim_ceiling": CLAIM, "host_authenticity_verified": False,
        "construction_baseline_note": (
            "r15/r16 78 product acceptance cases remain PLANNED_FOR_CONSTRUCTION and are not implementation evidence; "
            "the 9 r17 acceptance cases are AMBP-level validator/audit tests only."),
    }
    out["receipt_digest"] = digest(out)
    return out


def _evidence_manifest_check(repo: Path, r17: Path, src: dict) -> dict:
    errors: list[str] = []
    mf = r17 / "evidence/R17-SOURCE-MANIFEST.json"
    if not mf.is_file():
        return {"ok": False, "errors": ["R17_SOURCE_MANIFEST_MISSING"]}
    doc = read_json(mf)
    rows = doc.get("sources") or []
    if len(rows) < 10:
        errors.append(f"R17_SOURCE_MANIFEST_TOO_SMALL:{len(rows)}")
    listed = set()
    for row in rows:
        rel = str(row.get("path") or "")
        if not rel.startswith("AMBP/r17/evidence/") or not _safe_rel(rel):
            errors.append(f"SOURCE_MANIFEST_PATH_INVALID:{rel}")
            continue
        listed.add(rel)
        p = r17 / rel[len("AMBP/r17/"):]
        if not p.is_file():
            errors.append(f"SOURCE_MANIFEST_FILE_MISSING:{rel}")
        else:
            if p.stat().st_size != row.get("bytes") or sha_file(p) != row.get("sha256"):
                errors.append(f"SOURCE_MANIFEST_HASH_MISMATCH:{rel}")
    generated_receipts = {
        "R17-SOURCE-MANIFEST.json", "R17-SELF-CHECK.json", "R17-NEGATIVE-TESTS.json",
        "R17-FULL-SCOPE-BUILD.json", "R17-PA-COMPILE-RECEIPT.json",
        "R17-PA-BUNDLE-VALIDATION.json", "R17-FINAL-REVIEW.json",
    }
    actual = {f"AMBP/r17/evidence/{p.name}" for p in (r17 / "evidence").iterdir()
              if p.is_file() and p.name not in generated_receipts}
    if listed != actual:
        errors.append(f"SOURCE_MANIFEST_MEMBERSHIP_MISMATCH:{sorted(listed ^ actual)[:6]}")
    atts = src.get("attachments") or []
    if len(atts) < 31:
        errors.append(f"ATTACHMENTS_TOO_SMALL:{len(atts)}")
    seen = set()
    workspace_root = _workspace_root(repo)
    unresolved_attachments = 0
    for row in atts:
        name = str(row.get("name") or "")
        if not _safe_rel(name):
            errors.append(f"ATTACHMENT_PATH_UNSAFE:{name}")
            continue
        if name in seen:
            errors.append(f"ATTACHMENT_DUPLICATE:{name}")
        seen.add(name)
        if name.startswith("AMBP/r17/evidence/"):
            p = r17 / name[len("AMBP/r17/"):]
            if not p.is_file():
                errors.append(f"ATTACHMENT_MISSING:{name}")
            elif p.stat().st_size != row.get("bytes") or sha_file(p) != row.get("sha256"):
                errors.append(f"ATTACHMENT_HASH_MISMATCH:{name}")
        elif name.startswith("AMBP/r16/evidence/"):
            p = repo / name
            if not p.is_file():
                errors.append(f"ATTACHMENT_MISSING:{name}")
            elif p.stat().st_size != row.get("bytes") or sha_file(p) != row.get("sha256"):
                errors.append(f"ATTACHMENT_HASH_MISMATCH:{name}")
        else:
            p = (repo / name[len("AES/"):]) if name.startswith("AES/") else (workspace_root / name)
            if not p.is_file():
                unresolved_attachments += 1
                errors.append(f"ATTACHMENT_UNRESOLVED:{name}")
            elif p.stat().st_size != row.get("bytes") or sha_file(p) != row.get("sha256"):
                errors.append(f"ATTACHMENT_HASH_MISMATCH:{name}")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "source_manifest_entries": len(rows), "attachments": len(atts),
            "unresolved_external_attachments": unresolved_attachments}


def _drift_and_mirror_check(repo: Path, r17: Path, src: dict) -> dict:
    errors: list[str] = []
    p = r17 / "R17-MIRROR-SYNC.json"
    if not p.is_file():
        return {"ok": False, "errors": ["R17_MIRROR_SYNC_MISSING"]}
    m = read_json(p)
    if m.get("immutable", {}).get("r14_tree_digest") != R14_TREE_DIGEST:
        errors.append("MIRROR_R14_TREE_DIGEST_MISMATCH")
    if m.get("immutable", {}).get("r16_tree_digest") != R16_TREE_DIGEST:
        errors.append("MIRROR_R16_TREE_DIGEST_MISMATCH")
    pairs = m.get("pairs") or []
    pack_rel = {"bundle/packs/01-intent-outcomes.md": "blueprint/01-intent-outcomes.md",
                "bundle/packs/02-domain-requirements.md": "blueprint/02-domain-requirements.md",
                "bundle/packs/03-architecture-contracts.md": "blueprint/03-architecture-contracts.md",
                "bundle/packs/04-implementation-verification.md": "blueprint/04-implementation-verification.md"}
    if len(pairs) != 4:
        errors.append("MIRROR_PAIRS_COUNT_NOT_4")
    for pair in pairs:
        b, bp = pair.get("bundle"), pair.get("blueprint")
        if pack_rel.get(b) != bp:
            errors.append(f"MIRROR_PAIR_PATH_INVALID:{b}:{bp}")
            continue
        if not (r17 / b).is_file() or not (r17 / bp).is_file():
            errors.append(f"MIRROR_PAIR_FILE_MISSING:{b}:{bp}")
        elif sha_file(r17 / b) != sha_file(r17 / bp) or pair.get("equal") is not True:
            errors.append(f"MIRROR_PAIR_HASH_DRIFT:{b}:{bp}")
    # Explicit stale metadata check in r17 generated sources.
    comps = " ".join(str(c.get("role") or "") for c in src.get("components") or [])
    if "12 類負測" in comps or "12 negative mutants" in comps:
        errors.append("R17_SOURCE_COMPONENT_STALE_12")
    if "21 類負測" not in comps:
        errors.append("R17_SOURCE_COMPONENT_MISSING_21")
    leak_re = re.compile(r"(?i)[A-Za-z]:[\\/].{0,240}(?:API\s+KEY|GITHUB-REPO_SHW097)")
    for t in src.get("turns") or []:
        if leak_re.search(str(t.get("text") or "")) or leak_re.search(str(t.get("verbatim_text") or "")):
            errors.append(f"R17_CREDENTIAL_PATH_LEAK:sources.turns:{t.get('id')}")
    for name in ("01-intent-outcomes.md",):
        p = r17 / "bundle/packs" / name
        if p.is_file() and leak_re.search(p.read_text(encoding="utf-8", errors="replace")):
            errors.append(f"R17_CREDENTIAL_PATH_LEAK:{name}")
    policy = src.get("r17_release_policy") or {}
    want_policy = {"release_grant": "ABSENT", "decision": "HOLD_NO_RELEASE",
                   "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False}
    if policy != want_policy:
        errors.append("RELEASE_POLICY_INVALID")
    entry = (r17 / "IMPLEMENTATION-ENTRY.md").read_text(encoding="utf-8")
    if "HOLD_NO_RELEASE" not in entry or re.search(r"\bRELEASED\b|host_authenticity_verified\s*=\s*true", entry, re.I):
        errors.append("RELEASE_BOUNDARY_INVALID")
    # scope_revision in full_scope_spec/scope is checked in _scope_oracle.
    return {"ok": not errors, "errors": sorted(set(errors)),
            "mirror_pairs": len(pairs), "r14_tree": R14_TREE_DIGEST, "r16_tree": R16_TREE_DIGEST}


def _copy_r17(repo: Path, r17: Path, td: Path) -> tuple[Path, Path]:
    dest = td / "r17"
    shutil.copytree(r17, dest)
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
    p = d / "governance/R17-CHANGE-REQUESTS.tsv"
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
    p = d / "governance/R17-CHANGE-REQUESTS.tsv"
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
    "missing_r17_cr": _mutate_missing_cr,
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



def _recompute_bundle(bundle: dict) -> dict:
    b = dict(bundle)
    b["content_digest"] = digest({k: v for k, v in b.items()
                                  if k not in ("bundle_digest", "content_digest", "created_at")})
    b["bundle_digest"] = digest({k: v for k, v in b.items() if k != "bundle_digest"})
    return b


def _mutate_bundle_metadata_redigest(d: Path):
    p = d / "bundle/bundle.json"; b = read_json(p)
    b["target_ref"] = "refs/heads/attacker-injected-branch"
    b["scope_ref"] = "scope:injected"
    write_json(p, _recompute_bundle(b))


def _mutate_evidence_payload_tamper(d: Path):
    p = d / "evidence/INTENT-RCA-REPORT.md"
    p.write_text(p.read_text(encoding="utf-8") + "\nINJECTED CONTRADICTION\n", encoding="utf-8")


def _mutate_anchor_provenance_consistent(d: Path):
    ap = d / ANCHOR_FILE; a = read_json(ap); s = read_json(d / "sources.json")
    x = a["owner_intent_anchors"][0]
    x["source_raw_text_sha256"] = "0" * 64
    x["rollout_file_sha256"] = "1" * 64
    x["line_no"] = 999999
    for t in s["turns"]:
        if t.get("id") == x["anchor_id"]:
            t["source_raw_sha256"] = "0" * 64
            t["line_no"] = 999999
    write_json(ap, a)
    s["intent_ledger"]["evidence_sha256"] = sha_file(ap)
    write_json(d / "sources.json", s)


def _mutate_attachment_hash(d: Path):
    s = read_json(d / "sources.json")
    s["attachments"][0]["sha256"] = "f" * 64
    s["attachments"][0]["bytes"] = 123456789
    write_json(d / "sources.json", s)


def _mutate_oracle_testnode(d: Path):
    p = d / "full_scope/oracle-lock.json"; o = read_json(p)
    o["cases"][0]["test_node"] = "v1/tests/evil/fake.py"
    for k in list(o):
        if k.endswith("_digest") and k != "contract_digest":
            target = k[:-7]
            if target in o:
                o[k] = digest(o[target])
    if "contract_digest" in o:
        o["contract_digest"] = digest({k: v for k, v in o.items() if k != "contract_digest"})
    write_json(p, o)


def _mutate_source_manifest_entry(d: Path):
    p = d / "evidence/R17-SOURCE-MANIFEST.json"; m = read_json(p)
    m["sources"][0]["sha256"] = "2" * 64
    write_json(p, m)


def _mutate_r14_trace_swap(d: Path):
    p = d / "sources.json"; s = read_json(p)
    tr = {r["requirement"]: r for r in s["requirement_traceability"]}
    a, b = tr["REQ-AES-001"], tr["REQ-AES-002"]
    aa, bb = a["acceptance_cases"].split(","), b["acceptance_cases"].split(",")
    aa[0], bb[0] = bb[0], aa[0]
    a["acceptance_cases"], b["acceptance_cases"] = ",".join(aa), ",".join(bb)
    write_json(p, s)
    tp = d / "TRACEABILITY.tsv"; rows = read_tsv(tp); fields = list(rows[0].keys())
    for r in rows:
        if r["requirement"] in ("REQ-AES-001", "REQ-AES-002"):
            r["acceptance_cases"] = tr[r["requirement"]]["acceptance_cases"]
    _write_tsv(tp, rows, fields)


def _mutate_scope_revision(d: Path):
    for rel in ("full_scope_spec.json", "full_scope/scope.json"):
        p = d / rel; o = read_json(p); o["scope_revision"] = 14
        if "contract_digest" in o:
            o["contract_digest"] = digest({k: v for k, v in o.items() if k != "contract_digest"})
        write_json(p, o)


def _mutate_stale_12_text(d: Path):
    p = d / "sources.json"; s = read_json(p)
    for c in s.get("components") or []:
        if "Self-Check" in c.get("name", ""):
            c["role"] = "12 類負測"
    write_json(p, s)


def _mutate_release_overclaim(d: Path):
    p = d / "sources.json"; s = read_json(p)
    s.setdefault("r17_release_policy", {})["decision"] = "RELEASED"
    write_json(p, s)
    ep = d / "IMPLEMENTATION-ENTRY.md"
    ep.write_text(ep.read_text(encoding="utf-8").replace("HOLD_NO_RELEASE", "RELEASED"), encoding="utf-8")


R17_EXTRA_MUTANTS = {
    "bundle_metadata_redigest": _mutate_bundle_metadata_redigest,
    "evidence_payload_tamper": _mutate_evidence_payload_tamper,
    "anchor_provenance_consistent_tamper": _mutate_anchor_provenance_consistent,
    "attachment_hash_tamper": _mutate_attachment_hash,
    "oracle_testnode_tamper": _mutate_oracle_testnode,
    "source_manifest_entry_tamper": _mutate_source_manifest_entry,
    "r14_trace_case_swap": _mutate_r14_trace_swap,
    "scope_revision_drift": _mutate_scope_revision,
    "stale_12_text": _mutate_stale_12_text,
    "release_overclaim": _mutate_release_overclaim,
}


def run_negative_tests(root: str | Path = ".", r17_dir: str | Path | None = None) -> dict:
    repo = Path(root).resolve()
    r17 = Path(r17_dir).resolve() if r17_dir else repo / "AMBP/r17"
    baseline = validate(repo, r17)
    baseline_errors = set(baseline.get("errors") or [])
    baseline_expected = (
        baseline.get("ok") is True
        or (len(baseline_errors) == 78 and all(
            e.startswith("status_honesty:PLANNED_TEST_ALREADY_EXISTS:") for e in baseline_errors))
    )
    mutants = dict(NEGATIVE_MUTANTS)
    mutants.update(R17_EXTRA_MUTANTS)
    cases = {}
    with tempfile.TemporaryDirectory(prefix="aes-r17-neg-") as td:
        td = Path(td)
        for name, fn in mutants.items():
            repo2, d2 = _copy_r17(repo, r17, td / name)
            fn(d2)
            res = validate(repo2, d2)
            new_errors = sorted(set(res.get("errors", [])) - baseline_errors)
            cases[name] = {
                "rejected": bool(new_errors),
                "new_errors": new_errors[:8],
                "error_count": len(res.get("errors", [])),
                "sample_errors": res.get("errors", [])[:4],
            }
    ok = all(v["rejected"] for v in cases.values())
    out = {
        "schema_version": 1, "kind": "AES_AMBP_R17_NEGATIVE_TESTS",
        "ok": bool(ok and baseline_expected),
        "baseline_errors": len(baseline_errors),
        "baseline_expected": bool(baseline_expected),
        "status": "PASS" if ok and baseline_expected else "FAIL_CLOSED",
        "mutant_count": len(cases), "all_rejected": ok, "cases": cases,
        "claim_ceiling": CLAIM, "host_authenticity_verified": False,
    }
    out["receipt_digest"] = digest(out)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(REPO_FROM_FILE))
    ap.add_argument("--r17-dir", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--negative-tests", action="store_true")
    args = ap.parse_args()
    repo = Path(args.root).resolve()
    if args.negative_tests:
        res = run_negative_tests(repo, args.r17_dir)
    else:
        res = validate(repo, args.r17_dir)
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
