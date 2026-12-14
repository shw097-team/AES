# MASTER-BLUEPRINT 公開投影 provenance

本 Repo 的 `MASTER-BLUEPRINT.md` **不是**私有原件，而是其公開去敏投影。

| 身分 | SHA-256 | 位置 |
|---|---|---|
| 私有原件（r1 完整設計候選） | `9e845cc8e2dfb26e2dc58116527241a4a5ec0edae136791936435a477c38eb94` | 私有 AMBP（不進 Git） |
| 公開投影（本 Repo） | 見 `VERSION.json` → `blueprint.public_sha256` | `MASTER-BLUEPRINT.md` |

## 公開投影保留

- §0–§7：閱讀、權威、RCA、產品意圖、研究、整合方案、32 條需求、施工／驗收、風險與 CR。
- §8.1–§8.6：machine summary、change plan、checkrun、DAG、expected-case-ids、cases.tsv。
- 附錄 D：本次機械自檢摘要。
- §1 的來源角色表與短引句（非全文）。

## 公開投影移除

- §8.7 `sources.candidate.json`：含逐字 Owner prompt 與 U1/U2 決策全文；本 Mission 也不使用它作編譯輸入。
- 附錄 A–C：歷史矩陣明細與全量 ZIP 成員清冊；保留在私有原件。

## 使用規則

- 不得用公開投影的 digest 冒充私有原件，也不得把兩者互換。
- 需要完整 §8.7／附錄 A–C 時，回到私有 AMBP；不得從本 Repo 反推或重建私人原文。
- 行為規格仍以 `openspec/changes/build-ckrs/` 為唯一 SSOT；本檔只是閱讀投影。
