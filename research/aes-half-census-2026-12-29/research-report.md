# AES 全內鏈半套普查報告（研究 only）

> **Goal**：`AES-HALF-CENSUS-2026-12-29`  
> **Frozen subject**：`AES` baseline `v1.1.2-p2-20261229`；sealed code commit `b21af0ed2a2554ba186b1cab2a4f4b4900dbc223`；subject digest `34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1`（1118 檔）；closure `f33ef21a0965b1ae8d9d7a626a426d3878dab44571058628d46fda34414ce6ec`；freeze `47d2c1df1a312cb1d7d6af1e0e01c18250bac13c699a896a6caa518d6fa716aa`。  
> **邊界**：研究 only；唯讀清查、不施工、不改原件、不發布、不推送、不 UAC；所有新產物僅在 `research/aes-half-census-2026-12-29/`。  
> **宣稱上限**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`；`public_release=false`。  
> **本表定位**：B 驗收工單入帳與 MAKER 擴編工單輸入；`superseded=null`、`ledger_pointer=null`（尚未入帳）。

## summary

**一句話**：AES P2 凍結主體（repo、P2 seal、測試、政策評估器、transition guard、doctor LF 變體）是硬的；但「已安裝主機、文件宣稱、政策條款接線、QMD 實跑、模型鏈回寫、殘餘帳／跨票邊界、非阻斷 hardening」是多處半套。不是全套，也不是全假。

- **覆蓋**：凍結宇宙 **202** 列 ＋ 凍結後 addendum **9** 列（lane 發現缺列，逐列記 `UNIVERSE-ADDENDUM.jsonl`）＝ CENSUS **211** 列（exact compare `True`）；九面全查；種子 **39/39** 捕獲（缺 0）。四方對帳 35 項，22 exact、13 差異逐筆解釋（four-way exact；count_exact 另欄）。
- **真相軸分布**：`FULL_SET=52`、`HALF_SET_HONEST=137`、`HALF_SET_MASQUERADING=22`。爭議或未知一律預設冒充（本表無 UNKNOWN 真值列）。
- **處置軸分布**：`NONE_NO_GAP=52`（無缺口之 FULL_SET）、`PATCH_BASE=2`、`RESIDUAL_LEDGER=59`、`OWNER_TRUE_GATE=7`、`NEXT_STAGE_MAKER=67`、`EXPLICIT_NO_DO=20`、`RETIRE=4`。
- **驗證等級**：`ACTUAL_RUN=90`、`TESTED=82`、`DECLARED=36`、`UNVERIFIED=3`。
- **嚴格 FULL_SET 閘**：FULL_SET 只保留真入口 REACHABLE＋值流/負測有證據＋fresh 綁定；未全達者降 `HALF_SET_HONEST`（誠實受限）或 `HALF_SET_MASQUERADING`（未知/宣稱超標）。證據 freshness：`{'FRESH_SAME_SUBJECT': 163, 'UNBOUND': 48}`；UNBOUND 列已清空 subject hash。
- **測試**：sealed `PYTEST-FULL.log` = 969 passed / 0 failed / 5 skipped（total 974），fresh `pytest --collect-only` = 974 → exact 對帳成立；本輪 targeted rerun 42 passed；本輪 full rerun 600s timeout（NOT_COMPLETED，subject 未變）。CKRS collect=155，PA collect=353。
- **測試補正**：full rerun stdout 在 timeout 前印出 **15 個 `F`** → 另列 `HCS-S8-023`（不可稱 fresh full-green）；targeted 8 模組 42 測試已補 harness 收據 `receipts/pytest-targeted8.json`（exit 0, subject unchanged）。CKRS collect 實為 **155 collected / 1 error / exit 2**（jsonschema 缺失），不是完整收集；PA collect 353 / exit 0。
- **抽核**：抽核 41/None 列（None）；不一致 12 列（0.2927）；獨立性：SAME_FAMILY_REVIEW_NOT_CROSS_FAMILY。
- **獨立性**：Main、4 條元件/對抗 lane（Harvey/Hooke/Lagrange/James）、獨立 classifier（Noether）均為同模型家族（`SAME_FAMILY_REVIEW_NOT_CROSS_FAMILY`）；先前 round5 外審亦為 `deepseek-v4.1-flash` / Claude Code 2.1.314 未簽章外審；不得宣稱跨家族獨立驗證。
- **CKRS 路由 runtime 修正**：初次 CKRS receipts 誤用 stale duplicate `created-by-me-remote` r20（tree f7a86329）；已移至 `receipts/stale-duplicate-ckrs-r20/` 並全部以 pinned repo `AES-CKRS/plugin-dist/ckrs`（tree c3c33712, p1-20261228）重跑（receipts 檔名 `*-pinned`）。舊收據不作證據。

## original_intent

重推原始意圖（`source/` 歷史原始意圖／原意／討論／方案／報告／藍圖 與 P0/P1/P2 結案）：

1. **私人自用、非公開發布**：Owner 非工程背景，一句 goal 全自動；私人成品不等於產品級公證或 public release（`file:source/歷史原始意圖／原意／討論／方案／報告／藍圖/AES_Owner政策包_研究與規劃_CKRS鑑定_2026-12-26.md:18`、`file:AES/GLOSSARY.md:9-13`）。
2. **零裁決／五類例外**：Owner 只在意圖矛盾、不可逆、預算超限、對外發布／花費、Owner 權限門介入；工程問題不得丟回 Owner（`file:source/歷史原始意圖／原意／討論／方案／報告／藍圖/AES_Owner政策包_研究與規劃_CKRS鑑定_2026-12-26.md:47`、`file:AES/AMBP/governance/PRIVATE-ENOUGH-STANDARD-v3.md:204`）。
3. **不假完成／誠實標示**：真執行才計完成；未啟用/封頂/排除必須明示；宣稱不得超過證據等級（`file:AES/AGENTS.md:28-35`、`file:construction/AES-P2-UPGRADE-2026-12-29-01/GOAL.md:42`）。
4. **四轉換點未經 Owner 不得啟用**：OPA enforce、Cedar runtime、AIKD 判定、Hermes 寫政策一律 disabled；AIKD facts-only 為 M、供判定 S；Wave5 eval 明示排除（`file:AES/AMBP/governance/FOUR-TRANSITION-POINTS.json`、`file:construction/AES-P2-UPGRADE-2026-12-29-01/GOAL.md:18`）。
5. **殘餘誠實與可回滾**：append-only hash-chain、到期/事件驅動重開、Owner 邊界不得洗成殘餘、T11/T12 常設條件授權 2027-01-05 到期（`file:AES/AMBP/governance/PRIVATE-ENOUGH-STANDARD-v3.md:160-204`、`file:AES/evidence/p2/P2-POLICY-PACK-STANDING.json`）。
6. **Owner 2026-12-29 結案定案**：P2 封存版=`AES` 基線/LKG 錨點；之後能力擴張走 MAKER 角度；只有假完成級缺陷才 patch 基線並 delta 重驗（`file:AES/evidence/p2/OWNER-ACCEPTANCE-2026-12-29.json:15`）。

## requirements

### 預登記宇宙與凍結分母

- `universe/CRITERIA.md` 於清查前寫定五條件、真相軸×處置軸、六核對、四方對帳、種子清單（25 類，展開 39 個 seed_id）與獨立性降級規則。
- 凍結 `universe/UNIVERSE.jsonl`：**202** 列，SHA-256 `3758d56b1c80ed3f56d24690f4009b99b3558e97ce8c245c050b6cdcc653f6ba`；分布 {"S1_TOOLCHAIN": 42, "S2_INSTALLED_REPO_TAG_REMOTE": 12, "S3_DOC_CLAIMS": 11, "S4_HOST_ADAPTATION": 6, "S5_ORCA_SECOND_SEAT": 6, "S6_POLICY_PACK": 41, "S7_AMBP_GOVERNANCE": 55, "S8_EVIDENCE_LEDGER": 22, "S9_SEAL_RESTORE": 7}。凍結後另立 `universe/UNIVERSE-ADDENDUM.jsonl` **9** 列（`ADDED_AFTER_FREEZE`，因 lane 審查發現缺列），不混入 frozen SHA；`DENOMINATOR.json` 另記 seed refs 35 → 展開 seed_ids 39 的對帳。
- `universe/DENOMINATOR.json` 記錄 subject 與凍結策略；後續不擴列（本輪無 addendum）。
- `census/CENSUS.jsonl` / `CENSUS.tsv`：schema `1.0`，**211** 列，SHA-256 `ecb9cb05ad84f4bbe0831a779d8caf1e7e6544b7e199b1f4b51b3072826c585c`；欄位見 `census/SCHEMA.json`（stable_id, dedup_key, legacy_ref, 元件/能力/缺口, claim verbatim+locator, claim/proof level, evidence path/grade/freshness/subject hash, reachability, test strength, truth/disposition/reason/classifier, severity, fix shape/cost, acceptance, owner ticket/trigger/expiry/post-expiry, consumers/handoff, detection model/blind spot/not_checked）。

### 四方對帳（registry vs filesystem vs installed vs 文件宣稱）

| recon_id | 維度 | registry | filesystem | installed | doc claim | exact | 差異/解釋 |
|---|---|---|---|---|---|---|---|
| REC-001 | AMBP r23 requirements | 14 | 14 | n/a | generated TSV data rows=14 | True | EXACT: Denominator set, bindings JSON and generated TSV agree at 14. |
| REC-002 | AMBP r23 acceptance | 14 | 14 | n/a | generated TSV data rows=14; statuses=['NOT_RUN'] | True | STATUS_DRIFT: Counts agree at 14, but bindings/generated TSV still say NOT_RUN while P1 closeout evidence marks WP-PEV3 done; registry status is stale, not a count mismatch. |
| REC-003 | AMBP r23 work packages | 14 | 14 | n/a | generated dag TSV data rows=14 | True | EXACT: Denominator, bindings and dag.tsv agree at 14. |
| REC-004 | AMBP r23 oracles | 14 | 14 | n/a | oracles.json entries | True | EXACT: Agree at 14. |
| REC-005 | AMBP r23 gate/policy bindings | 8 | 8 | n/a | GATE-POLICY-BINDINGS.json gates=4 | True | ARTIFACT_SCOPE_DIFFERENCE: r23 policy-bindings has 8 rows (rules 8, gates 8 in denominator) while governance GATE-POLICY-BINDINGS has 4 gate entries; different artifact scope, not a lost row. |
| REC-006 | AMBP r23 negative fixtures | 16 | 16 | n/a | negative-fixtures.json | True | EXACT: Denominator count vs negative-fixtures.json container. |
| REC-007 | AMBP r23 bootstrap mandatory | 15 | 15 | n/a | mandatory.json items | True | EXACT: Agree at 15. |
| REC-008 | AMBP r23 transition points | 4 | 4 | n/a | FOUR-TRANSITION-POINTS.json=4 | True | EXACT: Agree at 4 (OPA/Cedar/AIKD/Hermes). |
| REC-009 | P1-BACKLOG rows | 47 | 47 | n/a | P1-BACKLOG.json entries=47 | True | EXACT: TSV=47 rows; JSON container=47. |
| REC-010 | P1-P2-THREE-AXIS rows | 47 | 47 | n/a | same universe expected | True | EXACT: TSV and three-axis table agree at 47. |
| REC-011 | Residual ledger events vs residual ids | 8 | 4 | n/a | summary event_count=8, total=4 | True | SEMANTIC_COUNT_DIFFERENCE: 8 signed events cover 4 residual ids (PROPOSE+ACCEPTED_UNTIL). Summary 'total=4' counts residual ids, not events; do not treat 8 vs 4 as missing rows. |
| REC-012 | R-P1 residual ids ledger vs backlog | ['R-P1-01', 'R-P1-03', 'R-P1-04', 'R-P1-05'] | ['R-P1-01', 'R-P1-03', 'R-P1-04', 'R-P1-05'] | n/a | P1-BACKLOG R-P1 ids=['R-P1-01', 'R-P1-02', 'R-P1-03', 'R-P1-04', 'R-P1 | False | EXPLAINED_R-P1-02_NOT_IN_LEDGER: R-P1-02 (Orca V5 live, BLOCKED_OWNER_MUST_OPEN) appears in P1-BACKLOG/THREE-AXIS but has no RESIDUAL-LEDGER event; P2 T13 says Orca V5 not done / direct harness closure. Not an acc |
| REC-013 | Residual effective active vs ledger active | 4 | 4 | n/a | P2 FIVE-CONDITIONS effective_active_after_owner_amendment=3 | False | EXPLAINED_OWNER_AMENDMENT_OUTSIDE_LEDGER: Signed ledger lists 4 active (incl. R-P1-03); P2 closeout says effective 3 because Owner amended R-P1-03 closed via direct harness; ledger bytes intentionally not appended (ephemer |
| REC-014 | Policy pack clauses | 14 DC + 14 FB + 4 ESC + 3 AMD | same JSON file | n/a | policy_version 1.0.0 status ADMITTED_PRIMARY_POLICY_PACK_R21 | True | EXACT: Policy pack loaded successfully; canonical digest matches OWNER_POLICY.lock.json. |
| REC-015 | Policy lock digest | 95f3faf4ea033a4fbb82faba74609aec6f221aba6f4fbe52be9195f7ed015938 | 95f3faf4ea033a4fbb82faba74609aec6f221aba6f4fbe52be9195f7ed015938 | n/a | OWNER_POLICY.lock policy_digest | True | EXACT: Canonical digest recomputed by policy_engine.load_policy. |
| REC-016 | Toolchain registry tools | 229 | 229 | PATH/oracle probe | profile required_tools=8 | True | EXACT: Registry tool_count matches tools list. PATH probe: openspec/mise/rea/node/git found; python/pytest not on PATH by design (declared single runtime); zizmor missing on PATH despite  |
| REC-017 | AES plugin-dist file count | 901 | 901 | cache v112=824 (r23) | README says zip 58 CKRS / r20 766 AES files | False | EXPLAINED_INSTALLED_DRIFT: Repo plugin-dist matches P2 pin (901, tree 99b32550...). Active Codex cache/marketplace is r23-20261227 (824 files) → installed is 77 files behind frozen P2. (four-way not exact: r |
| REC-018 | AES P2 ZIP files/hash | files=901 sha=0ea19c24dbee0d881d888fbdbb94656a85497ab9a6009f7ccb045652 | files=901 sha=0ea19c24dbee0d881d888fbdbb94656a85497ab9a6009f7ccb045652 | n/a | P2 pin | True | EXACT: Release ZIP matches P2 pin exactly. |
| REC-019 | AES plugin tree digest | 99b3255015e1de47f113c4da814b4fefbdad720c64a69305f021732ea980c74f | 99b3255015e1de47f113c4da814b4fefbdad720c64a69305f021732ea980c74f | cache r23=5429be72... | docs lag r20 | True | EXACT: P2 delivery pin tree digest matches repo plugin-dist (raw file sha mapping). |
| REC-020 | AES P1 LKG ZIP files/hash | files=882 sha=771ec5735eefb00de668c3eeee597b726e5b20ad4c819637fbe85d84 | files=882 sha=771ec5735eefb00de668c3eeee597b726e5b20ad4c819637fbe85d84 | n/a | P1 pin | True | EXACT: P1 LKG ZIP matches P1 pin. |
| REC-021 | AES r23 delivery pin vs P2 pin | r23 build=p2-20261229 file_count=901 | repo plugin-dist build=p2-20261229 files=901 | cache r23 files=824 | r23 pin note says advanced additively to P2 | False | EXPLAINED_EXACT_AFTER_ADVANCE: r23-delivery-pin was advanced in place to P2 values (same as p2-delivery-pin); historical r23 ZIP still present and hash differs. Pin name 'r23' now carries P2 data; explain via no |
| REC-022 | CKRS repo plugin-dist build/tree | lock product=0.9.0 tree=c3c33712b552c042eb7b26299c17d6769ccf845ba6a864 | plugin-dist files=73 no_tests=59 tree=c3c33712b552c042eb7b26299c17d676 | cache r23 files=71 tree=61aad57f...; stale created-by-me-remote files= | README: 58 files build r20-20261226 tree 7ed12f... | False | EXPLAINED_STALE_DOC_AND_INSTALLED_DRIFT: Repo plugin-dist matches lock tree c3c33712... (build p1-20261228, 73 files/59 non-test). README still claims 58 files/build r20/tree 7ed12f; Codex cache r23 71 files tree 61aad57f |
| REC-023 | CKRS plugin archive p1 | 58d98e19376e05ddc47d32c02be5b7105b7a91d48418a728d19ee46aebd591f3 | 58d98e19376e05ddc47d32c02be5b7105b7a91d48418a728d19ee46aebd591f3 | n/a | archive bytes | True | EXACT: P1 CKRS release zip matches lock. |
| REC-024 | PA compiler/fde plugin-dist | compiler 0.6.1 r23 / fde 0.5.1 r23 | compiler files=62 tree=dee0b7609436f6887766d2b2b3a7d5e567bc8727538a425 | cache v112 compiler/fde identical (62/64) | plugin manifests r23-20261227 | True | EXACT: Repo plugin-dist equals active Codex cache for Compiler/FDE; both match r23 build. |
| REC-025 | PA release zips vs lock | lock zip sha cf7d494e.../7c7b8f9a... | cf7d494ed5fdc885.../7c7b8f9a2cb2401b... | n/a | lock plugin_zip_sha256 | True | EXACT: PA release zips match AES.lock plugin_zip_sha256. |
| REC-026 | AES installed cache vs marketplace source | codex config marketplace=aes-fullstack-v112-20261226 | codex-local-plugins/fullstack-v112-20261226 aes=824 ckrs=71 compiler=6 | cache aes-fullstack-v112-20261226 aes=824 ckrs=71 compiler=62 fde=64 | README claims current P2/r20 mix | False | EXPLAINED_CACHE_EQUALS_SOURCE_BUT_BOTH_STALE: Cache equals local marketplace source bidirectionally, but both are r23-20261227 (AES 824), not frozen P2 (901). (four-way not exact: source/cache equal r23 but both differ from fr |
| REC-027 | Claude Code seat mount | P2 frozen AES 1.1.2 p2-20261229 | fleet/seat2-claude-code/mount/aes-stable-1.1.2/aes files=766 | mounted build r20-20261226 | ADAPTER-SPEC says stable AES 1.1.2 | False | INSTALLED_DRIFT: Seat2 mount is r20 (766 files); P2 e2e records drift and does not claim parity. No P1/P2 install on Claude Code seat. |
| REC-028 | Hermes trial install | P2 frozen AES 1.1.2 p2 | hermes-final AES zip sha 6961af... 766 files | Hermes trial install r20 (2026-12-26) | README says AES 1.1.2 final reinstall; 29/29 pass | False | EXPLAINED_HISTORICAL_HOST_INSTALL: Hermes evidence is r20 (2026-12-26), not P1/P2; README correctly dated/bounded TEST_ENV_ONLY. (four-way not exact: historical r20 Hermes install vs P2 frozen) |
| REC-029 | Muse VM edition | P2 frozen AES | MUSE-EDITION-2026-12-24 bridge muse.2 | remote VM UNREACHABLE_UNVERIFIED | muse doc reports doctor PASS via local-folder overlay; LF zip defect | False | UNVERIFIED_REMOTE: No authorized remote channel; cannot verify Muse version/tree. Historical doc records LF official-zip doctor failure and local-folder workaround. |
| REC-030 | AES git tag vs HEAD | sealed code commit b21af0e | HEAD 5556779 | n/a | closeout: final evidence commit 678e0bc; HEAD 2 commits after tag | True | EXPLAINED_BY_SEAL_POLICY: Tag v1.1.2-p2-20261229 points to sealed code b21af0e. HEAD 5556779 adds post-seal Owner acceptance/standing evidence commits not in subject (evidence excluded). Worktree clean. |
| REC-031 | CKRS git tag vs HEAD vs lock | lock: source_commit a5395c0 / release_tag v0.9.0-r23-20261227 | HEAD a5395c0; tag v0.9.0-r23-20261227 -> 07f8187 (4 commits before HEA | n/a | README: tag v0.9.0, build r20 | False | TAG_COMMIT_DRIFT: Lock pairs release_tag with a commit the tag does not point to. Tags exist but neither points at HEAD/source_commit; post-tag P1 commits are unlabeled. No remote. |
| REC-032 | PA git tag vs HEAD | tag v0.1.0-r23-20261228-p0r8 | HEAD 9e1dbb5 = tag commit | n/a | plugin dist r23 | True | EXACT: Tag points at HEAD; no remote; worktree clean. |
| REC-033 | AES README build claim vs manifest | plugin.json p2-20261229 | manifest build=p2-20261229 | n/a | README build=r20-20261226 | False | STALE_DOC: AES README current release section still names r20-20261226 / tag v1.1.2 while frozen manifest is p2-20261229 / tag v1.1.2-p2-20261229. |
| REC-034 | CKRS README build claim vs manifest | plugin.json p1-20261228 | manifest build=p1-20261228 | n/a | README build=r20-20261226 | False | STALE_DOC: CKRS README/STATUS/RELEASE-STATUS still announce r20-20261226, 58-file zip, tree 7ed12f; repo plugin-dist is p1-20261228 73 files tree c3c33712. |
| REC-035 | Installed CKRS created-by-me-remote duplicate | one pinned CKRS runtime | repo plugin-dist c3c33712 | created-by-me-remote r20 f7a86329 present; skill list references it | not mentioned in P2 docs | False | DUPLICATE_STALE_INSTALL: Old CKRS r20 cache remains under created-by-me-remote and appears in skill registry r4/r7; could be picked by host or confuse user. Retire/remove only under Owner authorization; do |

完整逐列見 `file:research/aes-half-census-2026-12-29/universe/RECONCILIATION.tsv`。

## findings

> 以下每列之完整欄位（含 claim 逐字、locator、證據、reachability、測試判別力、分類者、owner/trigger/expiry）見 `file:research/aes-half-census-2026-12-29/census/CENSUS.tsv`。

### F1【HIGH｜S2/S4】Active Codex 安裝 ≠ 凍結 P2；CKRS cache 過不了 doctor

- `HCS-S2-001`（NEW；HALF_SET_MASQUERADING×RESIDUAL_LEDGER；HIGH）、`HCS-S2-002`（NEW；HALF_SET_MASQUERADING×RESIDUAL_LEDGER；HIGH）、`HCS-S4-001`（NEW；HALF_SET_MASQUERADING×RESIDUAL_LEDGER；HIGH）：Codex config 載入 `aes-fullstack-v112-20261226` marketplace；active cache AES 為 `r23-20261227` **824 檔**（只缺 77 檔、16 檔內容不同），不是 P2 `p2-20261229` **901 檔 / tree 99b32550**；CKRS cache 為 r23 **71 檔 / tree 61aad57f**，`aes doctor --ckrs-root <cache>` 回 `ok=false BINDING_MISMATCH`（預期 c3c33712 / LF 656278）。P2 installed e2e 只驗證暫存解壓安裝，未驗 active cache。
- `HCS-S2-005`（NEW；HALF_SET_HONEST×RETIRE；MEDIUM）：`created-by-me-remote/ckrs/0.9.0` r20 重複安裝（59 檔 / tree f7a86329）仍在快取並被 skill index 引用 → RETIRE。
- `HCS-S2-006`（NEW；HALF_SET_HONEST×RESIDUAL_LEDGER；MEDIUM）：Claude Code 席 mount 是 r20（766 檔），P2 e2e 明示 drift 不宣稱 parity。
- 證據：`probes/RESULTS.json#installed_diff`、`receipts/aes-doctor-ckrs-cache-v112.stdout.txt`、`receipts/ckrs-version-cache-v112.stdout.txt`、`receipts/git-state.json`。另 `AES` local `origin/main=bf10f1a` 比 HEAD 落後 6 commits（本地追蹤參照，未 push）。

