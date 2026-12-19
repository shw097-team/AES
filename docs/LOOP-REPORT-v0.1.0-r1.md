# AES Full-Stack LOOP Report（v0.1.0 / AMBP 2026.12.19-r1）

## 1. 執行摘要

- **交付**：AES `0.1.0` first usable candidate（非 formal release）；完整 AMBP `2026.12.19-r1`（GOAL、四藍圖、PA-ASES Blueprint Compiler 編譯 bundle、OpenSpec 單一 active change `build-aes`、acceptance 18 cases、CR register、Owner 授權記錄）；可執行 `python -m aes` CLI＋core profile/schema/policies；77 tests；E2E 真 CLI receipts；Reuse-first 決策表。
- **LOOP**：上限 5 次；本輪 documented iterations 1–4（見 `evidence/loop/LOOP-LOG.md`）：
  1. 首次建構 → pytest 64 collected / 2 failed → fixture 修正 → 64 passed；E2E 初次成功。
  2. 文件—實作交叉比對 → 修 REQ 編號/AC/測試 node/錯誤碼、補 `validate_activation`＋新測試、Reuse-first 原則、重建 bundle → 72 passed / 1 failed（缺 LOOP log）。
  3. Fresh Review #1 判 FAIL，修 F3–F7 真缺陷（effect mission-scope、attempt 必填、lane read_only、CKRS receipt_ref hash、CEE 合約 wording）＋F1/F2 終態封存流程 → 77 passed、E2E ok、doctor ok、secret scan 0。
  4. 最終封存：Fresh Review #2、manifest、push/readback、狀態更新（見下節與 `evidence/review/`、`evidence/delivery/`）。
- **重要非宣稱（NOT CLAIMED）**：
  - `1+1>2`、品質/成本/速度勝過原生：**`NOT_PROVEN`**（CEE 僅 synthetic demo 驗證工具，非真實研究）。
  - Native Plan E2E：**`NOT_PROVEN`**；本機 host `plan_available=false`，使用 portable ExecPlan fallback 並標 `LIMITED`。
  - CKRS gate：結構性 `TEST_ENV_ONLY`、`host_authenticity_verified=false`。
  - PA-ASES `PRODUCT_HOLD`/J5 pending；CKRS v0.6.1 release 不變；AES LICENSE 待 Owner（LICENSE-PENDING）。

## 2. 什麼被建成了（First usable AES）

| 層 | 交付 | 驗證 |
|---|---|---|
| 規範/藍圖 | `AMBP/GOAL.md`、`AMBP/MASTER-BLUEPRINT.md`、`AMBP/OWNER-AUTHORIZATION-2026-12-19.md`、`AMBP/blueprint/01..04`、`AMBP/openspec/changes/build-aes/*`、`AMBP/governance/CR-REGISTER.md`、`AMBP/acceptance/cases.tsv`（AC-AES-01..18） | 交叉比對 source 藍圖/前輪研究；REQ-AES-001..012 三向追溯 |
| 可機讀 AMBP | `AMBP/sources.json` → PA-ASES Blueprint Compiler → `AMBP/bundle/{bundle.json,dag.tsv,discovery.json,packs/*}`（6 成員、bundle_digest `5eee036e…`） | `aes.paases_bridge.verify_bundle`、`doctor`、tamper/unexpected-member 負測 |
| 契約資料 | `core/profiles/aes-joint.json`（M0–M4、3 輪、early stop、resume 不重置、策略 2、lanes 3/2/4、portable fallback、claim NOT_PROVEN）、`core/contracts/*.json`、`core/policies/*.md` | `test_profile_contract.py`＋profile load tests |
| 可執行核心 | `src/aes`: `orchestration`（probe/GoalCard/ExecPlan/DAG/LaneMatrix/activation）、`round_guard`（SQLite 三輪/策略/effect）、`ckrs_bridge`、`paases_bridge`、`cee`、`evidence`、`cli`（stdlib only，0 第三方 runtime 依賴） | 77 tests（見 `evidence/tests/`） |
| CLI 介面 | `python -m aes`: `version`, `doctor`, `profile show`, `host-probe`, `plan validate`, `round init/begin/finish/status`, `strategy record`, `effect begin/complete/unknown/reconcile/status`, `bind-ckrs`, `cee preregister/status/seal-holdout/open-holdout/record-trial/evaluate`, `manifest-build`, `verify-manifest` | `test_cli_and_isolation.py`＋`evidence/e2e/` |
| E2E 證據 | host probe（portable fallback）、plan validate、round/effect demo（round3 EXHAUSTED/fourth begin TERMINAL_STATE）、CKRS binding（對 2026-12-19 COMPLETED run、結構性）、CEE synthetic demo、bundle verify | `evidence/e2e/e2e-summary.json` `ok=true` |
| 研究/重用證據 | 前輪研究報告副本 `docs/prior-research/`、`docs/REUSE-DECISIONS.md`、`docs/EVIDENCE-MAP.md`、`docs/LOOP-REPORT.md` | 各主張對應證據與限制 |
| 審查 | `evidence/review/fresh-review-1.md`（FAIL，7 findings）→ 修補 → fresh review 2（見本檔 §5） | 保留失敗 raw，不塗改 |

