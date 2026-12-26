# L2-codebase 唯讀子代理報告：AES 現版鏈路與實作地圖

**基準**：AES repo HEAD `037a561499bea62a4024773ab6c2d337cf3d64bd`（v1.1.2 / AMBP r20）；`git status` 乾淨
**安裝快照**：`codex-local-plugins/fullstack-v112-20261226/{aes,ckrs,pa-ases-blueprint-compiler,pa-ases-fde-stack}`
**角色限制**：L2 唯讀子代理，只寫入 `research/aes-convergence-link-optimization-2026-12-26/lanes/L2-codebase/`；未修改 AES / AES-CKRS / AES-PA-ASES。
**產物**：`REPORT.md`（本檔）、`source_map.json`（claim → file:line → symbol/digest → status）、`commands-executed.md`、`measurements.json`。

**狀態定義**
- `EXISTS`：對應程式或資料存在於指定檔名行號，可直接讀到。
- `PARTIAL`：部分存在，或雖有程式但未接進 gate/流程（「已有程式」≠「已有效落地」）。
- `ABSENT`：本次精確掃描（src/scripts/tests/v1/tests/.github/docs）查無此實作。
- `INCONCLUSIVE`：唯讀證據不足以判定，不臆測。

---

## 1. 總覽表（對應任務 11 項）

| # | 問題 | 結論狀態 | 一句話實況（皆有行號於 §2 與 source_map.json） |
|---|---|---|---|
| 1 | full-scope gate / manifest / release-gate / FSAR / negative validator / secret scan 位置；是否每小改重跑全量 | EXISTS（全量重跑為設計與政策事實） | 六者皆有明確入口；全量重跑不是 bug 而是硬編碼設計：full-scope `run` 對 87 個 EXECUTION case 無條件逐個 subprocess pytest（`scripts/full_scope_gate.py:151-195`），政策明令任何 subject 變更重跑全套（`AGENTS.md:25`、`HANDOFF.md:39-41`）。 |
| 2 | affected-only / 傳遞依賴選取、content-addressed 收據快取、兩段式 gate、失效傳播、增量 manifest | ABSENT（驗證面）／PARTIAL（規劃面） | 驗證/測試/manifest 選取面全部 ABSENT；唯一相關實作是「計畫修訂」的 task 級傳遞失效 `plan_registry._invalidated_tasks`（`src/aes/plan_registry.py:321-339`）與 `revise_plan` 保留未受影響結果（388-450），不接驗證選取。`reused:true` 分支是投票式重放去重，不是驗證快取。 |
| 3 | `validate_r20_negative.py` 原地覆寫 advisory 的具體行 | EXISTS（程式事實） | `validate_r20_negative.py:16` 把 `OUT` 指向封存路徑 `AMBP/r20/evidence/R20-NEGATIVE-TESTS.json`；`:228` `_write(OUT, doc)` 原地覆寫；`:225-227` 每次重算 digest；封存檔現為 6947 bytes、sha256 前 16 碼 `adb426579d7c75fe`（與 FSAR ADV-1 描述一致）。 |
| 4 | finding 登記冊 / lane finding 對帳 | PARTIAL | `AMBP/r20/evidence/R20-GAP-REGISTER.json` 存在（`finding_count=37`，37 筆 id 與三份 lane 檔 10+15+12 完全一致、無缺無多）；但沒有任何 gate 讀它（`validate_r20.py` 全檔無 GAP 字樣），`intent_audit_v1.py:242-245` 只做「有 findings 欄位」的形狀檢查，且 `run_final_audit` 無 CLI/gate 呼叫者；37 筆全為同一字串 `REMEDIATED_OR_DISPOSITIONED_R20`，無逐筆處置憑證欄位。 |
| 5 | orchestrate / jit-advance 是否驗證產物存在；治理命令 usage 與摩擦 | PARTIAL | CKRS `jit-advance --artifact` 會檢查存在＋算 sha256（`jit.py:396-414`），但 `--evidence-ref` 只存不驗（391-393），`DONE` 只檢前置節點（356-364）；AES `verify-accept` 驗 test_raw 檔雜湊（`orchestrator.py:1085-1087`），`record-result` 接受純記憶體 JSON（831-911）；`effects_v2.reconcile_effect` 的 `evidence_ref` 只當字串存（241-262）。AES 程式中沒有任何地方呼叫 `jit-advance`（只 `brief`、`jit-init`，`research_adapter.py:98-113`）；16 個 orchestrate 子命令全數強制 `--state`（`cli.py:275-367`）。 |
| 6 | 宣稱 RELEASED / ACCEPT 是人工文件或 gate 自動寫入 | PARTIAL | `acceptance-result.json`（`status=FULL_SCOPE_ACCEPTED`）由 gate `finalize` 寫（`full_scope_gate.py:235-252`；判值 `full_scope.py:1653`）；但 `ACCEPT` 判決本身是 reviewer 檔輸入（`fsar-review.json`，gate 只檢 `verdict∈ACCEPT/ACCEPTED/PASS`，`full_scope.py:1470`）；`RELEASED_V1_1_2…` 字串由常數/人工腳本/文件持有（`__init__.py:16`、`build_gpt_release.py:125,159,178`、`README/CLOSEOUT/HANDOFF`），repo 內無任何 gate 程式寫它。 |
| 7 | 嚴重度 / 同族熔斷 / fuzz / property 測試、blocking 分級 | ABSENT（主要缺口）＋PARTIAL（CR 有 severity） | FSAR blocking 是布林真值判斷 `if review.get("blocking_findings")`（`full_scope.py:1478-1479`），`advisory_findings` 在 full_scope.py 完全沒被讀；無嚴重度地板/降級規則；無同族熔斷（僅 `round_guard` 每 mission 最多 3 輪＋每根因策略表，`round_guard.py:213-227,328`）；無 hypothesis/fuzz（`pyproject.toml:10 dependencies=[]`），僅枚舉式 34 mutant 與 `tools_v1.py:788-789` 決定性記憶體突變。 |
| 8 | CKRS 0.9 evidence / knowledge validate-ledger / handoff 接線 | PARTIAL（檔案收據橋 EXISTS；knowledge CLI 未接） | CKRS 0.9.0 版本/tree/archive 已釘死在 `validate_r20.py:161-170`、`ckrs_v050_bridge.py:21-22`、`orchestration.py:798-800`、`core/AES.lock.json`；handoff 橋 `research_adapter.collect_handoff`（362-392）→ `ckrs_v050_bridge.verify_and_bind` 驗 `jit-state COMPLETE`＋必要節點 DONE（487-494）、manifest（65-127）、report-audit（525-533）；但 AES 執行期沒有任何程式呼叫 CKRS `knowledge validate-ledger`/`evidence-span` CLI（`aes/knowledge_v1.py` 只是 shim；僅 installed-E2E 探針 `scripts/r16_installed_only_e2e.py:205` 直接 import `ckrs_runtime.knowledge_v1`）。 |
| 9 | host abstraction 的 Codex 特定依賴 | EXISTS（多處硬依賴） | `orchestration._observe_local_processes` 直接 `_probe_command("codex", ["--version"])` 且缺 codex 即 `ok=False / BLOCKED_HOST_CAPABILITY`（`orchestration.py:142-168,192-196`）；`_validate_host_receipt` 硬要 `command_paths.codex` 非空（774-781）；native raw `host_family` 必須 `"codex"`（`host_adapter.py:104-105,157-158`）；JIT 文件明文要求綁 `NATIVE_CODEX` 且程式中驗 `scheduler_owner == "NATIVE_CODEX"`（`jit_v1.py:10-11,40,679`）；插件快取路徑硬寫 `~/.codex/plugins/cache`（`binding_v1.py:134`、`child_runtime.py:286`）。 |
| 10 | CLI `--help` / 錯誤碼 / 範例完備性 | PARTIAL | `--help` 每層可用（argparse；已實跑 exit 0），錯誤統一 JSON `{"ok":false,"error":{"code","message"}}`：參數錯 `BAD_ARGUMENTS` exit 2（`cli.py:20-25`；實測 exit 2）、AESError/GuardError exit 2、`ok:false` exit 1（1107-1112）；但 288 行 `add_argument(` 僅 3 行帶 `help=`（`:270,409,437`），無 epilog/範例（`cli.py:153` 只有 description），docs 無錯誤碼表，範例只有 README/AGENTS 的單一驗證區塊。 |
| 11 | tests 數量與跑法 | EXISTS（有 CI 覆蓋缺口） | `tests/` 35 檔收 300 項、`v1/tests/` 115 檔＋1 支援檔收 257 項、合計 557（`pytest --collect-only -q` 實測）；`pyproject.toml:19 testpaths=["tests"]`；CI `validate.yml:43` 跑 `pytest -q -p no:cacheprovider` 不帶路徑→實測只收 300 項，**漏 v1/tests 257 項**；文件跑法（`README.md:54`、`AGENTS.md:44`、`HANDOFF.md:27`）才有帶 `v1/tests tests`；CKRS plugin-dist tests 收 73 項。 |

