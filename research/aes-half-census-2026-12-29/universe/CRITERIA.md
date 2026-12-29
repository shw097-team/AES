# 預登記判準（凍結前）— AES 全內鏈半套普查

> 本檔在實際逐列清查前寫定。宇宙列數與分母其後於 `DENOMINATOR.json` 凍結；任何後續擴列只在 `universe/UNIVERSE-ADDENDUM.jsonl` 記錄並標記 `ADDED_AFTER_FREEZE`，不混入凍結分母。

## 1. 五條件（私人夠用）

| ID | 條件 | 本普查判定方式 |
|---|---|---|
| F1 不假完成 | 每項能力有 requirement→acceptance→entrypoint→executed_receipt→observed_outcome→verifier_verdict | 六核對全綠且證據綁 subject 才算 met；缺一記 gap |
| F2 真實測試綠 | 最終 subject 全量測試＋負測，collected/executed/skip 對帳 | 引 sealed `PYTEST-FULL.log`＋本輪 targeted/full rerun＋collect-only exact compare |
| F3 可追溯可回滾 | 來源/需求/raw evidence/gate receipt；commit/tag/zip/restore drill/readback | seal/restore 面逐件核對；tag/HEAD/remote 落差逐筆解釋 |
| F4 殘餘誠實 | append-only hash-chain 有效、到期/禁入 fail-closed、殘餘同步 | 驗 ledger 行數/active/effective/到期；無高效能重開即記 half-set |
| F5 宣稱不超標 | TEST_ENV_ONLY/owner_acceptance/private_deliverable_accepted/public_release 分欄 | 文件宣稱 vs manifest/pin/evidence 逐條對帳 |

## 2. 真相軸（零裁決；爭議或未知預設冒充）

| 值 | 定義 |
|---|---|
| `FULL_SET` | 本體存在且值流可擾動觀測、真入口可達、測試有判別力、負向探針 fail-closed、宣稱=證明等級 |
| `HALF_SET_HONEST` | 能力未完整/被 cap/未接線，但宣稱面明確標示未啟用/示範/部分/排除，未超標 |
| `HALF_SET_MASQUERADING` | 宣稱暗示已啟用/已完成/已接線，但缺值流、缺真入口、缺判別測試或未 fail-closed；**爭議或 UNKNOWN 一律預設此值** |

## 3. 處置軸（分類只提案，不施工；修補待 Owner 授權）

| 值 | 必要欄位／規則 |
|---|---|
| `PATCH_BASE` | 只限「假完成級」缺陷可 patch 凍結基線並 delta 重驗；須寫出 trigger/expiry/最小 acceptance |
| `RESIDUAL_LEDGER` | 殘餘掛帳（append-only、到期、trigger、compensation、owner ticket、acceptor≠proposer） |
| `OWNER_TRUE_GATE` | 唯一那一下（single act）＋不按後果＋呈請已備妥（petition_ready）；不可把工程問題丟 Owner |
| `NEXT_STAGE_MAKER` | 能力擴張走 MAKER；須 trigger＋expiry＋期間宣稱上限；到期自動升級重分類 |
| `EXPLICIT_NO_DO` | 決策紀錄早於本普查＋宣稱已降級＋revisit trigger；否則不得用此值 |
| `RETIRE` | 已退役/被取代/重複安裝；保留歷史 bytes 不改寫，列 replacement |

## 4. 六核對（逐元件/逐能力）

1. **本體存在且值流到輸出**：程式/介面存在＋擾動輸入→輸出可觀測改變（`PASS`/`PARTIAL`/`FAIL`/`UNKNOWN`）。只有檔案存在不算 PASS。
2. **自真入口 reachability**：以 `AES/src/aes/cli.py`、`aes/__main__.py`、`AES/scripts/*.py`、CKRS `scripts/ckrs.py`、PA `scripts/pa_ases_cli.py` 為入口做 import/AST 與命令表閉包。test-only、dead caller、文件引用不算接線；附路徑或不可達證據包；UNKNOWN 合法。
3. **測試判別力**：collected/executed/skip 對帳＋load-bearing 列 spot mutation（隔離 temp/in-memory，不改原件）＋負向測試存在且會紅。
4. **負向探針**：未啟用/封頂/禁入項實證 fail-closed（回傳拒絕/FAIL/HOLD/BLOCKED，不是只比對字串）。
5. **宣稱登記冊雙向 drift**：宣稱→證明 & 證明→宣稱；逐字引用＋file:line locator；宣稱等級 vs 證明等級分欄。
6. **verification level**：`UNVERIFIED`／`DECLARED`／`TESTED`（既有收據/測試）／`ACTUAL_RUN`（本輪實跑、綁 subject）。

### 偵測模型與宣告式接線盲區