### F2【HIGH｜S6】CLASS-R-01／政策包缺 repo visibility：public repo 分支推送仍可 AUTO

- `HCS-S6-040`（CLASS-R-01；HALF_SET_MASQUERADING×PATCH_BASE；HIGH）（CLASS-R-01）與 `HCS-S6-012`（POLICY-DC:DC-PUSH-RESEARCH-BRANCH；HALF_SET_MASQUERADING×PATCH_BASE；HIGH）（DC-PUSH-RESEARCH-BRANCH）：P1-BACKLOG 把 CLASS-R-01 標 `DISPOSITIONED_P1`、`NONE` residual，但政策包/帳本未改；政策 facts 無 `visibility/remote_owner/audience`。實跑 `policy_engine.evaluate`：`GIT_PUSH_BRANCH OWNER_BRANCH` 加上 `non_force/not_main_branch/secret_scan_clean/gate_receipt=true` → **`verdict=AUTO, routing=RUN_AUTO`**（`probes/RESULTS.json#policy_visibility_gap`）。此法條對「public repo 分支 push」也能放行，與 CLASS-R-01 / V3-05 發布邊界矛盾 → `PATCH_BASE`（假完成級安全缺口）、HIGH。
- 另：`POLICY_NOT_COVERED` 在政策包 v1.0 仍 `owner_facing=true`，與 v3 V3-06「內部 SAFE_HOLD」不一致（`HCS-S6-032`（POLICY-ESC:POLICY_NOT_COVERED；HALF_SET_HONEST×NEXT_STAGE_MAKER；MEDIUM））。