---

## 2. 逐項證據（精確檔名行號）

### 2.1 全量 gate 地圖與「每個小改是否重跑全量」

**位置地圖**

| Gate / 機制 | 入口檔:行 | 實際行為 |
|---|---|---|
| full-scope gate build/run/finalize | `AES/scripts/full_scope_gate.py:71-114`（cmd_build）、`:117-225`（cmd_run）、`:228-254`（cmd_finalize）、`:257-280`（argparse） | `cmd_run` 先 `subject_digest(root)`（`:129`→`:46-68`，對 `git ls-files -co --exclude-standard` 全部檔案算 canonical digest，只排除 evidence/release/plugin-dist/gpt-upgrade 等）；再 `for case in oracle["cases"]:`（`:151`），對每個 `kind=="EXECUTION"` 的 case 直接 `subprocess.run([python,-B,-m,pytest,...,node])`（`:163-170`），寫 raw JSON（`:184`）並整份覆寫 `ledger.json`/`binding.json`（`:216-217`）。 |
| oracle lock | `AES/AMBP/r20/full_scope/oracle-lock.json`（87 cases，全部 `kind=EXECUTION`，test_node 均在 `v1/tests/*`） | 由 `full_scope.validate_oracle_lock`（`src/aes/full_scope.py:556`）驗證；seed 為 `AMBP/r20/full_scope_spec.json`。 |
| 全量驗收計算 | `src/aes/full_scope.py:906` `evaluate_execution`、`:1662-1676` `evaluate_mission_files` | finalize 時用 `evaluate_mission_files(scope.json, oracle-lock.json, ledger.json, fsar-review.json, binding.json)`（`full_scope_gate.py:235-238`）。 |
| manifest-build / verify（delivery） | CLI `aes manifest-build` / `aes verify-manifest`（`src/aes/cli.py:523-529`）→ dispatch `:1004-1007` → `evidence.build_manifest`（`src/aes/evidence.py:98-136`）/ `verify_manifest`（`:139-275`） | build：`_walk(root)` 全樹列舉、對每個檔算 sha256、寫整份 JSON（建立時間 `created_at` 進檔，每次重建內容必不同）；verify：再走一次全樹逐檔重算 sha256 比對（`:235-249`）。目前 `DELIVERY-MANIFEST.json` `file_count=3577`、`total_bytes=106414275`、`excluded=["DELIVERY-MANIFEST.json"]`。另有 `aes evidence-v2 manifest-build/verify`（`cli.py:415-421,974-979`）走 `paases_evidence.build_integration_manifest`（PA 整合 manifest，非本 repo manifest）。 |
| release gate | `AES/scripts/release_gate_r16.py:16-37`（CLI wrapper）→ `src/aes/release_gate_r16.py:284-445`（`evaluate_release_gate`） | 純收據/檔案檢查，不執行 pytest、不重算 full-scope：檢查四元件目錄、git clean（`:313-332`）、四 plugin.json、release-pin/ZIP/upgrade checksums（`:343-360`）、`verify_manifest(DELIVERY-MANIFEST.json)`（`:361-372`）、lock CKRS tree（`:373-384`）、`_validate_r17_evidence`（`:178-211`：要求 `R17-SELF-CHECK.json`、`R17-NEGATIVE-TESTS.json mutant_count>=30`、`R17-AUDIT-REPORT.md` 含 15 軸字串）、CR 表 26/29 筆全 CLOSED 與 315 筆 PASS_TESTED（`:214-257`）、closure receipt（`:260-281`）、installed-e2e receipt（`:401-416`）、release grant（`:418-422`）。決策字串 `RELEASE_GRANTED_LOCAL_TEST_ENV_ONLY`/`HOLD_NO_RELEASE`/`BLOCK`（`:431-438`）。 |
| FSAR | 輸入檔 `AES/evidence/r20/full-scope/fsar-review.json`（digest 前 16 `49b669e6cb7a53d0`；`verdict=ACCEPT`、`blocking_findings=[]`、`advisory_findings=[ADV-1..ADV-6]`）；驗證 `src/aes/full_scope.py:1446-1526` | 驗 kind/reviewer 欄位、subject/scope/oracle/ledger digest 綁定（`:1455-1469`）、verdict（`:1470`）、covered_outcomes 集合相等（`:1472`）、blocking_findings 真值（`:1478-1479`）、intent_fidelity 軸（`:1480-1487`）、獨立性欄位（`:1488-1493`）、raw_ref/raw_sha256 存在（`:1498-1504`）、snapshot_digest 對 snapshot-MANIFEST（`:1505-1526`）。 |
| negative validator | `AES/AMBP/r20/validation/validate_r20_negative.py:55-171`（34 個 mutation 的定義與清單）、`:174-234`（main） | 把 `AMBP/r20`、`AMBP/r19`、`core/`、`AES-CKRS/plugin-dist/ckrs`、ckrs zip 複製到 `tmp/r20neg-*`（`:185-202`），逐 mutation 改暫存複本再 `validator.validate(temp/AES)`（`:204-217`），要求全部被拒（`:218`），寫 `R20-NEGATIVE-TESTS.json`（`:228`）。 |
| r20 validator | `AES/AMBP/r20/validation/validate_r20.py:50-200`（`validate`）、`:203-215`（main） | 檢查 revision/count（159/238/315/159 固定數字 `:66-69`）、acceptance 全 PASS_TESTED、dag 與 sources 逐欄相等、trace 集合、R16/R17 CR 26/29 筆、closure receipt、r19 tree digest pin `a0dc2d07…`（`:16,108-115`）、r20 tree digest 對 MIRROR-SYNC（`:116-123`）、intent ledger（`:135-140,155`）、PA bundle（`:142-144,157-160`）、scope/oracle（`:145-156`）、CKRS 0.9.0 archive/tree pin（`:161-170`）、placeholder 字樣（`:173-178`）、stale label（`:179-184`）。**不讀 R20-GAP-REGISTER / R20-NEGATIVE-TESTS / R20-AUDIT-REPORT。** |
| secret scan | `AES/scripts/secret_scan.py:19`（硬編碼本機 token 路徑）、`:43-129`（main） | `ROOT.rglob("*")`（`:76`）掃全 repo 文字檔，`.zip` 也解壓掃文字成員（`:82-102`），比對 7 種 regex＋本地 token 確值（只記憶體比對，`:52-66`），輸出 `evidence/security/secret-scan.json` 或 `--out`，失敗 exit 3（`:129`）。 |
| CI | `AES/.github/workflows/validate.yml`、`aes-global-p8-candidate.yml` | 每次 push main / PR 無 paths 過濾（`validate.yml:3-8`）；steps：`verify-manifest`（`:26`）、下載並 sha256 驗 CKRS 0.9.0 zip、hash-locked 安裝、`pytest`（`:43`）、`aes version`、`aes doctor`（`:45`）。 |

**「是否每個小改都重跑全量」——是，且是三重硬綁定**