- 本體值流：Python import + CLI 實跑 + 針對 load-bearing 列的擾動探針；不做全量 mutation。
- Reachability：靜態 AST import＋`importlib`/subprocess 字串呼叫點人工核；**盲區**：動態 `__import__`、entry_points、外部 host 注入、第三方插件 runtime、資料驅動 dispatch 表只以字串存在者，可能標 UNKNOWN。
- 政策條款接線：除檢查 code 是否載入 policy pack，另逐類別/逐 forbid 以 `policy_engine.evaluate` 合成 facts 實跑，確認 verdict 與規則可被擾動翻轉；**盲區**：真實行動是否每次都經過 PEP（wrapper）另以 code reachability 判，不以 evaluator 可跑推論全接線。
- Host 能力：只讀本機宣告檔/manifest/既有 receipt；Muse VM 為遠端無授權通道 → `UNVERIFIED_REMOTE_SITE`。
- 測試判別力：pytest collect-only＋sealed log 對帳＋load-bearing targeted rerun；**盲區**：宿主 OS ACL/排程/UAC、Orca GUI live、真正模型 API 回應未執行；屬 NOT_CHECKED。

## 5. 四方對帳（分母凍結）

1. **Registry**：AMBP r23 `denominator.json` sets/ids_digest、bindings、generated TSV、P1-BACKLOG、P1-P2-THREE-AXIS、RESIDUAL-LEDGER、政策包 JSON、transition manifest、AES.lock、TOOLCHAIN-REGISTRY、CKRS capabilities/plugins。
2. **Filesystem**：AES/CKRS/PA 實際檔案數、plugin-dist 樹 hash/檔數、release ZIP 檔數/hash、subject 排除規則重算。
3. **Installed**：Codex marketplace source `codex-local-plugins/fullstack-v112-20261226`、Codex cache `aes-fullstack-v112-20261226`、stale duplicate `created-by-me-remote/ckrs/0.9.0`、Claude Code seat mount、Hermes trial、Muse edition/remote status。
4. **文件宣稱面**：AES/CKRS README/AGENTS/STATUS/RELEASE-STATUS/VERSION/lock/VERSION.json/pins/plugin.json SKILL.md/evidence TSV。

規則：每一方計數 exact compare（集合與數量）；差異逐筆列 `RECONCILIATION.tsv`，分類 `EXPLAINED_BY_SEAL_POLICY`／`STALE_DOC`／`INSTALLED_DRIFT`／`UNVERIFIED_REMOTE`／`REAL_GAP`；未解釋差異不得計入 pass。

## 6. 種子清單（必須全捕；缺一＝普查失效）

1. AIKD facts-only 無判定權
2. CEE 描述層（DESCRIPTIVE_ONLY）
3. SBB 函式庫層
4. 四轉換點逐一列名未啟用：OPA enforce、Cedar runtime、AIKD decision authority、Hermes/external host policy write
5. Wave5 排除
6. R-02 guardian timer
7. R-04 Owner 邊界
8. R-09 Owner 邊界
9. R-10 Owner 邊界
10. R-14 Owner 邊界
11. round5 advisory R1-A1～R1-A6（逐條 6）
12. R-P1-01
13. R-P1-02
14. R-P1-03
15. R-P1-04
16. R-P1-05
17. T11/T12 監看（常設條件授權、7 天到期、WAITING_TRIGGER_AUTHORIZED）
18. patch 規則機械強制（僅假完成級 patch 基線＋delta 重驗是否為機械 gate）
19. MODEL-CHAIN 回寫（MODEL-CHAIN-DECISION 是否回寫 routing/policy/registry）
20. CLASS-R-01 承接（發布/對外動作條款是否入政策/帳本）
21. evaluator OPA/Cedar（shadow only、不裝 runtime、dependency-free 檢查）
22. EDL 宣稱（IMPROVED / same_oracle / 是否實際/僵化）
23. doctor LF-hash（LF/CRLF tree variant 是否仍失敗）
24. Tuned 包/active routing（TUNED-PACKAGE、independent_review、active_routing_changed=false）
25. R-FLEET-01～R-FLEET-06 邊界歸屬（入 AES 帳本或排除理由）

## 7. 分類者與獨立性

- 清查施工者：Main（Codex 當前模型家族）。
- 分類者：先由 Main 依機械規則產生，再由獨立 context 的原生子代理 classifier 抽樣重分類；**同模型家族，獨立性宣稱降級為 `SAME_FAMILY_REVIEW_NOT_CROSS_FAMILY`**。
- 對抗 lane：另一原生子代理紅隊找反例；若與 Main 同族，同樣標降級。
- 抽樣率與不一致率納報告；不一致列以對抗 lane/證據裁決，不投票。
