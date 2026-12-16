# CKRS Web-Muse Profile — Release Status

- Profile: `web-muse`
- Profile version: `0.2.1-web-muse.1`
- Base core: CKRS `0.2.1` (`PRIMARY_UNCHANGED`)
- Profile placement: `ADDITIVE_PROFILE_NOT_PRIMARY`
- Release status: **Owner-authorized available profile release**
- Release tag: `web-muse-2026.12.16-r1`
- Release URL: https://github.com/shw097-team/CKRS/releases/tag/web-muse-2026.12.16-r1
- Owner authorization (2026-12-16, verbatim):
  > 用戶授權，把「CKRS 網頁端 MUSE 專用版」升格為可用，並且上推併入MAIN+授權發布。
  > 但同時保持原CKRS v0.2.1的主用位格和MAIN的位置。

## Placement

This release makes the additive `web-muse` profile usable and public. It does
not replace or demote CKRS v0.2.1 as the primary product, and `main` remains the
canonical CKRS branch. The frozen CKRS v0.2.1 subject and its `v0.2.1` tag are
preserved unchanged.

## Evidence basis

- Local profile tests: 15 passed at the tagged release commit; 18 passed after the
  2026-12-16 discovery/seed repair on the local branch (see below).
- Existing CKRS tests: 58 passed.
- Existing exact-set harness finalize on frozen `product/CKRS-c01`: PASS 64/64,
  0 skipped/echo/errors, subject
  `21485568bae79feaa63a949496abee2379062fd776decae3cf0e0579d429022b`.
- The 2026-12-16 AIF comparison regression reproduced the same adjudication
  across two runs (`decision_digest` equal), with web-only coverage honestly
  reported as `LIMITED`/`BLOCKED` when applicable.
- All local evidence is `TEST_ENV_ONLY`; this is not third-party certification
  or J5 independent qualification.

## Post-release repair (local, not pushed)

The published tag `web-muse-2026.12.16-r1` points at `98d1da3`. The local branch
`web-muse/profile-r1` carries a subsequent, unpushed discovery/seed repair:

- Discovery probes `lite.duckduckgo.com/lite/` first with
  `html.duckduckgo.com/html/` as fallback; zero candidates returns
  `DISCOVERY_EMPTY / NO_CANDIDATES` with HTTP status, bytes and sha256 instead of
  silent success.
- A PUBLIC HTML doctype is accepted only for discovery HTML; `<!ENTITY>`,
  SYSTEM doctypes and evidence fetches remain strict.
- `approve --url` can seed an exact authorized host when discovery fails; the
  approval and bridge receipt are labeled `operator_seeded`, and the coverage
  ledger reports `HIT / EMPTY / FAILED / SEEDED` honestly.

This repair does not change the profile version, the additive placement, the
frozen CKRS core, or the owner-authorized release status. It has not been
pushed, merged or tagged in this change set.

## License / NOTICE

CR11 license/NOTICE selection remains pending. No open-source license is
selected or implied; CKRS original content remains All rights reserved until the
Owner specifies license terms. See `LICENSE-PENDING.md` and `NOTICE.md`.