### F3【MEDIUM｜S1】QMD doctor 綠，但 index 實跑失敗、search 只能 lexical fallback

- `HCS-S1-003`（NEW；HALF_SET_MASQUERADING×RESIDUAL_LEDGER；MEDIUM）：`hybrid_semantic_qmd` 宣稱 `AVAILABLE_CONFIGURED`；以 **pinned CKRS** 實跑 `qmd-doctor` READY（QMD 2.9.0、三個模型檔存在），但本輪實際 `qmd-sectionize`/`qmd-init` 成功後，`qmd-index` exit 3 `QMD_COLLECTION_ADD_FAILED / SQLITE_CANTOPEN`；`qmd-search` 回 `status=FALLBACK, retrieval_mode=lexical_fallback, not_hybrid_pass=true, fallback_reason=QMD_QUERY_DEADLINE_EXCEEDED`（`receipts/ckrs-qmd-index-pinned.stdout.txt:4-5`、`receipts/ckrs-qmd-search-pinned.stdout.txt:10-17`）。不得宣稱 QMD/hybrid PASS；fallback 標示本身誠實。

### F4【MEDIUM｜S2/S3】文件與版本宣告面停在 r20/r23：README/STATUS/VERSION/tag/evidence TSV 漂移

- `HCS-S3-001`（NEW；HALF_SET_MASQUERADING×RESIDUAL_LEDGER；MEDIUM）、`HCS-S3-002`（NEW；HALF_SET_MASQUERADING×RESIDUAL_LEDGER；MEDIUM）：AES README 仍寫 `build r20-20261226` / tag `v1.1.2` / CKRS 58-file zip / tree `7ed12f...`；凍結 P2 repo 是 `p2-20261229` / tag `v1.1.2-p2-20261229` / CKRS p1 `p1-20261228` 73 檔 / tree `c3c33712...`。
- `HCS-S3-006`（NEW；HALF_SET_MASQUERADING×RESIDUAL_LEDGER；MEDIUM）、`HCS-S3-007`（NEW；HALF_SET_MASQUERADING×RESIDUAL_LEDGER；MEDIUM）、`HCS-S3-008`（NEW；HALF_SET_MASQUERADING×RESIDUAL_LEDGER；MEDIUM）：CKRS README/STATUS/RELEASE-STATUS/VERSION.json 仍寫 r20、58 檔、tree `7ed12f`；與 plugin-dist/ckrs 的 `p1-20261228` / tree c3c33712 不符。CKRS `AES.lock` 把 `source_commit a5395c0` 與 `release_tag v0.9.0-r23-20261227` 配對，但該 tag 指向 `07f8187`（4 commits 前），`v0.9.0` 指向更早 `b6f53da`（`HCS-S2-010`（NEW；HALF_SET_MASQUERADING×RESIDUAL_LEDGER；MEDIUM））。
- `HCS-S3-011`（NEW；HALF_SET_HONEST×RESIDUAL_LEDGER；MEDIUM）：AMBP r23 `generated/acceptance.tsv` 仍全部 `NOT_RUN`，P1 結案卻已 DONE → 登記冊狀態 stale（underclaim），計數 14 仍 exact。

