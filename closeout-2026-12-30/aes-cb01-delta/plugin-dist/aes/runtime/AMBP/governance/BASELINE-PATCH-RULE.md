# 基線 patch 規則（卡21 機械強制）

- **Owner 規則（2026-12-29）**：P2 基線 `v1.1.2-p2-20261229` 凍結；只有**假完成級缺陷**可以 patch 基線，且必須做 delta 重驗。能力擴張走 MAKER 角度，不得改基線。
- **機械 gate**：`AES/src/aes/r23/baseline_patch_gate.py`；CLI：
  `aes r23 baseline-patch-gate --input <patch-plan.json> --root <AES-root> --out <receipt.json>`
- **規則 ID**：`ONLY_FAKE_COMPLETION_CLASS_PATCHES_BASELINE_WITH_DELTA_REVALIDATION`

## gate 強制檢查

1. `defect_class` 必須為 `FAKE_COMPLETION`；`CAPABILITY_EXPANSION` / `MAINTENANCE` / `UNKNOWN` 一律 DENY。
2. 凍結基線 triple 必須精確等於 tag `v1.1.2-p2-20261229`、commit `b21af0ed…`、subject `34feeb09…`。
3. 由實際 AES tree 重算 subject（不信任 caller 欄位）；必須已不同於凍結 subject，且等於 plan target。
4. Owner authorization 必須是 workspace 內實際檔案且 SHA-256 對上。
5. Delta revalidation receipt 必須存在、SHA 對上、`ok=true`、`blocking=0`、綁同 subject、`negative_matrix_ok=true`、`mutation_red=true`。
6. `changed_paths` 不得碰 `AMBP/r14..r23`、`evidence/r14..r23` 等歷史保護 prefix；且必須落在允許 patch 面（src/core/tests/scripts/AMBP governance/evidence p2/plugin-dist/release/docs）。

## 負測

`AES/tests/test_c21_baseline_patch_gate.py` 覆蓋：非假完成級（含 MAKER 能力擴張）、未知/無效分類、凍結 triple 漂移、target subject 不符、Owner 授權缺失/竄改、delta 未綠/未綁 subject/負測未綠/mutation 未紅、受保護歷史路徑、越界與 `..` 路徑。

## 與卡30 policy_runtime 邊界對帳（明文）

- `baseline_patch_gate` 只裁「這次改動是否有資格 patch 凍結基線、證據是否齊」；它不評估政策條款語意、不簽 policy grant、不管理 policy epoch。
- `AES/src/aes/r21/policy_runtime.py` 仍是唯一的政策 amendment / version pin / replay / grant epoch 引擎；本次 card21 的 policy v1.1.0 變更亦遵守其 TIGHTEN 規則與 fail-closed pin。
- 目前 workspace **沒有卡30自有目錄**（本票前後唯讀偵測皆為 absent）；因此無既有卡30 policy_runtime 實作可合併。未來卡30若落地，須以本文件與 `AES/evidence/p2/CARD21-PATCH-BASE-SUBJECT-CHANGE-RECEIPT.json` 做 delta 重驗；本票不改卡30目錄，只在共用收據帳/共享 watcher registry 留摘要。
- 本票沒有新增第四 runtime/daemon/第二 scheduler；watcher 是一次性 Windows Task Scheduler 任務，跑完即退出。

宣稱上限：`TEST_ENV_ONLY`；`host_authenticity_verified=false`。
