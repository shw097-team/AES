# AES — Agentic Engineering Stack（全棧工程閉環 Control Plane）

**AES** 是 **PA-ASES × CKRS** 的薄執行控制面（thin execution control plane）：以 Native Codex 的 Goal／Plan／subagent／worktree／resume 為宿主，把既有的三個外掛（PA-ASES Blueprint Compiler、PA-ASES FDE Stack、AES-CKRS）與單一 `aes-joint` profile family 串成可執行的全棧工程閉環。

> 現行基線：**AES `0.9.0` / AMBP `2026.12.21-r10`**（主用＋可執行施工）｜tag **`v0.9.0`**｜release ZIP SHA-256 `d60acf598c1bc6d482d3b679ab0f3a84a6168dc478a643eb5e8830c09252b224`

## 1. 現行版本總覽

| 項目 | 值 |
|---|---|
| AES 產品版本 | `0.9.0` |
| AMBP revision | `2026.12.21-r10`（`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`） |
| Package release | `MAIN_PRIMARY_RELEASED_V0_9_0`（tag `v0.9.0`；Owner 判定 `RELEASED_MAIN_PRIMARY_V0_9_0`） |
| Runtime | `V090_FULLSTACK_R10_IMPLEMENTED_LOCAL_TESTED`（R2-P8 維持 `IMPLEMENTED_LOCAL_TESTED`） |
| 外掛綁定 | Blueprint Compiler `0.4.0`、FDE Stack `0.2.0`、CKRS `0.6.0`（plugin tree `6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1`） |
| 工具鏈 | OpenSpec `2.4.1`、mise `2026.12.14`、REA `7.2.0`、zizmor `1.33.1`、Node `24.24.0`、Python `3.11.9`、pytest `9.1.1`、Git `2.53.0` — 全部 QUALIFIED_ACTIVE |
| 本地證據 scope | `TEST_ENV_ONLY`；`host_authenticity_verified=false` |
| 非阻斷可選（不影響全功能、不提醒） | 作品授權選擇、外部獨立評測、J5／宿主簽章；GitHub ruleset／required check 不變 |
| CEE | 固定 `DESCRIPTIVE_ONLY`；不恢復已撤回的相對優勢 claim |

## 2. 全棧工程閉環如何運作

```text
Owner（單一非工程背景 Owner）
  └─ Native Codex 宿主：Goal / Plan / subagents / worktree / sandbox / auto-review
       └─ AES thin control plane（唯一 mission / activation / grant / lease / effect / acceptance 決策者）
            ├─ DOP：purpose=PERSONAL_PRIVATE_COMMUNITY、nonblocking 三項、owner_decisions 過濾
            ├─ RCC：closure contract + ledger（plan_revision / contract_digest / exact-case / dependency）
            ├─ TRC：工具義務 → 真實命令 qualification → probe / sha256 / 授權 / rollback / consumption 收據
            ├─ JIT：14 能力逐 task 全量考慮（CKRS 6、PA-ASES 7、AES 1；INVOKED/NOT_TRIGGERED/BLOCKED/SKIPPED_BY_POLICY）
            ├─ EDL：真實 repo 缺陷紅→修補→同 oracle 綠（baseline 98adb7e 的 D1/D2；same_oracle=true）
            ├─ PA Blueprint Compiler 0.4.0：OIRP／AMBP compile／4 PACK／bundle／OpenSpec／acceptance
            ├─ PA FDE Stack 0.2.0：SBB／Execute／RCA Specialist／Assure／Deliver／strict gate
            └─ AES-CKRS 0.6.0：research／knowledge-search／technical-investigation／AIKD／strict handoff／tree pin
```