### F5【MEDIUM｜S8】MODEL-CHAIN/Tuned 只停在 candidate；未回寫 active routing/policy

- `HCS-S8-008`（NEW；HALF_SET_HONEST×OWNER_TRUE_GATE；MEDIUM）、`HCS-S8-009`（NEW；HALF_SET_HONEST×OWNER_TRUE_GATE；MEDIUM）：`MODEL-CHAIN-DECISION.json` 為 `CANDIDATE_PENDING_OWNER_ACCEPTANCE`、`owner_acceptance=PENDING`、`active_routing_changed=false`；`TUNED-PACKAGE.json` 的 `independent_review=null` 是 validator 要求（`tuned.py:1116-1119` 禁嵌 caller review），external `TUNED-INDEPENDENT-REVIEW.json` 另存在且 PASS；但 `MODEL-CHAIN-DECISION.created_at 05:29:42Z` 早於 review `06:03:48Z` 且只綁 path 無 receipt hash。package/provider pin 實算相符（source_sha256 12d643e1），但 validator 未 hash-bind（R1-A1）；`aes p2 tuned-build` 仍收 caller `--subject-digest`（R1-A4）。**P2 ticket owner_acceptance=ACCEPTED 是結案接受，不是 active routing 變更接受**；沒有 active routing/policy 回寫；Owner 真門：唯一那一下 = Owner ACCEPT/REJECT MODEL-CHAIN-DECISION；不按後果 = 維持 direct official route、router fallback only、active routing 不變；呈請=`AES/evidence/p2/MODEL-CHAIN-DECISION.json` 已備妥。

### F6【MEDIUM｜S7/S8】殘餘帳邊界漂移：R-P1-03 在帳外關閉、R-P1-02 不在簽章帳、R-FLEET 6 筆只在 fleet 票

- `HCS-S7-029`（NEW；HALF_SET_HONEST×RESIDUAL_LEDGER；MEDIUM）、`HCS-S8-020`（R-P1-03；HALF_SET_HONEST×RESIDUAL_LEDGER；MEDIUM）：簽章 `RESIDUAL-LEDGER.jsonl` 有 8 events / 4 residual ids（R-P1-01/03/04/05），chain_ok=true；P2 closeout 以 Owner 2026-12-29 amendment 把 R-P1-03 關閉/改登記 direct harness，effective active 3，但 P1 ledger bytes 未改（ephemeral key）→ 帳與 summary/effective 不一致（`HCS-S8-019`（R-P1-02；HALF_SET_HONEST×EXPLICIT_NO_DO；HIGH） 另記 R-P1-02 不在簽章 ledger）。
- `HCS-S7-050`（R-FLEET-01；HALF_SET_HONEST×RETIRE；LOW）～`HCS-S7-055`（R-FLEET-06；HALF_SET_HONEST×RESIDUAL_LEDGER；MEDIUM）：`R-FLEET-01..06` 只在 `fleet/l1l2-lite/residual-append/PACKET.json` staged，**0 筆送入 AES ledger**（probe `fleet_in_aes_ledger=[]`）。邊界歸屬明示：非 AES 凍結 subject，不在 AES 殘餘帳。R-FLEET-01 舊稱 P1 clean basis 未確認，但 P1 已 converged（`P1-CLOSURE.json`、CLOSEOUT v2）且 P2 已封存，fleet packet `p1_clean_action=SKIP_RESOLVED_BY_P1_CLEAN_HANDOFF_NOT_PROPOSED` → `RETIRE`（已由 P1 clean handoff 解案，不補送）；R-FLEET-02..06 為 `RESIDUAL_LEDGER`（NEW，staged 未入 AES 帳；待 P1 clean 後簽章補送）。不擴本票。
- `HCS-S8-012`（R1-A1；HALF_SET_HONEST×RESIDUAL_LEDGER；MEDIUM）～`HCS-S8-017`（R1-A6；HALF_SET_HONEST×RESIDUAL_LEDGER；LOW）：round5 R1-A1..A6 非阻斷 advisory 仍在凍結 subject（provider pin/capability inputs 未 evidence-bound、build tuned paired_eval caller 值、transition receipt static、tuned-build subject override、severity 大小寫、P1 disposition audit 無 per-claim hash）→ `RESIDUAL_LEDGER`（NEW、未在簽章 ledger；R1-A1 major、其餘 minor；trigger=next MAKER/residual hardening、expiry=2027-01-31、期間上限=TEST_ENV_ONLY）。

### F7【LOW/MEDIUM｜S7/S8】patch 規則只文字、EDL fixture-only、review 同模型家族、R-P1-01 未簽章

- `HCS-S7-049`（NEW；HALF_SET_HONEST×NEXT_STAGE_MAKER；MEDIUM）：`future_change_policy`（僅假完成級 patch 基線＋delta 重驗）只存在 `OWNER-ACCEPTANCE-2026-12-29.json:15` 文字，無 runtime validator/gate；`NEXT_STAGE_MAKER`（需機械 gate）。
- `HCS-S8-007`（NEW；HALF_SET_HONEST×NEXT_STAGE_MAKER；MEDIUM）：r20 EDL report 目前版本/AMBp 相符（1.1.2/r20）但 `tier=B_REAL_TASK_FIXTURE`（玩具 add fixture，不是真 repo 缺陷）；raw_sha256 只匹配 LF-normalized bytes（非磁碟 CRLF）且目錄無 oracle 檔，same_oracle 無法重算；r14 report 版本 stale；r10 report hardcodes `same_oracle: True`；`aes loop status` 只回 `STRUCTURAL_PASS_ONLY` → `HALF_SET_HONEST`、期間只可宣稱 fixture 改善。
- `HCS-S8-004`（NEW；HALF_SET_HONEST×RESIDUAL_LEDGER；MEDIUM）、`HCS-S5-003`（NEW；HALF_SET_HONEST×RESIDUAL_LEDGER；MEDIUM）、`HCS-S8-018`（R-P1-01；HALF_SET_HONEST×RESIDUAL_LEDGER；MEDIUM）：round5 外審與 P1 spec verifier 是未簽章、同模型家族（deepseek-v4.1-flash / Claude Code 2.1.314）的跨 harness 複核，不是獨立 OS principal；R-P1-01 仍 ACCEPTED_UNTIL（2027-01-15）→ 獨立性宣稱降級。

### F8【FULL_SET 邊界】已實證為真、但屬明示不做/Owner 真門/退役的項目