1. **政策明令**：`AES/AGENTS.md:25`「Any subject change invalidates sealed r20 review/audit/release evidence. Re-run fresh independent FSAR review, full-scope ledger, r20 anchor, manifests, secret scan and readback.」；`AES/HANDOFF.md:39-41`「Any source/test/profile/docs change after r20 seal requires fresh full-scope execution, independent FSAR review, r20 anchor, manifests, secret scan, release gate and remote readback.」。
2. **程式無選取分支**：`full_scope_gate.py:151-195` 的迴圈對 87 個 case 無 skip／無 condition；`subject_digest`（`:46-68`）與 `full_scope.py:1532-1534`（`SUBJECT_TREE_DIGEST_MISMATCH`）把所有 git-tracked 變更都當成整包失效；`full_scope.py:1459-1469` 把 review 綁死在一份 scope/oracle/ledger/plan digests 上（無部分接受）。
3. **周邊 gate 也全量**：manifest verify 走全樹 3,577 檔（`evidence.py:235-249`）；validate_r20 算 `r19` 與 `r20` 整棵樹 digest 且 count 寫死（`validate_r20.py:66-69,110-123`）；secret scan 掃全樹（實測收據：`files_scanned=9438`、`zip_members_scanned=6071`、`findings_count=0`、`exact_token_check=CHECKED`，見 `AES/evidence/r20/security/secret-scan.json`）；negative harness 每次 34 個 mutation 全跑並重建 34 個 temp 複本（`validate_r20_negative.py:204-206`）。

> 判別：**已有程式**＝上述入口全部可讀且可獨立執行；**已有效落地**＝gate 確實在 r20 產生收據（`evidence/r20/full-scope/acceptance-result.json` `ok=true, mission_accepted=true, status=FULL_SCOPE_ACCEPTED`；`evidence/r20/delivery/release-gate.json` `decision=RELEASE_GRANTED_LOCAL_TEST_ENV_ONLY, errors=[]`）。但「release gate 有檢查 r20 FSAR 驗收」**不成立**：`src/aes/release_gate_r16.py` 全檔除 `:208` 字串清單外無 `fsar`/`full-scope`/`acceptance-result` 字樣，它檢查的是 R17 證據檔與 CR/closure/installed-e2e 收據（見上表）。

### 2.2 affected-only / 收據快取 / 兩段式 gate / 失效傳播 / 增量 manifest

- **affected-only / 傳遞依賴選取（用於 oracle/測試/manifest）**：`ABSENT`。全 `src/`、`scripts/`、`.github/`、`docs/` 搜尋 `affected[-_ ]only|transitive|incremental|content[-_ ]address|receipt[_ ]cache|cache[_ ]key|skip[_ ]unchanged|two[-_ ]stage|light[_ ]gate|fast[_ ]gate` 命中僅：`full_scope.py` 的 `SCOPE_REVISION_NOT_INCREMENTAL`（是 scope 修訂版號必須遞增，`:633,1029,1036,1038,1279,1283`，與測試選取無關）、`plan_registry.py:388-497` 的 `affected_set/affected_list/unaffected_list`（見下）、`closure.py:462` 與 `purpose.py:24,33-41` 的 `affected_scope`（治理路由的阻擋範圍，非測試選取）、`governance_v1.py:385,426` 的 `affected_reqs/affected_gates/affected_workstreams`（CR 欄位）、`full_scope.py:1775-1776` 的 FSAR `affected_outcomes`（只是欄位非空檢查）。
- **唯一真實的傳遞失效實作（僅限計畫層）**：`src/aes/plan_registry.py:321-339` `_invalidated_tasks` 用 `children.setdefault(dep, set()).add(task_id)`＋BFS 求所有下游；`revise_plan`（`:342-500`）把 `affected_set` 內的 `task_results` 標 invalidated、把 `terminal_results={"APPLIED","MERGED","ACCEPTED","DONE"}` 的未受影響結果帶到新 revision（`:395-450`，註解 `EARLIEST_AFFECTED_STAGE_CLOSURE`）。`PARTIAL`：存在、被 `revise_plan` 使用，但作用對象是 task_results，不接 `oracle-lock`/full-scope gate/manifest。
- **content-addressed 收據快取**：`ABSENT`。所有 `reused: True` 來源都是「同 digest 的重複寫入請求直接回傳既有 receipt」，不是「輸入 hash 未變就跳過驗證執行」：`orchestrator.py:227`（activation 重放）、`:942`（delegation receipt 重放）、`research_adapter.py:494-496`（handoff 同 digest 重放）、`delegation.py:132-135`（delegation 重放）。`round_guard.py:280-293` 是 activation receipt 冪等。
- **兩段式 gate（輕/重）**：`ABSENT`。CI 對所有變更跑同一組固定 steps（`validate.yml:26-45`，on push main / pull_request 無 paths 條件）；repo 無輕量通道的程式或 workflow job。
- **失效傳播**：`PARTIAL`。subject_digest 是「任一檔變→整包失效」的全有全無（`full_scope_gate.py:46-68`；`full_scope.py:1532-1534`；review 綁定 `:1459-1469`）；`plan_registry` 有 task 級傳遞失效但未接驗證選取。
- **增量 manifest**：`ABSENT`。`evidence.build_manifest`（`:98-136`）每次全樹重建並把 `created_at`（`:124`）與全部 entries 寫入；無先前 manifest 比對/delta 分支；`verify_manifest` 每次全樹重算（`:235-249`）。

### 2.3 `validate_r20_negative.py` 原地覆寫 advisory 的精確行

| 行 | 內容／作用 |
|---|---|
| `validate_r20_negative.py:14-16` | `REPO = Path(__file__).resolve().parents[3]`；`R20 = REPO / "AMBP/r20"`；`OUT = R20 / "evidence/R20-NEGATIVE-TESTS.json"` ← 封存路徑 |
| `:31-33` | `_write(p, obj)`：`p.write_text(json.dumps(... sort_keys=True) + "\n", encoding="utf-8", newline="\n")` |
| `:184` | `validator = _load_validator()`（載入 `AMBP/r20/validation/validate_r20.py`，`:19-24`） |
| `:185-187` | 暫存工作目錄建在 `REPO.parent / "tmp"`，前綴 `r20neg-` |
| `:192-202` | 把 r20/r19/core/CKRS plugin-dist/zip 複製進 temp skeleton（這部分是唯讀） |
| `:204-217` | 逐 mutation 複製 skeleton→`temp/work`、應用 mutation、跑 `validator.validate(work / "AES")`（`:211`） |
| `:225-227` | 計算 `doc["receipt_digest"]`（每次以 doc 內容重算） |
| `:228` | **`_write(OUT, doc)` ← 寫回 repo 內封存路徑，覆寫已封存收據** |
| `:234` | `shutil.rmtree(base, ignore_errors=True)`（temp 有清，但封存OUT已被改寫） |

佐證（唯讀實測）：目前封存檔 `AES/AMBP/r20/evidence/R20-NEGATIVE-TESTS.json` 大小 **6947 bytes**、sha256 前 16 碼 `adb426579d7c75fe`（＝`evidence/r20/full-scope/fsar-review.json` ADV-1 文中「sealed 6947-byte receipt (sha256 adb42657…)」）；ADV-1 同文記錄「running the documented verification overwrites … with a different 6819-byte receipt. Result is still ok=true with 34/34 mutants rejected. Reviewer restored the exact sealed bytes」。
**本 lane 未執行該檔**（避免重現覆寫）。`validate_r20.py` 本體在 `__main__` 不帶 `--out` 時只 print（`:203-215`）；我已實跑 `python -B AMBP\r20\validation\validate_r20.py --root .`，exit 0、`ok=true`、`status=PASS`、`errors=[]`，跑完 `git status` 仍乾淨。`validate_r20.py` 的 `R20-MIRROR` tree digest 排除清單含 `R20-NEGATIVE-TESTS.json`（`:118-119`），所以覆寫不會被 mirror digest 抓到（與 ADV-1 相符）。

### 2.4 finding 登記冊 / lane finding 對帳

