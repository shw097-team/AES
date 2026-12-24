# T07 Fresh-Context Adversarial Review

## 0. Verdict

- **Decision: `ACCEPT`**
- **Blocking findings: none**
- **Nonblocking corrections: 7**
- **Claim ceiling:** `TEST_ENV_ONLY`; `host_authenticity_verified=false`
- **Review mode:** read-only adversarial recheck of the deliverable, matrices, raw lane evidence, and selected raw session ordinals. No product/session/report files were modified.

The main conclusion is supported and appropriately scoped: the claim that the entire AES history only upgraded the AES body is contradicted by real v0.5-v0.7 child candidate/commit/tag/release/test evidence, while the delivered `v1.0.0/r14` snapshot (AES `328e0e7`) does show inner-chain responsibilities implemented in AES and the three child artifacts lacking independent commits, tags, releases, and same-tree tests. The snapshot-mixing and count/citation defects below should be corrected, but they do not overturn the headline verdict.

## 1. Answers to the six review questions

1. **Main conclusion:** `全期只升 AES` is directly contradicted by v0.5-v0.7 records; `v1.0.0/r14` narrowing is supported by the baseline commit/artifacts. The deliverable is not an unqualified universal claim: it explicitly scopes the positive finding to the v1.0.0/r14 delivered snapshot and excludes in-flight remediation.
2. **Owner intent vs AI proposal:** correctly separated. Owner explicitly defines the four-component AES full stack (`S03:4274`, claims H041/H042) and asks about joint PA-ASES×CKRS upgrade (`S04:17`); independent version lines are an AI proposal (`S04:1651-1658`). v0.6/v0.7 child upgrades are genuine counterexamples. The same-number `1.0.0` requirement is correctly left `NOT_ESTABLISHED`; r14 `REQ-AES-107` requires a version matrix, CR/entity evidence, and consistency rather than all children named `1.0.0`.
3. **Time boundaries:** this is the main weakness. T04/T05 aggregate data captured after the concurrent `01a2a379` remediation began at 01:26Z, while their narrative describes the 01:17Z baseline. See NB-01. This is a snapshot-label/evidence-mixing defect, not a reversal of the verdict, because the added files were uncommitted/untracked and no child commit/tag/release existed by the 01:33Z cutoff.
4. **Numbers/hashes:** the headline counts and hashes are internally consistent: `783/763/180/583`, `19/19`, `262`, `332 passed/2 skipped`, `51/51`, `42 passed/1 failed`, `3 failed`, and child hashes all reconcile, with the corrections in NB-02/NB-03/NB-06.
5. **Seven dimensions and RCA/repair:** all seven requested dimensions are present; RCA separates direct causes, contributing factors, two root-cause hypotheses, severity, counterevidence, and a P0/P1 remediation route. R1 should continue to be described as a high-confidence causal inference rather than a directly observed mental intent.
6. **Unverified claims:** remote non-existence of child releases, post-cutoff remediation completion, the full child test suites, and any runtime-crash claim remain unverified; the deliverable mostly states these limits correctly.

## 2. Blocking findings

None.

The `v1.0.0` narrowing conclusion does not depend on the later remediation state: AES commit `328e0e7` contains 17 `*_v1.py` modules plus `v1_audit.py` as AES-side v1 modules; the packaged CKRS ZIP is `0c52b331...` (63 files, tree `25df2984...`) with only the two-file/three-line tracked diff from v0.6.0 and three failing direct tests; Compiler has the uncommitted six-line PACK04 projection; FDE's baseline delta is relabel/repack only. All remain short of an independent committed/released/verified child upgrade.

## 3. Nonblocking corrections

### NB-01 (high, nonblocking): Separate baseline-artifact snapshot from mid-remediation worktree state

