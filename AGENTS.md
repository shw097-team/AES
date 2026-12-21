# PA-ASES Repo — Agent 工程入口

本檔是此 repository 的正式工程規則。Mission 權威仍在外部
`PA-ASES_AMBP/ACTIVE-TARGET.json`、active approval、Standing Grant 與
`_construction/PA-ASES-NATIVE-CONSTRUCTION/RESUME.md`；本檔不取代它們。

## 1. 身分與宿主

- 唯一 Mission：`PA-ASES-NATIVE-CONSTRUCTION`。
- 唯一正式施工／驗收宿主：**Native Codex**。
- Chat／Work 保留產品定位、封裝與可攜相容性，但**不是**本次安裝、驗收、
  版本一致或完工前置；不得等待或要求 Owner 回測。
- 唯一正式 Writer：Main。子代理只在互斥 write scope 工作；Reviewer 以新
  上下文反查，不代獨立裁決。
- 產品聲明：`PRODUCT_HOLD`、`release_allowed=false`。不得自宣
  `PRODUCT_QUALIFIED`／`DELIVERED`／`CLOSED`、J5 或 promotion。

## 2. 分支與保護

| Ref | 用途 | 規則 |
|---|---|---|
| `main` | 主用、可交付基線 | 受 ruleset `28904758` 保護；只能 PR；不 force-push |
| `engineering-main` | 工程開發線 | R57–R60 歷史；可 PR 回 main |
| `trust-root` | 受保護信任根 | 不在此變更、不合併、不 force-push |
| `research/*` | 研究證據 | 只讀保留 |

- 不合併、不重置、不刪除 `main`／`trust-root` 的歷史，除非 Owner 明示。
- 分支衛生：已合併的 candidate／session 分支可刪；未合併者先建
  `archive/2026-12-12/<branch>` tag 再刪。
- 所有變更走 feature branch → PR → main；PR 需通過本 repo 的 ruleset。

## 3. 版本與身分

- 產品：`0.1.0`；core：`core/2026.12.07-r1`。
- 這是凍結 226 observed 所要求的身分；不要為綠燈任意改版號或 expected。
- plugin：`pa-ases-fde-stack 0.1.1`、`pa-ases-blueprint-compiler 0.3.5`（2026-12-21 Owner 授權版本化 promotion CR：`delivery/CR-2026-12-21-PLUGIN-VERSION-PROMOTION.md`）。
- 變更版本／驗收語義必須走 CR + 批准，並保留舊 bytes。舊 plugin bytes 保留於 `archive/plugin-zips-v0.1.0-v0.3.4/`。
- 產品 `0.1.0`／core `core/2026.12.07-r1` 不變；plugin 版本升級不改變 `PRODUCT_HOLD`、`release_allowed=false` 或 J5 `PENDING_INDEPENDENT_SIGNOFF`。

## 4. 開工讀回

1. `PA-ASES_AMBP/ACTIVE-TARGET.json`（應為 r5）
2. active `governance/approval.json`、`CR-*-ENGINEERING-R5.md`、
   `scope-baseline.json`
3. `_construction/PA-ASES-NATIVE-CONSTRUCTION/RESUME.md`
4. `git status`、`HEAD`、`HEAD^{tree}`、remote refs
5. `delivery/evidence/R60-2026-12-12/` 與 `delivery/RELEASE-2026-12-12.md`
6. 私人安裝與 LKG（若存在）

## 5. 建置、測試與驗證

```text
python -m pip install -e ".[dev]"
python -m pytest
python -m pa_ases --version          # 0.1.0
python -m pa_ases doctor --ambp <AMBP> --repo . --private <install> \
       --plugin-dist plugin-dist
python -m pa_ases deliver verify --dest <install>
```

- 目前基準：674 passed／1 skipped。
- 受保護 226：run `48927996759` PASS（226/226、7/7、J1–J4、J5 pending）。
- 不得把本地 `TEST_ENV_ONLY` 或 226 當成 J5／promotion。

## 6. Plugin 掛載

本 repo 有 local marketplace `.agents/plugins/marketplace.json`：

```text
codex plugin marketplace add .
codex plugin add pa-ases-fde-stack@pa-ases-local
codex plugin add pa-ases-blueprint-compiler@pa-ases-local
codex plugin list
codex debug prompt-input "PA-ASES skill inventory probe"
```

- 期望 loader：`plugins/cache/pa-ases-local/...` 的 r5／r6 四個 skills。
- 不要直接覆寫宿主 cache；用官方 `codex plugin` 指令。
- 舊 `created-by-me-remote` 是孤立 metadata，不是 loader；不要以它作驗收。

## 7. 交付與證據

- 私人 dist／完整 raw／secrets／holdout 不進 public repo。
- 可公開：source、封裝、去敏 evidence、digest、可重現步驟。
- 每次 session 證據放 `delivery/evidence/Rxx-YYYY-MM-DD/`；私人原件放
  外部 Mission evidence。
- 保留歷史 FAIL、rollback、LKG；不得改寫或刪除原始失敗。
- 上推前：`git status`、staged diff、secret scan、資料分類、目標 ref。
- 完成後讀回 remote commit/tree/blob；未讀回不得稱 push 成功。

## 8. 工程衛生

- 不提交 `__pycache__`、`.pytest_cache`、`.pyc`、暫存 dist、failed install。
- 大量 raw 以 zip 保存並記錄 SHA-256；不要留下數萬個重複檔案。
- 舊 dist／候選安裝放 `_attic-*.zip`；不要直接刪除未歸檔的證據。
- 分支／tag 名稱使用 `archive/YYYY-MM-DD/<name>`。
- 不刪除 AMBP、approval、oracle、受保護 receipt 或歷史 raw。

## 9. 安全與邊界

- 憑證只經既有隔離 helper 在必要 push 時讀取；不進 argv／URL／log／
  artifact／模型輸出。
- 不 force-push、不降 ruleset、不改 trust-root、不自行 promotion。
- 不繞過平台拒絕、不偽造 check／signer／PASS。
- UNKNOWN 外部效果先對帳 receiver／postcondition，不盲目重送。
- 同根因最多兩種策略；局部 HOLD 不停其他合法 READY。

## 10. 目前未完成

- J5 獨立簽署、正式 qualification／promotion。
- 受保護 workflow 非強隔離（`protected_context=false`）。
- Chat／Work 未測。

這些是具名 HOLD，不是本次 Codex 私人工程的失敗；不得以文件或摘要替代。
