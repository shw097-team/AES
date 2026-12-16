# License / NOTICE — PENDING (CR11)

本交付由 Codex Maker 產生；**沒有**由 Codex 自行選擇或宣稱 CKRS 產品本身或未指定第三方內容的開源授權。r1 §7 CR11 明列 license/NOTICE 尚待有權者批准。

- 在 Owner／有權者以書面指定前，CKRS 原創內容預設「保留一切權利（All rights reserved）」。
- 不得把 CKRS 原創內容或尚未取得再散布權的第三方素材當成 MIT／Apache-2.0／CC 等已授權素材再散布。
- 本產品樹實際包含第三方素材的情形：
  - `plugin-dist/ckrs/skills/research/references/methods/aris-selected-methods.md`：改寫自 ARIS `v0.4.28`（commit `299cd76633f66657487f617c25f86e55ed89b50a`）的 MIT 授權選用清單，屬精簡改寫；其 MIT 授權全文見同目錄 `ARIS-LICENSE.txt`（SHA-256 `f384f5d29b8826cc28c858d7cdcb1f364bd68d4cde9a43af0b35c79196212371`）。未散布 ARIS runtime、MCP 或 hooks。
  - `plugin-dist/ckrs/config/ckrs/**` 與 `dependencies.json` 為本產品政策/清冊，不是第三方程式碼。
- 第三方工具僅作隔離／scoped PoC 或經批准的本機安裝（未內嵌進產品樹，除上述 ARIS 改寫文字）：
  - QMD v2.9.0（MIT，`aa247d0e…`）：隔離 scoped PoC；未全域安裝，未散布其二進位或原始碼。
  - Hyperresearch v0.13.3（MIT，`30d5231b…`）：隔離 Hook/Vault PoC；未全域安裝，未散布其原始碼。
  - 成熟 parser 等效：使用既有官方 runtime 的 pdfplumber（MIT）、pypdfium2（BSD-3-Clause/Apache-2.0）、python-docx（MIT）、openpyxl（MIT）、python-pptx（MIT）、Pillow（HPND）與 Windows OCR API；未內嵌其原始碼。
  - 其他列於 `dependencies.json` 的第三方（Docling、PaperQA2、Context7、Firecrawl、last30days、RAGFlow 等）僅為上游候選/外部服務參考，未散布其程式。
- 第三方商標、服務條款與 hosted API 條款屬各自權利人；不得把 CKRS 的 `TEST_ENV_ONLY` 或私人候選結果說成正式發布或第三方背書。
- 正式 G08 發布、再散布授權與完整 NOTICE/法律審閱仍由 Owner／有權者裁決（另行取得書面批准）；這不單獨阻斷私人候選產品結案。