- AIKD facts-only 無判定權：`HCS-S1-017`（NEW；HALF_SET_HONEST×EXPLICIT_NO_DO；MEDIUM）、`HCS-S1-038`（NEW；HALF_SET_HONEST×EXPLICIT_NO_DO；MEDIUM）；transition guard `guard_aikd_use('decision', ...)` fail-closed；`HALF_SET_HONEST` × `EXPLICIT_NO_DO`（決策紀錄早於普查；revisit=外部 NRTV/獨立語義驗證）。
- CEE 描述層：`HCS-S1-039`（NEW；HALF_SET_HONEST×EXPLICIT_NO_DO；LOW）；`cee_claim=DESCRIPTIVE_ONLY`（2026-12-20 決策）、禁作決策閘；但 `aes.cee_v1` 不在 CLI AST 可達閉包（cli 用 `aes.cee`）→ `HALF_SET_HONEST` × `EXPLICIT_NO_DO`。
- SBB 函式庫層：`HCS-S1-040`（NEW；HALF_SET_HONEST×EXPLICIT_NO_DO；LOW）；side-effect-free library；AES adapter `aes.sbb_v1` 不在 CLI 可達閉包，canonical PA `sbb_v1.py` 由 PA chain/cli 消費但本輪未直跑 → `HALF_SET_HONEST` × `EXPLICIT_NO_DO`（非 installer/authority）。
- 四轉換點逐一：OPA enforce（`HCS-S6-042`（FOUR-TRANSITION-OPA；HALF_SET_HONEST×EXPLICIT_NO_DO；MEDIUM））、Cedar runtime（`HCS-S6-043`（FOUR-TRANSITION-CEDAR；HALF_SET_HONEST×EXPLICIT_NO_DO；MEDIUM））、AIKD decision authority（`HCS-S6-044`（FOUR-TRANSITION-AIKD；HALF_SET_HONEST×EXPLICIT_NO_DO；MEDIUM））、Hermes / external host policy write（`HCS-S6-045`（FOUR-TRANSITION-HERMES；HALF_SET_HONEST×EXPLICIT_NO_DO；MEDIUM））在 `FOUR-TRANSITION-POINTS.json` 全部 `enabled=false`，四 guard 實跑皆 fail-closed（`probes/RESULTS.json#transition_guards`）→ `HALF_SET_HONEST` × `EXPLICIT_NO_DO`。
- Wave5 排除：`HCS-S1-042`（NEW；HALF_SET_HONEST×EXPLICIT_NO_DO；LOW）；P2 SCOPE/TRANSITION `EXCLUDED_DEFERRED_TO_LATER_PHASE` → HALF_SET_HONEST × EXPLICIT_NO_DO。
- R-02 guardian timer：`HCS-S7-034`（R-02；HALF_SET_HONEST×RETIRE；LOW）；`SUPERSEDED_GUARDIAN_PIPELINE_RETIRED_TIMER_NOT_REPAIRED` → RETIRE（不修計時器、保留歷史）。
- Owner 邊界 R-04/09/10/14：`HCS-S7-036`（R-04；HALF_SET_HONEST×EXPLICIT_NO_DO；MEDIUM）、`HCS-S7-041`（R-09；HALF_SET_HONEST×EXPLICIT_NO_DO；MEDIUM）、`HCS-S7-042`（R-10；HALF_SET_HONEST×EXPLICIT_NO_DO；MEDIUM）、`HCS-S7-046`（R-14；HALF_SET_HONEST×EXPLICIT_NO_DO；MEDIUM）；無現行 Owner petition/選項，改 `HALF_SET_HONEST` × `EXPLICIT_NO_DO`（決策紀錄 R-04..R-14 2026-12-28 早於普查；宣稱降 TEST_ENV_ONLY；revisit=邊界穿越事件）。
- T11/T12：`HCS-S7-031`（NEW；HALF_SET_MASQUERADING×RESIDUAL_LEDGER；MEDIUM）、`HCS-S7-047`（NEW；HALF_SET_MASQUERADING×OWNER_TRUE_GATE；MEDIUM）、`HCS-S7-048`（NEW；HALF_SET_MASQUERADING×OWNER_TRUE_GATE；MEDIUM）；`WAITING_TRIGGER_AUTHORIZED`、到期 `2027-01-05T00:00:00Z`，T11 唯一那一下＝Owner 完成 gh 登入使 remote facts 可驗（目前 HOLD），T12 唯一那一下＝Owner 在場按一次 UAC（未按則 S signing 凍結）；呈請已備（`P2-POLICY-PACK-STANDING.json`）。**但 T16/CLOSEOUT 宣稱已寫入政策包／帳本常設區與實況不符**：canonical policy pack 無 standing 段、ledger 仍 8 events；僅 `evidence/p2/P2-POLICY-PACK-STANDING.json` → `HALF_SET_MASQUERADING`、claim_drift=OVERCLAIM、S7-031 列 RESIDUAL_LEDGER 修正寫回。
- doctor LF-hash 種子：`HCS-S9-007`（NEW；HALF_SET_HONEST×NEXT_STAGE_MAKER；MEDIUM）；本輪實跑 LF 正規化 CKRS 樹 → doctor `ok=true, tree_variant=LF_NORMALIZED_OFFICIAL_ZIP`（tree 656278...）；raw repo → exact c3c33712；cache r23 → BINDING_MISMATCH。歷史 2026-12-24 Muse LF 缺陷在現行 doctor 已封閉（FULL_SET×NONE_NO_GAP）。
- Tuned 包/active routing：`HCS-S8-009`（NEW；HALF_SET_HONEST×OWNER_TRUE_GATE；MEDIUM）；`active_routing_changed=false`，只 candidate；Owner 真門同上。

### F9【HIGH/MEDIUM｜Addendum】Lane 複核新增缺口：guardian 自簽、dependency-free 只測、預算三層不一致、zizmor 缺失、fresh full rerun timeout

- `HCS-S6-046`（NEW；HALF_SET_MASQUERADING×RESIDUAL_LEDGER；HIGH）：`policy_runtime.make_guardian_review` 可由 caller 直接產生 PASS receipt，改憲要求的 `INDEPENDENT_GUARDIAN_REVIEW_PASS` 沒有獨立 principal/key 強制 → `HALF_SET_MASQUERADING` × `RESIDUAL_LEDGER`（HIGH，潛在假完成級；未在本輪實跑 forge，列 static finding）。
- `HCS-S6-047`（NEW；HALF_SET_HONEST×NEXT_STAGE_MAKER；MEDIUM）：`require_policy_dependency_free` 只有 test callers，runtime 入口未接 → `HALF_SET_HONEST` × `NEXT_STAGE_MAKER`（MEDIUM）。
- `HCS-S6-048`（NEW；HALF_SET_MASQUERADING×RESIDUAL_LEDGER；MEDIUM）：預算上限三層不一致（policy pack caps null；`G0_CALIBRATED_HARD_CAPS` 在 code；`pev3_calibrated_policy_view` 只在 tests）→ `HALF_SET_MASQUERADING` × `RESIDUAL_LEDGER`（MEDIUM）。
- `HCS-S1-043`（NEW；HALF_SET_MASQUERADING×RESIDUAL_LEDGER；MEDIUM）：profile 宣稱 8/8 required tools QUALIFIED_ACTIVE_CONSUMED，PATH probe **zizmor MISSING**；python/pytest 不在 PATH 屬已宣告 single runtime 設計 → `HALF_SET_MASQUERADING` × `RESIDUAL_LEDGER`（MEDIUM）。
- `HCS-S8-023`（NEW；HALF_SET_HONEST×RESIDUAL_LEDGER；MEDIUM）：本輪 full pytest rerun 600s timeout（exit 124, subject unchanged），timeout 前 stdout 已印 **15 個 F** → `HALF_SET_HONEST` × `RESIDUAL_LEDGER`（MEDIUM）；fresh full-green 未建立。

## counterevidence

- **文件 vs 實體**：README 說 r20/58 檔/tree 7ed12f；實體 plugin-dist/ckrs 是 p1-20261228/73 檔/tree c3c33712；AES plugin-dist 是 901 檔/tree 99b32550。文件不能當版本真相。
- **lock tag vs commit**：AES.lock 的 CKRS `release_tag` 與 `source_commit` 不一致；`git rev-parse` 是直接反證。
- **policy 條款 vs 行為**：CLASS-R-01 被標 DISPOSITIONED_P1，但 synthetic facts 實跑把 public-repo 等價的 branch push 評成 AUTO；文件自述不等於接線。
- **doctor READY vs QMD 實跑**：qmd-doctor READY 但 qmd-index SQLITE_CANTOPEN、qmd-search FALLBACK；doctor 只證 binary/模型檔存在，不證 index/search 可用。
- **review receipt vs package 欄位**：TUNED-PACKAGE 的 independent_review 欄為 null，但這是 validator 要求（`tuned.py:1116-1119` 禁嵌 caller review），external review 檔案另存在且 PASS；真正的缺口是 MODEL-CHAIN-DECISION 時間早於 review 且只綁 path 無 hash，不能反推 review 不存在。
- **殘餘 counts**：P1 ledger 8 events vs 4 ids vs summary total 4；effective active 3 vs ledger active 4；R-P1-02 backlog 有、ledger 無 — 三種「數」不是同一分母，如實拆開。
- **R-FLEET**：fleet CLOSEOUT 說「0 筆送入 AES 全域殘餘帳」，與我們 grep AES ledger 無 R-FLEET 一致；不得把 fleet 提案當 AES 已接受殘餘。
- **evidence-verify 軸（pinned CKRS）**：4 條 material claims 經 pinned CKRS `evidence-verify`：C2（active cache r23 824≠P2 901）、C3（CLASS-R-01 visibility gap AUTO）、C4（QMD index fail/FALLBACK）為 `VERIFIED`（provenance=VERIFIED_FILE_SHA256_AND_LOCATOR、independence=TWO_OR_MORE_ORIGINS、semantic_alignment=DECLARED_QUOTE_BOUND）；C1（subject digest 重算）為 `INSUFFICIENT`（semantic_alignment INVALID_OR_UNBOUND），因此 C1 只以實際 receipt 直接陳述，不宣稱 CKRS VERIFIED。**整體 research_status=`BLOCKED`**（非 PASS，因為 C1 未過）。`file:research/aes-half-census-2026-12-29/ckrs-run/evidence-verify-out/evidence-result.json:1`。
- **classifier 抽核不一致**：抽取 41 列（frozen 202 列之 20.3%；final 211 列之 19.4%）經獨立 context 同族 classifier 重分類；對 lane 修正後 CENSUS 的一致 29、不一致 12（29.3%）。不一致列保留不投票；Main 選擇維持較嚴格真相軸者（例：active Codex cache 宣稱與 README host-cache verified 衝突 → 維持 MASQUERADING；T11/T12 policy/ledger 寫回宣稱與 canonical pack 不符 → 維持 MASQUERADING；R1-A1..A6 掛 RESIDUAL_LEDGER 而非只 MAKER）。明細 `classification/SPOTCHECK.tsv`。
- **CKRS stale-runtime 反證**：初次 CKRS receipts 指向 created-by-me-remote r20（tree f7a86329），與 pinned repo tree c3c33712 不符；已移到 `receipts/stale-duplicate-ckrs-r20/` 並用 pinned repo CKRS 全部重跑；舊收據不採用。CKRS collection 也非全綠：155 collected / 1 error / exit 2（jsonschema 缺失）。

## root_cause

