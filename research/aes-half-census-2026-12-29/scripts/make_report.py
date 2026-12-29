"""Generate the canonical plain-language report from census artifacts."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WS = ROOT.parents[1]


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


rows = [json.loads(l) for l in (ROOT / "census/CENSUS.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
by_id = {r["stable_id"]: r for r in rows}
seeds = [json.loads(l) for l in (ROOT / "census/SEEDS.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
cov = load(ROOT / "census/COVERAGE.json")
probes = load(ROOT / "probes/RESULTS.json")
ps = load(ROOT / "probes/SUMMARY.json")
recon = load(ROOT / "universe/RECONCILIATION.json")["rows"]
den = load(ROOT / "universe/DENOMINATOR.json")
not_checked = (ROOT / "census/NOT-CHECKED.tsv").read_text(encoding="utf-8").splitlines()[1:]
spot = load(ROOT / "classification/SPOTCHECK.json") if (ROOT / "classification/SPOTCHECK.json").is_file() else None
lanes = load(ROOT / "lanes/NATIVE-SUBAGENT-RECEIPTS.json") if (ROOT / "lanes/NATIVE-SUBAGENT-RECEIPTS.json").is_file() else None


def loc(s: str) -> str:
    s = (s or "").strip()
    if not s:
        return ""
    if s.startswith("file:"):
        return s
    if ":" in s and s.rsplit(":", 1)[-1].isdigit():
        p = s.rsplit(":", 1)[0]
        if (WS / p).exists():
            return "file:" + s
    return s


def row_ref(sid: str, extra: str = "") -> str:
    r = by_id.get(sid, {})
    return f"`{sid}`（{r.get('legacy_ref','')}；{r.get('truth_axis','')}×{r.get('disposition_axis','')}；{r.get('severity','')}）{extra}"


def count_by(key):
    d = {}
    for r in rows:
        d[r.get(key, "")] = d.get(r.get(key, ""), 0) + 1
    return d


spot_line = "尚未完成（待獨立 classifier 子代理抽核）"
if spot:
    spot_line = f"抽核 {spot.get('spotcheck_rows')}/{spot.get('universe_rows')} 列（{spot.get('spotcheck_rate')}）；不一致 {spot.get('disagreement_count')} 列（{spot.get('disagreement_rate')}）；獨立性：{spot.get('independence')}"

md = f"""# AES 全內鏈半套普查報告（研究 only）

