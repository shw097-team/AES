# CKRS Third-Party Notice

This file records third-party provenance actually relevant to this product tree.
CKRS original content remains unlicensed pending CR11 (see `LICENSE-PENDING.md`).

| Component | Version / pin | License | How used in this tree | Redistribution status |
|---|---|---|---|---|
| ARIS selected methods | v0.4.28 / `299cd76633f66657487f617c25f86e55ed89b50a` | MIT | Prompt-only adapted checklist `plugin-dist/ckrs/skills/research/references/methods/aris-selected-methods.md`; full license text copied to `ARIS-LICENSE.txt` beside it | Adapted text + license included; runtime/MCP/hooks not included |
| QMD | v2.9.0 / `aa247d0ee2e5dc3b83e1270714c0f06ca94e2514` | MIT | Isolated scoped PoC only (external local tool; paths via `CKRS_QMD_BIN`/`CKRS_QMD_NODE`) | Not embedded in product tree |
| Hyperresearch | v0.13.3 / `30d5231bfa1802b1723e4b93b3baf2a9e5e1b5a3` | MIT | Isolated scoped PoC only; no global hooks; not embedded | Not embedded in product tree |
| Mature parser libraries | pdfplumber 0.11.9, pypdfium2 5.14.0, python-docx 1.2.0, openpyxl 3.1.5, python-pptx 1.0.2, Pillow 12.3.0 | MIT / BSD-3-Clause / Apache-2.0 / HPND (per package metadata) | Existing official runtime libraries invoked by `parse-mature` | Not embedded; runtime dependency |
| Windows OCR | Host Windows API | Microsoft OS terms | Host OCR invoked by `parse-mature` when available | Not redistributed |
| Codex host CLI | observed 0.164.0 | Apache-2.0 for CLI; hosted features under service terms | Required native host, not embedded | Not redistributed |
| Python | 3.11 observed | PSF-2.0 | Runtime, not embedded | Not redistributed |

Other upstream candidates listed in `dependencies.json` / `sources/pins.json`
(Docling, PaperQA2, Context7, Firecrawl, last30days, RAGFlow, etc.) are not
installed or redistributed in this tree. Formal release and redistribution
approval remain `NOT_AUTHORIZED` under CR11/G08.
