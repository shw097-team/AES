# Mount Receipt — Seat 2 (Claude Code) 穩定版 AES 1.1.2 薄適配唯讀掛載

- **Kind**: `AES_STABLE_THIN_ADAPTER_MOUNT_RECEIPT` (schema v1)
- **Created (UTC)**: `2026-12-28T12:30:31Z`
- **Seat**: `seat2-claude-code`
- **Mode**: `STABLE_THIN_ADAPTER_READ_ONLY_MOUNT`
- **Overall status**: `STABLE_THIN_ADAPTER_MOUNT_VERIFIED`
- **Claim ceiling**: `TEST_ENV_ONLY`; `host_authenticity_verified=false`
- **Source bundle**: `C:\Projects\Agent_Workspace\AES_Workspace\AES\gpt-upgrade-2026-12-26-v112`
- **Mount root**: `C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code\mount\aes-stable-1.1.2`

## 1. 四組元件指紋（tree_canonical_sha256）

| Component | Version | Files (obs/exp) | Expected tree hash | Observed tree hash | Match | Mount path |
|---|---|---|---|---|---|---|
| `aes` | 1.1.2 | 766 / 766 | `ef84538f0221c81da28f1a47d428695dbae007b61964df5853a52ed3065b474c` | `ef84538f0221c81da28f1a47d428695dbae007b61964df5853a52ed3065b474c` | PASS | `C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code\mount\aes-stable-1.1.2\aes` |
| `ckrs` | 0.9.0 | 58 / 58 | `c706764ea6d972299a78c26dbc660e1d621074568295a43642af4edfa97ab072` | `c706764ea6d972299a78c26dbc660e1d621074568295a43642af4edfa97ab072` | PASS | `C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code\mount\aes-stable-1.1.2\ckrs` |
| `pa-ases-blueprint-compiler` | 0.6.1 | 60 / 60 | `058dedbff0067ac82be0086b857e8a5f86902056060e532e4b73190dca004119` | `058dedbff0067ac82be0086b857e8a5f86902056060e532e4b73190dca004119` | PASS | `C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code\mount\aes-stable-1.1.2\pa-ases-blueprint-compiler` |
| `pa-ases-fde-stack` | 0.5.1 | 62 / 62 | `00312fa878ffe767e8f3094e6295ce5919db20211d6669889d1a64af33bb850b` | `00312fa878ffe767e8f3094e6295ce5919db20211d6669889d1a64af33bb850b` | PASS | `C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code\mount\aes-stable-1.1.2\pa-ases-fde-stack` |

Hash algorithm: mapping `relative POSIX path -> sha256(raw bytes)` for every file, then `sha256(json.dumps(mapping, sort_keys=True, separators=(",", ":")).encode())` (exact algorithm of `research/ckrs-0.9.0-aes-fullstack-promotion-2026-12-26/scripts/install_codex_aes112.py`).

## 2. 封存來源 ZIP 與 sha256

| Source ZIP | Component | Observed sha256 | Expected sha256 | Match |
|---|---|---|---|---|
| `aes-1.1.2-plugin.zip` | aes | `6961af1ff6d0babb8630a1d8bb09758768236dbeecd159888fada42dbdc49ae5` | `6961af1ff6d0babb8630a1d8bb09758768236dbeecd159888fada42dbdc49ae5` | PASS |
| `ckrs-0.9.0-skills-plugin.zip` | ckrs | `72b71c89099efd509ce9dae0b5df08479fba44d8a6d09b00c1661059a1a77692` | `72b71c89099efd509ce9dae0b5df08479fba44d8a6d09b00c1661059a1a77692` | PASS |
| `pa-ases-blueprint-compiler-0.6.1-r19-20261226.zip` | pa-ases-blueprint-compiler | `23e808fccfa84e38dcce9b092a6f86fb4adff9b6d29c7b6b033403a8d776fb5f` | `23e808fccfa84e38dcce9b092a6f86fb4adff9b6d29c7b6b033403a8d776fb5f` | PASS |
| `pa-ases-fde-stack-0.5.1-r19-20261226.zip` | pa-ases-fde-stack | `4a42a18adde7b6c401cfcc09d63e79f52eba0eec474df7132c0f2f46efdf8b0d` | `4a42a18adde7b6c401cfcc09d63e79f52eba0eec474df7132c0f2f46efdf8b0d` | PASS |

Only the sealed 2026-12-26 bundle `AES/gpt-upgrade-2026-12-26-v112` was used (AES 1.1.2 / AMBP r20, `RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY`).

## 3. 穩定釘選規則（stable pin rule）

> Only the sealed local upgrade bundle AES/gpt-upgrade-2026-12-26-v112 (AES 1.1.2 / AMBP r20, release status RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY) may be mounted. The four tree_canonical_sha256 values and file counts in this file are the pin; any extra, missing or modified file fails closed. The global Codex plugin cache (C:/Users/user/.codex/plugins/cache) is read-only observation only and is never used as a runtime source because it has drifted. Candidate/r23 artifacts (e.g. AES/release/aes-1.1.2-r23-20261227-plugin.zip) are excluded and must never be mounted by this adapter.

## 4. 薄適配（thin adapter）