> **Goal**：`AES-HALF-CENSUS-2026-12-29`  
> **Frozen subject**：`AES` baseline `v1.1.2-p2-20261229`；sealed code commit `b21af0ed2a2554ba186b1cab2a4f4b4900dbc223`；subject digest `34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1`（1118 檔）；closure `f33ef21a0965b1ae8d9d7a626a426d3878dab44571058628d46fda34414ce6ec`；freeze `47d2c1df1a312cb1d7d6af1e0e01c18250bac13c699a896a6caa518d6fa716aa`。  
> **邊界**：研究 only；唯讀清查、不施工、不改原件、不發布、不推送、不 UAC；所有新產物僅在 `research/aes-half-census-2026-12-29/`。  
> **宣稱上限**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`；`public_release=false`。  
> **本表定位**：B 驗收工單入帳與 MAKER 擴編工單輸入；`superseded=null`、`ledger_pointer=null`（尚未入帳）。

## summary

**一句話**：AES P2 凍結主體（repo、P2 seal、測試、政策評估器、transition guard、doctor LF 變體）是硬的；但「已安裝主機、文件宣稱、政策條款接線、QMD 實跑、模型鏈回寫、殘餘帳／跨票邊界、非阻斷 hardening」是多處半套。不是全套，也不是全假。

- **覆蓋**：凍結宇宙 **{cov['universe_rows']}** 列 ＋ 凍結後 addendum **{cov.get('universe_addendum_rows')}** 列（lane 發現缺列，逐列記 `UNIVERSE-ADDENDUM.jsonl`）＝ CENSUS **{cov['census_rows']}** 列（exact compare `{cov.get('denominator_exact_compare')}`）；九面全查；種子 **{cov['seeds_captured']}/{cov['seeds_declared']}** 捕獲（缺 {len(cov['seeds_missing'])}）。四方對帳 {cov['reconciliation_rows']} 項，{cov['reconciliation_exact']} exact、{cov['reconciliation_mismatch']} 差異逐筆解釋（four-way exact；count_exact 另欄）。
- **真相軸分布**：`FULL_SET={count_by('truth_axis').get('FULL_SET',0)}`、`HALF_SET_HONEST={count_by('truth_axis').get('HALF_SET_HONEST',0)}`、`HALF_SET_MASQUERADING={count_by('truth_axis').get('HALF_SET_MASQUERADING',0)}`。爭議或未知一律預設冒充（本表無 UNKNOWN 真值列）。
- **處置軸分布**：`NONE_NO_GAP={count_by('disposition_axis').get('NONE_NO_GAP',0)}`（無缺口之 FULL_SET）、`PATCH_BASE={count_by('disposition_axis').get('PATCH_BASE',0)}`、`RESIDUAL_LEDGER={count_by('disposition_axis').get('RESIDUAL_LEDGER',0)}`、`OWNER_TRUE_GATE={count_by('disposition_axis').get('OWNER_TRUE_GATE',0)}`、`NEXT_STAGE_MAKER={count_by('disposition_axis').get('NEXT_STAGE_MAKER',0)}`、`EXPLICIT_NO_DO={count_by('disposition_axis').get('EXPLICIT_NO_DO',0)}`、`RETIRE={count_by('disposition_axis').get('RETIRE',0)}`。
- **驗證等級**：`ACTUAL_RUN={count_by('verification_level').get('ACTUAL_RUN',0)}`、`TESTED={count_by('verification_level').get('TESTED',0)}`、`DECLARED={count_by('verification_level').get('DECLARED',0)}`、`UNVERIFIED={count_by('verification_level').get('UNVERIFIED',0)}`。
- **嚴格 FULL_SET 閘**：FULL_SET 只保留真入口 REACHABLE＋值流/負測有證據＋fresh 綁定；未全達者降 `HALF_SET_HONEST`（誠實受限）或 `HALF_SET_MASQUERADING`（未知/宣稱超標）。證據 freshness：`{cov.get('evidence_freshness_distribution')}`；UNBOUND 列已清空 subject hash。
- **測試**：sealed `PYTEST-FULL.log` = {ps['sealed_pytest']['passed']} passed / {ps['sealed_pytest']['failed']} failed / {ps['sealed_pytest']['skipped']} skipped（total {ps['sealed_pytest']['total']}），fresh `pytest --collect-only` = {ps['collect']['aes']} → exact 對帳成立；本輪 targeted rerun 42 passed；本輪 full rerun 600s timeout（NOT_COMPLETED，subject 未變）。CKRS collect={ps['collect']['ckrs']}，PA collect={ps['collect']['pa']}。
- **測試補正**：full rerun stdout 在 timeout 前印出 **15 個 `F`** → 另列 `HCS-S8-023`（不可稱 fresh full-green）；targeted 8 模組 42 測試已補 harness 收據 `receipts/pytest-targeted8.json`（exit 0, subject unchanged）。CKRS collect 實為 **155 collected / 1 error / exit 2**（jsonschema 缺失），不是完整收集；PA collect 353 / exit 0。
- **抽核**：{spot_line}。
- **獨立性**：Main、4 條元件/對抗 lane（Harvey/Hooke/Lagrange/James）、獨立 classifier（Noether）均為同模型家族（`SAME_FAMILY_REVIEW_NOT_CROSS_FAMILY`）；先前 round5 外審亦為 `deepseek-v4.1-flash` / Claude Code 2.1.314 未簽章外審；不得宣稱跨家族獨立驗證。
- **CKRS 路由 runtime 修正**：初次 CKRS receipts 誤用 stale duplicate `created-by-me-remote` r20（tree f7a86329）；已移至 `receipts/stale-duplicate-ckrs-r20/` 並全部以 pinned repo `AES-CKRS/plugin-dist/ckrs`（tree c3c33712, p1-20261228）重跑（receipts 檔名 `*-pinned`）。舊收據不作證據。

## original_intent

重推原始意圖（`source/` 歷史原始意圖／原意／討論／方案／報告／藍圖 與 P0/P1/P2 結案）：

1. **私人自用、非公開發布**：Owner 非工程背景，一句 goal 全自動；私人成品不等於產品級公證或 public release（`file:source/歷史原始意圖／原意／討論／方案／報告／藍圖/AES_Owner政策包_研究與規劃_CKRS鑑定_2026-12-26.md:18`、`file:AES/GLOSSARY.md:9-13`）。
2. **零裁決／五類例外**：Owner 只在意圖矛盾、不可逆、預算超限、對外發布／花費、Owner 權限門介入；工程問題不得丟回 Owner（`file:source/歷史原始意圖／原意／討論／方案／報告／藍圖/AES_Owner政策包_研究與規劃_CKRS鑑定_2026-12-26.md:47`、`file:AES/AMBP/governance/PRIVATE-ENOUGH-STANDARD-v3.md:204`）。
3. **不假完成／誠實標示**：真執行才計完成；未啟用/封頂/排除必須明示；宣稱不得超過證據等級（`file:AES/AGENTS.md:28-35`、`file:construction/AES-P2-UPGRADE-2026-12-29-01/GOAL.md:42`）。
4. **四轉換點未經 Owner 不得啟用**：OPA enforce、Cedar runtime、AIKD 判定、Hermes 寫政策一律 disabled；AIKD facts-only 為 M、供判定 S；Wave5 eval 明示排除（`file:AES/AMBP/governance/FOUR-TRANSITION-POINTS.json`、`file:construction/AES-P2-UPGRADE-2026-12-29-01/GOAL.md:18`）。
5. **殘餘誠實與可回滾**：append-only hash-chain、到期/事件驅動重開、Owner 邊界不得洗成殘餘、T11/T12 常設條件授權 2027-01-05 到期（`file:AES/AMBP/governance/PRIVATE-ENOUGH-STANDARD-v3.md:160-204`、`file:AES/evidence/p2/P2-POLICY-PACK-STANDING.json`）。
6. **Owner 2026-12-29 結案定案**：P2 封存版=`AES` 基線/LKG 錨點；之後能力擴張走 MAKER 角度；只有假完成級缺陷才 patch 基線並 delta 重驗（`file:AES/evidence/p2/OWNER-ACCEPTANCE-2026-12-29.json:15`）。

## requirements

### 預登記宇宙與凍結分母

- `universe/CRITERIA.md` 於清查前寫定五條件、真相軸×處置軸、六核對、四方對帳、種子清單（25 類，展開 39 個 seed_id）與獨立性降級規則。
- 凍結 `universe/UNIVERSE.jsonl`：**{den['universe_rows']}** 列，SHA-256 `{den['universe_sha256']}`；分布 {json.dumps(den['by_surface'], ensure_ascii=False)}。凍結後另立 `universe/UNIVERSE-ADDENDUM.jsonl` **{cov.get('universe_addendum_rows')}** 列（`ADDED_AFTER_FREEZE`，因 lane 審查發現缺列），不混入 frozen SHA；`DENOMINATOR.json` 另記 seed refs 35 → 展開 seed_ids 39 的對帳。
- `universe/DENOMINATOR.json` 記錄 subject 與凍結策略；後續不擴列（本輪無 addendum）。
- `census/CENSUS.jsonl` / `CENSUS.tsv`：schema `1.0`，**{cov['census_rows']}** 列，SHA-256 `{cov['census_sha256']}`；欄位見 `census/SCHEMA.json`（stable_id, dedup_key, legacy_ref, 元件/能力/缺口, claim verbatim+locator, claim/proof level, evidence path/grade/freshness/subject hash, reachability, test strength, truth/disposition/reason/classifier, severity, fix shape/cost, acceptance, owner ticket/trigger/expiry/post-expiry, consumers/handoff, detection model/blind spot/not_checked）。

### 四方對帳（registry vs filesystem vs installed vs 文件宣稱）

| recon_id | 維度 | registry | filesystem | installed | doc claim | exact | 差異/解釋 |
|---|---|---|---|---|---|---|---|
""" + "\n".join(
    f"| {r['recon_id']} | {r['dimension'].replace('|','/')} | {r['registry_value'][:70]} | {r['filesystem_value'][:70]} | {r['installed_value'][:70]} | {r['doc_claim_value'][:70]} | {r['exact_match']} | {r['difference_type']}: {r['explanation'][:180]} |"
    for r in recon
) + f"""

完整逐列見 `file:research/aes-half-census-2026-12-29/universe/RECONCILIATION.tsv`。

## findings

> 以下每列之完整欄位（含 claim 逐字、locator、證據、reachability、測試判別力、分類者、owner/trigger/expiry）見 `file:research/aes-half-census-2026-12-29/census/CENSUS.tsv`。

### F1【HIGH｜S2/S4】Active Codex 安裝 ≠ 凍結 P2；CKRS cache 過不了 doctor

- {row_ref('HCS-S2-001')}、{row_ref('HCS-S2-002')}、{row_ref('HCS-S4-001')}：Codex config 載入 `aes-fullstack-v112-20261226` marketplace；active cache AES 為 `r23-20261227` **824 檔**（只缺 77 檔、16 檔內容不同），不是 P2 `p2-20261229` **901 檔 / tree 99b32550**；CKRS cache 為 r23 **71 檔 / tree 61aad57f**，`aes doctor --ckrs-root <cache>` 回 `ok=false BINDING_MISMATCH`（預期 c3c33712 / LF 656278）。P2 installed e2e 只驗證暫存解壓安裝，未驗 active cache。
- {row_ref('HCS-S2-005')}：`created-by-me-remote/ckrs/0.9.0` r20 重複安裝（59 檔 / tree f7a86329）仍在快取並被 skill index 引用 → RETIRE。
- {row_ref('HCS-S2-006')}：Claude Code 席 mount 是 r20（766 檔），P2 e2e 明示 drift 不宣稱 parity。
- 證據：`probes/RESULTS.json#installed_diff`、`receipts/aes-doctor-ckrs-cache-v112.stdout.txt`、`receipts/ckrs-version-cache-v112.stdout.txt`、`receipts/git-state.json`。另 `AES` local `origin/main=bf10f1a` 比 HEAD 落後 6 commits（本地追蹤參照，未 push）。

