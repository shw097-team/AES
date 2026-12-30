# AMBP｜票73 AES 證據三層形狀（薄本）

- **Ticket:** 73（收斂版，唯一有效形狀）
- **Baseline:** `AES@dff052d98ac71404505d77b48f48c2f10da4a235`
- **Status:** `AMBP_AUTHORIZED_BY_OWNER_TICKET73`（本票已授權形狀內自動採用；超出即停）
- **Claim ceiling:** `TEST_ENV_ONLY`；`host_authenticity_verified=false`
- **Shape:** 段1 事實核銷 → 段2 薄 AMBP → 段3 施工（一票一房；段間自動續跑；真門逐門停）

## 1. Scope and cutover

1. 新證據預設**不入 repo**，只入 bundle 熱索引與 CAS 冷庫；repo 僅保留 bundle metadata／根雜湊／墓碑帳／狀態帳。
2. 切換日期（一行權威）：**2026-12-30（UTC+8）起，新證據一律以 bundle + CAS 為準；切換前舊目錄以原目錄為準；同一邏輯路徑兩邊衝突時 fail-closed，凍結該批退役。**
3. 本票只 additive、可回滾（棄用 bundle／CAS 指針）；舊目錄（`evidence/`、`closeout-2026-12-30/`、`plugin-dist/`、`AMBP/`、`release/`）原封不動，只複製不搬移／不刪除。
4. 不做：history rewrite／filter-repo、force push、LFS、新 repo、抽樣驗收、只存 hash 刪 A 級原文、CAS GC、chunking/delta、Merkle/inclusion proof、domain separation 驗收、Sigstore/Rekor、LangSmith/Langfuse/OTel、DVC、OCI、GitHub attestations、restic/borg/kopia 取代冷庫本體。

## 2. Frozen data schemas

### 2.1 CAS cold store

- Address: `sha256(whole file bytes)`（不做 chunking／delta）；layout:
  `objects/sha256/<first2>/<next2>/<full64hex>`.
- Write discipline: temp file in same directory → fsync → verify temp SHA-256 → atomic rename → mark object read-only → read back and recompute SHA-256.
- CAS is append-only-in-effect during this ticket: objects are never deleted and no GC exists.
- Duplicate digest: if object exists, verify bytes equal digest; mismatch = `CAS_CORRUPT` fail-closed.
- Non-authoritative copies live only as references; canonical content is never moved out of source while copying.

### 2.2 Hot index bundle (`evidence-bundle/`)

`bundle.jsonl` is canonical ASCII JSONL (sorted keys, compact separators, `ensure_ascii=true`):

- **Line 1 header:** `schema_version` (1), `kind` (`AES_EVIDENCE_BUNDLE_HEADER`), `ticket` (`"73"`), `sealed_version` (baseline commit or sealed label), `claim_ceiling` (`TEST_ENV_ONLY`), `expected_rows` (integer), `bundle_id`.
- **Claim rows:** sorted by `claim_id`; each row has:
  `claim_id`, `claim_text`, `verdict`, `counts` (`{"numerator": int, "denominator": int}`), `evidence_digest` (`sha256:<64hex>`), `store_id` (`cas://sha256/<64hex>`), `grade` (`A|B|C`), `residual_id` (string or null), `producer`, `supersedes` (string or null).
