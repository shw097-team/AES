# ADAPTER-SPEC — Seat 2 (Claude Code) 穩定版 AES 1.1.2 薄適配（唯讀掛載）

狀態：ACTIVE（T2 產出）。對應驗收 V4。
claim ceiling：`TEST_ENV_ONLY`；`host_authenticity_verified=false`。

## 1. 目的與邊界

本席（Claude Code，`seat2-claude-code`）只能透過 `aes-adapter/aes_thin_adapter.py`
使用 AES。薄適配只做四件事：

1. 以 `aes-adapter/pins.json` 為唯一釘選來源，重算車載掛載 `mount/aes-stable-1.1.2/` 的
   四組 tree canonical sha256 與 `plugin.json` name/version。
2. 釘選通過後，才以子程序呼叫穩定版 AES CLI
   `mount/aes-stable-1.1.2/aes/scripts/aes_cli.py`。
3. 呼叫前後都重算掛載指紋，確認呼叫沒有改寫掛載（無 `__pycache__`、無額外檔）。
4. 只輸出機器可讀 JSON（AES 自己的 stdout 原樣輸出；適配錯誤一律 JSON + 非零 exit）。

不做的事：不修改 AES 任何原始碼或資料、不寫全域 Codex 快取、不呼叫可變更狀態的
AES 子命令、不把 AES 輸出宣稱為宿主認證。

## 2. 檔案佈局

```text
fleet/seat2-claude-code/
  aes-adapter/
    pins.json                    # 四元件版本 / 檔數 / tree 指紋 / 來源 zip sha256 / 規則
    mount_stable.py              # 由封存包解壓到 mount/ 並以 pins 驗證（可重跑，idempotent）
    aes_thin_adapter.py          # 薄適配主程式（stdlib only, Python 3.12）
    build_mount_receipt.py       # 跑 verify/version/doctor 並產 receipts/MOUNT-RECEIPT.*
    claude-skill/SKILL.md        # 給 Claude Code 的短 skill（只准 verify/version/doctor）
  mount/aes-stable-1.1.2/
    aes/                         # 766 files, AES 1.1.2
    ckrs/                        # 58 files,  CKRS 0.9.0
    pa-ases-blueprint-compiler/  # 60 files,  PA compiler 0.6.1 (含 src/pa_ases)
    pa-ases-fde-stack/           # 62 files,  PA FDE stack 0.5.1 (含 src/pa_ases)
  receipts/MOUNT-RECEIPT.json
  receipts/MOUNT-RECEIPT.md
  specs/ADAPTER-SPEC.md
```

## 3. 釘選（pins.json）

來源只允許封存包 `AES/gpt-upgrade-2026-12-26-v112/`（AMBP r20，
`RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY`）內四支 ZIP：

| component | version | files | tree_canonical_sha256 | source zip | zip sha256 |
|---|---|---|---|---|---|
| `aes` | 1.1.2 | 766 | `ef84538f0221c81da28f1a47d428695dbae007b61964df5853a52ed3065b474c` | `aes-1.1.2-plugin.zip` (top dir `aes/`) | `6961af1ff6d0babb8630a1d8bb09758768236dbeecd159888fada42dbdc49ae5` |
| `ckrs` | 0.9.0 | 58 | `c706764ea6d972299a78c26dbc660e1d621074568295a43642af4edfa97ab072` | `ckrs-0.9.0-skills-plugin.zip` (no top dir) | `72b71c89099efd509ce9dae0b5df08479fba44d8a6d09b00c1661059a1a77692` |
| `pa-ases-blueprint-compiler` | 0.6.1 | 60 | `058dedbff0067ac82be0086b857e8a5f86902056060e532e4b73190dca004119` | `pa-ases-blueprint-compiler-0.6.1-r19-20261226.zip` | `23e808fccfa84e38dcce9b092a6f86fb4adff9b6d29c7b6b033403a8d776fb5f` |
| `pa-ases-fde-stack` | 0.5.1 | 62 | `00312fa878ffe767e8f3094e6295ce5919db20211d6669889d1a64af33bb850b` | `pa-ases-fde-stack-0.5.1-r19-20261226.zip` | `4a42a18adde7b6c401cfcc09d63e79f52eba0eec474df7132c0f2f46efdf8b0d` |

### 3.1 Tree 指紋演算法（與 `install_codex_aes112.py` 完全相同）