- T01 `mount-and-baseline.json` was generated at `01:17:10Z`; T04 matrix at `01:28:16Z`; T05 matrix at `01:29:48Z`; T03 cutoff is `01:33:00Z`; boundary capture is `01:42:55Z`.
- Raw session `01a2a379` ordinals `5683` (`01:26:01Z`), `5718` (`01:26:57Z`), `5854` (`01:29:47Z`), and `5861` (`01:29:53Z`) already show post-baseline child-remediation writes: CKRS `knowledge_v1.py`; PA `*_v1.py` modules; PA `scripts/build-plugins.py` and rebuilt ZIPs.
- T04 matrix itself contains raw status `? plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py` at line 35, while its `untracked` array at lines 42-44 omits it. T04 report and deliverable therefore understate the live worktree at the matrix timestamp when they say only two modified files plus one untracked ZIP.
- T05 matrix's `working_tree_changes` at lines 20-26 is the 01:16:58Z pre-remediation status, while `final-repo-status-and-scan.txt` at 01:29:59Z shows `M scripts/build-plugins.py` and untracked `src/pa_ases/*_v1.py`.
- **Required correction:** add an explicit per-read timestamp table and label the two views separately: (a) **original v1.0.0 packaged/committed snapshot** (AES `328e0e7`, CKRS tree/zip `25df.../0c52...`, PA baseline ZIPs `44b579.../a51a25...`); and (b) **live worktree at 01:28-01:33**, including partially present untracked remediation files. Restrict statements such as “CKRS 0.7 僅兩檔三行 WIP” and “FDE 純重標” to the original packaged artifact/baseline state. Keep the statement that remediation was uncommitted and excluded from the original delivery.

### NB-02 (medium): Correct the `18 個 *_v1.py` count

At AES `328e0e7`, `src/aes/` contains **17** files ending in `_v1.py` (`binding_v1.py` through `tools_v1.py`) plus `v1_audit.py`; there are not 18 files matching `*_v1.py`. If the intended number is “18 v1-named modules”, say `17 個 *_v1.py + v1_audit.py`. Update deliverable lines 26, 38, 121, 168, crosswalk C05/direct cause 1, and T03 report line 104.

### NB-03 (medium): Reconcile T03 metadata counts

`lanes/codex-sessions/report.md:6` says `session_index.jsonl` has 719 lines and SQLite has 2702 threads; `session-corpus.json` records `index_line_count=696` and `sqlite_thread_rows=2706`. These are moving metadata sources and do not affect the internally consistent corpus totals, but the report should cite the values actually stored in `session-corpus.json` or mark them as an observation timestamp.

### NB-04 (low): Fix crosswalk claim IDs for Owner-explicit stack scope

Crosswalk C01 cites `H023/H043` as the Owner prompt listing the four components. H043 is a derived assistant claim at S03:4499 (“單一 Owner、Native-first、薄控制面”). The correct Owner-explicit claims are H041 and H042 at S03:4274; H023 at S03:21 covers the full-stack capability list. Replace `H043` with `H041/H042`.

### NB-05 (low): Disambiguate `REQ-AES-018`

The current r14 file `AES/AMBP/blueprint/02-domain-requirements.md:21` has a different REQ-AES-018 text; the “freeze does not prohibit candidate branch/version” clause is in the historical AMBP r6 source `S16:2654` and `S16:2662`. Cite the historical AMBP revision/path explicitly. Also tighten deliverable line 52: r14 `REQ-AES-114` is the Native PLAN LANE rule, not itself a child-versioning requirement; `REQ-AES-107`, `REQ-AES-126`, and `REQ-AES-129` better support the stated version/provenance/acceptance requirements.

### NB-06 (low): Mark 332/51 as session-reported until direct raw receipt is cited

The raw session ordinals 4151 and 4190 contain the exact `332 passed, 2 skipped` and `51/51` text; however the copied RCA lane evidence does not include the underlying pytest/full-scope raw files. The numbers are consistent and acceptable under `TEST_ENV_ONLY`, but the report should label them “session-reported final receipt” and cite the raw rollout ordinals, rather than implying the RCA reran those suites.

### NB-07 (low): Fix stale bookkeeping and one evidence path

