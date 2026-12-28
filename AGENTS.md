# AGENTS.md — AES 工程 Agent 入口（r23 白話短憲法）

## 白話摘要

Owner 只說一個 goal；Main 用 native Codex、PA-ASES、CKRS 與 pinned policy
跑到私人自用成品，不中途問 Owner 工程問題。例外只有意圖矛盾、不可逆動作、
預算超限、對外發布／花費。狀態只算 `private_deliverable_accepted`；對外
`public_release=false`。本地證據永遠是 `TEST_ENV_ONLY`，不是 host attested
或正式 qualification。術語見 `GLOSSARY.md`；版本單一真相見
`core/r23-revision.json` 與 `aes version`。

## 派工表（DO 形狀；預設單代理）

| 情況 | 派工 |
|---|---|
| 一般工作、循序緊耦合 | 單一 Main／`aes_plan_author` |
| 可平行唯讀探索 | 唯讀 `aes_explorer` lanes |
| 跨 ≥2 個互不重疊模組 | disjoint write scope lanes |
| 不可逆／高風險需 fresh review | 新 context、唯讀 `aes_fresh_verifier` |
| context 污染需隔離 | 新 context、唯讀 verifier/explorer |

角色契約在 `.codex/agents/*.toml`。role 權限不是系統邊界；唯讀必須由父層
profile、OS ACL 與 `--sandbox read-only` 強制。Main 是唯一 canonical writer。

## 何時讀政策／術語

- 每次 effect、release、claim 前：讀 sealed policy pack（`evidence/r21/.../policy`）
  與 `core/OWNER_POLICY.lock.json`；不確定或未分類一律安全停住並補政策卡，
  不叫 Owner 逐項裁決。
- 對外／私人狀態、代號與白話對照：讀 `GLOSSARY.md`、`core/r23-revision.json`。
- 修改前先看 `evidence/r23/AMBP/r23/README.md` 與 P0 票面；不得改寫
  r14–r22 歷史 bytes、tags、ZIP、舊 evidence 或 `research/` 來源樹。

## 不可違反邊界

1. AES 是薄控制面；PA/CKRS 擁有各自 domain 實作，不複製子模組、不新增第四 runtime。
2. 不改封存歷史 bytes／tags／ZIP／舊 review；新修正一律 additive r23。
3. 意圖與 policy fail-closed；未分類 action 先 ESCALATE 並附白話政策卡。
4. 一個 canonical writer（Main）；平行 lanes 唯讀或 disjoint write scope。
5. 真執行才計完成；拒絕查收據存在、自簽 digest、假宿主、快取重放。
6. 宣稱上限：`TEST_ENV_ONLY`、`host_authenticity_verified=false`、
   `formal_qualification=false`、`production_release=false`。
7. 憑證只在記憶體／subprocess env，不落 log、artifact 或 repo；secret scan 必須乾淨。
8. 遇基線漂移、歷史污染、行為驗收紅燈、review REJECT、install 不一致或審查不可唯讀，立即停下並白話報告。

## 狀態

| 項目 | 值 |
|---|---|
| Product | AES `1.1.2`；r23 additive revision `2026.12.27-r23-p0-rca-closure` |
| AMBP carried | `2026.12.26-r20-ckrs-0.9.0-fullstack-promotion` |
| Carried release status | `RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY` |
| Inner chain | CKRS `0.9.0`；PA Compiler `0.6.1`；PA FDE `0.5.1` |
| 私人狀態 | `private_deliverable_accepted`（本次 goal run 收據）；`public_release=false` |
| Claims | `TEST_ENV_ONLY`；`host_authenticity_verified=false`；CEE `DESCRIPTIVE_ONLY` |
| Canonical writer | Main |

## Non-negotiable rules

1. AES is a thin control plane. PA/CKRS own domain implementations; do not copy child modules into AES or AES modules into child repos. No fourth runtime/plugin/scheduler/daemon or second intent ledger.
2. Never modify historical r14/r16/r17/r18/r19 bytes, historical tags/ZIPs, sealed evidence, rulesets, or force-push. Preserve the digest pins in `AMBP/r19/validation/*` and `AMBP/r20/validation/validate_r20.py`.
3. Intent is fail-closed: an `OWNER_EXPLICIT` anchor requires PA trusted-pin verification (verified fields + external evidence); AI proposals, legacy turns, locator-only anchors and model summaries stay `UNVERIFIED_LEGACY`.
4. Every non-PRESERVED projection needs traceable Owner authority and semantic review. Active atoms must all map to projections; PRESERVED text must be exact quote concatenation. Handoff capsules require a verified PA ledger.
5. Lossy/freeze/release decisions require Owner authority; unresolved conflicts or unknown owners fail closed. `owner_anchor_verified:true` self-report never substitutes for an anchor.
6. A release claim requires the four-component gate to pass with a recorded Owner grant, clean git worktrees, pinned release ZIP/plugin-dist/manifest/runtime evidence, fresh r20 full-scope evidence and readback. Never self-declare release without the grant.
7. Local evidence stays `TEST_ENV_ONLY`; no J5/host-authenticity/formal-qualification claim. Credentials stay only in memory/subprocess env; never commit or log them.
8. Any subject change invalidates sealed r20 review/audit/release evidence. Re-run fresh independent FSAR review, full-scope ledger, r20 anchor, manifests, secret scan and readback.

