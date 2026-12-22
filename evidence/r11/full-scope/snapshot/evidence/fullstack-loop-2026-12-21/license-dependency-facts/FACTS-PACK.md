# License & Dependency Facts Pack（2026-12-21）

> 工程事實整理，不是法律意見。Owner 已裁定「先維持現狀（全部權利保留）」；以下僅記錄現況、依賴與缺口，**不改動既有 LICENSE／NOTICE／release authorized files**。

## 1. 授權文件現況

| 元件 | 版本 | 現況 |
|---|---|---|
| AES | `0.6.0`，AMBP `2026.12.21-r7` | `AES/LICENSE-PENDING.md`：`All rights reserved`；未選定開源授權；無獨立 `LICENSE`／`NOTICE` 檔 |
| AES-CKRS | plugin `0.5.1` | `AES-CKRS/LICENSE-PENDING.md`：原創內容保留一切權利；`NOTICE.md` 記錄第三方素材與 ARIS 改寫來源 |
| AES-PA-ASES | product `0.1.0`／core `core/2026.12.07-r1`；plugin `0.3.5`／`0.1.1` | `LICENSE`：`PA-ASES Private Product License (v1)`，僅限 Owner 私人裝置使用，禁止 publish／redistribute／sublicense／sell／提供第三方；`NOTICE` 宣告 Python runtime 僅標準庫 |

## 2. Python runtime／測試／建置依賴（實測）

| 歸屬 | 依賴 | 型態 | 實測版本與 metadata 授權 | 狀態 |
|---|---|---|---|---|
| AES | Python | host runtime | 本機 `3.11.9`；`requires-python >=3.11` | 主機 runtime |
| AES | `setuptools>=68` | build-only | 本機 `84.0.0`；MIT | 已宣告 |
| AES | `pytest` | dev/test-only | 本機 `9.1.1`；MIT | 未在 pyproject 宣告 |
| CKRS | Python `>=3.11` | host runtime | 主 Python `3.11.9`；成熟 parser Python `3.12.14` | split-runtime |
| CKRS | `pytest` | dev/test-only | `9.1.1`；MIT | 已宣告 |
| CKRS | `jsonschema` | dev/test-only | `4.26.0`；MIT | 已宣告 |
| CKRS | **`defusedxml`** | **實際 runtime import** | `0.7.1`；PSFL／PSF metadata | **未列入 `dependencies.json`** |
| CKRS optional | `pdfplumber` | parser | `0.11.9`；MIT metadata | 已宣告 |
| CKRS optional | `pypdfium2` | parser | `5.14.0`；BSD-3-Clause／Apache-2.0／dependency licenses（複合） | 已宣告；完整第三方條款未盤清 |
| CKRS optional | `python-docx` | parser | `1.2.0`；MIT | 已宣告 |
| CKRS optional | `openpyxl` | parser | `3.1.5`；MIT | 已宣告 |
| CKRS optional | `python-pptx` | parser | `1.0.2`；MIT | 已宣告 |
| CKRS optional | `Pillow` | parser | `12.3.0`；MIT-CMU metadata | 已宣告 |
| PA | Python／stdlib | runtime | `pyproject` dependencies `[]`；產品 Python package 無第三方 runtime requirements | 已宣告 |
| PA | `pytest>=8` | dev/test-only | 本機 `9.1.1`；MIT | 已宣告 |
| PA | `setuptools>=68` | build-only | 本機 `84.0.0`；MIT | 已宣告 |

成熟 parser runtime 觀察到之遞移套件包含 `pdfminer.six`、`lxml`、`et_xmlfile`、`XlsxWriter`、`typing_extensions`、`cryptography`、`cffi`、`pycparser`、`charset-normalizer` 等；repo 未逐項列管／pin，不能宣稱已完成完整授權審查。

## 3. 外部工具／宿主依賴

| 元件 | 用途／狀態 | 授權狀態 |
|---|---|---|
| `ripgrep` | CKRS `knowledge-search` 嘗試呼叫，無 rg 有 Python lexical fallback；未內嵌 | `dependencies.json` 宣告 Unlicense；二進位條款未獨立核對 |
| QMD | `@tobilu/qmd` `2.9.0`，外部 `CKRS_QMD_BIN`／`CKRS_QMD_NODE`；未內嵌 | package metadata／LICENSE 為 MIT |
| Node.js | QMD 執行宿主，本機 `v24.19.0` | repo 未記錄 → `UNKNOWN` |
| PowerShell／Windows OCR | CKRS PDF OCR adapter 呼叫 | Windows／微軟平台條款；未散布 |
| Codex host | 必要宿主，CLI `0.164.0` | CKRS ledger 記 CLI Apache-2.0；hosted features 依服務條款 |
| Git | AES worktree、PA doctor/host probe；本機 `2.53.0.windows.1` | `sources/pins.json` 記 GPL-2.0；外部工具、未內嵌 |
| `httpx` | `dependencies.json` 宣稱已 wired，但三 repo 無 `import httpx`／實際呼叫；真正 HTTP 使用 stdlib | 本機雖有 `0.28.1` BSD-3-Clause，**不應列為實際 runtime 依賴** |

未安裝／未內嵌候選：Docling、MarkItDown、Hyperresearch、RLM、last30days、ARIS runtime、PaperQA2、Context7、Firecrawl、RAGFlow、Promptfoo、Scorecard 等；不得寫成已整合 runtime。

## 4. 主要 findings（不改既有釋出）

1. 四個 release ZIP 均未含完整 repo-level `LICENSE`／`NOTICE`；CKRS ZIP 僅含 `ARIS-LICENSE.txt`。
2. PA Private License 禁止對第三方 publish／redistribute；「供外部 AI／工程團隊參照」不得由本 session 解釋為再散布授權。
3. CKRS `defusedxml` 為實際 runtime import 但未宣告；`httpx` 宣告與實作矛盾；缺可重現 lockfile。
4. 測試 fixtures（DOCX／PPTX／XLSX／PDF）provenance 與 QMD 模型權重授權目前 `UNKNOWN`。
5. 抵減項：ARIS 改寫段附 MIT 條款與來源 commit；AES／PA 產品 code 未發現未宣告第三方 Python import 或 vendored 二進位／字型／模型。

## 5. Owner 決策與非阻斷邊界

- Owner 2026-12-21：先維持現狀（全部權利保留），本項目列非阻斷。
- 不改 `LICENSE-PENDING.md`／`LICENSE`／`NOTICE`、不重新打包或替換既有 release ZIP。
- 所有 `UNKNOWN` 保持 `UNKNOWN`；不補造授權事實。

