# Independent Review Closure — CKRS v0.4.1 Candidate

Subject commit: `a640ed49a3b926ef5805e17599408ac38d97b931`
Plugin tree SHA-256: `97eb080f9944b217902ba238ec3bee5f19a7580d4edfa4cfe18ca998a10ff982`
Test result: 101 passed on subject commit.

## 1. Independent evidence audit findings and disposition

| Finding | Disposition |
|---|---|
| `acceptance_ref` pointed to absent `assurance/acceptance.json` | Closed: real acceptance mapping created with A1–A10 and final commit/test hashes |
| AMBP v2 still said v1 / `imoprt` typo | Closed: v3 recompiled, T02 corrected |
| A/B protocol had only one task and undefined repeats/judges | Closed: protocol now specifies 2 arms × 2 repeats gate, 2 blind judges + pre-registered tie-breaker, and states that broad “全面勝過” needs a separate multi-task benchmark |
| Native prompt omitted version and was not symmetric | Closed: both prompts now name CKRS v0.4.1 and differ only by `掛載` / `不掛載` |
| AMBP claimed OpenSpec delta but none existed | Closed: `openspec/changes/outcome-jit-v041/` added |
| Worktree dirty and uncommitted | Closed: code commit `cb0d346...`, review-fix commit `798b959...` |
| Frozen v2 evidence / v0.3.0 tag / credentials | Preserved; frozen evidence untouched; no secret printed or committed |
| Isolated A/B | Remains `NOT_RUN_BLOCKED` pending explicit Owner approval for isolated child-process use of local model credentials/router (or pre-authenticated isolated homes) |

## 2. Fresh-context code review findings and fixes

All findings below were fixed or regression-tested before final test receipt:

1. **Required JIT nodes could be SKIPPED and still reach COMPLETE.**
   Fixed: required base nodes `O0,O1,O2,O3,O4,O5,O7,O8` reject
   `SKIPPED`/`NOT_TRIGGERED`; completion requires DONE for required nodes.
2. **O4 gap loop could be closed with O1b/O3b still open.**
   Fixed: after a gap O4 enters `WAITING_GAP_CLOSURE`, O4 cannot be re-marked
   DONE until O1b/O3b complete; O1b is allowed to advance while O4 waits;
   completion requires both gap nodes and O4 recheck.
3. **Triggered O6 could be skipped.**
   Fixed: with `triggered=true`, O6 rejects `SKIPPED` and `NOT_TRIGGERED`;
   O6 DONE remains forbidden without trigger.
4. **Configured budget could be bypassed.**
   Fixed: budget file ref auto-resolves in the run dir or requires explicit
   `--budget-file`; exhausted/paused budget blocks advance; O8 DONE fails
   closed as `BUDGET_USAGE_NOT_RECORDED` if no usage was recorded.
5. **JIT artifact path could escape via leading slash/reparse.**
   Fixed: reject leading `/`, `.`/`..`, drive/colon, reparse path, and verify
   resolved target stays under the state directory.
6. **Manifest verifier ignored tampered summary fields / missing bytes.**
   Fixed: verify `root_ref`, `ok`, `file_count`, `total_bytes`, and every
   row’s integer `bytes`; tampered summary now fails.
7. **Semantic alignment fail-open cases.**
   Fixed: conflicting `aligned=false` + `status=PASS` fails; empty claim/quote
   token sets or zero overlap now return `INVALID_OR_UNBOUND` and material
   claims stay `INSUFFICIENT`.
8. **Sentinel/shared query whitespace normalization.**
   Fixed: sentinel regex allows repeated whitespace/underscore/hyphen;
   shared challenge comparison collapses whitespace before casefolding.

Targeted review tests: 9 passed; full regression after fixes: **101 passed**.

## 3. Residual limits

- **No isolated A/B execution**: `ab_protocol/PROTOCOL.md` and `FREEZE.json`
  exist, but actual model processes were not launched because credential use
  requires explicit Owner approval. Do not claim v0.4.1 beats Native.
- **No formal release**: v0.4.1 remains a private candidate; v0.3.0 tag and
  frozen v2 evidence are unchanged.
- **Semantic alignment** is a caller-declared, verbatim-quote-bound check;
  it is not deterministic entailment and is not an independent reviewer.
- **JIT controller** is a local state contract; native host tools execute
  retrieval/subagents, and Main remains the single canonical writer.