```python
mapping = { relative_posix_path: sha256(raw_file_bytes) for every file in component root }
digest  = sha256(json.dumps(mapping, sort_keys=True, separators=(",", ":")).encode())
```

`mount_stable.py` 解壓時逐檔比對來源 ZIP sha256，解壓後重算四組 digest 與檔數；
任何不符即非零 exit 並停止（不落收據）。

## 4. 薄適配 CLI（`aes_thin_adapter.py`）

所有子命令只印 JSON 到 stdout；診斷訊息走 stderr。

### 4.1 `verify`
重算四組 tree hash、檔數、`plugin.json` 的 name/version，並檢查掛載根目錄沒有
多餘頂層項目、元件內沒有 `__pycache__`/`.pyc`。輸出 `kind=AES_THIN_ADAPTER_VERIFY`，
含每元件 `expected_*` / `observed_*` / `match`、`ok`、`mount_root`、`pins_sha256`、
`claim_ceiling=TEST_ENV_ONLY`、`host_authenticity_verified=false`。
任何不符（含多檔、少檔、內容改動、版本不符）→ `ok:false` 且 exit 1（fail closed）。

### 4.2 `version` / `doctor`
1. 先跑 `verify`；不通過即印 `AES_THIN_ADAPTER_ERROR`（`stage=precondition_verify`，
   `code=MOUNT_PIN_VERIFY_FAILED`）並 exit 1，不呼叫 AES。
2. 以 `[sys.executable, "-B", <mount>/aes/scripts/aes_cli.py, ...]` 呼叫穩定版 CLI，
   `cwd` 固定在 seat root（不在掛載內）。子程序環境：
   - `PYTHONDONTWRITEBYTECODE=1`
   - `PYTHONUTF8=1`
   - `AES_CKRS_ROOT=<mount>/ckrs`
   - `AES_PA_ASES_ROOT=<mount>/pa-ases-blueprint-compiler/src`
     （已核對兩個 PA ZIP 皆含 `src/pa_ases/`；AES `child_runtime._pa_source_dir`
     由 `src` 反推 plugin root 讀 `plugin.json`/`runtime.json` 驗證 digest）
   - 移除 `CKRS_PLUGIN_ROOT`/`CKRS_HOME`/`PA_ASES_ROOT`/`PA_ASES_HOME` 與 `PYTHONPATH`，
     避免任何環境別名或 ambient 路徑汙染釘選解析。
3. `version`：`aes_cli.py version`。
4. `doctor`：`aes_cli.py doctor --root <mount>/aes/runtime --ckrs-root <mount>/ckrs`。
   不使用 `--skip-reviewer-gate`：穩定版 1.1.2 CLI 沒有這個旗標，真正的檢查
   （`profile`、`ambp_bundle`、`ckrs_live_binding`、`v1_live_bindings`、
   `version`、`intent_fidelity`）全部實跑。
5. 子程序結束後再跑一次完整 `verify`。AES stdout 原樣輸出到 stdout；若掛載被
   改動，適配器在 stderr 印 `MOUNT_MUTATED_BY_INVOCATION` 並 exit 1（不宣稱成功）。
6. 回傳碼 = AES CLI 回傳碼（AES `ok:false` 時為 1、參數錯誤為 2）。

### 4.3 `run <command> [args...]` 允許清單

預設唯讀-ish 白名單（其餘一律 `COMMAND_NOT_ALLOWED`、exit 2，不呼叫 AES）：

`version`、`doctor`、`profile`、`policy`、`intent-verify`、`handoff-verify`、`host-probe`

- `run version`（無參數）等於 `version`；`run doctor`（無參數）帶預設 `--root`/`--ckrs-root`。
- `run profile` 省略子命令時補 `show --root <mount>/aes/runtime`。
- `policy` 在清單內，但穩定版 1.1.2 CLI 無此子命令，AES 會回 `BAD_ARGUMENTS`（exit 2）；
  適配器不擅自改寫成別的命令。
- `run` 拒絕任何指向掛載內部的 `--out` / `--state`（`MOUNT_WRITE_FORBIDDEN`，exit 2）。
- 所有 `run` 呼叫同樣先驗釘選、後驗掛載未變。
- 變更狀態的 AES 子命令（`plan`、`host`、`activation`、`orchestrate`、`round`、
  `effect`、`strategy`、`cee`、`research`、`manifest-build` 等）不在預設白名單。

## 5. 為何不用全域 Codex 快取

