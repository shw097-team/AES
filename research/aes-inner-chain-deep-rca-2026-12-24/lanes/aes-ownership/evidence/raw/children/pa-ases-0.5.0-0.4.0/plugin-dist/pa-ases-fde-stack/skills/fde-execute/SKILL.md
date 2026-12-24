---
name: fde-execute
description: 在 Work/Codex 以原生 Goal/Plan 執行已匯入的 blueprint bundle：選 READY 切片、以宿主原生能力實作與實跑、保留 raw、checkpoint、限次修補。當使用者要在本機自主施工、續跑或恢復中斷任務時使用。
---

# fde-execute（Builder 端，唯一施工 Writer；Native-first）

## 先讀
1. `current.json`（已匯入 bundle digest 與 scope_state）
2. `imports/<digest>/dag.tsv`（依賴與 write scope）
3. `state/task-*.json`（checkpoint、attempt、input digest）
4. `core/policies/effects.md`（授權、副作用、失敗）

## 主路徑：直接用宿主原生能力
- 以 Native Goal／Plan／Session 選 READY；實作與測試由本宿主真正執行，不為了「跑 PA-ASES」另造 Executor。
- 只有需要 DAG、checkpoint 或 exact-set 綁定時才用本工具：

```text
python -m pa_ases execute --root <root> --sources <sources.json> [--registry <project_registry.py>] --max-tasks 12
python -m pa_ases status  --root <root>
```

- `execute` 是編排／記錄接縫，不是生成器：task 回傳 `APPLIED` 只代表該接縫完成，
  不代表業務成品存在。必須讀回真實檔案、真正執行測試與入口。
- 新專案用 `--registry` 提供自己的 TaskRef；不要為每個專案擴張固定 S01–S12。

## 完成一個切片
1. 讀 expected／rollback／write scope。
2. 實作最小差量；行為變更先寫失敗測試（RED）。
3. 真正執行測試與入口，保留 stdout／stderr／exit／raw 位置。
4. GREEN 後記 checkpoint（status、attempt、input digest、產物 digest）。
5. 失敗才研究→RCA→修補→同 Oracle 回歸；同根因最多兩種策略。

## 邊界
- 同時間只有一個 Writer；不得開第二 active change。
- 寫入前核 effect key；`UNKNOWN` 不重送，先 reconcile。
- 對帳完成後用支援的命令記錄，不手改 checkpoint：

```text
python -m pa_ases reconcile --root <root> --task <ID> \
       --outcome APPLIED|NOT_APPLIED --evidence "<receiver/observation>"
```

  `NOT_APPLIED` 之後才允許一次真正重試；`APPLIED` 會沿用結果然後續行。
- 不得修改 expected、Oracle、holdout、受保護 runner 或 receipt。
- 不得以全 `APPLIED`、報告、截圖或 digest 冒充真生成／真運行。
- 授權到期或資源用盡：停止新效果、保存 checkpoint 與剩餘額度。
- 限域可用不等於完整完工；對外只按實際證據陳述。