1. **安裝/文件同步不是封存的一部分**：P2 seal 與 e2e 只驗證 repo/暫存解壓的 901 檔 tree；active Codex marketplace/cache、Claude Code mount、story docs 不在封存更新管線內，所以 host 仍 r23/r20、README 仍 r20/r23。處置：RESIDUAL_LEDGER（安裝/文件 drift）或 RETIRE（stale duplicate）；不是能力本體不存在。
2. **政策包 facts schema 缺欄位 + P1 只改 backlog 標籤**：`DC-PUSH-RESEARCH-BRANCH` 只看 action/evidence 不看 visibility；P1 把 CLASS-R-01 標 DISPOSITIONED_P1 但沒同步 policy/ledger，agent 無法從標籤知道未接線。處置：PATCH_BASE（加 visibility/remote_owner/audience facts + 負測 + delta 重驗）。
3. **QMD doctor 與 index runtime 不同層**：doctor 只探 version/模型檔；index 在 trust config/SQLite 開啟失敗，search 15s deadline 後 fallback。fallback 標示正確但 capability 宣稱 `AVAILABLE_CONFIGURED` 未被實際路徑支持。處置：RESIDUAL_LEDGER（隔離環境修 QMD index；未修前只可 lexical fallback）。
4. **殘餘/跨票帳本機制未閉合**：P1 ledger ephemeral key 導致 Owner amendment 只能在 P2 evidence 記錄（R-P1-03），R-P1-02 屬 Owner blocker 未入 ledger；fleet 票是另一個 construction ticket，WIP 未 append。處置：各列 RESIDUAL_LEDGER/OWNER_TRUE_GATE/RETIRE，不偽造 append。
5. **封存停點選了 PASS blocking=0 就封**：R1-A1..A6 為非阻斷 advisory，未進殘餘帳、未修；TUNED 的 review 綁定只到 path、model-chain 只到 candidate；guardian review helper 可由 caller 生成 PASS；budget caps 在 policy pack 仍 null 而 runtime 用 code constants。處置：RESIDUAL_LEDGER（NEW，未入簽章帳）＋Owner 真門（active routing 變更）＋MAKER 硬化。
6. **宣稱面比實體慢**：VERSION.json/README/STATUS 不在 freeze 必要更新範圍，導致「current release」文字與 pin/plugin.json 不一致。處置：RESIDUAL_LEDGER（文件對齊）。

## evidence

### 本輪實際觸發的研究路由（皆附 receipt；未觸發者不宣稱）

| 路由 | 實際觸發 | 收據/結果 |
|---|---|---|
| CKRS version/plugins/capabilities/qmd-doctor（pinned repo plugin-dist, tree c3c33712） | 是 | `receipts/ckrs-version-pinned.json`、`ckrs-plugins-pinned.json`、`ckrs-capabilities-pinned.json`、`ckrs-qmd-doctor-pinned.json` |
| CKRS brief / jit-init（pinned） | 是 | `receipts/ckrs-brief-pinned.json`、`ckrs-jit-init-pinned.json`；`ckrs-run/brief.json`、`ckrs-run/jit-state.json` |
| CKRS search（3 次 summary-only，authorized registry，pinned） | 是（但 3 ledgers 均 operation_status=PARTIAL、findings_total=0） | `receipts/ckrs-search-transition-pinned.json`、`ckrs-search-residual-pinned.json`、`ckrs-search-installed-pinned.json`；`ckrs-run/query-summary.json`；**不宣稱檢索命中**，實證改由本地檔讀取/實跑 probes |
| CKRS QMD sectionize/init/index/search（pinned） | 是（index 失敗、search FALLBACK） | `receipts/ckrs-qmd-sectionize-pinned.json`、`ckrs-qmd-init-pinned.json`、`ckrs-qmd-index-pinned.json`、`ckrs-qmd-search-pinned.json` |
| CKRS evidence-verify（4 claims，pinned） | 是（整體 BLOCKED） | `receipts/ckrs-evidence-verify-pinned.json`；`ckrs-run/evidence-verify-out/evidence-result.json`（3 VERIFIED / 1 INSUFFICIENT） |
| CKRS report-audit / ledger-summary / manifest-build / manifest-verify | 是 | `ckrs-run/report-audit.json`、`ckrs-run/query-summary.json`、`ckrs-run/delivery-manifest.json` + `receipts/ckrs-*.json` |
| AES version/doctor/doctor --ckrs-root/p2 help/help | 是 | `receipts/aes-version.json`、`aes-doctor.json`、`aes-doctor-ckrs-repo.json`、`aes-doctor-ckrs-cache-v112.json`、`aes-p2-help.json`、`aes-help.json` |
| AES subject recompute / git state / installed hashes | 是 | `receipts/subject-recompute.stdout.txt`、`receipts/git-state.json`、`probes/RESULTS.json#installed_diff` |
| AES targeted pytest（8 模組 42 測試） | 是 | `receipts/pytest-targeted8.json`（exit 0, 42 dots, subject unchanged） |
| AES full pytest rerun | 部分（600s timeout） | `receipts/pytest-aes-full.json`（exit 124, NOT_COMPLETED, subject unchanged, stdout 15 F）；sealed log 969/0/5；另列 HCS-S8-023 |
| 原生多子代理 lanes / 獨立 classifier / 對抗 lane | 是（同模型家族） | `lanes/NATIVE-SUBAGENT-RECEIPTS.json`；見 limitations 獨立性降級 |
| Web/U1 fetch、specialist-deep、evidence-challenge、rca-investigate、parse-mature | 否（未宣稱） | 不宣稱；列 NOT_CHECKED |
| 初次 stale CKRS r20 receipts | 是但**降級不採用** | 已移至 `receipts/stale-duplicate-ckrs-r20/`；pinned receipts 取代 |

### 核心證據錨點

- 凍結 subject 重算：`file:research/aes-half-census-2026-12-29/receipts/subject-recompute.stdout.txt:1`（`subject_digest 34feeb09...`, `file_count 1118`）；closure `file:AES/evidence/p2/P2-CLOSURE.json:13`。
- P2 seal：`file:research/aes-half-census-2026-12-29/probes/RESULTS.json:1`（`p2_zip_sha_ok=true, p2_zip_files=901, p2_zip_tree_ok=true, p1_zip_sha_ok=true`）。
- 測試對帳：`file:research/aes-half-census-2026-12-29/probes/RESULTS.json:1`（collect 974 == sealed 969+5）；sealed log sha256 `e4e739fd...`。
- 政策探針：`file:research/aes-half-census-2026-12-29/probes/RESULTS.json:1`（14/14 decision classes、14/14 forbid rules 皆 matched 且 perturbation 改變結果；visibility gap AUTO）。
- 安裝差異：`file:research/aes-half-census-2026-12-29/probes/RESULTS.json:1`（AES cache 824 vs repo 901，only_b=77，changed=16；CKRS cache 71 vs repo 73）。
- 殘餘鏈：`file:AES/AMBP/governance/RESIDUAL-LEDGER.jsonl:1`（8 events / chain_ok=true）與 `file:AES/evidence/p2/FIVE-CONDITIONS-RECONCILIATION.json:77`（effective active 3）。
- Tuned/模型鏈：`file:AES/evidence/p2/MODEL-CHAIN-DECISION.json:1`、`file:AES/evidence/p2/TUNED-PACKAGE.json:1`、`file:AES/evidence/p2/TUNED-INDEPENDENT-REVIEW.json:1`。
- 文件漂移：`file:AES/README.md:7`、`file:AES-CKRS/README.md:3`、`file:AES-CKRS/VERSION.json:1`、`file:AES/AMBP/r23/generated/acceptance.tsv:1`。

## limitations

- **NOT_CHECKED 清單**（完整 `census/NOT-CHECKED.tsv`，共 11 列）：
  - HCS-S1-002 S1_TOOLCHAIN: No end-to-end probe in this census — dynamic import, external host injection, OS ACL/scheduler/UAC, live remote host
  - HCS-S1-024 S1_TOOLCHAIN: real PDF/OOXML parsing and OCR locator preservation — dynamic import, external host injection, OS ACL/scheduler/UAC, live remote host
  - HCS-S2-008 S2_INSTALLED_REPO_TAG_REMOTE: Muse VM remote tree/doctor/loop status — dynamic import, external host injection, OS ACL/scheduler/UAC, live remote host
  - HCS-S7-025 S7_AMBP_GOVERNANCE: Intent ledger semantic validation — dynamic import, external host injection, OS ACL/scheduler/UAC, live remote host
  - GLOBAL-01 S4/S5: Orca live apply / worker-start / GUI — Owner has not opened Orca; V5 BLOCKED_OWNER_MUST_OPEN
  - GLOBAL-02 S4: Muse VM remote tree/doctor/loop status — No authorized remote channel; UNREACHABLE_UNVERIFIED
  - GLOBAL-03 S9: T12 UAC elevation / admin ACL readback — Owner not present; UAC not pressed; research-only
  - GLOBAL-04 S2: GitHub remote readback/push — Research-only no network push; gh not authenticated in prior T11 HOLD
  - GLOBAL-05 S1: QMD hybrid PASS (index/search with embeddings) — Attempted in census: qmd-sectionize/init ok, qmd-index exit 3 SQLITE_CANTOPEN, qmd-search returned explicit FALLBACK lexical_fallback (not_hybrid_pass=true)
  - GLOBAL-06 S1: parse-mature on real PDF/OOXML/OCR corpus — Capability declared configured; no real document parse run in census
  - GLOBAL-07 S7/S8: OS ACL/scheduled-task/CNG key live probes for reviewer gate — doctor structural/readiness output read only; no elevation or live reviewer gate run
