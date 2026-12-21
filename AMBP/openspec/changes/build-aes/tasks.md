# Tasks — build-aes v0.5.0（AMBP 2026.12.21-r7）

## v0.1.0–v0.3.0 歷史基線

- [x] T01–T26：AMBP、CLI、RoundGuard、activation、CKRS v0.5 bridge、goal_key、acceptance binding、P-1 freeze 與 v0.3.0 交付。
- [x] 歷史 evidence 與 commits 保留；不覆蓋、不重寫。

## v0.4.0 / AMBP 2026.12.20-r4

- [x] T27 需求撤回與一致性更新：
  - [x] Owner 授權檔 `AMBP/OWNER-AUTHORIZATION-2026-12-20-v04.md`
  - [x] 版本升至 `0.4.0`／r4（`__init__.py`、`pyproject.toml`、profile、lock）
  - [x] profile `claim_status` 縮為 `native_plan_e2e`、`formal_release`；退役 key → `PROFILE_INVALID`
  - [x] CEE evaluate 全部 `claim_scope="DESCRIPTIVE_ONLY"`；移除退役結果欄位；保留 provenance
  - [x] `AMBP/sources.json` r4：25 REQ、27 DAG、36 AC
  - [x] `AMBP/acceptance/cases.tsv` 同步 36 案與正確測試節點
  - [x] `build-aes` spec／design／proposal／tasks 更新
  - [x] 四 PACK、GOAL、Master Blueprint、README、AGENTS、policies 更新
  - [x] CR-AES-018 登錄
  - [x] PA-ASES Blueprint Compiler 重編 bundle；lock digest 同步
  - [x] tests 更新；pytest 全綠
  - [x] E2E、doctor live、secret scan、wheel/install/rollback
  - [x] v0.4 LOOP log、fresh review、manifest、push readback、clean clone

## Verification

- [x] `python -B -m pytest -o addopts='' -q -p no:cacheprovider`
- [x] `python -B scripts/e2e_demo.py`
- [x] `python -B scripts/secret_scan.py`
- [x] `python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs`
- [x] `python -B -m aes manifest-build ...` + `verify-manifest`
- [x] remote readback 與 clean clone

## v0.5.0 / AMBP 2026.12.20-r5（前版 AMBP 施工；歷史保留）

- [x] T28–T38 的 AMBP 規範化／施工計畫：r5 時 runtime 尚未施工。
- [x] U12／Owner v05／CR-AES-019：AMBP 主用授權與 runtime PLANNED 狀態分離。
- [x] sources r5：16 turns／36 REQ（026..036）／38 DAG（T28..T38）／58 AC（37..47 DOC、48..58 runtime PLANNED）。
- [x] 四 PACK、GOAL、Master Blueprint、README、AGENTS、OpenSpec、policies、evidence map 同步。
- [x] profile claim 與 Blueprint Compiler、lock digest、pytest/E2E/review/readback/clean clone。

## v0.5.0 / AMBP 2026.12.21-r7（R2-P0..R2-P7 runtime 實作施工）

- [x] T28 / R2-P0：baseline／candidate branch／baseline tag 保留、原始上游 zero diff、狀態分離與證據。
- [x] T29 / R2-P1：vNext contracts/profile/migration（`control_ledger.py` 共用既有 SQLite；legacy route 保留）。
- [x] T30 / R2-P2：`host_adapter.py` 本機 raw parser／NativeBindingReceipt；fixture/caller 不進 strict。
- [x] T31 / R2-P2：`plan_registry.py` append-only PlanRevision、CAS、supersede/invalidation。
- [x] T32 / R2-P3：`orchestrator.py` ExecutionGrant/LaneLease/verify-grant；PA strict execute gate／fail-closed。
- [x] T33 / R2-P4：`delegation.py` HostEvent/DelegationReceipt／worktree checker；PA candidate checkpoint 接線。
- [x] T34 / R2-P5：`effects_v2.py` bounded effect/recovery、telemetry UNKNOWN、no-progress；AcceptanceReceipt/ReviewerReceipt。
- [x] T35 / R2-P6：`research_adapter.py` CKRS v0.5 handoff；AES-CKRS candidate read-only `aes-handoff`。
- [x] T36 / R2-P7：`paases_evidence.py` assure/deliver/install/rollback receipts、統一 manifest、fresh review。
- [ ] T37 / R2-P7-PG：Owner 明示 Promotion Gate 前不得改 main pin/lock/tag/identity；仍 OPEN_OWNER_DECISION／PLANNED。
- [ ] T38 / R2-P8：OIRP/AIKD/SBB/RCA/CEE/CI 各自 CR，可選且不阻塞核心；仍 PLANNED。
- [x] sources r7：20 turns／47 REQ／50 DAG／76 AC；AC-48..56 本地 PASS_TESTED（TEST_ENV_ONLY）、AC-57..58 PLANNED。
- [x] profile／lock／bundle／docs 同步；pytest、vNext E2E、doctor、manifest、secret scan、fresh review、push readback／clean clone。

## Verification（r6）

- [x] `python -B -m pytest -o addopts='' -q -p no:cacheprovider`
- [x] `python -B scripts/e2e_demo.py`
- [x] `python -B scripts/secret_scan.py --out evidence/security/secret-scan-v06.json`
- [x] `python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs`
- [x] `python -B -m aes evidence-v2 manifest-build ...`／`verify-manifest`
- [x] remote readback 與 clean clone

## r7 任務（2026.12.21-r7；主用＋可執行施工定案；runtime P8 PLANNED）

- [x] T39 / REQ-AES-037：AMBP r7 主用可施工定案、CR-AES-022、Owner authorization 2026-12-21-r7、基線凍結。
- [ ] T40 / REQ-AES-045：CKRS 兩紅重現修復、strict handoff guard、request binding、tree pin 對帳（PLANNED）。
- [ ] T41 / REQ-AES-038：同 DB goal binding adoption、binding_json NULL、activation 單一權威（PLANNED；CR-U04）。
- [ ] T42 / REQ-AES-037：Adaptive Routing need/risk→M0–M4 候選（PLANNED）。
- [ ] T43 / REQ-AES-039/040：OIRP＋AIKD 配對 references/contracts（PLANNED）。
- [ ] T44 / REQ-AES-041：CEE DESCRIPTIVE_ONLY＋evidence verification 加嚴（PLANNED）。
- [ ] T45 / REQ-AES-042/043：SBB＋RCA Specialist references（PLANNED）。
- [ ] T46 / REQ-AES-044：strict gate/Assure/Deliver/evidence 加嚴（PLANNED）。
- [ ] T47 / REQ-AES-046：Native host／真 lanes／CI candidate（PLANNED；缺 host → BLOCKED_HOST_CAPABILITY）。
- [ ] T48 / REQ-AES-046：整合 dogfood／recompile／fresh review（PLANNED）。
- [x] T49 / REQ-AES-037/047：AMBP r7、plugin-dist runtime 同步、lock/profile/bundle、manifest、secret scan。
- [ ] T50 / REQ-AES-046/047：版本化 promotion／安裝回滾讀回與工具鏈掛載驗證（PLANNED）。
- [x] sources r7：20 turns／47 REQ／50 DAG／76 AC；AC-59..76 分列 DOC_CONTRACT_TESTED／PLANNED。