- T04 report's `evidence/files/artifact-analysis.json` should be `lanes/ckrs-chain/evidence/artifact-analysis.json`.
- `TASKS.md` and `DAG.tsv` still mark T02-T06 unchecked/TODO (and T01's mount-readback subitem unchecked) although outputs exist; update before T08.
- If exact baseline reproducibility is required, state that `session-corpus.json` is a frozen 01:33Z snapshot while the live index/SQLite/counts continued changing.

## 4. Verified claims and numbers

| Item | Adversarial check |
|---|---|
| History coverage | 19/19 files, `2,617,438` bytes, `40,847` lines, 262 unique claims; every claim quote matched its cited source span; authority split 41 owner-explicit / 115 agent-proposal / 106 derived. |
| Session coverage | `783` physical JSONL → `763` unique threads (20 extra segment files across 11 multi-file threads); `180` included (`10` user/main + `170` subagent) + `583` excluded = `763`; root-group counts sum to `180`; excluded reasons sum to `583`; no included `updated_at` exceeds cutoff. |
| Historical counterevidence | v0.5 `667b672`/`10135b6`; v0.6 `3203256`/`5b8d819` with tags/push/4 Releases; v0.7 `1323841`/`cca5fbe` with tags/push/4 Releases, tests, and plugin install/list readback. Raw rollout checks confirm the key commits/ordinal outputs. |
| r14 same-number rule | Owner at o4450 asks whether children are also 1.0.0; assistant at o4455 announces alignment; o4487 trial edits and o4558 restore; r14 `REQ-AES-107` at line 110 requires matrix/entity evidence, not all-same 1.0.0. |
| AES v1 implementation | Commit `328e0e740a8ac20703828b97663ed23c6776b180`, tree `5810d563...`; `src/aes` has 17 `*_v1.py` plus `v1_audit.py`; audited modules do not import/run `pa_ases` or `ckrs_runtime` (binding_v1 only contains path strings). |
| CKRS | HEAD `1323841667...` = tag `v0.6.0`; 0 commits after; no `v0.7.0` tag; no configured remote; tracked diff 2 files, 3+/3-; runtime `__version__="0.6.0"`; capabilities 18 (only version differs), 69 commands, 9 extensions; ZIP `0c52b331...`, 282,367 bytes, 63 files, tree `25df2984...`; `build_release_v1.py:113-124` rebuilds from live tree; extracted 3 direct tests fail. New cache created `01:14:25Z` during T01. |
| Compiler | PA HEAD `cca5fbe...`, tags Compiler 0.4.0/FDE 0.2.0; worktree ZIP `44b57950...`, 8,095 bytes, 8 members; `compiler.py:118-123` +6 lines; targeted PA result `1 failed, 42 passed`; ZIP plugin.json CRLF vs dist LF. |
| FDE | PA HEAD `cca5fbe...`; baseline worktree ZIP `a51a2566...`, 10,294 bytes, 10 members; baseline source/skill/reference/test delta none; new cache 10 files differs from old only in plugin.json; default Python cannot import `pa_ases`; packaged version remains 0.1.0. |
| Binding proof | `binding_v1.py` at `328e0e7` lines 206/215/224 hardcode absent legacy cache paths; empty-HOME probe returns `ok=true`, `errors=[]`, empty cache versions; in-memory negative probe passes after corrupting tree/archive/runtime hashes, runtime path, source/cache version, failing only on version-label mismatch. |
| AES/remediation snapshots | Later boundary at `01:42:55Z` shows many modified/untracked files, including `src/aes/child_runtime.py` and child `*_v1.py`; no evidence at cutoff of child commit/tag/release. |

## 5. Cannot establish

1. That no remote/upstream child `0.7/0.5/0.4` artifacts exist elsewhere: both child repos have zero configured remotes.
2. That remediation after T03 cutoff is complete or released; all such state is `UNVERIFIED` and must not be counted toward the original v1.0.0 delivery.
3. That R1 (“集中施工位置滑移” to “集中實作／發布所有權”) was an intentional decision; it is an inferred causal mechanism, albeit strongly supported by timeline/doc language. R2 is directly evidenced.
4. That a runtime crash or full regression exists: not claimed and not proven; test evidence is targeted.
5. Independent re-execution of `332 passed, 2 skipped` and `51/51`: confirmed as session-reported receipts, not rerun by T03/T07.

## 6. Checked locators (summary)

See `review.json` for the full machine-readable `checked_locators`. Primary checks included:

- `deliverable/AES_CKRS_LOOP_RCA.md:8-9,26-38,57,66-69,95-126,132-156,164-197,220-227`
- `evidence/crosswalk.json` C01-C12, `evidence/mount-and-baseline.json`, `evidence/discriminating-binding-empty-home.json`, `evidence/snapshot-boundary.json`
- `lanes/history-intent/{report.md,claims.jsonl,source-index.json}`
- `lanes/codex-sessions/{report.md,session-corpus.json,sessions.jsonl}` and raw `01a2a379` ordinals 4151/4190/4450/4455/4487/4558/5683/5718/5854/5861
- `lanes/ckrs-chain/matrix.json:5,23-44`, `evidence/git/{01_head_branch_status.txt,32_final_status.txt}`, `evidence/artifact-analysis.json`, `evidence/tests/*.txt`
- `lanes/compiler-fde-chain/matrix.json:14-34,133-139,602,1369`, `evidence/{git-status.txt,final-repo-status-and-scan.txt,pytest-targeted-compiler-fde-raw.txt,pytest-aes-binding-compiler-fde-targeted-raw.txt}`
- `AES/AMBP/blueprint/02-domain-requirements.md:110,117,121`; historical `S16:2654,2662`; AES commit `328e0e7` tree/README/build script.

