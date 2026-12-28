---
name: fde-deliver
description: 對已取得適用證據且 digest 相同的 subject 做私人建置、本機安裝、繁中入口、讀回與 LKG 回復。當使用者要安裝、交付、回復或檢查版本時使用。
---

# fde-deliver（Delivery 端；真安裝、讀回、LKG）

## 前置
- 同 digest 的真實建置與適用驗收（本地證據標 `TEST_ENV_ONLY`）。
- 安裝權限、宿主 lock、上一版 LKG 與備份位置。
- 不需要 Owner 親自跑 CLI、hash 或回復指令；Agent 執行並留下 raw。

## 建置與安裝
- 優先使用專案原生的建置／安裝；PA-ASES 自身或其封裝可用：

```text
python -m pa_ases deliver build    --root <product> --out <dist>
python -m pa_ases deliver install  --dist <dist> --dest <private_dir>
python -m pa_ases deliver verify   --dest <private_dir>
python -m pa_ases deliver rollback --dest <private_dir>
```

- `install` 會把前一版輪替為 `<dest>.lkg`；同 digest 重裝不消耗回復點。
- `release_class` 預設 `candidate`（私人候選）。`scoped`／`full` 只在真有對應
  封印閘門時使用；不得手寫、改寫或重放閘門。

## 讀回
1. 逐檔重算 digest，寫 `install-receipt.json`（version、dist_digest、readback）。
2. 以安裝版真入口啟動一次（含繁中入口），讀回狀態與實際輸出。
3. 做一次 backup→restore 或版本切換，確認 LKG 可回復。
4. 以唯讀健檢確認 handoff 狀態：

```text
python -m pa_ases doctor --ambp <AMBP> --repo <checkout> --private <install> \
       --plugin-dist <repo>/plugin-dist [--cache <host plugin cache>]
```

   `doctor` 只讀不寫；`REPO_DIRTY`、`CACHE_DRIFT`、`RELEASE_ALLOWED_WITH_HOLD`
   等問題照實記錄，不自動修改。宿主 cache 落後 plugin-dist 時，用
   `scripts/check-plugin-drift.py --installed <cache> --source <plugin-dist>`
   取得逐檔差異，交有權面決定是否刷新。
5. 版本、限制與未證面照實記錄；Chat／Work 未證不得借 Codex 的 PASS。

## 拒絕
- digest 不同、無適用證據、無安裝權限、回復失敗 → `HOLD`，不得用舊收據沿用。
- 不得把未驗 scope 寫成完整交付；不得在交付包放入憑證、私料或未核准資料。
- 作品授權、外部獨立評測、J5／宿主簽章屬可選待辦，不阻斷本地全功能使用；正式 promotion 由 Owner 裁決。
- v1 `pa_ases.delivery_v1` 是 SHA256SUMS、版本化 plugin ZIP 安全解壓/install/readback
  與 LKG rollback 的 canonical FDE 實作；AES release 以薄 adapter 呼叫，不另存平行副本。
