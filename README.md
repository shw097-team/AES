# CKRS (working title) — Composable Knowledge & Research Stack

**公開工程交付｜CKRS-AMBP-COMPILATION｜2026-12-14**

> 名稱候選：Owner 提議的完整英文為 *Composable Deep Research & Knowledge Retrieval Stack*；
> 本 Repo 使用 `Composable Knowledge & Research Stack` 作 **working title**，正式名稱／版本／ID 待 Owner 採納（DEC10／CR03）。

本 Repo 是 CKRS 的 **AMBP 編制候選**：把設計藍圖物化為唯一 OpenSpec、32 條行為需求、
C01–C10 施工 DAG、64 個正負驗收案例、PA-ASES native Bundle、來源／決策／CR 追溯與研究證據。

> **狀態**：`PRIVATE_CANDIDATE / COMPILATION_COMPLETE`
> 本 Repo **沒有** CKRS 產品程式、沒有安裝 CKRS plugin、沒有執行 C01–C10、
> 沒有宣稱 G05–G08 或正式發布。Bundle 的 `scope_state=OPEN` 是機械編譯狀態，
> **不是** Owner 對產品施工的授權。
> **施工閘門**：[`CONSTRUCTION-GATE.md`](CONSTRUCTION-GATE.md)／[`construction-gate.json`](construction-gate.json)
> 為 `HOLD`、`execute_allowed=false`；它 override 機械 `OPEN`。
> **交付身分**：Git tag `ambp-2026.12.14-r1`；content commit `c53a96a`。

## 快速導覽

| 目的 | 路徑 |
|---|---|
| 主藍圖（公開去敏投影） | [`MASTER-BLUEPRINT.md`](MASTER-BLUEPRINT.md)、[`MASTER-BLUEPRINT-PROVENANCE.md`](MASTER-BLUEPRINT-PROVENANCE.md) |
| 唯一行為規格（32 REQ） | [`openspec/changes/build-ckrs/specs/`](openspec/changes/build-ckrs/specs/) |
| 施工任務與依賴 | [`openspec/changes/build-ckrs/tasks.md`](openspec/changes/build-ckrs/tasks.md)、[`dag.tsv`](dag.tsv) |
| 驗收 exact set（64 案） | [`cases/cases.tsv`](cases/cases.tsv)、[`cases/expected-case-ids.json`](cases/expected-case-ids.json) |
| 架構與契約 | [`packs/03-architecture-contracts.md`](packs/03-architecture-contracts.md) |
| 來源清冊／DISCOVERY／決策 | [`sources/`](sources/) |
| CR 與剩餘風險 | [`sources/CR-register.md`](sources/CR-register.md) |
| 研究與工具鏈 | [`research/`](research/)、[`evidence/tool-baseline.json`](evidence/tool-baseline.json) |
| 接續入口 | [`BOOTSTRAP-START.md`](BOOTSTRAP-START.md)、[`RESUME.md`](RESUME.md)、[`STATUS.md`](STATUS.md) |
| 本次結案 | [`CLOSEOUT.md`](CLOSEOUT.md) |
| 下一 Session 交接 | [`HANDOFF.md`](HANDOFF.md) |
| 檔案層級與 digest | [`MANIFEST.json`](MANIFEST.json) |
| native Bundle | [`bundle/`](bundle/) |
| 驗證讀回 | [`evidence/`](evidence/) |

## 產品定位（一句話）

CKRS 是獨立的 Composable Knowledge & Research Stack：以 Native Codex 為唯一通用宿主，
組合既有研究／檢索／文件／專業工具，主動發現已授權來源、取得可定位證據、處理反證，
交付研究報告／知識 note／RCA／改善提案；PA-ASES 是建造工具與可選協作者，不是 Runtime 依賴。

## 本次實際跑過的閘門