- No absolute paths in bundle rows or `store_id`; logical store pointer only.
- `root.json`: `schema_version`, `kind` (`AES_EVIDENCE_BUNDLE_ROOT`), `bundle_id`, `root_hash`, `leaf_count`, `header_digest`, `prev_root_hash`, `created_at`.
- **Root rule:** `leaf_hash_i = sha256(canonical row bytes)`; `root_hash = sha256(ASCII concatenation of sorted leaf_hash_i hex strings)`; `leaf_count = number of claim rows`; `prev_root_hash` = previous root hash or null if first; `roots.jsonl` append-only chain records every root and must link `prev_root_hash` to prior `root_hash`.
- `tombstones.jsonl`: append-only, never deleted; each row has `tombstone_id`, `deleted_what` (logical relative path only), `rule`, `when`, `original_digest`, `approval_gate`, `prev_hash`, `entry_hash`. No sensitive content; no absolute paths.
- `state-ledger.jsonl`: one row per source file: `logical_path`, `digest` (`sha256:...`), `bytes`, `file_grade`, `effective_grade`, `rule_id`, `state` ∈ `{UNMIGRATED(未遷), VERIFIED(已驗), RETIRED(已退役)}`. `RETIRED` requires a matching tombstone and A-grade three-copy proof.
- `manifest-a-grade.json`: A-grade items with `digest`, `bytes`, `repo_paths`, `cas_store_id`, `offsite_store_id`, status; anchored to `bundle_root_hash`.

### 2.3 Fail-closed closeout path

Canonical AES evidence closeout is a single atomic operation (`src/aes/evidence_lifecycle.py::closeout`; CLI `python -B -m aes.evidence_lifecycle closeout`):

1. copy all configured source trees into CAS and verify readback;
2. grade every file and aggregate per digest by highest grade;
3. build bundle + root chain + state ledger;
4. verify bundle, root, state, tombstones, and CAS;
5. only then emit `closeout-receipt.json`.

Any failure stops before success receipt. There is no accepted shape where bundle generation or CAS ingest is a separate post-closeout command.

Query one claim: `python -B -m aes.evidence_lifecycle query --bundle-dir <dir> --claim-id <id> [--cas-root <cas>]`.

## 3. Frozen grading criteria

Raw-byte SHA-256 is identity; grade order `A > B > C`. Builder-supplied grade metadata is ignored; a lower builder claim is recorded `BUILDER_DOWNGRADE_REJECTED` and never applied.

| Rule | Grade | Machine predicate (path/role) |
|---|---|---|
| `H1_CLOSURE_RECEIPT` | **A** | closeout/closure receipt names, `P1-CLOSURE`, `P2-CLOSURE`, `CB01-CLOSURE`, `FINAL-GATE`, or under `closeout-YYYY-MM-DD/` |
| `H2_RAW_TEST_OUTPUT` | **A** | `raw/`, `test-output`, `pytest`, `junit`, `.stdout`, `.stderr`, `.exit`, `.log`, `.jsonl` raw output |
| `H3_EXTERNAL_REVIEW` | **A** | `external-review`, `independent-audit`, `fsar`, `verdict`, `review-round`, `second-seat`, `audit` |
| `H4_OWNER_ACCEPTANCE` | **A** | `OWNER-ACCEPT/ACCEPTANCE/AUTHORIZATION/GRANT`, `raw-owner-turn`, `acceptance` |
| `H5_RESIDUAL_LEDGER` | **A** | `residual`, `open-hold`, `gap-register`, `backlog`, `doubt` |
| `H6_FROZEN_CRITERIA` | **A** | `freeze/frozen/seal/criteria/baseline`, `sources.json`, `dag.tsv`, `cases.tsv`, `scope.json`, `oracle-lock`, standard/package pins, `AMBP/**/bundle/` |
| `U1_UNKNOWN_DEFAULT_A` | **A** | no rule matches, parse error, missing provenance, disputed/ambiguous role |
| `C1_NON_AUTHORITATIVE_COPY` | **C ref** | mirror/copy roots (`plugin-dist/**`, `closeout-*/**/plugin-dist/**`, installed/rolled-back/archive copies) AND exact digest exists as canonical ref outside copy roots |
| `C2_REGENERABLE_ARTIFACT` | **C** | deterministic build output under `plugin-dist/**` with frozen producer recipe |
| `C3_MINIMAL_RESIDUAL` | **C** | explicit ticket-frozen minimal residual record; never allowed for hard-A |
| `B1_DERIVED_SUPPORT` | **B** | remaining docs/reports/summaries/indexes/supporting data with recognized text extension |