- **登記冊資料本體 EXISTS**：`AES/AMBP/r20/evidence/R20-GAP-REGISTER.json`（sha256 前 16 `e4485778e1b079fd`）：`kind=AMBP_R20_GAP_REGISTER`、`finding_count=37`、`findings[37]`，每筆欄位固定為 `id,severity,title,evidence,expected,observed,recommendation,lane,source_report,status`（無 remediation/commit/verified/closure 欄位）。severity 值不統一：`critical×2, high×19, medium×11, low×3, INFO×2`（大小寫混用、無枚举檢查）。status 37 筆全為單一字串 `REMEDIATED_OR_DISPOSITIONED_R20`。
- **與 lane 來源的對帳（本 lane 實測）**：三份來源都存在且 id 集合完全相等。
  - `research/ckrs-0.9.0-aes-fullstack-promotion-2026-12-26/lanes/lane_a_ckrs/Lane_A_Findings.json`: findings 10（LA-001..LA-010）
  - `…/lane_b_aes/Lane_B_Findings.json`: findings 15（LB-01..LB-15）
  - `…/lane_c_hygiene/Lane_C_Findings.json`: findings 12（LC-01..LC-12）
  - 合計 37；`missing_in_register=[]`、`extra_in_register=[]`（以 PowerShell 集合比對）。→ **本輪 r20 登記冊沒有丟項**（CKRS 鑑定報告第 6 項所述「53→47、9 項消失」是前段會話事件，不是 r20 repo 資料的形狀；本 lane 不對該歷史事件表態）。
- **對帳機制 ABSENT**：
  - `validate_r20.py` 全檔（1-219 行）不讀 `R20-GAP-REGISTER.json`、`R20-NEGATIVE-TESTS.json`、`R20-AUDIT-REPORT.md`、`R20-SOURCE-MANIFEST.json`。
  - 唯一讀 registration 的地方是 `src/aes/intent_audit_v1.py:347`（`destructive_gap` 需求檔清單指向 `R20-GAP-REGISTER.json`），而 `_audit_evidence_errors` 對 `destructive_gap` 只檢查 `isinstance(doc, dict) and (doc.get("findings") or doc.get("ok") is not None)`（`:242-245`）——任何非空 findings 即過，不比對 lane 數、不比對 id、不看 status。
  - `run_final_audit`（`intent_audit_v1.py:316-400`）在 `src/`、`scripts/` 無呼叫者（只有 `tests/` 與內部 `validate_final_audit_receipt`），CLI 無對應子命令（`cli.py` 只 import `loop_audit`，`:1077-1079`）。
  - 因此「lane finding 數 == 登記冊數、每筆有處置」目前靠人工，不是 gate 不變量。

### 2.5 orchestrate / jit-advance 的產物驗證、治理命令 usage 與摩擦

**CKRS 0.9 `jit-advance`（`AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/jit.py`）**
- `:309-317` 參數：`--state-file`（必要）、`--node`、`--status`、`--evidence-ref`（可重複）、`--artifact`（可重複）等。
- `--artifact`：`:396-414` 檢 `_safe_relative_ref`、reparse 點、`target.relative_to(base_dir)`、`:406-407 if not target.is_file(): raise CliError("ARTIFACT_MISSING", …)`，過關才 `sha256_bytes(target.read_bytes())` 記入 `state["artifacts"]`。→ **有驗存在且綁 hash**。
- `--evidence-ref`：`:391-393` 只 `refs.extend(ns.evidence_ref); node["evidence_refs"] = refs`；全檔再無其他地方讀 `evidence_refs`（grep 僅 `:60,67,226,391-393,459`）。→ **不驗存在**。
- `DONE` 條件：`:356-364` 只要求 `depends_on` 的前置節點 `_dep_satisfied`；`:387-388` 只把 attempts +1。→ **允許 DONE 而完全沒有 artifact/evidence-ref**（`--artifact`/`--evidence-ref` 皆為 optional，`:313,317`）。
- 其他保護存在：`REQUIRED_BASE` 不得 SKIPPED（`:339-342`）、O6 trigger 規則（`:343-351`）、O4 gap closure（`:352-355,366-385`）、budget ledger 計費與 O8 無用量拒 COMPLETE（`:416-455`）。

**AES orchestrate（`src/aes/orchestrator.py`＋`src/aes/cli.py`）**
- `verify-grant`：`:669 decision = "ALLOW" if not reasons else "DENY"`、`:708 return {… "ok": decision=="ALLOW", "exit_code": 0 if ALLOW else 2}`；CLI `:885-891` 接 `orchestrator.verify_grant`，`main` `:1102-1104` 依 `exit_code` 回傳 2。→ **DENY 有真實 exit code 2**。
- `record-result`：`:831-911` 若傳路徑則檢查檔存在（`:836-838`）並算 sha256（`:844`）；若直接傳 JSON 物件則 `canonical_digest` 後即收（`:846-850`）；要求 ticket 已 `GRANTED`（`:870-879`）。→ **不要求任何交付產物檔案存在**。
- `verify-accept`：`:1048-1090` 要求 `test_raw_ref` 檔案存在並重算 `test_raw_sha256`（`:1085-1087`）；其他必要欄位 `:1063-1067`。→ **有驗測試 raw 檔 hash**。
- `effects_v2.reconcile_effect`：`:241-262` `evidence_ref` 只做 `require_str` 非空（`:244`）後寫入 DB；**不驗檔存在**。
- `host-receipt` / `ckrs-binding` 於 activate 的硬要求：`orchestrator.py:173-188`（M3 禁 portable fallback `:176-178`；`req_host` 模式缺 host receipt 拒絕 `:179-181`；`ckrs_full` 需要 v0.5 binding `:183-188`）；host receipt 驗證 `:737-782` 要求 `LOCAL_PROCESS_PROBE` 證據與 `git`/`codex` 命令路徑。

**治理命令實際 usage（repo 證據內）**
- `evidence/r20/` 下沒有 `*.db`/`*.sqlite`/`*.sqlite3`，且 `evidence/r20` 的 json/md 無 `jit-advance|orchestrate grant|verify-grant|jit_advance` 命中（唯讀掃描）。→ 在「r20 結案收據」層 **看不到 orchestrate / jit-advance 執行痕跡**；會話層實際呼叫次數屬 L1-session lane，本 lane 判 **INCONCLUSIVE（usage）**。
- **程式層 fact**：AES 沒有任何 subprocess 呼叫 `jit-advance`/`jit-status`；`research_adapter.py:98-113` 只呼叫 CKRS `brief` 與 `jit-init`，之後 `collect_handoff` 直接讀 run_dir 檔並用 `ckrs_v050_bridge.verify_and_bind` 驗收（`:392`）。`jit-advance` 全程只能由外部代理自己跑（→ 掛載≠執行的結構位置）。

**摩擦（程式面可數）**
- `cli.py:275-367` orchestrate 共 16 個子命令（activate/next/record-event/grant/verify-grant/record-result/record-delegation/merge/verify-accept/stop/route/effect-{begin,complete,unknown,reconcile,status}），**16/16 都要求 `--state`**（`:278,290,296,302,308,316,321,325,330,335,341`）；無預設 state 路徑、無單一「跑完一輪」封裝命令。
- 多檔手工串接：`--ticket`（`verify-grant`、`grant` 等的 ticket JSON）由 `next` 的 `--out` 事後寫出（`cli.py:868-874`，`_write_out(res["ticket"], args.out)`）；`--grant`、`--acceptance`、`--reviewer`、`--host-receipt`、`--ckrs-binding` 全為外部檔案路徑；`--raw-result` 要預先準備 JSON 檔（`:315-318`）。
- 參數多且無 help 說明：例如 `effect-begin` 需 11 個必要旗標（`:343-355`），`activate` 必要 `--state --mission --mode --lanes`（`:278-283`），但 288 行 `add_argument(` 只有 3 行有 `help=`。

### 2.6 宣稱 RELEASED / ACCEPT：人工文件或 gate 自動寫入

