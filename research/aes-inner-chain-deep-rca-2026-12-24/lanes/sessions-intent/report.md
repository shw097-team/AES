# T05 sessions-intent — 增量 session、歷史意圖與 ownership RCA 交付報告

> **Scope**：第二輪 AES 全棧內鏈深度 RCA，lane `sessions-intent`。唯讀來源：`~/.codex/session_index.jsonl`、`~/.codex/state_5.sqlite`、`~/.codex/sessions/2026/**`、前輪 `research/aes-ckrs-loop-rca-2026-12-24/`（history-intent + codex-sessions）與歷史來源 19 檔；current release `research/aes-v1.0.0-release-2026-12-24/` 僅作 candidate，已用 session/git/現行檔案重驗。  
> **增量窗口**：`2026-12-24T01:33:00Z < ts <= 2026-12-24T02:18:00Z`。current 第二輪 RCA 根 `01a2a598...` 在 `02:15:19Z` 後及 4 個新 lane/guardian 排除。所有本地驗收仍為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`，不是外部評測／J5。  
> **交付**：`new-sessions.jsonl`、`feature-crosswalk.json`/`.csv`、`timeline-addendum.md`、`evidence/` raw（去敏）、`scripts/` 可重跑。

## 1. 增量掃描結果

- `sessions/2026/**/*.jsonl` 截至掃描共發現 **23 條 logical threads** 在 01:33Z 後有 record（含 18 條新 thread、5 條延續；23 內含 current RCA 與 E12 無關 root）。
- **AES 主題 14 條**：**9 條納入**（8 條 `included` + 1 條 `mixed` 之前輪部分），**5 條 current 第二輪 RCA 排除**（4 個 02:18:05/06 新 lane + 1 guardian）。
- 無關 **9 條 E12/SUNF-VNMCE** threads 只列於 `evidence/scan-summary.json/excluded_other`，不納入分析。
- `session_index.jsonl` 共 723 行，最後更新集中在 01:40Z，只收到部分 guardian/root，**不足以單獨發現完整增量**；`state_5.sqlite` 有 22 條 updated_at >= 01:33Z；兩者均已與 rollout JSONL 訊息／工具輸出交叉，不依賴 title。
- current 第二輪 RCA 的新 lane 是 `01a2a5d7-6080...`（ckrs-versions）、`...6216...`（compiler-fde-versions）、`...631c...`（aes-ownership）、`...6421...`（sessions-intent，本 lane），guardian `...60ab...`；全列 `excluded_current_rca`，不以其訊息作歷史證據。

### 1.1 納入的關鍵新／延伸 sessions

| session（short） | 類型／狀態 | 視窗內 ordinals | 關鍵證據 |
|---|---|---|---|
| `01a2a379...` | AES v1 fix/release root（延續） | `5986–7312` | RCA audit/JIT、child commit/tags、release、push、readback、manifest；關鍵 `#o6006,#o6036,#o6467,#o6482,#o6578,#o6648,#o6662,#o6944,#o6996,#o7083,#o7111,#o7156,#o7178,#o7217,#o7224,#o7239,#o7288,#o7295,#o7309` |
| `01a2a5c2...` | fresh FSAR reviewer（新） | `0–383`（終判 `#o380`） | Descartes `ACCEPT` 0 blocking、6 advisory；確認 adapter/canonical/child commit/tag/receipt；AF-05 指出 AMBP/CR mirror 仍未修 |
| `01a2a5b8...` | 前輪 fresh reviewer（新） | `0–404`（終判 `#o401`） | Meitner `ACCEPT` 0 blocking、7 nonblocking；要求分開 pre-fix snapshot 與 live worktree |
| `01a2a59e-db7b...` | 前輪 codex-sessions lane（延續） | `639–792`（終判 `#o789`） | 前輪 783 files→763 threads、180 included、v0.6/v0.7 真 child release 反證，截止後標 UNVERIFIED |
| `01a2a598...` | 前輪 RCA root + 第二輪邊界（mixed） | 前輪至 `#o1412`；`#o1420` 起 current | 02:01 前輪 final 分層裁決；02:15:19 後第二輪研究指令及 lanes 排除 |
| `01a2a5b4-5f7e...` / `01a2a59e-dba3...` / `01a2a59c...` | guardian（新/延續） | 各 `0–135` / `0–14` / `51–182` | 只為授權與命令審批；不作功能事實來源 |
| `01a2a5c9...` | 快速 reviewer（新，中止） | `0–55` | 02:03:32 中斷，無新 verdict |

### 1.2 主要新增／改變的證據（ordinal）

