# AES — Agentic Engineering Stack（v1.1.2 / AMBP r20 / CKRS 0.9.0 + r23 P0 修補）

**白話狀態：** 這是私人自用成品修補版（`private_deliverable_accepted` 由本次
goal run 驗收判定；`public_release=false`），持守 `TEST_ENV_ONLY`、
`host_authenticity_verified=false`、`formal_qualification=false`。目前只跑本地
測試與封存；不是正式上線或商業發布。啟動一句話：`aes run --goal "<目標>" --oracle <oracle.json> --protected-root <受保護目錄>`。
術語請看 [GLOSSARY.md](GLOSSARY.md)。

**r23 additive revision:** `2026.12.27-r23-p0-rca-closure` carries product
`1.1.2` / AMBP `2026.12.26-r20-ckrs-0.9.0-fullstack-promotion`; historical
r14–r22 evidence, tags and ZIPs are read-only. See `core/r23-revision.json`.

**Current release:** AES `1.1.2` · build `r20-20261226` · AMBP
`2026.12.26-r20-ckrs-0.9.0-fullstack-promotion` · profile `aes-joint` · tag
`v1.1.2`

**Release status:** `RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY`

**Inner chain:** CKRS `0.9.0` (GPT/ChatGPT upgrade release) · PA-ASES
Blueprint Compiler `0.6.1` · PA-ASES FDE Stack `0.5.1`

**Claims:** `TEST_ENV_ONLY` · `host_authenticity_verified=false` · CEE
`DESCRIPTIVE_ONLY` · no J5, host-signature or formal-qualification claim.

## What this release delivers

- **CKRS 0.9.0 GPT/ChatGPT package:** deterministic 58-file
  `ckrs-0.9.0-skills-plugin.zip` (281,104 bytes; SHA-256
  `72b71c89099efd509ce9dae0b5df08479fba44d8a6d09b00c1661059a1a77692`),
  normalized `displayName=CKRS`, runtime/manifest `0.9.0` identity, and
  release status `RELEASED_CKRS_0_9_0_MAIN_LOCAL_TEST_ENV_ONLY`. Canonical
  CKRS commit/tag `main`/`v0.9.0` is published from `AES-CKRS`; its ZIP and
  receipts are also carried in this AES upgrade bundle and GitHub release.
- **AES 1.1.2 / AMBP r20 additive baseline:** carries forward the complete
  `159 REQ / 238 DAG / 315 AC` universe as `PASS_TESTED`, binds a fresh
  Owner intent ledger (`O-R20-01`) and adds release-promotion evidence without
  rewriting `AMBP/r14`, `r16`, `r17`, `r18` or `r19`.
- **Round-aware full-stack control plane:** `full_scope.py`,
  `trust_anchors.py`, `intent_audit_v1.py`, `loop_audit.py` and
  `release_gate_r16.py` now resolve the current r20 scope, ledger, anchor,
  acceptance evidence and installed E2E instead of silently reading stale r19
  receipts. `r20-anchor.json` is a new external anchor; r14/r19 anchors remain
  intact.
- **CKRS 0.9.0 binding:** `core/AES.lock.json`, `core/profiles/aes-joint.json`,
  `child_runtime.py`, `orchestration.py`, bridges and tests pin CKRS `0.9.0`
  tree `7ed12f868107d82673d44a333c0cb4d9a499a3e1efd0271f8bdeaf365e2236aa`
  and manifest
  `c49a420bf1dea7be51af47d6e385ce03a9bd01b07db15de37ed672904573b858`.
- **Release integrity:** deterministic AES ZIP, `gpt-upgrade-2026-12-26-v112/`
  bundle (AES 1.1.2 + CKRS 0.9.0 + PA 0.6.1/0.5.1), fresh r20 full-scope
  ledger/independent FSAR/anchor, secret scan, release gate, remote readback
  and delivery manifest.
- **Documentation and hygiene:** AES/CKRS `README.md` and `AGENTS.md` rebuilt
  for current truth; stale CI pins and current-contract tests updated; local
  promotion and cleanup manifests recorded outside the immutable evidence.

## Verify from the canonical repo

**Runtime:** do not assume `python` is on `PATH`. This local P0 run declares its
single Python runtime in `core/runtime-requirements.json` (Python 3.12.16,
pytest 9.1.1, jsonschema 4.26.0; `cryptography` 51.0.1 is provided by the
runtime). Set `AES_PYTHON` to that executable (or call it directly) for the
commands below; CI uses `requirements-aes-ci.lock`.

```powershell
Set-Location C:\Projects\Agent_Workspace\AES_Workspace\AES
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'; $env:PYTHONPATH="$PWD\src"
$py = (Get-Content core/runtime-requirements.json -Raw | ConvertFrom-Json).single_runtime.python_executable
& $py -B -m aes version
& $py -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
& $py -B -m pytest -q -p no:cacheprovider v1/tests tests
& $py -B AMBP\r20\validation\validate_r20.py --root .
& $py -B AMBP\r19\validation\validate_r19.py --root .   # historical r19, unchanged
& $py -B scripts\full_scope_gate.py run --root . --fs-dir AMBP\r20\full_scope --evidence-dir evidence\r20\full-scope --plan-revision 20
& $py -B scripts\release_gate_r16.py --root . --release-grant evidence\r20\release-grant.json --claim-release
& $py -B scripts\verify_release_readback.py --root . --readback evidence\r20\remote\readback.json
```

