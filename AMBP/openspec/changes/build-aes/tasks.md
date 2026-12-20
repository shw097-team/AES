# Tasks — build-aes v0.5.0（AMBP 2026.12.20-r5）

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

## v0.5.0 / AMBP 2026.12.20-r5（本輪 AMBP 施工）

- [x] T28–T38 的 AMBP 規範化／施工計畫：不勾選 runtime 施工；下方 T28..T38 為 R2 runtime PLANNED，保持 `[ ]`。
- [x] U12／Owner v05／CR-AES-019：AMBP 主用授權與 runtime PLANNED 狀態分離。
- [x] sources r5：16 turns／36 REQ（026..036）／38 DAG（T28..T38）／58 AC（37..47 DOC、48..58 runtime PLANNED）。
- [x] 四 PACK、GOAL、Master Blueprint、README、AGENTS、OpenSpec、policies、evidence map 同步。
- [x] profile `native_plan_e2e` 改為 `LIMITED_NATIVE_BINDING_NOT_IMPLEMENTED`；保留兩個 claim keys、CEE 描述性與退役 claim 拒絕。
- [x] PA-ASES Blueprint Compiler 重編 bundle；lock digest 同步。
- [x] pytest/E2E/doctor/manifest/secret scan/fresh review/push readback/clean clone。

## R2-P0..R2-P8 runtime 施工（全部 PLANNED；本輪未實作）

- [ ] R2-P0 / T28：治理、baseline 與 candidate branch 建立；原始上游與 baseline tag 不動。
- [ ] R2-P1 / T29：vNext contracts／profile／SQLite migration；legacy route 保留。
- [ ] R2-P2 / T30：Native Goal/Plan raw adapter、NativeBindingReceipt；fixture 不冒充真 raw。
- [ ] R2-P2 / T31：GoalBinding、append-only PlanRevision CAS、supersede/invalidation。
- [ ] R2-P3 / T32：ExecutionGrant/LaneLease/verify-grant、PA strict execute gate、cross-store recovery。
- [ ] R2-P4 / T33：DispatchTicket/HostEvent/DelegationReceipt、真 native subagents/worktrees/Main merge。
- [ ] R2-P5 / T34：bounded L3、EffectAttempt、AcceptanceReceipt、telemetry UNKNOWN、no-progress。
- [ ] R2-P6 / T35：CKRS v0.5 research request/collect/handoff、0.6.x 拒。
- [ ] R2-P7 / T36：PA assure/deliver/install/rollback、統一 manifest、fresh ReviewerReceipt、完整 E2E。
- [ ] R2-P7-PG / T37：Owner 明示 Promotion Gate；未過不改 main pin/lock/tag/identity。
- [ ] R2-P8 / T38：OIRP/AIKD/SBB/RCA/CEE/CI 各自 CR，可選且不阻塞核心。

## Verification（本輪 AMBP）

- [x] `python -B -m pytest -o addopts='' -q -p no:cacheprovider`
- [x] `python -B scripts/e2e_demo.py`
- [x] `python -B scripts/secret_scan.py`
- [x] `python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs`
- [x] `python -B -m aes manifest-build ...` + `verify-manifest`
- [x] remote readback 與 clean clone