```text
私有 master SHA-256        9e845cc8...38eb94（與 EP 基線一致）
公開 redacted master SHA  見 VERSION.json（digest 不同，不可互換）
FAR 4 ZIP CRC                 4/4 OK
preflight                     32 REQ / 10 Task / 64 Case / 18 attachments -> STRUCTURAL_PASS_ONLY
openspec validate build-ckrs  -> valid (strict)
pa_ases compile               -> bundle (6 files)
pa_ases bundle-info           -> same bundle_digest
pa_ases import --candidate    -> isolated candidate root (formal=false)
verify_ambp.py                -> PASS（獨立重算所有 digest 與分母）
```

Bundle 身分：

| 欄位 | 值 |
|---|---|
| mission_id | `CKRS-NATIVE-CONSTRUCTION` |
| revision | `2026.12.14-ckrs-1` |
| bundle_digest | `9d746a446440a6bf35c4557212d385ecc72d9fab7bb7849b0734598b89d3589a` |
| content_digest | `a301f7d7bbe7a9d5aed520dfe293ffbb27a73b3e41e524a4b6a0bec3d3e7dc66` |
| scope_state | `OPEN`（機械編譯；非施工授權） |
| 施工閘門 | `HOLD`／`execute_allowed=false` |

## 目錄

```text
MASTER-BLUEPRINT.md       r1 設計候選的公開去敏投影（私有原件另存）
MASTER-BLUEPRINT-PROVENANCE.md  公私 digest 與移除範圍
CONSTRUCTION-GATE.md      施工閘門（HOLD；override 機械 OPEN）
construction-gate.json    同上，機器可讀
BOOTSTRAP-START.md        乾淨 Session 的開工／邊界
RESUME.md                 接續點與下一 READY
STATUS.md                 完成／未完成
CLOSEOUT.md               本次結案
HANDOFF.md                下一 Session 交接
MANIFEST.json             主用／舊版／候選證據／公開層
VERSION.json              版本、digest、工具基線
dag.tsv                   C01–C10 DAG（鏡像 bundle/dag.tsv）
packs/                    四 PACK 鏡像（與 bundle 逐 byte 相同）
bundle/                   PA-ASES native Bundle（權威）
evidence/candidate-import/  candidate import 讀回（formal: false；證據層）
openspec/                 唯一 OpenSpec change: build-ckrs
sources/                  sources.json、清冊、DISCOVERY、decisions、traceability、CR
cases/                    64 案、expected set、verification plan
research/                 深研、知識堆疊、宿主／工具鏈研究
evidence/                 工具基線、validate、compile/import、self-check、gates、public readback
support/                  preflight 與 self-check 腳本
```

## 如何接續

1. 讀 `BOOTSTRAP-START.md` 與 `STATUS.md`。
2. 跑 `openspec validate build-ckrs --strict`、`python support/verify_ambp.py`。
3. 依 Owner 指令三選一：採納規格／施工 C01／補研究；不得把本 Bundle 當產品 activation。
4. 行為與任務只改 `openspec/changes/build-ckrs/`；PACK 與 DAG 是投影，不平行修改。
5. 需求增加走 CR；DAG／HOLD／來源變更走完整新 COMPILE，保留舊 digest。

## 公開範圍與限制

- **不包含**：FAR 原始 ZIP、完整對話匯出、逐字 Owner prompt、U1/U2 決策全文、憑證、私有路徑、PA-ASES 私有資料、holdout、未授權素材。公開 master 已移除 §8.7 與附錄 A–C。
- **未驗證**：Hyperresearch、QMD、Docling、RAGFlow、last30days、ARIS、Context7、Firecrawl；
  真 RLM／真背景／Windows 相容／Hook scope；完整三通道研究。
- **不是**：正式採納、產品完工、G05–G08 PASS、獨立正式資格。
- **License**：PENDING；未由 Codex 自行選定。見 [`LICENSE-PENDING.md`](LICENSE-PENDING.md)。

## 來源與權威

最新 Owner 明示 > 仍有效的 U1/U2 原始意圖 > 合法採納的 CKRS 規格 > r1 與其他研究。
AI 建議、研究子代理備忘與外部工具文件均為 SUPPORT，不升為 Owner 明示。
本 Repo 的規格投影以 `openspec/changes/build-ckrs/` 為唯一 SSOT；`MASTER-BLUEPRINT.md`
是該版的閱讀投影，兩者不一致時暫停採用並修正。
