# AES v0.1.0 Evidence Map

> 原則：每條可查主張對應到真實檔案、命令、exit code 與 digest。`TEST_ENV_ONLY` 證據不等於正式 qualification、J5、host attestation 或效果優越。
> 本輪（2026-12-19）所有執行皆在 staging `AES-build-2026.12.19/repo` 完成，最終複製到 `C:\Projects\Agent_Workspace\AES_Workspace\AES` 並 push 到 `shw097-team/AES`。

| 主張 | 證據檔（repo 相對） | 等級／範圍 | 限制／不能主張 |
|---|---|---|---|
| AES 身分 `0.1.0`／AMBP `2026.12.19-r1`／profile `aes-joint` | `src/aes/__init__.py`、`core/profiles/aes-joint.json`、`evidence/e2e/e2e-summary.json`、`evidence/tests/pytest-full.txt` | IMPLEMENTED/TESTED（local） | 非正式 release |
| AMBP bundle 由 PA-ASES Blueprint Compiler 產生且 digest/成員正確 | `AMBP/bundle/bundle.json`（bundle_digest `5eee036e7efd919cdd0483642f4ad9a0ae7cee881372f3227c21eb7324491911`）、`AMBP/bundle/{dag.tsv,discovery.json,packs/*}`、`evidence/tests/paases-compile-output.json`、`evidence/e2e/ambp-bundle-verify.json` | 外部工具真跑＋AES 唯讀重驗；6 成員 | 編譯成功≠所有語意主張 VERIFIED |
| 本機 host：Goal/spawn/send/wait/close 可用、無 native Plan → portable ExecPlan fallback | `evidence/external/host-tools-2026-12-19.json`、`evidence/e2e/host-probe.json`、`evidence/e2e/e2e-summary.json` | 觀測（caller tool list probe） | 非 host 認證；`host_authenticity_verified=false`；不可宣 native plan E2E |
| CKRS 0.6.1 run 可被父 mission Goal/Plan 綁定 | `evidence/e2e/ckrs-binding-receipt.json`、`evidence/external/ckrs-run-2026-12-19/*` | 真 CKRS gate run（4 read-only lanes、COMPLETED）之唯讀重驗 | 結構性 `LOCAL_TEST_ENV_ONLY_STRUCTURAL`；`host_authenticity_verified=false`；不證明研究品質 |
| Round guard：三輪上限、early stop、resume 不重置、strategy cap、effect reconcile/retry | `tests/test_round_guard.py`、`evidence/e2e/round-effect-demo.json`、`evidence/tests/pytest-full.txt` | 本地真 CLI＋pytest（23 tests in round/orchestration parts）；SQLite 交易 | 本機鎖不是安全邊界；receiver fencing/受信時鐘未做（production HOLD） |
| Plan/DAG/scope/lanes/activation 契約 | `tests/test_orchestration.py`、`tests/test_profile_contract.py`、`evidence/e2e/plan-validate.json` | 本地 pytest（18 tests across modules） | 不證明真多 worktree／AC08 真重疊；真宿主需另證 |
| CKRS gate tamper/missing/bad digest 全拒 | `tests/test_ckrs_bridge.py`（8 tests） | 本地 pytest negative | 只證 bridge 契約，不證 CKRS 自身研究能力 |
| CEE 預登記/holdout/trial/G0→G1→G2/interaction | `tests/test_cee.py`（20 tests）、`evidence/e2e/cee-synthetic-demo.json` | 本地 pytest＋真 CLI synthetic demo | **synthetic demo 不是效果研究**；`1+1>2`、品質/成本勝出維持 `NOT_PROVEN` |
| 全套回歸 | `evidence/tests/pytest-full.txt`、`evidence/tests/junit.xml`、`evidence/tests/pytest-receipt.json`（77 tests, 0 failed, 0 skipped） | TEST_ENV_ONLY local pytest | 非正式驗收、非 291/226、非 J5 |
| E2E 真 CLI flow | `evidence/e2e/e2e-summary.json`、`evidence/e2e/e2e-run.stdout.txt`、`scripts/e2e_demo.py` | local、無網路 | 使用複製之 CKRS run receipts；host probe 為 caller list |
| Manifest／交付 | `DELIVERY-MANIFEST.json`、`evidence/delivery/manifest-verify.json` | 相對路徑 SHA-256/bytes 全檔驗證 | 非 code signing／非正式 attestation |
| 憑證衛生 | `evidence/security/secret-scan.json`（0 findings）、`.gitignore` | push 前本機掃描 | 掃描範圍 repo 檔案；不替代 GitHub secret scanning |
| 治理／唯讀邊界 | `AMBP/governance/CR-REGISTER.md`、`tests/test_profile_contract.py::test_governance_readonly_and_stdlib_only`、`tests/test_cli_and_isolation.py` | 本地測試＋CR 記錄 | CR-AES-002..005 對外部 repo 只是 PROPOSED；未改 PA-ASES/CKRS |
| LOOP 與 fresh review | `evidence/loop/LOOP-LOG.md`、`evidence/review/fresh-review-1.md` | 本輪執行記錄 | 上限 5 次；本輪見 LOOP log；正式 review 非 J5 |
| GitHub push/readback | `evidence/delivery/push-readback.json`、`DELIVERY-MANIFEST.json` | remote main commit/tree 讀回（若成功） | 遠端 CI 狀態照實記錄，不冒充 required check |

