# CR Register（r2 施工視角）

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
