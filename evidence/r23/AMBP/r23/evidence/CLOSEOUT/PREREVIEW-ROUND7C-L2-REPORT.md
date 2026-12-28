# L2 fresh-context 唯讀對抗預審原始回報（7C）

- 子代理：Maxwell（fresh context、唯讀；不是 formal review verdict，不宣稱 ACCEPT）。
- 候選 subject：`e087072ecafb4285c9ac5a385cbf395512979b7dff0a9a2f72d95a938ce0caf4`（1020 files）。
- 分類依 Owner 2026-12-28 收斂定案：`FAKE_COMPLETION_LEVEL` 才修復續跑；
  `PROOF_STRICTNESS_RESIDUAL` / `INFO` 列入殘餘 UNVERIFIED 後直接收斂。

## 驗證結果（摘要）

- 以 `AES\bootstrap\gate_identity.py` 獨立重算 subject/file_count 與 freeze、subject pin、
  pre-review self-check SHA-256 一致；sealed history pins 全部吻合。
- `R23-SELF-CHECK-PRE-REVIEW.json` 與 `R23-SELF-CHECK.json` 位元相同，為
  `ok=false / status=FAIL / structural_ok=true / independent_review_required=true /
  review_gate=null / INDEPENDENT_REVIEW_MISSING`；非假 PASS。預設 `aes r23 validate`
  exit 1（正確 pending 狀態）。
- 兩次全量收據與 evidence 內收據相同，844 outcomes（839 PASSED / 5 SKIPPED）；
  198 test_files hash、raw log hash、runner script SHA 與 stability digests 全部吻合。
- ProgramData gate 檔、trust-store、protected ACL、empty reviewed ledger、attempted ledger
  均核對；本輪尚無正式 review archive。

## Findings（FAKE_COMPLETION_LEVEL = 0）

| ID | AC | Severity | Root family | 摘要 | Classification |
|---|---|---|---|---|---|
| F-01 | P0-8 / closure evidence binding | Medium | EVIDENCE_BINDING | `validate_r23` 不讀 `R23-FREEZE.json`/pre-review self-check，protected loader 未比對 freeze digest；post-review collector 的 freeze pin 檢查在檔案缺失時跳過。仍不能偽造 protected ACCEPT | PROOF_STRICTNESS_RESIDUAL |
| F-02 | P0-8 / subject-vs-reviewed-bytes | Medium | REVIEW_TOCTOU | reviewer 啟動前算 subject，審後未重算；Main 理論上可並發替換檔案 | PROOF_STRICTNESS_RESIDUAL |
| F-03 | P0-1 / execution receipt provenance | Medium | RECEIPT_ATTESTATION | 本地 pytest 收據/log 位於 Main 可寫 evidence，只有自封 digest，無獨立 principal 簽章 | PROOF_STRICTNESS_RESIDUAL |
| F-04 | P0-1 / uncovered execution surface | Low | SUBJECT_EXCLUSION | subject 排除 `__pycache__`/`.pyc`，而 `python -B` 不禁止載入既有 pyc；目前樹內 pyc=0 | PROOF_STRICTNESS_RESIDUAL |
| F-05 | P0-8 / CLI & test escape surfaces | Info | CLI_SURFACE | `--structural-only` / `review-verify --allow-unprotected-test-store` 有非 closure 的 ok 路徑；預設 closure gate 仍 fail-closed | INFO |
| F-06 | P0-7 / P0-8 / write-probe evidence | Low | PROBE_EVIDENCE | read-only 寫入探針以子程序 exit+marker 推得，非 OS audit/exec 事件級證明 | PROOF_STRICTNESS_RESIDUAL |

## 非阻斷註記與殘餘

- PR8-B1/B3/B4/B5 修復在實際檔案成立；PR8-B2 的 candidate subject/runner/log 結構對帳成立，
  但本機收據 attestation 仍為 `TEST_ENV_ONLY` 殘餘。
- 子代理 sandbox 身分無法讀取受保護 rollout run / signer / reviewer 私鑰區；依賴 admin receipts
  與 P0-8 evidence，未由本輪獨立重驗。
- clean-machine first install、reviewer 移除、host attestation 等殘餘 UNVERIFIED 維持到期
  `2027-01-15`；`host_authenticity_verified=false`。
