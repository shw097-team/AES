# Fresh-context review — AES v0.5.0/r6 runtime code & evidence

- Scope: uncommitted r6 implementation in `C:\Projects\Agent_Workspace\AES_Workspace\AES` plus candidate branches `../AES-PA-ASES` and `../AES-CKRS`.
- Reviewer: independent fresh-context read-only subagent (code lane `Godel`, docs lane `Franklin`); maker did not self-approve.
- Evidence class: `TEST_ENV_ONLY`; `host_authenticity_verified=false`; not a formal signer or qualification.

## Round 1 findings (before repair)

### Code lane
- P0 host raw: caller-authored JSON/file could become `HOST_RAW_VERIFIED_LOCAL` without a pinned local root; raw metadata not revalidated on verify.
- P0 effects: `begin_effect` did not validate grant/lease or mission scoping.
- P1 plan trust, activation policy gaps, stale activation after PlanRevision, stop/terminal transitions, active-children cap, event/result/merge after stop, reviewer raw digest optional, research tree pinning and structural fixture overclaims.

### Docs lane
- P1 stale status in blueprint/spec/trace matrix/LOOP-REPORT; missing evidence files at review time; acceptance wording overclaimed real native/PA host evidence; stale test filenames in sources DAG; design wording residue.

## Repairs applied
- `host_adapter.py`: `AES_HOST_RAW_ROOT` pinned-root check, symlink rejection, `verify_native_binding` re-parses raw file and rechecks metadata/payload bindings; inline/outside-root remains `COOPERATIVE_OBSERVATION`.
- `effects_v2.py`: `begin_effect` requires active grant + lane lease matching mission/goal/plan/lane, grant write_scope covers target, matching fencing token, active activation, and blocks cross-mission effect-id reuse.
- `orchestrator.py`: stored PlanRevision JSON re-verified on ticket/grant/verify_grant; single-lane reason required; M3 portable fallback blocked; CKRS full mode guard; active-children cap; stale activation replacement with grant/lease revocation; mission terminal/stop checks on event/result/merge; full raw event payload comparison; mandatory reviewer `raw_digest`; ACCEPTED mission state.
- `research_adapter.py`: only pinned baseline/candidate CKRS plugin tree accepted.
- Tests updated (`tests/conftest.py` sets pinned local raw root for test tmp trees; effect/grant/acceptance fixtures updated). Final local pytest: `143 passed, 1 skipped`.

## Residual limitations (must be read with claims)
- `HOST_RAW_VERIFIED_LOCAL` is a local structural classification under an operator-set `AES_HOST_RAW_ROOT`; it is not host attestation, and a process with equivalent env/filesystem control is not an OS trust boundary.
- Native parallelism/delegation and PA assure/install/deliver evidence remain local structural fixture tests; no host-attested native subagent or actual PA delivery chain is claimed. AC-48..56 wording was updated to local structural semantics.
- R2-P7-PG Promotion Gate and R2-P8 remain PLANNED/OPEN; formal release, J5, HOLD/license boundaries unchanged.
- The docs-lane evidence files referenced after review (`pytest-v06`, `fresh-review-v06`, `secret-scan-v06`, delivery drill) are generated in the final delivery pass and must be checked against the final commit.
