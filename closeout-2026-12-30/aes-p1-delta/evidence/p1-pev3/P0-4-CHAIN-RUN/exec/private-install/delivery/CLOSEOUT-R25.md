# CLOSEOUT · R25（2026-12-08）

## 1. 本輪判定

- W0 施工接管讀回：**PASS**。
- 產品正式資格：**未達** `PRODUCT_QUALIFIED → DELIVERED → CLOSED`。
- 正式 verdict 不變：226/291（run 47958454241）；v34b `78f34ea` 仍為已受保護資格、未升格的候選。
- JQ 五維仍 **NOT_PASS**；tasks.md 仍 0/12（退出觀測 9/12，適用案例未獨立裁定）。

## 2. W0 讀回（實際值）

| 項目 | 結果 |
|---|---|
| 控制包 r3 | `bbbde6b9…` 與 ACTIVE 記錄相符 |
| AMBP 主用 | `2026.12.08-local.5-step0a` |
| canonical spec | `7e647814…` |
| manifest | 158/158 files，bytes＋SHA-256 全符 |
| root 投影 | spec/design/PACK03/PACK04/manifest/approval 與 revision 同 hash |
| 舊 local.4 | 只在 archive 與全量備份 |
| Writer／lock／UNKNOWN | 無常駐 Writer、無 git lock、無未決外部效果 |
| 基線 | pytest 71（0 fail／1 skip）；status CONSISTENT 0；verify_all PASS 6 ran；raw MATCH 226/226 |

證據：`evidence/W0-READBACK-2026-12-08.json`、`evidence/VERIFY-ALL-W0.json`、`evidence/RAW-RECOMPARE-W0.json`。

## 3. 本輪新增工程

### A08 根因

- 原始 local.4 正文 ZIP 內已是 `b2/READINESS.md` 3658 bytes／`b305fcff…`，而同一封裝的 `b2/manifest.json` 宣告 3595／`b0790608…`。
- 因此是**原始 B2 封裝的自我索引過期**，不是工作副本漂移、不是 STEP 0A 造成；受保護 runner 只消費 manifest 的 exact/oracle 等 digest，不讀 READINESS 的 `files` 項。
- 未改原 manifest；正式 errata／再准入仍待原 CR/ADR 與有權批准，A08 維持 HOLD。

證據：`evidence/A08-READINESS-ROOT-CAUSE-2026-12-08.json`。

### Codex 宿主讀回

- fde-stack：host 0.1.0 與 dist 0.1.0，8 個內容檔全同；差異只有 host 自動生成的 `.codex-plugin/plugin.json`。
- blueprint compiler：host 0.3.0、dist 0.1.0；skill 正規化後語意相同，host 多 `agents/openai.yaml`，plugin.json 只差版本。**同版交付仍有版本落差，列為 finding。**
- Chat／Work 真宿主未由本 Session 操作，維持 LIMITED。

證據：`evidence/CODEX-HOST-READBACK-2026-12-08.json`。

### 新專案縱貫（本地可觀測）

- 以 Chat Workflow fixture `cw-fixture/1` 產生 sources，使用真 `pa_ases compile` 產生四 PACK＋bundle：
  - bundle digest `1f743c3b74a9af8d4dfd1aa27ec4e779dad36f7f312a62daf52f0afee5cb6a7e`
  - content digest `5bf6ea0c…`
- `pa_ases import` 在全新 root 通過，dag T01–T03 PENDING。
- Codex Native Builder 依 PACK 實作 `bmk`（stdlib＋SQLite），3/3 驗收測試 PASS；空 DB export `[]`，重複 URL 回同 id，list 依建立順序。

證據：`evidence/NEW-PROJECT-BMK-R25.json`、`projection/session/r25-cw-bmk/`。

## 4. 公開 checkpoint

本輪新增可公開證據、新專案程式與測試已推進到 `session-2026-12-07-product`（PR #8）。推送前掃描秘密／私料／絕對個人路徑，遠端讀回後才記 PUSHED。

## 5. 仍存 HOLD

| ID | 未成立條件 |
|---|---|
| A05 | 真正隔離的管理 principal、正式 promotion、`pa-ase/qualified` Required Check |
| A08 | 原 CR/ADR 的 errata 批准與再准入 |
| JQ | OVE 獨立量測／五維合取簽署 |
| 六十五項 | 逐案獨立裁定；Maker 不得自核 |
| Chat／Work | 真宿主安裝、trigger、使用與回復（Owner 操作） |
| tasks 0/12 | 適用案例未獨立裁定，不得以退出觀測代替 |
| Plugin 版本 | Chat compiler host 0.3.0 vs product dist 0.1.0，需受控重建／再交付 |

## 6. 下一安全 READY

1. 由有權管理面處理 A05／A08；Maker 只提供候選與讀回。
2. Owner 在 Chat／Work 以同一 fixture 執行真功能測試並回傳 bundle/state。
3. 獨立簽署者完成 OVE 與 JQ 五維。
4. 以同一 bundle 與新專案證據補充 W3／B4 的可消費綁定。
5. 受控重建 plugin 0.3.0 與 core baseline 更新（若批准）。

## R25 FINAL PRODUCT-SCOPE QUALIFICATION（2026-12-09）
- candidate-r25-flat @ 4765ad1；受保護 run 48105580467 attempt 1，scope product-r25-vnext，verdict PASS。
- product_subject.required=true、ok=true、required_checks_ok=true，226 案 0 rejected；JQ J1–J4 全 true，J5 待獨立簽署。
- 真修補：package lock 改 LF 正規化（修 SRC05:T14）、扁平候選排除 projection token/secret 檔名（修 T05/G6）、保留凍結 core/2026.12.07-r1、baseline 更新 local.5-step0a、compiler plugin 0.3.0。
- 仍未完成：六十五項未裁定責任（226 之外）、J5、Chat/Work 真宿主、required check 部署與正式 promotion。



## R25 TaskRef 最終資格（2026-12-09）
- candidate-r25-vnext @ c86e658；受保護 run 48105580467 attempt 1，scope product-r25-vnext，verdict PASS。
- product_subject.required=true、ok=true、required_checks_ok=true，226 案 0 rejected；JQ J1–J4 true，J5 待簽署。
- 新接縫：`pa_ases execute --registry` 讓新專案 TaskRef 執行，bmk bundle T01–T03 APPLIED，A1–A3 3/3 PASS。
- 仍未完成：六十五項獨立裁定、J5、Chat/Work 真宿主、required check 與正式 promotion。


## R25 vN→vN+1 完成（2026-12-09）
- vN c86e658 已私裝（dist_digest 4a1324…）；由其安裝入口執行 self-update TaskRef DAG，產生 vN+1 5a4fa07。
- 新行為：`pa_ases bundle-info --bundle <dir>`；vN 不存在此命令，vN+1 可輸出 mission/revision/digest/file_count。
- vN+1 受保護 run 48105580467（scope product-r25-vnext）PASS：226 案、product_subject required/ok/required_checks_ok 全 true、0 rejected；J1–J4 true。
- 證據：B5-SELFHOST-VNEXT-R25.json、QUALIFICATION-R25-VNEXT-FINAL.json。
- 仍未完成：J5 簽署、六十五項裁定、Chat/Work 真宿主、required check 與正式 promotion。