The r20 validator checks the 159/238/315 carried universe, r14-r19 immutable
pins, intent ledger/bundle, scope/oracle, CKRS 0.9.0 archive/tree pin and
absence of unresolved placeholders. The dedicated r20 negative harness
rejects 34 tamper mutations.

## Evidence and historical preservation

- Current baseline and receipts: `AMBP/r20/`, `evidence/r20/`,
  `release/aes-1.1.2-plugin.zip`, `core/release-pin.json`,
  `DELIVERY-MANIFEST.json`.
- Inner-chain package: `gpt-upgrade-2026-12-26-v112/` (AES, CKRS, PA ZIPs,
  `SHA256SUMS.txt`, README).
- **Immutable history:** `AMBP/r14`, `r16`, `r17`, `r18`, `r19`; historical
  `evidence/r14..r19`; prior release ZIPs/tags/notes; `core/ledger-pin.json`
  remain untouched. Local evidence is `TEST_ENV_ONLY`; the host cache is
  verified against exact release bytes rather than trusted by path alone.
- **Rollback / prior release:** `v1.1.1` (AES 1.1.1 / CKRS 0.8.1 / PA
  0.6.1/0.5.1) remains preserved as rollback LKG.
- **Historical baseline:** AES `1.0.0` / AMBP `2026.12.23-r14` / CKRS `0.7.0`
  / PA Compiler `0.5.0` / FDE `0.4.0` remains the sealed historical baseline.
- No second scheduler, daemon, writable goal/plan or fourth runtime was added.

## AMBP r22 construction closure (additive)

- **Status:** `AMBP_R22_R21_CONSTRUCTION_CLOSURE_LOCAL_TEST_ENV_ONLY`
- **Closure evidence:** `evidence/r22/AMBP/r22/` (43/43 admitted r21 WPs implemented;
  126/126 new r21 ACs PASS; carried universe remains 183 REQ / 288 DAG / 441 AC).
- **Runtime modules:** additive `src/aes/r21/` control-plane package, policy pin
  `core/OWNER_POLICY.lock.json`, PA-ASES `policy_gate.py`, and thin seam wiring in
  `effects_v2.begin_effect`, `control_ledger`, `full_scope` and `loop_audit`.
- **Enforcement defaults:** effect policy/PA gate runs before the ledger
  transaction; Dynamic Harness host enforcement and lease validity require real
  registered callbacks (otherwise `HOST_NOT_ENFORCEABLE`/fail-closed).
- **Executed evaluation evidence:** `evidence/r22/AMBP/r22/evidence/` persists the
  real private-evaluation receipt (measured attempts + executed semantic mutants)
  and the validator binds every semantic closure artifact and replay hash.
- **Verify:** `python -B evidence\r22\AMBP\r22\validation\validate_r22.py --root .`
  and `python -B -m aes r21 --help` / `python -B -m aes policy explain --facts ...`.
- **Boundary:** local `TEST_ENV_ONLY`; `host_authenticity_verified=false`; historical
  r14–r21 bytes, tags and release ZIPs remain immutable.

## P0-8 審查閘門佈建（白話安裝段）

`aes bootstrap-reviewers` 是唯一入口，佈建腳本隨 plugin-dist 出貨
（`runtime/bootstrap/`），不依賴任何寫死的 `C:\Projects` 或 Python 路徑：
工作區、Python、Node、Codex CLI 都可用參數指定或自動偵測。

安裝三步：

1. 解壓/安裝 plugin（`runtime/bootstrap/` 會一起進去）。
2. 執行 `aes bootstrap-reviewers`（可加 `--workspace <路徑>`；先看計畫可加 `--dry-run`）。
   這一步只會跳出**一次** Windows UAC，按「是」即可；它會建立兩個標準本機帳號
   `AESReviewerR1`/`AESReviewerR2`、在各自身分下用 Windows CNG 產生**不可匯出**
   ECDSA P-256 金鑰、建立受保護信任清單與四個排程、收斂 ACL，最後產生受保護的
   就緒收據（`C:\ProgramData\AES\audit\readiness-receipt.json`）。
3. 執行 `aes doctor`。`reviewer_gate` 檢查全綠（兩帳號存在、登入權限僅批次、
   信任清單指紋相符、四排程存在且觸發權限正確、Main 隔離實測通過）即可用；
   任一不符會回明確 error code 與修復指令。

重要事實：

- **帳號與金鑰都是本機生成、不可複製**：每台機器必須自己重新跑一次
  `aes bootstrap-reviewers`；重灌或換機就是重跑，不能把別台的金鑰/信任清單搬過來。
- 冪等：帳號、金鑰、排程已存在時只驗證後跳過，**不重設密碼、不重產金鑰**
  （金鑰產生後重設密碼會打斷排程憑證；輪換一律走「新金鑰＋新信任釘選」整套重建）。
- 憑證模式為 Password（排程器保管），不是 S4U；密碼只在提權程序記憶體中產生並交
  給排程器，明文不落檔、不進 log、不進證據包。
- API 金鑰只由閘門程序在記憶體中經具名管道注入審查員執行環境，不寫磁碟、不寫機器
  環境變數。
- 移除：`aes bootstrap-reviewers --remove` 會先列出將刪除的帳號/排程/信任目錄；
  真正執行需 Owner 核准後加 `--confirm-remove`（提權）。
- 邊界：本機 `TEST_ENV_ONLY`；`host_authenticity_verified=false`。審查員只讀由 OS ACL
  與 `--sandbox read-only` 雙重保證；這不是 host attestation 或正式 qualification。