- **抽取模型與盲區**：reachability 以 AST import 由 `aes.cli`/`aes.__main__` 閉包：108 modules 中 83 reachable、20 top-level unreachable（`aes.cee_v1`、`aes.compiler_v1`、`aes.delivery_v1`、`aes.evidence_v1`、`aes.fde_v1`、`aes.governance_v1`、`aes.host_v1`、`aes.intent_audit_v1`、`aes.intent_governance_v1`、`aes.jit_v1`、`aes.knowledge_v1`、`aes.oirp_v1`、`aes.prefab_v1`、`aes.release_gate_r16`、`aes.sbb_v1`、`aes.scope_v1`、`aes.security_v1`、`aes.source_relocation`、`aes.tools_v1`、`aes.v1_audit`；部分由 scripts/外部入口使用，不直接判死）。動態 `importlib`、entry_points、外部 host 注入、data-driven dispatch 是盲區；policy evaluator 可跑不等於每個 runtime action 都經 PEP。
- **本輪未重跑完整測試**：full rerun 600s timeout（exit 124、NOT_COMPLETED、subject 未變、timeout 前印出 15 個 `F`）；sealed 969/0/5 與 fresh collect 974 exact 相符，targeted 8 模組 42 測試有 exit 0 receipt；CKRS collect 155/1 error/exit 2；其餘測試僅以 sealed log 為 `TESTED`（非本輪 ACTUAL_RUN）。
- **遠端/主機**：Muse VM 無授權 remote channel → UNREACHABLE_UNVERIFIED；Orca live/GUI/worker-start 未驗（BLOCKED_OWNER_MUST_OPEN）；UAC/ACL live 未驗；未做網路 push/readback。
- **抽核與不一致率**：抽核 41/None 列（None）；不一致 12 列（0.2927）；獨立性：SAME_FAMILY_REVIEW_NOT_CROSS_FAMILY。
- **CKRS report-audit（pinned）**：`missing_dimensions=[]`，但有 warned：`SOURCE_COVERAGE_BELOW_MIN:0.0006:0.25`（workspace inventory 316,035 檔，含 node_modules/generated；不是語義未讀）與 `SOURCE_SCAN_INCOMPLETE:92`（ACL/斷鏈掃描錯誤）；如實揭露，不把 audit ok 當語義完備。實際結果見 `ckrs-run/report-audit.json` 與 `receipts/ckrs-report-audit-pinned.json`（本報告不把自身 audit 檔寫成已驗 locator，避免循環）。
- **CKRS search**：3 次 pinned summary-only search ledger 均 `PARTIAL`、`findings_total=0`（exact_lexical_ripgrep，未命中）；本報告不引用它們作支持證據，改以實際檔案讀取、hash 重算與 probes 為證據。
- **Evidence subject binding**：frozen subject hash 34feeb09 只覆蓋 `AES` 樹且 `full_scope.py:73-92` 排除 `evidence/`、`release/`、`plugin-dist/`；CENSUS 以 `evidence_binding` 分欄（SUBJECT_TREE / RECEIPT_BOUND_TO_SUBJECT / EXCLUDED_FROM_SUBJECT_UNBOUND）；48 列 UNBOUND 已清空 subject hash，不假綁定。
- **宣稱上限**：subject `v1.1.2-p2-20261229` / b21af0e / `34feeb09...`；universe rows 202；census rows 211；spotcheck rows 41；本報告不升格 `TEST_ENV_ONLY`，不宣稱 `host_authenticity_verified`、`formal_qualification`、`public_release`。
- **獨立性降級**：所有本輪 lane/classifier 與 Main 同模型家族；先前 round5 外審同為 DeepSeek V4.1 Flash 1214 家族。宣稱一律為 `SAME_FAMILY_REVIEW_NOT_CROSS_FAMILY`，不得用作跨家族獨立驗證。
- **未入帳**：`ENTRY-INPUT.json` 已備（census row count/sha），`superseded_pointer=null`、`ledger_pointer=null`；B 驗收工單入帳後才加 superseded 指標並 exact compare 列數。

## seeds

