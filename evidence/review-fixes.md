# Review Fixes（r2）

| ID | r1 問題 | r2 處置 | 驗證 |
|---|---|---|---|
| RF-01 | Gate 只是 Markdown／開工循環 | 三層閘門＋JSON＋wrapper；C01 不等 G05–G08 | `construction_entry.py` C01 READY |
| RF-02 | target_ref 是 delivery branch | 冷凍主體 SHA-256＋approval/snapshot 同件 | subject `57490ce5…` |
| RF-03 | DAG 四組非祖先寫域重疊 | 縮至互斥子目錄 | verifier 重算 0 重疊 |
| RF-04 | 自檢固定數量／假綠 | spec/case 相等、trace、DAG、gate、subject、MANIFEST、PACK 語義 | PASS＋7 負測 |
| RF-05 | N1–N5 摘要當原話 | 原話節錄＋G02/G03 | `sources/DISCOVERY.md` |
| RF-06 | trace 無來源欄／反向映射 | 加 source_refs/owner_turns、source-registry、source-to-requirements | verifier 雙向檢查 |
| RF-07 | 工具只有字面提及 | 40 列 registry＋pins | `sources/tooling.candidates.tsv` |
| RF-08 | ATT-03 bytes 漂移 | 記現地 bytes（CRLF），不重寫原件 | `evidence/source-drift.md` |
| RF-09 | STATUS/MANIFEST/readback 漂移 | r2 重建 | `MANIFEST.json`、`public-readback.json` |
| RF-10 | native execute/import 接縫 | 包裝成 gate/formal wrapper；不改 PA-ASES | `support/construction_execute.py`、`formal_import.py` |

DAG 重疊的舊宣稱（r1 `review-fixes` 稱無重疊）已由本表取代；實際重算為 0。