| 宣稱／欄位 | 出處 | 誰寫入 | 判定 |
|---|---|---|---|
| `verdict: ACCEPT`（FSAR） | `evidence/r20/full-scope/fsar-review.json` | 獨立 reviewer lane 產出的輸入檔；gate 於 `full_scope.py:1446-1471` 只檢查 `verdict in ("ACCEPT","ACCEPTED","PASS")` 與 digest 鏈 | **人工/reviewer 文件**，gate 驗一致性但不產生；且獨立性欄位 `independent_context`/`isolation_mechanism` 只是自報值，gate 只排除空字串/`PROMPT_ONLY`/`SELF_DECLARED`（`:1488-1493`） |
| `status: FULL_SCOPE_ACCEPTED`、`mission_accepted: true` | `evidence/r20/full-scope/acceptance-result.json`（sha16 `3e24f05439c5392e`） | `scripts/full_scope_gate.py:235-252`（`cmd_finalize` 用 `full_scope.evaluate_mission_files` 計算後 `_write(out, result)`，預設 out＝`evidence/r20/full-scope/acceptance-result.json` `:239`；字串來自 `full_scope.py:1653`） | **gate 自動寫入**（唯一由 gate 產生 verdict 的檔） |
| `release_status: RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY` | `AMBP/r20/evidence/R20-CLOSURE-RECEIPT.json`；`README.md`、`CLOSEOUT.md`、`HANDOFF.md`、`RELEASE-v1.1.2.md`、`AGENTS.md:10` | 全 repo 搜尋未發現任何寫入 `CLOSURE-RECEIPT` 或 `CLOSEOUT.md`/`HANDOFF.md` 的程式；字串以常數/模板硬編碼於 `src/aes/__init__.py:16`、`scripts/build_gpt_release.py:72,125,159,178`、`src/aes/orchestration.py:380-381`（profile 驗值）；closure receipt 之 `ok/release_status` 被 `validate_r20.py:102-105`、`intent_audit_v1.py:325-328` 當輸入讀 | **人工/常數文件宣稱**，非 gate 產生；release gate 只產生自己的收據 JSON 決策 `RELEASE_GRANTED_LOCAL_TEST_ENV_ONLY`（`src/aes/release_gate_r16.py:431-438`），且只有 wrapper `--out` 才寫檔（`scripts/release_gate_r16.py:33-35`） |

補充：`validate_r20.py:102-105` 對 closure receipt 的檢查是「`ok is True`、`revision==REV`、`closure_of=="AMBP/r19"`」；不含任何「gate 本次新鮮驗證」證據。

### 2.7 嚴重度 / 同族熔斷 / fuzz / property 測試 / blocking 分級

- **blocking 分級是布林真值**：`full_scope.py:1478-1479 if review.get("blocking_findings"): errors.append("FSAR_BLOCKING_FINDINGS")`；`:1350-1351` 同型檢查 ledger `blocking_findings`。`review["advisory_findings"]` 在 `full_scope.py` 完全無引用（只有 `stages_v1.py:64,133` 的欄位名）。→ 無 severity/地板/自動降 advisory 的規則。
- **`validate_fsar_findings` 有程式但沒接 gate**：`src/aes/full_scope.py:1755-1789` 定義（逐 finding 檢 id/source/case/expected/actual/raw_ref/classification/repair_task_id/repair_owner/affected_outcomes/regression_case_ids、`blocking` 必須 bool、raw_ref 檔存在）；全 repo Python 檔搜 `validate_fsar_findings` 只中 `tests/test_ambp_r11_upgrade.py:628,631`（定義處以外）。→ **PARTIAL：程式存在、未進入 `evaluate_execution` 呼叫鏈**。
- **severity 僅 CR 登記冊有**：`src/aes/governance_v1.py:26`（欄位）、`:235-236`（`CR_SEVERITY_INVALID`）、`:283,412,452`（P0 處理）。FSAR 端無。
- **同族熔斷 ABSENT**：全 `src/scripts/tests/v1` 搜 `fuzz|hypothesis|property[-_ ]based|circuit[-_ ]?break|same[-_]family|severity|熔斷|同族|嚴重度` 只中 `governance_v1.py`（CR severity）、`v1_audit.py:75`（字串）、`tests/r16_contract_helpers.py:109`（CR 表頭）、`v1/tests/test_req_121_negative.py:74-75`（CR severity 測試）。唯一近親是 `round_guard.py:213-227`（`max_rounds` 1..3，`:328 if rounds_used >= max_rounds`）與 `strategies` 表（`:139-145`）——是每 mission 的輪數/策略上限，不是「同族 blocking 重現 2 輪自動升級策略」。
- **fuzz / property-based ABSENT**：`pyproject.toml:10 dependencies = []`（無 hypothesis）；repo 內無 fuzz harness。**枚舉式負向測試 EXISTS**：`validate_r20_negative.py:55-171`（34 個 hand-listed mutation，含刪 sources、改 revision、drop requirement、改 acceptance status/phase、改 CR status、改 closure/mirror/ledger/bundle/scope/oracle、tamper r19、stale label）＋`tools_v1.py:788-943` `run_anti_degradation_negatives`（`docstring: Apply deterministic in-memory mutations and assert fail-closed detection`）。`cee.py:611 random.Random(prereg["seed"])` 是 CEE 試驗抽樣不是 fuzz。

### 2.8 CKRS 0.9 evidence / knowledge `validate-ledger` / handoff 接線

- **版本/完整性釘死（EXISTS）**：
  - `AES/src/aes/ckrs_v050_bridge.py:21-22`：`CKRS_VERSION = "0.9.0"`、`CKRS_PLUGIN_TREE = "7ed12f86…"`；`:23` `REQUIRED_DONE_NODES = ("O0","O1","O2","O3","O4","O5","O7","O8")`。
  - `AMBP/r20/validation/validate_r20.py:161-170`：讀 `core/AES.lock.json` 的 `components.AES-CKRS`，要求 `product_version=="0.9.0"`、`plugin_archive_sha256` 等於 `../AES-CKRS/<plugin_archive>` 實檔 sha256、`binding_v1.ckrs_tree_digest(../AES-CKRS/plugin-dist/ckrs)==plugin_tree_sha256`。
  - `src/aes/orchestration.py:798-800`：`_validate_ckrs_binding` 要求 `plugin_binding.id=="ckrs"`、`version=="0.9.0"`、`plugin_tree_sha256==CKRS_V050_PLUGIN_TREE`。
  - 實讀：`AES-CKRS/plugin-dist/ckrs/plugin.json` version=0.9.0 / buildRevision r20-20261226（sha16 `c49a420bf1dea7be`）；`__init__.py:3 __version__="0.9.0"`（sha16 `a59eee8b65f002f0`）；`AES-CKRS` HEAD `b6f53da` tag `v0.9.0`。
- **CKRS knowledge CLI 存在但 AES 執行期不呼叫（PARTIAL）**：
  - CKRS 端：`knowledge_cli.py:326-352` `_cmd_validate_ledger`、`:463-476` 註冊 `knowledge`（說明含 `validate-ledger`/`validate-aikd`/`evidence-span`）與頂層 alias `validate-ledger`；`knowledge_v1.py` 提供 `validate_intent_ledger`（`:2157`）等。
  - AES 端：`src/aes/knowledge_v1.py:1-13` 只是 `from .child_runtime import load_ckrs_module as _load_owner_module` 後把 owner module 的公開名掛進 globals（shim，無邏輯）；全 `AES/src`+`AES/scripts` 搜 `validate-ledger|evidence-span|knowledge_v1\.` 無執行期 caller；只有 `scripts/r16_installed_only_e2e.py:205`（探針）嵌入 `ck=ckrs_runtime.knowledge_v1.validate_intent_ledger(ledger, …)`。
  - AES gate 的意圖帳本驗證是自帶 `src/aes/intent_binding_v1.py:350` `validate_intent_ledger`（被 `validate_r20.py:135-138` 呼叫），不是 CKRS knowledge ledger。
