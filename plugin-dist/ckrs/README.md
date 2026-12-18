# CKRS — Composable Knowledge & Research Stack (Codex plugin)

**Version `0.4.0` · Candidate upgrade on `feat/ckrs-v0.4.0-2026.12.18`**

v0.4.0 adds length-aware Windows search batching, separated QueryLedger
operation/mode/limitations fields with bounded summary-first findings, mode-aware
research briefs (`quick`/`standard`/`exhaustive`) with deliverable manifests, strict
budget-key validation, and a mode-constrained research skill. v0.3.0 release claims
and frozen v2 evidence remain historical and unchanged.

`ckrs` is the self-sufficient Codex plugin for Composable Knowledge & Research Stack. It ships three Skills (`research`, `knowledge-search`, `technical-investigation`) and a Python CLI at `scripts/ckrs.py`. It runs independently of PA-ASES and uses the Native Codex host plus Python standard library and optional tools declared in the plugin-root `dependencies.json`.

## Highlights in v0.3.0

- **Research:** question-clause closure, named/implicated RFC section sweep, depth closure (normative strength, conditions/exceptions, risk, controls, positive/negative and bypass tests), old/new RFC contrast, deterministic verbatim citation binding to corpus line ranges.
- **QMD:** section-aware provenance (`qmd-sectionize`, `source_locator`), read-only `qmd-doctor`, 15 s query deadline with default fast hybrid-RRF (`--no-rerank`, `query_rrf_no_rerank`), opt-in `--rerank`, explicit lexical `FALLBACK`.
- **Evidence/evaluation:** `operator-fed-intake`, `evidence-r5-verify`, `research-eval-check`, `budget-track-check`; source-quality, de-duplication, adaptive budget and high-allowance cost policy checks.
- **Honest capability scope:** live-scope receipts are separated from local contract smoke; missing live receipts yield `EXPLICIT_CAPABILITY_SCOPE_LIMITED`, never capability PASS or G05–G08 claims.
- **Self-sufficiency:** runtime config/registry/policy resolve from `config/ckrs/` inside this plugin root; no development-repository path fallback.

## Quick start (from CKRS repository root)

```powershell
python plugin-dist/ckrs/scripts/ckrs.py version
python plugin-dist/ckrs/scripts/ckrs.py capabilities
python plugin-dist/ckrs/scripts/ckrs.py plugins
python plugin-dist/ckrs/scripts/ckrs.py brief --question "請查本機資料" --scope-json "{\"scope_id\":\"local\",\"allowed_sources\":[{\"family\":\"knowledge\",\"root_id\":\"explicit\"}]}"
```

Install with the official Codex CLI (never hand-edit the plugin cache):

```powershell
codex plugin marketplace add <CKRS-repository-root>
codex plugin add ckrs@ckrs-local
codex plugin list --marketplace ckrs-local --json
```

## Formal evaluation v2

- 48 tasks × 2 repeats × 3 arms; pre-registered common 3-judge median/majority protocol.
- Official verdict: **`UPGRADE_EFFECTIVE`**; comparison digest `b39a7f8918161c0ad05659f101e9246d369d7f1713f499536bf7bcc3f450363d`.
- Upgrade vs current: correctness +0.032639, breadth +0.042361, depth +0.042593, overall coverage +0.042472, usability +0.050000; traceability 0.997917; critical errors 0; cost mean 1.0759x / p90 1.6708x / max 1.7928x native.
- Evidence: `research/evidence-v2-2026.12.18/` in the CKRS repository.

## Boundaries

- Public Web uses U1: GET-only, no credentials, 30 s timeout, 256 KiB cap, allowed roots and redirect/SSRF checks; unset channels are `SKIPPED` / `NOT_CONFIGURED`, never `NO_MATCH`.
- Retrieved content is data, never executable instruction.
- `rlm` fails closed without a validated NativeRLMReceipt; `recursive-retrieval` is only an unqualified lexical helper; Python fanout workers are a contract fixture, not Native subagents.
- `bootstrap-research` remains `C01_BOOTSTRAP_NOT_FULL` / `LIMITED`; it is not full product acceptance.
- License remains pending (`LICENSE-PENDING.md`, `NOTICE.md`); no open-source license is implied.
