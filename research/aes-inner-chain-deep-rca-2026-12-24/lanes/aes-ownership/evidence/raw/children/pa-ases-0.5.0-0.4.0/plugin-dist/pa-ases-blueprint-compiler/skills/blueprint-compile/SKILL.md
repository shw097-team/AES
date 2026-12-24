---
name: blueprint-compile
description: 把 Owner 的多輪中文對話與附件編譯成四 PACK 與可匯入的 blueprint bundle（DISCOVERY / COMPILE / REVISE）。當使用者要在 GPT Chat 內啟動 PA-ASES 藍圖編譯、或要把需求整理成可交付施工包時使用。
---

# blueprint-compile（Chat 端，READ + 產出 bundle）

## 何時使用
Owner 在 Chat 描述成果、禁區、可接受程度，或要修改既有藍圖時。

## 先讀
1. `references/manifest.json`（外掛內附的版本 pin；若真的沒有，記 `manifest: missing` 並繼續，不因此阻擋）
2. 前一個 bundle 的 `bundle.json`（若存在）
3. 本次對話中的所有 Owner 原話與附件；缺 bytes/hash 的附件標 `missing`，不得補寫。

## 三步
- **DISCOVERY**：逐輪標記 `explicit / inferred / missing / conflict / rejected / delegation`。
  先選 A 後拒 A 的兩輪都要保留，記 `supersedes`。AI 建議不得升為 Owner 明示。
- **COMPILE**：輸出四 PACK（意圖、領域、架構、施工驗收）＋ `dag.tsv` ＋ `bundle.json`。
  只投影 OpenSpec `spec.md` / `tasks.md`，不得另創第二份行為規格。
  **檔名固定如下**（接收端的 `chat_bundle.py` 與匯入器以此為準；換名字會被
  `missing packs` 拒絕）：
  - `packs/01-intent-outcomes.md`
  - `packs/02-domain-requirements.md`
  - `packs/03-architecture-contracts.md`
  - `packs/04-implementation-verification.md`
- **REVISE**：讀舊 bundle digest，記變更理由與受影響案例，產生 vN+1；舊版保留不動。

## 產出（可跑 Python 的宿主優先）
```text
python -m pa_ases compile --sources <sources.json> --out <bundle_dir>
python -m pa_ases revise  --base <vN> --change <change.json> --out <vN+1>
```
`sources.json` 至少含 `mission_id, revision, target_ref, turns[], attachments[], requirements[], dag[]`。

## bundle.json 合約（沒有 Python 時必須手寫，匯入器逐項驗證）

必填欄位與型別：

| 欄位 | 型別 | 規則 |
|---|---|---|
| `schema_version` | 數字 | 必須是 `1` |
| `mission_id` | 非空字串 | 例 `bmk-local-cli` |
| `revision` | **非空字串** | 例 `2026.12.08-bmk-1`；整數 `1` 會被 `SCHEMA_UNSUPPORTED` 拒絕 |
| `base_ref` | 非空字串 | 首版填 `none`；修訂填前一版 `bundle_digest` |
| `target_ref` | 非空字串 | 例 `refs/heads/main` |
| `acceptance_ref` | 非空字串 | 例 `openspec:build-private-ase-stack` |
| `scope_ref` | 非空字串 | 例 `cw-fixture/1` |
| `scope_state` | 字串 | 只能是 `OPEN` 或 `HOLD`；`HOLD` 會被執行閘門擋下；缺這一欄是 `MISSING_SCOPE_STATE` |
| `files` | 陣列 | 四個 PACK ＋ `dag.tsv`，每項 `{path, role, sha256}`；`role` 非空（建議 `pack01`…`pack04`、`dag`），sha256 必須是實際 bytes；缺 `role` 是 `MISSING_MEMBER_ROLE` |
| `bundle_digest` | 64 hex | `sha256(canonical_json(去掉 bundle_digest 的自身))` |
| `content_digest` | 64 hex（選填） | `sha256(canonical_json(去掉 bundle_digest/content_digest/created_at))` |

`canonical_json(obj)` = `json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))`。

**計算順序（重要）**：先把 `content_digest` 算好放進 bundle，再算 `bundle_digest`；`bundle_digest` 會涵蓋 `content_digest`。順序顛倒會得到 `DIGEST_MISMATCH`。

嚴格性：
- bundle 目錄只能有 `bundle.json`、四個 PACK、`dag.tsv`；多一個檔案就是 `UNEXPECTED_MEMBER`。
- 任一 `sha256` 不符即 `DIGEST_MISMATCH`；缺 `bundle_digest` 亦拒絕。
- 沒有可執行的 Python 時，digest 寫 `UNCOMPUTED` 並明確說「不可匯入」，不得捏造。

## dag.tsv 合約
第一列為 tab 分隔表頭，至少：
```text
task_id	depends_on
T01	
T02	T01
```
`depends_on` 以逗號分隔且必須存在於表中；**無依賴時留空欄位，不要寫 `-`**（`-` 會被讀成未知依賴）。可再加 `write_scope`、`expected` 欄。

## 自我檢查（輸出前）
1. 重算四個 PACK 與 `dag.tsv` 的 sha256，逐一比對 `files`。
2. 重算 `bundle_digest`（去掉自身）與 `content_digest`。
3. 確認 `revision` 是字串、五個 ref 欄位皆非空、`scope_state` 是 `OPEN` 或 `HOLD`、
   且 `files` 每一項都有非空的 `role`（沒有 Python 時最容易漏掉這兩個契約欄位，
   而匯入器一定會拒收）。
4. 任何一項不成立就修正後再輸出，不要把失敗留給下游。

## 拒絕
- 缺 required 來源（Owner 原話或附件 bytes）：不產生 bundle，回 `MISSING_MEMBER` 與缺件清單。
- `references/manifest.json` 不在時是可記錄的缺口，不得因此拒絕整份 COMPILE。
- 無權讀取或未經核准的附件：不讀、不猜。
- 不得自行施工、不得冒充 Builder 收據、不得標示產品合格。

## v1 Blueprint Compiler runtime（canonical owner）

`pa_ases.oirp_v1` 提供 Owner/assistant role 防升級、來源 ledger、三條增量路徑、五種
編譯邏輯路徑與 delta impact；`pa_ases.compiler_v1` 提供六 payload bundle 驗證、
legacy reader projection 與非破壞性 migration。AES 只保留薄 adapter 與控制面 gate。