Rules: hard-A never downgraded; unknown/disputed defaults A; same digest across multiple refs takes highest grade; builder cannot self-downgrade; C-grade regeneration not verified is registered `UNVERIFIED` residual and not physically deleted; B-grade is not physically deleted until retention is defined; A-grade retirement is blocked if original is missing from any required copy.

## 4. Waves

| Wave | Allowed effect | Exit evidence |
|---|---|---|
| 0 | baseline freeze, cutover rule, `.gitignore`, three-state ledger, protected-path list, copy-only anchors; ticket-71 write-set partition | wave0 receipt + state ledger + protected tree digest |
| 1 | full copy of `evidence/`, `closeout-2026-12-30/`, `plugin-dist/`, `AMBP/` into CAS; whole-file SHA-256 fanout; atomic temp/write/readback; read-only objects; no GC | CAS ingest + readback receipt |
| 2 | bundle JSONL, canonical serialization, root hash + prev chain, tombstones, claim query, closeout path fail-closed | bundle verify + integration test |
| 3 | hard-A/downgrade full scan, second-seat review, secret scan, A-grade 3-copy manifest + root compare, restore drill, negative tests, protected tree zero diff, LKG doctor, dangling-reference resolver | acceptance four-zero receipt + residuals |
| 4 | gates only: ① offsite location ② additive push ③ retirement package ④ closeout accept | Owner gate decisions; do not run without Owner |

## 5. Acceptance

- Four zeros: A-grade missing originals = 0 (in repo+CAS; offsite explicitly reported if gate1 blocked), digest mismatches = 0, protected-path tree differences = 0, batch reconciliation differences = 0.
- Mandatory negative tests: missing row or changed verdict must change root hash and fail; corrupt or missing CAS object must fail closed; A-grade missing original must block retirement.
- Secret scan runs once before offsite/push; hits are quarantined by file, listed, and reported; no secret values are persisted.
- A-grade manifest lists repo / CAS / offsite copies; root comparison checks manifest `bundle_root_hash` against current bundle root.
- Restore drill: take from offsite copy, restore to temp dir, treat PC CAS as unavailable, verify every A-grade digest. If no compliant offsite exists, record `OFFSITE_UNVERIFIED` and block gate ③ retirement; a local analog drill is labeled non-offsite only.
- Protected paths (P2 seal, release archives, tag anchors, old dirs) tree digest zero difference; LKG restore + doctor run; dangling references delivered as resolver table + UNVERIFIED list, not a closeout gate.

## 6. Nine-dimension delta (only four changed; rest inherit)

| Dimension | Disposition | Delta / anchor |
|---|---|---|
| 用戶現況 | 引用既有定案 | AES 1.1.2/P2 私人夠用；repo 6438 檔、225.67 MB、重複 46.44% |
| 原始意圖 | 引用既有定案 | 證據不再肥大、三層收斂、不加企業證明層 |
| 設計升級原意 | 引用既有定案 | 把證據治理放回內容定址＋熱索引，而非更多流程 |
| 需求痛點 | 引用既有定案 | repo 肥大；證據與被測物混放；退役無安全前提 |
| 技術選型 | **delta** | stdlib whole-file SHA-256 CAS + canonical JSONL bundle + flat salted-free sorted-hash root；不用 Merkle/DVC/OCI/restic 冷庫本體 |
| 目標 | **delta** | repo 工作樹瘦身（clone/歷史未瘦）；新證據預設不入 repo；A 級可安全退役且可還原 |
| 要求 | **delta** | A/B/C 事前凍結分級、硬 A 不降級、未知預設 A、fail-closed 結案路徑、三態帳、append-only 墓碑、secret scan 與演練 |
| 功能 | **delta** | CAS ingest/readback、bundle/root/tombstone/state ledger、單指令 claim query、grade scan、restore drill、resolver |
| 能力 | 引用既有定案 | 上限維持私用夠用五條件與 TEST_ENV_ONLY；不升企業證明／SLSA／正式 qualification |

Source anchors for the inherited five dimensions are the Owner ticket 73 text, `AGENTS.md`, and the stage-1 CKRS report; no new enterprise-proof layer is authorized.
