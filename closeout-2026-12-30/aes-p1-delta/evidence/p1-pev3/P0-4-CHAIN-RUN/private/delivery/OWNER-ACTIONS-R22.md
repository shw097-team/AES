# OWNER ACTIONS（R23 現況）

Maker 已完成 W0：取得並消費原始 Artifact、完成 32/32 binding、推送交付分支並更新 PR #8。

## 已完成（Maker）

| # | 動作 | 證據 |
|---|---|---|
| A | 下載 run 47958454241 三個 artifact 並驗 SHA256（全部相符） | `ARTIFACT-CONSUME-R22.json` |
| B | promotion binding 32/32（artifact bytes 與 API digest 一致） | `BINDINGS-R22.json` |
| C | fast-forward push 交付分支；PR #8 head 更新 | `PUSH-R22.json`、遠端 `47e8e6e` |

## 仍待 Owner／獨立權威

| # | 動作 | 完成判準 |
|---|---|---|
| 1 | 受保護升格（獨立 admin） | 新 trust-root、run success、guard/bindings PASS；Maker token 目前仍具 repo admin（F1），不得用於升格 |
| 2 | Chat／Work 私裝＋真功能觸發 | 各面一次真實輸出；`CHAT-WORK-INSTALL.json` 加 `functional_evidence: true` |
| 3 | JQ 五維簽署（Maker 以外） | 依 `JQ-J5-PACKET.md` §5；`jq_packet_check` PASS |
| 4 | OVE A native／B-core／B-qualified 各 3 次、12 指標 | Maker 可先做 B 軌；A native 需真人使用 |
| 5 | GACA environment reviewers | `promotion` environment 有指定 reviewers |
| 6 | determinism CR 核准與同步套用 | harness＋產品兩側、重新凍結與資格 |

## 現況錨點

- 正式 226/291，run `47958454241`，trust-root `fb7c1a6`
- binding 32/32；artifact bytes 已驗
- 公開交付分支 `47e8e6e4b17d6952b613401e8d31bfe179cc5a58`；PR #8 open
- tasks 0/12；JQ NOT_PASS

## Maker 下一步（不需 Owner）

W1：獨立管理面/Required Check 的候選實作與校準；W2：dossier/AC 觀測補強；W4：B 軌 OVE；W5：隔離自舉與交付準備。真正身份/秘密/批准才集中回報。


## W1 追加（R23）
- Maker token 無 `workflow` scope（不能改 workflow），也無 `checks:write`（POST check-run 403）；producer 只能是受保護 Actions workflow。
- 管理面需提供可部署 workflow 的身份（workflow scope）與 main ruleset 設定；Maker 只提交候選。


## v34b 升格目標
- 新候選 `78f34ea75fd05ef6dbeccc5710338e05d7fbbca6` 已有正式 226/226 PASS（run 47987479003）；Owner 可將其作為下一次受保護升格目標。


## 一次性升格（v34b，已 dry-run）
1. 在隔離管理環境取得 admin token，checkout 公開分支 `tr-v34b`（commit `82afacac4c0e8a097738fb64b159565d1f9751dc`）。
2. 執行：
```
PAASES_ADMIN_TOKEN=... python -B b2/promotion/promote.py --repo shw097-team/PA-ASES   --target 82afacac4c0e8a097738fb64b159565d1f9751dc   --candidate 78f34ea75fd05ef6dbeccc5710338e05d7fbbca6   --cr qualification/promotion/CR-TRUST-ROOT.md   --manifest qualification/promotion/MANIFEST.json --scope product-thin
```
3. 完成後把 `PROMOTION-RECEIPT.json` 與 run id 交回；Maker 只做 guard/bindings/status 讀回。
- 註：workflow_dispatch 的 source_ref=trust-root 會讀舊 MANIFEST；請用上述本地管理執行，或先由管理面更新受保護 workflow。
