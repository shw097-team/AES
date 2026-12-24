# RUNNING-HARNESS — AES inner-chain remediation validation harness

## Scope and claim ceiling

- Canonical copy: `handoff/validation/` inside `research/aes-inner-chain-remediation-plan-2026-12-24/`.
- 25 required cases `R-01..R-25`; `claim_ceiling=TEST_ENV_ONLY`, `host_authenticity_verified=false`.
- Never edit `oracle-remediation.json` / `exact-set.txt` / lock to make red green. Fix owner repo or stop with HOLD.
- Real remote post requires `GITHUB_TOKEN` or `GH_TOKEN` in environment (memory only; never written). Fixture self-test sets `AES_REMEDIATION_FIXTURE=1` only locally.

## Commands (PowerShell)

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
$V = '<workspace>\research\aes-inner-chain-remediation-plan-2026-12-24\handoff\validation'
$WS = '<clean-root>'

# 0) New-session preflight (use active lock created BEFORE candidate copy)
python -B "$V\scripts\refresh_baseline_lock.py" --workspace $WS --authorization-rel '<control-rel>\OWNER-AUTHORIZATION-2026-12-24-r15-inner-chain-closure.md' --out '<outside-repo>\baseline-lock.active.json'
python -B "$V\scripts\preflight.py" --workspace $WS --lock '<outside-repo>\baseline-lock.active.json' --profile full --json-out '<outside-repo>\raw\preflight.json'

# 1) Baseline red (pinned committed trees via git archive)
python -B "$V\scripts\verify_remediation.py" --workspace $WS --mode baseline --report '<outside-repo>\raw\baseline-report.json'

# 2) Post acceptance (clean final commit + installed cache; report outside clean worktrees)
python -B "$V\scripts\verify_remediation.py" --workspace $WS --mode post --install-root "$env:USERPROFILE\.codex\plugins\cache" --report '<outside-repo>\raw\post-report.json'

