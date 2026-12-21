---
name: comparative-evaluation
description: CEE（Comparative Evaluation）候選能力：只做 DESCRIPTIVE_ONLY 的配對診斷與描述統計；不得恢復已撤回的相對優勢門檻、claim keys 或產品優越性宣稱。
---

# comparative-evaluation（CEE，R2-P8 候選；PLANNED runtime）

## 邊界
- `claim_scope` 固定 `DESCRIPTIVE_ONLY`；缺 telemetry 記 `null`，不得補 `0`。
- 已撤回的相對優勢比較需求／門檻／claim keys 不得恢復；不得以 CEE 作 release gate 或產品優越性宣稱。
- 不自行簽核，不修改 Oracle／expected／holdout。

## 流程
1. **Preregister**：鎖定 study 目的、paired arms（同模型／同預算／同工具權限）、主要描述指標、negative controls、missing 規則。
2. **Seal holdout**：holdout 只封存一次；`open-holdout` 只開一次，記錄開啟理由與時間。
3. **Record trial**：每 trial 保留 raw provenance（exit、stdout/stderr hash、成本、coverage、失敗軌跡）；skip／exit 0 不得偽裝成功。
4. **Evaluate**：只輸出描述性 paired 統計（wall、tokens、coverage、錯誤類型、不確定性），缺值 null；標明 synthetic 者不得當研究證據。
5. **Report**：必須列 limitations、反例與 negative controls；不得寫 superiority／1+1>2 類結論。

## 與 AES 的介面
- 對應 `aes cee preregister|status|seal-holdout|open-holdout|record-trial|evaluate`；AES `cee.py` 維持 `DESCRIPTIVE_ONLY`。