## 3. 重用（Reuse-first；Owner 追加原則）

最大化使用既有工具鏈／runtime，只保留最小自建 glue。詳表見 `docs/REUSE-DECISIONS.md`：
- **重用**：PA-ASES Blueprint Compiler（AMBP bundle，真 CLI）、PA-ASES FDE 三 Skills/政策概念、CKRS 0.6.1 三入口＋Native Orchestration Gate（真 run 之唯讀 receipts）、Codex 原生 Goal/multi-agent/worktree、Python stdlib（SQLite/argparse/json/hashlib）、pytest、Git/GitHub 與 pinned actions、前輪研究/證據。
- **最小自建**：`round_guard.py`、`orchestration.py`、`ckrs_bridge.py`、`paases_bridge.py`、`cee.py`、`evidence.py`、`cli.py`、profile/schema/policies、AMBP 文件、tests/scripts。
- **不採用**：第 4 plugin/runtime、第 2 scheduler/Goal/Plan/ledger、自造研究引擎/編譯器/manifest 服務、LangGraph/Temporal/Redis、第三方 runtime 依賴。

## 4. 驗證結果（最終封存）

| 檢查 | 命令 | 結果 | 證據 |
|---|---|---|---|
| pytest | `$env:PYTHONPATH="src"; python -B -m pytest -q -p no:cacheprovider --junitxml=evidence/tests/junit.xml` | **77 passed / 0 failed / 0 errors / 0 skipped** | `evidence/tests/{pytest-full.txt,junit.xml,pytest-receipt.json}` |
| E2E | `python scripts/e2e_demo.py` | `ok=true`；host `plan_available=false/portable`；round3 `EXHAUSTED`；CKRS `COMPLETED/ref_verified`；CEE `synthetic=true`；bundle 6 members | `evidence/e2e/` |
| AMBP compiler | `PYTHONPATH=<PA-ASES read-only worktree>/src python -m pa_ases compile --sources AMBP/sources.json --out AMBP/bundle` | exit 0；bundle_digest `5eee036e…` | `evidence/tests/paases-compile-output.json`、`evidence/e2e/ambp-bundle-verify.json` |
| doctor | `python -m aes doctor` | exit 0；profile OK、bundle OK、version OK | `evidence/e2e/doctor.json` |
| secret scan | `python scripts/secret_scan.py` | 0 findings | `evidence/security/secret-scan.json` |
| manifest | `python -m aes manifest-build --run-dir . --out DELIVERY-MANIFEST.json`；`verify-manifest` | 見 `evidence/delivery/manifest-verify.json` | `DELIVERY-MANIFEST.json` |
| GitHub push/readback | `git ls-remote origin refs/heads/main`；GitHub API commit/tree 讀回 | 見 `evidence/delivery/push-readback.json` | `evidence/delivery/push-readback.json` |

## 5. Fresh Review 與修補

