# AMBP r10 Drift & Coverage Audit（2026-12-21）

- 版本：AES 0.9.0／AMBP 2026.12.21-r10；無第四 runtime/scheduler。
- 來源覆蓋：28 turns／72 REQ／83 DAG／117 AC；REQ-AES-061..072 全部具 task+case；歷史 001..060 以全量回歸覆蓋。
- 工具鏈：core/toolchains/r10-toolchain.json 8 工具全部 QUALIFIED_ACTIVE（真實命令探針、executable sha256、output sha256、rollback）；無候選/未鑑定狀態。
- 版本漂移：src/__init__、pyproject、profile、lock、plugin-dist、release zip、README/AGENTS/GOAL/MASTER 全為 0.9.0/r10；r9 與更早 artifacts 唯讀保留。
- 契約覆蓋：closure strict identity、canonical DAG、loop audit、JIT decisions、real-defect EDL、CI workflows 皆具 exact test node。
