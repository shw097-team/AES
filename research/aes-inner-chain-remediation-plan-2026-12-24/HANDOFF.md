# HANDOFF — 新 SESSION 接手 AES 全棧內鏈修復（2026-12-24）

## 0. 新 SESSION 先讀（順序）

1. `CANDIDATE-FREEZE.md` — 這是**凍結候選**，不是已升格主用／已修好產品。
2. `CLOSEOUT.md` — 本 SESSION 結論、驗證、上推與邊界。
3. `deliverable/AES_INNER_CHAIN_REMEDIATION_SOLUTION.md` — 完整方案。
4. `handoff/README.md` → `handoff/RUNBOOK.md` → `handoff/NEW-SESSION-PROMPT.md`。
5. `handoff/remediation-plan.json`、`handoff/ambp-r15/sources.json`、`handoff/implementation/*`、`handoff/validation/*`。

## 1. 接手現況（必知）

- 本地根目錄：`C:\Projects\Agent_Workspace\AES_Workspace`
- 本 SESSION 封包：`C:\Projects\Agent_Workspace\AES_Workspace\research\aes-inner-chain-remediation-plan-2026-12-24`
- 遠端：`https://github.com/shw097-team/AES.git` 分支 `research/aes-inner-chain-remediation-plan-2026-12-24`
  - delivery commit：`74af77e5903fc06d6a5673f077b7f503509ac909`
  - readback metadata commit：`e1aa08c2a8b37868621730e54b6b20d8116a51c4`
- **升格狀態：`FROZEN_CANDIDATE_FOR_HANDOFF`，尚未升格為主用／canonical。** 本 SESSION 未改任何產品 repo、既有 tag/ZIP、`AMBP/r14/**` 或 canonical AMBP。不要假設產品已修好。
- 產品 repo 目前可能有其他 SESSION 的 dirty WIP/HEAD drift；**不要把 dirty WIP 當成已完成**，也不要在原 dirty workspace 上直接施工。

## 2. 新 SESSION 下一步（照 RUNBOOK 執行）

1. **Owner authorization**：用 `handoff/ambp-r15/OWNER-AUTHORIZATION-DRAFT.md` 簽署；狀態改為 `AMBP_AUTHORIZED_FOR_CONSTRUCTION`，刪除所有 DRAFT 狀態 token，存到三個 repo 外的短 control dir（Windows 260-char 注意）。Owner 簽署與 release grant 是兩個獨立閘門。
2. **Clean baseline**：從 AES `6d38d96`／CKRS `7104d26`／PA `6333584` 或 Owner 批准的 clean baseline 建三個 clean worktree；保留其他 SESSION WIP、不清理、不記為完成。
3. **Active lock + preflight**：先跑 `handoff/validation/scripts/refresh_baseline_lock.py` 建 `baseline-lock.active.json`，再跑 `preflight.py --profile full`；必須 `READY`。**這一步在 copy candidate／修改 repo 之前。**
4. **Baseline RED + selftest**：保存 baseline raw；`run_selftest.py` 必須 positive 25/25 + HOLD 25/25 + 15 mutants caught。
5. **套用 frozen candidate**：READY 後才把 `handoff/ambp-r15` 及 signed auth 放入 clean branch（只寫 T218/T219 scope）；更新 sources.json 的 authorization_ref/target_ref；用 PA Blueprint Compiler 重編 6-member bundle 並 validate；記錄新的 candidate digest（若 owner 批准）。
6. **施工**：依 `remediation-plan.json` / `dag-additive.tsv` T209–T225 與 `change-units.json` CU-01..16；每 task 只在單一 owner repo + 已宣告 write_scope；commit 在 owner repo；不要改歷史。
7. **Post acceptance**：clean final commit + installed cache 跑 `verify_remediation.py --mode post --install-root <cache>`：
   - 必須 25/25 required PASS、0 skipped、0 failed。
   - R-03/R-17 只從 staged installed cache/clean HOME 載入，不靠 workspace PYTHONPATH。
   - R-12 驗 r14 baseline commit 全檔集合 immutable + 所有 r15 檔案宣告 + root/r15 parity + root CR append-only。
   - R-14/R-15 有 release grant：actual GitHub origin 的 `git ls-remote` + actual Release asset bytes；無 grant：sealed `HOLD_NO_RELEASE`（publication.json 與 remote-readback 都不可有 PUBLISHED claim），25/25 可過但不得宣稱 published。
   - R-19/R-21 用 native PA receipt（`AES/evidence/remediation/subject/subject.json` manifest + PA `run_exact_set`/`consume`），不可改 PA 或手寫 receipt。
8. **Final review + delivery**：fresh independent review ACCEPT、manifest/secret scan、install→readback→rollback→LKG→reinstall raw；如需 child remote publication 另外取得 Owner release grant；最後才由 Owner 決定是否升格 canonical／發布主用。
9. 任何 preflight STOP、required case fail/skip、scope 越界、secret finding、release gate BLOCK、UNKNOWN effect → 停止並保留 OPEN/HOLD raw。

## 3. 重要不可違反事項

- 不要把已凍結候選說成已升格主用；不要把 synthetic GREEN 說成真產品 post PASS。
- 不得覆寫 `AMBP/r14/**`、舊 tag/ZIP、舊 receipts；不得改 Oracle/exact-set/lock 來讓測試變綠。
- 不得複製 child 能力回 AES；不得新增第四 runtime/plugin/scheduler；不得改 GitHub ruleset。
- 憑證只在記憶體或既有 askpass/header helper 使用，不寫入 repo/log/artifact。
- 所有本地 claim 維持 `TEST_ENV_ONLY`、`host_authenticity_verified=false`。

## 4. 快速重跑 harness（於研究包）

```powershell
$V = 'C:\Projects\Agent_Workspace\AES_Workspace\research\aes-inner-chain-remediation-plan-2026-12-24\handoff\validation'
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
python -B "$V\scripts\run_selftest.py" --lane-dir $V
# baseline/preflight/post commands 見 handoff\RUNBOOK.md
```

## 5. 已知未完成（新 SESSION 必須接手）

- Owner authorization 尚未簽署（目前只有 draft）。
- 尚未在 clean worktree 執行產品施工、PA 重編、真實產品 post acceptance、install/rollback/LKG drill。
- 尚未取得 release grant，未做真 child remote publication／GitHub Release。
- **尚未將 r15 candidate 升格為 canonical/主用 AMBP**；這只能在新 SESSION 完成施工與驗收、Owner 明確決定後進行。
- 本文件是研究交付結案與新 SESSION 起點，不是產品 release signing。
