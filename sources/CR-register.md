# CR Register（本次編制視角）

原始 16 條 CR 見 MASTER-BLUEPRINT §7。本表只記本次 Mission 的處置，不刪原 CR。

| CR | 本次狀態 | 處置／剩餘 |
|---|---|---|
| CR01 | PARTIAL | 已讀回 Codex 0.164.0、pa-ases 0.1.0、OpenSpec 2.0.0、Git 2.53.0；gh 未安裝，改用受控 PowerShell／Git。 |
| CR02 | RESOLVED-FOR-COMPILATION | 本輪 Owner 授權編制、W 寫入與公開 Repo；不含產品施工。 |
| CR03 | PARTIAL | build-ckrs change 已物化並 strict validate；Owner 採納／批准仍 pending。Bundle target 是交付 baseline（shw097-team/CKRS），CKRS 產品 repo/target 仍缺。 |
| CR04 | OPEN | Hyperresearch 未安裝、未實測；深研能力保持 HOLD。 |
| CR05 | OPEN（安全） | U1 公開 web 限制保留；未證通道 SKIPPED。 |
| CR06 | OPEN | QMD/Docling 未安裝；文件能力候選。 |
| CR07 | OPEN | 無既有 RAGFlow endpoint／ACL 可讀回。 |
| CR08 | OPEN | 無真 RLM provider；不以分塊冒充。 |
| CR09 | PARTIAL | 宿主背景能力未證；只承諾同步可恢復。 |
| CR10 | OPEN | last30days/ARIS/Context7/Firecrawl 未驗。 |
| CR11 | PARTIAL | manifest 候選格式已物化；license/NOTICE 待 Owner 批准。 |
| CR12 | HOLD | 無正式發布權面；維持 PRIVATE_CANDIDATE／TEST_ENV_ONLY。 |
| CR13 | PARTIAL | 已核 bytes/hash 與核心原意；未逐字審計 2,176 原件。 |
| CR14 | CLOSED-FOR-COMPILATION | 本次真跑 OpenSpec validate、native compile、bundle-info、candidate import。 |
| CR15 | NOT_RUN | Dogfood 非本次 Gate。 |
| CR16 | UNKNOWN | 舊 FAR 歷史資格不繼承。 |

## 本次不封閉（產品施工）

C01–C10、G05–G08、正式 activation 與獨立資格均不在本 Mission；不得以本 Bundle 宣產品合格。
