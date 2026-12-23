#!/usr/bin/env python3
"""Build deterministic R0 support artifacts from local run-dir receipts."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

RUN = Path(__file__).resolve().parent
CREATED_AT = "2026-12-23T09:50:00+00:00"
PLAN_SHA = "e2a6df11d89a9851ad278db564cce90363eb41b6097a937eaeae842dca77489a"


def read_json(name: str) -> dict:
    return json.loads((RUN / name).read_text(encoding="utf-8"))


def write_json(name: str, payload: dict) -> None:
    (RUN / name).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def write_csv(name: str, rows: list[dict], columns: list[str]) -> None:
    with (RUN / name).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


PACKAGE_STATES = {
    "FDE-01": "PARTIAL_LOCAL",
    "FDE-02": "PARTIAL",
    "FDE-03": "PARTIAL",
    "FDE-04": "PARTIAL",
    "FDE-05": "PARTIAL",
    "FDE-06": "PARTIAL",
    "FDE-07": "PARTIAL",
    "FDE-08": "PARTIAL_OPEN_P0",
    "FDE-09": "BLOCKED",
    "FDE-10": "PARTIAL",
    "FDE-11": "OPEN",
    "FDE-12": "NOT_RUN_FOR_V1",
}

NEXT_ACTIONS = {
    "FDE-01": "版本六欄釘清；取得 FDE 0.4.0 exact source/tree/tests/ZIP 或改回可驗 0.2.0 label；保留 dirty 不清理",
    "FDE-02": "取得真 Native host session/time overlap/worktree raw；維持 AES 唯一 writer/terminal 負例",
    "FDE-03": "typed RCA trigger、unknown→CKRS C08 隔離 repro；SPEC/CODE/TOOL/INTENT 路由負例",
    "FDE-04": "Grant/lease/fence 與 crash matrix 正反例；UNKNOWN readback reconcile，APPLIED idempotent",
    "FDE-05": "JIT context 十欄保真、≤3 active Native children、disjoint worktree 與真 host receipt",
    "FDE-06": "同一 SBB decision_id/digest 於 PACK03/04 與 FDE TRC readback；selected!=installed",
    "FDE-07": "代表性 business slice RED→GREEN、真入口 behaviour readback，不能 fixture echo",
    "FDE-08": "候選 parser 修 A1/A2 正反例；exact Oracle/subject/cases/raw/exit；保留舊全 cases",
    "FDE-09": "解 CKRS binding；fresh RRR→ABAR 12 軸→Grant；施工後另 fresh FSAR",
    "FDE-10": "授權目標隔離 install、真 entrypoint invoke、readback、失敗回 LKG；不得用舊 r12 probe",
    "FDE-11": "跨域 held-out prefab lifecycle 與 matched Native/r12/candidate 真 telemetry；缺測 null",
    "FDE-12": "待 FDE01–11、Core12、K12、BC12 證據齊與 Owner CR；僅交 R0-18 整合輸入",
}

inventory = read_json("source-inventory.json")
machine = read_json("plan-machine-summary.json")

packages = []
for pkg in machine["packages"]:
    pid = pkg["id"]
    packages.append(
        {
            "id": pid,
            "global_parent": pkg["r0_mapping"],
            "dependencies": pkg["depends_on"],
            "artifact": pkg["artifact"],
            "research_gate": pkg["research_gate"],
            "engineering_gates": pkg["engineering_gates"],
            "plan_status": pkg["status"],
            "research_status": PACKAGE_STATES[pid],
            "next_action": NEXT_ACTIONS[pid],
            "gap_scope": "RG-FDE-01..12 / FDE-G01..18; not an approved gate",
        }
    )

rdcr_p0 = [
    "FDE-RCR01",
    "FDE-RCR02",
    "FDE-RCR03",
    "FDE-RCR04",
    "FDE-RCR07",
]
all_p0 = [f"FDE-CR{i:02d}" for i in list(range(1, 21)) + [27, 28]] + rdcr_p0
all_p1 = [f"FDE-CR{i:02d}" for i in list(range(21, 27)) + [29, 30, 31, 32]] + [
    "FDE-RCR05",
    "FDE-RCR06",
    "FDE-RCR08",
]

dag = {
    "schema_version": 1,
    "kind": "AesPaasesFdeStackR0DAG",
    "created_at": CREATED_AT,
    "subject": machine["baseline"]["ref"],
    "plan_version": "AES-R0-FDE-RESEARCH-2026.12.23-plan.1",
    "main_plan_sha256": PLAN_SHA,
    "claim_ceiling": "PLAN_ONLY",
    "status": "LIMITED",
    "construction_authorized": False,
    "host_authenticity_verified": False,
    "plan_status": "FAIL-CLOSED",
    "packages": packages,
    "required_research_gates": [
        {"id": f"RG-FDE-{i:02d}", "status": "NOT_RUN", "meaning": "formal research exit only"}
        for i in range(1, 13)
    ],
    "candidate_engineering_gates": [
        {"id": f"FDE-G{i:02d}", "status": "NOT_RUN", "meaning": "candidate engineering gate; not a GitHub required check"}
        for i in range(1, 19)
    ],
    "test_tracking_range": "FDE-T01..FDE-T54",
    "test_groups": [
        {"range": "FDE-T01..T10", "domain": "RCA"},
        {"range": "FDE-T11..T30", "domain": "Execute / Grant / Effect / Context"},
        {"range": "FDE-T31..T42", "domain": "Assure / A1-A2 / Reviewer / FSOC"},
        {"range": "FDE-T43..T54", "domain": "Deliver / CEE / immutability"},
    ],
    "cr_risk_register": {
        "fde_cr_range": "FDE-CR01..FDE-CR32",
        "fde_p0": [f"FDE-CR{i:02d}" for i in list(range(1, 21)) + [27, 28]],
        "fde_p1": [f"FDE-CR{i:02d}" for i in list(range(21, 27)) + [29, 30, 31, 32]],
        "research_cr_range": "FDE-RCR01..FDE-RCR09",
        "research_p0": ["FDE-RCR01", "FDE-RCR02", "FDE-RCR03", "FDE-RCR04", "FDE-RCR07"],
        "research_p1": ["FDE-RCR05", "FDE-RCR06", "FDE-RCR08"],
        "nonblocking_optional": ["FDE-RCR09"],
        "all_p0": all_p0,
        "all_p1": all_p1,
        "counts": {"p0": len(all_p0), "p1": len(all_p1), "nonblocking": 1},
    },
    "open_p0_in_machine_summary": machine["open_p0"],
    "summary_note": "machine summary open_p0 lists 13 of 27 P0 risks; it is a subset, not proof that the remaining P0 risks are closed.",
    "four_core_gaps": [
        "FDE_SOURCE_VERSION_AND_ARTIFACT",
        "CROSS_CORE_CKRS_SBB_ABAR_RRR_FSAR",
        "NATIVE_HOST_EFFECT_INSTALL_ROLLBACK",
        "ASSURE_A1_A2_CEE_TELEMETRY_FRESH_FSAR",
    ],
    "release_blocked": True,
    "source_provenance": "LOCAL_FILES_AND_GITHUB_CONNECTOR_PLUS_OPERATOR_FED_WEB",
}
write_json("fde-plan-dag.json", dag)

done_local = [
    ("FDE-ENV-01", "AES/CKRS version、doctor、loop status、manifest verify", "aes-version.json; aes-doctor.json; aes-loop-status.json; aes-manifest-verify.json"),
    ("FDE-ENV-02", "PA repo HEAD/status、plugin-dist version、ZIP SHA、PA CLI 0.1.0", "paases-head.txt; paases-repo-status.txt; paases-cli-version.txt; fde-plugin-version-matrix.json"),
    ("FDE-ENV-03", "mounted 0.4.0 vs local 0.2.0 逐檔比對：caches metadata/skills only", "fde-plugin-version-matrix.json"),
    ("FDE-ENV-04", "pre-existing dirty compiler.py 保留、diff/hash 對照，不清理", "paases-preexisting-dirty-diff.txt; paases-dirty-compiler-sha256.txt"),
    ("FDE-METHOD-01", "CKRS exhaustive brief + jit-init O0-O8；FDE-12 27 hits/RCA 1488 hits", "brief.json; jit-state.json; searches/fde12/query-ledger.json; searches/rca/query-ledger.json"),
    ("FDE-LANE-01", "3 原生唯讀子代理：FDE 主計畫／藍圖與前案／PA+AES runtime", "native-plan/native-plan.json; native-plan/lane-1.md; native-plan/lane-2.md; native-plan/lane-3.md"),
    ("FDE-EXT-01", "2026-11-01 後外部資料研究增量與反證（SUPPORT only）", "external-research.md"),
    ("FDE-CANON-01", "canonical research-report.md 與 strict report audit", "research-report.md; report-audit.json"),
    ("FDE-EVID-01", "evidence-verify 2 claims/8 records→1 origin/2 INSUFFICIENT；challenge 4 candidates RESISTED", "evidence-case.json; evidence/evidence-result.json; challenge-case.json; challenges/o6/challenge-result.json"),
    ("FDE-GAP-01", "O4 四個 gaps→O1b/O3b 定向重讀；殘餘 gaps 保留 OPEN", "gap-closure.md"),
    ("FDE-PLAN-01", "FDE01-FDE12 DAG、PLAN、TASKS、coverage/current-state matrices", "fde-plan-dag.json; PLAN.md; TASKS.md; coverage-matrix.csv; current-state-gap-matrix.csv"),
    ("FDE-DELIV-01", "source manifest、evidence ledger、reverse audit、manifest verify", "source-manifest.json; evidence-ledger.md; reverse-audit.md; delivery-manifest.json"),
]
done_tasks = [
    {"id": tid, "action": action, "status": "DONE_LOCAL", "evidence": evidence}
    for tid, action, evidence in done_local
]

cr_actions = [
    ("CR-FDE-01", "版本六欄與 FDE 0.4.0/0.2.0 labels vs ZIP bytes 不一致；Owner 指定真實 artifact", "BLOCKED_OWNER_DECISION", "FDE-01"),
    ("CR-FDE-02", "取得完整 FDE 0.4.0 source/tree/tests/ZIP/commit，或更正 profile/lock/AGENTS 回可驗 0.2.0", "OPEN", "FDE-01"),
    ("CR-FDE-03", "tag immutable vs force-update 文字衝突；按 no-force/new-version 候選待裁決", "BLOCKED_OWNER_DECISION", "FDE-10"),
    ("CR-FDE-04", "typed RCA routing／unknown→CKRS C08；禁止 generic trigger 亂派與猜根因", "OPEN", "FDE-03"),
    ("CR-FDE-05", "SBB同一 decision_id/digest 於 PACK03/04 與 FDE TRC 真 readback；legacy consumer 負例", "OPEN", "FDE-06"),
    ("CR-FDE-06", "FSAR A1/A2 parser 正反例；不能用摘要冒充完成或更窄 regex", "OPEN", "FDE-08"),
    ("CR-FDE-07", "Grant/lease/fence/AES唯一 effect 權威；PA subordinate 與 UNKNOWN crash matrix", "OPEN", "FDE-04"),
    ("CR-FDE-08", "真 Native host child/worktree/time overlap raw；否則 SERIAL_NATIVE/LIMITED", "OPEN", "FDE-02"),
    ("CR-FDE-09", "RRR→ABAR→FSAR 分層、fresh reviewer、同 subject/digest 與撤銷", "BLOCKED_OWNER_DECISION", "FDE-09"),
    ("CR-FDE-10", "106 committed universe=14 active+92 inherited；新 v1 REQ mapping 不縮分母", "OPEN", "FDE-11"),
    ("CR-FDE-11", "真安裝目的地 entrypoint/consumer readback/LKG rollback；不用舊 r12 probe", "OPEN", "FDE-10"),
    ("CR-FDE-12", "CEE 缺 telemetry null；配對 Native/r12/candidate 才量，不作 superiority hard gate", "OPEN", "FDE-11"),
    ("CR-FDE-13", "保留現有 GitHub required check identity，不更名、不新增 required context", "OPEN", "FDE-10"),
    ("CR-FDE-14", "保留 pre-existing dirty compiler.py；不得 reset/commit 或用作 canonical", "BLOCKED_OWNER_DECISION", "FDE-01"),
]
cr_tasks = [
    {"id": cid, "decision": text, "status": status, "owner_package": pkg}
    for cid, text, status, pkg in cr_actions
]

future_blocked = [
    {"id": "FDE-BUILD-01", "action": "Owner CR → 唯一 AMBP → fresh ABAR（12 軸）→ AES Grant", "status": "BLOCKED_NOT_AUTHORIZED"},
    {"id": "FDE-BUILD-02", "action": "bounded Execute/Assure/Deliver（最多 3 rounds、同根因 2 策略）", "status": "BLOCKED_NOT_AUTHORIZED"},
    {"id": "FDE-BUILD-03", "action": "UNKNOWN readback reconcile、APPLIED idempotent、NOT_APPLIED 至多一次", "status": "BLOCKED_NOT_AUTHORIZED"},
    {"id": "FDE-BUILD-04", "action": "真產品隔離 install → 入口 readback → rollback LKG", "status": "BLOCKED_NOT_AUTHORIZED"},
    {"id": "FDE-BUILD-05", "action": "fresh FSOC/Oracle/FSAR、同 digest Mission acceptance、另 release grant", "status": "BLOCKED_NOT_AUTHORIZED"},
]

tasks = {
    "schema_version": 1,
    "kind": "AesPaasesFdeStackR0Tasks",
    "created_at": CREATED_AT,
    "research_status": "LIMITED",
    "claim_ceiling": "PLAN_ONLY",
    "construction_authorized": False,
    "host_authenticity_verified": False,
    "done_local": done_tasks,
    "packages": [
        {
            "id": pkg["id"],
            "status": pkg["research_status"],
            "artifact": pkg["artifact"],
            "next_action": pkg["next_action"],
        }
        for pkg in packages
    ],
    "cr_actions": cr_tasks,
    "future_blocked": future_blocked,
    "summary": {
        "done_local_count": len(done_tasks),
        "package_count": len(packages),
        "cr_action_count": len(cr_tasks),
        "future_blocked_count": len(future_blocked),
        "formal_research_gates_passed": 0,
        "formal_engineering_gates_passed": 0,
        "formal_tests_passed": 0,
    },
}
write_json("tasks.json", tasks)

goal_plan_tasks = {
    "schema_version": 1,
    "kind": "GoalPlanTasks",
    "created_at": CREATED_AT,
    "goal": {
        "objective": "完成 AES-PA-ASES FDE Stack 微重構 R0 研究整合、FDE01-FDE12 DAG、現況/意圖/需求/痛點/技術選型/反證/RCA、PLAN/TASKS、證據與推送；施工與 Release 保持未授權。",
        "status": "LIMITED",
        "claim_ceiling": "PLAN_ONLY",
        "construction_authorized": False,
        "host_authenticity_verified": False,
        "canonical_report": "research-report.md",
    },
    "plan": dag,
    "tasks": tasks,
}
write_json("goal-plan-tasks.json", goal_plan_tasks)

gap_rows = [
    ("G01", "FDE 版本／bytes", "AES profile/lock/AGENTS label FDE 0.4.0；local plugin-dist plugin.json 0.2.0；lock ZIP SHA 8df9acbd… 等於 local 0.2.0 ZIP", "fde-plugin-version-matrix.json; AES/core/profiles/aes-joint.json:13; AES/core/AES.lock.json:55,59", "版本六欄一致；Owner CR 決定真實 source/artifact", "P0", "INSUFFICIENT_OPEN"),
    ("G02", "mounted 0.4.0 cache", "11 files vs local 10；只有 plugin.json/.codex-plugin 不同；skills/refs 全部 same；無 src/scripts/tests；displayName仍0.2.0", "fde-plugin-version-matrix.json:11-80", "取得完整 runtime source/tree/tests/ZIP 才可稱新版", "P0", "METADATA_ONLY"),
    ("G03", "dirty compiler.py", "src/pa_ases/compiler.py 未提交 +6行 SBB_DECISION 文字投影；worktree SHA a17f… vs HEAD blob 4302…；無 digest/consumer/tests", "paases-preexisting-dirty-diff.txt; paases-dirty-compiler-sha256.txt", "保留，不走 reset/commit；Owner feature CR 或 rollback", "P0", "OPEN"),
    ("G04", "doctor 範圍", "AES doctor 檢 profile/bundle/optional CKRS，不檢查 PA live plugin semver；CKRS 0.7 vs pin 0.6 BINDING_MISMATCH", "aes-doctor.json", "不得以 doctor ok 推論 FDE 0.4.0 可用", "P1", "OBSERVED"),
    ("G05", "FDE 0.4 exact source", "無現行 FDE 0.4 series 完整 source/tests/ZIP；mounted cache 只是 metadata/skills；r12 結果非 v1 subject", "fde-plugin-version-matrix.json; prior fullstack/BC R0", "Owner CR、source pin 與 fresh tests；否則 FDE01 BLOCKED", "P0", "BLOCKED"),
    ("G06", "CKRS binding", "CKRS mounted 0.7.0 tree 5419… vs AES product pin 0.6.0 tree 6ec1… → BINDING_MISMATCH", "aes-doctor.json; ckrs-version.json", "解版本／adapter 同 digest consumer；解除前 FDE09/11 BLOCKED", "P0", "BLOCKED"),
    ("G07", "QMD/AIKD", "前 CKRS R0：QMD model missing、AIKD PARTIAL_PREVIEW；不得以摘要取代 raw", "prior CKRS R0; CKRS version", "原 ZIP/NRTV/模型真證據補齊；只可用 raw/lexical 誠實標示", "P1", "OPEN"),
    ("G08", "SBB→TRC 同 digest", "SBB selected 不等 installed；dirty 只文字投影；PACK03/04 與 FDE TRC 同 decision digest 未證", "AES/src/aes/tool_realization.py; capability_routing.py; FDE plan:71,327-343", "versioned consumer、Grant 後才 install、legacy 負例", "P0", "OPEN"),
    ("G09", "RRR/ABAR/FSAR", "無 fresh v1 ABAR pre-grant、無新 subject FSAR；r12 FSAR 舊且 TEST_ENV_ONLY", "prior fullstack fsar-review.json; AES/AGENTS.md:27", "三層分開；舊 review 新 subject 即 invalid", "P0", "BLOCKED"),
    ("G10", "Assure A1/A2", "r12 FSAR A1 trailing non-summary accepted；A2 decorated valid summary rejected；未有候選 patched raw 正反例", "AES/evidence/r12/full-scope/fsar-review.json; FDE plan:90-93", "先補 trailing junk DENY/valid decorated PASS，保留舊 cases", "P0", "OPEN"),
    ("G11", "exact-set 與 skip", "pytest exit0、summary、skip/xfail、fixture echo 不足以證明業務完成；需 exact subject/Oracle/case/raw", "AES/src/aes/paases_evidence.py; full_scope.py; FDE plan:92-94", "exact case ledger、raw returncode、subject/oracle digest", "P0", "OPEN"),
    ("G12", "Native host raw", "3 子代理只是 research lanes；沒有 v1 true Native child/time overlap/worktree receipt", "native-plan/native-plan.json; aes-loop-status.json", "真 host raw 或 SERIAL_NATIVE/LIMITED；不以 Python worker 充數", "P0", "INSUFFICIENT"),
    ("G13", "Grant/lease/fence", "AES orchestrator 與 PA gate/recovery 程式存在；未有 v1 live ALLOW/DENY 正反、stale plan/expired lease/other lane fence", "AES/src/aes/orchestrator.py; PA src/pa_ases/gate.py; execution.py", "同 scope fresh Grant、effect 唯一 AES 權威", "P0", "PARTIAL"),
    ("G14", "UNKNOWN effect", "effects_v2.py 與 recovery.py 契約已讀；無 crash between applied/readback 的 v1 raw；不能 timeout 重送", "AES/src/aes/effects_v2.py; PA src/pa_ases/recovery.py", "stable effect_id、readback reconcile、APPLIED idempotent、NOT_APPLIED once", "P0", "PARTIAL"),
    ("G15", "JIT Task/Context", "routing/PlanRevision 與 policy 存在；無十欄 mandatory context equality、漏 safety/rollback/AC 負例、Skill progressive raw", "FDE plan:85-90,835-857; capability_routing.py", "context constraint-set equality；≤3 active native child/disjoint worktree", "P1", "PARTIAL"),
    ("G16", "Prefab/CEE", "無跨域 held-out prefab；CEE 無 matched Native/r12/candidate telemetry；缺測必須 null，DESCRIPTIVE_ONLY", "AES/src/aes/cee.py; FDE plan:412-427,681", "真 telemetry 的三臂配對才可描述；不作 release superiority gate", "P1", "OPEN"),
    ("G17", "真實 install/entry", "r12 install-probe 只是舊 local ZIP/LKG；未有 v1 授權目標 install、真入口 invoke、version/API/consumer readback", "AES/evidence/r12/install-probe.json; FDE plan:399-410", "真安裝目標、入口、readback；不可 ZIP 存在即 PASS", "P0", "OPEN"),
    ("G18", "rollback/LKG", "未有 v1 target 的 rollback drill、LKG restore、修復後再用與 raw", "FDE plan:399-410,507", "保留 LKG、驗回滾與再用，失敗 block release", "P0", "OPEN"),
    ("G19", "106 分母", "106 committed universe=14 active+92 inherited；v1 新 REQ 尚無 mapping/新增；不得縮分母", "prior fullstack fsar-review.json; FDE plan:75-76", "保留 106 並新增 exact v1 mapping；不以 skipped/xfail 補綠", "P0", "OPEN"),
    ("G20", "typed RCA routing", "RCA Specialist R0-R3 與 CKRS C08 分工有規範；generic engineering_fault 觸發三能力是觀察；未有 unknown isolated repro", "capability_routing.py:20-63; FDE plan:84,276-291", "typed routing、unknown 至少兩個 hypothesis、同 repro 單變因", "P1", "PARTIAL"),
    ("G21", "Harness Tax/效益", "無 local matched Native/r12/candidate 的 tokens/wall/rework/held-out 數據；外部論文只 SUPPORT", "external-research.md; plan machine summary", "缺測 null/NOT_MEASURED；J5/外部評測為 optional nonblocking", "P1", "NOT_MEASURED"),
    ("G22", "CI/release 一致", "現行 required check 名與 ruleset 未改；tag policy 有文字衝突；無遠端 v1 release 同 SHA readback", "AES/.github/workflows/validate.yml; AGENTS.md; FDE plan:101", "不更名/新增 required；新 tag no-force，Owner 授權後另 release", "P0", "BLOCKED"),
    ("G23", "外部資料界限", "2026-11-01 後論文/網站均 SEARCH_SURFACED + ATTACHMENT_CITED；未直接 U1 GET bytes/hash 或本地重現", "external-research.md", "只 SUPPORT，不升 VERIFIED；不把作者數字當 AES benchmark", "P1", "SUPPORT_ONLY"),
    ("G24", "歷史與 dirty 保全", "歷史 tags/zip/evidence 未改；pre-existing dirty compiler.py 保留於 PA repo；r12 只作舊 subject 基線", "paases-repo-status.txt; AES git HEAD; prior reports", "不 reset/force/改寫歷史；新 v1 subject 另建證據", "P0", "PRESERVED"),
]
write_csv(
    "current-state-gap-matrix.csv",
    [
        {
            "id": row[0],
            "domain": row[1],
            "observed": row[2],
            "evidence": row[3],
            "target_or_action": row[4],
            "priority": row[5],
            "status": row[6],
        }
        for row in gap_rows
    ],
    ["id", "domain", "observed", "evidence", "target_or_action", "priority", "status"],
)

coverage_rows = []
dimensions = [
    "original_intent",
    "design_intent",
    "requirements",
    "pain_points",
    "goals",
    "comparison",
    "counterevidence",
    "root_cause",
    "recommendation",
    "evidence",
    "limitations",
]
for dim in dimensions:
    coverage_rows.append(
        {"item_type": "dimension", "item": dim, "covered_in": "research-report.md", "status": "COVERED", "notes": "strict report audit"}
    )
for entry in inventory["files"]:
    if entry["group"] == "attachments":
        coverage_rows.append(
            {
                "item_type": "source_file",
                "item": Path(entry["path"]).name,
                "covered_in": "source-manifest.json; research-report.md",
                "status": "REFERENCED",
                "notes": f"lines={entry['lines']}; sha256={entry['sha256'][:20]}…",
            }
        )
    elif entry["group"] == "tutorials":
        coverage_rows.append(
            {
                "item_type": "tutorial",
                "item": Path(entry["path"]).name,
                "covered_in": "source-manifest.json",
                "status": "MECHANICAL_ONLY",
                "notes": "not a semantic PASS; JIT excerpt only",
            }
        )
for pkg in packages:
    coverage_rows.append(
        {
            "item_type": "FDE_package",
            "item": pkg["id"],
            "covered_in": "fde-plan-dag.json; PLAN.md; TASKS.md; research-report.md",
            "status": pkg["research_status"],
            "notes": f"parent={pkg['global_parent']}; deps={','.join(pkg['dependencies'])}",
        }
    )
for i in range(1, 13):
    coverage_rows.append(
        {
            "item_type": "research_gate",
            "item": f"RG-FDE-{i:02d}",
            "covered_in": "fde-plan-dag.json; PLAN.md",
            "status": "NOT_RUN",
            "notes": "formal research gate not PASS",
        }
    )
for i in range(1, 19):
    coverage_rows.append(
        {
            "item_type": "engineering_gate",
            "item": f"FDE-G{i:02d}",
            "covered_in": "fde-plan-dag.json; PLAN.md",
            "status": "NOT_RUN",
            "notes": "candidate only; not a GitHub required check",
        }
    )
for group in dag["test_groups"]:
    coverage_rows.append(
        {
            "item_type": "test_group",
            "item": group["range"],
            "covered_in": "fde-plan-dag.json; TASKS.md; research-report.md",
            "status": "NOT_RUN",
            "notes": group["domain"],
        }
    )
coverage_rows.append(
    {
        "item_type": "risk_register",
        "item": "FDE-CR01..32 + FDE-RCR01..09",
        "covered_in": "fde-plan-dag.json; research-report.md",
        "status": "OPEN_OR_BLOCKED",
        "notes": "27 P0 / 13 P1 / 1 nonblocking; machine summary open_p0 is a 13-item subset",
    }
)
coverage_rows.append(
    {
        "item_type": "external",
        "item": "2026-11-01..2026-12-23 web research",
        "covered_in": "external-research.md; research-report.md",
        "status": "SEARCH_SURFACED_ONLY",
        "notes": "SUPPORT only; no direct U1 bytes hash",
    }
)
write_csv(
    "coverage-matrix.csv",
    coverage_rows,
    ["item_type", "item", "covered_in", "status", "notes"],
)

external_entries = [
    {
        "id": "WEB-FDE-01",
        "title": "When Does Feedback Help?",
        "url": "https://arxiv.org/abs/2612.02313",
        "date": "2026-12",
        "status": "SEARCH_SURFACED_ATTACHMENT_CITED",
        "support": "bounded feedback/early stop/weak verifier caveat; SUPPORT only",
    },
    {
        "id": "WEB-FDE-02",
        "title": "From Verification Failures to Reusable Guidance",
        "url": "https://arxiv.org/abs/2609.39022v4",
        "date": "2026-12-01",
        "status": "SEARCH_SURFACED_ATTACHMENT_CITED",
        "support": "fail-to-guidance candidate; setting limited; SUPPORT only",
    },
    {
        "id": "WEB-FDE-03",
        "title": "When Passing Checks Do Not Establish Completion",
        "url": "https://arxiv.org/abs/2611.22835v2",
        "date": "2026-12",
        "status": "SEARCH_SURFACED_ATTACHMENT_CITED",
        "support": "partial checks != completion; exact scope/authorization; SUPPORT only",
    },
    {
        "id": "WEB-FDE-04",
        "title": "Rethinking Mutation Testing for the LLM Era",
        "url": "https://arxiv.org/abs/2612.16085",
        "date": "2026-12",
        "status": "SEARCH_SURFACED_ATTACHMENT_CITED",
        "support": "spec-derived negative/mutation candidates; not locally reproduced",
    },
    {
        "id": "WEB-FDE-05",
        "title": "HarnessTax",
        "url": "https://arxiv.org/abs/2612.05657",
        "date": "2026-12-03",
        "status": "SEARCH_SURFACED_ATTACHMENT_CITED",
        "support": "thin harness/JIT motivation; no local matched telemetry",
    },
    {
        "id": "WEB-FDE-06",
        "title": "SpecEngineeringBench",
        "url": "https://arxiv.org/abs/2611.32973",
        "date": "2026-11",
        "status": "SEARCH_SURFACED_ATTACHMENT_CITED",
        "support": "exact oracle/negative coverage; SUPPORT only",
    },
    {
        "id": "WEB-FDE-07",
        "title": "LLM Wiki vs Raw",
        "url": "https://arxiv.org/abs/2612.35420",
        "date": "2026-12-21",
        "status": "SEARCH_SURFACED_ATTACHMENT_CITED",
        "support": "raw + JIT query; no all-context assumption",
    },
    {
        "id": "WEB-FDE-08",
        "title": "Thoughtworks Technology Radar Vol.35",
        "url": "https://www.thoughtworks.com/technology-radar/2026/11/",
        "date": "2026-11",
        "status": "SEARCH_SURFACED_ATTACHMENT_CITED",
        "support": "verification/guardrail trend; not AES benchmark",
    },
    {
        "id": "WEB-FDE-09",
        "title": "OpenSpec Radar Trial",
        "url": "https://www.thoughtworks.com/en-de/radar/tools/openspec",
        "date": "2026-11-04",
        "status": "SEARCH_SURFACED_ATTACHMENT_CITED",
        "support": "existing OpenSpec 2.4.1; no second SSOT",
    },
    {
        "id": "WEB-FDE-10",
        "title": "AWS SpecLens production case",
        "url": "https://aws.amazon.com/blogs/migration-and-modernization/agentic-validation-for-specification-driven-development-with-a-production-case-study/",
        "date": "2026-12-08",
        "status": "SEARCH_SURFACED_ATTACHMENT_CITED",
        "support": "spec-derived validation case; one case is not FDE proof",
    },
]

source_manifest = {
    "schema_version": 1,
    "kind": "AesPaasesFdeStackR0SourceManifest",
    "created_at": CREATED_AT,
    "canonical_report": "research-report.md",
    "baseline": {
        "aes_main": inventory["baseline_commit"],
        "paases_main": inventory["paases_head"],
        "main_plan": inventory["main_plan"],
        "main_plan_sha256": PLAN_SHA,
    },
    "source_inventory_ref": "source-inventory.json",
    "source_inventory_sha256": sha256_file(RUN / "source-inventory.json"),
    "date_policy": "freshness=2026-12-23 for local inspection; original file dates unavailable unless recorded",
    "entries": [
        {
            "path": entry["path"],
            "role": entry["role"],
            "group": entry["group"],
            "bytes": entry["bytes"],
            "lines": entry["lines"],
            "sha256": entry["sha256"],
            "date": "2026-12-23",
            "provenance": "LOCAL_READ_ONLY",
        }
        for entry in inventory["files"]
    ],
    "external_support": external_entries,
    "limits": [
        "source inventory is 78 files; strict report-audit covers the 11 attachment/plan Markdown files",
        "tutorials are mechanical inventory / SUPPORT, not semantic PASS",
        "external entries are search-surfaced and attachment-cited, not DIRECT_U1_VERIFIED",
        "all local receipts are TEST_ENV_ONLY; host_authenticity_verified=false",
    ],
}
write_json("source-manifest.json", source_manifest)

print(
    json.dumps(
        {
            "ok": True,
            "packages": len(packages),
            "cr_actions": len(cr_tasks),
            "gap_rows": len(gap_rows),
            "coverage_rows": len(coverage_rows),
            "source_entries": len(source_manifest["entries"]),
            "external_entries": len(external_entries),
        },
        ensure_ascii=False,
    )
)
