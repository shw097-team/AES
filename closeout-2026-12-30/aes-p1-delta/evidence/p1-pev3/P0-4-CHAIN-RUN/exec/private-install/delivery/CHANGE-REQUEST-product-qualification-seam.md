# CR：為 trust-root 增加「產品 subject」受保護接縫

狀態：`PROPOSED`（未執行；需 Owner 明示核准與獨立管理面操作）
範圍：僅 `shw097-team/PA-ASES` 的 `trust-root` qualification，不改其他 repo/政策。

## 問題

現行 `protected_qualify.py` 只把 candidate 當資料：驗 baseline digest、跑 trusted
structural/synthetic runner。它不執行 candidate 的產品程式，因此無法產生
`SRC04:P0-*` 或 `SRC06:T-*` 的行為 verdict。B3 需要「真 subject 行為」，
用現行流程宣稱 PASS 即為 synthetic PASS。

## 提案（最小、fail-closed）

1. 新增**非特權 job** `product-subject`：在 `ubuntu-latest`、無 secrets、無
   `contents: write`、`permissions: contents: read` 的環境，把 candidate
   `git archive` 解到 `/tmp/subject`，只跑 `python -m pytest tests -q` 與
   `python -m pa_ases assure-run`，輸出 raw 與 exit code。
2. 特權 job（現行）**不執行** candidate 程式；只讀取 `product-subject` 的
   artifact，重算其 SHA256，並把「subject tree digest、raw 檔案 digest、
   exit codes、exact set」寫入 `RESULT-MANIFEST.json` 的新欄位
   `product_subject: {digest, verdict, raw_digests[], runner}`。
3. 判定規則：`product_subject.verdict` 只有在
   （a）exact set 與凍結清單完全相等、（b）每案 raw exit 0、（c）檔案 digest 相符
   時才為 PASS；任何缺項 → manifest verdict FAIL。
4. Maker 仍不得寫 `trust-root`；本 CR 由 Owner 在停用 ruleset 後推送並恢復保護。

## 影響

- 既有 B2 資料驗證與四個變異負例保持不變（回歸）。
- `RESULT-MANIFEST.json` 增加欄位；舊消費者忽略未知欄位即相容。
- 新增一個 environment 內的 job，成本為 GitHub 免費額度內的一次短跑。

## 拒絕替代方案

- 由 Maker 在本機自簽 verdict → 不具獨立性，拒。
- 直接把 candidate 程式放進特權 job → 供應鏈風險，拒。
- 只讀 summary 或 HTTP 200 → 控制包明文拒。

## Owner 需要做的事

1. 核准本 CR（是/否）。
2. 在獨立管理面暫時停用 ruleset `28907936`，推送 `trust-root` 更新，恢復保護。
3. 觸發一次 `repository_dispatch`（Maker 可代發），確認新欄位與 verdict。
