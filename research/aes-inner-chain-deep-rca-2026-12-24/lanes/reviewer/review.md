# T07 Fresh Adversarial Review — AES 全棧內鏈深度 RCA

**Review verdict:** `ACCEPT`  
**Blocking findings:** `0`  
**Nonblocking corrections:** `6`  
**Claim ceiling:** `TEST_ENV_ONLY`；`host_authenticity_verified=false`

## 1. 裁決

主裁決 `QUALIFIED_YES` 可以被證據支持，且沒有把三個容易混淆的命題混為一談：

1. **歷史 child 確有實質升級**：CKRS `v0.5.0`／`v0.6.0`、FDE `v0.1.1`、Compiler/FDE `v0.4.0/0.2.0` 有 wired runtime code、tests、release receipts，不能說全程只有版號。
2. **v1 S0 的窄化是真的**：AES `328e0e7` 的 6 個 HIGH-confidence domain modules 共 2,488 LOC、67 top-level funcs、81 total funcs、5 classes，child static imports = 0；child 仍停在 CKRS `1323841`／PA `cca5fbe` 的舊 tracked baseline，0.7.0/0.5.0/0.4.0 只有 dirty 版本/WIP 與重封。
3. **S1 是真位置修正，但不是獨立新能力或根因全清**：AES `a02ddca` 將六個模組降為 6×11 LOC facade，child 新增 2,544 LOC（其中六個 domain 2,488 LOC 幾乎逐字搬移，另有 `assure_v1` 51 LOC 抽出與 `v1_common` 5 LOC glue）；child CLI 未消費新 v1 modules、PA plugin ZIP 無 Python runtime、cache 仍可回退到舊 CKRS 0.6.0、canonical AMBP scope/CR/mirror 未更新、child git remote refs 未推送。

因此 `ACCEPT`：判斷兼顧歷史真升級、S0 窄化與 S1 有限改善，沒有 S1 回寫 S0、沒有否認 child 歷史成果、也沒有把 S1 當成完整閉環。下列均為精確性修正，不改變主裁決或 P0/P1 結論。

## 2. Blocking

無。

主報告中的關鍵量化與出缺陷判斷可由證據原件直接重算或直接 probe 支持；未見會推翻裁決、顛倒 S0/S1 時序、捏造 receipt、或把測試失敗當綠燈的 blocking 錯誤。

## 3. Nonblocking corrections

### NB-01 `cee_v1` 的 992 是 physical lines，不是 LOC

主報告 §1.2 與 §3.2 P1-4 把 `cee_v1.py` 寫成「992 LOC」。ownership lane 的 `module_table_s0_s1.txt` 與 `module_metrics_s0_s1.json` 顯示：

- `cee_v1.py`: **917 LOC / 992 total lines**。

建議兩處改為「`cee_v1.py` 917 LOC（992 lines）」。不影響 ownership 判定。

### NB-02 PA v1 modules 的 production import 敘述需補上 `assure.py` 例外

主報告 §1.2 的「PA v1 模組只被 tests/AES facade 消費」略去 `src/pa_ases/assure.py:429` 的 production re-export：

```text
from .assure_v1 import (ANSI_RE, SUMMARYISH_RE, SUMMARY_RE,
                        _undecorate, pytest_summary_allowed)
```

主報告 P1-1 已用「`assure.py` 僅 re-export」限定，故結論仍成立；建議在前文同步寫成「除 `assure.py` 的 re-export 外，其餘 v1 modules 只被 tests/AES facade import，舊 CLI/chain 仍走舊模組」。

### NB-03 `current-plugin-mount.json` 是 cutoff 後的檔案系統快照，不應稱作官方 live mount 證明

`snapshot-baseline.json.captured_at_utc = 02:18:28Z`，但 `current-plugin-mount.json.captured_at_utc = 02:19:50.987Z`，且該檔只列 marketplace、cache 目錄、file count 與 manifest hash，不是 `codex plugin list/add` 的 live loader 讀回；sessions lane 明載 02:15 前後官方 `codex plugin list` 曾 exit 1，且新 cache 建立於 02:19:20Z、晚於 02:18 cutoff。

建議將「Current mounted plugin」改成「Current host cache／filesystem snapshot（02:19:50Z，post-cutoff）」並註明它只用於目前檔案狀態與非 workspace probe，不能倒算為 02:15 結案會話的安裝成果。非 blocking，因 P0 的 runtime missing probe 直接指向同一新 cache 且不依賴官方表單。

### NB-04 補入 CKRS 0.7.0 套件內部 `__version__` metadata 漂移

CKRS v0.7.0 的 `plugin.json` 為 `0.7.0`，但 `plugin-dist/ckrs/scripts/ckrs_runtime/__init__.py` 的 `__version__` 仍是 `0.6.0`。這不推翻 0.7.0 library/tag/receipt，但屬 S1 的 metadata 一致性缺口，宜在 P1-3 或 P2 加一行。

### NB-05 補入 PA receipt raw hash 的 CRLF/LF 驗證 caveat

