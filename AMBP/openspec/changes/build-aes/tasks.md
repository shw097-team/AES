# Tasks — build-aes v0.4.0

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