- **無第四 plugin／runtime／scheduler／daemon／第二 canonical writer**；Main 是唯一 canonical writer，子代理只在互斥 write scope 合作。
- **r10 整合閘門**：`python -B -m aes loop audit` 一次驗證 DOP＋RCC＋TRC＋JIT＋EDL，輸出 `AES_LOOP_AUDIT_RECEIPT`；任一缺件／tamper／版本漂移 → `FAIL_CLOSED` exit 1。
- **狀態誠實**：所有本地收據固定 `TEST_ENV_ONLY`、`host_authenticity_verified=false`，不冒充宿主簽章、J5 或 formal qualification。

## 3. r10 全棧落地重點（AMBP 2026.12.21-r10）

### 3.1 工具鏈真實安裝與鑑定（8/8 QUALIFIED_ACTIVE）

| 工具 | Pin | 來源／授權 | 用途 |
|---|---|---|---|
| OpenSpec | `2.4.1` | npm `@fission-ai/openspec`（MIT；rollback 2.0.0） | 規格工作流（BEFORE_USE，已資格化） |
| mise | `2026.12.14` | jdx/mise 官方 Windows x64 zip（MIT） | 工具版本與 lock／install obligation |
| REA | `7.2.0` | npm `rea-agents`（MIT）＋ Node `24.24.0` | SBB/CKRS 技術研究之條件式能力（CONDITIONAL_JIT） |
| zizmor | `1.33.1` | PyPI wheel（MIT） | GitHub Actions 靜態安全 lint |
| Node.js | `24.24.0` | nodejs.org 官方 win-x64 zip（MIT） | REA engine 必要 runtime |
| Python / pytest / Git | `3.11.9` / `9.1.1` / `2.53.0` | 系統 runtime | 測試與版本控制 |

- 註冊收據：`core/toolchains/r10-toolchain.json`（obligations、realizations、probe sha256、executable sha256、output sha256、authorization_ref、consumption_ref、rollback_ref）。
- 條件式工具（Docling、MarkItDown、Playwright、MCP APIs、Dev Container 等）列 `JIT_ON_DEMAND`（CONDITIONAL_JIT）：TRC trigger 成立時才由 FDE Execute 在授權下安裝。
- 外部獨立評測 suites 列 `NONBLOCKING_OPTIONAL_ONLY`（SKIPPED_BY_OWNER），不阻斷、不下載、不提醒；重複控制面框架列 `REJECTED_DUPLICATE_CORE`。

### 3.2 真實缺陷 EDL Tier B（D1／D2）

- **D1**：`closure.evaluate_ledger` 原先接受錯誤 `plan_revision` 與缺 `contract_digest` → 加 `contract_digest`、`plan_revision`、source/cases digest、extra task、cycle／orphan、未完成 case、cohort 降級檢查。
- **D2**：`aes tools project --dag AMBP/sources.json` 原先 canonical DAG `AttributeError` 且未切分分號依賴 → 新增 `_tasks_from_dag` 支援 dag list／tasks map／list 與 `,`／`;` 依賴。
- 證據：`evidence/r10/dogfood/red-d1.txt`、`red-d2.txt`、`after-d1.txt`、`after-d2.txt`、`oracle/`、`edl-r10-report.json`（`status=IMPROVED`、`same_oracle=true`、`repaired_defects=2`、`baseline=98adb7e`）。

### 3.3 AMBP r10 與封裝

- sources：**28 turns／72 REQ／83 DAG／117 AC**；`REQ-AES-061..072`、`T70..T83`、`AC-AES-98..117`；`CR-AES-027`、Owner authorization r12。
- `release/aes-0.9.0-plugin.zip`：55 files、279,990 bytes、SHA-256 `d60acf598c1bc6d482d3b679ab0f3a84a6168dc478a643eb5e8830c09252b224`；內含 runtime、toolchain registry、AMBP sources/acceptance/r10 與 helper scripts。
- AMBP bundle digest：`8679e17e9f2d5b06cef5793648b2e4d083fde3905b82a45eff11cbdbbff1a730`；content digest：`fe3a1a13e6526b51e932b5298204416c21ecb795ca7138d480e216b882d7a2ab`。
- `DELIVERY-MANIFEST.json` 全檔（含 GPT upgrade package 與 evidence）重建並驗證；`evidence/r10/install-probe.json` tree match、LKG v0.8.0 present。