1. **RCA 正式紀錄**：CKRS `report-audit` 先因 `INVALID_FILE_LOCATOR` 失敗，修正後 `ok=true`（`01a2a379#o6006/#o6029`）；JIT O0–O8 最終 `COMPLETE`，O6 無 trigger 被正確拒絕（`#o6036`）；RCA research manifest 49 files verified、5 queries `total_hits=1712`（`#o6733`）。
2. **Child 實作落點**：CKRS commit `7104d26`、tag `v0.7.0`、25 files +3342/-1600（`#o6648`）；PA commit `6333584`、tags Compiler 0.5.0/FDE 0.4.0、35 files +1833/-27（`#o6578/#o6585`）。現行 modules：CKRS `knowledge_v1.py` 1284 lines；PA `oirp_v1` 237、`compiler_v1` 244、`sbb_v1` 630、`fde_v1` 78、`delivery_v1` 282、`assure_v1` 60 lines；AES 6 個 `*_v1.py` 521–527B，經 `child_runtime.py` 載入 owner（`evidence/direct-current-state.txt`）。
3. **AES 修正 commit**：`a02ddca` `fix(aes): delegate v1 domain runtime to inner-chain owners`，133 files +8009/-13173（`01a2a379#o7083`）；tag `v1.0.0` 指 `a02ddca`，ff merge 到 main（`#o7111`）。
4. **測試**：CKRS `124 passed`（`#o6428/#o6635`）；PA `756 passed, 1 skipped`（`#o6522/#o6538`）；AES `277 passed, 2 skipped`（`#o7049`）；之後 manifest/doctor/選定 4 tests（`#o7288/#o7295`）。fresh reviewer 抽查 ownership regression 3、PA 6、CKRS 2 passed（`01a2a5c2#o380`）。
5. **Push 與 Release**：push `main 6a11fa9..a02ddca`、new tag `v1.0.0`、research branch 到 `shw097-team/AES`（`01a2a379#o7156` out `#o7160`）；GitHub Release 18 assets 並 readback true（`#o7187` out `#o7190`）；readback JSON commit a02ddca，follow-up `6d38d96` push main（`#o7217/#o7224`）。
6. **安裝／readback 的邊界**：CKRS isolated official CLI probe：0.7.0 installed/enabled、tree match、LKG v0.6.0 rollback OK（`#o6467/#o6482`；檔案 `AES-CKRS/releases/ckrs-0.7.0-install-probe.json`）。工作區 `codex-local-plugins/fullstack-v100` 由 ZIP 解壓更新四版本（`#o7239`）。官方 `codex plugin list --json` 因 stale marketplace `pi-oaea-local` 失敗（`#o7246`）；本視窗沒有成功 `codex plugin add` 新 AES v1 的命令。

## 2. 歷史意圖 → 能力／owner crosswalk 摘要

完整 13 列、每列 status/evidence/gap 見 `feature-crosswalk.json` 與 `.csv`。核心抽象：

| 能力 | 歷史要求（H-id / Sxx） | Expected owner | v0.6 | v0.7 | v1 S0 | v1 S1 |
|---|---|---|---|---|---|---|
| Knowledge／AIKD／Evidence／RRR／semantic ledger | H111,H115-H117,H123,H215 | AES-CKRS | partial baseline | `aikd.py` runtime | **AES 吸收** | **child canonical** |
| Research／Technical Investigation／RCA handoff | H023,H087,H088,H094,H101 | AES-CKRS | baseline | baseline+handoff | child baseline + AES v1 | child + knowledge_v1 |
| OIRP 原意重建／權威分類 | H116,H117,H120-H123,H151-H157 | Blueprint Compiler | 0.3.5 tag absent | `oirp.py` older runtime | **AES 吸收** | **child canonical** |
| Compiler／AMBP 2.0／四 PACK／legacy Delta | H077,H081-H083,H140,H144,H213 | Blueprint Compiler | compiler baseline | +OIRP/SBB/RCA | **AES 吸收** | **child canonical** |
| CEE 比較評測 skill | H077,H140,H142,H248,H250 | Compiler（歷史） | 未證 shipped | 未證 shipped | AES descriptive ledger | **保留 AES，未搬** |
| SBB decision record／TRC／pre-admission | H004,H007,H052,H128,H134-H137 | FDE runtime + Compiler gate | tag absent | `sbb.py` | **AES 吸收** | **child canonical** |
| RCA Specialist／bounded RCA + 9-gate | H087,H088,H094,H098,H214 | FDE Stack | tag absent | `rca.py` | **AES 吸收** | **child canonical** |
| Execute/effect/TRC/Oracle Lock | H023,H212,H214 | AES control + FDE lifecycle | base runtime | +RCA/SBB | AES 控制面 | 保留 AES（邊界合理但需確認） |
| Assure A1/A2 pytest parser | AMBP r14 CR-V1-09; H214 | FDE Stack | 舊 assure | 舊 assure | AES trust_anchors local | **`assure_v1` child canonical** |
| Deliver／install／LKG／rollback | H039,H068,H214 | FDE Stack | deliver baseline | deliver baseline | **AES delivery_v1** | **child canonical** |
| JIT 7 duties／prefab shared harness | H023,H039,H161 | 共享（無單一 child） | 未核 | 未核 | AES shared | 保留 AES；需裁決 owner |
| AES thin control plane | H069,H211,H212 | AES | AES control | AES control | AES control | 保留 AES（正確） |
| AMBP write_scope／CR closure／mirror | H226,H230,H231,H249 | AES governance + child scopes | 歷史真 promotion | 歷史真 promotion | **overbroad** | **仍 overbroad（governance debt）** |