### F2【HIGH｜S6】CLASS-R-01／政策包缺 repo visibility：public repo 分支推送仍可 AUTO

- {row_ref('HCS-S6-040')}（CLASS-R-01）與 {row_ref('HCS-S6-012')}（DC-PUSH-RESEARCH-BRANCH）：P1-BACKLOG 把 CLASS-R-01 標 `DISPOSITIONED_P1`、`NONE` residual，但政策包/帳本未改；政策 facts 無 `visibility/remote_owner/audience`。實跑 `policy_engine.evaluate`：`GIT_PUSH_BRANCH OWNER_BRANCH` 加上 `non_force/not_main_branch/secret_scan_clean/gate_receipt=true` → **`verdict=AUTO, routing=RUN_AUTO`**（`probes/RESULTS.json#policy_visibility_gap`）。此法條對「public repo 分支 push」也能放行，與 CLASS-R-01 / V3-05 發布邊界矛盾 → `PATCH_BASE`（假完成級安全缺口）、HIGH。
- 另：`POLICY_NOT_COVERED` 在政策包 v1.0 仍 `owner_facing=true`，與 v3 V3-06「內部 SAFE_HOLD」不一致（{row_ref('HCS-S6-032')}）。

### F3【MEDIUM｜S1】QMD doctor 綠，但 index 實跑失敗、search 只能 lexical fallback

- {row_ref('HCS-S1-003')}：`hybrid_semantic_qmd` 宣稱 `AVAILABLE_CONFIGURED`；以 **pinned CKRS** 實跑 `qmd-doctor` READY（QMD 2.9.0、三個模型檔存在），但本輪實際 `qmd-sectionize`/`qmd-init` 成功後，`qmd-index` exit 3 `QMD_COLLECTION_ADD_FAILED / SQLITE_CANTOPEN`；`qmd-search` 回 `status=FALLBACK, retrieval_mode=lexical_fallback, not_hybrid_pass=true, fallback_reason=QMD_QUERY_DEADLINE_EXCEEDED`（`receipts/ckrs-qmd-index-pinned.stdout.txt:4-5`、`receipts/ckrs-qmd-search-pinned.stdout.txt:10-17`）。不得宣稱 QMD/hybrid PASS；fallback 標示本身誠實。

### F4【MEDIUM｜S2/S3】文件與版本宣告面停在 r20/r23：README/STATUS/VERSION/tag/evidence TSV 漂移