- **Review #1**（`evidence/review/fresh-review-1.md`）：verdict **FAIL**；F1 P0（狀態/勾選早於 artifacts）、F2 P1（stale 64-test receipt）、F3–F6 P1 真缺陷、F7 P2 契約 wording。全部 triage，不辯解。
- **已修**：F3 effect mission scope；F4 complete 必填 attempt_id；F5 CKRS full lanes read_only；F6 CKRS bridge receipt_ref 檔存在＋SHA、brief_sha 嚴格；F7 spec 改 percentile paired bootstrap＋deterministic 測試；F1/F2 以最終 77-test 重跑、LOOP-REPORT、review #2、manifest、push readback 封存。
- **Review #2**（`evidence/review/fresh-review-2.md`）：**FAIL**（唯一 P1 N1：push commit `8684c3f` ≠ reviewed tree；F3–F7 已全 closed、local 77 passed/doctor ok）。N1 以 commit B `76b0d91`、commit C `8463f09` 修補：`.gitattributes * -text` 鎖 byte-exact checkout；在 Windows autocrlf=true 的遠端 clean clone C 驗證 manifest 95/95、doctor ok、pytest 77 passed；證據 `evidence/delivery/{readback-C,clean-clone-verify-C}.json`。
- **Review #3**（`evidence/review/fresh-review-3.md`）：對 commit C + 最終工作樹（含 review3 前身）fresh-context 審計 → **PASS_WITH_FINDINGS（無新 P0/P1）**；F3–F7 仍 closed；確認 manifest 97/97、AC-AES-18 PASS_TESTED、T11/T12 `[x]`、LOOP 恰 5 iterations、secret scan 0、無 forbidden imports；殘餘僅 P2（commit D/E 封存 readback-D 等交付固定點）。

## 6. 限制與待續（不誇大）

1. `1+1>2`、勝過現版/原生效能/成本：**NOT_PROVEN**；本輪只有 CEE 合成 demo（已標 synthetic）與契約/演算法測試，沒有任何真實效果研究。下一步須依 `REQ-AES-009`／`AMBP/blueprint/04` 做 Owner 核准的 pre-registered matched study（N/P/C/J + ablations；G0→G1→G2）。
2. Native Plan E2E：本機 host 無 Plan 工具（`plan_available=false`）→ 只以 portable ExecPlan fallback 提供 `LIMITED` 能力；不得宣 native plan E2E。
3. AC08／真 worktree 重疊並行：本輪未做真雙 worktree 重疊 run 證據；CKRS read-only lanes 與 PA-ASES worktree/AC08 證據必須分開；下一步在 live host 做 T03/A08 真證。
4. CKRS v0.6.1 gate：所有成功均 `STRUCTURAL_ONLY_LOCAL_TEST`（`--local-test-env-only`），`host_authenticity_verified=false`；正式 host attestation/rollout 交叉驗證未取得。
5. 外部 CI：`.github/workflows/validate.yml` 為 candidate，無 required check；remote actions 結果以 push 後實情為準（見 `evidence/delivery/push-readback.json`）。
6. PA-ASES `PRODUCT_HOLD`、J5 pending、CKRS license PENDING、AES LICENSE-PENDING 均保留；AES v0.1.0 不是正式 release。
7. 真 unsender/receiver fencing、受信時鐘、跨機並行 SQLite/fencing 未實作（production unattended HOLD）；目前 SQLite 只保證單機交易。
8. CR-AES-002..005 對外部 repo（CKRS/PA-ASES）的部分只是 PROPOSED；原 CKRS/PA-ASES Workspace 全程唯讀未改。

- **Final remote freeze（commit D/E）**：commit D `882705c50c29a29a1eb358199a690c383ce763d5`（tree `ada209e95a474f6707239f9962a1246e8496374b`）已 push 並由 GitHub API/ls-remote 讀回一致；Windows autocrlf=true 的遠端 clean clone D 驗證：manifest **98/98**、doctor ok、pytest **77 passed**（vidence/delivery/{readback-D,clean-clone-verify-D}.json）。commit E 收錄 D 的 readback/clean-clone 證據並重建 manifest；最終遠端 HEAD readback 記於 `AES_Workspace/FINAL-REMOTE-READBACK.json`。