## 4. 安裝與升級

### 4.1 Codex 本地外掛

- 以官方 Codex plugin installer 指向 `plugin-dist/aes`（版本 `0.9.0`），或解壓 `release/aes-0.9.0-plugin.zip`（archive root 為 `aes/`）。
- 驗證：
  ```powershell
  python -B .\aes\scripts\aes_cli.py version   # 0.9.0 / 2026.12.21-r10
  python -B .\aes\scripts\aes_cli.py doctor --root .\aes\runtime
  ```

### 4.2 GPT 平台外掛升級（四顆 ZIP＋全棧整包）

- 升級包位置：`gpt-upgrade-2026-12-21-v090/`（repo 與 workspace 均有；含 `README.md`、`SHA256SUMS.txt`、四顆外掛 ZIP、整包 `aes-fullstack-0.9.0-gpt-upgrade.zip`）。
- 依《gpt-upgrade-2026-12-21-v090/README.md》步驟，依序上傳：
  1. `aes-0.9.0-plugin.zip`（`aes` `0.9.0`，skill `aes-workflow`）
  2. `ckrs-0.6.0-skills-plugin.zip`（`ckrs` `0.6.0`，skills `research`／`knowledge-search`／`technical-investigation`）
  3. `pa-ases-blueprint-compiler-0.4.0.zip`（skills `blueprint-compile`／`owner-intent-reconstruct`／`comparative-evaluation`）
  4. `pa-ases-fde-stack-0.2.0.zip`（skills `fde-execute`／`fde-assure`／`fde-deliver`／`fde-sbb`／`fde-rca`）
- 整包：`aes-fullstack-0.9.0-gpt-upgrade.zip`（547,318 bytes；SHA-256 `99b53a5e8bf631f2550abfcea0267ac4d6113744b82aab05e2f009f1c1aa2ea4`）。
- 若平台保留舊版，先停用／移除舊外掛再更新；不要手改宿主外掛快取。

## 5. 快速驗證

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONUTF8 = "1"
$env:PYTHONPATH = "$PWD\src"

