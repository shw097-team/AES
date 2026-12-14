#!/usr/bin/env python3
"""Independent read-back checks for the CKRS_AMBP delivery.

Recomputes every digest instead of trusting bundle.json, and checks the
OpenSpec / cases / DAG / traceability / gate / formal-import semantics agree.
Read-only unless ``--selftest`` is used (which writes only under a temp dir).

Usage:
  python support/verify_ambp.py
  python support/verify_ambp.py --public
  python support/verify_ambp.py --selftest
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path


class Violation(Exception):
    def __init__(self, code: str, detail: str):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


def fail(code: str, detail: str) -> None:
    raise Violation(code, detail)


def canonical(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def norm(text: str) -> str:
    return " ".join(text.split())


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_tsv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def parse_spec(text: str) -> tuple[dict, dict]:
    """Return {req_id: {"tasks": [...], "text": ...}} and {scenario: then}."""
    reqs: dict[str, dict] = {}
    req_blocks = re.findall(
        r"^### Requirement: (REQ-CKRS-\d+)[^\n]*\n(.*?)(?=\n### Requirement:|\Z)",
        text, re.S | re.M)
    for rid, body in req_blocks:
        task_match = re.search(r"施工：([^\n]+)", body)
        tasks = [] if not task_match else [
            t.strip().rstrip("。；;") for t in re.split(r"[,，]", task_match.group(1))
            if t.strip().rstrip("。；;")]
        reqs[rid] = {"tasks": tasks}
    scenarios: dict[str, str] = {}
    for sid, body in re.findall(
            r"^#### Scenario: (CKRS-\d+-[PN])[^\n]*\n(.*?)(?=\n#### Scenario:|\n### Requirement:|\Z)",
            text, re.S | re.M):
        then = re.search(r"\*\*THEN\*\*\s*(.+?)(?=\n\n|\Z)", body, re.S)
        if then:
            scenarios[sid] = norm(then.group(1))
    return reqs, scenarios


def members(bundle: dict) -> dict[str, dict]:
    out = {}
    for item in bundle.get("files") or []:
        rel = item.get("path")
        if not isinstance(rel, str) or not rel:
            fail("BUNDLE_MEMBER", "成員缺 path")
        if rel in out:
            fail("BUNDLE_MEMBER", f"重複成員 {rel}")
        out[rel] = item
    return out


def recompute_bundle(bundle: dict, bundle_dir: Path) -> None:
    """Recompute content_digest then bundle_digest, in the required order."""
    content = {k: v for k, v in bundle.items()
               if k not in {"bundle_digest", "content_digest", "created_at"}}
    bundle["content_digest"] = sha_bytes(canonical(content))
    without = {k: v for k, v in bundle.items() if k != "bundle_digest"}
    bundle["bundle_digest"] = sha_bytes(canonical(without))


def check_bundle(root: Path, bundle_dir: Path) -> dict:
    path = bundle_dir / "bundle.json"
    if not path.is_file():
        fail("BUNDLE_MISSING", f"缺少 {path}")
    bundle = read_json(path)
    if bundle.get("schema_version") != 1:
        fail("BUNDLE_SCHEMA", "schema_version 必須是 1")
    for key in ("mission_id", "revision", "base_ref", "target_ref",
                "acceptance_ref", "scope_ref"):
        value = bundle.get(key)
        if not isinstance(value, str) or not value.strip():
            fail("BUNDLE_SCHEMA", f"{key} 必須是非空字串")
    if bundle.get("scope_state") not in ("OPEN", "HOLD"):
        fail("BUNDLE_SCHEMA", "scope_state 必須是 OPEN/HOLD")
    target = bundle["target_ref"]
    if not re.fullmatch(r"[0-9a-f]{64}", target):
        fail("BUNDLE_TARGET", "target_ref 必須是 64-hex 主體 SHA-256")
    if bundle["base_ref"] == "none":
        fail("BUNDLE_BASE", "r2 以後 base_ref 不得是 none")

    roles = [item.get("role") for item in bundle.get("files") or []]
    if roles[:5] != ["pack01", "pack02", "pack03", "pack04", "dag"]:
        fail("BUNDLE_ROLES", f"成員角色順序不符: {roles}")
    if len(roles) not in (5, 6) or (len(roles) == 6 and roles[5] != "discovery"):
        fail("BUNDLE_ROLES", f"成員角色集合不符: {roles}")
    if any(not isinstance(item.get("role"), str) or not item["role"]
           for item in bundle["files"]):
        fail("BUNDLE_ROLES", "成員 role 不得為空")

    listed = members(bundle)
    for rel, item in listed.items():
        member = bundle_dir / rel
        if not member.is_file():
            fail("BUNDLE_MEMBER", f"缺少成員 {rel}")
        if sha_file(member) != item.get("sha256"):
            fail("DIGEST_MISMATCH", f"成員 digest 不符 {rel}")
    for extra in bundle_dir.rglob("*"):
        if not extra.is_file():
            continue
        rel = extra.relative_to(bundle_dir).as_posix()
        if rel == "bundle.json" or rel in listed:
            continue
        fail("UNEXPECTED_MEMBER", f"未宣告成員 {rel}")

    recomputed = dict(bundle)
    declared = recomputed.pop("bundle_digest", None)
    if declared != sha_bytes(canonical(recomputed)):
        fail("DIGEST_MISMATCH", "bundle_digest 不符")
    content = {k: v for k, v in bundle.items()
               if k not in {"bundle_digest", "content_digest", "created_at"}}
    if bundle.get("content_digest") != sha_bytes(canonical(content)):
        fail("DIGEST_MISMATCH", "content_digest 不符")

    packs = {rel: (bundle_dir / rel).read_text(encoding="utf-8")
             for rel in listed if rel.startswith("packs/")}
    return {"bundle": bundle, "packs": packs}


def check_projections(root: Path, bundle: dict, packs: dict) -> dict:
    for name in ("01-intent-outcomes.md", "02-domain-requirements.md",
                 "03-architecture-contracts.md", "04-implementation-verification.md"):
        mirror = root / "packs" / name
        note = root / "bundle" / "packs" / name
        if not mirror.is_file() or not note.is_file():
            fail("PACK_MISSING", f"缺少 {name}")
        if sha_file(mirror) != sha_file(note):
            fail("PACK_DRIFT", f"PACK mirror 不一致 {name}")
    if sha_file(root / "dag.tsv") != sha_file(root / "bundle" / "dag.tsv"):
        fail("DAG_DRIFT", "dag.tsv mirror 不一致")
    return {}


def check_spec_cases(root: Path) -> dict:
    spec_text = ""
    for p in sorted((root / "openspec" / "changes" / "build-ckrs" / "specs")
                    .rglob("spec.md")):
        spec_text += p.read_text(encoding="utf-8") + "\n"
    reqs, scenarios = parse_spec(spec_text)
    if len(reqs) != 32:
        fail("SPEC_COUNT", f"需求數 {len(reqs)} != 32")
    if len(scenarios) != 64:
        fail("SPEC_COUNT", f"scenario 數 {len(scenarios)} != 64")

    rows = read_tsv(root / "cases" / "cases.tsv")
    if len(rows) != 64:
        fail("CASE_COUNT", f"case 數 {len(rows)} != 64")
    by_id = {}
    for row in rows:
        cid = row.get("case_id", "")
        if not cid or cid in by_id:
            fail("CASE_SCHEMA", f"重複/空白 case id {cid}")
        by_id[cid] = row
        if row.get("required") != "REQUIRED":
            fail("CASE_REQUIRED", f"{cid} 不是 REQUIRED")
        expect_kind = "POS" if cid.endswith("-P") else "NEG"
        if row.get("kind") != expect_kind:
            fail("CASE_KIND", f"{cid} kind 不符")
        if row.get("requirement_id") not in reqs:
            fail("CASE_REQ", f"{cid} 指向未知需求")
        if not row.get("expected", "").strip():
            fail("CASE_EMPTY", f"{cid} expected 空白")
    if set(by_id) != set(scenarios):
        fail("CASE_SET", "case exact set 與 spec scenario 不一致")
    for cid, row in by_id.items():
        if norm(row["expected"]) != scenarios[cid]:
            fail("SPEC_CASE_MISMATCH", f"{cid} THEN != expected")

    exact = read_json(root / "cases" / "expected-case-ids.json")
    if not isinstance(exact, list) or len(exact) != 64 or len(set(exact)) != 64:
        fail("CASE_EXACT", "expected-case-ids 不是 64 唯一 ID")
    if set(exact) != set(by_id):
        fail("CASE_EXACT", "expected-case-ids 與 cases.tsv 不一致")
    return {"reqs": reqs, "scenarios": scenarios, "cases": by_id,
            "spec_text": spec_text}


def check_sources(root: Path, spec: dict, source_root: Path | None) -> dict:
    path = root / "sources" / "sources.json"
    sources = read_json(path)
    roles = {"explicit", "inferred", "missing", "conflict", "rejected",
             "delegation"}
    turns = {}
    for turn in sources.get("turns") or []:
        tid = turn.get("id")
        if not tid or tid in turns:
            fail("SOURCE_TURN", f"重複/空白 turn {tid}")
        if turn.get("role") not in roles:
            fail("SOURCE_TURN", f"{tid} role 不符")
        if not str(turn.get("text", "")).strip():
            fail("SOURCE_TURN", f"{tid} 缺原文/摘要")
        if turn.get("role") == "explicit" and turn.get("speaker") != "Owner":
            fail("SOURCE_TURN", f"{tid} explicit 非 Owner")
        if turn.get("role") == "missing" and turn.get("blocking"):
            fail("SOURCE_MISSING", f"{tid} 是 blocking 缺件")
        turns[tid] = turn

    for att in sources.get("attachments") or []:
        digest = att.get("sha256") or ""
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            fail("SOURCE_ATTACH", f"附件 digest 格式不符 {att.get('name')}")
        if not isinstance(att.get("bytes"), int) or att["bytes"] <= 0:
            fail("SOURCE_ATTACH", f"附件 bytes 不符 {att.get('name')}")
        if source_root is not None:
            target = source_root / str(att.get("name"))
            if not target.is_file():
                fail("SOURCE_ATTACH", f"附件不存在 {att.get('name')}")
            if target.stat().st_size != att["bytes"] or sha_file(target) != digest:
                fail("SOURCE_ATTACH", f"附件 digest/bytes 不符 {att.get('name')}")

    reqs = [r.get("id") for r in sources.get("requirements") or []]
    if len(reqs) != 32 or len(set(reqs)) != 32:
        fail("SOURCE_REQ", "requirements 不是 32 唯一 ID")
    if set(reqs) != set(spec["reqs"]):
        fail("SOURCE_REQ", "sources requirements 與 spec 不一致")
    for req in sources["requirements"]:
        if not str(req.get("text", "")).strip():
            fail("SOURCE_REQ", f"{req.get('id')} 缺 text")
        refs = req.get("source_refs") or []
        if not refs or any(not str(x).strip() for x in refs):
            fail("SOURCE_MISSING", f"{req.get('id')} 缺 source_refs")

    cases = sources.get("acceptance_cases") or []
    if len(cases) != 64:
        fail("SOURCE_CASE", "acceptance_cases 不是 64")
    for case in cases:
        cid = case.get("id")
        row = spec["cases"].get(cid)
        if row is None:
            fail("SOURCE_CASE", f"未知 case {cid}")
        if case.get("requirement_id") != row["requirement_id"]:
            fail("SOURCE_CASE", f"{cid} requirement 不一致")
        if norm(case.get("expected", "")) != norm(row["expected"]):
            fail("SOURCE_CASE", f"{cid} expected 不一致")
        if set(case.get("task_ids") or []) != set(filter(
                None, (x.strip() for x in row["task_ids"].split(",")))):
            fail("SOURCE_CASE", f"{cid} task_ids 不一致")

    dag_rows = read_tsv(root / "dag.tsv")
    by_task = {r["task_id"]: r for r in dag_rows}
    if len(dag_rows) != 10 or len(by_task) != 10:
        fail("SOURCE_DAG", "dag.tsv 不是 10 唯一任務")
    for task in sources.get("dag") or []:
        tid = task.get("task_id")
        row = by_task.get(tid)
        if row is None:
            fail("SOURCE_DAG", f"sources 任務 {tid} 不在 dag.tsv")
        if task.get("depends_on", "") != row["depends_on"]:
            fail("SOURCE_DAG", f"{tid} depends_on 不一致")
        if task.get("write_scope") != row["write_scope"]:
            fail("SOURCE_DAG", f"{tid} write_scope 不一致")
        if norm(task.get("expected", "")) != norm(row["expected"]):
            fail("SOURCE_DAG", f"{tid} expected 不一致")
        if set(task.get("requirement_ids") or []) != {
                r for r in spec["reqs"] if tid in spec["reqs"][r]["tasks"]}:
            fail("SOURCE_DAG", f"{tid} requirement_ids 與 spec 施工不一致")
    manifest_path = root / "sources" / "source-manifest.tsv"
    if not manifest_path.is_file():
        fail("SOURCE_MANIFEST", "缺少 source-manifest.tsv")
    for row in read_tsv(manifest_path):
        rel = row.get("relative_path", "")
        if not rel or not re.fullmatch(r"[0-9a-f]{64}", row.get("sha256", "")):
            fail("SOURCE_MANIFEST", f"清冊列不完整 {rel}")
        if source_root is not None:
            target = source_root / rel
            if not target.is_file():
                fail("SOURCE_MANIFEST", f"來源不存在 {rel}")
            if target.stat().st_size != int(row.get("bytes", "-1")):
                fail("SOURCE_MANIFEST", f"來源 bytes 漂移 {rel}")
            if sha_file(target) != row["sha256"]:
                fail("SOURCE_MANIFEST", f"來源 digest 漂移 {rel}")
    return {"sources": sources, "turns": turns, "dag": by_task}


def check_subject(root: Path, bundle: dict) -> dict:
    manifest_path = root / "evidence" / "subject-manifest.json"
    if not manifest_path.is_file():
        fail("SUBJECT_MISSING", "缺少 evidence/subject-manifest.json")
    manifest = read_json(manifest_path)
    if manifest.get("subject_sha256") != bundle["target_ref"]:
        fail("SUBJECT_MISMATCH", "subject manifest 與 bundle target_ref 不符")
    files = {item["path"]: item for item in manifest.get("files") or []}
    if not files:
        fail("SUBJECT_MISSING", "subject manifest 沒有成員")
    for rel, item in files.items():
        path = root / rel
        if not path.is_file() or sha_file(path) != item.get("sha256"):
            fail("SUBJECT_MISMATCH", f"冷凍主體已變 {rel}")
    recomputed = sha_bytes(canonical({rel: item["sha256"]
                                      for rel, item in sorted(files.items())}))
    if recomputed != manifest["subject_sha256"]:
        fail("SUBJECT_MISMATCH", "subject manifest 自身 digest 不符")
    return {"subject": manifest}


def check_manifest(root: Path, bundle: dict) -> dict:
    path = root / "MANIFEST.json"
    if not path.is_file():
        fail("MANIFEST_MISSING", "缺少 MANIFEST.json")
    manifest = read_json(path)
    if (manifest.get("bundle") or {}).get("bundle_digest") != bundle["bundle_digest"]:
        fail("MANIFEST_STALE", "MANIFEST bundle digest 不符")
    gate = manifest.get("construction_gate") or {}
    if gate.get("status") not in ("READY", "HOLD"):
        fail("MANIFEST_STALE", "MANIFEST gate 狀態缺失")
    for item in (manifest.get("layers") or {}).get("primary") or []:
        rel = item.get("path")
        if not rel:
            continue
        target = root / rel
        if not target.is_file():
            fail("MANIFEST_STALE", f"MANIFEST 成員不存在 {rel}")
        if item.get("sha256") and sha_file(target) != item["sha256"]:
            fail("MANIFEST_STALE", f"MANIFEST digest 不符 {rel}")
        if item.get("bytes") is not None and target.stat().st_size != item["bytes"]:
            fail("MANIFEST_STALE", f"MANIFEST bytes 不符 {rel}")
    return {"manifest": manifest}


def check_trace(root: Path, spec: dict, sources: dict) -> dict:
    rows = read_tsv(root / "sources" / "traceability.tsv")
    if len(rows) != 32:
        fail("TRACE_COUNT", f"trace 列數 {len(rows)} != 32")
    by_req = {r["requirement_id"]: r for r in rows}
    if set(by_req) != set(spec["reqs"]):
        fail("TRACE_SET", "trace 需求集合不一致")
    for rid, row in by_req.items():
        tasks = set(filter(None, (x.strip() for x in row["task_ids"].split(","))))
        if tasks != set(spec["reqs"][rid]["tasks"]):
            fail("TRACE_MISMATCH", f"{rid} task_ids 與 spec 施工不一致")
        cases = set(filter(None, (x.strip() for x in row["case_ids"].split(","))))
        real = {c for c, r in spec["cases"].items()
                if r["requirement_id"] == rid}
        if cases != real:
            fail("TRACE_MISMATCH", f"{rid} case_ids 不一致")
        if row.get("status") not in ("CANDIDATE", "ADOPTED"):
            fail("TRACE_STATUS", f"{rid} status 不符")
        if not row.get("source_refs", "").strip():
            fail("TRACE_SOURCE", f"{rid} 缺來源")
        owner = {x for x in row.get("owner_turns", "").split(",") if x}
        if not owner <= set(sources["turns"]):
            fail("TRACE_SOURCE", f"{rid} owner_turns 指向未知 turn")

    registry = read_tsv(root / "sources" / "source-registry.tsv")
    ids = {r["id"] for r in registry}
    if len(ids) < 40:
        fail("TRACE_SOURCE", "source-registry 條目過少")
    for rid, row in by_req.items():
        tokens = [x for x in re.split(r"[/,、\s]+", row["source_refs"]) if x]
        if not any(t in ids or t in sources["turns"] for t in tokens):
            fail("TRACE_SOURCE", f"{rid} 沒有可解析來源")

    reverse = read_tsv(root / "sources" / "source-to-requirements.tsv")
    rev = {r["source_id"]: set(filter(None, r["requirement_ids"].split(",")))
           for r in reverse}
    for sid, rids in rev.items():
        for rid in rids:
            if rid not in by_req:
                fail("TRACE_REVERSE", f"{sid} 指向未知需求 {rid}")
    for rid, row in by_req.items():
        for token in re.split(r"[/,、\s]+", row["source_refs"]):
            if token in rev and rid not in rev[token]:
                fail("TRACE_REVERSE", f"反向映射缺 {token}->{rid}")
    return {"trace": by_req}


def check_dag(root: Path) -> dict:
    rows = read_tsv(root / "dag.tsv")
    if [r["task_id"] for r in rows] != [f"C{i:02d}" for i in range(1, 11)]:
        fail("DAG_IDS", "任務 ID 必須是 C01–C10")
    deps = {}
    for row in rows:
        tid = row["task_id"]
        raw = row.get("depends_on", "")
        if "-" in raw:
            fail("DAG_DEP", f"{tid} 使用 '-' 佔位")
        deps[tid] = {x.strip() for x in raw.split(",") if x.strip()}
        if tid in deps[tid]:
            fail("DAG_SELF", f"{tid} 自我依賴")
        if not deps[tid] <= set(r["task_id"] for r in rows):
            fail("DAG_UNKNOWN", f"{tid} 未知依賴")
        if not row.get("expected", "").strip():
            fail("DAG_EMPTY", f"{tid} 缺 expected")
        if not row.get("write_scope", "").strip():
            fail("DAG_EMPTY", f"{tid} 缺 write_scope")

    remaining = dict(deps)
    while remaining:
        ready = {k for k, v in remaining.items() if not v}
        if not ready:
            fail("DAG_CYCLE", "DAG 有 cycle")
        remaining = {k: v - ready for k, v in remaining.items() if k not in ready}

    def ancestors(tid: str) -> set[str]:
        seen, stack = set(), list(deps[tid])
        while stack:
            node = stack.pop()
            if node not in seen:
                seen.add(node)
                stack.extend(deps[node])
        return seen

    def scope_paths(scope: str) -> list[str]:
        return [x.strip().rstrip("/") for x in scope.split(";") if x.strip()]

    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            ta, tb = a["task_id"], b["task_id"]
            if ta in ancestors(tb) or tb in ancestors(ta):
                continue
            for pa in scope_paths(a["write_scope"]):
                for pb in scope_paths(b["write_scope"]):
                    if (pa == pb or pa.startswith(pb + "/")
                            or pb.startswith(pa + "/")):
                        fail("DAG_SCOPE", f"非祖先寫域重疊 {ta}:{pa} / {tb}:{pb}")
    return {"rows": rows, "deps": deps, "ancestors": ancestors}


def check_tasks_md(root: Path, dag: dict) -> None:
    text = (root / "openspec" / "changes" / "build-ckrs" / "tasks.md").read_text(
        encoding="utf-8")
    sections = re.findall(r"^## (C\d\d)\s*$\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if [sid for sid, _ in sections] != [r["task_id"] for r in dag["rows"]]:
        fail("TASKS_MD", "tasks.md 任務集合與 dag.tsv 不一致")
    by_task = {r["task_id"]: r for r in dag["rows"]}
    for tid, body in sections:
        scope = re.search(r"寫域：`([^`]+)`", body)
        if not scope or scope.group(1) != by_task[tid]["write_scope"]:
            fail("TASKS_MD", f"{tid} 寫域與 dag.tsv 不一致")


def check_pack_semantics(packs: dict, spec: dict, sources: dict,
                         dag: dict) -> None:
    """A recomputed-digest tamper must still fail on meaning, not only hashes."""
    by_name = {Path(k).name: v for k, v in packs.items()}
    pack01 = by_name.get("01-intent-outcomes.md", "")
    pack02 = by_name.get("02-domain-requirements.md", "")
    pack03 = by_name.get("03-architecture-contracts.md", "")
    pack04 = by_name.get("04-implementation-verification.md", "")
    for turn in sources["turns"]:
        if f"`{turn}`" not in pack01:
            fail("PACK_SEMANTIC", f"PACK01 缺來源回合 {turn}")
    for rid in spec["reqs"]:
        if rid not in pack02:
            fail("PACK_SEMANTIC", f"PACK02 缺需求 {rid}")
    for name in [c["name"] for c in sources["sources"]["contracts"]]:
        if name not in pack03:
            fail("PACK_SEMANTIC", f"PACK03 缺契約 {name}")
    for cid in spec["cases"]:
        if cid not in pack04:
            fail("PACK_SEMANTIC", f"PACK04 缺案例 {cid}")
    for row in dag["rows"]:
        if f"| {row['task_id']} |" not in pack04:
            fail("PACK_SEMANTIC", f"PACK04 缺任務 {row['task_id']}")


def check_gate(root: Path, bundle: dict, public: bool) -> dict:
    path = root / "construction-gate.json"
    if not path.is_file():
        fail("GATE_MISSING", "缺少 construction-gate.json")
    gate = read_json(path)
    if gate.get("schema_version") not in (1, 2):
        fail("GATE_SCHEMA", "gate schema_version 不支援")
    status = gate.get("status")
    if status not in ("READY", "HOLD"):
        fail("GATE_SCHEMA", f"gate status {status} 不支援")
    if status == "HOLD" and gate.get("execute_allowed") is not False:
        fail("GATE_STATE", "HOLD 時 execute_allowed 必須 false")
    if status == "READY":
        if gate.get("execute_allowed") is not True:
            fail("GATE_STATE", "READY 時 execute_allowed 必須 true")
        if gate.get("blocking"):
            fail("GATE_BLOCKING", "READY 仍有 blocking")
        if gate.get("product_acceptance") == "PASS":
            fail("GATE_PRODUCT", "C01–C10 未跑不得標產品驗收 PASS")
    if gate.get("bundle_digest") != bundle["bundle_digest"]:
        fail("GATE_DIGEST", "gate bundle_digest 與 bundle 不一致")
    if gate.get("subject_sha256") != bundle["target_ref"]:
        fail("GATE_SUBJECT", "gate subject 與 bundle target_ref 不一致")

    md = (root / "CONSTRUCTION-GATE.md").read_text(encoding="utf-8")
    if bundle["bundle_digest"][:16] not in md:
        fail("GATE_MD", "CONSTRUCTION-GATE.md 未引用同件 digest")
    if status not in md:
        fail("GATE_MD", "CONSTRUCTION-GATE.md 狀態與 JSON 不一致")

    formal = gate.get("formal_root")
    if public:
        if gate.get("formal_root_scope") != "private":
            fail("GATE_PUBLIC", "公開版必須標 formal_root_scope=private")
        if isinstance(formal, str) and re.match(r"^[A-Za-z]:\\", formal):
            fail("GATE_PUBLIC", "公開版不得含絕對本機 formal root")
        return {"gate": gate}
    if not isinstance(formal, str) or not formal:
        fail("GATE_FORMAL", "gate 缺 formal_root")
    formal_root = Path(formal)
    current_path = formal_root / "current.json"
    if not current_path.is_file():
        fail("FORMAL_MISSING", f"正式 root 缺少 current.json: {formal_root}")
    current = read_json(current_path)
    if current.get("formal") is not True:
        fail("FORMAL_NOT_TRUE", "正式 root current.json formal != true")
    if current.get("bundle_digest") != bundle["bundle_digest"]:
        fail("FORMAL_DIGEST", "正式 root bundle_digest 不符")
    if current.get("revision") != bundle["revision"]:
        fail("FORMAL_REVISION", "正式 root revision 不符")
    if current.get("scope_state") != "OPEN":
        fail("FORMAL_SCOPE", "正式 root scope 不是 OPEN")
    import_dir = formal_root / current["dag_ref"].split("/dag.tsv")[0]
    for item in bundle["files"]:
        member = import_dir / item["path"]
        if not member.is_file() or sha_file(member) != item["sha256"]:
            fail("FORMAL_MEMBER", f"正式 root 成員不符 {item['path']}")
    receipt = read_json(import_dir / "import.json")
    if receipt.get("formal") is not True:
        fail("FORMAL_NOT_TRUE", "import.json formal != true")
    if receipt.get("bundle_digest") != bundle["bundle_digest"]:
        fail("FORMAL_DIGEST", "import.json digest 不符")

    approval_path = gate.get("approval_path")
    snapshot_path = gate.get("snapshot_path")
    if not approval_path or not snapshot_path:
        fail("FORMAL_AUTHORITY", "gate 缺 approval/snapshot 路徑")
    approval = read_json(Path(approval_path))
    snapshot = read_json(Path(snapshot_path))
    if approval.get("decision") not in ("APPROVED_TARGET", "APPROVED"):
        fail("FORMAL_AUTHORITY", "approval decision 無效")
    if approval.get("subject_sha256") != bundle["target_ref"]:
        fail("FORMAL_AUTHORITY", "approval subject 與 target 不符")
    revision = snapshot.get("revision")
    if not isinstance(revision, str) or not revision:
        fail("FORMAL_AUTHORITY", "snapshot 缺 revision")
    current_ref = (snapshot.get("current") or {}).get("ref")
    allowed = {revision, current_ref,
               (snapshot.get("current") or {}).get("semantics"),
               "empty-greenfield"}
    for delta in snapshot.get("ordered_active_deltas") or []:
        allowed.add(delta.get("sha256"))
        allowed.add(delta.get("ref"))
    receipt_digest = (snapshot.get("implementation_receipt") or {}).get(
        "bundle_digest")
    allowed.add(receipt_digest)
    allowed.discard(None)
    allowed.discard("")
    if bundle["base_ref"] not in allowed:
        fail("FORMAL_AUTHORITY", "bundle base_ref 不在 snapshot 容許集合")
    return {"gate": gate}


def check_version(root: Path, bundle: dict) -> dict:
    version = read_json(root / "VERSION.json")
    blueprint = version.get("blueprint") or {}
    expected = blueprint.get("sha256") or blueprint.get("public_sha256")
    if expected != sha_file(root / "MASTER-BLUEPRINT.md"):
        fail("VERSION_BLUEPRINT", "VERSION blueprint digest 不符")
    vb = version.get("bundle") or {}
    for key in ("revision", "bundle_digest", "content_digest", "scope_state"):
        if vb.get(key) != bundle.get(key):
            fail("VERSION_BUNDLE", f"VERSION bundle.{key} 不符")
    if version.get("verification", {}).get("g05_g08") == "PASS":
        fail("VERSION_PRODUCT", "G05–G08 不得標 PASS")
    if version.get("product_status") in ("QUALIFIED", "DELIVERED", "CLOSED"):
        fail("VERSION_PRODUCT", "產品狀態不得冒充完工")
    return {"version": version}


def run_checks(root: Path, public: bool = False,
               source_root: Path | None = None,
               allow_hold: bool = True) -> dict:
    bundle_info = check_bundle(root, root / "bundle")
    bundle = bundle_info["bundle"]
    check_projections(root, bundle, bundle_info["packs"])
    spec = check_spec_cases(root)
    sources = check_sources(root, spec, source_root)
    trace = check_trace(root, spec, sources)
    dag = check_dag(root)
    check_tasks_md(root, dag)
    check_pack_semantics(bundle_info["packs"], spec, sources, dag)
    check_subject(root, bundle)
    gate = check_gate(root, bundle, public)
    check_manifest(root, bundle)
    version = check_version(root, bundle)
    if gate["gate"]["status"] != "READY" and not allow_hold:
        fail("GATE_STATE", "gate 仍是 HOLD")
    checks = [
        "bundle_members_and_digests", "pack_mirrors", "spec_case_equality",
        "source_registry", "traceability_bidirectional", "dag_cycle_and_mutex",
        "tasks_md", "construction_gate", "version_coherence",
        "pack_semantics", "subject_binding", "manifest_coherence",
    ]
    return {
        "state": "PASS",
        "checks": checks,
        "requirements": len(spec["reqs"]),
        "cases": len(spec["cases"]),
        "tasks": len(dag["rows"]),
        "bundle_digest": bundle["bundle_digest"],
        "content_digest": bundle["content_digest"],
        "target_ref": bundle["target_ref"],
        "gate": gate["gate"]["status"],
        "public": public,
    }


def _mini_copy(root: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("VERSION.json", "MASTER-BLUEPRINT.md", "dag.tsv",
                 "construction-gate.json", "CONSTRUCTION-GATE.md",
                 "MANIFEST.json"):
        shutil.copyfile(root / name, dest / name)
    for name in ("bundle", "packs", "openspec", "cases", "sources"):
        shutil.copytree(root / name, dest / name)
    (dest / "evidence").mkdir()
    for name in ("subject-manifest.json", "source-drift.md"):
        src = root / "evidence" / name
        if src.is_file():
            shutil.copyfile(src, dest / "evidence" / name)
    gate_path = dest / "construction-gate.json"
    gate = read_json(gate_path)
    gate["formal_root"] = "private-only"
    gate["formal_root_scope"] = "private"
    gate_path.write_text(json.dumps(gate, ensure_ascii=False, indent=2) + "\n",
                         encoding="utf-8")


def selftest(root: Path) -> dict:
    results = []
    with tempfile.TemporaryDirectory(prefix="ckrs-ambp-selftest-") as td:
        base = Path(td) / "base"
        _mini_copy(root, base)

        def expect(code: str, label: str, mutate) -> None:
            work = Path(td) / label
            shutil.copytree(base, work)
            mutate(work)
            try:
                run_checks(work, public=True)
            except Violation as exc:
                if exc.code != code:
                    fail("SELFTEST", f"{label}: 預期 {code} 實得 {exc.code}")
                results.append({"case": label, "rejected": code})
                return
            fail("SELFTEST", f"{label}: 未被拒絕")

        def mutate_case(work: Path) -> None:
            path = work / "cases" / "cases.tsv"
            lines = path.read_text(encoding="utf-8").splitlines()
            cells = lines[1].split("\t")
            cells[3] = "篡改後仍宣 PASS"
            lines[1] = "\t".join(cells)
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        def mutate_spec(work: Path) -> None:
            path = work / "openspec" / "changes" / "build-ckrs" / "specs" / \
                "ckrs" / "product-foundation" / "spec.md"
            text = path.read_text(encoding="utf-8")
            path.write_text(text.replace(
                "**THEN** 新乾淨 Codex session",
                "**THEN** 已驗證新乾淨 Codex session"), encoding="utf-8")

        def mutate_trace(work: Path) -> None:
            path = work / "sources" / "traceability.tsv"
            lines = path.read_text(encoding="utf-8").splitlines()
            cells = lines[1].split("\t")
            cells[1] = "C10"
            lines[1] = "\t".join(cells)
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        def mutate_source(work: Path) -> None:
            path = work / "sources" / "sources.json"
            data = read_json(path)
            data["requirements"][0]["source_refs"] = []
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                            encoding="utf-8")

        def mutate_dag(work: Path) -> None:
            path = work / "dag.tsv"
            lines = path.read_text(encoding="utf-8").splitlines()
            cells = lines[1].split("\t")
            cells[1] = "C10"
            lines[1] = "\t".join(cells)
            text = "\n".join(lines) + "\n"
            path.write_bytes(text.encode("utf-8"))
            (work / "bundle" / "dag.tsv").write_bytes(text.encode("utf-8"))
            manifest_path = work / "bundle" / "bundle.json"
            manifest = read_json(manifest_path)
            for item in manifest["files"]:
                if item["path"] == "dag.tsv":
                    item["sha256"] = sha_bytes(text.encode("utf-8"))
            recompute_bundle(manifest, work / "bundle")
            manifest_path.write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8")
            sources_path = work / "sources" / "sources.json"
            sources = read_json(sources_path)
            for row in sources["dag"]:
                if row["task_id"] == "C01":
                    row["depends_on"] = "C10"
            sources_path.write_text(
                json.dumps(sources, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8")

        def mutate_gate(work: Path) -> None:
            path = work / "construction-gate.json"
            data = read_json(path)
            data["subject_sha256"] = "0" * 64
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                            encoding="utf-8")

        def mutate_pack_with_recomputed_digest(work: Path) -> None:
            pack = work / "bundle" / "packs" / "02-domain-requirements.md"
            text = pack.read_text(encoding="utf-8")
            pack.write_text(text.replace("REQ-CKRS-32", "REQ-CKRS-XX"),
                            encoding="utf-8")
            manifest_path = work / "bundle" / "bundle.json"
            manifest = read_json(manifest_path)
            for item in manifest["files"]:
                item["sha256"] = sha_file(work / "bundle" / item["path"])
            recompute_bundle(manifest, work / "bundle")
            manifest_path.write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8")
            shutil.copyfile(pack, work / "packs" / "02-domain-requirements.md")

        expect("SPEC_CASE_MISMATCH", "case_expected", mutate_case)
        expect("SPEC_CASE_MISMATCH", "spec_then", mutate_spec)
        expect("TRACE_MISMATCH", "trace_fk", mutate_trace)
        expect("SOURCE_MISSING", "source_refs", mutate_source)
        expect("DAG_CYCLE", "dag_cycle", mutate_dag)
        expect("GATE_SUBJECT", "gate_subject", mutate_gate)
        expect("PACK_SEMANTIC", "pack_recomputed_digest",
               mutate_pack_with_recomputed_digest)
    return {"state": "PASS", "negative_cases": results}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path,
                        default=Path(__file__).resolve().parents[1])
    parser.add_argument("--source-root", type=Path)
    parser.add_argument("--public", action="store_true")
    parser.add_argument("--allow-hold", action="store_true")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.selftest:
            print(json.dumps(selftest(args.root), ensure_ascii=False, indent=2))
            return 0
        result = run_checks(args.root, public=args.public,
                            source_root=args.source_root,
                            allow_hold=args.allow_hold)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except Violation as exc:
        print(f"FAIL-CLOSED: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001 - fail closed with a visible reason
        print(f"FAIL-CLOSED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
