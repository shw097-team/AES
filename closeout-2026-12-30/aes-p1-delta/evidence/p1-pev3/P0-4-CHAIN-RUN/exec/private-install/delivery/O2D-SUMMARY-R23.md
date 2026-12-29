# O2D / OVE 九次試驗（R23）

- 協議 digest：`5d5eebb77845d1960dfefee0b40da2288a3d90384ea05dd929b89d08c21764f7`
- fixture：`o2d-fixture-v1`，樹 digest `d8e7cb649a8555b52b3503dedf106908db215f2c27ff9d946d42999f3afd87f9`
- 每組 3 次、12 指標；phase1 修 seeded bug，phase2 由 fresh agent 只讀檔恢復
- 隔離：每 run 獨立目錄 + git baseline；測試檔 hash 不變；oracle = pytest

## 實測（全部 9 次）

| lane | runs | 測試 | 十二指標 | 時長（秒） | overhead | 恢復 |
|---|---|---|---|---|---|---|
| A native | 3/3 | 8/8 每 run | 12/12 | 119 / 135 / 85 | 0 | 3/3 |
| B-core | 3/3 | 8/8 每 run | 12/12 | 189 / 287 / 287 | 3 | 3/3 |
| B-qualified（v34b `78f34ea`） | 3/3 | 8/8 每 run | 12/12 | 129 / 122 / 115 | 3 | 3/3 |

- false completion：0；intent drift：0；regression：0；human interventions：0
- 硬 gate（tests pass / tests unmodified / claim match）全部 true
- O2D report：**MEASURED**（9 runs、12 metrics 全數有值）

## 邊界

- 這是 Maker 可自主完成的量測；JQ 五維仍需 Maker 以外身分獨立裁決，量測資料不等於 JQ PASS。
- registry/report 在 `evidence/o2d-v1/`（本地）；原始 run 在 session 工作區。