- {row_ref('HCS-S3-001')}、{row_ref('HCS-S3-002')}：AES README 仍寫 `build r20-20261226` / tag `v1.1.2` / CKRS 58-file zip / tree `7ed12f...`；凍結 P2 repo 是 `p2-20261229` / tag `v1.1.2-p2-20261229` / CKRS p1 `p1-20261228` 73 檔 / tree `c3c33712...`。
- {row_ref('HCS-S3-006')}、{row_ref('HCS-S3-007')}、{row_ref('HCS-S3-008')}：CKRS README/STATUS/RELEASE-STATUS/VERSION.json 仍寫 r20、58 檔、tree `7ed12f`；與 plugin-dist/ckrs 的 `p1-20261228` / tree c3c33712 不符。CKRS `AES.lock` 把 `source_commit a5395c0` 與 `release_tag v0.9.0-r23-20261227` 配對，但該 tag 指向 `07f8187`（4 commits 前），`v0.9.0` 指向更早 `b6f53da`（{row_ref('HCS-S2-010')}）。
- {row_ref('HCS-S3-011')}：AMBP r23 `generated/acceptance.tsv` 仍全部 `NOT_RUN`，P1 結案卻已 DONE → 登記冊狀態 stale（underclaim），計數 14 仍 exact。

### F5【MEDIUM｜S8】MODEL-CHAIN/Tuned 只停在 candidate；未回寫 active routing/policy

- {row_ref('HCS-S8-008')}、{row_ref('HCS-S8-009')}：`MODEL-CHAIN-DECISION.json` 為 `CANDIDATE_PENDING_OWNER_ACCEPTANCE`、`owner_acceptance=PENDING`、`active_routing_changed=false`；`TUNED-PACKAGE.json` 的 `independent_review=null` 是 validator 要求（`tuned.py:1116-1119` 禁嵌 caller review），external `TUNED-INDEPENDENT-REVIEW.json` 另存在且 PASS；但 `MODEL-CHAIN-DECISION.created_at 05:29:42Z` 早於 review `06:03:48Z` 且只綁 path 無 receipt hash。package/provider pin 實算相符（source_sha256 12d643e1），但 validator 未 hash-bind（R1-A1）；`aes p2 tuned-build` 仍收 caller `--subject-digest`（R1-A4）。**P2 ticket owner_acceptance=ACCEPTED 是結案接受，不是 active routing 變更接受**；沒有 active routing/policy 回寫；Owner 真門：唯一那一下 = Owner ACCEPT/REJECT MODEL-CHAIN-DECISION；不按後果 = 維持 direct official route、router fallback only、active routing 不變；呈請=`AES/evidence/p2/MODEL-CHAIN-DECISION.json` 已備妥。

### F6【MEDIUM｜S7/S8】殘餘帳邊界漂移：R-P1-03 在帳外關閉、R-P1-02 不在簽章帳、R-FLEET 6 筆只在 fleet 票

- {row_ref('HCS-S7-029')}、{row_ref('HCS-S8-020')}：簽章 `RESIDUAL-LEDGER.jsonl` 有 8 events / 4 residual ids（R-P1-01/03/04/05），chain_ok=true；P2 closeout 以 Owner 2026-12-29 amendment 把 R-P1-03 關閉/改登記 direct harness，effective active 3，但 P1 ledger bytes 未改（ephemeral key）→ 帳與 summary/effective 不一致（{row_ref('HCS-S8-019')} 另記 R-P1-02 不在簽章 ledger）。
- {row_ref('HCS-S7-050')}～{row_ref('HCS-S7-055')}：`R-FLEET-01..06` 只在 `fleet/l1l2-lite/residual-append/PACKET.json` staged，**0 筆送入 AES ledger**（probe `fleet_in_aes_ledger=[]`）。邊界歸屬明示：非 AES 凍結 subject，不在 AES 殘餘帳。R-FLEET-01 舊稱 P1 clean basis 未確認，但 P1 已 converged（`P1-CLOSURE.json`、CLOSEOUT v2）且 P2 已封存，fleet packet `p1_clean_action=SKIP_RESOLVED_BY_P1_CLEAN_HANDOFF_NOT_PROPOSED` → `RETIRE`（已由 P1 clean handoff 解案，不補送）；R-FLEET-02..06 為 `RESIDUAL_LEDGER`（NEW，staged 未入 AES 帳；待 P1 clean 後簽章補送）。不擴本票。
- {row_ref('HCS-S8-012')}～{row_ref('HCS-S8-017')}：round5 R1-A1..A6 非阻斷 advisory 仍在凍結 subject（provider pin/capability inputs 未 evidence-bound、build tuned paired_eval caller 值、transition receipt static、tuned-build subject override、severity 大小寫、P1 disposition audit 無 per-claim hash）→ `RESIDUAL_LEDGER`（NEW、未在簽章 ledger；R1-A1 major、其餘 minor；trigger=next MAKER/residual hardening、expiry=2027-01-31、期間上限=TEST_ENV_ONLY）。

### F7【LOW/MEDIUM｜S7/S8】patch 規則只文字、EDL fixture-only、review 同模型家族、R-P1-01 未簽章

- {row_ref('HCS-S7-049')}：`future_change_policy`（僅假完成級 patch 基線＋delta 重驗）只存在 `OWNER-ACCEPTANCE-2026-12-29.json:15` 文字，無 runtime validator/gate；`NEXT_STAGE_MAKER`（需機械 gate）。
- {row_ref('HCS-S8-007')}：r20 EDL report 目前版本/AMBp 相符（1.1.2/r20）但 `tier=B_REAL_TASK_FIXTURE`（玩具 add fixture，不是真 repo 缺陷）；raw_sha256 只匹配 LF-normalized bytes（非磁碟 CRLF）且目錄無 oracle 檔，same_oracle 無法重算；r14 report 版本 stale；r10 report hardcodes `same_oracle: True`；`aes loop status` 只回 `STRUCTURAL_PASS_ONLY` → `HALF_SET_HONEST`、期間只可宣稱 fixture 改善。
- {row_ref('HCS-S8-004')}、{row_ref('HCS-S5-003')}、{row_ref('HCS-S8-018')}：round5 外審與 P1 spec verifier 是未簽章、同模型家族（deepseek-v4.1-flash / Claude Code 2.1.314）的跨 harness 複核，不是獨立 OS principal；R-P1-01 仍 ACCEPTED_UNTIL（2027-01-15）→ 獨立性宣稱降級。

