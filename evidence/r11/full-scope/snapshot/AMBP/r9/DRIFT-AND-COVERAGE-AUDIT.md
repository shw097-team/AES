# AMBP r9 Drift & Coverage Audit（2026-12-21）

- 版本：AES 0.8.0／AMBP 2026.12.21-r9；R2-P8 維持 IMPLEMENTED_LOCAL_TESTED。
- 來源覆蓋：source→REQ→DAG→AC→test/evidence exact-set；REQ-AES-049..060 全部具 task+case；r8 001..048 標 VERIFIED_SAME_OUTCOME 由全量回歸覆蓋。
- 配置文件同步：`core/profiles/aes-joint.json`、`core/AES.lock.json`、`plugin-dist/aes/runtime/**`、`AMBP/bundle/**`、`AMBP/acceptance/cases.tsv` 以 script 同步並由測試比對 bytes/digest。
- 飄移檢查：`__init__.py`/`pyproject.toml`/plugin.json/profile/lock/README/AGENTS/GOAL/MASTER/release 均為 0.8.0/r9；無殘留 PLANNED；docs 無退役 claim/relative-advantage。
- 工具覆蓋：見 `TOOLCHAIN-COVERAGE.tsv`；NATIVE/REUSE/CANDIDATE/OPTIONAL/METHOD_ONLY/SKIPPED_BY_OWNER/REJECT 具名；無第四 runtime/scheduler。
- 歷史保留：`AMBP/r8/**`、`evidence/r8/**`、舊 release ZIP（0.5.0/0.6.0/0.6.1/0.7.0）位元組不變。
- 研究限制：外部方案版本/相容/效能為 OPERATOR_FED 支援，未在本機下載安裝（REA/mise/OpenSpec/zizmor 等）；不宣稱 formal VERIFIED 或 U1 direct。
