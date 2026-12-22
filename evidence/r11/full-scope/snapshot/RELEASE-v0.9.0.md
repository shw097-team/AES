# AES v0.9.0 — R10 Full-Stack Landing Release (AMBP 2026.12.21-r10)

- **Version**: `0.9.0`
- **AMBP**: `2026.12.21-r10`（`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`）
- **Release tag**: `v0.9.0`
- **Runtime**: `V090_FULLSTACK_R10_IMPLEMENTED_LOCAL_TESTED`；R2-P8 維持 `IMPLEMENTED_LOCAL_TESTED`
- **Rollback LKG**: `v0.8.0`（tag/bytes preserved）
- **Blueprints**: 《AES全棧工程閉環_升級藍圖》＋ `AMBP/r9` 落地

## Highlights

- **工具鏈真實安裝與鑑定**：OpenSpec 2.4.1、mise 2026.12.14、REA 7.2.0、zizmor 1.33.1、Node 24.24.0、Python 3.11.9、pytest 9.1.1、Git 2.53.0；`core/toolchains/r10-toolchain.json` 8 工具全部 QUALIFIED_ACTIVE，含真實 probe、executable sha256、output sha256、授權、rollback。
- **TRC 可執行資格化**：`tool_realization.execute_qualification_command` / `build_qualification_receipt`；失敗或版本不符 fail-closed。
- **RCC strict identity（D1 修補）**：`closure.contract_digest`＋`plan_revision`；拒錯 plan_revision、錯 contract_digest、extra task、未完成 case、cohort 降級、orphan/cycle。
- **canonical DAG 修補（D2 修補）**：`aes tools project --dag AMBP/sources.json` 支援 sources dag list 與逗號/分號依賴。
- **整合 LOOP AUDIT**：`src/aes/loop_audit.py`＋`aes loop audit|status`，串接 DOP/RCC/TRC/JIT/EDL，輸出 `AES_LOOP_AUDIT_RECEIPT`；任一失敗 `FAIL_CLOSED` exit 1。
- **JIT per-task routing**：14 能力（CKRS 6、PA-ASES 7、AES 1）逐 task 全量考慮；`evaluate_task_routing`；`evidence/r10/capability-routing-decisions.json`。
- **EDL real-defect Tier B**：baseline `98adb7e` 的真實缺陷 D1/D2 紅→修補→同 oracle 綠；`same_oracle=true`、`repaired_defects=2`。
- **closure preflight**：支援 canonical `AES_RCC_CLOSURE_CONTRACT` ledger 驗證。
- **AMBP r10**：28 turns／72 REQ／83 DAG／117 AC；CR-AES-027；Owner authorization r12；r9 與更早歷史保留。
- **插件封裝**：release ZIP 內含 runtime toolchain registry、AMBP sources/r10、helper scripts（preflight/EDL/qualify）；55 files。

## GPT 平台外掛升級包（v0.9.0 / AMBP r10）

- 目錄：`gpt-upgrade-2026-12-21-v090/`（repo 與 workspace 均有）
- 內容：`aes-0.9.0-plugin.zip`、`ckrs-0.6.0-skills-plugin.zip`、`pa-ases-blueprint-compiler-0.4.0.zip`、`pa-ases-fde-stack-0.2.0.zip`、`aes-fullstack-0.9.0-gpt-upgrade.zip`（547,318 bytes；SHA-256 `99b53a5e8bf631f2550abfcea0267ac4d6113744b82aab05e2f009f1c1aa2ea4`）、`README.md`、`SHA256SUMS.txt`
- 逐步上傳指引見 `gpt-upgrade-2026-12-21-v090/README.md`；套件清單與 digest 收據見 `evidence/r10/gpt-upgrade-package.json`。

## Release artifact

- `release/aes-0.9.0-plugin.zip`
- Size: 279,990 bytes; 55 files
- SHA-256: `d60acf598c1bc6d482d3b679ab0f3a84a6168dc478a643eb5e8830c09252b224`
- AMBP bundle digest: `8679e17e9f2d5b06cef5793648b2e4d083fde3905b82a45eff11cbdbbff1a730`
- AMBP content digest: `fe3a1a13e6526b51e932b5298204416c21ecb795ca7138d480e216b882d7a2ab`
- Plugins: Blueprint Compiler `0.4.0`、FDE Stack `0.2.0`、CKRS `0.6.0`

## Verification

- AES full pytest：`evidence/r10/pytest-aes.txt`
- PA full pytest：`evidence/r10/pytest-pa.txt`
- CKRS plugin-dist tests：`evidence/r10/pytest-ckrs.txt`
- Loop audit：`evidence/r10/loop-audit.json`
- Toolchain probes：`evidence/r10/toolchain/*-probe.json`
- EDL real-defect：`evidence/r10/dogfood/edl-r10-report.json`
- Closure contract/ledger：`evidence/r10/closure/closure-contract.json`、`closure-ledger.json`
- Secret scan：`evidence/r10/secret-scan.json`（0 findings）
- Manifest / install probe / release receipt：`DELIVERY-MANIFEST.json`、`evidence/r10/install-probe.json`、`evidence/r10/RELEASE-RECEIPT.json`

## Boundaries

- `TEST_ENV_ONLY`、`host_authenticity_verified=false`；不是宿主簽章或 formal qualification。
- 作品授權選擇、外部獨立評測、J5/宿主簽章為非阻斷可選（不影響全功能、不提醒）。
- 歷史 v0.5.0/v0.6.0/v0.6.1/v0.7.0/v0.8.0 tags／bytes／evidence 保留；原始上游唯讀；CEE 固定 `DESCRIPTIVE_ONLY`；ruleset 未改。
