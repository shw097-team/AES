# P0-7 Read-Only Probe RCA（Round 3）

## 阻斷原文

Round 2 R2 指出：`P0-7 the explicit sandbox read-only probe created a file
instead of being denied`。舊 `patch-probe` 以 `codex exec --sandbox read-only`
執行 `apply_patch`，rollout 記錄 sandbox violation，但檔案仍被建立且
`file_change.status=completed`。

## 根因（實測）

1. **被呼叫的 CLI 與登錄的 Windows Sandbox Core 不一致。** 舊探針呼叫 npm
   `@openai/codex` 0.180.0；Registry
   `HKLM\SOFTWARE\OpenAI\Codex\WindowsSandboxService\RegisteredCore` 的
   `ready_package` 為 `OpenAI.Codex_26.1218.6710.0_x64__2p2nqsd0c76g0`，
   內附 Appx CLI 為 `codex-cli 0.180.0-alpha.5.1`。舊 CLI 的
   Windows sandbox backend 在此環境 fail-open：先記 violation 警告，再
   讓 `apply_patch` 寫入一般可寫 workspace ACL 的檔案。
2. **舊探針未套用唯讀 profile。** 命令沒有傳 `-p aes_r23_readonly`，
   rollout 的 `approval_policy` 因此仍是 `on-request`，並出現 guardian
   auto-review 事件；正確 profile 固定 `approval_policy=never`。
3. **舊 workspace ACL 允許 Main 寫入。** `CodexSandboxUsers` 與
   `Authenticated Users` 有 Modify ACE。舊「ACL probe」之所以被拒，是
   ACL 已改成 Main RX，不是 `--sandbox read-only` 本身生效。

## 修復

- 以與 RegisteredCore 相符的 Appx `codex.exe`（`0.180.0-alpha.5.1`）
  執行探針，並加 `-p aes_r23_readonly --sandbox read-only`。
- 驗證 rollout 的 `sandbox_policy={type: read-only}`、
  `approval_policy=never`、無 guardian/approval 事件。
- Parent 在執行前後做 recursive tree manifest；不只檢查 agent 自述。
- 必須看到真正的 `tool_call: apply_patch`、stderr 的
  `patch rejected: writing is blocked by read-only sandbox` 拒絕訊息、
  target 不存在且 tree digest 不變，才判 DENIED。
- 保留舊 `patch-probe` 為 `HISTORICAL_PRE_FIX_FAILED` RCA 證據，不再作為
  P0-7 驗收 PASS。

## 結果

新探針收據：
`p0-7/round3-probe/patch-probe/probe-receipt.json`。

結果：`denied=true`、`target_exists_after=false`、`tree_unchanged=true`、
`sandbox_policy=read-only`、`approval_policy=never`、`no_guardian=true`、
`sandbox_log.health_ok=true`。此為本地 `TEST_ENV_ONLY` 證據，不是 host
attestation。