全域 `C:\Users\user\.codex\plugins\cache\aes-fullstack-v112-20261226` 已漂移：
舊安裝收據 `CODEX-INSTALL-AES-1.1.2-2026-12-26.json` 期待 766/58/60/62 檔，
現況為 824/71/62/64 檔且四組 tree hash 全部不同。依穩定釘選規則，它只能作為
唯讀漂移觀察（`build_mount_receipt.py` 僅讀取、從不寫入），不得作為執行期來源。
本席一律以 `mount/aes-stable-1.1.2/` 與 `AES_CKRS_ROOT`/`AES_PA_ASES_ROOT` 指向該掛載。

## 6. 候選版排除

`AES/release/aes-1.1.2-r23-20261227-plugin.zip`（r23 候選）存在於工作區但被
釘選規則排除：本席不解壓、不掛載、不雜湊、不引用。`pins.json.excluded_sources`
與收據 `candidate_exclusion` 均有記錄。

## 7. 掛載收據 schema（`receipts/MOUNT-RECEIPT.json`）

| 欄位 | 說明 |
|---|---|
| `schema_version` / `kind` / `created_at_utc` | `1` / `AES_STABLE_THIN_ADAPTER_MOUNT_RECEIPT` / UTC 時間 |
| `seat_id` / `mode` | `seat2-claude-code` / `STABLE_THIN_ADAPTER_READ_ONLY_MOUNT` |
| `overall_status` / `ok` | `STABLE_THIN_ADAPTER_MOUNT_VERIFIED` 或 `..._FAILED`；`ok` 由實跑結果決定 |
| `source_bundle_path` / `source_bundle_relative` | 封存包路徑 |
| `source_zips[]` | 四支 ZIP：`filename`、`path`、`zip_sha256`、`expected_zip_sha256`、`match` |
| `mount_root` | `mount/aes-stable-1.1.2` 絕對路徑 |
| `components[]` | 每元件 `name`、`version`、`files`、`expected_files`、`expected_tree_canonical_sha256`、`observed_tree_canonical_sha256`、`plugin_json_name/version`、`pycache_present`、`match`、`mount_path`、`source_zip`、`source_zip_sha256` |
| `stable_pin_rule` | 穩定釘選規則全文（來自 pins.json） |
| `adapter` | `path`、`relative_path`、`sha256`、`version`、`pins_path`、`pins_sha256` |
| `claude_skill` | `path`、`relative_path`、`sha256` |
| `adapter_version_output` | AES `version` 完整 JSON（product/version/ambp_revision/profile/python/ok） |
| `adapter_doctor_summary` | `overall_ok`、`exit_code`、`resolved_ckrs_root`、`resolved_pa_root`、`checks[]`（`name`/`ok`/`status`/`detail`）、`limitations` |
| `adapter_invocations[]` | 實跑序列 `verify_before_invocations` → `version` → `doctor` → `verify_after_invocations`，各含 `command`、`exit_code`、`ok` |
| `verify_before_invocations_ok` / `verify_after_invocations_ok` / `mount_unchanged_after_invocations` | 呼叫前後掛載不變證明 |
| `global_codex_cache` | `used:false`、`drift_detected`、`note`、`old_install_receipt`、`source_path`、`components[]`（舊收據期望 vs 現況檔數/tree hash、`drift_detected`） |
| `candidate_exclusion` | `candidate_used:false`、r23 路徑、`note` |
| `claim_ceiling` / `host_authenticity_verified` | 固定 `TEST_ENV_ONLY` / `false` |
| `errors[]` / `fleet_boundaries[]` | 實跑錯誤（無則空）與邊界聲明 |

`receipts/MOUNT-RECEIPT.md` 為同內容白話表格版，由 `build_mount_receipt.py` 一次產出。
若任何一步非 ok，收據照實記錄且腳本非零 exit，不偽造成功。

## 8. 重跑方式

```powershell
$py = 'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1221-1159-0_26.1221.1159.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe'
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
cd C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code
& $py -B aes-adapter\mount_stable.py            # 已存在且驗證通過時 no-op
& $py -B aes-adapter\aes_thin_adapter.py verify
& $py -B aes-adapter\aes_thin_adapter.py version
& $py -B aes-adapter\aes_thin_adapter.py doctor
& $py -B aes-adapter\aes_thin_adapter.py verify
& $py -B aes-adapter\build_mount_receipt.py
```