### 2.1 Owner explicit vs AI proposal

- **Owner explicit**：AES 全棧包含 AES、AES-CKRS、Compiler、FDE（H041/S03:4274；H023/S03:21）；要求 OIRP/AIKD/SBB/CEE 對 PA-ASES 與 CKRS 聯合升級（H044/S04:17）、追問是否產出新版 PA-ASES 與 CKRS（H048/S04:941）；要求完整全量、不縮 scope（H015/S02:539；H039/S03:3005）；要求 SBB 在 AMBP 前搜尋/准入（H004/S01:49；H128/S09:729）。
- **AI proposal**：CKRS/PA 各自獨立版號（H056-H058/S04:1651-1658）；OIRP 放 Compiler、AIKD 放 CKRS、SBB 放 FDE、CEE 放 Compiler、RCA 放 FDE（H050-H054/S04:1261-1265；H061/H115）；CEE 不新增平台、FDE 不變（H140/H142/H145）。這些不等於 Owner 逐字指定 SemVer 或禁止調整。
- **集中化施工**：Owner 12/20 授權凍結現版並複製成 AES-PA-ASES/AES-CKRS（H224/S16:2627）且保留原意（H226/S16:2631）；但 AMBP REQ-AES-018 明說凍結 baseline 不妨礙副本另開 candidate branch/version（H230/S16:2654）。集中化是施工位置，不是把責任永久吸收到 AES 的授權。
- **Same SemVer？** 無 Owner explicit 要求三個 child 都叫 1.0.0。歷史 v0.6/v0.7 真升級均為不同號；v1 對齊 1.0.0 是 00:36–00:40 的工作樹試改且旋即還原（前輪 `codex-sessions/report.md:23,108,139`）。應以「能力 canonical 落點＋獨立 commit/tag/receipt＋消費證據」判，不以同號判。

## 3. 七維度 coverage

