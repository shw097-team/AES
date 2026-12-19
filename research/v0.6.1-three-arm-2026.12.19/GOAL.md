# Goal — v0.6.1 / v0.5.0 / Native 三臂凍結實測

## 目標

先以凍結協議完成三臂 preflight，再對 **CKRS v0.6.1、CKRS v0.5.0、Native Codex** 做有效、可重現、成本收斂的實測；把品質、activation、成本分開歸因，據此裁決維持、薄化或微重構。

## 完成條件

1. 協議在任何計分 cell 執行前凍結，manifest 可驗。
2. 每臂使用隔離 `CODEX_HOME`，由官方 CLI 安裝並核對精確 version/plugin tree；Native 不含 CKRS。
3. Preflight 驗證三臂隔離、telemetry、runtime、v0.6.1 native-orchestration activation 與 v0.5.0 treatment。
4. 完成 4 題 × 3 臂 × 1 repeat = 12 個計分 cells（合理收斂 pilot），保存 raw rollout、delivery、摘要。
5. 以 2 位 fresh-context 盲評產出品質、ceiling、treatment、blind audit 結果；成本僅在品質 gate 通過後宣稱。
6. 產出裁決：`QUALITY_*`、可/不可宣稱勝 Native、勝 v0.5.0、成本倍率、activation 歸因，以及維持／薄化／微重構計畫。

## 邊界

- 不改 frozen R1、v0.5 證據、canonical product、release artifacts。
- 不把工程測試、安裝成功、或單臂 rollout 當成品質優勢證據。
- 無真實盲評或盲化污染時，明列 `INVALID_BLINDING`，不捏造 PASS。