### F8【FULL_SET 邊界】已實證為真、但屬明示不做/Owner 真門/退役的項目

- AIKD facts-only 無判定權：{row_ref('HCS-S1-017')}、{row_ref('HCS-S1-038')}；transition guard `guard_aikd_use('decision', ...)` fail-closed；`HALF_SET_HONEST` × `EXPLICIT_NO_DO`（決策紀錄早於普查；revisit=外部 NRTV/獨立語義驗證）。
- CEE 描述層：{row_ref('HCS-S1-039')}；`cee_claim=DESCRIPTIVE_ONLY`（2026-12-20 決策）、禁作決策閘；但 `aes.cee_v1` 不在 CLI AST 可達閉包（cli 用 `aes.cee`）→ `HALF_SET_HONEST` × `EXPLICIT_NO_DO`。
- SBB 函式庫層：{row_ref('HCS-S1-040')}；side-effect-free library；AES adapter `aes.sbb_v1` 不在 CLI 可達閉包，canonical PA `sbb_v1.py` 由 PA chain/cli 消費但本輪未直跑 → `HALF_SET_HONEST` × `EXPLICIT_NO_DO`（非 installer/authority）。
- 四轉換點逐一：OPA enforce（{row_ref('HCS-S6-042')}）、Cedar runtime（{row_ref('HCS-S6-043')}）、AIKD decision authority（{row_ref('HCS-S6-044')}）、Hermes / external host policy write（{row_ref('HCS-S6-045')}）在 `FOUR-TRANSITION-POINTS.json` 全部 `enabled=false`，四 guard 實跑皆 fail-closed（`probes/RESULTS.json#transition_guards`）→ `HALF_SET_HONEST` × `EXPLICIT_NO_DO`。
- Wave5 排除：{row_ref('HCS-S1-042')}；P2 SCOPE/TRANSITION `EXCLUDED_DEFERRED_TO_LATER_PHASE` → HALF_SET_HONEST × EXPLICIT_NO_DO。
- R-02 guardian timer：{row_ref('HCS-S7-034')}；`SUPERSEDED_GUARDIAN_PIPELINE_RETIRED_TIMER_NOT_REPAIRED` → RETIRE（不修計時器、保留歷史）。
- Owner 邊界 R-04/09/10/14：{row_ref('HCS-S7-036')}、{row_ref('HCS-S7-041')}、{row_ref('HCS-S7-042')}、{row_ref('HCS-S7-046')}；無現行 Owner petition/選項，改 `HALF_SET_HONEST` × `EXPLICIT_NO_DO`（決策紀錄 R-04..R-14 2026-12-28 早於普查；宣稱降 TEST_ENV_ONLY；revisit=邊界穿越事件）。
- T11/T12：{row_ref('HCS-S7-031')}、{row_ref('HCS-S7-047')}、{row_ref('HCS-S7-048')}；`WAITING_TRIGGER_AUTHORIZED`、到期 `2027-01-05T00:00:00Z`，T11 唯一那一下＝Owner 完成 gh 登入使 remote facts 可驗（目前 HOLD），T12 唯一那一下＝Owner 在場按一次 UAC（未按則 S signing 凍結）；呈請已備（`P2-POLICY-PACK-STANDING.json`）。**但 T16/CLOSEOUT 宣稱已寫入政策包／帳本常設區與實況不符**：canonical policy pack 無 standing 段、ledger 仍 8 events；僅 `evidence/p2/P2-POLICY-PACK-STANDING.json` → `HALF_SET_MASQUERADING`、claim_drift=OVERCLAIM、S7-031 列 RESIDUAL_LEDGER 修正寫回。
- doctor LF-hash 種子：{row_ref('HCS-S9-007')}；本輪實跑 LF 正規化 CKRS 樹 → doctor `ok=true, tree_variant=LF_NORMALIZED_OFFICIAL_ZIP`（tree 656278...）；raw repo → exact c3c33712；cache r23 → BINDING_MISMATCH。歷史 2026-12-24 Muse LF 缺陷在現行 doctor 已封閉（FULL_SET×NONE_NO_GAP）。
- Tuned 包/active routing：{row_ref('HCS-S8-009')}；`active_routing_changed=false`，只 candidate；Owner 真門同上。

### F9【HIGH/MEDIUM｜Addendum】Lane 複核新增缺口：guardian 自簽、dependency-free 只測、預算三層不一致、zizmor 缺失、fresh full rerun timeout

- {row_ref('HCS-S6-046')}：`policy_runtime.make_guardian_review` 可由 caller 直接產生 PASS receipt，改憲要求的 `INDEPENDENT_GUARDIAN_REVIEW_PASS` 沒有獨立 principal/key 強制 → `HALF_SET_MASQUERADING` × `RESIDUAL_LEDGER`（HIGH，潛在假完成級；未在本輪實跑 forge，列 static finding）。
- {row_ref('HCS-S6-047')}：`require_policy_dependency_free` 只有 test callers，runtime 入口未接 → `HALF_SET_HONEST` × `NEXT_STAGE_MAKER`（MEDIUM）。
- {row_ref('HCS-S6-048')}：預算上限三層不一致（policy pack caps null；`G0_CALIBRATED_HARD_CAPS` 在 code；`pev3_calibrated_policy_view` 只在 tests）→ `HALF_SET_MASQUERADING` × `RESIDUAL_LEDGER`（MEDIUM）。
- {row_ref('HCS-S1-043')}：profile 宣稱 8/8 required tools QUALIFIED_ACTIVE_CONSUMED，PATH probe **zizmor MISSING**；python/pytest 不在 PATH 屬已宣告 single runtime 設計 → `HALF_SET_MASQUERADING` × `RESIDUAL_LEDGER`（MEDIUM）。
- {row_ref('HCS-S8-023')}：本輪 full pytest rerun 600s timeout（exit 124, subject unchanged），timeout 前 stdout 已印 **15 個 F** → `HALF_SET_HONEST` × `RESIDUAL_LEDGER`（MEDIUM）；fresh full-green 未建立。