- **handoff / 研究橋（EXISTS）**：
  - `research_adapter.py:77-170` `create_request`：subprocess 呼叫 CKRS `scripts/ckrs.py brief …`（`:98-105`）與 `jit-init`（`:106-113`），驗 `brief.kind=="ResearchBrief" && status=="READY_FOR_RESEARCH"`（`:119-120`）。
  - `research_adapter.py:362-505` `collect_handoff`：`:384-387` 拒 legacy 0.6 artifacts；`:392` 呼叫 `ckrs_v050_bridge.verify_and_bind(root, mission_id, goal_digest, plan_digest)`；`:394-400` 讀 `report-audit.json`/`brief.json` 要求 `scope_id`；`:472-483` 接 PA `intent_handoff_v1` capsule 或標 `UNVERIFIED_LEGACY`。
  - `ckrs_v050_bridge.verify_and_bind`（`:291-…`）：`:402-404` 讀 `report-audit.json`/`query-summary.json`/`delivery-manifest.json`；`:487-488` 要求 `jit.kind=="OutcomeJitDag"` 且 `status=="COMPLETE"`；`:494` 逐 `REQUIRED_DONE_NODES` 檢查；`:525-533` report-audit ok、report_ref 與 manifest 一致；`:65-127` `_verify_manifest` 驗 manifest 成員 hash/路徑安全；`:128-260` `_claim_failure/_check_evidence_results` 驗 material claim 軸。→ **收據檔橋已接線，但只讀檔、不呼叫 CKRS CLI validate-ledger**。
  - CKRS 0.9 的 handoff skill 版本白名單已含 `0.9.0`：`AES-CKRS/plugin-dist/ckrs/skills/research/references/handoff/ckrs_module.py:220-225`（`supported_versions = ("0.5.2","0.6.0","0.7.0","0.8.0","0.8.1","0.9.0")`）。

### 2.9 host abstraction 對 Codex 的特定依賴

| 位置 | 依賴內容 |
|---|---|
| `src/aes/orchestration.py:142-146` | `_observe_local_processes()`：`git = _probe_command("git", ["--version"])`、`codex = _probe_command("codex", ["--version"])`、`worktree = _probe_git_worktree(...)`；`missing` 任一不可用→`observed_available=False`。 |
| `orchestration.py:171-203` | `probe_host(tools)`：`observed = _observe_local_processes()`（`:192`）；`ok = caller_tools_complete and observed_available`（`:196`）；不可用即 `status="BLOCKED_HOST_CAPABILITY"`（`:209`）與 `strict_native_claim="BLOCKED_HOST_CAPABILITY"`（`:198-199`）。→ 機器 PATH 沒有 `codex` 執行檔，host-probe 一律 fail。 |
| `orchestration.py:774-781` | `_validate_host_receipt`：`command_paths` 必須同時有非空 `git` 與 `codex` 字串，否則 `HOST_RECEIPT_INVALID: HostCapabilityReceipt 缺少 git/codex command path`。 |
| `src/aes/host_adapter.py:19-31,104-105,157-158` | raw kinds `CODEX_NATIVE_GOAL_PLAN_RAW_EXPORT`/`CODEX_NATIVE_PLAN_RAW_EXPORT`/`CODEX_NATIVE_EVENT_RAW_EXPORT`；`if obj.get("host_family") != "codex": raise AESError("RAW_EXPORT_INVALID", "host_family 必須是 codex")`（兩處）；event source interface 只允許 `codex.native.event.export.v1`。 |
| `host_adapter.py:271-290`；`cli.py:250` | `build_raw_export(..., host_version="local-codex-export-1", source_interface="codex.native.goal_plan.export.v1")`；CLI `host export-raw --host-version` 預設 `local-codex-export-1`。 |
| `src/aes/jit_v1.py:9-11,40,630,679` | docstring：「never replaces the Native Codex scheduler: Harness and Trajectory decisions must bind to `NATIVE_CODEX`」；`NATIVE_SCHEDULER_OWNER = "NATIVE_CODEX"`；`:679 or decision.get("scheduler_owner") != NATIVE_SCHEDULER_OWNER` 才進 `:630` 的 `NATIVE_SCHEDULER_OWNER` 檢查。→ 宿主無 Codex 時 JIT 契約名義上要求綁不存在的 owner。 |
| `src/aes/binding_v1.py:133-148` | `_find_cache_dir`：`cache = Path.home() / ".codex" / "plugins" / "cache"`，無 env 覆寫；找不到回 None。 |
| `src/aes/child_runtime.py:285-300` | `_cache_plugin_roots` 同樣硬寫 `Path.home()/".codex"/"plugins"/"cache"`（有 env handler 在前，`:265-282`，但 fallback 仍 Codex 目錄形狀）。 |
| `src/aes/tools_v1.py:89` | 工具表列舉 `"Native Codex": ("codex-native",)`。 |
| `tests/conftest.py:21-49`；`tests/test_cli_and_isolation.py:14` | 測試以 `fake_which`（`:34-36`）回 `{"git":"C:/fixture/bin/git.exe","codex":"C:/fixture/bin/codex.cmd"}` 與 `fake_run`（`:38-49`）模拟 codex，`autouse` 套到所有 pytest；另有 PATH shim。→ 測試綠燈不證明無 Codex 機器可跑。 |

反向缺口（同樣 important）：**repo 內沒有 host adapter 契約/對映表檔**可容納非 Codex 宿主；`core/profiles/aes-joint.json` 只有 `require_host_receipt_for_modes`、`missing_subagent_or_isolation`、`missing_native_plan`、`native_plan_e2e` 等鍵（`:48-60,106`），無 host 名稱抽象。

### 2.10 CLI `--help` / 錯誤碼 / 範例完備性

- **`--help` 可用但薄**：`build_parser`（`cli.py:152`）用 `_JsonArgumentParser(prog="aes", description="AES — Agentic Engineering Stack CLI")`（`:153`）；每層 subparser 有 `help=` 短句（例：`:275 orchestrate`、`:307 verify-grant`）。實跑 `python -B -m aes --help` exit 0、26 個主命令；`python -B -m aes orchestrate grant --help` exit 0，但只列 `--state STATE --ticket TICKET --ttl-seconds TTL_SECONDS --issuer ISSUER --out OUT`，**無任何說明文字**。
- **argument-level help 覆蓋率**：`cli.py` 共 288 行 `add_argument(`，只有 3 行有 `help=`：`:270`（`--lanes`）、`:409`（`--strict`）、`:437`（`--activation`）。無 `epilog`、無 `examples`（全檔搜 `epilog|example` 無命中）。
- **錯誤碼/exit code（有機制、無目錄）**：
  - `_JsonArgumentParser.error`（`:20-25`）→ `{"ok":false,"error":{"code":"BAD_ARGUMENTS","message":...}}`、`SystemExit(2)`。實跑 `aes orchestrate grant`（缺必要參數）→ exit **2**，`code=BAD_ARGUMENTS`；`aes nope` → exit **2**、`BAD_ARGUMENTS`。
  - `main`（`:1095-1116`）：`AESError`/`GuardError` → 印 `{"ok":false,"error":{"code":exc.code,"message":exc.message}}`、return 2（`:1110-1112`）；`result["exit_code"]` 優先（`:1102-1104`，`verify-grant DENY` 走此路）；`result.ok is False` → 1（`:1107-1108`）；其他例外 → 2（`:1113-1116`）。
  - 錯誤碼字串散落各模組（例：`RESULT_NEEDS_GRANT`、`HOST_RECEIPT_INVALID`、`ARTIFACT_MISSING`）；`README.md`/`AGENTS.md`/`docs/*.md` 搜 `error code|錯誤碼|exit code` 無錯誤碼對照表。
- **範例**：只有 README/AGENTS/HANDOFF 各一組「Verify from the canonical repo」9 行區塊（例 `README.md:49-60`、`AGENTS.md:39-51`、`HANDOFF.md:22-32`），無每個 CLI 入口的可複製最小範例、無 `--example`、無 `docs/cli-reference`。→ **PARTIAL**。

### 2.11 tests 數量與跑法（唯讀實測）

| 集合 | 檔案 | 收集數（`python -B -m pytest -p no:cacheprovider --collect-only -q`） | 備註 |
|---|---|---|---|
| `AES/tests/` | 35 個 `test_*.py`（＋`conftest.py`、`intent_fidelity_fixtures.py`、`r16_contract_helpers.py`） | **300** | `pyproject.toml:19 testpaths=["tests"]` 的預設集合 |
| `AES/v1/tests/` | 115 個 `test_*.py`（＋`intent_fidelity_e2e_support.py`） | **257** | oracle lock 87 個 test_node 全部落在這裡（`AMBP/r20/full_scope/oracle-lock.json`：26 個 `test_ambp_r16_final_audit.py`、9 個 `test_ambp_r17_validation.py`、其餘 52 個 `test_req_13x/test_req_14x/test_req_15x` 各 1） |
| 兩者合計 `v1/tests tests` | — | **557** | 文件指定跑法 |
| 不帶路徑（CI 的跑法） | — | **300** | 因 `testpaths=["tests"]`（`pyproject.toml:19`），**v1/tests 257 項不被 CI 收集** |
| CKRS `AES-CKRS/plugin-dist/ckrs/tests` | — | **73** | 另計於 CKRS plugin-dist |