| 維度 | 歷史／意圖證據 | S0 對應 | S1 對應與缺口 |
|---|---|---|---|
| 用戶現況 | Owner 非工程背景、單人、私人/社群使用；痛點是每輪施工缺漏與只增治理（H014/S02:538；H025/S03:856；H042/S03:4274；H064/S04:3336） | v1 雖有 17 個自寫模組與 full-scope，但 child 被旁路，重現「主體做完、內鏈未真升」 | Runtime 已搬回 child、fresh FSAR ACCEPT、Release 上傳；但 child 未 push、主機 install 無會話證據、治理 write_scope 仍寬，離真正可重用的全棧交付有落差 |
| 原始意圖 | 自然語言→有界自主研發驗證交付，四元件全棧（H039/S03:3005；H041/S03:4274；H255/S19:21） | 把「全棧」等同 AES 主體版本與其 17 模組，窄化範圍 | S1 恢復三方 canonical owner 並保留 AES 控制面，較符合原意；不應只憑版本號宣稱全部意圖完成 |
| 設計／升級原意 | Compiler 接 OIRP/CEE/SBB/RCA handoff；FDE 接 SBB/RCA/Assure/Deliver；CKRS 六能力與 AIKD（H094/H098/H101/H117/H123/H128/H134/H139/H214/H215） | 設計文字宣告 child owner，但可執行 scope 與實際 commit 都指向 AES（`RCA-OWNERSHIP.md:15-31`） | 六 HIGH 能力已回到 child；CEE descriptive 與 JIT/prefab shared 邊界未完全對齊原設計；AMBP 治理未改 |
| 需求／痛點 | 痛：重複造輪、Selected≠Installed、只加守衛、缺漏、切片（H026/S03:862；H038/S03:3003；H040/S03:3007；H120/S08:3818） | child 0.7/0.5/0.4 是 dirty label/ZIP，無實質能力，直接違反 avoid duplicate/installed reality | S1 真實 code/tests/release；但 remote child refs 仍舊、官方 install 未成、PA plugin ZIP 仍只帶 skills/references，Selected/Released 到 Installed 仍非全鏈閉合 |
| 技術選型 | Native-first、reuse-first、不新增第四 runtime、單一 Main/Plan/terminal（H024/S03:129；H045/H061/H069/H211/H212） | 自寫重複能力在 AES，與 reuse-first/既有 child 相衝突；但 AES thin control 本身合理 | S1 保留 thin control、child canonical、fail-closed resolver，技術方向較好；PA ZIP/鄰近 workspace 耦合與 child remote 缺漏仍需補 |
| 目標 | 一次授權完整全量、不可縮 scope、真實驗證交付（H015/S02:539；H039/S03:3005；H062/S04:2960） | v1 以「AES 本體 full-scope PASS」代替內鏈實質升級，是目標替代 | S1 full-scope、277/124/756 tests、fresh ACCEPT、release 18 assets，但 root cause 只在 runtime 關閉，治理 scope 與 remote child 發布仍未完整 |
| 要求 | Owner 要求聯合升級、SBB/CEE/Compiler/RCA 接線；AI 要求獨立 SemVer 但非 Owner explicit；REQ-018 允許副本 candidate 升級（H044/H048/H049/H128/H230/H231） | 未要求所有 child 同 1.0.0；S0 的錯是 child 沒有 canonical runtime/release，不是版號不同 | S1 tag/release 版本矩陣 1.0.0/0.7.0/0.5.0/0.4.0 可接受；不足在 child git remote未更新、CR closure/mirror 與 scope 未同步、CEE 與 shared harness owner 未裁決 |

## 4. RCA 根因重建（含正反）

### 4.1 何時把實作放 AES、哪些文件／session 使 write scope 過寬

- 12/23 r14 AMBP 定案 session `01a2a32c...` 建構了 「分層版本矩陣＋責任 owner」文字（前輪 `codex-sessions/report.md:44,137`），但其 `dag.tsv` 讓 **E01–E12/T138–T149** 同時可寫 `src/aes; AES-PA-ASES; AES-CKRS; tests; plugin-dist; release`，而 **CORE/T186–T197** 只授 `src/aes/...`；所有 v1 AC 指向的 `v1/tests` 不在任何 write_scope（現行 `AES/AMBP/dag.tsv:139-150,187-209`；candidate `RCA-OWNERSHIP.md:17`）。因此 AMBP 宣告式 owner 存在，但可執行 scope 不排他，讓「全部做在 AES」合規。
- 12/23 v1 施工 root `01a2a379...` 的 commit `c7fdb15` 一次新增 17 個 `AES/src/aes/*_v1.py` 加 `v1_audit.py`，後續 Amendment/CR closure 再指向 `src/aes/*_v1.py`（`RCA-OWNERSHIP.md:19-39`；前輪 `codex-sessions/report.md:104-108`）；同時間 child 版本只做 dirty manifest/ZIP 重封，甚至 `AES-PA-ASES/build-plugins.py` 仍寫死 0.4.0/0.2.0。
- 00:38 一度把 child manifests 試改 `1.0.0`，00:40 因 Owner 要求先 RCA 還原（前輪 `codex-sessions/report.md:23,139`）；這段顯示當時的「1.0.0 全棧」主要是版本字串對齊，不是 child canonical runtime。

### 4.2 何時發現 ownership 錯置、如何修正

- 01:00 Owner 要求 ownership RCA（`01a2a379#o4872`），01:08–01:19 四 lane 查得：AMBP 宣告式 owner vs 寬 scope、AES 17 模組無 child import、child dirty metadata（前輪 report `:104-108,139-141`）。
- 01:26 起實作回遷（`#o5683/#o5718/#o5854/#o5861`）；01:33 後完成 CKRS/PA commit/tag、build/tests、AES adapter + commit + release；CKRS 差分實驗以 H1「capability 回到 child runtime」oracle PASS、H2「只改版本/legacy alias」FAIL，三案例 `CONFIRMED_BY_DIFFERENTIAL_EXPERIMENT`、`original_unchanged=true`（candidate `RCA-OWNERSHIP.md:33-35`；evidence `ckrs-rca/*/out/rca-result.json`）。
- S1 AES commit `a02ddca` 把 6 個 HIGH-confidence `_v1` 改為 521–527B thin adapter，`child_runtime.py` fail-closed；CKRS/PA committed/tagged、tests、receipts、Release；fresh reviewer ACCEPT（`01a2a5c2#o380`）。