## counterevidence

- **文件 vs 實體**：README 說 r20/58 檔/tree 7ed12f；實體 plugin-dist/ckrs 是 p1-20261228/73 檔/tree c3c33712；AES plugin-dist 是 901 檔/tree 99b32550。文件不能當版本真相。
- **lock tag vs commit**：AES.lock 的 CKRS `release_tag` 與 `source_commit` 不一致；`git rev-parse` 是直接反證。
- **policy 條款 vs 行為**：CLASS-R-01 被標 DISPOSITIONED_P1，但 synthetic facts 實跑把 public-repo 等價的 branch push 評成 AUTO；文件自述不等於接線。
- **doctor READY vs QMD 實跑**：qmd-doctor READY 但 qmd-index SQLITE_CANTOPEN、qmd-search FALLBACK；doctor 只證 binary/模型檔存在，不證 index/search 可用。
- **review receipt vs package 欄位**：TUNED-PACKAGE 的 independent_review 欄為 null，但這是 validator 要求（`tuned.py:1116-1119` 禁嵌 caller review），external review 檔案另存在且 PASS；真正的缺口是 MODEL-CHAIN-DECISION 時間早於 review 且只綁 path 無 hash，不能反推 review 不存在。
- **殘餘 counts**：P1 ledger 8 events vs 4 ids vs summary total 4；effective active 3 vs ledger active 4；R-P1-02 backlog 有、ledger 無 — 三種「數」不是同一分母，如實拆開。
- **R-FLEET**：fleet CLOSEOUT 說「0 筆送入 AES 全域殘餘帳」，與我們 grep AES ledger 無 R-FLEET 一致；不得把 fleet 提案當 AES 已接受殘餘。
- **evidence-verify 軸（pinned CKRS）**：4 條 material claims 經 pinned CKRS `evidence-verify`：C2（active cache r23 824≠P2 901）、C3（CLASS-R-01 visibility gap AUTO）、C4（QMD index fail/FALLBACK）為 `VERIFIED`（provenance=VERIFIED_FILE_SHA256_AND_LOCATOR、independence=TWO_OR_MORE_ORIGINS、semantic_alignment=DECLARED_QUOTE_BOUND）；C1（subject digest 重算）為 `INSUFFICIENT`（semantic_alignment INVALID_OR_UNBOUND），因此 C1 只以實際 receipt 直接陳述，不宣稱 CKRS VERIFIED。**整體 research_status=`BLOCKED`**（非 PASS，因為 C1 未過）。`file:research/aes-half-census-2026-12-29/ckrs-run/evidence-verify-out/evidence-result.json:1`。
- **classifier 抽核不一致**：抽取 41 列（frozen 202 列之 20.3%；final 211 列之 19.4%）經獨立 context 同族 classifier 重分類；對 lane 修正後 CENSUS 的一致 29、不一致 12（29.3%）。不一致列保留不投票；Main 選擇維持較嚴格真相軸者（例：active Codex cache 宣稱與 README host-cache verified 衝突 → 維持 MASQUERADING；T11/T12 policy/ledger 寫回宣稱與 canonical pack 不符 → 維持 MASQUERADING；R1-A1..A6 掛 RESIDUAL_LEDGER 而非只 MAKER）。明細 `classification/SPOTCHECK.tsv`。
- **CKRS stale-runtime 反證**：初次 CKRS receipts 指向 created-by-me-remote r20（tree f7a86329），與 pinned repo tree c3c33712 不符；已移到 `receipts/stale-duplicate-ckrs-r20/` 並用 pinned repo CKRS 全部重跑；舊收據不採用。CKRS collection 也非全綠：155 collected / 1 error / exit 2（jsonschema 缺失）。

## root_cause

1. **安裝/文件同步不是封存的一部分**：P2 seal 與 e2e 只驗證 repo/暫存解壓的 901 檔 tree；active Codex marketplace/cache、Claude Code mount、story docs 不在封存更新管線內，所以 host 仍 r23/r20、README 仍 r20/r23。處置：RESIDUAL_LEDGER（安裝/文件 drift）或 RETIRE（stale duplicate）；不是能力本體不存在。
2. **政策包 facts schema 缺欄位 + P1 只改 backlog 標籤**：`DC-PUSH-RESEARCH-BRANCH` 只看 action/evidence 不看 visibility；P1 把 CLASS-R-01 標 DISPOSITIONED_P1 但沒同步 policy/ledger，agent 無法從標籤知道未接線。處置：PATCH_BASE（加 visibility/remote_owner/audience facts + 負測 + delta 重驗）。
3. **QMD doctor 與 index runtime 不同層**：doctor 只探 version/模型檔；index 在 trust config/SQLite 開啟失敗，search 15s deadline 後 fallback。fallback 標示正確但 capability 宣稱 `AVAILABLE_CONFIGURED` 未被實際路徑支持。處置：RESIDUAL_LEDGER（隔離環境修 QMD index；未修前只可 lexical fallback）。
4. **殘餘/跨票帳本機制未閉合**：P1 ledger ephemeral key 導致 Owner amendment 只能在 P2 evidence 記錄（R-P1-03），R-P1-02 屬 Owner blocker 未入 ledger；fleet 票是另一個 construction ticket，WIP 未 append。處置：各列 RESIDUAL_LEDGER/OWNER_TRUE_GATE/RETIRE，不偽造 append。
5. **封存停點選了 PASS blocking=0 就封**：R1-A1..A6 為非阻斷 advisory，未進殘餘帳、未修；TUNED 的 review 綁定只到 path、model-chain 只到 candidate；guardian review helper 可由 caller 生成 PASS；budget caps 在 policy pack 仍 null 而 runtime 用 code constants。處置：RESIDUAL_LEDGER（NEW，未入簽章帳）＋Owner 真門（active routing 變更）＋MAKER 硬化。
6. **宣稱面比實體慢**：VERSION.json/README/STATUS 不在 freeze 必要更新範圍，導致「current release」文字與 pin/plugin.json 不一致。處置：RESIDUAL_LEDGER（文件對齊）。