Compiler/FDE version lane 發現 receipt 的 `raw_sha256`／`raw_bytes` 對應 Windows CRLF 工作檔，而 committed git blob 是 LF，不能直接未正規化比 hash。例如 0.5.0/0.4.0 claimed raw 89656817…/935 bytes，committed LF blob 為 d5b72ea0…/923 bytes。所有 runtime/ZIP/plugin manifest hash 仍一致，非 falsification；建議寫入 §7 limitations 或 P2 驗證器正規化要求。

### NB-06 量化表用字區分 LOC 與 total lines

Compiler/FDE 段落多處同時出現 LOC 與 physical lines。主報告在 §2.2/§2.3 已明確寫「total lines」或「1,284 total lines／1,191 LOC」，但跨表引用時消費者仍可能把 1,539 lines 當成 1,539 LOC。建議在表下加一句固定口徑：`LOC = 非空非註解行；child_v1 的 1,539 為 total lines，其中 LOC 為 1,484；總 child 增量 LOC 2,544`。

> 註：1,539 = 237+244+630+78+282+60+8 physical lines；其中六個 PA v1 modules 與 assure、common 的 LOC 為 212+220+535+72+258+51+5 = 1,353，另 `compiler.py` 6 與 `assure.py` 10 使 PA runtime LOC 增量為 1,369；CKRS 新增 runtime LOC 為 1,191。主報告的「child 新增 runtime LOC 2,544」是 domain/files 的 LOC 合計（1,191+1,297+51+5），不含 `compiler.py/assure.py` 的 16 LOC glue。

## 4. Fresh verification of quantities

以下數字已直接核對 lane matrix/嚴選 JSON，並用 git object／raw module metrics 抽查，均吻合主裁決：

| 指標 | Verified value | 核對來源 |
|---|---:|---|
| AES S0 `src/aes` | 43 files / 18,694 LOC / 555 total funcs | `module_table_s0_s1.txt`；`module_metrics_s0_s1.json` |
| AES S1 `src/aes` | 44 files / 16,427 LOC / 482 total funcs（−2,267，−12.13%） | 同上 |
| S0 6 HIGH domain modules | 2,488 LOC / 67 top / 81 total / 5 classes / child static imports 0 | 同上 |
| S1 6 HIGH facades | 6×11 = 66 LOC / 0 funcs / 0 classes（−2,422，−97.35%） | 同上；git `a02ddca` |
| S1 child added LOC | 2,544 = CKRS 1,191 + PA v1 1,297 + assure_v1 51 + v1_common 5 | `child_v1_metrics.json` |
| Relocation fidelity | knowledge_v1 差 line 1；sbb_v1 byte-identical；其餘四個 domain 各差 2 行 | git show + local SHA compare |
| `knowledge_v1.py` | AES S0 SHA 103f264b…；CKRS 8fed28d0…；1,284 lines / 1,191 LOC | `child_v1_metrics.json`；git |
| CKRS v0.7.0 | commit 7104d26 / tag v0.7.0；25 files +3,342/−1,600；runtime importer 0（test import 除外） | `ckrs-versions/report.md` §4.6；git grep |
| PA 0.5.0/0.4.0 | commit 6333584；35 files +1,833/−27；CLI 仍 import old `oirp/compiler/deliver/rca/gate/assure` | `compiler-fde-versions/report.md` §2.3；git grep |
| CKRS historical runtime | 0.5.0 9 files +2,229/−109；0.5.1 5 files +320/−4；0.5.2 2 files +4/−4；0.6.0 8 files +2,692/−309 | git numstat 直接重算 |
| Compiler/FDE historical runtime | Compiler 0.3.5 runtime 0；FDE 0.1.1 +436/−18；0.4.0/0.2.0 total 45 files +3,756/−120 | `compiler-fde-versions/report.md` §2 |
| AES commits | S0 328e0e7；S1 tag v1.0.0→a02ddca；main 6d38d96 | git rev-parse/show |

## 5. Residual P0/P1 evidence audit

所有主報告列出的 P0/P1 residual 均有直接 code/probe/檔案證據，非只靠版本號或間接推論：