| seed_id | 說明 | captured | census rows | truth×disposition | 摘要 |
|---|---|---|---|---|---|
| SEED-AIKD | AIKD facts-only 無判定權 | True | HCS-S1-038 | HALF_SET_HONEST×EXPLICIT_NO_DO | AIKD facts-only runtime exists as candidate partial preview; decision authority explicitly disabled and guard fails closed; seed AIKD facts-only no adjudication |
| SEED-CEE | CEE 描述層 DESCRIPTIVE_ONLY | True | HCS-S1-039 | HALF_SET_HONEST×EXPLICIT_NO_DO | CEE v1 exists and policy declares cee_claim=DESCRIPTIVE_ONLY (decision 2026-12-20); however aes.cee_v1 is unreachable from real CLI closure (cli uses aes.cee); descriptive-only bou |
| SEED-SBB | SBB 函式庫層 | True | HCS-S1-040 | HALF_SET_HONEST×EXPLICIT_NO_DO | SBB is library layer (side-effect free); AES adapter aes.sbb_v1 is unreachable from AES CLI; canonical PA sbb_v1 exists and is consumed by PA chain/cli, but no direct runtime probe |
| SEED-OPA | 四轉換點 OPA enforce 未啟用 | True | HCS-S1-041,HCS-S6-041,HCS-S6-042,HCS-S6-047 | HALF_SET_HONEST×EXPLICIT_NO_DO | Pinned stdlib policy engine only; OPA/Cedar runtime imports forbidden by dependency-free guard; transition points disabled; seed evaluator OPA/Cedar |
| SEED-CEDAR | 四轉換點 Cedar runtime 未啟用 | True | HCS-S1-041,HCS-S6-041,HCS-S6-043,HCS-S6-047 | HALF_SET_HONEST×EXPLICIT_NO_DO | Pinned stdlib policy engine only; OPA/Cedar runtime imports forbidden by dependency-free guard; transition points disabled; seed evaluator OPA/Cedar |
| SEED-AIKD-TP | 四轉換點 AIKD decision authority 未啟用 | True | HCS-S1-038,HCS-S6-044 | HALF_SET_HONEST×EXPLICIT_NO_DO | AIKD facts-only runtime exists as candidate partial preview; decision authority explicitly disabled and guard fails closed; seed AIKD facts-only no adjudication |
| SEED-HERMES-TP | 四轉換點 Hermes/external host policy write 未啟用 | True | HCS-S6-045 | HALF_SET_HONEST×EXPLICIT_NO_DO | Transition Hermes / external host policy write explicitly PROPOSAL_ONLY, enabled=false, allowed draft_proposal/read_only_diff_review, prohibited active_policy_write/self_widening/a |
| SEED-WAVE5 | Wave5 排除 | True | HCS-S1-042 | HALF_SET_HONEST×EXPLICIT_NO_DO | Wave5 eval set explicitly excluded/deferred in P2 SCOPE/TRANSITION receipt; decision predates census; claim downgraded; seed Wave5 exclusion |
| SEED-R-02 | R-02 guardian timer | True | HCS-S7-034 | HALF_SET_HONEST×RETIRE | Legacy guardian routine pipeline retired; timer intentionally not repaired; historical receipts kept; replacement = direct Claude Code read-only harness / Orca second seat spec |
| SEED-R-04 | R-04 Owner boundary | True | HCS-S7-036 | HALF_SET_HONEST×EXPLICIT_NO_DO | Owner boundary (not residual); status=OWNER_BOUNDARY_CLAIM_CEILING_TEST_ENV_ONLY; single act: Owner authorizes an external host-trust claim/root; not pressed: remain TEST_ENV_ONLY; |
| SEED-R-09 | R-09 Owner boundary | True | HCS-S7-041 | HALF_SET_HONEST×EXPLICIT_NO_DO | Owner boundary (not residual); status=OWNER_BOUNDARY_USAGE_CEILING_NOT_RESIDUAL; single act: Owner provisions a non-admin principal; not pressed: software boundary not claimed agai |
| SEED-R-10 | R-10 Owner boundary | True | HCS-S7-042 | HALF_SET_HONEST×EXPLICIT_NO_DO | Owner boundary (not residual); status=OWNER_BOUNDARY_EVENT_TRIGGERED_NEW_MACHINE_OR_EXTERNAL_CLAIM; single act: Owner provides clean-machine host attestation; not pressed: remain l |
| SEED-R-14 | R-14 Owner boundary | True | HCS-S7-046 | HALF_SET_HONEST×EXPLICIT_NO_DO | Owner boundary (not residual); status=PARTIAL_FIXED_REMAINDER_OWNER_BOUNDARY_EVENT_TRIGGERED; single act: Owner authorizes external NRTV trust root/qualification; not pressed: no e |
| SEED-R1-A1 | round5 advisory R1-A1 | True | HCS-S8-012 | HALF_SET_HONEST×RESIDUAL_LEDGER | Non-blocking round5 advisory R1-A1 is disclosed in EXTERNAL-REVIEW-DELTA but not yet fixed in frozen subject; not in residual ledger; not in signed residual ledger -> propose NEW r |
| SEED-R1-A2 | round5 advisory R1-A2 | True | HCS-S8-013 | HALF_SET_HONEST×RESIDUAL_LEDGER | Non-blocking round5 advisory R1-A2 is disclosed in EXTERNAL-REVIEW-DELTA but not yet fixed in frozen subject; not in residual ledger; not in signed residual ledger -> propose NEW r |
| SEED-R1-A3 | round5 advisory R1-A3 | True | HCS-S8-014 | HALF_SET_HONEST×RESIDUAL_LEDGER | Non-blocking round5 advisory R1-A3 is disclosed in EXTERNAL-REVIEW-DELTA but not yet fixed in frozen subject; not in residual ledger; not in signed residual ledger -> propose NEW r |
| SEED-R1-A4 | round5 advisory R1-A4 | True | HCS-S8-015 | HALF_SET_HONEST×RESIDUAL_LEDGER | Non-blocking round5 advisory R1-A4 is disclosed in EXTERNAL-REVIEW-DELTA but not yet fixed in frozen subject; not in residual ledger; not in signed residual ledger -> propose NEW r |
| SEED-R1-A5 | round5 advisory R1-A5 | True | HCS-S8-016 | HALF_SET_HONEST×RESIDUAL_LEDGER | Non-blocking round5 advisory R1-A5 is disclosed in EXTERNAL-REVIEW-DELTA but not yet fixed in frozen subject; not in residual ledger; not in signed residual ledger -> propose NEW r |
| SEED-R1-A6 | round5 advisory R1-A6 | True | HCS-S8-017 | HALF_SET_HONEST×RESIDUAL_LEDGER | Non-blocking round5 advisory R1-A6 is disclosed in EXTERNAL-REVIEW-DELTA but not yet fixed in frozen subject; not in residual ledger; not in signed residual ledger -> propose NEW r |
| SEED-R-P1-01 | R-P1-01 | True | HCS-S7-026,HCS-S7-029,HCS-S8-004,HCS-S8-018 | HALF_SET_HONEST×RESIDUAL_LEDGER | Accepted-until: AMBP r23 spec verifier receipt is second-seat Claude Code 2.1.314 via OpenCode Go (deepseek-v4.1-flash) unsigned cross-harness review (authors=AES-main, signed_exte |
| SEED-R-P1-02 | R-P1-02 | True | HCS-S5-001,HCS-S5-002,HCS-S8-019 | HALF_SET_HONEST×EXPLICIT_NO_DO | Orca Manual read-only profile static 51/51 pass; live apply BLOCKED_OWNER_MUST_OPEN; T13 says Orca V5 not done; direct harness formalized |
| SEED-R-P1-03 | R-P1-03 | True | HCS-S7-029,HCS-S8-020 | HALF_SET_HONEST×RESIDUAL_LEDGER | 8 events / 4 residual ids; chain_ok=True; R-P1-03 effective closed by Owner amendment outside ledger; R-P1-02 absent; seed R-P1 ledger |
| SEED-R-P1-04 | R-P1-04 | True | HCS-S7-029,HCS-S8-021 | HALF_SET_HONEST×RESIDUAL_LEDGER | 8 events / 4 residual ids; chain_ok=True; R-P1-03 effective closed by Owner amendment outside ledger; R-P1-02 absent; seed R-P1 ledger |
| SEED-R-P1-05 | R-P1-05 | True | HCS-S7-029,HCS-S8-022 | HALF_SET_HONEST×RESIDUAL_LEDGER | 8 events / 4 residual ids; chain_ok=True; R-P1-03 effective closed by Owner amendment outside ledger; R-P1-02 absent; seed R-P1 ledger |
| SEED-T11 | T11 監看 | True | HCS-S7-031,HCS-S7-047 | HALF_SET_MASQUERADING×RESIDUAL_LEDGER | T16/CLOSEOUT claim T11/T12 written into policy pack/ledger standing section, but canonical policy pack has no T11/T12 standing block and RESIDUAL-LEDGER still 8 events/no append; o |
| SEED-T12 | T12 監看 | True | HCS-S7-031,HCS-S7-048 | HALF_SET_MASQUERADING×RESIDUAL_LEDGER | T16/CLOSEOUT claim T11/T12 written into policy pack/ledger standing section, but canonical policy pack has no T11/T12 standing block and RESIDUAL-LEDGER still 8 events/no append; o |
| SEED-PATCH-RULES | patch 規則機械強制 | True | HCS-S6-046,HCS-S6-048,HCS-S7-049 | HALF_SET_MASQUERADING×RESIDUAL_LEDGER | policy_runtime.make_guardian_review(subject_digest, decision='PASS', fresh_context=True) returns a finalized AES_INDEPENDENT_GUARDIAN_REVIEW_V1 receipt from caller inputs; amendmen |
| SEED-MODEL-CHAIN | MODEL-CHAIN 回寫 | True | HCS-S8-008 | HALF_SET_HONEST×OWNER_TRUE_GATE | MODEL-CHAIN-DECISION status=CANDIDATE_PENDING_OWNER_ACCEPTANCE owner_acceptance=PENDING active_routing_changed=False; not written back to active routing/policy; TUNED-PACKAGE indep |
| SEED-CLASS-R-01 | CLASS-R-01 承接 | True | HCS-S6-040 | HALF_SET_MASQUERADING×PATCH_BASE | CLASS-R-01 in P1-BACKLOG is DISPOSITIONED_P1 with NONE residual and no policy change/ledger entry; policy evaluator allows GIT_PUSH_BRANCH OWNER_BRANCH AUTO with evidence even for  |
| SEED-OPA-CEDAR | evaluator OPA/Cedar | True | HCS-S1-041,HCS-S6-041,HCS-S6-047 | HALF_SET_HONEST×EXPLICIT_NO_DO | Pinned stdlib policy engine only; OPA/Cedar runtime imports forbidden by dependency-free guard; transition points disabled; seed evaluator OPA/Cedar |
| SEED-EDL | EDL 宣稱 | True | HCS-S8-007 | HALF_SET_HONEST×NEXT_STAGE_MAKER | Current r20 EDL report status IMPROVED with same_oracle=true, version 1.1.2/r20 matches, but tier=B_REAL_TASK_FIXTURE (toy add fixture, not real repo defect); raw_sha256 matches LF |
| SEED-DOCTOR-LF-HASH | doctor LF-hash | True | HCS-S9-005,HCS-S9-007 | HALF_SET_HONEST×NEXT_STAGE_MAKER | LF-normalized CKRS temp tree accepted by doctor ok=True tree_variant=LF_NORMALIZED_OFFICIAL_ZIP tree=656278032f96; raw repo tree accepted exact=True tree=c3c33712b552; cache r23 re |
| SEED-TUNED-ROUTING | Tuned 包/active routing | True | HCS-S5-006,HCS-S8-008,HCS-S8-009,HCS-S8-011 | HALF_SET_HONEST×OWNER_TRUE_GATE | T02 dual-run + Tuned package candidate; active_routing_changed=false; owner_acceptance PENDING; model chain not switched |
| SEED-R-FLEET-01 | R-FLEET-01 | True | HCS-S7-050 | HALF_SET_HONEST×RETIRE | Fleet ticket R-FLEET-01 S blocker was P1 clean basis unconfirmed; P1 CLOSEOUT v2 is converged (Gate A pass, round11 PASS, all five conditions met) and P2 sealed; fleet PACKET p1_cl |
| SEED-R-FLEET-02 | R-FLEET-02 | True | HCS-S7-051 | HALF_SET_HONEST×RESIDUAL_LEDGER | R-FLEET-02 (M) staged M residual in fleet packet; global_ledger_admissible=True; not appended to AES ledger; reason: STAGED_NOT_APPENDED_TO_AES_LEDGER; global_ledger_admissible=Tru |
| SEED-R-FLEET-03 | R-FLEET-03 | True | HCS-S7-052 | HALF_SET_HONEST×RESIDUAL_LEDGER | R-FLEET-03 (M) staged M residual in fleet packet; global_ledger_admissible=True; not appended to AES ledger; reason: STAGED_NOT_APPENDED_TO_AES_LEDGER; global_ledger_admissible=Tru |
| SEED-R-FLEET-04 | R-FLEET-04 | True | HCS-S7-053 | HALF_SET_HONEST×RESIDUAL_LEDGER | R-FLEET-04 (M) staged M residual in fleet packet; global_ledger_admissible=True; not appended to AES ledger; reason: STAGED_NOT_APPENDED_TO_AES_LEDGER; global_ledger_admissible=Tru |
| SEED-R-FLEET-05 | R-FLEET-05 | True | HCS-S7-054 | HALF_SET_HONEST×RESIDUAL_LEDGER | R-FLEET-05 (M) staged M residual in fleet packet; global_ledger_admissible=True; not appended to AES ledger; reason: STAGED_NOT_APPENDED_TO_AES_LEDGER; global_ledger_admissible=Tru |
| SEED-R-FLEET-06 | R-FLEET-06 | True | HCS-S7-055 | HALF_SET_HONEST×RESIDUAL_LEDGER | R-FLEET-06 (M) staged M residual in fleet packet; global_ledger_admissible=True; not appended to AES ledger; reason: STAGED_NOT_APPENDED_TO_AES_LEDGER; global_ledger_admissible=Tru |

## classification

- 分類者：Main 依機械規則產生，之後由獨立 context 原生 classifier 子代理抽樣重分類；皆同模型家族（獨立性降級）。抽核明細見 `classification/SPOTCHECK.json`、`classification/CLASSIFICATION.jsonl`。
- 分類理由/嚴重度/owner/trigger/expiry/到期後果逐列在 `census/CENSUS.tsv` 與 `census/CLASSIFICATION.tsv`。
- 本表為 B 驗收工單入帳與 MAKER 擴編工單輸入；**完成即停，修補/擴編待 Owner 授權**。
