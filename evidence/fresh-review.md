# Fresh Review（r2）

日期：2026-12-14｜範圍：r2 修補後的 AMBP 與施工接縫；不是產品實測。

## 結論

B3 對 r1 的破壞性審查為 **REJECT**：Expand gate 無機器強制、native product_root 錯指 PA-ASES、
approval-only 可 formal、import 不驗 DAG、同 digest no-op、自檢可被等數量替換騙過、DAG 雙表示、
跨文件 digest 不綁定。

r2 修補後，對同一批負例重跑：

| 負例 | r2 結果 |
|---|---|
| 改 case expected／spec THEN（重算 digest） | 拒 `SPEC_CASE_MISMATCH` |
| 改 trace 外鍵 | 拒 `TRACE_MISMATCH` |
| 清空 requirement source_refs | 拒 `SOURCE_MISSING` |
| DAG cycle（sources/dag/bundle 同步） | 拒 `DAG_CYCLE` |
| 改 gate subject | 拒 `GATE_SUBJECT` |
| 改 PACK 並重算 member/content/bundle digest | 拒 `PACK_SEMANTIC` |
| 改 requirement 文字（未改 subject） | 拒 `SUBJECT_MISMATCH`（subject manifest 綁定） |
| 改 VERSION／MANIFEST／gate digest | 拒 `VERSION_*`／`MANIFEST_STALE`／`GATE_DIGEST` |

## 仍存限制（已在 gate／README 標示）

- native `execute` 本身不讀 gate；合法入口是 `support/construction_execute.py`。
- native `import` 的 approval-only／no-op／不驗 DAG 缺陷未改 PA-ASES 本體；由 wrapper 先驗。
- C01–C10 未執行；G05–G08 NOT_RUN。

判定：**ACCEPT-FOR-CONSTRUCTION（C01 READY）**；不是產品驗收。
