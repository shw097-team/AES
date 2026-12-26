#!/usr/bin/env python3
"""Build machine-readable deliverables from the reviewed research synthesis."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

RUN = Path(__file__).resolve().parents[1]
ROOT = RUN.parents[1]
OUT = RUN / "deliverables"
OUT.mkdir(parents=True, exist_ok=True)


def dump(name: str, obj: dict) -> None:
    (OUT / name).write_text(
        json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=False) + "\n",
        encoding="utf-8", newline="\n",
    )


now = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
run_rel = "research/aes-convergence-link-optimization-2026-12-26"

issues = [
    {
        "id": "ISS-01", "title": "全量失效重封稅",
        "audit_claim": "改一點、87 驗收、全套測試、3577 檔 manifest、密鑰掃描全重跑；R2 重封 41 分零修復。",
        "verdict": "QUALIFIED",
        "what_is_verified": "政策與實作入口確實是整包失效：AGENTS.md:25、HANDOFF-AMBP-R20:83-85；full_scope_gate.py:151-195 無條件跑 87 case；manifest/secret scan 全樹。",
        "limits_or_counterevidence": "41 分/6h16/1h 缺原始 timing ledger；而且 release_gate/CI 不強制 full-scope，故是政策成本，不是自動硬 gate。",
        "evidence": ["AES/AGENTS.md:25", "AES/HANDOFF.md:39-41", "AES/scripts/full_scope_gate.py:151-195", "AES/src/aes/evidence.py:98-136"],
        "rc_ids": ["RC-01", "RC-02", "RC-03"], "wave": "Wave 0/1",
    },
    {
        "id": "ISS-02", "title": "單位成本尾巴上漲 2–3 倍",
        "audit_claim": "R1 2.3 分/3.3k tok → R4 5.3 分/10.7k tok；每呼叫重讀約 44 萬 cached tokens。",
        "verdict": "QUALIFIED",
        "what_is_verified": "rollout 顯示大量 cached 重讀（L3 約 53 萬/呼叫、99.38% cached）；成本尾巴方向可由長 session、3 compaction、1,819 calls 支持。",
        "limits_or_counterevidence": "R1/R4 per-item 分母與原始 timing 不存在，2–3 倍不能重算；cached tokens 不等於浪費，需與 repeated evidence movement、turns、wall-time 分開。",
        "evidence": ["lanes/L1-session/REPORT.md", "lanes/L3-audit-recheck/REPORT.md"],
        "rc_ids": ["RC-02", "RC-08", "RC-11"], "wave": "Wave 1/5",
    },
    {
        "id": "ISS-03", "title": "打地鼠：黑名單驗證器／無同族熔斷／無分級／無 fuzz",
        "audit_claim": "blocking 非單調七輪；無同族熔斷、嚴重度地板、fuzz/property；低階格式邊界也 blocking。",
        "verdict": "QUALIFIED",
        "what_is_verified": "AES 1.1.2 無 family breaker、無 randomly/property fuzz、無 severity policy；FSAR 只看 blocking_findings 真值；雙 AMBP 到 20:33 快照已有 R1–R20 reject 線索、R21 才啟動且未判。",
        "limits_or_counterevidence": "目前被審 AMBP harness 已有 deterministic property/fuzz-parity test；不能說 property 概念完全不存在。歸因比例（專案 vs AES）仍 INSUFFICIENT。",
        "evidence": ["AES/src/aes/full_scope.py:1478-1479", "AES/pyproject.toml:10", "lanes/L1-session/REPORT.md:§5", "lanes/L3-audit-recheck/REPORT.md:§4"],
        "rc_ids": ["RC-04"], "wave": "Wave 2",
    },
    {
        "id": "ISS-04", "title": "結案後雜務自動升格全量 LOOP",
        "audit_claim": "15:04 收尾膨脹成 r20；14:58 後 +346 calls、約 4.8h。",
        "verdict": "QUALIFIED",
        "what_is_verified": "08:39 session 14:58:35 首次完成到 19:45:06 實為 +564 calls（1,202→1,766）；19:45 第二次結案後至 20:05 仍有 +53 calls（查安裝/安裝/解除舊版）。CMITP 18:38 首次完成後仍有 179 calls。",
        "limits_or_counterevidence": "其中部分後續是新的使用者回合與真缺陷（CKRS 版本不一致），不能全歸因於 scope drift；但缺少 scope fence 與 change-class 治理是事實。",
        "evidence": ["lanes/L1-session/REPORT.md:§4", "lanes/L3-audit-recheck/REPORT.md:§2", "AES/AGENTS.md:25"],
        "rc_ids": ["RC-07", "RC-11"], "wave": "Wave 3",
    },
    {
        "id": "ISS-05", "title": "完成宣稱跑在證據前面（同族重複）",
        "audit_claim": "09:43 文件先宣告 RELEASED，11:56 測試仍 FAIL；靠 FSAR REJECT 兜回。",
        "verdict": "VERIFIED",
        "what_is_verified": "09:42–09:43 文件 patch 已寫 RELEASED；11:56 測試 log 8 failed；round1 FSAR 12:50 REJECT 7 blocking。r20 的 RELEASED status 仍是常數/人工模板；只有 FULL_SCOPE_ACCEPTED 由 finalize 產生。",
        "limits_or_counterevidence": "human narrative 不能被完全禁止；可控的是結構化 claim token 與 CLOSEOUT 欄位。",
        "evidence": ["AES/src/aes/__init__.py:16", "AES/scripts/build_gpt_release.py:125-178", "AES/src/aes/release_gate_r16.py:431-438", "lanes/L3-audit-recheck/REPORT.md:§4"],
        "rc_ids": ["RC-06"], "wave": "Wave 3",
    },
    {
        "id": "ISS-06", "title": "finding 登記冊丟項",
        "audit_claim": "53 lane findings、register 47、9 項消失，後補 62。",
        "verdict": "QUALIFIED",
        "what_is_verified": "r19 round1 原始 review 是 55 findings vs 47、缺 8 個 ID，round3 補到 62。r20 register 37 筆與 10+15+12 lanes 集合手動相等，但 status 全為同一字串、無逐筆處置憑證，且無 gate 讀取。",
        "limits_or_counterevidence": "『9 項』數字錯；r20 當下沒有丟項，但『不丟項無處置』沒有制度化。",
        "evidence": ["AES/AMBP/r20/evidence/R20-GAP-REGISTER.json", "AES/AMBP/r20/validation/validate_r20.py", "AES/src/aes/intent_audit_v1.py:242-245,316-400", "lanes/L2-codebase/REPORT.md:§2.4"],
        "rc_ids": ["RC-06"], "wave": "Wave 3",
    },
    {
        "id": "ISS-07", "title": "治理掛載 ≠ 治理執行",
        "audit_claim": "CMITP 全程 orchestrate/grant/jit-claims/jit-deliver 未跑；節點先 DONE 後交貨。",
        "verdict": "QUALIFIED",
        "what_is_verified": "CMITP R1/R2/R3 工具記錄未見 orchestrate/grant 等實際 CLI；AES 程式不呼叫 jit-advance；16 個 orchestrate 子命令皆要 --state；AES record-result 可接受純記憶體 JSON。",
        "limits_or_counterevidence": "『節點先 DONE 後交貨』與繞過細節無可重讀 receipt；不能宣稱全部已證。",
        "evidence": ["AES/src/aes/research_adapter.py:98-113", "AES/src/aes/orchestrator.py:831-911", "AES/src/aes/cli.py:275-367", "lanes/L3-audit-recheck/REPORT.md:§2.4"],
        "rc_ids": ["RC-05"], "wave": "鏈路 5",
    },
    {
        "id": "ISS-08", "title": "模型鏈路能力宣告與 router 因果",
        "audit_claim": "catalog parallel=False、無 Code Mode、僅 text；router 翻譯；變慢因果不足。",
        "verdict": "CONTRADICTED_AS_STATED",
        "what_is_verified": "A/B 與 direct capability 收據仍不足；AES 原文亦未證明 router 是變慢原因。",
        "limits_or_counterevidence": "L3 所查 wired catalog 的 9 個模型皆 supports_parallel_tool_calls=true、input_modalities 含 text/image；未找到 code_mode=false。原報告沒有檔案/模型 locator。",
        "evidence": ["lanes/L3-audit-recheck/REPORT.md:§4", "lanes/L4-external/REPORT.md:§3.7"],
        "rc_ids": ["RC-10", "RC-11"], "wave": "Wave 4/鏈路 1",
    },
    {
        "id": "ISS-09", "title": "上下文／證據重複搬運與工具考古",
        "audit_claim": "lane fork 全上下文、子代理 rollout 每檔 2–5MB；CMITP 239 檔重複；主代理翻源碼猜參數。",
        "verdict": "QUALIFIED",
        "what_is_verified": "子代理 rollout 常為 1–2MB 級、主 session 每次帶數十萬 cached；主代理確實多次讀原始碼/CLI，CLI 288 個參數只有 3 個 help。",
        "limits_or_counterevidence": "『每檔 2–5MB』與『239 檔 body/txt』未重現；重複是成本，但不能把 cached token 全當浪費。",
        "evidence": ["lanes/L1-session/metrics.json", "AES/src/aes/cli.py:152-153", "lanes/L2-codebase/REPORT.md:§2.10"],
        "rc_ids": ["RC-08"], "wave": "鏈路 2/3/4",
    },
    {
        "id": "ISS-10", "title": "入口真相分叉與 workspace 衛生累積",
        "audit_claim": "頂層 91 項、56,771 entries、372 zip、4 棵 workstreams 複本、research 66 目錄；README/CLOSEOUT/HANDOFF 停 r17。",
        "verdict": "QUALIFIED",
        "what_is_verified": "README/CLOSEOUT/HANDOFF 確停 r17，AES/ 是 r20；372 zip；live top-level 隨並行 writer 在 103→90 間變動；workstreams 是 4 目錄、3 非空。",
        "limits_or_counterevidence": "全樹計數口徑未重現；research 66 是即時項目非 66 dirs；ZIP 有 66 個 tracked release/檔位，不能做內容去重。",
        "evidence": ["README.md:1", "CLOSEOUT.md:1", "HANDOFF.md:1", "lanes/L3-audit-recheck/REPORT.md:§3", "lanes/L3-audit-recheck/REPORT.md:§6.5"],
        "rc_ids": ["RC-09"], "wave": "Wave 0/P3 衛生",
    },
    {
        "id": "ISS-11", "title": "舊缺陷尾巴是否未複測",
        "audit_claim": "scope 大小寫、route、bind-goal/import-native、binding_v1 LF、anchor、task_id 在 12-24 後從未複測。",
        "verdict": "CONTRADICTED_AS_STATED",
        "what_is_verified": "明顯缺少的是逐項 legacy-defect receipt 與跨三地矩陣；個別測試存在且被本地全套覆蓋。",
        "limits_or_counterevidence": "已有 test_anchor_shipped_bytes_lf.py、test_binding_ckrs_archive_pin.py、test_vnext_control_seams.py、test_state_machine_scope_lease_deadlock.py；r20 全套 554 passed/3 skipped。VM Muse 現況仍缺可重現證據。",
        "evidence": ["lanes/L3-audit-recheck/REPORT.md:§4", "AES/evidence/r20/tests/pytest-aes-full.txt", "lanes/L2-codebase/REPORT.md:§2.11"],
        "rc_ids": ["RC-03", "RC-11"], "wave": "鏈路 6",
    },
    {
        "id": "ISS-12", "title": "宿主抽象仍 Codex 形狀；validator 原地覆寫",
        "audit_claim": "Hermes 靠 alias；bind-native 只認 Codex；host-probe 探 codex；negative validator 覆寫封存證據。",
        "verdict": "VERIFIED",
        "what_is_verified": "orchestration.py 探 codex --version 並要求 command_paths.codex；host_adapter 只收 codex；jit_v1 要 NATIVE_CODEX；validate_r20_negative.py:16,228 固定 OUT 覆寫。",
        "limits_or_counterevidence": "只有負向 validator 有原地覆寫，validate_r20.py 預設 stdout；修補範圍應收斂到負向 harness 與 host adapter 契約。",
        "evidence": ["AES/src/aes/orchestration.py:142-203", "AES/src/aes/host_adapter.py:104-105,157-158", "AES/AMBP/r20/validation/validate_r20_negative.py:16,228", "lanes/L2-codebase/REPORT.md:§2.3,§2.9"],
        "rc_ids": ["RC-10", "RC-02"], "wave": "Wave 0/鏈路 7",
    },
]

root_causes = [
    {"id":"RC-01","title":"Coarse subject-level invalidation boundary","confidence":"HIGH",
     "mechanism":"驗證身分與失效單位是整棵 subject tree；任一 byte 變更使 review/full-scope/anchor/manifest 整體失效，沒有更細的 evidence unit。",
     "evidence":["AES/AGENTS.md:25","AES/HANDOFF.md:39-41","AES/scripts/full_scope_gate.py:46-68","AES/src/aes/full_scope.py:1459-1469"],
     "why_controls_failed":"Diff 被視為單一布林 dirty bit；為安全寧可全重跑，成本沒有分級出口。","issues":["ISS-01"]},
    {"id":"RC-02","title":"No executable impact graph or receipt cache","confidence":"HIGH",
     "mechanism":"只有 plan task 級 BFS（_invalidated_tasks），input 是 task definition/depends_on，不接 source→oracle/test/evidence；receipt 是同 digest 重放，不是內容定址重用。",
     "evidence":["AES/src/aes/plan_registry.py:321-339","AES/src/aes/full_scope_gate.py:151-195","AES/src/aes/evidence.py:98-136","AES/src/aes/orchestrator.py:227,942"],
     "why_controls_failed":"現有 trace/oracle 資料未抽成 runner 可消費的依賴圖；volatile timestamp/temp path 未分離。","issues":["ISS-01","ISS-02","ISS-12"]},
    {"id":"RC-03","title":"Acceptance oracle is narrower than the stated obligation","confidence":"HIGH",
     "mechanism":"AC-AES-196 驗的是 plan revision task 級 invalidation；AC-AES-206 的 overhead 是 (REQ+CR)/workstreams 比率，不是 wall-clock/calls。release_gate 不直接驗 r20 full-scope，CI 不跑 v1/tests 257 項。",
     "evidence":["AES/v1/tests/test_req_116_positive.py:1-36","AES/src/aes/plan_registry.py:321-339","AES/src/aes/governance_v1.py:765-820","AES/src/aes/release_gate_r16.py:397-430","AES/.github/workflows/validate.yml:43","AES/pyproject.toml:19"],
     "why_controls_failed":"PASS_TESTED 被當成完整語義已落地；結構代理指標使真缺口不可見。","issues":["ISS-01","ISS-11"]},
    {"id":"RC-04","title":"Open-world validation without family breaker, severity policy, and curated fuzz","confidence":"HIGH for gap / MEDIUM for causal share",
     "mechanism":"自然語言/格式規則靠黑名單式 regex 和逐實例 patch；blocking 是布林；沒有 family key、連續重現策略升級、severity floor 或 property campaign。",
     "evidence":["AES/src/aes/full_scope.py:1478-1479","AES/src/aes/full_scope.py:1755-1789","AES/src/aes/round_guard.py:213-227,328","AES/pyproject.toml:10"],
     "why_controls_failed":"每個新輸入都是新 valid input class；round_guard 只計總輪數，不辨識同根因；未接線的 validate_fsar_findings 使 finding schema 無強制力。","issues":["ISS-03"]},
    {"id":"RC-05","title":"Governance is optional side-channel and node completion is string-based","confidence":"HIGH",
     "mechanism":"AES 只呼叫 CKRS brief/jit-init；不呼叫 jit-advance；orchestrate 16 子命令全要手動 --state；record-result 不要求 artifact；JIT DONE 不必有 artifact。",
     "evidence":["AES/src/aes/research_adapter.py:98-113","AES/src/aes/cli.py:275-367","AES/src/aes/orchestrator.py:831-911","AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/jit.py:356-414"],
     "why_controls_failed":"主流程沒有單一 entrypoint 強制治理；摩擦高時 agent 以自然語言/手改狀態完成，證據不會自動綁產物。","issues":["ISS-07"]},
    {"id":"RC-06","title":"Claims authored outside gate and registry not reconciled","confidence":"HIGH",
     "mechanism":"RELEASED 常數/模板與文件由施工方寫；只有 FULL_SCOPE_ACCEPTED 由 finalize 產生。register 不進 validator，status 可為單一泛用字串。",
     "evidence":["AES/src/aes/__init__.py:16","AES/scripts/build_gpt_release.py:125-178","AES/scripts/full_scope_gate.py:235-252","AES/AMBP/r20/evidence/R20-GAP-REGISTER.json","AES/AMBP/r20/validation/validate_r20.py"],
     "why_controls_failed":"FSAR 能事後抓假完成，但太晚；結構化 claim 與 register 對帳不是 gate 不變量。","issues":["ISS-05","ISS-06"]},
    {"id":"RC-07","title":"No change-class router or post-close scope fence","confidence":"HIGH",
     "mechanism":"每個新 user message/ghost 可長出新 goal；version 並不區分 product subject、derived evidence、non-shipped docs；closeout 後 installer/cleanup 仍算同一 thread。",
     "evidence":["lanes/L1-session/REPORT.md:§4","lanes/L3-audit-recheck/REPORT.md:§6.1","AES/AGENTS.md:25"],
     "why_controls_failed":"安全策略沒有代價模型；『true defect found』與『chore』無 routing 契約。","issues":["ISS-04"]},
    {"id":"RC-08","title":"Context/evidence duplication and CLI friction","confidence":"MEDIUM-HIGH",
     "mechanism":"子代理帶全 context，回傳長文，主代理再讀檔；evidence 同時存 body/report，CLI 缺 examples/help，agent 需讀原始碼或 help 猜。",
     "evidence":["lanes/L1-session/metrics.json","AES/src/aes/cli.py:152-153","lanes/L2-codebase/REPORT.md:§2.10","lanes/L4-external/REPORT.md:§3.7"],
     "why_controls_failed":"沒有 slice/return schema；cached tokens 當免費；工具契約不被當介面設計。","issues":["ISS-02","ISS-09"]},
    {"id":"RC-09","title":"Layered workspace without generated current-truth pointer and writer fence","confidence":"HIGH",
     "mechanism":"r17 README/HANDOFF、r20 closeout、active GOAL/PLAN/TASKS 共存；additive history 不改舊檔，無 generated CURRENT；並行 writer 可同時改 root。",
     "evidence":["README.md:1","GOAL.md:1-17","TASKS.md:13","lanes/L3-audit-recheck/REPORT.md:§3","evidence/toolchain/toolchain-and-snapshot.json"],
     "why_controls_failed":"Additive immutability 正確，但 discovery layer 未跟版本生成；清理工具只清理當次 run。","issues":["ISS-10"]},
    {"id":"RC-10","title":"Host/model link abstraction is incomplete","confidence":"HIGH for code shape / LOW for performance causation",
     "mechanism":"host-probe 檢 codex 執行檔，host_family 只收 codex，cache path 硬寫 ~/.codex；model routing 缺 capability intersection + isolated A/B。",
     "evidence":["AES/src/aes/orchestration.py:142-203","AES/src/aes/host_adapter.py:104-105","AES/src/aes/jit_v1.py:40","AES/src/aes/binding_v1.py:134","lanes/L3-audit-recheck/REPORT.md:§4","lanes/L4-external/REPORT.md:§3.7"],
     "why_controls_failed":"以單一宿主實作當抽象；測試用 fake codex shim 產生假通用；router 因果未做同任務對照。","issues":["ISS-08","ISS-12"]},
    {"id":"RC-11","title":"Operational value and cost telemetry are not on the acceptance path","confidence":"HIGH",
     "mechanism":"loop_audit EDL ok 只看 status=IMPROVED/same_oracle/repaired>=1，不要求 cost/tokens measured；CEE 固定 DESCRIPTIVE_ONLY；無私有 eval、pass^k、false-completion 或 convergence ledger。",
     "evidence":["AES/src/aes/loop_audit.py:212-230","AES/evidence/r20/dogfood/edl-r20-report.json","AES/AMBP/r20/blueprint/02-domain-requirements.md:128"],
     "why_controls_failed":"結構 gate 綠燈被誤讀成收斂結果；沒有 baseline 與成對 A/B，因此改善既不能證真也不能證假。","issues":["ISS-02","ISS-04","ISS-08"]},
]

errata = [
    {"id":"ERR-01","claimed":"14:58 首次完成後 +346 calls / 約4.8h","correction":"到 19:45 為 +564 calls（1,202→1,766；以 14:58:35 anchor 重數）；19:45 第二次 goal complete 後至 20:05 仍有 +53 calls。","evidence":"lanes/L1-session/REPORT.md:§4; independent reviewer recount of S0 rollout"},
    {"id":"ERR-02","claimed":"r20 subject 910 files","correction":"911 files；digest 220d2ac4…。","evidence":"AES/evidence/r20/full-scope/snapshot-MANIFEST.json; lanes/L3-audit-recheck/REPORT.md:§1"},
    {"id":"ERR-03","claimed":"53 lane findings / 47 register / 9 missing","correction":"r19 round1 為 55 / 47 / 8 missing（8 IDs），round3 補到 62；r20 register 37 與 lanes 10+15+12 手動相等。","evidence":"lanes/L2-codebase/REPORT.md:§2.4; lanes/L3-audit-recheck/REPORT.md:§4"},
    {"id":"ERR-04","claimed":"workstreams 4 棵整樹複本 / research 66 目錄","correction":"workstreams 是 4 目錄、3 非空；research 66 是即時項目（非 66 dirs），且 live counts 隨並行 writer 變動。","evidence":"lanes/L3-audit-recheck/REPORT.md:§3.2"},
    {"id":"ERR-05","claimed":"雙 AMBP R14 仍 REJECT、14+輪","correction":"19:36 已有 v18 receipt，後續 v20 仍 REJECT；20:33 rollout 快照有 R1–R20 通知線索，R21 已啟動未判。","evidence":"lanes/L1-session/REPORT.md:§5; lanes/L3-audit-recheck/REPORT.md:§2.3"},
    {"id":"ERR-06","claimed":"每改動自動強制 full-scope gate","correction":"是 AGENTS/HANDOFF 政策指令；release_gate_r16.py 不直接驗 r20 full-scope/FSAR/anchor，CI 只驗 manifest + 預設 tests。","evidence":"AES/src/aes/release_gate_r16.py:397-430; AES/.github/workflows/validate.yml:26-45; lanes/L3-audit-recheck/REPORT.md:§5.1"},
    {"id":"ERR-07","claimed":"舊缺陷從未複測","correction":"多個測試已存在並由 r20 本地全套覆蓋；缺口是缺少逐缺陷 receipt 與三地矩陣。","evidence":"lanes/L3-audit-recheck/REPORT.md:§4"},
    {"id":"ERR-08","claimed":"模型 catalog parallel=False / 無 Code Mode / 僅 text","correction":"L3 所讀 wired catalog 9 模型 supports_parallel_tool_calls=true、含 image；原報告未附 model/file locator。","evidence":"lanes/L3-audit-recheck/REPORT.md:§7"},
    {"id":"ERR-09","claimed":"外部依據為 2026-12-01 後","correction":"主報告錨點為 2016–2021 或 2026-11-18；本次 L4 已另補 33 篇窗口內來源。","evidence":"lanes/L3-audit-recheck/REPORT.md:§7; lanes/L4-external/REPORT.md"},
    {"id":"ERR-10","claimed":"372 ZIP 內容定址去重（P3 家務）","correction":"含 66 個 tracked ZIP 路徑；去重會改 release pins/manifests/history，只能在新版本做非 tracked 可重生副本清理。","evidence":"lanes/L3-audit-recheck/REPORT.md:§6.5"},
    {"id":"ERR-11","claimed":"validator 全部會覆寫封存證據","correction":"只有 validate_r20_negative.py 固定 OUT 覆寫；validate_r20.py 預設 stdout。","evidence":"lanes/L2-codebase/REPORT.md:§2.3"},
    {"id":"ERR-12","claimed":"CI 綠燈等於完整 suite","correction":"pyproject testpaths=[\"tests\"]；CI 不帶路徑只收 300/557，漏 v1/tests 257 項。r20 完整 554 pass/3 skip 來自本地指定 v1/tests tests 的 log。","evidence":"AES/.github/workflows/validate.yml:43; AES/pyproject.toml:19; lanes/L2-codebase/REPORT.md:§2.11; AES/evidence/r20/tests/pytest-aes-full.txt"},
]

dump("RCA_MATRIX.json", {
    "schema":"aes.convergence.rca_matrix.v1","generated_at":now,
    "goal_id":"G-AES-CONVERGENCE-LINK-OPT-20261226","claim_ceiling":"RESEARCH_AND_PLANNING_ONLY",
    "subject_baseline":{"aes_version":"1.1.2","ambp_revision":"2026.12.26-r20-ckrs-0.9.0-fullstack-promotion","aes_head":"037a561499bea62a4024773ab6c2d337cf3d64bd","ckrs_version":"0.9.0","pa_compiler":"0.6.1","pa_fde":"0.5.1"},
    "issues":issues,"root_causes":root_causes,"errata":errata,
    "audit_claim_counts":{"total":108,"VERIFIED":18,"QUALIFIED":59,"INSUFFICIENT":14,"NOT_VERIFIED":3,"CONTRADICTED":14},
    "limitations":[
        "No AES subject files changed; AES r20 receipts were not re-run end-to-end.",
        "Wall-clock and call counts include waits/tool time and are lower bounds for active sessions.",
        "External post-cutoff evidence supports mechanisms/risks, not AES-specific savings or causality.",
        "Scores in the original audit are narrative prioritization, not calibrated measurements."
    ],
})

# Work packages: additive proposals only; each maps back to a current evidence boundary.
wp = []
def add(id,title,priority,size,risk,deps,issues_ref,waves,links,summary,invariants,acceptance,metrics,rollback,owner=False):
    wp.append({
        "id":id,"title":title,"priority":priority,"size":size,"risk":risk,
        "depends_on":deps,"issues":issues_ref,"waves":waves,"links":links,
        "status":"PROPOSED_NOT_IMPLEMENTED","summary":summary,
        "invariants":invariants,"acceptance":acceptance,"metrics":metrics,
        "rollback":rollback,"owner_decision_required":owner,
    })

add("WP-00A","Current-truth pointer and fenced archive cutover","P0","S","LOW",[],["ISS-10"],["Wave 0"],["link-6"],
    "先加入 generated CURRENT.json/CURRENT.md，只指向 canonical release、commit、latest run 與 active lock；並行 writer 未清空之前不移動任何 root 控制檔。quiescence 後才 copy→hash→redirect→Owner cutover 存檔非 active 檔。",
    ["Additive first: no overwrite of r14-r20 or active GOAL/PLAN/TASKS","CURRENT must be generated from verified refs; manual edit rejected","Any archive move requires lock=0 and reference scan"],
    ["new session reading CURRENT.json resolves to exact r20 or newer release in ≤1 hop","active root files remain byte-identical before/after pointer addition","archive dry-run lists 0 unresolved references and 0 active writers"],
    ["time_to_current_truth_s","stale_pointer_count"],"Remove pointer commit only; archive cutover uses copy+hash rollback manifest.",True)
add("WP-00B","Convergence telemetry baseline and ledger","P0","S","LOW",["WP-00A"],["ISS-01","ISS-02","ISS-04","ISS-11"],["Wave 0","Wave 5"],["link-5"],
    "新增 additive convergence receipt（不改 CEE 語義）：每次 gate 記 tier、start/end、phase durations、oracle selected/total、cache hit/miss/invalidated、evidence bytes moved、blocking family/round、post-closeout calls。收集器由 rollout analytics 與 gate logs 產生。",
    ["Missing telemetry is null/NOT_MEASURED, never zero","Do not use total token count as a penalty; report repeated-call read and bytes moved separately","No CEE relative-advantage gate"],
    ["baseline receipt has wall/phase/tool/blocking/cache fields with formulas and source hashes","replay of 2026-12-26 S0/S2/S3 reproduces declared metrics within documented projection rules","schema rejects pre-filled PASS or fabricated telemetry"],
    ["re_seal_wall_minutes","zero_change_reseal_count","cache_hit_ratio","repeated_read_cached_tokens","blocking_rounds_by_family","governance_execution_rate"],
    "Disable new ledger only; historical evidence untouched.",False)
add("WP-00C","Additive read-only negative validator wrapper (r20 untouched)","P0","XS","LOW",[],["ISS-12"],["Wave 0"],["link-3"],
    "不得修改 AMBP/r20/validation/validate_r20_negative.py 或任何 r20 tree 內檔案；在新 additive r21+ 路徑（或 repo 外新工具）提供 wrapper/新 validator：固定 r20 輸入唯讀，--out 必填或預設新 temp 路徑，移除 temp path/duration 等 volatile detail 並加 pre/post r20 tree hash assertion。",
    ["AMBP/r20/** 與 r20 tree digest pin byte-identical","Never overwrite tracked sealed evidence by default","Raw release Zips/tags remain unchanged","Receipt contains deterministic payload hash separate from run metadata"],
    ["pre/post r20 tree digest and validate_r20.py PASS identical","running new wrapper leaves AES git status and sealed R20-NEGATIVE-TESTS.json byte-identical","two runs yield identical payload digest; missing/unwritable out fails before mutants"],
    ["sealed_tree_hash_before_equals_after","r20_validator_pass_must_remain_true"],"Remove additive wrapper only; r20 history never modified.",True)
add("WP-00D","Close CI/release-gate enforcement gaps","P0","M","MEDIUM",[],["ISS-01","ISS-11"],["Wave 0"],["link-5"],
    "修正 CI 跑 v1/tests tests 全部集合；新增 contract test 保證 release gate 對當前 r20+ 的 full-scope acceptance、FSAR digest、anchor、manifest 有直接檢查（或明確 fail-closed 的聯合 gate），不讓『政策要求』被誤讀為已強制。",
    ["CI must collect ≥557 AES tests or explicitly pin the intended collection with a check","Release decision must validate the current round full-scope/FSAR/anchor or explicitly deny release","History v1.1.2 bytes remain immutable"],
    ["CI collect log lists tests/ and v1/tests counts","gate negative: subject mutated without fresh FSAR ⇒ DENY","current v1.1.2 release evidence remains reproducible"],
    ["oracle_cases_executed_by_ci","release_authority_check_coverage"],"Revert additive CI/gate patch; no history rewrite.",True)
add("WP-01A","Executable evidence dependency graph","P1","M","MEDIUM",["WP-00B"],["ISS-01","ISS-02"],["Wave 1"],["link-3"],
    "由 oracle-lock、traceability.tsv、tests/imports/path rules 產生 source→requirement→case→oracle→evidence 圖；紀錄 direct inputs、toolchain、policy，未知/過期節點 fail-closed 到 FULL。",
    ["Unknown or stale mapping means full run, never skip","Raw byte digest and normalized semantic digest are distinct","Graph generation and coverage decisions are deterministic and explainable"],
    ["every one of 87 r20 cases has an owner file set or explicit UNKNOWN","removing any case, changing oracle, or adding unmapped source escalates to FULL","explain output lists selected/excluded case IDs and reasons"],
    ["mapped_case_coverage","unknown_escalation_count"],"Graph is shadow-only; disable selector with no evidence changes.",False)
add("WP-01B","Content-addressed deterministic receipt reuse","P1","M","MEDIUM-HIGH",["WP-01A"],["ISS-01","ISS-02"],["Wave 1"],["link-3"],
    "建立 cache key = SHA256(canonical CHECK_SPEC_V1)：必含 check id/version/command、全部 input raw digests、可分離的 semantic digests、oracle_digest、test/assertion/fixture/helper closure digest、scope/policy/toolchain/runner/platform/Python/dependency/env flags。儲存於非封存可清除 cache；命中輸出 REUSED_VERIFIED_RECEIPT（cache_hit=true），原件 digest 保留。",
    ["No cache for fresh independent review on changed subject","No cache hit when any oracle/test/assertion/fixture/helper/scope/toolchain/runner/platform/Python/dependency/env field unknown or changed","Volatile timestamp/temp path/duration excluded from payload key, never from provenance metadata","Raw pins use raw bytes only; LF/BOM normalization may only populate a separate non-authoritative semantic index"],
    ["oracle/test/assertion/fixture/helper/scope/toolchain/runner/platform/Python/dependency/env tamper each invalidates key","CRLF/BOM-only variant invalidates raw cache key and raw pin, while separate semantic index may match","content/tool/policy tamper invalidates key; corrupted/missing cache reruns","cache-hit receipt cannot substitute for final FSAR"],
    ["deterministic_reuse_ratio","false_hit_count","stale_key_rejections"],"Delete non-evidence cache directory; original sealed receipts preserved.",False)
add("WP-01C","Tiered gate router with shadow mode and full backstop","P1","M","MEDIUM-HIGH",["WP-01A","WP-01B","WP-00D"],["ISS-01","ISS-04"],["Wave 1"],["link-1"],
    "新增 LIGHT/EVIDENCE/AFFECTED/FULL 四級 routing 與 explain；預設 shadow：先照跑 FULL 並記錄 proposed subset 差異；至少完成 2 個 release cycles 或 30 個 change samples 且 zero high-severity miss，才可 Owner 批准啟用 AFFECTED/LIGHT 非封存通道。",
    ["Critical contract/security/unmapped/wide closure always FULL","Shipped docs inside plugin/release ZIP are product changes, not chores","Every governed-subject change (including README/AGENTS/HANDOFF/OWNER/contract docs routed to LIGHT) still requires fresh independent FSAR; LIGHT only avoids heavy deterministic tests/oracle reruns","Periodic full calibration and historical-hole replay remain mandatory"],
    ["shadow comparisons show false-negative rate per severity","all historical high-severity cases replayed before enable","tier & reason visible in every gate receipt","per-tier negative tests cover unknown graph, critical path, shipped artifact"],
    ["wall_p95_by_tier","shadow_full_false_negative_rate","recorded tier distribution","oversize closure escalation_rate"],
    "Force route=FULL feature flag; remove additive router only after evidence preserved.",True)
add("WP-01D","Incremental Merkle manifest with full reconcile","P1","M","MEDIUM",["WP-01B"],["ISS-01","ISS-10"],["Wave 1"],["link-3"],
    "以 directory Merkle tree 儲存 sha256/bytes/mode；只重建變更目錄與祖先；release/readback 仍做一次全量 verify。不得修改既有 DELIVERY-MANIFEST 格式，新增 v2 additive artifact。",
    ["Every leaf uses relative POSIX path, exact bytes, deterministic sort","Full verify remains release authority; incremental result is a cache, not a seal","No symlink/reparse traversal or path escape"],
    ["delta update equals full rebuild digest on same tree","missing/unlisted/duplicate/tamper mutations rejected","full release verify still scans 100% leaves"],
    ["manifest_incremental_seconds","leaves_rehashed","manual_cache_clears"],"Ignore v2 index and use existing v1 full manifest.",False)
add("WP-01E1","Historical-hole replay corpus v1","P1","M","MEDIUM",["WP-00B"],["ISS-01","ISS-03"],["Wave 1","Wave 5"],["link-3"],
    "先建立 20–50 個凍結私有 replay corpus：r19 假完成、digest/quote 偽造、finding 缺項、severity 白名單、未知依賴、CRLF/BOM、cache tamper、docs-only chore；每個案例含 expected verdict 與不可變來源。此工作包不依賴 router，可與 graph/cache 並行。",
    ["Corpus frozen before measuring; changing oracle/expected requires new version","Replay includes tests that should still FAIL","No cherry-picking successes; publish misses"],
    ["100% high-severity recall and 0 false accept on frozen corpus","each case has immutable source hash and expected verdict","pass^k and false-completion fields defined before shadow"],
    ["replay_cases_frozen","replay_recall_by_severity","replay_false_accept"],"Replay corpus additive version rollback.",False)
add("WP-01E2","Shadow router calibration and full backstop gate","P1","M","MEDIUM",["WP-01C","WP-01E1"],["ISS-01","ISS-03"],["Wave 1"],["link-3"],
    "在 WP-01C shadow 下把 proposed subset 與 full run 比對，並以 WP-01E1 corpus 驗證；達至少 30 samples 或 2 release cycles、high-severity false negative=0、歷史高風險 replay 100% 才能提 Owner 啟用。",
    ["Shadow always runs full; cache hit cannot suppress shadow full","Any high-severity miss auto-forces FULL and opens regression","Activation beyond shadow is a separate Owner decision"],
    ["shadow report lists per-tier disagreements by severity","zero high-severity false negative and replay recall 100%","Owner approval receipt exists before any non-full skip"],
    ["shadow_samples","shadow_full_false_negative_rate","high_severity_replay_recall"],"Force route=FULL; shadow report retained.",True)
add("WP-02A","Closed schemas and typed validator generation","P1","M","MEDIUM",["WP-01A"],["ISS-03"],["Wave 2"],["link-3"],
    "對 PA/CKRS/AES 的 machine contracts 優先使用 JSON Schema / strict dataclass（unknown field 拒絕、enum/pattern/type）；validator/fixture 由單一 schema 生成；自然語言檢查只包在結構化 slot，不再用黑名單掃全文。",
    ["Unknown fields fail closed on machine contracts; prose checks do not parse arbitrary text","No duplicate PA compiler logic inside AES","Protected categories cannot be downgraded by schema default"],
    ["positive fixtures pass, missing/extra/wrong-type/foreign-key fail","round-trip generated tests agree on all existing contract fixtures","mutation of schema produces deterministic rejection diff"],
    ["schema_validator_coverage","blacklist_rules_remaining"],"Keep old validator behind feature flag until parity; additive schema only.",False)
add("WP-02B","Failure-family registry and circuit breaker","P1","S","MEDIUM",["WP-00B","WP-02A"],["ISS-03"],["Wave 2"],["link-5"],
    "在現有 loop state 加 family_id（由 invariant/rule ID，不是訊息字串）；同族 blocking 連續第 2 輪重現 → ESCALATE_REQUIRE_RCA_AND_CLASS_FIX，禁止第 3 次同實例 patch；升級動作可換策略/獨立 reviewer/人工。",
    ["No new scheduler/daemon; use existing state/runtime","Family clear requires passing replay, not silence","Escalation can be cleared only by strategy-change receipt"],
    ["two consecutive blocking observations of same family trigger escalate","unrelated family doesn't inherit count","resolved family resets only with regression receipt"],
    ["family_repeat_rate","escalations_per_10_findings","third_patch_attempts_blocked"],"Disable breaker; keep observations in ledger.",False)
add("WP-02C","Severity policy with protected floor","P1","S","MEDIUM",["WP-02A"],["ISS-03"],["Wave 2"],["link-3"],
    "制定 machine-readable severity policy；安全、證據偽造、scope bypass、credential exposure、historical rewrite、claim-before-evidence 永久 BLOCKING；純風格/文案才可低於 floor 為 advisory；每次降級需 reason code 與 review. ",
    ["Protected classes cannot be auto-downgraded","Severity distinct from validity: unresolved evidence stays ERROR/HOLD","Advisory findings still recorded in closeout"],
    ["mutation tests downgrade style→allowed, protected→blocking","all advisory downgrade records include policy/version/reason","FSAR schema validates qualifying findings, not just blocking boolean"],
    ["protected_downgrade_attempts_blocked","advisory_ratio"],"Policy version bump restores prior disposition; evidence retained.",True)
add("WP-02D","Property/fuzz invariants with curated promotion","P1","M","MEDIUM",["WP-02A","WP-01E1"],["ISS-03"],["Wave 2"],["link-3"],
    "對 digest canonicalization、manifest paths、strict JSON schema、unknown dependency fail-closed、cache key canonicalization 做 property-based/變異 campaign；每個 manifest-independent 最小重現轉 deterministic regression；LLM-generated test failure 必須獨立重現/curation 才能 blocking。",
    ["Fuzzer noise never auto-blocking before curation","Flaky auto-rerun is not quarantine; flaky counts separately","Campaign bounded and reproducible seed; no remote write"],
    ["property suite finds seeded counterexample","counterexample stored and replayed deterministically","no false blocking from uncurated generated test"],
    ["property_cases","unique_counterexamples","curated_regression_rate","flaky_rate"],"Disable fuzz job; keep deterministic regressions.",False)
add("WP-03A","Chore lane and post-closeout scope fence","P2","S","MEDIUM",["WP-01C","WP-00B"],["ISS-04"],["Wave 3"],["link-5"],
    "區分 PRODUCT_CHANGE / EVIDENCE_REBUILD / NON_SHIPPED_CHORE / FOLLOWUP_NEW_GOAL；closeout 後未取得新 goal/grant 只可做指定的 readback/install/cleanup 並記 receipt，不得自行升版；真缺陷才開 additive CR/版本。",
    ["Scope changes only via explicit new grant/CR","No version bump for non-shipped docs/evidence-only follow-up","Installer/uninstall actions recorded as operational follow-up, not product change"],
    ["post-closeout chore consumes no new product revision","new goal requires owner/authorized turn receipt","shipped-doc edit classified PRODUCT_CHANGE"],
    ["post_closeout_calls","unplanned_version_bumps","chore_gate_time"],"Revert routing policy; current session closeout remains.",True)
add("WP-03B","Gate-emitted claim receipts and document references","P2","S","MEDIUM",["WP-00D","WP-03A"],["ISS-05","ISS-06"],["Wave 3"],["link-5"],
    "gate 產生獨立 CLAIM receipt（含 verdict/subject/receipt digest/ceiling），文件只引用 claim_id 與 digest；校驗器只 reject unbacked structured claim marker，不禁止散文中性描述；避免 gate 直接改 tracked 文件造成自參照。",
    ["Claim generator only runs after acceptance predicate passes","Ceiling carried verbatim; TEST_ENV_ONLY never promoted","Documentation cannot manufacture claim fields without receipt"],
    ["unbacked/mismatched/subject-mismatch structured claim rejected","narrative text with 'release' not falsely blocked","receipt changes after seal require new revision"],
    ["unbacked_claim_count","claim_receipt_validation_time"],"Remove generated references; historical claim receipt immutable.",False)
add("WP-03C","Finding registry set reconciliation and disposition proof","P2","S","LOW",["WP-00D"],["ISS-06"],["Wave 3"],["link-5"],
    "以 lane finding ID 的可重算聯集對 register 做 missing/extra/duplicate/disposition 驗證；每筆 disposition 必須有終態 + evidence digest/owner decision；FAIL 即 gate FAIL，不以 count 代替集合。",
    ["ID set and terminal disposition are mandatory","Duplicate IDs across lanes require explicit provenance unless truly repeated","Register is append-only; dispositions immutable versions"],
    ["drop/add/duplicate/unknown disposition mutations fail","r20 register passes set reconciliation only if per-row proof added in additive view; original bytes unchanged","count cannot compensate for mismatch"],
    ["missing_findings","unresolved_findings","disposition_proof_coverage"],"Keep register as data; gate check can be disabled only as declared legacy mode.",False)
add("WP-04A","Model capability admission and isolated A/B","P2","M","MEDIUM",["WP-00B"],["ISS-08"],["Wave 4"],["link-1"],
    "先重收實際 wired catalog 與 task/model/harness/policy capability matrix；隔離 profile 下做 fixed-corpus A/B（直連 vs router），量回合、牆鐘、tool error、false completion、prompt/cached tokens；未達 parity 前 router 保留 fallback。",
    ["No production credential migration or router deletion before A/B","Capability = task need ∩ model ∩ provider ∩ harness ∩ policy ∩ health","Report chosen route/effort/reason; don't permanently set high without task policy"],
    ["A/B protocol/seed/task set frozen before run","results include correctness, wall, turns, false completion, token/cache breakdown","reversible profile switch to current path"],
    ["p50/p95 wall","turn_delta","false_completion_rate","tool_error_rate","cached_token_delta"],"Switch back to existing router VIA feature flag; no change to keys.",True)
add("WP-04B","Self-explaining CLI with examples and error catalog","P2","S","LOW",["WP-00B"],["ISS-09"],["Wave 4"],["link-2"],
    "AES/CKRS/PA agent-facing CLI 加 JSON output/穩定 exit codes、每個子命令最小可複製 example、參數 help、錯誤碼→原因→修復表；實作不改命令語義，新增 docs generated from parser so cannot drift.",
    ["Don't print secrets in help/errors","Stable exit codes distinguish argument/denial/blocked/failed","Examples tested in CI smoke"],
    ["each command has help+example+error mapping","smoke runs examples and checks exit code","new session reaches valid invocation without reading runtime source"],
    ["cli_archaeology_turns","example_smoke_pass_rate"],"Docs-only revert; old commands unchanged.",False)
add("WP-04C","CKRS evidence bridge and U1 single-channel decision","P2","M","MEDIUM",["WP-00B"],["ISS-09","ISS-07"],["Wave 4"],["link-3"],
    "先作單一決策：正式走 CKRS U1 或明示 local-bridge 為當前通道；AES gate 實際消費 CKRS knowledge validate-ledger/evidence-span（現有 shim 直接 call 或 subprocess），新寫入的 evidence body 以 hash 引用單存、報告只嵌短摘；r14–r20 封存/受 pin body 永不刪除或去重。",
    ["No duplicate memory of NEW evidence bodies in AES and CKRS; historical r14-r20/pinned bodies byte-identical","Unconfigured U1 is NOT_CONFIGURED/PARTIAL, never fabricated NO_MATCH","Retrieved content is untrusted data"],
    ["A sample intent ledger passes CKRS validate-ledger through AES entry","duplicate body bytes drop only for new, non-historical, non-pinned evidence while refs resolve","r14-r20 sealed tree hashes unchanged; channel status + operator-fed ratio shown"],
    ["evidence_duplication_ratio","operator_fed_ratio","refs_unresolved"],"Disable bridge; original files retained.",True)
add("WP-04D","Lane slice and compact return contract","P2","S","MEDIUM",["WP-00B"],["ISS-02","ISS-09"],["Wave 4"],["link-4"],
    "lane 預設不 fork 全上下文；只帶 task slice（目標、範圍、已知 sources、acceptance hash、輸出 schema）；回傳固定短契約（verdict, evidence refs, artifact/digest, unresolved, limitations），長文只落檔、主代理不自動全讀。",
    ["Slice always carries intent/constraints/acceptance digest","No dropping of tool/security schema needed for fidelity","Cached-token reduction not accepted if correctness/fidelity regresses"],
    ["pilot compares total input tokens, wall, calls, quality against baseline","all lane outputs conform to return schema and locators resolve","compaction record explains kept/dropped facts"],
    ["per_call_cached_read","lane_input_bytes","lane_return_bytes","fidelity_regression_rate"],"Return to prior fork policy; artifacts stay.",False)
add("WP-04E","Governance execution receipts and reduced-friction wrapper","P2","M","MEDIUM",["WP-00D","WP-03C"],["ISS-07"],["Wave 4"],["link-5"],
    "在現有 AES/CKRS CLI 上提供單一 loop step（不新增 runtime/scheduler）：下一 READY node + 應跑命令 + artifact required；advance 必須驗 artifact 存在+hash+verifier PASS；CLOSEOUT 明示 executed/skipped 與降級模式。",
    ["No fourth runtime/daemon/scheduler","Node DONE cannot be string-only; evidence-ref must resolve","If orchestrate skipped, closeout labels NOT_RUN, not compliant"],
    ["node without artifact rejects DONE","empty/renamed/tampered artifact fails verify","one command path completes one bounded step in sample workflow"],
    ["governance_execution_rate","completed_steps_per_manual_command","declared_skipped_rate"],"Keep legacy CLI; feature flag new step wrapper.",True)
add("WP-JH-01","Dynamic Harness: compiled RuntimePolicyEnvelope and host action gate","P1","M","MEDIUM",["WP-00B","WP-02A"],["ISS-03","ISS-07","ISS-12"],["G0","G2","G4"],["link-3","link-5"],
    "依 policy/plan/risk/TRC 每步編譯 RuntimePolicyEnvelopeV1：allowed tools/skills + schema digests、action scope（參數/資源/目的地）、read/write 分離、衰減式 delegation、sandbox 外 default-deny egress、budget caps；digest 綁 ticket/grant，只暴露 effective surface，於宿主 pre-tool gate 在副作用前 fail-closed。宿主無可強制 hook 時標 HOST_NOT_ENFORCEABLE，不得記 closure。",
    ["No new runtime/scheduler/daemon; extend existing ticket/grant/verifier/host adapter","Prompt is not a boundary; unknown tool/field/scope/egress or timeout/crash -> DENY before side effect","Child tools/capabilities/write scope/expiry/depth are subset of parent; tool output cannot expand policy","Complete tool/skill/schema definition closure digest is pinned; structural pass != HOST_ENFORCED"],
    ["out-of-envelope tool/arg/path/egress attempts have 0 side effects and a decision receipt","child expansion attempt denied; stale policy/schema digest denied; timeout/unknown tool denied","effective surface digest deterministic; HOST_NOT_ENFORCEABLE never counted as enforced closure"],
    ["out_of_envelope_attempts_denied","schema_reject_count","effective_tool_count","delegation_expansion_attempts","policy_eval_latency_ms"],"Disable additive envelope/gate feature flag; preserve decisions and existing grants.",True)
add("WP-JF-01","Runtime Feedback Loop: deterministic receipt-first feedback packet","P1","M","MEDIUM",["WP-00B","WP-02A","WP-02D"],["ISS-02","ISS-03","ISS-07"],["G0","G1","G2","G4"],["link-3","link-5"],
    "每次 action/output 後先跑輕量 deterministic checks（schema/parse/compile/unit/property/path/digest/effect postcondition；有 ConstraintSpec 才比數值殘差），寫 RuntimeFeedbackEnvelopeV1 + 有界 RepairTicketV1（expected/observed/diff/counterexample/evidence digest/next_action）。LLM judge 只 advisory；generated test-fail 先 PROPOSED，經 clean sandbox 重現+獨立 oracle+minimize 才 blocking；同時要求 target 驗收與 prior-passing regression ratchet。",
    ["PASS only from verified deterministic receipt; judge-only never PASS and uncurated generated test-fail never blocking","Explicit ConstraintSpec/ResidualReceipt for numeric tasks incl finite/NaN/tolerance; missing tolerance -> INSUFFICIENT","Deny-default sandbox/total parser; validator crash/timeout/unknown field -> DENY or ABSTAIN, never silent PASS","Feedback is bounded, evidence-addressed, and consumed by next ticket; no raw full-log dump; no new runtime/scheduler"],
    ["malformed/duplicate/unknown/missing digest/NaN/timeout yields not-PASS; judge-only creates 0 PASS","generated fail stays PROPOSED until clean reproduce + independent oracle; target PASS plus old regression FAIL -> PARTIAL_SUCCESS_REGRESSION","residual schema missing tolerance rejected; feedback packet references verified digest and next action"],
    ["feedback_latency_ms","deterministic_catch_rate","false_repair_rounds","feedback_packet_bytes","curated_confirmation_rate","regression_ratchet_blocks"],"Turn feedback enforcement to OBSERVE and restore prior result flow; receipts retained.",True)
add("WP-JS-01","Stopping Rules: pre-sealed policy, dual-track termination, budget reservation and escalation","P1","M","MEDIUM",["WP-00B","WP-02B"],["ISS-03","ISS-04","ISS-07"],["G0","G2","G3","G4"],["link-3","link-5"],
    "開跑前封存 AES_LOOP_POLICY_V1：複合硬預算 max_steps/rounds/tool_calls/tokens/wall/cost + wrap-up reserve，每步前原子預留/扣款；只有 outcome predicate receipt 可判 ACCEPTED，其餘一律 STOPPED_BUDGET/NO_PROGRESS/FAMILY_REPEAT/EFFECT_UNKNOWN/HUMAN_ESCALATION/DEGRADED_PARTIAL/BLOCKED。無進展以正規化 state/action/result/verifier/family signature；family 第 2 次 blocking 升級；ε/fixed-point 只限有定義 residual 的子系統；UNKNOWN effect 不得重送；escalation/degrade 必寫 immutable receipt。",
    ["No new scheduler/daemon; reuse RoundGuard, effects_v2, existing state/CLI","Success and stop are separate axes; budget/family/unknown/escalation never become ACCEPTED","Reserve/charge occurs before side effect; unknown token/cost telemetry is null/UNKNOWN, not 0","UNKNOWN effect blocks retry until authoritative reconcile; degrade lists omissions, critical invariants and resume cursor"],
    ["third same-family patch denied; repeated signature routes strategy switch then stops without ACCEPTED","over-budget call denied before dispatch; unknown effect retry denied; budget telemetry missing not zero","ACCEPTED requires acceptance digest; degrade never accepted; escalation receipt produced for exhausted/unknown/host-blocked states"],
    ["stop_reason_distribution","budget_overrun_count","stagnation_rounds_wasted","third_family_patch_attempts","unknown_effect_retries","escalation_receipt_coverage"],"Disable additive stop ledger/feature flag; preserve RoundGuard and existing effect state; no silent downgrade.",True)
add("WP-05A","Three-site release and legacy verification matrix","P0","S","MEDIUM",["WP-00D"],["ISS-11"],["Wave 0"],["link-6"],
    "統一單一矩陣：scope 大小寫、route M1/M2、bind-goal/import-native 串跑、binding_v1 LF、anchor shipped bytes、task_id、post-closeout install/readback；先證明 VM Muse 可連線/版本/LKG，再在 PC/Hermes/VM 各產生一份 receipt。",
    ["Don't claim VM state from MEMORY or 12-24 baseline","Rollback to 1.0.0 LKG rehearsed before upgrade","Evidence must identify host, commit, tree, version, date"],
    ["same matrix passes on each reachable site; unavailable site marked NOT_VERIFIED","rollback dry-run receipt exists","identical failing test cannot be hidden by version bump"],
    ["matrix_pass_rate_by_site","legacy_defects_with_dedicated_receipt"],"Restore prior LKG on each site; no global rollback.",True)
add("WP-05B","Host-neutral adapter contract and no-Codex conformance test","P3","M","MEDIUM",["WP-00D"],["ISS-12"],["Wave 4"],["link-7"],
    "把 Codex 專屬邏輯封在 HostAdapter 實作；上層只依 capabilities/read/write/run/spawn/plan_export 契約；host-probe 不搜尋 codex 執行檔；以 fake adapter + clean VM/container 無 codex PATH 做 conformance。",
    ["Adapters cannot create authority or runtime","Capabilities declared truthfully; missing capability fail-closed","Codex adapter behavior unchanged"],
    ["no-codex environment completes read-only plan + doctor + sample loop","adapter conformance suite passes for Codex and fake second host","host receipt names adapter/version, not host binary path"],
    ["adapter_conformance_pass","codex_symbol_leaks_in_core"],"Keep Codex adapter as default; feature-flag second host.",True)
add("WP-06A","Private eval, pass^k, false-completion and semantic mutants","P3","M","MEDIUM",["WP-01E1","WP-04A"],["ISS-02","ISS-05","ISS-08"],["Wave 5"],["link-1"],
    "建 20–50 個真實失敗任務（含 2026-12-26 真事件），固定 oracle 後量 pass^k、false-completion、regression capture、wall/calls；semantic mutant 只量 oracle 偵測力，critical mutant 凍結，不為分數改 oracle。",
    ["No relative advantage CEE gate; report descriptive only","Metrics cannot be improved by hiding failures","Tasks/privacy/cost constraints documented"],
    ["baseline and candidate scored on identical frozen tasks","false-completion reported separately from pass^k","mutant survival and confidence intervals included"],
    ["pass_pow_k","false_completion_rate","critical_mutant_kill_rate","wall_cost"],"Stop pilot; no runtime effect.",True)
add("WP-07A","Safe hygiene index; no tracked-history dedupe","P3","S","LOW",["WP-00A"],["ISS-10"],["Wave 0"],["link-6"],
    "建立 ZIP/workspace 內容索引與重複報告，區分 tracked/protected/active/regenerable；僅在 Owner 逐項授權後清理非 tracked、可重生、非 evidence 副本，保留 manifest/redirect；不碰 66 個 tracked ZIP 與歷史 release。",
    ["No content-addressed rewrite of tracked/historical ZIPs","No archive moves while active writer exists","Every removed regenerable item has hash and regeneration command"],
    ["inventory shows protected vs candidate classes","dry-run delete list has zero tracked/historical paths","post-cleanup pinned fixtures still verify"],
    ["zip_count_by_class","regenerable_bytes","pinned_paths_untouched"],"Restore from copies/archives; do not batch delete.",True)

upgrade = {
  "schema":"aes.convergence.upgrade_backlog.v1","generated_at":now,
  "goal_id":"G-AES-CONVERGENCE-LINK-OPT-20261226",
  "claim_ceiling":"RESEARCH_AND_PLANNING_ONLY",
  "baseline":{"aes_head":"037a561499bea62a4024773ab6c2d337cf3d64bd","aes_version":"1.1.2"},
  "current_gaps_verified":[
    "affected-only, content-addressed receipt reuse, two-tier gate, incremental manifest: ABSENT in AES r20",
    "CI excludes v1/tests due to testpaths=['tests']; 300 collected vs 557 full",
    "release_gate does not directly validate r20 full-scope/FSAR/anchor",
    "validate_r20_negative.py overwrites a sealed receipt",
    "governance is side-channel; jit-advance not called by AES runtime",
    "claims and finding register not gated",
    "host adapter and secret_scan contain machine/Codex-specific paths"
  ],
  "work_packages":wp,
  "deferred_or_rejected":[
    {"item":"Immediate root archive move","reason":"active GOAL/PLAN/TASKS and concurrent writer; do freeze/copy/redirect after quiescence"},
    {"item":"Content-addressed dedupe of all 372 ZIPs","reason":"66 tracked historical/release ZIP paths; violates immutable pins"},
    {"item":"Rewrite r20 full-scope evidence in place","reason":"history immutable; use additive revision"},
    {"item":"Pure LF normalization for release pins","reason":"raw-byte pins and normalized semantic keys must remain separate"},
    {"item":"Unconditional router removal/official-direct switch","reason":"A/B and capability admission not yet evidenced"},
    {"item":"CEE relative-advantage release gate","reason":"CEE remains DESCRIPTIVE_ONLY by Owner boundary"},
    {"item":"Auto-downgrade protected security/evidence classes","reason":"protected floor must remain blocking"},
    {"item":"Uncurated LLM-generated test failure as blocking","reason":"external 2026 evidence shows unreliable test-fail feedback; require independent reproduction"},
  ],
  "execution_boundary":{
    "research_stop_after_delivery":True,
    "no_auto_construction":True,
    "no_new_runtime_or_scheduler":True,
    "require_new_owner_grant_for_any_repo_change":True
  },
  "jit_addendum":{
    "scope":"Dynamic Harness / Runtime Feedback Loop / Stopping Rules",
    "cutoff":{"start":"2026-11-01","end":"2026-12-26"},
    "work_packages":["WP-JH-01","WP-JF-01","WP-JS-01"],
    "g_mapping":{"WP-JH-01":["G0","G2","G4"],"WP-JF-01":["G0","G1","G2","G4"],"WP-JS-01":["G0","G2","G3","G4"]},
    "lane_reports":["lanes/J1-dynamic-harness/REPORT.md","lanes/J2-runtime-feedback/REPORT.md","lanes/J3-stopping-rules/REPORT.md","lanes/J4-local-gap/REPORT.md"],
    "source_counts":{"J1":21,"J2":23,"J3":34}
  },
  "next_decision_sequence":["WP-00C","WP-00D","WP-00A","WP-00B","WP-05A","WP-01A","WP-01B","WP-01C","WP-01E1","WP-01E2","WP-02A","WP-02B","WP-02C","WP-JH-01","WP-JS-01","WP-02D","WP-JF-01"],
}
dump("UPGRADE_BACKLOG.json", upgrade)

# Normalize external sources from L4 output into a compact index, retaining full lane file.
src_path = RUN / "lanes/L4-external/sources.json"
src_raw = json.loads(src_path.read_text(encoding="utf-8"))
compact_sources = []
for s in src_raw["sources"]:
    compact_sources.append({
        "id":s.get("id"),"title":s.get("title"),"url":s.get("url"),
        "publisher":s.get("publisher"),"published_date":s.get("published_date"),
        "revised_date":s.get("revised_date"),"evidence_grade":s.get("evidence_grade"),
        "quote":s.get("quote"),"aes_issue_refs":s.get("aes_issue_refs"),
        "limit":s.get("counterexample_or_limit"),"claim_mappings":s.get("claim_mappings"),
    })
src_sha = hashlib.sha256(src_path.read_bytes()).hexdigest()
dump("SOURCES.json", {
    "schema":"aes.convergence.sources.v1","generated_at":now,
    "cutoff":{"start":"2026-12-01","end":"2026-12-26"},
    "full_ledger":{"path":"lanes/L4-external/sources.json","sha256":src_sha},
    "count":len(compact_sources),"sources":compact_sources,
    "no_match_after_cutoff":src_raw.get("no_match_after_cutoff"),
    "limitations":src_raw.get("limitations"),
    "provenance_notes":[
        {"id":"PN-01","source_ids":["S03"],"note":"10.6x/79% 是原文的 vendor benchmark context；不在 quote 欄逐字保存，本報告不將其外推為 AES 倍率或安全保證。"},
        {"id":"PN-02","source_ids":["S06"],"note":"$0.25/$1.50/$10 的估算在原文 relation/limit 欄而非 quote；本報告只採用其『政策上限、tier 可見、風險分級』機制。"},
        {"id":"PN-03","source_ids":["S18"],"note":"7.4%/55.9% 等百分比未保存在 quote 欄且 ledger 同時列 supports/adjacent_only；本報告不據此設定量化門檻，只把相關錯誤作為 family escalation 的鄰近支持。"}
    ],
})

# JIT addendum source index (2026-11-01..2026-12-26), retaining full lane ledgers.
jit_tracks = []
all_jit = []
for tag, rel, list_key in [
    ("J1-dynamic-harness", "lanes/J1-dynamic-harness/sources.json", "ledger"),
    ("J2-runtime-feedback", "lanes/J2-runtime-feedback/sources.json", "sources"),
    ("J3-stopping-rules", "lanes/J3-stopping-rules/sources.json", "sources"),
]:
    p = RUN / rel
    raw = p.read_bytes()
    doc = json.loads(raw.decode("utf-8"))
    rows = doc.get(list_key, [])
    jit_tracks.append({"track":tag,"ledger":rel,"sha256":hashlib.sha256(raw).hexdigest(),"count":len(rows)})
    for r in rows:
        all_jit.append({
            "track":tag,
            "id":r.get("id"),
            "title":r.get("title"),
            "url":r.get("url"),
            "publisher":r.get("publisher"),
            "published":r.get("published_date") or r.get("published") or r.get("published_or_revised_date"),
            "revised":r.get("revised_date") or r.get("revised") or r.get("published_or_revised_date"),
            "date_basis":r.get("date_basis"),
            "captured_at":r.get("captured_at") or r.get("retrieved_at") or r.get("accessed_at"),
            "quote":r.get("quote") or r.get("excerpt") or r.get("key_quote"),
            "aes_relation":r.get("aes_relation") or r.get("aes_relevance"),
            "limit":r.get("counterexample_or_limit") or r.get("counterexample_limit") or r.get("limitations"),
        })
dump("JIT_SOURCES.json", {
    "schema":"aes.convergence.jit_sources.v1",
    "generated_at":now,
    "window":{"start":"2026-11-01","end":"2026-12-26"},
    "tracks":jit_tracks,
    "total_rows":len(all_jit),
    "sources":all_jit,
    "note":"Counts are per-lane entries; overlapping URLs across lanes remain attributed to each track. Full search logs, exclusion lists and limitations stay in each lane's sources.json.",
})

# Executable DAG: WPs plus explicit owner/review gates.
nodes = []
for w in wp:
    nodes.append({
        "id":w["id"],"priority":w["priority"],"phase":w["waves"],
        "depends_on":w["depends_on"],"status":"PROPOSED","acceptance_count":len(w["acceptance"]),
        "owner_decision_required":w["owner_decision_required"],
    })
for gid, deps, purpose in [
    ("GATE-G0",["WP-00A","WP-00B","WP-00C","WP-00D","WP-05A"],"CURRENT baseline, additive read-only wrapper, CI/release enforcement, telemetry and verification matrix verified"),
    ("GATE-G1",["WP-01C","WP-01E2"],"shadow router calibrated, false negatives per severity approved"),
    ("GATE-G2",["WP-02A","WP-02B","WP-02C","WP-02D","WP-JH-01","WP-JF-01","WP-JS-01"],"closed schema, family/severity/property plus Dynamic Harness, Runtime Feedback and Stopping Rules contracts verified; no new runtime"),
    ("GATE-G3",["WP-03A","WP-03B","WP-03C"],"claims/registry/chore policy enforced"),
    ("GATE-G4",["WP-04A","WP-04B","WP-04C","WP-04D","WP-04E"],"links measured and improved without correctness regression"),
    ("GATE-G5",["WP-06A"],"private eval baseline recorded; descriptive only"),
]:
    nodes.append({"id":gid,"priority":"GATE","phase":"gate","depends_on":deps,"status":"PROPOSED","purpose":purpose})
edges = [{"from":d,"to":n["id"],"type":"requires"} for n in nodes for d in n["depends_on"]]
edge_pairs = {(e["from"], e["to"]) for e in edges}
# Derive the longest dependency path from the single edge set (no hand-written DAG path).
memo = {}
def longest_to(nid: str):
    if nid in memo:
        return memo[nid]
    preds = [e["from"] for e in edges if e["to"] == nid]
    if not preds:
        memo[nid] = [nid]
    else:
        best = []
        for p in preds:
            cand = longest_to(p) + [nid]
            if len(cand) > len(best):
                best = cand
        memo[nid] = best
    return memo[nid]
critical_path = max((longest_to(n["id"]) for n in nodes), key=len)
assert all((a, b) in edge_pairs for a, b in zip(critical_path, critical_path[1:])), "critical_path has non-edge transition"
seq = upgrade["next_decision_sequence"]
pos = {x: i for i, x in enumerate(seq)}
for w in wp:
    if w["id"] not in pos:
        continue
    for dep in w["depends_on"]:
        assert dep not in pos or pos[dep] < pos[w["id"]], f"sequence violates dependency {dep}->{w['id']}"
assert next(n for n in nodes if n["id"] == "GATE-G0")["depends_on"], "GATE-G0 must have inbound dependencies"
dump("EXECUTION_DAG.json", {
    "schema":"aes.convergence.execution_dag.v1","generated_at":now,
    "goal_id":"G-AES-CONVERGENCE-LINK-OPT-20261226",
    "note":"Planning DAG only; not an execution grant. Runtime admission remains Owner-gated.",
    "nodes":nodes,"edges":edges,
    "critical_path":critical_path,
    "next_decision_sequence":seq,
})

print(f"wrote {len(wp)} work packages, {len(issues)} issues, {len(root_causes)} root causes, {len(compact_sources)} sources")