- 跑法來源：`README.md:54`、`AGENTS.md:44`、`HANDOFF.md:27` 均為 `python -B -m pytest -q -p no:cacheprovider v1/tests tests`（在 `AES/` 下、`PYTHONPATH=$PWD\src`、`PYTHONDONTWRITEBYTECODE=1`、`PYTHONUTF8=1`，見 `AGENTS.md:39-41`、`README.md:49-51`）。`pyproject.toml:21 addopts = "-q -p no:cacheprovider"`（再傳 `-q -p no:cacheprovider` 為重複但無害）。
- CI：`.github/workflows/validate.yml:43 python -B -m pytest -q -p no:cacheprovider`（無路徑→只 `tests/` 300）；另 `:26 verify-manifest`、`:45 doctor`。`aes-global-p8-candidate.yml` 同型（同為 300）。
- `scripts/full_scope_gate.py:163` 另以逐 node 子行程跑 87 個 oracle node。
- **未重跑全套**（依指示唯讀不重跑）；CKRS 鑑定報告稱「AES 554 passed」與本次 **收集數** 557 不同口徑（pass vs collect，且可能不同時點），本 lane 判 `INCONCLUSIVE`，不宣稱綠燈數。`validate_r20.py` 已實跑 PASS（§2.3）。

---

## 3. 鏈路觀察（與鑑定報告交叉後，新增或需修正的實作事實）

1. **gate 覆蓋不對稱（比報告更細）**
   - `src/aes/release_gate_r16.py` 不讀 `evidence/r20/full-scope/fsar-review.json`、`acceptance-result.json`、`ledger.json`（全檔僅 `:208` 有一個 `"full-scope"` 字串在 15 軸清單）。release gate 全綠不直接證明 r20 FSAR 驗收存在。
   - `validate_r20.py` 不讀 `R20-GAP-REGISTER.json`、`R20-NEGATIVE-TESTS.json`（該檔被 mirror tree digest 排除 `:118-119`）、`R20-AUDIT-REPORT.md`。
   - `full_scope.validate_fsar_findings`（`:1755-1789`）與 `intent_audit_v1.run_final_audit`（`:316-400`）在 `src/`/`scripts/` 無生產呼叫者（前者僅 tests；後者僅 tests `v1/tests/test_ambp_r16_final_audit.py:13,33,250`）。
2. **CI 覆蓋缺口**：CI 不帶路徑→只收 tests/ 的 300 項（300/557，約 54%），v1/tests 的 257 項（約 46%）未跑。任何只依 CI 的變更都繞過 v1/tests 257 項（其中包含 oracle 87 節點所在檔）。
3. **跨 repo sibling 硬耦合**：`validate_r20.py:126-130` 把 `repo/src` 與 `repo.parent/"AES-PA-ASES/src"` 插入 `sys.path`；`validate_r20_negative.py:175-183` 同樣插入並 `import pa_ases.compiler_v1`。r20 validator 不能在單獨 clone（無 sibling）下跑。
4. **硬編碼本機憑證路徑**：`scripts/secret_scan.py:19 TOKEN_PATH = Path(r"C:\Projects\Agent_Workspace\API KEY\GITHUB-REPO_SHW097-4.txt")`；本機以外執行 `exact_token_check` 會變 `TOKEN_UNAVAILABLE` 而 `ok=False`（`:123`）→ 掃描器是機器綁定的。
5. **安裝快照對齊（抽驗全等）**：`codex-local-plugins/fullstack-v112-20261226/aes/runtime` 對 repo `AES/`：`src/aes` 51/51、`scripts` 32/32、`AMBP/r20` 62/62 檔 sha256 全等；`plugin.json` version 1.1.2 / buildRevision r20-20261226；`ckrs/plugin.json` 0.9.0 / c49a420b…。安裝快照不含 `tests/`（`runtime/tests` 不存在）。
6. **ADV-1 的程式根因就是單一常數**：把 `OUT`（`:16`）改成 `--out` 參數（預設 temp）＋把 temp 路徑從 `detail` 去除即可同時解決「覆寫封存」與「不可重現」；目前 `:212-216` 的 `detail` 會把例外訊息（可能含 temp 絕對路徑）寫進 receipt。
7. **r20 `R20-SELF-CHECK` 與實際相符**：`r20_tree_file_count=59` = 我們的 62 檔減去 tree digest 排除的 3 檔（`MIRROR-SYNC.json`、`R20-SELF-CHECK.json`、`R20-NEGATIVE-TESTS.json`，`validate_r20.py:118-119`）。
8. **`AMBP/r20/evidence/R20-AUDIT-REPORT.md` 自稱 37 findings（lanes A/B/C）**，與 register 一致；但 report 的 15 軸覆蓋字串檢查只存在 `release_gate_r16._validate_r17_evidence:205-210`（對象是 R17-AUDIT-REPORT）與 `intent_audit_v1:301-304`（無 caller），沒有對 R20-AUDIT-REPORT 的等價 gate。
9. **文件微漂移**：`AGENTS.md:46` 的歷史驗證命令寫 `AMBP\r19\validation\validate_r17.py`，`README.md:56` 寫 `validate_r19.py`；兩個檔都存在（`AMBP/r19/validation/` 內 `validate_r17.py` 83,673 B、`validate_r19.py` 9,085 B），但同一份「documented verification」在兩份文件指向不同檔名，新 session 照抄哪一份會得到不同輸出（前者自述 `expected historical error_count=78`）。

---

## 4. 對應「工程收斂」的唯讀介面點（供主代理規劃用；本 lane 不改碼）

| 收斂方向（鑑定報告 Wave） | 現有程式接點（精確位置） | 目前狀態 |
|---|---|---|
| Wave 1 證據失效傳播 / affected-only | 選取入口只有 `full_scope_gate.cmd_run`（`:117-225`）的 `oracle["cases"]` 迴圈與 `subject_digest`（`:46-68`）；依賴關係資料在 `AMBP/r20/full_scope/oracle-lock.json` 的 case→outcome、`AMBP/r20/dag.tsv`／`sources.json` 的 dag depends_on；`plan_registry._invalidated_tasks`（`:321-339`）已有 BFS 可重用 | ABSENT（無選取層） |
| Wave 1 收據 content-addressed cache | 收據都帶 `contract_digest`/`receipt_digest`（`full_scope.seal:277`、`validate_r20._digest:32-34`、`R20-NEGATIVE-TESTS.json` `receipt_digest`），但無 cache index／key 正規化 | ABSENT |
| Wave 1 兩段式 gate | `.github/workflows/validate.yml`（單一 job 全 steps）+ `AGENTS.md:25` 無條件重跑政策 | ABSENT |
| Wave 0 validator 唯讀化（ADV-1） | `validate_r20_negative.py:16` `OUT`、`:31-33` `_write`、`:212-216` detail、`:228` `_write(OUT, doc)` | EXISTS（就是病灶） |
| Wave 2 同族熔斷 | `round_guard.py:213-227`（max_rounds 1..3）、`:328-329`、策略表 `:139-145`；無 family 概念 | ABSENT（僅每 mission 輪數） |
| Wave 2 嚴重度地板 | FSAR 只看 `blocking_findings` 真值（`full_scope.py:1478-1479`）；`validate_fsar_findings.blocking` bool 檢查（`:1783-1784`）未接線 | ABSENT |
| Wave 2 fuzz/property | 無；枚舉在 `validate_r20_negative.py:55-171`、`tools_v1.py:788-943` | ABSENT |
| Wave 3 宣稱由 gate 產生 | gate 唯一自動寫的宣稱是 `acceptance-result.json`（`full_scope_gate.py:239-252`）；其餘 RELEASED 字串在 `__init__.py:16`、`build_gpt_release.py:125/159/178`、文件 | PARTIAL |
| Wave 3 登記冊對帳 | `R20-GAP-REGISTER.json`（37 筆，fields 無 remediation 憑證）；無 gate 讀它；`intent_audit_v1:242-245` 形狀檢查且 `run_final_audit` 無 caller | PARTIAL |
| 鏈路 2 CLI 自解釋 | `cli.py:152-153`（description only）、3/288 `help=`、`README.md:49-60` 單一範例區塊 | PARTIAL |
| 鏈路 5 治理產物綁定 | CKRS `jit.py:406-407`（artifact 有驗存在+hash）；`jit.py:391-393`（evidence-ref 沒驗）；`jit.py:356-364`（DONE 無產物要求）；AES `orchestrator.py:831-911`（record-result 不要求產物） | PARTIAL |
| 宿主去 Codex 形狀 | `orchestration.py:142-146,192-196,774-781`；`host_adapter.py:104-105,157-158`；`jit_v1.py:40,679`；`binding_v1.py:134`；`child_runtime.py:286` | EXISTS（多點） |