- Adapter path: `C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code\aes-adapter\aes_thin_adapter.py` (`aes-adapter/aes_thin_adapter.py`)
- Adapter sha256: `10efa3da8f128035a2996f50f587d14e4c7842a402b68de81ca6cc4559c40ce2` (version `1.0.0`)
- Pins path: `C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code\aes-adapter\pins.json`; sha256 `58693b25dcbcddd2fabdefac78f394147a8ef2d87c2efc55bf666a4b556b2309`
- Claude skill: `C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code\aes-adapter\claude-skill\SKILL.md`; sha256 `1ba0717e7d780855eb89c57da897dd47e54fdfc5930657e2ac035596e591f194`

實跑呼叫序列（每次 CLI 呼叫前後都重算四組 tree 指紋）：

| Invocation | Exit code | Result |
|---|---|---|
| `aes_thin_adapter verify` | 0 | PASS |
| `aes_thin_adapter version` | 0 | PASS |
| `aes_thin_adapter doctor` | 0 | PASS |
| `aes_thin_adapter verify` | 0 | PASS |

- verify before invocations ok: `true`
- verify after invocations ok: `true`
- mount unchanged after invocations: `true`

### 4.1 AES `version` 完整輸出

```json
{
  "ok": true,
  "product": "AES",
  "version": "1.1.2",
  "ambp_revision": "2026.12.26-r20-ckrs-0.9.0-fullstack-promotion",
  "profile": "aes-joint",
  "python": "3.12.16"
}
```

### 4.2 AES `doctor` 摘要

- doctor overall ok: `true` (exit `0`)
- resolved ckrs_root: `C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code\mount\aes-stable-1.1.2\ckrs`
- resolved pa_root: `C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code\mount\aes-stable-1.1.2\pa-ases-blueprint-compiler\src`
- command: `doctor --root <mount>\aes\runtime --ckrs-root <mount>\ckrs` (no `--skip-reviewer-gate`; the stable 1.1.2 CLI defines no such flag and the real checks ran)

| Check | ok | status |
|---|---|---|
| `profile` | true | — |
| `ambp_bundle` | true | — |
| `ckrs_live_binding` | true | `VERIFIED_READBACK` |
| `v1_live_bindings` | true | `INSTALLED_CACHE_RESOLVED` |
| `version` | true | — |
| `intent_fidelity` | null (informational) | `UNVERIFIED_LEGACY` |

## 5. 全域 Codex 快取：僅唯讀觀察、未使用

- used: `false`; drift_detected: `true`; read_only_observation: `true`
- path: `C:\Users\user\.codex\plugins\cache\aes-fullstack-v112-20261226`
- old install receipt: `C:\Projects\Agent_Workspace\AES_Workspace\CODEX-INSTALL-AES-1.1.2-2026-12-26.json` (created `2026-12-26T11:58:55Z`)
- note: Read-only observation for drift documentation only. The global Codex plugin cache (C:/Users/user/.codex/plugins/cache/aes-fullstack-v112-20261226) is NOT a runtime source for Seat 2 and was never modified by this receipt build: adapter verify/version/doctor resolve everything from the seat-local stable mount (mount/aes-stable-1.1.2) via AES_CKRS_ROOT / AES_PA_ASES_ROOT. The drift is recorded because the stable-only pin rule forbids using any tree whose count/hash does not equal the sealed AES/gpt-upgrade-2026-12-26-v112 pins.

| Component | Old receipt files | Current observed files | Old receipt tree hash | Current observed tree hash | Drift |
|---|---|---|---|---|---|
| `aes` | 766 | 824 | `ef84538f0221c81da28f1a47d428695dbae007b61964df5853a52ed3065b474c` | `b60fe42545574b00957e2fc597eecf6d6b0e934aee6e4be7def7a1fc1f5028f3` | DRIFT |
| `ckrs` | 58 | 71 | `c706764ea6d972299a78c26dbc660e1d621074568295a43642af4edfa97ab072` | `3cda8d47d03a8efc83d34e36fd96c6cf658415ed3a8d54517debc79152db168a` | DRIFT |
| `pa-ases-blueprint-compiler` | 60 | 62 | `058dedbff0067ac82be0086b857e8a5f86902056060e532e4b73190dca004119` | `d5b94f2544d91d169b973a659813732a068042f6e0bffc98fdc4c222f90086fc` | DRIFT |
| `pa-ases-fde-stack` | 62 | 64 | `00312fa878ffe767e8f3094e6295ce5919db20211d6669889d1a64af33bb850b` | `43b7d012765d0e5ff984a841d7a7a5f9efb672579d93ef66d4bea2b4f2216c9f` | DRIFT |

## 6. 候選版排除（candidate exclusion）

- candidate_used: `false`
- excluded candidate path: `C:\Projects\Agent_Workspace\AES_Workspace\AES\release\aes-1.1.2-r23-20261227-plugin.zip` (exists on disk: `true`, never opened/mounted by this seat)
- note: Candidate/r23 build AES/release/aes-1.1.2-r23-20261227-plugin.zip is excluded by the stable-only pin rule and was not used, opened for mounting, extracted or hashed into the mount. Only the sealed AES/gpt-upgrade-2026-12-26-v112 bundle backs this receipt.

## 7. 邊界與聲明

- `claim_ceiling`: `TEST_ENV_ONLY`; `host_authenticity_verified`: `false`
- 本次掛載為唯讀薄適配：不改 `C:\Users\user\.codex`、不改 P0 路徑、不動凍結證據、不擴張艦隊、不接 GENIE。
- 掛載樹在 `version` / `doctor` 呼叫後重算指紋不變，無 `__pycache__` 或額外檔案。

