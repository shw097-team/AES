# CR Register（現行 r5 與歷史附錄）

原始 16 條 CR 見 MASTER-BLUEPRINT §7。本表只記本輪處置，不刪原 CR。

分層：`施工前提`（阻 C01 前必須成立）、`切片前提`（只阻該 capability）、`發布前提`（不阻施工）、`歷史`。

| CR | 分層 | r2 狀態 | 處置／剩餘 |
|---|---|---|---|
| CR01 | 施工前提 | RESOLVED | Codex 0.164.0、pa-ases 0.1.0、OpenSpec 2.0.0、Git 2.53.0 已讀回；gh 未安裝，交付用受控 Git。 |
| CR02 | 施工前提 | RESOLVED | Owner 本輪授權修補／採納／正式匯入／公開 Repo；不含產品完工宣稱。 |
| CR03 | 施工前提 | RESOLVED-FOR-CONSTRUCTION | OpenSpec r2 已凍結；delegated approval＋subject＋formal root 同件；產品 C01–C10 未跑。 |
| CR04 | 切片前提 | SLICE-PENDING | Hyperresearch v0.13.3 未安裝；C05 先做隔離 Hook/Vault/resume PoC。不阻 C01。 |
| CR05 | 施工前提（安全） | RETAINED | U1 GET-only／無憑證／30s／256KB／allowed roots 保留；auth/POST/Write specialist 未批一律 SKIPPED。 |
| CR06 | 切片前提 | SLICE-PENDING | QMD v2.9.0／Docling v2.159.0 未安裝；C03 PoC。 |
| CR07 | 切片前提 | SLICE-PENDING | 無既有 RAGFlow endpoint/ACL；C04 需實際 read-only 接線。 |
| CR08 | 切片前提 | SLICE-PENDING | RLM provider 未接；C05 需 recursive trace/sandbox/cap；分塊不算。 |
| CR09 | 切片前提 | SLICE-PENDING | 真背景/長程未證；C05/C10。 |
| CR10 | 切片前提 | SLICE-PENDING | last30days/ARIS/Context7/Firecrawl 未驗；逐項 U1 gate。 |
| CR11 | 發布前提 | PENDING | license/NOTICE 與 CKRS manifest 合法封裝；不阻 C01 walking skeleton。 |
| CR12 | 發布前提 | NOT_APPLICABLE | 無產品正式發布權面；不阻 C01–C10 施工，不得宣正式發布。 |
| CR13 | 歷史 | PARTIAL | 已核 bytes/hash 與核心原意；未逐字審計 2,176 原件。 |
| CR14 | 施工前提 | CLOSED | native compile／bundle-info／formal import／self-check／negative tests 真跑。 |
| CR15 | 歷史 | NOT_RUN | Dogfood 非本輪 Gate。 |
| CR16 | 歷史 | UNKNOWN | 舊 FAR 資格不繼承。 |

## 判定

- 施工前提：CR01/02/03/05/14 已成立（CR05 為保留限制，不是缺件）。
- 切片前提只影響該 capability，不阻 C01。
- 發布前提（CR11/CR12）保持，不宣產品正式發布。

## r3 JIT 微重構（2026-12-16）

- CR03：`RESOLVED`（r3）；OpenSpec revision `2026.12.16-r3` 已凍結；delegated approval ＋subject ＋ formal root `ckrs-ambp-2026.12.16-r3` 同件；r3 產品 C01–C10 尚未施工。
- CR05：`RETAINED-CORE + R3-TARGETED-AMENDMENT`；U1 GET-only／無 credential／30s／256KB／SSRF 與 redirect 限制不變；Web 網域 Tier-1 官方標準域預准、Tier-2 JIT 單次授權（TTL＋範圍）、Tier-3 拒絕，依 Owner 2026-12-16 JIT 微重構指示納入 r3；auth／POST／write 通道維持 SKIPPED。
- CR04/06/07/08/09/10/11/12：狀態不變（各切片前提與發布前提仍按原表）。

## r4 完整檢查修補（2026-12-16）

- CR03：`RESOLVED`（r4）；OpenSpec revision `2026.12.16-r4` 已凍結；formal root `ckrs-ambp-2026.12.16-r4`、approval/owner grant r4、snapshot r4 同件；r4 產品 C01–C10 尚未施工。
- CR06：QMD 2.9.0 已以 cache 安裝（`CKRS_QMD_BIN`／`CKRS_QMD_NODE`；不在 PATH）並在 v0.2.2 接線（`qmd-doctor READY`、13/13 HIT）；Docling 本體仍未安裝（成熟等效 parser／OCR AVAILABLE_CONFIGURED）；QMD lazy doctor／15s fallback 與 Tier 分層屬 r3/r4 藍圖，r4 產品尚未施工。
- CR05：`RETAINED-CORE + R3/R4-TARGETED-AMENDMENT`（U1 GET-only／無憑證／30s／256KB／SSRF 不變；Tier-1 預准／Tier-2 JIT 單次授權／Tier-3 拒絕，Tier-1/Tier-2 為 REQ-24 事前核准例外；auth/POST/write 維持 SKIPPED）。
- CR04/07/08/09/10：切片前提（非 AMBP blocking；gate `blocking=[]`）。
- r4 對齊：sources.json 契約（四軸／composite cache key／三層收據／alternate）、pins.json、tooling 43 列、traceability 全列 N9/N10、sources registry N9/N10；X1–X3 為歷史 provenance 非 AMBP blocker。

## r5 升級修補（2026-12-17）

- CR03：`RESOLVED`（r5）；OpenSpec revision `2026.12.17-r5`、formal root `ckrs-ambp-2026.12.17-r5`、approval／owner grant／snapshot r5 同件；r5 產品 C01–C10 尚未施工。
- CR05：`RETAINED-CORE + R3/R4/R5-TARGETED-AMENDMENT`；U1 GET-only／無憑證／30s／256KiB／SSRF／redirect 不變；Tier-1 僅 Owner 經 CR05／allowlist registry 維護，JIT 僅 Tier-2 單次 TTL＋範圍；平台 `browser.search/open` 餵入只記 `OPERATOR_FED_NOT_DIRECT_FETCH`，CKRS 不自直連、不加逐網域 direct 核准卡、不充 direct HIT／PASS；auth／POST／write 仍 SKIPPED。
- CR04／06／07／08／09／10／11／12：狀態不變；tooling 45 列（原 43 列具名＋r5 登錄 evaluation-only `ckrs-research-eval` 與 prototype-only `web-muse JIT+ profile`），不新增 Runtime／產品依賴；QMD 2.9.0 cache 已接線、Docling 本體未安裝／mature equivalent AVAILABLE_CONFIGURED。
- r5 對齊：5 條既有 REQ、10 個 cases expected、2 條新契約（Research evaluation／Operator-fed intake）＋既有契約附錄、DEC15、N11／W16／W17 來源與反向追溯、PACK 由 PA-ASES 重編、bundle 同 digest。