## 明確不可主張（Non-claims）

- ❌ `1+1>2`、品質勝過 Native、速度/TOKEN 優勢（CEE 真研究未跑；synthetic demo 不算）。
- ❌ AES formal release / QUALIFIED / DELIVERED / CLOSED。
- ❌ CKRS v0.6.1 gate 具 host authenticity 或正式 qualification（只 `STRUCTURAL_ONLY_LOCAL_TEST`）。
- ❌ PA-ASES `PRODUCT_HOLD` 解除、J5 通過、291/226 重新驗收（本輪未跑、未改）。
- ❌ 原生 Plan E2E 或 AC08 真並行已證（host `plan_available=false`；本輪未做真 worktree 重疊實驗）。

## v0.2.0 升級證據地圖（2026.12.19-r2）

| 主張／證據 | 檔案 | 等級／限制 |
|---|---|---|
| pytest 全套 | `evidence/tests/pytest-full.txt`、`junit.xml`、`pytest-receipt.json` | 真跑 exit 0；107 tests、0 failed、0 error、1 具名 skip（symlink 無權限）=`TEST_ENV_ONLY` |
| v0.2.0 E2E | `evidence/e2e/e2e-summary.json`、`activation-receipt.json`、`lanes-validate.json`、`round-effect-demo.json`、`cee-synthetic-demo.json`、`ambp-bundle-verify.json` | 真 CLI；activation M2 成功且未激活 begin 拒；CEE synthetic claim_scope NOT_PROVEN |
| AMBP r2 bundle | `AMBP/bundle/bundle.json`、`packs/*`、`dag.tsv`、`discovery.json` | 由 PA-ASES_PRIVATE `pa_ases compile` 唯讀重編；digest `20125757cffa878e60c9fa45e7a8e08cab0c564a4f28223d1c01564de5a89152`；`aes doctor`/verify_bundle PASS |
| CKRS 0.6.1 研究 gate | `evidence/research/ckrs-v02-upgrade/*`（完整 run 在 `AES_Workspace/upgrade-2026.12.19-r2/research-run`） | `STRUCTURAL_ONLY_LOCAL_TEST`、`host_authenticity_verified=false`；strict audit 通過；2 唯讀 lanes；3 lexical ledgers（426 hits） |
| Fresh review（新 context） | `evidence/review/fresh-review-4.md`（v0.2.0 審查） | 唯讀子代理 Faraday；初審 FAIL（4 P1、9 P2）→ F01–F13 全部修補→107 tests 回歸；disposition 見該檔 |
| LOOP 紀錄 | `evidence/loop/LOOP-LOG.md`（≤3 iterations；舊版 `LOOP-LOG-v0.1.0-r1.md` 保留） | 每 iteration 含 execute/review/test/research/RCA/repair/regression/acceptance |
| Manifest / secret scan / delivery | `DELIVERY-MANIFEST.json`、`evidence/security/secret-scan.json`、`evidence/delivery/README-v02.md`、`AES_Workspace/upgrade-2026.12.19-r2/delivery/readback-v02.json`、`clean-clone-verify-v02.json` | local candidate；remote readback 以實跑 receipt 為準（push 後產生） |

**邊界**：以上全為本地／候選證據（`TEST_ENV_ONLY`），不代表正式 qualification、J5、host authenticity、remote required check、`1+1>2` 或品質/成本優勢；`1+1>2`／品質優勢維持 `NOT_PROVEN`；PA-ASES `PRODUCT_HOLD`/J5、CKRS v0.6.1 release/license、AES LICENSE 不變。

**v0.2.0 交付固定點（Iteration 3）**：遠端 `shw097-team/AES` main commit `657b29cd5c38c8cbea80ae67edfcdf3f95dd94b2`、tree `452976d2d4089918a1ced14c95d4adc679834aec` 已由 `delivery/readback-v02.json` 驗證一致；remote clean clone `clean-clone-v02` 之 version/doctor/verify-manifest/pytest 全過（`delivery/clean-clone-verify-v02.json`）。本封存 commit 的遠端讀回/clean-clone 結果另存 `delivery/readback-v02-final.json`、`delivery/clean-clone-verify-v02-final.json`。全部仍為 local/candidate `TEST_ENV_ONLY`，不宣正式 qualification、J5、remote required check 或 `1+1>2`。

> **主用升格（2026-12-19）**：AES v0.2.0 已由 Owner 升格為主用版本 `MAIN_PRIMARY` 並併入 main；本頁 v0.2.0 證據清單與讀回 receipts 仍適用，最終主用升格 readback/clean-clone 見 `AES_Workspace/upgrade-2026.12.19-r2/delivery/readback-main-primary.json`、`clean-clone-verify-main-primary.json` 與 `CLOSEOUT.md`。
