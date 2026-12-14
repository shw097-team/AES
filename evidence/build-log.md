# Build Log（r2）

| 步驟 | 命令／結果 |
|---|---|
| 基線 | `openspec validate build-ckrs --strict` → valid；r1 self-check PASS |
| 反查 | 三個 native 子代理 → `私有 work/repair-2026.12.14-r2/audit/B1–B3` |
| 修補 | sources/tasks/DAG/spec/cases/design/tooling/trace/verifier |
| subject | `support/subject_manifest.py` → `57490ce5…` |
| compile | `pa_ases compile` → `2026.12.14-ckrs-2` / `0bf8feec…` |
| import | `support/formal_import.py` → formal=true / scope OPEN |
| verify | `support/verify_ambp.py` → PASS |
| negative | `support/verify_ambp.py --selftest` → 7/7 rejected |
| entry | `support/construction_entry.py` → C01 READY |