---

## 5. 限制

- 未重跑全套 pytest（依指示）；「557」是 `--collect-only -q` 收集數，不是 pass 數；報告的「554 passed」`INCONCLUSIVE`。
- 未執行 `validate_r20_negative.py`（會覆寫封存收據，屬破壞性）；只做程式閱讀＋封存檔尺寸/sha256 量測。
- 未重跑 `full_scope_gate.py`、`release_gate_r16.py`、`secret_scan.py`、`verify_manifest`（會寫收據或耗時）；相關數字引自 repo 封存收據並標明。唯一實跑 gate 是唯讀的 `validate_r20.py --root .`（PASS）與 `aes --help`／錯誤 exit code 量測（皆未寫檔）。
- 會話層實際呼叫比例（orchestrate/jit-advance 實際 usage 次數、牆鐘）不在 L2 授權範圍，由 L1-session lane 提供；本 lane 對 usage 僅依 repo 檔案事實判 `INCONCLUSIVE`。
- 「已有效落地」僅以程式接線與可讀收據判定，未做行為實驗（如刻意構造無 codex PATH 的環境執行 host-probe）。
- 所有行號對應 `HEAD 037a561`；安裝快照抽驗相等但不代表我們比對了全部語料（tokens 外的 gpt-upgrade/evidence 大字節未逐一比對）。

---

## 附錄：主要檔案 sha256 前 16 碼（完整值可用 `Get-FileHash` 重算；source_map.json 逐條附）

| 檔案 | sha256_16 | 檔案 | sha256_16 |
|---|---|---|---|
| `AES/AGENTS.md` | `069bad3802257ab9` | `AES/src/aes/full_scope.py` | `4710d8ae7ca21363` |
| `AES/HANDOFF.md` | `77501ee683dcbfd6` | `AES/src/aes/release_gate_r16.py` | `a1aebe0690f94ccd` |
| `AES/README.md` | `7425afcb19f0ce82` | `AES/src/aes/orchestrator.py` | `eca1c95c80c6fb68` |
| `AES/CLOSEOUT.md` | `0511fc2bf8d17261` | `AES/src/aes/orchestration.py` | `84b05080f0ec3253` |
| `AES/pyproject.toml` | `3220ba97be7b2811` | `AES/src/aes/jit_v1.py` | `4556e3d1cd168dca` |
| `AES/.github/workflows/validate.yml` | `404ebe478de14d18` | `AES/src/aes/host_adapter.py` | `e58299107209c007` |
| `AES/scripts/full_scope_gate.py` | `192147146a6a44ba` | `AES/src/aes/cli.py` | `55839ee299dc7be6` |
| `AES/scripts/release_gate_r16.py` | `c5f5d8044f895099` | `AES/src/aes/evidence.py` | `df68ce0f1f1e6e59` |
| `AES/scripts/secret_scan.py` | `68b9494c9d7e0fe3` | `AES/src/aes/research_adapter.py` | `3a46feb08f1fef9a` |
| `AES/AMBP/r20/validation/validate_r20.py` | `5525f0edd3ffc73e` | `AES/src/aes/ckrs_v050_bridge.py` | `45477a016d2a56da` |
| `AES/AMBP/r20/validation/validate_r20_negative.py` | `6790f4670bc65e57` | `AES/src/aes/plan_registry.py` | `113294233a071ad0` |
| `AES/AMBP/r20/evidence/R20-NEGATIVE-TESTS.json` | `adb426579d7c75fe` | `AES/src/aes/intent_audit_v1.py` | `0418d0fd4c04ee8d` |
| `AES/AMBP/r20/evidence/R20-SELF-CHECK.json` | `e2f2014bb871e88e` | `AES/src/aes/binding_v1.py` | `5364d9845a849316` |
| `AES/AMBP/r20/evidence/R20-GAP-REGISTER.json` | `e4485778e1b079fd` | `AES/src/aes/child_runtime.py` | `a6e25162b5518746` |
| `AES/AMBP/r20/evidence/R20-CLOSURE-RECEIPT.json` | `8e387954b797fe5e` | `AES/src/aes/tools_v1.py` | `62e8d4f1392db736` |
| `AES/AMBP/r20/evidence/R20-AUDIT-REPORT.md` | `7e6168a157d2cda8` | `AES/src/aes/knowledge_v1.py` | `e4df54d6cfe03f10` |
| `AES/AMBP/r20/evidence/INTENT-LEDGER.json` | `9d4d2bf9bd1d6a23` | `AES/src/aes/effects_v2.py` | `34ea098f39cfdc30` |
| `AES/evidence/r20/full-scope/fsar-review.json` | `49b669e6cb7a53d0` | `AES/src/aes/stages_v1.py` | `24e26e3d0a57ee4d` |
| `AES/evidence/r20/full-scope/acceptance-result.json` | `3e24f05439c5392e` | `AES/src/aes/__init__.py` | `23fd40f4e1a0dcfe` |
| `AES/evidence/r20/full-scope/ledger.json` | `2e479b72605963fd` | `AES/src/aes/evidence_v1.py` | `832a66fa8b98e541` |
| `AES/evidence/r20/full-scope/binding.json` | `16f12f339fcd68de` | `AES/evidence/r20/security/secret-scan.json` | `91ee180ecc8b40d2` |
| `AES/evidence/r20/full-scope/run-summary.json` | `474b5da121a0543a` | `AES/evidence/r20/delivery/release-gate.json` | `af8c847cbba7d3ba` |
| `AES/evidence/r20/installed-e2e/summary.json` | `dd4bcc88230072d7` | `AES/DELIVERY-MANIFEST.json` | `53c5d61f129cab39` |
| `AES/core/AES.lock.json` | `7ad5934bb2e96f67` | `AES/core/profiles/aes-joint.json` | `3642f6a25888b402` |
| `AES/plugin-dist/aes/plugin.json` | `b6c0ce531f772948` | `AES-CKRS/plugin-dist/ckrs/plugin.json` | `c49a420bf1dea7be` |
| `AES-CKRS/…/ckrs_runtime/jit.py` | `222589fd24582a02` | `AES-CKRS/…/ckrs_runtime/knowledge_cli.py` | `7fc38c2ca7866e4d` |
| `AES-CKRS/…/ckrs_runtime/knowledge_v1.py` | `c9cb109121e72a29` | `AES-CKRS/…/ckrs_runtime/builtin.py` | `d4b982ed92906272` |
| `AES-CKRS/…/ckrs_runtime/artifacts.py` | `85870cb1090a4c10` | `AES-CKRS/…/ckrs_runtime/audit.py` | `c7e092d94a9007c5` |
| `AES-CKRS/…/handoff/ckrs_module.py` | `1356af651e56bc03` | `AES/AMBP/r20/full_scope/oracle-lock.json` | `9c998b0b2ee5d59b` |
| `AES/AMBP/r20/full_scope/scope.json` | `200ebb2145eb0860` | `AES/evidence/r20/full-scope/snapshot-MANIFEST.json` | `cae599e42d2d0cae` |
