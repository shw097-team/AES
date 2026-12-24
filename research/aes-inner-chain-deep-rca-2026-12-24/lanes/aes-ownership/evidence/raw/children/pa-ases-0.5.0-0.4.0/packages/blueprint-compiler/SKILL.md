---
name: pa-ases-blueprint-compiler
description: PA-ASES 私人藍圖編譯器（Chat 端）。讀 Owner 多輪對話與附件，產生四 PACK、唯一 bundle 與 DAG；支援 REVISE。當使用者要「把需求變成可施工藍圖」或要修改既有藍圖時使用。
---

# PA-ASES Blueprint Compiler

入口技能：`blueprint-compile`（完整流程見 `core/skills/blueprint-compile/SKILL.md`）。

## 最小用法
1. 讀 `core/manifest.json` 確認版本。
2. 把本次對話整理成 `sources.json`（turns/attachments/requirements/dag）。
3. `python -m pa_ases compile --sources sources.json --out bundle/`
4. 回報 bundle digest、四 PACK 路徑、缺件與衝突。

## 停止條件
- 缺 blocking 來源 → 只回缺件清單，不生成 bundle。
- 使用者要求修改已凍結預期或驗收分母 → 拒絕，走 CR。
