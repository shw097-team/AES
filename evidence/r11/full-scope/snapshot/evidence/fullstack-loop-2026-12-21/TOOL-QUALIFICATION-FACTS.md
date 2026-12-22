# External Tool Qualification Facts（2026-12-21）

> 本輪僅唯讀探測；不安裝、不下載、不改 PATH／cache。Owner 已裁定外部獨立評測不做、所有外部項目非阻斷。

模型：**Named → Selected → Qualified → Active**。未取得 per-tool Owner grant 者僅記 Named／候選，`auto_install=false`。

| 工具 | 角色 | 本輪觀測 | SBB 狀態 | Owner grant | auto_install | 主要缺口 |
|---|---|---|---|---|---|---|
| `gh` CLI | GitHub API 便利工具；CKRS 有 git/HTTPS fallback | MISSING（PATH 無；未見版本 pin） | Named／候選 | 無 | false | smoke/exit、auth scope、版本 pin |
| `actionlint` | Actions workflow 靜態語法 | MISSING（PATH 無） | Named only | 無 | false | registry、pin、license、smoke/exit |
| `zizmor` | Actions 安全靜態分析 | MISSING（PATH 無） | Named only | 無 | false | registry、pin、license、smoke/exit、雙來源 |
| OpenSSF Scorecard | repo 安全姿態 advisory | MISSING；registry pin `v5.7.0`／`315fcf48…`、Apache-2.0 | 候選 | 無 | false | 未實際執行 smoke/exit；不得當 release gate |
| Promptfoo | LLM／skill／CEE 評測 runner 候選 | MISSING；registry pin `0.128.0`／`aa42098f…`、MIT | 候選 | 無 | false | Node／provider／成本／資料流未證；且 Owner 不做外部評測 |
| Inspect AI | 複雜 agent／研究評測候選 | MISSING（PATH／Python 套件均無） | Named only | 無 | false | 無正式 pin／license／registry；不做外部評測 |
| Docling | 複雜文件 parser 候選 | 未安裝；候選 `v2.159.0`／`03cdaad…`、MIT | 候選；目前採 mature equivalent | 無 | false | 無本體 smoke；先以既有 parser/OCR 為準 |
| MarkItDown | 文件轉 Markdown 降級 fallback | MISSING；候選 `v0.1.10`／`3ad018d…`、MIT | 未採用 | 無 | false | 無 smoke；可能遺失 locator／有外送風險 |
| QMD | 本地 hybrid retrieval；CKRS 已接線 | **READY**；`2.9.0 (aa247d0)`；`qmd-doctor READY`、models 3/3 | CKRS wired scope 可用 | 既有 wired scope；非全域 Active | false（不重裝） | doctor 只驗模型檔名存在、非 digest；中文／GPU／隔離 PoC 未全面證 |

## 本輪證據

- `Get-Command` 對 `gh`、`actionlint`、`zizmor`、`scorecard`、`promptfoo`、`inspect`、`inspect-ai`、`docling`、`markitdown`、`qmd` 均不在 PATH。
- `CKRS_QMD_BIN`／`CKRS_QMD_NODE` 已設定且檔案存在；`qmd --version` → `2.9.0 (aa247d0)`；`ckrs.py qmd-doctor` → `ready=true`、`status=READY`、models 3/3。
- Python `importlib.metadata`：`docling`、`docling-core`、`markitdown`、`inspect-ai` 均未安裝。
- npm global prefix 未見 `promptfoo`、`inspect-ai`。

## 邊界

- 不自動安裝任何工具、不下載模型、不修改 Codex plugin cache／marketplace。
- 外部評測與外部蓋章均為 Owner 裁定的非阻斷項目，本輪不嘗試關閉。
- 所有工具仍不得作為 required check、release gate 或正式資格宣稱，除既有 QMD wired scope 外均非 Active。