## Key paths

- `src/aes/`: thin control plane and round-aware intent/full-scope/release gates.
- `AMBP/r20/`: current additive release-promotion baseline (`sources.json`, `dag.tsv`, `acceptance/`, `bundle/`, `full_scope/`, `governance/`, `evidence/`, `validation/`, `MIRROR-SYNC.json`).
- `AMBP/r14`, `AMBP/r16`, `AMBP/r17`, `AMBP/r18`, `AMBP/r19`: immutable history.
- `core/`: profile, lock, current release pin, historical toolchains.
- `evidence/r20/` and historical `evidence/v1/`, `evidence/r14..r19/`.
- `release/aes-1.1.2-plugin.zip`, `gpt-upgrade-2026-12-26-v112/`.
- Sibling repos (cross-repo test only): `..\AES-PA-ASES`, `..\AES-CKRS`.

## Build / verification / release

Use the single runtime declared in `core/runtime-requirements.json` (or
`$AES_PYTHON`); do not assume `python` is on `PATH`.

```powershell
Set-Location C:\Projects\Agent_Workspace\AES_Workspace\AES
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'; $env:PYTHONPATH="$PWD\src"
python -B -m aes version
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m pytest -q -p no:cacheprovider v1/tests tests
python -B AMBP\r20\validation\validate_r20.py --root .
python -B AMBP\r19\validation\validate_r17.py --root .   # expected historical error_count=78
python -B scripts\build_gpt_release.py
python -B scripts\full_scope_gate.py run --root . --fs-dir AMBP\r20\full_scope --evidence-dir evidence\r20\full-scope --plan-revision 20
python -B scripts\release_gate_r16.py --root . --release-grant evidence\r20\release-grant.json --claim-release
python -B scripts\verify_release_readback.py --root . --readback evidence\r20\remote\readback.json
```

- On Windows sandbox, strict trust-root tests can fail with `AES_VERIFY_GRANT_UNTRUSTED` when the sandbox adds `CodexSandboxUsers` ACE; this is environment-only and never lowers trust policy.
- `AMBP/r19/validation/validate_r17.py` remains the additive path-portable replay of the immutable r17 baseline; it reports `error_count=78` historical planned entries (the CLI JSON preview caps the displayed `errors` array at 12; the full sealed replay receipt retains all 78). This is expected historical state, not a current r20 regression.
- Closeout/handoff: `CLOSEOUT.md`, `HANDOFF.md`; current evidence under `evidence/r20/` and `AMBP/r20/evidence/`.

Historical baseline: **v1.0.0** / AMBP `2026.12.23-r14` / PA Compiler `0.5.0` / FDE `0.4.0` / CKRS `0.7.0` / `core/toolchains/r14-toolchain.json` (immutable). Prior release **v1.1.1** / AMBP `r19` remains preserved as rollback LKG.

## AMBP r22 construction closure addendum

- Effective additive closure: `evidence/r22/AMBP/r22/` with status
  `AMBP_R22_R21_CONSTRUCTION_CLOSURE_LOCAL_TEST_ENV_ONLY`.
- All 43 r21 construction WPs are implemented under `src/aes/r21/` (policy engine/
  runtime, convergence/evidence graph/gate router/manifest v2/replay, controls,
  governance, runtime loops, evaluation, host adapters, CLI contract) with 43 WP
  nodes and 126 new AC nodes executed by pytest.
- PA-ASES policy gate contract lives at `../AES-PA-ASES/src/pa_ases/policy_gate.py`;
  AES pins its updated runtime digest in `core/AES.lock.json`
  (`runtime_payload_sha256_r20` retains the historical value).
- Commands: `python -B evidence\r22\AMBP\r22\validation\validate_r22.py --root .`;
  `python -B -m aes r21 <command>`; `python -B -m aes policy explain --facts FILE`.
- Boundary unchanged: `TEST_ENV_ONLY`; `host_authenticity_verified=false`; no
  product release/qualification; no mutation of historical r14–r21 bytes.

## P0-8 reviewer 閘門佈建（本機安裝）

- 單一入口：`aes bootstrap-reviewers`（`--dry-run` 看計畫、`--workspace` 指定工作區；
  `--remove` 列清單、`--confirm-remove` 經 Owner 核准才刪）。腳本在
  `runtime/bootstrap/`，沒有寫死 `C:\Projects` 或 Python 絕對路徑。
- 流程：解壓 → `aes bootstrap-reviewers` → 按一次管理員核准（UAC）→ `aes doctor`
  全綠（`reviewer_gate`）即可用。`doctor` 預設 fail-closed；`--skip-reviewer-gate`
  只供測試/實驗室。
- 帳號 `AESReviewerR1`/`AESReviewerR2` 與 CNG 不可匯出金鑰**本機生成、不可複製**；
  重灌或換機就重跑。冪等重跑只驗證，不重設密碼、不重產金鑰。
- 排程憑證模式：Password（排程器加密保管）；S4U 已被 Owner 裁決否決。密碼明文不落檔、
  不進 log、不進證據包；API 金鑰只經具名管道由閘門程序記憶體注入。
- 邊界：`TEST_ENV_ONLY`、`host_authenticity_verified=false`；OS ACL 隔離 +
  `--sandbox read-only` 是新鮮審查的最低要求，不是 host attestation。
