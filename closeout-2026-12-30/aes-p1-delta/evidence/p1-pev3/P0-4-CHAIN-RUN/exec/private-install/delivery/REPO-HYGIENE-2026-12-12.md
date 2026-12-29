# REPO Hygiene — 2026-12-12

Owner 授權：把本 session（R57–R60）完成的新版升格為主用，並對 REPO 的
`main` 與分支做工程衛生整理。

## 1. 主用升格

| 項目 | 值 |
|---|---|
| PR | #15 `engineering-main → main` |
| Merge commit | `732fb9431fb1e94736d84d84d92083c36b9b4974` |
| Main tree | `365d62fecc2dd631b9db2b19a71334bf8ab81f71` |
| Engineering tree | 同上（main tree 與 engineering-main tree 相等） |
| 內容 | R57–R60 產品、plugin marketplace、evidence、README/AGENTS/STATUS/TRUST、release close |
| 保護 | ruleset `28904758` 仍 active；未 force-push、未改 ruleset |
| 信任根 | `trust-root` `fb7c1a6c` 未動 |

主頁 README/AGENTS 已在 merge 前重構；`main` 現在是主用、可交付基線。

## 2. 分支保留與封存

最終保留 4 個遠端分支：

| 分支 | 用途 |
|---|---|
| `main` | 主用、受保護 |
| `engineering-main` | 工程開發歷史 |
| `trust-root` | 受保護信任根 |
| `research/design-reengineering-2026-12-11` | 研究證據 |

其餘 **66** 個 candidate／session／tr／freeze／diag／step0a 分支：

- 先為每個 tip 建 `archive/2026-12-12/<branch>` tag 並 push；
- 確認 tag 存在後刪除遠端分支；
- 清單：`delivery/evidence/R60-2026-12-12/branches-2026-12-12.tsv`、
  `tags-2026-12-12.txt`。

因誤含 symbolic `origin` 而多建的 `archive/2026-12-12/origin` 已刪除。

## 3. 舊 PR

- PR #11（`delivery-mainline → main`）與 PR #8
  （`session-2026-12-07-product → main`）已由升格取代；
  已加 comment 並關閉，歷史與討論保留。

## 4. 本地工作區

- 主用 checkout：`worktrees/r312-loopfix`（engineering-main）。
- 原 primary worktree：`_construction/PA-ASES-NATIVE-CONSTRUCTION/product`
  已 detach 到 `origin/main` 並 `clean -fdx`；`.git` 保留。
- 已移除 10 個 stale worktrees（a/b、r25-*、r312-candidate、step0a）。
- 未提交變更先存 `worktree-attic/*.diff` 與 untracked 檔，再移除。
- 本地只留 `engineering-main` 與 `main` 兩個 branch。

## 5. 邊界

- 不改 `trust-root`、不改 ruleset、不 force-push、不改 Oracle。
- `main` 是 main-use 工程交付；`PRODUCT_HOLD`、J5 pending 與非正式
  promotion 的界線不變。
- 所有 archive tags 與 TSV 可重建歷史 branch 的 tips。
