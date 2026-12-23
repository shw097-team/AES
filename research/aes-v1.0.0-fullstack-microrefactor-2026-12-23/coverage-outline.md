# AES v1.0.0 全棧微重構 R0 — Coverage Outline

## 已授權來源
- 附件/研究計劃（11 份）：主研究計劃、全域藍圖、討論匯出、AES-CKRS／Blueprint Compiler／FDE Stack／Commander-LANE 藍圖、四份專項研究計劃。
- 現行 AES repo main `6a11fa9870a674c336712f65616215bf11c6e196`（v0.11.0 / AMBP r12）。
- 外部 2026-11-01 至 2026-12-23 公開資料（本輪 web 搜尋結果＋附件引用的原始論文/官方頁）。

## 必要維度
1. original_intent / design_intent：Owner 單人非工程背景、Native-First、薄控制面、雙核心、成果導向自主閉環。
2. pain_points / root_cause：Harness 成本、流程不遵從、規格測試不揭露缺陷、審查假獨立、重複選型、無界恢復、AIKD 漂移、Release 宣稱超證據。
3. requirements / goals：v1.0.0 十二類正式契約、三成果閉環、七 JIT 能力、RRR/ABAR/FSAR、一引擎雙核心三 plugin、Release Gates G01–G12。
4. comparison：AES 0.11.0 現況 vs v1.0.0 候選；CKRS 0.6 vs mounted 0.7；各藍圖草案間差異與權威法位。
5. recommendation：先完成 R0 研究與 fresh RRR；再由 Compiler 編譯唯一 AMBP、ABAR、Grant 才施工；不要在本次研究直接改 canonical product。
6. counterevidence：HarnessTax、More Agents More Samples、LLM Wiki vs Raw、SpecBench、COST_FAIL 歷史、缺乏 telemetry/held-out。
7. evidence / limitations：exact file:line 定位、外部 URL 日期、exact CLI 輸出、R0 尚未完成的套件與 CR_OPEN。

## 章節對應
research-report.md：Executive Summary → Timeline/Authority → Intent → Current State & RCA → Requirements ↔ Goals → Architecture & Cross-Core Decisions → 18 R0 Packages & Waves → Gates/PLAN/TASKS → External Research & Counterevidence → Conflicts/CR_OPEN → Evidence & Limitations → Recommendation。