python -B -m aes version
python -B -m aes loop audit --out evidence\r10\loop-audit.json
python -B -m aes loop status
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m pytest -o addopts='' -q -p no:cacheprovider
python -B scripts\edl_r10_report.py
python -B scripts\closure_preflight.py evidence\r10\closure\closure-contract.json evidence\r10\closure\closure-ledger.json
python -B scripts\secret_scan.py --out evidence\r10\secret-scan.json
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```

### 驗收結果（2026-12-21，TEST_ENV_ONLY）

| 項目 | 結果 | 證據 |
|---|---|---|
| AES full pytest | **213 passed, 2 skipped** | `evidence/r10/pytest-aes.txt` |
| PA full pytest | **750 passed, 1 skipped** | `evidence/r10/pytest-pa.txt` |
| CKRS plugin-dist tests | **45 passed** | `evidence/r10/pytest-ckrs.txt` |
| Loop audit | **STRUCTURAL_PASS_ONLY**（dop/rcc/trc/jit/edl 全 ok） | `evidence/r10/loop-audit.json` |
| Toolchain | **8/8 QUALIFIED_ACTIVE** | `core/toolchains/r10-toolchain.json`、`evidence/r10/toolchain/` |
| EDL Tier B | **IMPROVED**（D1/D2，same_oracle=true） | `evidence/r10/dogfood/edl-r10-report.json` |
| Secret scan | **0 findings** | `evidence/r10/secret-scan.json` |
| Install probe | **ok**（tree match；LKG v0.8.0） | `evidence/r10/install-probe.json` |
| GitHub Actions validate | **completed / success**（同 SHA） | `research/aes-fullstack-r10-2026-12-21/delivery-evidence/remote-readback.json` |

## 6. Repo 結構

```text
AES/
├─ README.md / AGENTS.md                 # 本首頁與工程 Agent 入口
├─ RELEASE-v0.9.0.md / HANDOFF.md / CLOSEOUT.md
├─ src/aes/                              # AES control plane、closure／tool_realization／capability_routing／purpose／loop_audit／cli
├─ core/                                 # aes-joint profile、contracts、policies、AES.lock.json、toolchains/r10-toolchain.json
├─ scripts/                              # qualify_toolchain_r10.py、closure_preflight.py、edl_dogfood.py、edl_r10_report.py、secret_scan.py、build_ambp.sh
├─ AMBP/                                 # sources.json、GOAL、MASTER-BLUEPRINT、blueprint/01..04、bundle/、openspec/、acceptance/cases.tsv、r10/、governance/CR-REGISTER.md
├─ evidence/r10/                         # toolchain probes、EDL red/after、loop audit、pytest raw、secret scan、install probe、release receipt、gpt-upgrade-package.json
├─ evidence/r9/、evidence/r8/ 等         # 歷史證據保留不改寫
├─ release/                              # aes-0.5.0…aes-0.9.0-plugin.zip（歷史 bytes 保留）
├─ gpt-upgrade-2026-12-21-v090/          # GPT 平台四外掛 ZIP＋整包＋SHA256SUMS
├─ plugin-dist/aes/                      # Codex plugin package（runtime 與 repo 同步）
├─ tests/                                # AES contract／r10 tests（exact test nodes）
├─ .github/workflows/                    # validate（pinned CKRS sibling／hash lock／manifest-before-deps）
└─ DELIVERY-MANIFEST.json                # 全 repo 交付 manifest
```

## 7. 版本歷史（歷史 tags／bytes 保留）

| 版本 | AMBP | 主題 | 備註 |
|---|---|---|---|
| `0.9.0` | `2026.12.21-r10` | r9 全棧落地、工具鏈實裝、loop audit、real-defect EDL | 現行主用；tag `v0.9.0` |
| `0.8.0` | `2026.12.21-r9` | DOP／RCC／TRC／JIT／EDL 投影、CI 修補、closure preflight | 歷史 |
| `0.7.0` | `2026.12.21-r8` | R2-P8 全量 runtime（OIRP／AIKD／SBB／RCA／strict gate／handoff／host／dogfood） | 歷史 |
| `0.6.1` / `0.6.0` / `0.5.0` | r7／r6 等 | 早期 vNext 契約、CEE 描述性、CKRS 版本基線 | 歷史 |

## 8. 治理邊界與非阻斷可選

- 本地證據固定 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；不冒充宿主簽章、J5 或 formal qualification。
- 作品授權選擇、外部獨立評測、J5／宿主簽章為**非阻斷可選**：不影響全功能、不再提醒、不列阻斷。
- CEE 固定 `DESCRIPTIVE_ONLY`；不恢復已撤回的相對優勢 claim；不改 GitHub ruleset／required check。
- 原始上游 `PA-ASES_Workspace`／`CKRS_Workspace`／`AES_Workspace/source` 唯讀；舊版本 tags／ZIP bytes／歷史 evidence 不改寫。
- 秘密與憑證只由本機 helper／環境在記憶體使用，不進 repo／log／argv／artifact；push 前 secret scan 0。

## 9. 主要連結

- GitHub Repo：https://github.com/shw097-team/AES
- Release v0.9.0：https://github.com/shw097-team/AES/releases/tag/v0.9.0
- AMBP 入口：`AMBP/README.md`、`AMBP/GOAL.md`、`AMBP/MASTER-BLUEPRINT.md`、`AMBP/governance/CR-REGISTER.md`
- 工程 Agent 入口：`AGENTS.md`
