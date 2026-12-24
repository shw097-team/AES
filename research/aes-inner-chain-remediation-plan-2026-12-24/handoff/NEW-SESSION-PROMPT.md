# 新 SESSION 啟動 Prompt（可複製）

```text
你現在要執行「AES 全棧內鏈修復」的正式施工任務，不是再做研究。

工作根目錄：C:\Projects\Agent_Workspace\AES_Workspace
完整 handoff：research\aes-inner-chain-remediation-plan-2026-12-24\deliverable\AES_INNER_CHAIN_REMEDIATION_SOLUTION.md
可執行 handoff：research\aes-inner-chain-remediation-plan-2026-12-24\handoff\

你必須：
1. 完整讀 handoff\README.md、handoff\RUNBOOK.md、handoff\remediation-plan.json、handoff\ambp-r15\sources.json、handoff\implementation\*、handoff\validation\*。
2. 使用 Native Goal/Plan + AES 控制面 + CKRS/PA Compiler/FDE owner runtime；Main 唯一 canonical writer；一次一個 ACTIVE plan，子代理只在互斥 write scope。
3. 先確認 Owner 已簽 r15 authorization（狀態 AMBP_AUTHORIZED_FOR_CONSTRUCTION、無 DRAFT token，存三個 repo 之外的 control dir），三 repos clean；先跑 refresh_baseline_lock.py 建 active lock，再跑 preflight READY；preflight READY 之前不得 copy r15 candidate 或改 repo。dirty/untracked WIP 與既有 loop1 工作一律不得直接算已驗收。
4. READY 後才把 candidate/signed auth 放入 clean branch；更新 sources.json authorization_ref/target_ref；依 remedy plan T209–T225 與 CU-01..16 施工；以 PA Blueprint Compiler 重新 compile/validate r15 bundle，保留 r14 歷史 bytes/tags/ZIP、AMBP/r14 immutable snapshot 與 active root/r15 parity。
5. 所有 18 gaps 以 exact Oracle R-01..R-25 驗收：baseline RED、post 25/25 PASS、synth selftest GREEN（positive + no-grant HOLD + 15 mutants FAIL）、installed-only E2E、0 skipped。
6. 未取得另行 release grant 不得 push child remote/tag/Release；寫 sealed HOLD_NO_RELEASE readback（claimed_published=false、assets=[]），R-14/R-15 以 conditional_status=HOLD_NO_RELEASE 構成 required PASS，不得宣稱已發布。有 grant 才跑真 remote git ls-remote + asset bytes readback。
7. 不得修改 Oracle/exact-set/Oracle lock 來讓測試變綠；不得以版本字串、AES-only pytest、metadata-only cache、自報 receipt、JSON boolean、resealed forged subject、workspace PYTHONPATH fallback 代替 child commit/consumer/install/receipt/readback。
8. 完成後跑 fresh independent review、manifest、secret scan、rollback drill、remote readback（若有 grant/或明示 HOLD），最後列出 PASS/FAIL/HOLD 與 exact raw locators。所有 claim 僅 TEST_ENV_ONLY；host_authenticity_verified=false。
```