1. **P0-1 PA runtime missing** — ZIP 實查：Compiler ZIP 8 files、FDE ZIP 10 files，均 0 個 `.py`；`aes-current-v100-20261224` cache 的 PA plugin 目錄同樣 8/10 檔、0 `.py`。ownership probe `p4_new_cache_nonworkspace_cwd` 以新 cache AES runtime 作 `PYTHONPATH`、cwd=`C:\Users\user`，得到 `AES-PA-ASES`：`CHILD_RUNTIME_MISSING`（`aes.oirp_v1`、`aes.trust_anchors`）。符合證據，不是環境偶發解讀。
2. **P0-2 stale cache precedence** — `src/aes/child_runtime.py` 的 cache fallback 使用 `sorted(cache.glob("*/ckrs/*"), reverse=True)`；probe `p7` 實際列出 `ckrs-local/ckrs/0.6.0`、`aes-fullstack-v100/ckrs/0.7.0`、`aes-current-v100-20261224/ckrs/0.7.0`，p4 回報 `ckrs_root = ckrs-local\ckrs\0.6.0` 並使 `aes.knowledge_v1` 報 `CHILD_RUNTIME_LOAD_FAILED:AES-CKRS`。符合證據。
3. **P1-1 child CLI 兩套模型** — `git grep` 直接顯示 CKRS `builtin.py` 仍 import `aikd/artifacts/audit/jit`；`knowledge_v1` 唯一 importer 是 `test_knowledge_v1.py:11`。PA `cli.py` 仍 import `compiler.py`、`deliver.py`、`gate.py`、`assure.py`，`chain.py` 使用 `compiler/deliver/assure`；`assure.py:429` 只 re-export `assure_v1`。符合證據。
4. **P1-2 canonical governance unchanged** — 直接讀現行 `AES/AMBP/dag.tsv:139-150`：T138–T149 write_scope 仍含 `src/aes; AES-PA-ASES; AES-CKRS; tests; plugin-dist; release`；`:187-198` CORE 仍只給 `src/aes/...`；全表無 `v1/tests` scope。`AES/AMBP/governance/CR-REGISTER.tsv` CR-V1-07/08/09/10/11/15 的 closure evidence 仍指 `src/aes/*_v1.py` 與 AES tests；root README 宣稱 CLOSED 而 r14 README 仍稱 runtime 未實作。符合證據。
5. **P1-3 remote publication unverified** — 兩個 child repo 的 `git remote -v` 為空；sessions redacted evidence `01a2a379#o7140` 的 `ls-remote` 仍見 child remote refs CKRS `1323841`、PA `cca5fbe`（非 7104d26/6333584），02:10–02:15 未見 child push 命令。將它列為 UNVERIFIED／未閉合是正確的，不應被 AES Release 18 assets 替代。
6. **P1-4/5 unresolved boundary and S0 docs** — `cee_v1` 917 LOC、`jit_v1/prefab_v1` 1,315 LOC 留在 AES；ownership lane 實查 S0 docs 未更新及 `binding_v1` 仍硬編舊 cache／檢舊 runtime file。作為 P1 或 P2 呈現合理；只需修正 NB-01/NB-04/NB-05 的口徑。

## 6. Checked locators

已檢查的主要檔案（皆唯讀）：

- `research/aes-inner-chain-deep-rca-2026-12-24/GOAL.md`, `PLAN.md`, `TASKS.md`
- `research/aes-inner-chain-deep-rca-2026-12-24/deliverable/AES_INNER_CHAIN_DEEP_RCA.md` §1–§8
- `research/aes-inner-chain-deep-rca-2026-12-24/evidence/{crosswalk.json,snapshot-baseline.json,current-plugin-mount.json}`
- `research/aes-inner-chain-deep-rca-2026-12-24/lanes/ckrs-versions/{matrix.json,report.md}` §3–§6；`evidence/raw/{versions_computed.json,cache_drift.json,pytest_knowledge_v1_rerun.txt}`
- `research/aes-inner-chain-deep-rca-2026-12-24/lanes/compiler-fde-versions/{matrix.json,report.md}` §0–§6；`evidence/{git_versions.json,artifact_verification.json,pytest-v1-full-rerun.txt,pytest-v1-ownership-targeted.txt}`
- `research/aes-inner-chain-deep-rca-2026-12-24/lanes/aes-ownership/{matrix.json,report.md}` §2–§10；`evidence/{module_table_s0_s1.txt,module_metrics_s0_s1.json,child_v1_metrics.json,alignment_audit.json,cache_receipt_crosscheck.json,child_duplicate_scan.json,raw/probes/probe_results.json}`
- `research/aes-inner-chain-deep-rca-2026-12-24/lanes/sessions-intent/{report.md,feature-crosswalk.json,timeline-addendum.md}`；`evidence/selected-session-evidence-redacted.txt`（`01a2a379#o7140`、`#o7156`、`#o7217`、`#o7239`、`#o7246`）
- `research/aes-v1.0.0-release-2026-12-24/RCA-OWNERSHIP.md`（僅作 candidate；F1–F6 與 S1 事實另由 git/current state 重驗）
- 唯讀產品：`AES` commits `328e0e7`, `a02ddca`, `6d38d96`；`AES-CKRS` tag `v0.5.0`–`v0.7.0`, HEAD `7104d26`；`AES-PA-ASES` tags `0.3.5/0.4.0/0.5.0`、`0.1.1/0.2.0/0.4.0`, HEAD `6333584`
- 唯讀治理：`AES/AMBP/dag.tsv:139-150,187-209`；`AES/AMBP/governance/CR-REGISTER.tsv`；`AES/AMBP/r14/README.md`；`AES/AMBP/README.md`

## 7. Limits

- 本 review 沒有重跑 AES/PA/CKRS 全套 pytest；接受主報告對 receipt 的引用與 lane 已記錄的 targeted rerun，並保留其 `TEST_ENV_ONLY` 上限。
- 本 review 沒有變更任何產品 repo、cache、tag、remote 或 session 檔；只寫 `lanes/reviewer/`。
- 未進行 live Codex 官方 plugin add/mount；因此以 host cache filesystem state 與直接 Python import probe 的證據邊界為準。