## evidence

### 本輪實際觸發的研究路由（皆附 receipt；未觸發者不宣稱）

| 路由 | 實際觸發 | 收據/結果 |
|---|---|---|
| CKRS version/plugins/capabilities/qmd-doctor（pinned repo plugin-dist, tree c3c33712） | 是 | `receipts/ckrs-version-pinned.json`、`ckrs-plugins-pinned.json`、`ckrs-capabilities-pinned.json`、`ckrs-qmd-doctor-pinned.json` |
| CKRS brief / jit-init（pinned） | 是 | `receipts/ckrs-brief-pinned.json`、`ckrs-jit-init-pinned.json`；`ckrs-run/brief.json`、`ckrs-run/jit-state.json` |
| CKRS search（3 次 summary-only，authorized registry，pinned） | 是（但 3 ledgers 均 operation_status=PARTIAL、findings_total=0） | `receipts/ckrs-search-transition-pinned.json`、`ckrs-search-residual-pinned.json`、`ckrs-search-installed-pinned.json`；`ckrs-run/query-summary.json`；**不宣稱檢索命中**，實證改由本地檔讀取/實跑 probes |
| CKRS QMD sectionize/init/index/search（pinned） | 是（index 失敗、search FALLBACK） | `receipts/ckrs-qmd-sectionize-pinned.json`、`ckrs-qmd-init-pinned.json`、`ckrs-qmd-index-pinned.json`、`ckrs-qmd-search-pinned.json` |
| CKRS evidence-verify（4 claims，pinned） | 是（整體 BLOCKED） | `receipts/ckrs-evidence-verify-pinned.json`；`ckrs-run/evidence-verify-out/evidence-result.json`（3 VERIFIED / 1 INSUFFICIENT） |
| CKRS report-audit / ledger-summary / manifest-build / manifest-verify | 是 | `ckrs-run/report-audit.json`、`ckrs-run/query-summary.json`、`ckrs-run/delivery-manifest.json` + `receipts/ckrs-*.json` |
| AES version/doctor/doctor --ckrs-root/p2 help/help | 是 | `receipts/aes-version.json`、`aes-doctor.json`、`aes-doctor-ckrs-repo.json`、`aes-doctor-ckrs-cache-v112.json`、`aes-p2-help.json`、`aes-help.json` |
| AES subject recompute / git state / installed hashes | 是 | `receipts/subject-recompute.stdout.txt`、`receipts/git-state.json`、`probes/RESULTS.json#installed_diff` |
| AES targeted pytest（8 模組 42 測試） | 是 | `receipts/pytest-targeted8.json`（exit 0, 42 dots, subject unchanged） |
| AES full pytest rerun | 部分（600s timeout） | `receipts/pytest-aes-full.json`（exit 124, NOT_COMPLETED, subject unchanged, stdout 15 F）；sealed log 969/0/5；另列 HCS-S8-023 |
| 原生多子代理 lanes / 獨立 classifier / 對抗 lane | 是（同模型家族） | `lanes/NATIVE-SUBAGENT-RECEIPTS.json`；見 limitations 獨立性降級 |
| Web/U1 fetch、specialist-deep、evidence-challenge、rca-investigate、parse-mature | 否（未宣稱） | 不宣稱；列 NOT_CHECKED |
| 初次 stale CKRS r20 receipts | 是但**降級不採用** | 已移至 `receipts/stale-duplicate-ckrs-r20/`；pinned receipts 取代 |

### 核心證據錨點

- 凍結 subject 重算：`file:research/aes-half-census-2026-12-29/receipts/subject-recompute.stdout.txt:1`（`subject_digest 34feeb09...`, `file_count 1118`）；closure `file:AES/evidence/p2/P2-CLOSURE.json:13`。
- P2 seal：`file:research/aes-half-census-2026-12-29/probes/RESULTS.json:1`（`p2_zip_sha_ok=true, p2_zip_files=901, p2_zip_tree_ok=true, p1_zip_sha_ok=true`）。
- 測試對帳：`file:research/aes-half-census-2026-12-29/probes/RESULTS.json:1`（collect 974 == sealed 969+5）；sealed log sha256 `e4e739fd...`。
- 政策探針：`file:research/aes-half-census-2026-12-29/probes/RESULTS.json:1`（14/14 decision classes、14/14 forbid rules 皆 matched 且 perturbation 改變結果；visibility gap AUTO）。
- 安裝差異：`file:research/aes-half-census-2026-12-29/probes/RESULTS.json:1`（AES cache 824 vs repo 901，only_b=77，changed=16；CKRS cache 71 vs repo 73）。
- 殘餘鏈：`file:AES/AMBP/governance/RESIDUAL-LEDGER.jsonl:1`（8 events / chain_ok=true）與 `file:AES/evidence/p2/FIVE-CONDITIONS-RECONCILIATION.json:77`（effective active 3）。
- Tuned/模型鏈：`file:AES/evidence/p2/MODEL-CHAIN-DECISION.json:1`、`file:AES/evidence/p2/TUNED-PACKAGE.json:1`、`file:AES/evidence/p2/TUNED-INDEPENDENT-REVIEW.json:1`。
- 文件漂移：`file:AES/README.md:7`、`file:AES-CKRS/README.md:3`、`file:AES-CKRS/VERSION.json:1`、`file:AES/AMBP/r23/generated/acceptance.tsv:1`。