# 3) Reproducible synthetic self-test: positive 25/25 + HOLD 25/25 + 15 mutants FAIL
python -B "$V\scripts\run_selftest.py" --lane-dir $V
```

## Exit-code semantics

| Exit | Verdict | Meaning / action |
|---:|---|---|
| `0` | `PASS` / `READY` | All required conditions pass; self-test positive return 0. |
| `1` | `FAIL` / `STOP` | One or more required cases fail / preflight stop. Fix source or hold. |
| `2` | `FAIL_CLOSED` | Oracle/exact-set/registry mismatch or config error; nothing accepted. |
| `3` | `PRECONDITION_FAILED` | Post invoked on dirty worktree/missing repo. Commit / use clean worktree. |

## Key r1 harness behavior

- **R-03 installed-only**: copies pinned AES/CKRS/Compiler/FDE cache dirs into clean temp HOME under scratch; runs non-workspace cwd with no `PYTHONPATH`/workspace env; asserts `aes`, `child_runtime`, `trust_anchors`, `knowledge_v1`, `assure_v1` __file__ all inside staged cache and not workspace; executes assure parser.
- **R-17 tests**: AST-discovers category test functions; stages cache into clean HOME/cwd; pytest `--import-mode=importlib` with `PYTHONPATH` only from staged cache; parses junit for >=4 passed, 0 fail/error/skip and all 4 categories passed.
- **R-10 scopes**: checks active root rows T138–T149 + T209–T225; repo-prefixed single owner per task; no broad tokens; pair-wise no overlap including directory prefixes; v1/tests covered.
- **R-11 CR**: reads `AMBP/governance/CR-CLOSURE-AMENDMENT-R15.tsv`; requires focused CRs CLOSED*, existing workspace paths, at least one canonical child module + child test + receipt, and no AES facade.
- **R-12 mirror**: reads `AMBP/MIRROR-SYNC.json`; requires immutable manifest covering exactly every file under AMBP/r14 at baseline commit, current bytes equal baseline git objects, every AMBP/r15 file declared in active_pairs or r15_only, active root/r15 byte parity + manifest hashes, and active root CR-REGISTER.{tsv,md} append-only vs baseline bytes.
- **R-14/R-15 remote grant boundary**:
  - valid grant → local child checks + approved GitHub origin (fixture-only local bare in selftest) + actual `git ls-remote` namespaced refs + actual AES refs + actual asset bytes (GitHub release API in real mode) matched to local ZIP hashes; no local JSON-only trust.
  - no grant → R-14/R-15 return PASS with `conditional_status=HOLD_NO_RELEASE` only if sealed readback states `status=HOLD_NO_RELEASE`, `claimed_published=false`, empty assets and empty remote SHAs, AND `evidence/r15/remote/publication.json` has no PUBLISHED/claimed_published/assets claim; any stale publication claim fails. 25/25 can pass without grant.
- **R-19/R-21**: native PA producer contract (no PA `run_exact_set` modification): `AES/evidence/remediation/subject/subject.json` holds independent lock/profile/product/child/oracle/exact manifest; PA `assure.run_exact_set(subject_dir=.../subject, out_dir=.../remediation, raw_dir=.../remediation/raw, scope=remediation-post, subject_label=aes-r15-remediation)` emits native receipt whose `subject_tree_digest` is PA's own `tree_digest(subject_dir)` and `raw_ref` is `raw/<run_id>/<case>.json`. R-19 feeds actual 25-case receipt to unchanged `assure.consume` with raw_root=remediation dir and requires tamper rejection; R-21 independently recomputes subject.json + PA tree_digest and verifies all raw/case/remote seals.
- **R-16 docs**: requires AES (README/RELEASE/HANDOFF/CLOSEOUT), AMBP active/r15 README, CKRS (README/AGENTS/RELEASE-STATUS/VERSION.json), PA (README/AGENTS/QUALIFICATION-STATUS); checks versions, production v1 semantics, runtime packaging, cache pin, r14 immutable snapshot wording, no stale S0 claim.
- **R-04**: resolver fixture versions derived from `pins['ckrs']`; stale 0.6 fixture only as negative.

## Failure handling

1. Read `summary.failures` and each case `observed.errors` / subprocess return code.
2. Never treat skipped/absent/metadata-only/stale-cache/dirty-WIP as pass; keep report + stdout/stderr.
3. Fix canonical owner repo, commit, rerun on clean tree. R-18/exit 2 stops all accepted gates.
4. Tampered/unsealed receipt must be regenerated from actual run; for R-19/R-21, do not patch only digest—rebuild receipt+raw from actual post execution and independent subject.
5. For preflight STOP (dirty/auth/oracle/toolchain), record conditions and do not build on that tree.

## PA `assure-run` / `assure-consume` binding

`--emit-pa-oracle <path>` writes `{case_id: expected}` from the current Oracle. `exact-set.txt` is the exact IDs. To produce the receipt, create `AES/evidence/remediation/subject/subject.json` manifest and call unmodified `pa_ases.assure.run_exact_set` with `subject_dir=<AES>/evidence/remediation/subject`, `out_dir=<AES>/evidence/remediation`, `raw_dir=<AES>/evidence/remediation/raw`, `scope='remediation-post'`, `subject_label='aes-r15-remediation'`; copy latest receipt to `AES/evidence/remediation/receipt.json`. Consume with `expected_exact=25`, `expected_subject_digest=pa_tree_digest(subject_dir)`, `raw_root=<AES>/evidence/remediation`, `expected_scope=remediation-post`. R-19 consumes the actual workspace receipt and rejects tamper.

## Raw files retained in `raw/`

- `baseline-report.json`, `baseline-execution.txt`
- `preflight-baseline.json`, `preflight-baseline.stdout.txt`
- `selftest-positive-report.json`, `selftest-preflight.json`, `selftest-mutants.json`, `selftest-hold-no-release.json`
- `selftest-mutant-*.json`, `selftest-command.stdout.txt`
- `pa-native-compat.json` (pinned PA consume accepts native fixture receipt, rejects tamper)

Scratch `raw/_w`, `raw/_scratch` are disposable and regenerate with `run_selftest.py`/verify.
