# P2 Delta External Review Brief (read-only, unsigned)

- Standard: `PRIVATE-ENOUGH-STANDARD-v3` (`3f1abb48267978863c60d8bc82511255822b2cd17b4cc55744a7969e9941d05e`) at `governance/PRIVATE-ENOUGH-STANDARD-v3.md`
- Subject digest: `34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1`; file_count `1118`
- Tuned package digest: `0e8c9b1bc47ad0a3d7c7b38d3f074c56c4b372ca03ee0a61e348413c34da7dba` at `evidence/TUNED-PACKAGE.json`
- Freeze receipt: `evidence/P2-FREEZE-VERIFY.json` (digest `47d2c1df1a312cb1d7d6af1e0e01c18250bac13c699a896a6caa518d6fa716aa`)
- Claim ceiling: `TEST_ENV_ONLY`; host_authenticity_verified=false
- Review label: `未簽章外審/異 harness 複核`; reviewer model: `deepseek-v4.1-flash` (DeepSeek V4.1 Flash 1214), direct Claude Code read-only CLI via OpenCode Go.
- This review is NOT a signed verdict, host attestation, formal qualification or Owner acceptance.

## Rules

1. Read-only only: use Read/Glob/Grep; do not write, modify, create or delete files, do not run shell, no network.
2. Check the code and evidence in this packet against the P2 scope in `construction/GOAL.md`/`construction/SCOPE-RECONCILIATION.tsv`.
3. Verify claims are backed by implementation/tests, not paperwork: P1 AE-P1-01..06 disposition gaps, Wave 0, Wave 3, AE-P2-02 Tuned package, AE-P2-03 U1/bridge safety, AE-P2-04 lane slice/CLI/context tier, P1 R11-M1/M2/M3, R-P1-01/03/05 non-owner parts, installed fingerprint e2e, four transition points, Wave 5 exclusion.
4. Specifically hunt for: caller-asserted evidence accepted as proof; handwritten claims accepted as claimed; generic claim receipt + forged 64-hex gate_acceptance_digest + reseal accepted as gate-generated; B-line closure booleans trusted instead of derived from raw T02 files; tuned package independent review accepted as a plain caller dict; lane quality/fidelity booleans hardcoded instead of computed from executed checks; context loading flags caller-asserted instead of scanned; finding count/set/proof bypass; U1 claimed as direct U1 HIT; HTTP non-HTTPS/credential/SSRF/redirect/size/timeout/port bypass; active routing/authority silently changed; formal qualification overclaim; protected/historical evidence mutation; current-surface wiring missing; test/receipt self-contradiction.
5. Return only one JSON object with:
   {"decision":"PASS|REJECT","summary":"...","subject_digest":"34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1","tuned_package_digest":"0e8c9b1bc47ad0a3d7c7b38d3f074c56c4b372ca03ee0a61e348413c34da7dba","findings":[{"id":"R1-B1","severity":"blocking|major|minor","file":"...","detail":"..."}],"required_actions":["..."]}
6. If no blocking findings, return PASS with blocking count 0; list non-blocking advisories as major/minor.
7. The `subject_digest` and `tuned_package_digest` fields are mandatory and must be copied verbatim from the two digests above. A verdict that omits or alters either binding field is treated as an unbound NO_VERDICT and cannot be used as the independent review.