## limitations

- **NOT_CHECKED 清單**（完整 `census/NOT-CHECKED.tsv`，共 {len(not_checked)} 列）：
""" + "\n".join(f"  - {l.split(chr(9))[0]} {l.split(chr(9))[1]}: {l.split(chr(9))[3]} — {l.split(chr(9))[4] if len(l.split(chr(9)))>4 else ''}" for l in not_checked[:20]) + f"""
- **抽取模型與盲區**：reachability 以 AST import 由 `aes.cli`/`aes.__main__` 閉包：108 modules 中 83 reachable、20 top-level unreachable（`aes.cee_v1`、`aes.compiler_v1`、`aes.delivery_v1`、`aes.evidence_v1`、`aes.fde_v1`、`aes.governance_v1`、`aes.host_v1`、`aes.intent_audit_v1`、`aes.intent_governance_v1`、`aes.jit_v1`、`aes.knowledge_v1`、`aes.oirp_v1`、`aes.prefab_v1`、`aes.release_gate_r16`、`aes.sbb_v1`、`aes.scope_v1`、`aes.security_v1`、`aes.source_relocation`、`aes.tools_v1`、`aes.v1_audit`；部分由 scripts/外部入口使用，不直接判死）。動態 `importlib`、entry_points、外部 host 注入、data-driven dispatch 是盲區；policy evaluator 可跑不等於每個 runtime action 都經 PEP。
- **本輪未重跑完整測試**：full rerun 600s timeout（exit 124、NOT_COMPLETED、subject 未變、timeout 前印出 15 個 `F`）；sealed 969/0/5 與 fresh collect 974 exact 相符，targeted 8 模組 42 測試有 exit 0 receipt；CKRS collect 155/1 error/exit 2；其餘測試僅以 sealed log 為 `TESTED`（非本輪 ACTUAL_RUN）。
- **遠端/主機**：Muse VM 無授權 remote channel → UNREACHABLE_UNVERIFIED；Orca live/GUI/worker-start 未驗（BLOCKED_OWNER_MUST_OPEN）；UAC/ACL live 未驗；未做網路 push/readback。
- **抽核與不一致率**：{spot_line}。
- **CKRS report-audit（pinned）**：`missing_dimensions=[]`，但有 warned：`SOURCE_COVERAGE_BELOW_MIN:0.0006:0.25`（workspace inventory 316,035 檔，含 node_modules/generated；不是語義未讀）與 `SOURCE_SCAN_INCOMPLETE:92`（ACL/斷鏈掃描錯誤）；如實揭露，不把 audit ok 當語義完備。實際結果見 `ckrs-run/report-audit.json` 與 `receipts/ckrs-report-audit-pinned.json`（本報告不把自身 audit 檔寫成已驗 locator，避免循環）。
- **CKRS search**：3 次 pinned summary-only search ledger 均 `PARTIAL`、`findings_total=0`（exact_lexical_ripgrep，未命中）；本報告不引用它們作支持證據，改以實際檔案讀取、hash 重算與 probes 為證據。
- **Evidence subject binding**：frozen subject hash 34feeb09 只覆蓋 `AES` 樹且 `full_scope.py:73-92` 排除 `evidence/`、`release/`、`plugin-dist/`；CENSUS 以 `evidence_binding` 分欄（SUBJECT_TREE / RECEIPT_BOUND_TO_SUBJECT / EXCLUDED_FROM_SUBJECT_UNBOUND）；48 列 UNBOUND 已清空 subject hash，不假綁定。
- **宣稱上限**：subject `v1.1.2-p2-20261229` / b21af0e / `34feeb09...`；universe rows {cov['universe_rows']}；census rows {cov['census_rows']}；spotcheck rows {cov['spotcheck'].get('spotcheck_rows')}；本報告不升格 `TEST_ENV_ONLY`，不宣稱 `host_authenticity_verified`、`formal_qualification`、`public_release`。
- **獨立性降級**：所有本輪 lane/classifier 與 Main 同模型家族；先前 round5 外審同為 DeepSeek V4.1 Flash 1214 家族。宣稱一律為 `SAME_FAMILY_REVIEW_NOT_CROSS_FAMILY`，不得用作跨家族獨立驗證。
- **未入帳**：`ENTRY-INPUT.json` 已備（census row count/sha），`superseded_pointer=null`、`ledger_pointer=null`；B 驗收工單入帳後才加 superseded 指標並 exact compare 列數。

## seeds

| seed_id | 說明 | captured | census rows | truth×disposition | 摘要 |
|---|---|---|---|---|---|
""" + "\n".join(f"| {s['seed_id']} | {s['description']} | {s['captured']} | {','.join(s['census_row_ids'][:4])}{'…' if len(s['census_row_ids'])>4 else ''} | {s['truth_axis']}×{s['disposition_axis']} | {s['status_summary'][:180]} |" for s in seeds) + f"""

## classification

- 分類者：Main 依機械規則產生，之後由獨立 context 原生 classifier 子代理抽樣重分類；皆同模型家族（獨立性降級）。抽核明細見 `classification/SPOTCHECK.json`、`classification/CLASSIFICATION.jsonl`。
- 分類理由/嚴重度/owner/trigger/expiry/到期後果逐列在 `census/CENSUS.tsv` 與 `census/CLASSIFICATION.tsv`。
- 本表為 B 驗收工單入帳與 MAKER 擴編工單輸入；**完成即停，修補/擴編待 Owner 授權**。
"""

(ROOT / "research-report.md").write_text(md, encoding="utf-8", newline="\n")
print(json.dumps({"report": str(ROOT / "research-report.md"), "bytes": len(md.encode("utf-8")),
                  "lines": md.count("\n") + 1}, ensure_ascii=False))
