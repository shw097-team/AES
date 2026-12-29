---
name: fde-rca
description: RCA Specialist runtime：R0–R3 根因分診、重現、競爭假設、單一變因鑑別實驗與最小修補交接；不修改 Oracle、不自己寫 canonical、不改原工程。
---

# fde-rca（RCA Specialist，R2-P8 runtime）

## 責任（RCA-01..08）
1. 記錄 failure_id、candidate digest、observed/expected、command、raw、exit、env、oracle、authority。
2. 分診 R0（已知錯誤／native log）→ R1（fresh failure triage）→ R2（重現＋元件／契約／fixture／harness／env／authority 定位）→ R3（高風險／反覆 fail／跨 repo 隔離雙向證據）。
3. 分離事實／假設／反證；設計單一變因 discriminating experiment；保留 negative control。
4. 證據不足一律 `UNVERIFIED`／`hypothesis`；不得以成功後相關性推因。
5. 若問題屬 spec／runner／host／permission，路由到相應授權域（CR／環境修復），不硬改產品。
6. 輸出 RCA Handoff：hypothesis、test control、observed、root disposition、fix target、minimal delta、affected cases、rollback、remaining unknown。
7. **CKRS technical-investigation** 提供可重放研究／隔離實驗材料（RCA Research Provider）；本 skill 只讀材料、作工程裁決，不改 Oracle、不寫 canonical、不開第二完整 workflow。
8. 每同根因最多兩策略；三輪 delivery 上限優先。

## 邊界
- 原 Oracle／expected／holdout 不動；原工程 hash 保持不變；修補由 Main 在 candidate branch 實作並跑同 oracle 回歸。
- runtime 已實作於 `pa_ases.rca` 與 `.codex/agents/rca_investigator.toml`；CLI：`python -m pa_ases rca-record --input <case.json>`、`python -m pa_ases rca-handoff --record <record.json> --fix <fix.json>`；證據不足維持 `UNVERIFIED`。
- v1 邊界契約由 `pa_ases.fde_v1` 擁有：R0–R3/classification、UNKNOWN 需 reversible
  single change、evidence/counterevidence/hypotheses/rounds 上限與九閘聚合 receipt；
  AES 只保留介面，不再在 control plane 重寫 FDE 規則。
