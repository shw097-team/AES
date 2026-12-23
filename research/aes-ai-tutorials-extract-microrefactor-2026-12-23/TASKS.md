# TASKS — AI教程_1208 全冊可用內容抽取 R0（研究）

> `DONE_LOCAL`＝有 local receipt；`PARTIAL`＝有局部抽取但未完整；`DEFER/REJECT`＝工具或安全處置；施工類全部 `BLOCKED_NOT_AUTHORIZED`。教程全部 SUPPORT/CANDIDATE，不當正式規範。

## A. 本輪已完成（DONE_LOCAL）

- [x] `EXT-ENV-01` AES/CKRS/PA baseline、doctor CKRS mismatch、loop status、manifest verify → `DONE_LOCAL`
- [x] `EXT-CORPUS-01` 10 卷、242 SRC records 全冊機械 inventory／line ranges／hash → `DONE_LOCAL`
- [x] `EXT-CORPUS-02` 35 terms ×10 volumes 機械 keyword matrix → `DONE_LOCAL`
- [x] `EXT-LANE-01` 5 原生唯讀子代理、2 波（3+2），覆蓋 vol01–10 與藍圖／前案 → `DONE_LOCAL`
- [x] `EXT-SEARCH-01` CKRS search OpenSpec 1,813 hits／LLM Wiki 635 hits → `DONE_LOCAL`
- [x] `EXT-WEB-01` 2026-11-01 後 web_search／附件引用交叉比對 → `DONE_LOCAL`
- [x] `EXT-CURATE-01` `tutorial-extractions.csv` 58 條 curated candidates → `DONE_LOCAL`
- [x] `EXT-CANON-01` canonical report＋strict audit（352 locators／208 distinct／coverage 1.0）→ `DONE_LOCAL`
- [x] `EXT-EVID-01` evidence-verify 2 claims／9 records→1 origin／2 INSUFFICIENT → `DONE_LOCAL`
- [x] `EXT-CHAL-01` challenge `ADMITTED_FOR_AMBP`，4 candidates，RESISTED → `DONE_LOCAL`
- [x] `EXT-GAP-01` 四個 O4 gaps 與 gap closure → `DONE_LOCAL`
- [x] `EXT-PLAN-01` PLAN/TASKS/DAG/matrices/ledger/reverse audit/source manifest/delivery manifest → `DONE_LOCAL`

## B. 抽取包與涵蓋

| ID | 內容 | 狀態 | 產物／備註 |
|---|---|---|---|
| EXT-01 | 10 卷 / 242 SRC 機械盤點 | DONE_LOCAL（MECHANICAL） | `tutorial-inventory.csv/json` |
| EXT-02 | SDD/FDE/Commander/PLAN/Reviewer | PARTIAL | TX-01..20 等；只 candidate／support，無正式 Gate |
| EXT-03 | CKRS/AIKD/RAG/GraphRAG/LLM Wiki/Ontology | PARTIAL | TX-03, TX-21..45 等；raw/ACL/provenance 候選，工具 DEFER |
| EXT-04 | Agent/JIT/tooling/security | PARTIAL | TX-47..58；schema/tests 候選，框架 runtime REJECT |
| EXT-05 | AES invariants／counterevidence／conflicts | PARTIAL | report Findings/Conflicts；前五回合 P0 保留 |
| EXT-06 | 2026-11-01+ external research | SUPPORT_ONLY | `external-research.md`，無 U1/VERIFIED |
| EXT-07 | Evidence/audit/challenge/manifest | DONE_LOCAL | `report-audit.json`、`evidence/evidence-result.json`、`challenges/o6/challenge-result.json` |
| EXT-08 | 242×semantic disposition／official source／AES consumer gate | NOT_RUN | 需 Owner CR/後續研究；不假 COMPLETE |

## C. Open follow-ups（研究缺口；皆 OPEN／NOT_RUN）

- [ ] `TUT-CR-01` 取得官方原課程 PPT／skill bundle／repo commit／版本（目前只有 ASR transcripts）→ `OPEN`
- [ ] `TUT-CR-02` 官方核對 OpenSpec／Spec Kit／Superpowers 命令、旗標、版號（ASR 有失真）→ `OPEN`
- [ ] `TUT-CR-03` 242 SRC 去重／near-dup cluster；目前僅近似分析（vol01–03 約65唯一/85records）→ `OPEN`
- [ ] `TUT-CR-04` R0-16 242×source semantic ADOPT/REJECT/NA＋兩獨立 primary origin＋語義對齊 → `OPEN`
- [ ] `TUT-CR-05` 3× token／50% precision／100% recall／+30%／95%場景／70% skill漏洞／LlamaIndex最強：全部無原始數據，需 matched CEE 才可主張 → `NOT_MEASURED`
- [ ] `TUT-CR-06` 工具（Spec Kit/Superpowers/LangGraph/LangChain/Langfuse/MCP/MinerU/LlamaIndex/Semantica）官方 license/ABI/probe/consumer/rollback → `DEFER`
- [ ] `TUT-CR-07` Skill/MCP supply-chain、STDIO sandbox、secret out-of-band、cache TTL/key、thread/ACL 負例測試 → `OPEN`
- [ ] `TUT-CR-08` 抽取候選 schema/tests 進入正式 SBB/TRC/AMBP/ABAR → `BLOCKED_NOT_AUTHORIZED`
- [ ] `TUT-CR-09` 解前案 P0：RRR/ABAR missing、RoundGuard second ACCEPTED、plan revise全量撤銷、review invalidation缺、host raw缺、CKRS binding mismatch、BC/FDE版本錯位、PA dirty compiler → `BLOCKED_OWNER_DECISION`
- [ ] `TUT-CR-10` 外部 HarnessFlow arXiv ID 不一致（2611.06254/2612.03569）；Superpowers/LlamaIndex/Ontology 官方來源尚需查證 → `OPEN`

## D. 後續施工（全部未授權）

- [ ] `EXT-BUILD-01` Owner CR → formal SBB decision → TRC → 才可安裝任何候選工具 → `BLOCKED_NOT_AUTHORIZED`
- [ ] `EXT-BUILD-02` 候選 schema/程序只在正式 AMBP/ABAR/Grant 後實作；不建第二 runtime → `BLOCKED_NOT_AUTHORIZED`
- [ ] `EXT-BUILD-03` 以隔離環境做 matched Native/r12/candidate benchmark；CEE descriptive、缺測 null → `BLOCKED_NOT_AUTHORIZED`
- [ ] `EXT-BUILD-04` fresh FSOC/Oracle/FSAR 與 v1 release → `BLOCKED_NOT_AUTHORIZED`

## E. DoD

- R0 抽取：10/10 卷、242/242 mechanical rows、58 curated candidates、反證/衝突/限制、strict audit、evidence-verify、challenge、manifest 與推送皆齊；狀態 `LIMITED`。
- 教程內容：每條須 exact locator/SRC-ID、區分 ASR/講者/推論、不得升正式規範；數字未量測即 null/NOT_MEASURED；工具未資格不得安裝。
- 形式完成 ≠ 242 逐句語義採納 ≠ v1 AMBP/ABAR/FSAR/Release；本輪未做正式施工或授權。
