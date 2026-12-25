"""Build AMBP r16 construction baseline in the isolated clean AES worktree."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

RUN = Path(__file__).resolve().parents[1]
WS = RUN.parents[1]
REPO = WS / "workstreams/r16ws/AES"
PA = WS / "workstreams/r16ws/AES-PA-ASES"
R16 = REPO / "AMBP/r16"
R14 = REPO / "AMBP/r14"
R15DIR = WS / "research/aes-inner-chain-remediation-plan-2026-12-24/handoff/ambp-r15"
RCA = WS / "research/aes-intent-preservation-rca-2026-12-24"
ANCHOR_SRC = RUN / "lanes/intent/owner_intent_anchors.json"
DESIGN_SRC = RUN / "lanes/design/r16-additive-design.json"
FALLBACK = RUN / "scripts/fallback_design.json"
REVISION = "2026.12.24-r16-fullstack-intent-fidelity-construction"
R14_BUNDLE_DIGEST = "4e0ae29859211e2defa45867e18bfd9ad203f78dac995849845e756d6dfbac9b"


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def write_json(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_text(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def read_tsv(p: Path) -> list[dict]:
    with p.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def canonical_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(obj) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def clean_join(v) -> str:
    if isinstance(v, (list, tuple)):
        return ",".join(str(x).strip() for x in v if str(x).strip())
    return str(v or "")


def adapt_string(s: str) -> str:
    reps = [
        ("AMBP/r15", "AMBP/r16"),
        ("2026.12.24-r15-inner-chain-closure-candidate", REVISION),
        ("6d38d9628b62ee467151f026543fb2bc81f6372f", "1d64a46b44dab13e8d39b055da4b687a591efa10"),
        ("7104d26814309ac4635366db44775df5d9710447", "426ca61ab1258d45b0c65bbc0167d47887e9972b"),
        ("633358414f4d98318646799dda250a323e9d4008", "da459e56521005cfeb932fa2b881402e6799a4a2"),
        ("6d38d96", "1d64a46"),
        ("7104d26", "426ca61"),
        ("6333584", "da459e5"),
        ("3bfb9bf0", "4e0ae298"),
        ("R15", "R16"),
        ("r15", "r16"),
    ]
    for a, b in reps:
        s = s.replace(a, b)
    return s


def adapt_obj(v):
    if isinstance(v, str):
        return adapt_string(v)
    if isinstance(v, list):
        return [adapt_obj(x) for x in v]
    if isinstance(v, dict):
        return {k: adapt_obj(x) for k, x in v.items()}
    return v


def infer_kind(text: str, verification: str) -> str:
    v = f"{verification}".lower()
    if "_audit" in v or "test_ambp_r16_final_audit" in v:
        return "audit"
    if "_negative" in v:
        return "negative"
    if "_positive" in v:
        return "positive"
    low = f"{text} {verification}".lower()
    if "audit:" in low or "audit " in low:
        return "audit"
    if "negative:" in low or "negative " in low:
        return "negative"
    if "positive:" in low or "positive " in low:
        return "positive"
    return "audit"


VALID_REPOS = ("AES", "AES-PA-ASES", "AES-CKRS")
OWNER_LABEL_BY_REPO = {
    "AES": "AES Owner",
    "AES-PA-ASES": "PA-ASES Owner",
    "AES-CKRS": "CKRS Owner",
}


def owner_qualified_scope(owner_repo: str, paths: list[str]) -> str:
    if owner_repo not in VALID_REPOS:
        raise ValueError(f"unknown owner_repo: {owner_repo}")
    out = []
    for p in paths:
        p = str(p).strip().replace("\\", "/")
        if not p:
            continue
        if "::" in p:
            rp, pp = p.split("::", 1)
            if rp != owner_repo:
                raise ValueError(f"scope repo {rp} != owner_repo {owner_repo}: {p}")
            out.append(f"{owner_repo}::{pp}")
        else:
            for prefix in VALID_REPOS:
                if p.startswith(prefix + "/"):
                    p = p[len(prefix) + 1:]
                    break
            out.append(f"{owner_repo}::{p}")
    return ";".join(dict.fromkeys(out))


def scope_pairs_from_row(row: dict) -> list[tuple[str, str]]:
    out = []
    for t in [x.strip() for x in str(row.get("write_scope") or "").split(";") if x.strip()]:
        if "::" in t:
            repo, path = t.split("::", 1)
            out.append((repo, path))
            continue
        found = None
        for repo in VALID_REPOS:
            if t.startswith(repo + "/"):
                found = (repo, t[len(repo) + 1:])
                break
        out.append(found if found else ("AES", t))
    return out


def overlap_pair(a: tuple[str, str], b: tuple[str, str]) -> bool:
    if a[0] != b[0]:
        return False
    x, y = a[1].rstrip("/"), b[1].rstrip("/")
    return x == y or x.startswith(y + "/") or y.startswith(x + "/")


R15_OWNER_OVERLAY = {
    "T209": ("Main", "AES"), "T210": ("PA-ASES Owner", "AES-PA-ASES"),
    "T211": ("PA-ASES Owner", "AES-PA-ASES"), "T212": ("PA-ASES Owner", "AES-PA-ASES"),
    "T213": ("CKRS Owner", "AES-CKRS"), "T214": ("CKRS Owner", "AES-CKRS"),
    "T215": ("Main", "AES"), "T216": ("AES Owner", "AES"),
    "T217": ("AES Owner", "AES"), "T218": ("Main", "AES"),
    "T219": ("Main", "AES"), "T220": ("AES Owner", "AES"),
    "T221": ("AES Owner", "AES"), "T222": ("AES Owner", "AES"),
    "T223": ("AES Owner", "AES"), "T224": ("Main", "AES"),
    "T225": ("Main", "AES"),
}


def normalize_r15_tasks(rows: list[dict], r15_acs: list[dict]) -> list[dict]:
    """Apply r16 overlay: single owner, explicit owner_repo, repo::path scope."""
    import posixpath
    test_files = []
    for ac in r15_acs:
        v = str(ac.get("verification") or "")
        if not v.startswith("planned:"):
            continue
        node = v.split("planned:", 1)[1]
        path = node.split("::", 1)[0]
        if path and path not in test_files:
            test_files.append(path)
    r15_pos_neg = []
    for c in r15_acs:
        node = str(c.get("verification") or "").split("planned:", 1)[-1]
        path = node.split("::", 1)[0]
        if path.endswith(("_positive.py", "_negative.py")) and path not in r15_pos_neg:
            r15_pos_neg.append(path)
    # Only orphaned planned test paths move to T223; paths already owned by
    # another r15 task stay there so r15 tasks remain mutually non-overlapping.
    claimed: set[str] = set()
    for raw in rows:
        for _, path in scope_pairs_from_row(raw):
            claimed.add(path)
    orphan_pos_neg = [p for p in r15_pos_neg if p not in claimed]
    out = []
    for raw in rows:
        tid = raw.get("task_id")
        if tid not in R15_OWNER_OVERLAY:
            out.append(raw)
            continue
        owner, repo = R15_OWNER_OVERLAY[tid]
        paths: list[str] = []
        raw_pairs = scope_pairs_from_row(raw)
        for trepo, path in raw_pairs:
            if trepo != repo:
                raise SystemExit(f"r15 task {tid} cross-repo scope {trepo} vs {repo}: {path}")
            paths.append(path)
        if tid == "T223":
            paths.extend(orphan_pos_neg)
        row = adapt_obj(dict(raw))
        row["owner"] = owner
        row["owner_repo"] = repo
        row["write_scope"] = owner_qualified_scope(repo, list(dict.fromkeys(paths)))
        out.append(row)
    return out


def main() -> int:
    expected_parent = (REPO / "AMBP").resolve()
    if R16.exists():
        if R16.resolve().parent != expected_parent or R16.name != "r16":
            raise SystemExit(f"refuse to remove unexpected target: {R16}")
        shutil.rmtree(R16)
    R16.mkdir(parents=True, exist_ok=False)
    for sub in ("evidence", "acceptance", "blueprint", "bundle", "governance",
                "openspec/changes/build-aes/specs/aes", "full_scope", "validation"):
        (R16 / sub).mkdir(parents=True, exist_ok=True)
    d14 = read_json(R14 / "sources.json")
    d15 = read_json(R15DIR / "sources.json")
    intent_doc = read_json(ANCHOR_SRC)
    design_doc = read_json(DESIGN_SRC if DESIGN_SRC.is_file() else FALLBACK)
    design_source = DESIGN_SRC if DESIGN_SRC.is_file() else FALLBACK
    anchors = intent_doc.get("owner_intent_anchors") or []

    ev_sources = {
        "OWNER-INTENT-ANCHORS.json": ANCHOR_SRC,
        "INTENT-RCA-REPORT.md": RCA / "research-report.md",
        "INTENT-FIDELITY-UPGRADE-PLAN.md": RCA / "deliverable/INTENT_FIDELITY_UPGRADE_PLAN.md",
        "INTENT-GAP-REGISTER.json": RCA / "deliverable/intent-gap-register.json",
        "INNER-CHAIN-REMEDIATION-PLAN.md": WS / "research/aes-inner-chain-remediation-plan-2026-12-24/deliverable/AES_INNER_CHAIN_REMEDIATION_SOLUTION.md",
        "R15-CANDIDATE-FREEZE.md": WS / "research/aes-inner-chain-remediation-plan-2026-12-24/CANDIDATE-FREEZE.md",
        "R16-ADDITIVE-DESIGN.json": design_source,
    }
    for name, srcp in ev_sources.items():
        if not srcp.is_file():
            raise SystemExit(f"missing evidence source: {srcp}")
        shutil.copyfile(srcp, R16 / "evidence" / name)
    shutil.copyfile(RUN / "lanes/design/report.md", R16 / "evidence/R16-DESIGN-LANE-REPORT.md")
    r14_manifest = {
        "schema_version": 1, "kind": "AES_R14_IMMUTABLE_BASELINE_MANIFEST",
        "source_commit": "1d64a46b44dab13e8d39b055da4b687a591efa10",
        "files": [{"path": p.relative_to(R14).as_posix(), "bytes": p.stat().st_size, "sha256": sha_file(p)}
                  for p in sorted(R14.rglob("*")) if p.is_file()],
    }
    write_json(R16 / "evidence/R14-BASELINE-MANIFEST.json", r14_manifest)
    r12 = read_json(REPO / "AMBP/r12/history/sources.json")
    write_json(R16 / "evidence/R12-LINEAGE.json", {
        "schema_version": 1, "kind": "AES_R12_REQUIREMENT_LINEAGE",
        "requirements": [{"id": r["id"], "text": r["text"]} for r in r12["requirements"]],
        "r12_dag_count": len(r12["dag"]), "r12_acceptance_count": len(r12["acceptance_cases"]),
    })

    turns = list(d14["turns"])
    for a in anchors:
        turns.append({
            "id": a["anchor_id"], "role": "explicit", "speaker": "Owner",
            "text": a["verbatim_text"], "locator": a["locator"],
            "sha256": a["redacted_text_sha256"], "source_raw_sha256": a["source_raw_text_sha256"],
            "session_id": a["session_id"], "timestamp_utc": a["timestamp_utc"],
            "line_no": a["line_no"], "ordinal": a["ordinal"],
            "source_kind": "VERIFIED_OWNER_TURN_REDACTED_SNAPSHOT",
            "evidence_ref": f"AMBP/r16/evidence/OWNER-INTENT-ANCHORS.json#{a['anchor_id']}",
            "redaction_applied": a.get("redaction_applied", False),
            "redactions": a.get("redactions", []),
        })
    if any(str(t.get("id", "")).startswith("O-R15") for t in turns):
        raise SystemExit("refusing fake O-R15 turns in r16 sources")

    r15_reqs = adapt_obj(d15["requirements"][130:])
    r15_dags = adapt_obj(d15["dag"][208:])
    r15_acs = adapt_obj(d15["acceptance_cases"][228:])
    r15_traces = adapt_obj(d15["requirement_traceability"][130:])
    if (len(r15_reqs), len(r15_dags), len(r15_acs), len(r15_traces)) != (16, 17, 48, 16):
        raise SystemExit("unexpected r15 additive counts")
    pr15 = {r["req_id"]: r["priority"] for r in read_tsv(R15DIR / "additive-requirements.tsv")}
    for r in r15_reqs:
        r["priority"] = pr15.get(r["id"], "P0")
        r["status"] = "PLANNED_FOR_CONSTRUCTION"
        r["owner_repo"] = "AES-PA-ASES" if "PA" in r["text"][:25] else ("AES-CKRS" if "CKRS" in r["text"][:25] else "AES")
        r["owner"] = OWNER_LABEL_BY_REPO[r["owner_repo"]]
    for ac in r15_acs:
        ac["phase"] = "R15"
        ac["status"] = "PLANNED_FOR_CONSTRUCTION"
        ac["kind"] = infer_kind(str(ac.get("expected") or ""), str(ac.get("verification") or ""))
        if not str(ac.get("verification") or "").startswith("planned:"):
            ac["verification"] = "planned:" + str(ac["verification"]).lstrip()
    r15_dags = normalize_r15_tasks(r15_dags, r15_acs)
    for tr in r15_traces:
        tr["source_refs"] = (
            "AMBP/r16/evidence/OWNER-INTENT-ANCHORS.json#O-PREV-05;"
            "AMBP/r16/evidence/OWNER-INTENT-ANCHORS.json#O-PREV-06;"
            "AMBP/r16/evidence/OWNER-INTENT-ANCHORS.json#O-PREV-07;"
            "AMBP/r16/evidence/INNER-CHAIN-REMEDIATION-PLAN.md;"
            "AMBP/r16/evidence/INTENT-RCA-REPORT.md;"
            "AMBP/r16/evidence/INTENT-FIDELITY-UPGRADE-PLAN.md"
        )
        for k in ("tasks", "workstreams", "acceptance_cases"):
            tr[k] = clean_join(tr.get(k))

    dreqs = sorted(design_doc["requirements"], key=lambda x: x["id"])
    dtasks = sorted(design_doc["tasks"], key=lambda x: int(x["task_id"][1:]))
    dacs = sorted(design_doc["acceptance_cases"], key=lambda x: int(x["id"].split("-")[-1]))
    dtraces = sorted(design_doc["traceability"], key=lambda x: x["requirement"])
    if (len(dreqs), len(dtasks), len(dacs), len(dtraces)) != (10, 10, 30, 10):
        raise SystemExit("design lane additive counts invalid")
    if [r["id"] for r in dreqs] != [f"REQ-AES-{i:03d}" for i in range(147, 157)]:
        raise SystemExit("design requirement ids invalid")
    prior_rows = list(d14["dag"]) + r15_dags
    new_dags = []
    for t in dtasks:
        sc = owner_qualified_scope(t["owner_repo"], t["write_scope"])
        deps = [str(x).strip() for x in (t.get("depends_on") or []) if str(x).strip()]
        my_pairs = scope_pairs_from_row({"write_scope": sc})
        for old in prior_rows:
            if any(overlap_pair(x, y) for x in my_pairs for y in scope_pairs_from_row(old)):
                if old["task_id"] not in deps:
                    deps.append(old["task_id"])
        new_dags.append({
            "task_id": t["task_id"], "depends_on": ",".join(dict.fromkeys(deps)),
            "write_scope": sc, "expected": t["expected"],
            "owner": t.get("owner") or t["owner_repo"], "owner_repo": t["owner_repo"],
            "acceptance": clean_join(t.get("acceptance")),
            "rollback": t.get("rollback") or "revert additive commit; keep legacy read-only ceiling",
            "requirement_refs": clean_join(t.get("requirement_refs")),
        })
    dacs_new = []
    for ac in dacs:
        x = dict(ac)
        x["status"] = "PLANNED_FOR_CONSTRUCTION"
        x["phase"] = "R16"
        x["kind"] = x.get("kind") or infer_kind(str(x.get("expected") or ""), str(x.get("verification") or ""))
        if not str(x.get("verification") or "").startswith("planned:"):
            x["verification"] = "planned:" + str(x["verification"]).lstrip()
        dacs_new.append(x)
    dtraces_new = []
    for tr in dtraces:
        x = dict(tr)
        for k in ("tasks", "workstreams", "acceptance_cases"):
            x[k] = clean_join(x.get(k))
        x["source_refs"] = (
            "AMBP/r16/evidence/OWNER-INTENT-ANCHORS.json#O-CUR-01;"
            "AMBP/r16/evidence/OWNER-INTENT-ANCHORS.json#O-CUR-02;"
            "AMBP/r16/evidence/INTENT-RCA-REPORT.md;"
            "AMBP/r16/evidence/INTENT-FIDELITY-UPGRADE-PLAN.md;"
            "AMBP/r16/evidence/INTENT-GAP-REGISTER.json;"
            "AMBP/r16/evidence/R16-ADDITIVE-DESIGN.json"
        )
        dtraces_new.append(x)
    ws_ids = {r["id"] for r in read_tsv(R14 / "WORKSTREAMS.tsv")}
    for tr in dtraces_new:
        miss = [w for w in tr["workstreams"].split(",") if w and w not in ws_ids]
        if miss:
            raise SystemExit(f"design workstream unknown {miss} in {tr}")
    new_reqs = []
    for r in dreqs:
        nr = dict(r); nr["status"] = "PLANNED_FOR_CONSTRUCTION"; new_reqs.append(nr)
    reqs = list(d14["requirements"]) + r15_reqs + new_reqs
    dags = list(d14["dag"]) + r15_dags + new_dags
    acs = list(d14["acceptance_cases"]) + r15_acs + dacs_new
    traces = list(d14["requirement_traceability"]) + r15_traces + dtraces_new
    if (len(reqs), len(dags), len(acs), len(traces)) != (156, 235, 306, 156):
        raise SystemExit("combined counts invalid")

    non_goals = list(dict.fromkeys(
        list(d14.get("non_goals") or []) + adapt_obj(d15.get("non_goals", [])[15:]) + [
            "r16 不把模型/子代理 prompt、摘要、研究報告或推論升格為 Owner 明示；無 raw evidence 的歷史 turns/inputs 只可 UNVERIFIED_LEGACY。",
            "r16 不把 PLANNED_FOR_CONSTRUCTION 的 r15/r16 AC 或 workstream 偽造成 PASS_TESTED/IMPLEMENTED_LOCAL_TESTED，不宣稱產品已實作或已 release。",
            "r16 不憑 AI 提案固定 SemVer／版本列車／額外 gate／配額；未經 Owner DecisionRecord 僅可 PROPOSED/候選，不得成 mandatory expected/Oracle。",
            "r16 不改寫 AMBP/r14、歷史 tags/ZIP bytes、舊 receipts 或其他 active session WIP；只新增 AMBP/r16 additive construction baseline。",
            "r16 不新增第四 runtime/plugin/scheduler/daemon/第二 canonical intent ledger；PA OIRP 唯一 owner，AES 控制面只綁 receipt/gate，CKRS 只消費 JSON 契約不跨 runtime import。",
        ]))
    domain_terms = list(d14.get("domain_terms") or []) + adapt_obj(d15.get("domain_terms", [])[78:]) + [
        {"term": "IntentAnchor", "meaning": "經 trusted pin、session/turn locator、raw/redacted sha 與 Owner speaker 驗證的不可變原意錨點；synthesized prompt 不得冒充。"},
        {"term": "IntentAtom", "meaning": "從 verified anchor 取出的精確 quote 義務原子，記錄 obligation_type、modality、priority、authority、status/supersedes。"},
        {"term": "IntentProjection", "meaning": "Owner atom 到 Goal/REQ/AC/Plan/handoff 的投影；PRESERVED 必須精確逐字，任何 lossy 變更需 loss_descriptor/drift_codes/semantic_review_ref/owner authority。"},
        {"term": "Trusted Evidence Pin", "meaning": "host/config/不可變 importer 提供的外部 path+sha pin；ledger 不得自帶或自證 evidence 可信。"},
        {"term": "SemanticDelta", "meaning": "以 base/new_sources 自動比對 requirement text/AC expected/turns/non_goals/atoms/projections 的語意變更；受影響 task/AC 必須 stale/recompile。"},
        {"term": "UNVERIFIED_LEGACY", "meaning": "缺 trusted anchor 或 raw evidence 的舊 artifact 唯一允許狀態；可讀但不可產生新 ACCEPTED/VERIFIED。"},
        {"term": "HandoffIntentCapsule", "meaning": "自足交接膠囊：verified anchors、active MUST/MUST_NOT、freeze/pending decisions、ledger/projection digest；link-only handoff 不合格。"},
        {"term": "PLANNED_FOR_CONSTRUCTION", "meaning": "r15/r16 additive AC 在尚未實作前的唯一允許狀態；不得當 PASS_TESTED 或 released。"},
        {"term": "DecisionRecord", "meaning": "Owner explicit/delegated/historical 與 AI proposal 的決策記錄；AI 建議不得未經 Owner 核准進入 mandatory expected/Oracle。"},
    ]
    components = list(d14.get("components") or []) + adapt_obj(d15.get("components", [])[7:]) + [
        {"name": "PA-ASES Intent Fidelity OIRP/Compiler", "role": "IntentAnchor/IntentAtom/IntentProjection/SemanticDelta/trusted-pin 的唯一 canonical owner；AES/CKRS 只消費 JSON receipt。"},
        {"name": "AES Intent Binding & Fidelity Control Gates", "role": "GoalCard/PlanRevision/ResearchRequest/full_scope/review/doctor/HandoffIntentCapsule 控制面綁定與 fail-closed gates；不重寫 PA 語意 parser。"},
        {"name": "CKRS EvidenceSpan Boundary & Persistent Store", "role": "raw content-addressed/append-only store、EvidenceSpan quote-bound 消費、semantic_pass 不強制 true；不跨 runtime import PA。"},
        {"name": "AMBP r16 Self-Check & Negative Harness", "role": "驗 156/235/306、r14/r15 lineage、planned status honesty、intent anchors、scope/ownership、bundle/scope oracle 與 12 類負測。"},
    ]
    contracts = list(d14.get("contracts") or []) + adapt_obj(d15.get("contracts", [])[10:]) + [
        {"name": "r16-intent-authority", "rule": "只有 verified Owner anchor + 外部 trusted pin 可為 OWNER_EXPLICIT；synthesized prompt/O-R15 型文字只可 SYNTHESIZED/AGENT_PROMPT/UNVERIFIED_LEGACY；缺 current Owner locator 即 CURRENT_OWNER_INTENT_MISSING。"},
        {"name": "r16-quote-bound-projection", "rule": "Active atom quote 必須精確 substring；PRESERVED projection 必須精確 quote(s) 串接；lossy 必須完整 loss_descriptor/drift_codes/owner authority；不得 silent paraphrase。"},
        {"name": "r16-semantic-delta", "rule": "semantic_delta 自動偵測 same-ID requirement/AC/turn/non-goal/atom/projection 語意變更；unmapped task/case/recompile fail；空 REVISE fail。"},
        {"name": "r16-intent-binding", "rule": "GoalCard/PlanRevision/ResearchRequest 必綁 intent ledger/projection/digest；任意 objective/goal_digest/stale SUPERSEDED revision fail。"},
        {"name": "r16-intent-review-handoff", "rule": "full_scope/doctor/review 必驗 intent ledger coverage 與 intent_fidelity axis；handoff 必須有自足 HandoffIntentCapsule；link-only fail。"},
        {"name": "r16-ckrs-evidence-boundary", "rule": "CKRS store 必須 content-addressed/append-only；EvidenceSpan 對 raw archive 驗證；semantic_pass 不得由 structure/caller 強制 true；NOT_PERFORMED/INSUFFICIENT 保留。"},
        {"name": "r16-legacy-ceiling", "rule": "缺 trusted evidence 的 legacy 只可 UNVERIFIED_LEGACY；migration additive 且只候選；r14/history bytes 不得改。"},
        {"name": "r16-planned-status-honesty", "rule": "r15/r16 新 78 AC 全 PLANNED_FOR_CONSTRUCTION；唯有實作、正反測試、raw receipt、fresh review 後可升格；不得以文件/版本/摘要冒充。"},
        {"name": "r16-no-proposal-elevation", "rule": "AI 提案 SemVer/版本列車/gate/配額/baseline 必進 DecisionRecord 為 PROPOSED；無 Owner 核准不得進入 mandatory expected/Oracle。"},
        {"name": "r16-self-check-negative", "rule": "required 自檢與負測涵蓋 bundle/digest、r14/r15 immutability、全量、source reverse、scope/ownership、planned status、trusted anchor、CR linkage、tool/coverage、governance；任一 negative 未拒即 FAIL_CLOSED。"},
    ]
    attachments = list(d14.get("attachments") or [])
    for rel in sorted((R16 / "evidence").glob("*")):
        if rel.is_file():
            attachments.append({"name": f"AMBP/r16/evidence/{rel.name}", "bytes": rel.stat().st_size, "sha256": sha_file(rel)})
    source_manifest = {
        "schema_version": 1, "kind": "AES_R16_SOURCE_MANIFEST", "revision": REVISION,
        "sources": [
            {"role": "owner-intent-anchors", "path": "AMBP/r16/evidence/OWNER-INTENT-ANCHORS.json", "sha256": sha_file(R16 / "evidence/OWNER-INTENT-ANCHORS.json")},
            {"role": "intent-rca-report", "path": "AMBP/r16/evidence/INTENT-RCA-REPORT.md", "sha256": sha_file(R16 / "evidence/INTENT-RCA-REPORT.md")},
            {"role": "intent-upgrade-plan", "path": "AMBP/r16/evidence/INTENT-FIDELITY-UPGRADE-PLAN.md", "sha256": sha_file(R16 / "evidence/INTENT-FIDELITY-UPGRADE-PLAN.md")},
            {"role": "inner-chain-remediation-plan", "path": "AMBP/r16/evidence/INNER-CHAIN-REMEDIATION-PLAN.md", "sha256": sha_file(R16 / "evidence/INNER-CHAIN-REMEDIATION-PLAN.md")},
            {"role": "r14-immutable-manifest", "path": "AMBP/r16/evidence/R14-BASELINE-MANIFEST.json", "sha256": sha_file(R16 / "evidence/R14-BASELINE-MANIFEST.json")},
            {"role": "r12-lineage", "path": "AMBP/r16/evidence/R12-LINEAGE.json", "sha256": sha_file(R16 / "evidence/R12-LINEAGE.json")},
            {"role": "additive-design", "path": "AMBP/r16/evidence/R16-ADDITIVE-DESIGN.json", "sha256": sha_file(R16 / "evidence/R16-ADDITIVE-DESIGN.json")},
        ],
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    write_json(R16 / "evidence/R16-SOURCE-MANIFEST.json", source_manifest)

    auth_lines = [
        "# OWNER-AUTHORIZATION — AMBP r16 construction baseline upgrade (2026-12-24)", "",
        "Owner 授權來源：本次 SESSION `01a2a774-4b45-7ec1-a860-ef85989263eb` 的真實 Owner-authored anchors `O-CUR-01`（2026-12-24T09:53:20Z）與 `O-CUR-02`（2026-12-24T11:21:49Z）。", "",
        "## 授權範圍", "",
        "1. 對目前 committed AMBP r14 作 additive 升級，新增 `AMBP/r16/` construction baseline；不改寫 r14 或歷史 bytes。",
        "2. 保留 r14 130 REQ/208 DAG/228 AC 與 r12 106 lineage；併入 r15 修復方案 16/17/48 與本回合 RCA 10/10/30；總計 156 REQ/235 DAG/306 AC。",
        "3. 授權把工作產物 push/readback 到 `shw097-team/AES`；憑證只可記憶體/子程序 env，不進 argv/log/artifact；不得 force push、改 ruleset 或覆寫舊 tags/ZIP bytes。",
        "4. 新版 AMBP 必須完整全量施工；分階段只是順序，不是 MVP/sample/optionalize；r15/r16 新 AC 目前只能 PLANNED_FOR_CONSTRUCTION，不得冒充 PASS_TESTED。",
        "5. 必须完成 15 類自檢/負測與 fresh independent review ACCEPT 0 blocking 後才可結案。",
        "6. 本授權只涵蓋 AMBP r16 construction baseline 升級與研究交付；不自動代表產品 runtime 已升格、release 已發布或 Owner 核准 AI 提議的 SemVer/版本列車。無另行 release grant 只能 sealed HOLD_NO_RELEASE。", "",
        f"Owner anchor evidence：`AMBP/r16/evidence/OWNER-INTENT-ANCHORS.json`（sha256 `{sha_file(R16 / 'evidence/OWNER-INTENT-ANCHORS.json')}`）",
        "Claim ceiling：`TEST_ENV_ONLY`；`host_authenticity_verified=false`。", ""
    ]
    auth_path = R16 / "OWNER-AUTHORIZATION-2026-12-24-r16.md"
    write_text(auth_path, "\n".join(auth_lines))
    auth_sha = sha_file(auth_path)

    sources = {
        "schema_version": 1, "mission_id": "AES", "revision": REVISION,
        "scope_format": {
            "version": "r16-owner-qualified-v1",
            "write_scope_token": "<owner_repo>::<repo-relative-canonical-path>",
            "owner_repo_values": list(VALID_REPOS),
            "applies_to": "T209..T235 (new additive construction tasks)",
            "resolution_rule": "split on first '::' into owner_repo and repo-relative path; reject mismatch with owner_repo field, absolute/.. paths, missing/wildcard/broad paths, or composite owner strings",
        },
        "base_ref": f"bundle-digest:{R14_BUNDLE_DIGEST}", "target_ref": "refs/heads/ambp-r16-20261224",
        "acceptance_ref": "AMBP/r16/acceptance/cases.tsv",
        "scope_ref": "scope:aes-fullstack-r16-intent-fidelity-construction",
        "authorization_ref": "AMBP/r16/OWNER-AUTHORIZATION-2026-12-24-r16.md",
        "turns": turns, "attachments": attachments, "non_goals": non_goals,
        "requirements": reqs, "domain_terms": domain_terms, "components": components,
        "contracts": contracts, "hosts": list(d14.get("hosts") or []),
        "dag": dags, "acceptance_cases": acs, "requirement_traceability": traces,
        "lineage": {
            "baseline_revision": d14.get("revision"), "baseline_bundle_digest": R14_BUNDLE_DIGEST,
            "baseline_sources_sha256": sha_file(R14 / "sources.json"),
            "r12_baseline_revision": d14.get("lineage", {}).get("r12_baseline_revision"),
            "r12_baseline_bundle_digest": d14.get("lineage", {}).get("r12_baseline_bundle_digest"),
            "prior_requirement_count": 130, "prior_dag_count": 208, "prior_acceptance_count": 228,
            "r15_candidate_reference_only": {
                "revision": d15.get("revision"), "sources_sha256": sha_file(R15DIR / "sources.json"),
                "status": "FROZEN_CANDIDATE_READ_ONLY_NOT_OVERWRITTEN", "counts": [16, 17, 48],
            },
            "r16_additive": {
                "requirement_range": "REQ-AES-131..156", "task_range": "T209..T235",
                "acceptance_range": "AC-AES-229..306", "r15_merged_counts": [16, 17, 48],
                "r16_rca_added_counts": [10, 10, 30], "new_rca_requirement_range": "REQ-AES-147..156",
                "new_rca_task_range": "T226..T235", "new_rca_acceptance_range": "AC-AES-277..306",
            },
            "authorization_ref": "AMBP/r16/OWNER-AUTHORIZATION-2026-12-24-r16.md",
            "compatibility": "additive; r14/r15 history immutable; r16 construction baseline only; new AC PLANNED_FOR_CONSTRUCTION",
        },
        "intent_ledger": {
            "schema_version": 1, "contract": "AES_INTENT_FIDELITY_LEDGER_V1_CANDIDATE",
            "evidence_ref": "AMBP/r16/evidence/OWNER-INTENT-ANCHORS.json",
            "evidence_sha256": sha_file(R16 / "evidence/OWNER-INTENT-ANCHORS.json"),
            "required_anchor_ids": [a["anchor_id"] for a in anchors],
            "current_owner_anchor_ids": [a["anchor_id"] for a in anchors if a.get("session_id") == "01a2a774-4b45-7ec1-a860-ef85989263eb"],
            "legacy_turn_policy": "r14 32 turns are stored legacy text without trusted raw provenance; not backfilled to OWNER_EXPLICIT; treated UNVERIFIED_LEGACY unless separately evidenced.",
            "rejected_synthetic_owner_ids": ["O-R15-01", "O-R15-02", "O-R15-03"],
            "required_locators": [a["locator"] for a in anchors], "claim_ceiling": "TEST_ENV_ONLY",
        },
        "r16_construction_policy": {
            "baseline_kind": "CONSTRUCTION_BASELINE_NOT_IMPLEMENTED_RUNTIME",
            "legacy_counts": [130, 208, 228], "additive_counts": [26, 27, 78],
            "total_counts": [156, 235, 306], "new_acceptance_status": "PLANNED_FOR_CONSTRUCTION",
            "r14_immutable": True, "r15_history_immutable": True,
        },
    }
    write_json(R16 / "sources.json", sources)
    return finish_build(R16, REPO, PA, d14, d15, anchors)


def finish_build(r16: Path, repo: Path, pa: Path, d14: dict, d15: dict, anchors: list[dict]) -> int:
    # ---------- DAG TSV / acceptance / traceability ----------
    sources = read_json(r16 / "sources.json")
    reqs, dags, acs, traces = sources["requirements"], sources["dag"], sources["acceptance_cases"], sources["requirement_traceability"]
    with (r16 / "dag.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["task_id", "depends_on", "owner_repo", "owner", "write_scope", "expected", "acceptance", "rollback"])
        for row in dags:
            w.writerow([row.get("task_id", ""), clean_join(row.get("depends_on")), row.get("owner_repo", ""),
                        row.get("owner", ""), row.get("write_scope", ""), row.get("expected", ""),
                        clean_join(row.get("acceptance")), row.get("rollback", "")])
    r14_acc_lines = (r16.parent / "r14/acceptance/cases.tsv").read_text(encoding="utf-8").splitlines()
    lines = list(r14_acc_lines)
    for c in acs[228:]:
        vals = [c["id"], c.get("phase", "R16"), c["requirement"], c.get("expected", ""),
                c.get("verification", ""), c.get("status", "PLANNED_FOR_CONSTRUCTION")]
        vals = [str(v).replace("\t", " ").replace("\r", " ").replace("\n", " ") for v in vals]
        lines.append("\t".join(vals))
    (r16 / "acceptance/cases.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with (r16 / "TRACEABILITY.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["requirement", "tasks", "workstreams", "acceptance_cases", "source_refs"])
        for t in traces:
            w.writerow([t.get("requirement", ""), clean_join(t.get("tasks")), clean_join(t.get("workstreams")),
                        clean_join(t.get("acceptance_cases")), t.get("source_refs", "")])
    write_text(r16 / "TRACEABILITY.md",
               "# TRACEABILITY — AMBP r16\n\n"
               "- 156 REQ / 235 DAG / 306 AC；r14 130/208/228 全文保留；r15 additive 16/17/48 + r16 RCA 10/10/30。\n"
               "- 機器表：`TRACEABILITY.tsv`、`acceptance/cases.tsv`、`dag.tsv`、`sources.json`。\n"
               "- r15/r16 新 AC 皆 PLANNED_FOR_CONSTRUCTION，非已實作收據。\n")
    for rel in ("TOOLCHAIN-REGISTRY.json", "TOOL-COVERAGE.md", "WORKSTREAMS.tsv",
                "WORKSTREAMS-EVIDENCE.tsv", "governance/CR-REGISTER.tsv", "governance/CR-REGISTER.md",
                "governance/OWNERSHIP-ENFORCEMENT.md"):
        dst = r16 / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(r16.parent / "r14" / rel, dst)
    own = read_json(r16.parent / "r14/governance/OWNERSHIP-ENFORCEMENT.json")
    own["revision"] = "2026.12.24-r16-construction"
    own.setdefault("capability_owners", {}).update({
        "intent_fidelity_v1": "AES-PA-ASES", "intent_evidence_store_v1": "AES-CKRS", "intent_binding_gate_v1": "AES",
    })
    own["r16_intent_boundary"] = {
        "owner_canonical": {
            "intent_anchor_atom_projection_semantic_delta": "AES-PA-ASES/src/pa_ases/oirp_v1.py + compiler_v1.py (planned additive modules T226-T228/T234)",
            "intent_binding_full_scope_review_handoff": "AES/src/aes/orchestration.py, plan_registry.py, research_adapter.py, full_scope.py, stages_v1.py, cli.py (T229/T231)",
            "evidence_span_store_semantic_boundary": "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py + r5_contracts.py (T230)",
        },
        "forbidden": [
            "AES must not reimplement PA OIRP/compiler intent parsing",
            "CKRS/PA must not import AES",
            "no fourth runtime/plugin/scheduler/daemon/planner",
            "no second canonical intent ledger",
        ],
        "planned_status": "PLANNED_FOR_CONSTRUCTION",
    }
    own["effective_scope_policy"]["dag_base"] = "AMBP/r16/dag.tsv"
    own["effective_scope_policy"]["r16_planned_tasks_may_name_future_paths"] = True
    own["effective_scope_policy"]["r16_tasks_single_owner_repo"] = True
    own["claim_ceiling"] = "TEST_ENV_ONLY"
    own["host_authenticity_verified"] = False
    write_json(r16 / "governance/OWNERSHIP-ENFORCEMENT.json", own)

    req_by = {r["id"]: r for r in reqs}
    trace_by = {t["requirement"]: t for t in traces}
    cr_header = ["cr_id", "severity", "summary", "requirement", "tasks", "acceptance_cases", "workstreams",
                 "owner", "status", "closure_gate", "closure_required", "closure_evidence",
                 "owner_decision_ref", "owner_decision_status", "rollback"]
    cr_rows = []
    for idx, n in enumerate(range(131, 157), 1):
        rid = f"REQ-AES-{n:03d}"
        r, tr = req_by[rid], trace_by[rid]
        cr_rows.append({
            "cr_id": f"CR-R16-{idx:02d}", "severity": "P0" if r.get("priority") == "P0" else "P1",
            "summary": f"AMBP r16 construction change for {rid}: {str(r.get('text',''))[:120]}",
            "requirement": rid, "tasks": tr["tasks"], "acceptance_cases": tr["acceptance_cases"],
            "workstreams": tr["workstreams"],
            "owner": r.get("owner") or OWNER_LABEL_BY_REPO.get(str(r.get("owner_repo")), "AES Owner"),
            "status": "OPEN_FOR_CONSTRUCTION", "closure_gate": "R16-IMPLEMENTATION-GATE",
            "closure_required": "Implement via owner repo task(s); pass positive/negative/audit AC + r16 self-check + fresh review; legacy only UNVERIFIED_LEGACY.",
            "closure_evidence": "AMBP/r16/evidence/R16-CR-MAP.json",
            "owner_decision_ref": "AMBP/r16/OWNER-AUTHORIZATION-2026-12-24-r16.md",
            "owner_decision_status": "OWNER_AUTHORIZATION_RECORDED_R16_UNIMPLEMENTED",
            "rollback": "Revert additive owner-repo commit(s) for this CR; keep AMBP/r16 planned entry and failed raw; no history rewrite.",
        })
    with (r16 / "governance/R16-CHANGE-REQUESTS.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cr_header, delimiter="\t", lineterminator="\n", extrasaction="ignore")
        w.writeheader(); w.writerows(cr_rows)
    write_json(r16 / "evidence/R16-CR-MAP.json", {
        "schema_version": 1, "kind": "AES_R16_CONSTRUCTION_CR_MAP", "revision": REVISION,
        "cr_count": len(cr_rows),
        "rows": [{"cr_id": r["cr_id"], "requirement": r["requirement"], "tasks": r["tasks"],
                  "acceptance_cases": r["acceptance_cases"], "status": r["status"]} for r in cr_rows],
        "claim_ceiling": "TEST_ENV_ONLY",
    })
    decisions = {
        "schema_version": 1, "kind": "AES_R16_DECISION_RECORDS", "revision": REVISION,
        "decisions": [
            {"decision_id": "DR-R16-001", "question": "是否升級目前 AMBP r14？",
             "chosen": "Owner 授權建立 additive AMBP/r16 construction baseline，整合 r15 remediation 與原意保存 RCA；不覆寫 r14。",
             "proposed_by": "Owner", "authority": "OWNER", "state": "OWNER_APPROVED",
             "approved_by": "Owner", "approved_at": "2026-12-24T11:21:49Z",
             "rationale": "Owner 本回合訊息要求完整升級、自檢、fresh review、push；見 O-CUR-01/02。",
             "source_anchor_ids": ["O-CUR-01", "O-CUR-02"]},
            {"decision_id": "DR-R16-002", "question": "r14 歷史與現行 runtime 如何處理？",
             "chosen": "保留 r14 130/208/228 與歷史 bytes 不變；現行 installed runtime 仍 r14；r16 只作下一個 construction baseline。",
             "proposed_by": "Main", "authority": "HISTORICAL", "state": "OWNER_APPROVED",
             "approved_by": "Owner", "approved_at": "2026-12-24T11:21:49Z",
             "rationale": "Owner 不可縮小施工範圍與保留歷史要求；r16 不宣稱 runtime 升格。"},
            {"decision_id": "DR-R16-003", "question": "是否新增第四 runtime/第二 intent ledger？",
             "chosen": "否；PA OIRP/Compiler 唯一 intent ledger owner；AES 只綁 receipt/gate；CKRS 只消費 JSON 契約。",
             "proposed_by": "Main", "authority": "OWNER_DELEGATED", "state": "OWNER_APPROVED",
             "approved_by": "Owner", "approved_at": "2026-12-24T11:21:49Z",
             "rationale": "沿用既有 AES 全棧邊界與 Owner 外掛要求。"},
            {"decision_id": "DR-R16-004", "question": "是否固定目標版本列車（0.8.0/0.6.0/0.5.0 或 1.1.0）？",
             "chosen": "不固定；列為 AI_PROPOSAL/PROPOSED，待 Owner DecisionRecord 另核准；r16 僅保留 planning label 與 semver 候選。",
             "proposed_by": "AI", "authority": "AI_PROPOSAL", "state": "PROPOSED",
             "approved_by": None, "approved_at": None,
             "rationale": "RCA 證明重視版本號不等於實質升級原意；Owner 本回合未指定 SemVer。"},
            {"decision_id": "DR-R16-005", "question": "遠端 push 與 release grant 是否同一授權？",
             "chosen": "Owner 授權 AMBP r16 研究工作產物 push/readback；不代表產品 runtime release 已批准；無另行 release grant 只能 HOLD_NO_RELEASE。",
             "proposed_by": "Owner", "authority": "OWNER", "state": "OWNER_APPROVED",
             "approved_by": "Owner", "approved_at": "2026-12-24T11:21:49Z",
             "rationale": "Owner 訊息授權上傳工作產物；AMBP r16 仍是 construction baseline。"},
        ],
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    write_json(r16 / "governance/R16-DECISION-RECORDS.json", decisions)
    return compile_and_docs(r16, repo, pa, d14, d15)


def compile_and_docs(r16: Path, repo: Path, pa: Path, d14: dict, d15: dict) -> int:
    sources = read_json(r16 / "sources.json")
    reqs, dags, acs, traces = sources["requirements"], sources["dag"], sources["acceptance_cases"], sources["requirement_traceability"]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(pa / "src"); env["PYTHONDONTWRITEBYTECODE"] = "1"; env["PYTHONUTF8"] = "1"
    bundle_dir = r16 / "bundle"
    proc = subprocess.run([sys.executable, "-B", "-m", "pa_ases", "compile",
                           "--sources", str(r16 / "sources.json"), "--out", str(bundle_dir)],
                          cwd=str(repo), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    write_json(r16 / "evidence/R16-PA-COMPILE-RECEIPT.json", {
        "schema_version": 1, "kind": "AES_R16_PA_COMPILE_RECEIPT",
        "exit_code": proc.returncode, "stdout": proc.stdout[-4000:], "stderr": proc.stderr[-4000:],
        "claim_ceiling": "TEST_ENV_ONLY",
    })
    if proc.returncode != 0 or not (bundle_dir / "bundle.json").is_file():
        print(proc.stdout); print(proc.stderr); return 1
    bundle = read_json(bundle_dir / "bundle.json")
    code = ("import json,sys; from pa_ases.compiler_v1 import validate_bundle_v1; "
            "r=validate_bundle_v1(sys.argv[1]); print(json.dumps(r,ensure_ascii=False))")
    v = subprocess.run([sys.executable, "-B", "-c", code, str(bundle_dir)], cwd=str(repo), env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    write_json(r16 / "evidence/R16-PA-BUNDLE-VALIDATION.json", {
        "schema_version": 1, "kind": "AES_R16_PA_BUNDLE_VALIDATION",
        "exit_code": v.returncode, "stdout": v.stdout[-4000:], "stderr": v.stderr[-2000:],
        "bundle_digest": bundle.get("bundle_digest"), "content_digest": bundle.get("content_digest"),
        "claim_ceiling": "TEST_ENV_ONLY",
    })
    if v.returncode != 0:
        print(v.stdout); print(v.stderr); return 1
    for name in ("01-intent-outcomes.md", "02-domain-requirements.md",
                 "03-architecture-contracts.md", "04-implementation-verification.md"):
        shutil.copyfile(bundle_dir / "packs" / name, r16 / "blueprint" / name)

    req_by = {r["id"]: r for r in reqs}
    spec_lines = ["# AMBP r16 — Canonical Behaviour Specification", "", f"Revision: `{REVISION}`", "",
                  "本 spec 是 AMBP r16 construction baseline 的行為需求投影；r14 130 條保留，r15 16 條與 r16 RCA 10 條 additive；新 AC 皆 PLANNED_FOR_CONSTRUCTION。", ""]
    for n in range(1, 157):
        r = req_by[f"REQ-AES-{n:03d}"]
        spec_lines += [f"## REQ-AES-{n:03d}", "", str(r["text"]), ""]
    write_text(r16 / "openspec/changes/build-aes/specs/aes/spec.md", "\n".join(spec_lines) + "\n")
    task_lines = ["# AMBP r16 — Construction Tasks", "", "| Task | Depends | Owner | Expected | Acceptance |", "|---|---|---|---|---|"]
    for t in dags:
        task_lines.append(f"| {t.get('task_id','')} | {clean_join(t.get('depends_on'))} | {t.get('owner','')} | "
                          f"{str(t.get('expected','')).replace('|','/')} | {clean_join(t.get('acceptance'))} |")
    write_text(r16 / "openspec/changes/build-aes/tasks.md", "\n".join(task_lines) + "\n")
    write_text(r16 / "openspec/changes/build-aes/proposal.md",
               f"# Proposal — AMBP r16 construction baseline\n\n- Additive from r14 `{R14_BUNDLE_DIGEST}`.\n"
               "- Integrates r15 remediation (16 REQ/17 tasks/48 AC) and intent-preservation RCA (10/10/30).\n"
               "- Totals: 156 REQ / 235 DAG / 306 AC. Existing r14 bytes unchanged.\n- Planned new AC: 78; not implementation receipts.\n")
    write_text(r16 / "openspec/changes/build-aes/design.md",
               "# Design — AMBP r16\n\n- 單一 Owner/Main canonical writer；三既有 plugins；不新增第四 runtime/ledger。\n"
               "- PA OIRP/Compiler owns IntentAnchor/IntentAtom/IntentProjection/SemanticDelta.\n"
               "- AES binds Goal/Plan/ResearchRequest/full_scope/review/doctor/HandoffIntentCapsule.\n"
               "- CKRS owns persistent content-addressed EvidenceSpan boundary; semantic_pass 不強制 true.\n"
               "- r14/history 唯讀；r15 保留 research candidate；r16 是下一個 construction baseline。\n")

    # ---------- full-scope contract / oracle ----------
    def scope_digest_local(scope_obj):
        return digest({k: v for k, v in scope_obj.items() if k != "contract_digest"})
    r14_scope = read_json(r16.parent / "full_scope/scope.json")
    cases_by_req = {}
    for c in d14["acceptance_cases"]:
        for rid in str(c.get("requirement") or "").replace(";", ",").split(","):
            rid = rid.strip()
            if rid:
                cases_by_req.setdefault(rid, []).append(c["id"])
    ac_by = {c["id"]: c for c in acs}
    trace_by = {t["requirement"]: t for t in traces}
    req_by = {r["id"]: r for r in reqs}
    outcomes, oracle_cases = [], []
    for n in range(131, 157):
        rid = f"REQ-AES-{n:03d}"
        req, tr = req_by[rid], trace_by[rid]
        cs = [c["id"] for c in acs if c.get("requirement") == rid]
        outcomes.append({
            "id": f"OUT-{rid}",
            "source_refs": [f"AMBP/r16/sources.json#{rid}", "AMBP/r16/evidence/OWNER-INTENT-ANCHORS.json"],
            "necessity": "REQUIRED", "statement": req["text"], "cases": cs,
            "task_ids": [x.strip() for x in tr["tasks"].split(",") if x.strip()],
            "capability_ids": ["INTENT_FIDELITY", "AMBP_R16_CONSTRUCTION"],
            "priority": req.get("priority", "P0"), "acceptance_kind": "EXECUTION",
            "oracle_env": "TEST_ENV_ONLY",
        })
        for cid in cs:
            node = ac_by[cid]["verification"].split("planned:", 1)[-1]
            oracle_cases.append({"id": cid, "outcome_id": f"OUT-{rid}", "kind": "EXECUTION",
                                 "assertion_id": f"{node}#{cid}", "test_node": node.split("::", 1)[0]})
    inherited = []
    for n in range(1, 131):
        rid = f"REQ-AES-{n:03d}"
        inherited.append({
            "id": f"OUT-{rid}",
            "source_refs": [f"AMBP/r14/sources.json#{rid}", f"AMBP/r16/sources.json#{rid}"],
            "cases": cases_by_req.get(rid, []), "parent_revision": d14.get("revision"),
            "parent_bundle_digest": R14_BUNDLE_DIGEST,
            "parent_evidence_ref": "AMBP/r14/full_scope/scope.json",
        })
    spec = {
        "schema_version": 2, "mission_id": "AES", "scope_revision": 14,
        "source_manifest_ref": "AMBP/r16/evidence/R16-SOURCE-MANIFEST.json",
        "source_manifest_sha256": sha_file(r16 / "evidence/R16-SOURCE-MANIFEST.json"),
        "owner_authority_ref": "AMBP/r16/OWNER-AUTHORIZATION-2026-12-24-r16.md",
        "owner_authority_sha256": sha_file(r16 / "OWNER-AUTHORIZATION-2026-12-24-r16.md"),
        "claim_ceiling": "TEST_ENV_ONLY", "parent_scope_digest": scope_digest_local(r14_scope),
        "committed_outcome_count": 156, "outcomes": outcomes, "inherited_outcomes": inherited,
        "authorized_exclusions": [], "cases": oracle_cases,
    }
    write_json(r16 / "full_scope_spec.json", spec)
    fs_env = env.copy(); fs_env["PYTHONPATH"] = str(repo / "src")
    fs_proc = subprocess.run([sys.executable, "-B", str(repo / "scripts/full_scope_gate.py"), "build",
                              "--spec", str(r16 / "full_scope_spec.json"),
                              "--out-dir", str(r16 / "full_scope"), "--root", str(repo)],
                             cwd=str(repo), env=fs_env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    write_json(r16 / "evidence/R16-FULL-SCOPE-BUILD.json", {
        "exit_code": fs_proc.returncode, "stdout": fs_proc.stdout[-4000:], "stderr": fs_proc.stderr[-2000:],
        "claim_ceiling": "TEST_ENV_ONLY",
    })
    if fs_proc.returncode != 0:
        print(fs_proc.stdout); print(fs_proc.stderr); return 1
    write_docs(r16, bundle, d14, d15, outcomes, oracle_cases)
    print(json.dumps({
        "ok": True, "r16": str(r16), "counts": [len(reqs), len(dags), len(acs)],
        "bundle_digest": bundle.get("bundle_digest"), "content_digest": bundle.get("content_digest"),
        "turns": len(sources["turns"]), "attachments": len(sources["attachments"]),
        "owner_anchor_sha256": sha_file(r16 / "evidence/OWNER-INTENT-ANCHORS.json"),
        "owner_auth_sha256": sha_file(r16 / "OWNER-AUTHORIZATION-2026-12-24-r16.md"),
    }, ensure_ascii=False, indent=2))
    return 0


def write_docs(r16: Path, bundle: dict, d14: dict, d15: dict, outcomes: list, oracle_cases: list) -> None:
    readme = [
        "# AES AMBP r16 — Full-Stack Intent-Fidelity Construction Baseline", "",
        f"**Revision:** `{REVISION}`  ", "**Status:** `CONSTRUCTION_BASELINE_READY`（非 runtime 已升格；現行 installed runtime 仍 r14）  ",
        "**Totals:** **156 REQ / 235 DAG / 306 AC**（r14 130/208/228 + r15 remediation 16/17/48 + r16 RCA 10/10/30）  ",
        "**Claim ceiling:** `TEST_ENV_ONLY`；`host_authenticity_verified=false`", "",
        "## 邊界", "",
        "- 本目錄是 additive construction baseline；`AMBP/r14/**` immutable；`AMBP/r15` frozen research candidate 不改。",
        "- 新 78 AC（AC-AES-229..306）全部 `PLANNED_FOR_CONSTRUCTION`，不是已實作 PASS；r14 228 條既有測試狀態保留。",
        "- 26 條 additive REQ（REQ-AES-131..156）全 active、不得切成 MVP／sample／事後 optional；分階段只是施工順序。",
        "- 版本／SemVer／版本列車未由 Owner 固定；AI 提案只能 PROPOSED，見 `governance/R16-DECISION-RECORDS.json`。",
        "- 單一 Owner、Main 唯一 canonical writer；三既有 plugins；PA OIRP 唯一 intent ledger owner；不新增第四 runtime。", "",
        "## 關鍵入口", "",
        "- `sources.json`：完整 156 REQ/235 DAG/306 AC、41 turns、intent ledger contract、lineage。",
        "- `dag.tsv` / `acceptance/cases.tsv` / `TRACEABILITY.tsv` / `WORKSTREAMS.tsv`。",
        "- `bundle/`：PA Blueprint Compiler 產出的六 payload bundle。",
        "- `blueprint/01..04` / `openspec/`：PACK 與可讀規格。",
        "- `governance/R16-CHANGE-REQUESTS.tsv`、`R16-DECISION-RECORDS.json`、`OWNERSHIP-ENFORCEMENT.json`。",
        "- `full_scope_spec.json` / `full_scope/scope.json` / `full_scope/oracle-lock.json`。",
        "- `evidence/OWNER-INTENT-ANCHORS.json`、`R14-BASELINE-MANIFEST.json`、`R16-SOURCE-MANIFEST.json`、`R16-SELF-CHECK.json`、`R16-NEGATIVE-TESTS.json`。",
        "- `validation/validate_r16.py`：自檢與 12 類 negative mutants。", "",
        "## 驗證", "",
        "```powershell",
        "python -B AMBP/r16/validation/validate_r16.py --root . --out AMBP/r16/evidence/R16-SELF-CHECK.json",
        "python -B AMBP/r16/validation/validate_r16.py --root . --negative-tests --out AMBP/r16/evidence/R16-NEGATIVE-TESTS.json",
        "```", "",
        "完整施工前必須 fresh independent review ACCEPT 0 blocking；任何 blocking 只能修正 r16／重新驗證，不得改 Oracle 或把 planned 假冒 PASS。", ""
    ]
    write_text(r16 / "README.md", "\n".join(readme))
    write_text(r16 / "GOAL.md", "\n".join([
        "# GOAL — AMBP r16", "",
        "- 目標：完整落地 156 REQ／235 DAG／306 AC，不縮 scope、不切片。",
        "- 現階段：construction baseline；r15/r16 78 個新 AC 全 `PLANNED_FOR_CONSTRUCTION`。",
        "- 不變量：單一 Owner/Main writer；r14/historical bytes 唯讀；三 plugins/無第四 runtime；all provider/tool/anti-degradation rules 保留。",
        "- 驗證：bundle 六 payload、r16 self-check、12 negative mutants、fresh independent review ACCEPT、push/readback。",
        "- 邊界：`TEST_ENV_ONLY`；`host_authenticity_verified=false`。", ""
    ]))
    write_text(r16 / "IMPLEMENTATION-ENTRY.md", "\n".join([
        "# IMPLEMENTATION-ENTRY — AMBP r16", "",
        "- **Status：** `CONSTRUCTION_BASELINE_READY`（待 Owner clean-branch construction loop；不是 runtime released）。",
        f"- **Revision：** `{REVISION}`；bundle digest `{bundle.get('bundle_digest')}`；content digest `{bundle.get('content_digest')}`。",
        "- **Admitted scope：** 156 REQ / 235 DAG / 306 AC；r15/r16 additive 26 REQ/27 tasks/78 AC 不得縮成 MVP、sample、P0-only 或 optional。",
        "- **施工順序：** 先完成 r15 T209–T225 的 child runtime/packaging/consumer/E2E；再按 T226–T235 順序完成 PA intent ledger → AES binding/gates → CKRS evidence boundary → regression/E2E → governance/final audit。",
        "- **Owner auth：** `OWNER-AUTHORIZATION-2026-12-24-r16.md`；只授權 AMBP r16 升級與 push/readback；不代表 runtime release。",
        "- **Verification：** `python -B AMBP/r16/validation/validate_r16.py --root . --out ...`、negative tests、PA compile/validate receipts、fresh review。",
        "- **Fail-closed：** 任何 missing trust/evidence、planned→pass 假造、scope overlap、r14/r15 mutation、unmapped task/AC/source ref、unbounded version claim → HOLD。", ""
    ]))
    master = [
        "# MASTER-BLUEPRINT — AMBP r16 Full-Stack Intent-Fidelity Construction Baseline", "",
        "## 1. 方案摘要", "",
        "AMBP r16 additive 升級 committed r14；整合前次「AES 全棧／全內鏈 RCA 後續完整可執行修復方案」16 REQ/17 tasks/48 AC，與本回合「原意分析/保存」RCA 10 REQ/10 tasks/30 AC。共 **156 REQ / 235 DAG / 306 AC**；r14 130/208/228 與 r12 106 lineage 全文保留。r16 是新 construction baseline，不是已修改產品 runtime；現行 installed runtime 仍 r14。", "",
        "## 2. Owner 原意與權威", "",
        "- Owner-authored anchors 共 9 則：前次 remediation session 7 則 + 本次 r16 session 2 則；`evidence/OWNER-INTENT-ANCHORS.json` 保存 locator/raw sha/redacted sha/session/timestamp，credential path 已 redacted。",
        "- `O-R15-01..03` 是模型子代理 prompt，不是 Owner 原話；r16 sources 明確拒絕 `O-R15` 及任何 synthesized Owner explicit。",
        "- Owner priority：完整全量、不可切片、不可只做部分；本回合必須 self-check／fresh review／push/readback；所有產物置 AES_Workspace。",
        "- AI proposal（版本列車/SemVer/配額/gate）不得升格 mandatory；DecisionRecord 保留 PROPOSED/OWNER_APPROVED。", "",
        "## 3. 原意/需求閉環（r16 新增 10 REQ）", "",
        "1. **Authority/trusted pin**（REQ-147）：Owner anchor 由 raw transcript + trusted pin + sha/locator/session/turn/speaker 驗證；current Owner prompt missing fail；legacy 只 UNVERIFIED_LEGACY。",
        "2. **Quote-bound atoms + lossy projections**（REQ-148）：Active atom 逐字 quote、modality/priority/authority；PRESERVED exact quote；lossy 需 drift_codes/owner authority；bundle PACK01/02/ledger 對齊。",
        "3. **SemanticDelta**（REQ-149）：same-ID requirement/AC/turn/non_goal/atom/projection 變更自動 stale；unmapped fail；empty REVISE fail。",
        "4. **Goal/Plan/ResearchRequest binding**（REQ-150）：objective/question exact projection；PlanRevision 綁 ledger/delta digest；任意 digest/stale SUPERSEDED fail。",
        "5. **Full-scope/review/doctor/handoff gates**（REQ-151）：intent ledger coverage、intent_fidelity axis、UNVERIFIED_LEGACY、HandoffIntentCapsule；link-only fail。",
        "6. **CKRS persistence & semantic boundary**（REQ-152）：content-addressed/append-only raw store；EvidenceSpan 對 raw bytes/line 驗；semantic_pass 不強制 true。",
        "7. **Legacy/regression/E2E/governance**（REQ-153..156）：legacy migration ceiling、required baseline RED/19-mutant suite、installed-only E2E/handoff roundtrip、trusted authority/DecisionRecord。", "",
        "## 4. r15 全棧內鏈修復（REQ-131..146）", "",
        "保留前次方案全部義務：PA runtime 可安裝化、deterministic child resolver/cache、CKRS production CLI consumption、PA CLI canonical v1 consumption、exclusive write scopes、CR closure 指 child、r14/r16 mirror/archive policy、binding/doctor installed cache、installed-only E2E、child-owned reproducible packaging、child remote readback/HOLD、docs sync、anti-regression、CEE/JIT/prefab boundary、release substance gate、WIP 零信用。歷史 r15 candidate 不覆寫，r16 active overlay 重定向至 r16。", "",
        "## 5. 施工與可追溯", "",
        "- r14 T01–T208、r15 T209–T225、r16 T226–T235 全 active；無 orphan：156/156 trace、235/235 task、306/306 AC。",
        "- r15/r16 78 新 AC 皆 `PLANNED_FOR_CONSTRUCTION`，verification 指向 planned test paths；不得冒充 `PASS_TESTED`。",
        "- 26 個 R16 CR（CR-R16-01..26）連結 REQ↔task↔AC↔workstream↔owner/auth/rollback；狀態 `OPEN_FOR_CONSTRUCTION`。",
        "- r14 89 workstreams/229 tools/30 ADR/20 legacy closed CR 保留；工具/技術/選型/工作流/開源 registry 不降級。", "",
        "## 6. 15 類自檢與負測", "",
        "destructive gap、source reverse、integration regression、drift、requirements coverage、intent fidelity、tool coverage anti-degradation、feasibility、single owner、native E2E autonomy、unattended resume、internal conflict、blocker linkage、governance weight、full-scope no-shrink，全部由 `validation/validate_r16.py` 與 negative harness 驗證；任何缺失 fail-closed。", "",
        "## 7. 邊界與後續", "",
        "- 本地證據 `TEST_ENV_ONLY`；`host_authenticity_verified=false`；FSAR 本地獨立非 host attested；CEE descriptive-only。",
        "- 外部評測/J5/作品授權非阻斷可選。",
        "- 本 AMBP 可直接進入 clean worktree 實作施工；需 Owner 另批准產品版本列車/升格/release。無 release grant 只 sealed HOLD_NO_RELEASE。", ""
    ]
    write_text(r16 / "MASTER-BLUEPRINT.md", "\n".join(master))


if __name__ == "__main__":
    raise SystemExit(main())
