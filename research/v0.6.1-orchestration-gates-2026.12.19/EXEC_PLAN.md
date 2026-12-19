# Exec Plan — CKRS v0.6.1-gates

## Composition
- Native Goal：持有 outcome、停止與完成。
- 本檔：只記寫域、依賴、任務與驗證；不重複 Goal。
- `TASKS.tsv`：READY/NEXT/DONE 狀態板。
- CKRS JIT：研究與覆蓋狀態；PA-ASES FDE：AMBP 匯入與施工對帳。

## DAG
| Task | Depends | Write scope | Verification |
|---|---|---|---|
| V61-T01 | — | `work/.../sources.json`, `ambp/` | CKRS 研究→AMBP compile→selfcheck→FDE candidate import |
| V61-T02 | T01 | `plugin-dist/ckrs/skills/*/SKILL.md`, `config/`, `plugin.json`, `README.md` | 三入口 guard/frontmatter/config/version readback |
| V61-T03 | T02 | `ckrs_runtime/orchestration.py`, `cli.py`, `builtin.py`, `jit.py`, `artifacts.py` | capability probe、run-dir gate、activation/completion、role deny、closeout |
| V61-T04 | T03 | `knowledge-search/ckrs_module.py`, `technical-investigation/.../ckrs_module.py`, `orchestration.py` | hard budget charge/lock/dedupe + gated retrieval |
| V61-T05 | T02,T03,T04 | `tests/integration/test_v061_*.py`, existing tests | RED→GREEN gates + full pytest |
| V61-T06 | T05 | 受複查影響的檔案 | fresh-context review、RCA/fix 或 ACCEPT、full regression |
| V61-T07 | T06 | `research/v0.6.1-orchestration-gates-2026.12.19/`, push | accept evidence、manifest、push readback、main/tag frozen |

## Loop budget
最多 3 個實作／複查迴圈；每圈只處理新證據支持的缺陷，同根因不重試第三策略。
