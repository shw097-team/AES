# HANDOFF — AES v1.1.0 / AMBP r18（供全新 SESSION 接續）

## 目前狀態（已結案、可接續）
- **Release:** AES `1.1.0` / AMBP `2026.12.25-r18-fullstack-construction-closure` / `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`；tag `v1.1.0`；Owner grant 2026-12-25；main/publication readback 狀態見 `evidence/r18/remote/readback.json`。
- **Local canonical main folder:** `C:\Projects\Agent_Workspace\AES_Workspace\AES`（main worktree；同步狀態見 workspace `FINAL-REMOTE-READBACK-2026-12-25-r18.json`）。
- **Working branch:** `ambp-r17-impl-20261225`（與 main 的整合/推送狀態依最終發布紀錄與 readback 為準）。
- **Child repos (local only):** `C:\Projects\Agent_Workspace\AES_Workspace\workstreams\r17impl\AES-PA-ASES`（PA 0.6.0/0.5.0，head 690cf85）、`...\AES-CKRS`（0.8.0，head d67f214）。
- **Claim boundary:** 所有本地證據 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；不得宣稱 J5/host signature/外部認證。

## 意圖保真邊界（intent_fidelity）
- 所有 GoalCard/PlanRevision/ResearchRequest/handoff 必須維持 intent_fidelity 綁定；legacy 僅 UNVERIFIED_LEGACY。

## 入口與驗證
```powershell
Set-Location C:\Projects\Agent_Workspace\AES_Workspace\AES
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'; $env:PYTHONPATH="$PWD\src"
python -B -m aes version
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m pytest -q -p no:cacheprovider v1/tests tests
python -B scripts\release_gate_r16.py --root . --release-grant evidence\r18\release-grant.json --claim-release
python -B scripts\verify_release_readback.py --root . --readback evidence\r18\remote\readback.json
```

## 接續注意事項（按優先序）
1. **任何 subject 變更**（src/tests/AMBP/docs/profile/README/AGENTS）都會改變 subject digest；必須重跑 fresh independent FSAR review、full-scope ledger、anchor、audits、secret scan、DELIVERY-MANIFEST 與 remote readback，不得只改檔不重封。
2. 保持 r14/r16/r17 bytes 與 tree pins 不變；`AMBP/r14/FULL-SCOPE-ACCEPTANCE.json` 是 pinned 歷史 bytes，不要以現行 acceptance 覆寫（現行在 `evidence/r14/full-scope/acceptance-result.json`）。
3. `main` 目前無 branch protection/ruleset；仍禁止 force push、改寫歷史 tags/ZIP/sealed evidence；新變更新增 commit 並保持 fast-forward/merge 可追溯。
4. 憑證只可放子程序環境／記憶體，不可進 argv/log/repo/artifact；使用完畢刪除暫存 helper。
5. Windows sandbox 會為 AES root 添加 `CodexSandboxUsers` ACE，導致 strict-gate 測試 11+2 個環境性 `AES_VERIFY_GRANT_UNTRUSTED` 失敗與 CKRS junction `WinError 1314`；在乾淨使用者環境重跑確認，勿因此改鬆 trust policy。
6. 若需重建 release artifacts：先更新 `core/profiles/aes-joint.json`/`core/AES.lock.json`（可用 research sync 腳本）並執行 `python -B scripts\build_gpt_release.py`；同步 `core/release-pin.json`、`gpt-upgrade-2026-12-24-v110/SHA256SUMS.txt` 與 DELIVERY-MANIFEST。重建後 ZIP 內 TCB/plugin-dist raw+LF pins 由 `trust_anchors.zip_tcb_pins`/`zip_plugin_dist_pins` 重新導出。
7. 發布新版本流程：更新 release notes/README/AGENTS → 全套測試 → fresh independent review ACCEPT（綁新 subject digest）→ 用更新的 rebuild pipeline 重封 evidence/anchor → merge main → push main + branch → push annotated tag → GitHub release with assets（release ZIP、各 child ZIP、SHA256SUMS、manifest、review/audit/acceptance receipts）→ git ls-remote/fetch tree readback & `PUBLISHED_READBACK_MATCH`。
8. 尚待（可选、非阻斷）：`host_authenticity_verified` 外部宿主簽章/J5 認證（需另行 Owner 決策與外部環境）；無其他已知 PLANNED/CANDIDATE/runtime 缺口。

## 交接憑證
- 審查：`evidence/v1/review/review.json`、`fsar-raw.md`
- 封存：`evidence/v1/audits/final-gate.json`、`evidence/r14/full-scope/`、`evidence/r18/final-acceptance/summary.json`、`DELIVERY-MANIFEST.json`
- 發布：`core/release-pin.json`、`release/aes-1.1.0-plugin.zip`、`gpt-upgrade-2026-12-24-v110/`、`RELEASE-v1.1.0.md`
- 施工/結案：`C:\Projects\Agent_Workspace\AES_Workspace\research\aes-ambp-r17-full-implementation-2026-12-25\`、workspace `CHECKPOINT`/`PROMOTION-AUDIT`/`FINAL-REMOTE-READBACK`/`AMBP-R18-FINAL-SUMMARY`
