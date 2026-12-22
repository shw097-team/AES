# AES AMBP — Agent-Ready Master Blueprint Package（2026.12.22-r11 / v0.10.0）

此目錄是 AES **v0.10.0** 的 AMBP **2026.12.22-r11 主用＋可執行施工定案**；治理狀態 `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`。

- 92 requirements（r10 72 inherited lineage + r11 20 active）、105 DAG tasks（T84–T105 new）、155 acceptance cases（AC-118–AC-155 new）。
- r11 新增 FSOC/Oracle Lock/FSAR/Mission Gate/SBB-LI/JIT/TRC 真消費/EDL D3-D4/DF 20 回歸。
- 四 Blueprint：`blueprint/01-intent-outcomes.md`、`02-domain-requirements.md`、`03-architecture-contracts.md`、`04-implementation-verification.md`。
- Compiler bundle：`bundle/bundle.json`（6 verified members）；full-scope authority：`full_scope/scope.json` + `oracle-lock.json`。
- 本版證據：`../evidence/r11/`；自檢與 traceability：`r11/`。
- 本地證據 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；外部評測/J5/作品授權為非阻斷 advisory。