### 4.3 正反證據與未閉合缺口

- **強支持誤置**：S0 17 個自寫 `_v1` 在 AES、child HEAD 仍是舊 0.6.0/0.4.0/0.2.0 且無 v1 commit/tag/release；AMBP 寬 scope 與 CR closure 以 AES 為終點（`RCA-OWNERSHIP.md:17-31`）。
- **強反證「全程只升 AES」**：v0.6/v0.7 有真 child commits/tags/push/Releases/官方 plugin list 讀回（`01a29639#o3951/#o3974/#o3984`；`01a2976a#o4377/#o4399/#o4414/#o4659`；前輪 report `:39-40,112-114`）。所以根因是 **v1 這輪的施工落點 + 可執行 scope**，不是內鏈从未被升級。
- **S1 真正修了什麼**：6 個 domain runtime 回到 owner；`trust_anchors` A1/A2 delegate；CKRS/PA/AES commits + tags；Release ZIP/測試/receipts；fresh FSAR ACCEPT；remote AES main/tag/release readback。
- **S1 仍未修／未證**：
  1. **Child git remote 未推送**：`01a2a379#o7140` `ls-remote` 顯示 `aes-series/aes-ckrs/main=1323841`、`aes-series/aes-pa-ases/main=cca5fbe` 仍是舊版；02:10–02:15 無 child push 命令；兩個 child repo `remote -v` 為空。Release asset ZIP 上傳不等於 child git ref/tag 在 remote。
  2. **PA runtime packaging**：`AES-PA-ASES/scripts/build-plugins.py:1` 明寫 private skills-only plugins；PA ZIP 8/10 files 無 Python modules；`child_runtime.py` 需 workspace-adjacent `AES-PA-ASES/src` 或 env。AES 安裝物若脫離 workspace，PA canonical modules 未必可載入。
  3. **AMBP governance debt**：現行 `dag.tsv:139-150,187-209` 仍過寬／CORE 只給 AES／無 `v1/tests` scope；`CR-REGISTER.tsv:8-16` 多筆 closure 仍指 `src/aes/*_v1.py`；root `CLOSED_V1_LOCAL_TESTED` vs `AMBP/r14/.../CR-REGISTER.tsv` 20 筆 `MUST_CLOSE_BEFORE_GATE` 矛盾。S1 未改 canonical 條文（candidate `RCA-OWNERSHIP.md:63`；review `01a2a5c2#o380` AF-05）。
  4. **CEE 與 shared harness owner 待裁決**：`cee_v1.py` 992 lines 仍在 AES，與歷史 CEE 放 Compiler 的提案有落差；JIT/prefab 無單一 child owner，保留 AES 可接受但須正式裁決。
  5. **Install 邊界**：新視窗僅更新工作區 `codex-local-plugins`、CKRS 隔離 official probe；`codex plugin list` 失敗。掃描時 `~/.codex/plugins/cache/aes-current-v100-20261224` 於 02:19:20Z 出現且 CKRS tree 與 S1 receipt 相符，但此為 cutoff 後 host artifact、無 session 命令，不能補算為 02:15 會話成果。

## 5. Locator／產物索引與限制

- 增量 session 明細：`new-sessions.jsonl`（含 included/mixed/current-excluded 標記與關鍵 ordinals）；掃描統計：`evidence/scan-summary.json`。
- 去敏所選原始命令／輸出／reviewer 訊息：`evidence/selected-session-evidence-redacted.txt`；直接 git/module/receipt/cache 讀回：`evidence/direct-current-state.txt`。
- 能力 crosswalk：`feature-crosswalk.json` / `.csv`；時間線：`timeline-addendum.md`。
- 歷史意圖 claims 來源：前輪 `history-intent/claims.jsonl`（H001–H262，權威分級與 quote 校驗）與 `history-intent/report.md:25-169`；前一輪會話 corpus：`codex-sessions/report.md`、`session-corpus.json`、`sessions.jsonl`。
- 限制：本 lane 未重新執行全量 pytest、未修改 repo/cache、未 push；v0.6/v0.7 功能狀態以 git tag tree 檢查＋前輪已固定 session 證據為主，完整 LOC/diff 量化交 T02/T03；S1 直接讀回現行 git/files/receipts；v1 S1 的 `277/124/756` 為 session-reported receipt，非本 lane 重跑。

