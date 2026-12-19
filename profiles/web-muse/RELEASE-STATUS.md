# CKRS Web-Muse Profile — Release Status

- Profile: `web-muse`
- Profile version: `0.2.1-web-muse.1`
- Base core: CKRS `0.2.1` (`PRIMARY_UNCHANGED`)
- Profile placement: `ADDITIVE_PROFILE_NOT_PRIMARY`
- Release status: **Owner-authorized available profile release**
- Release tag: `web-muse-2026.12.17-r3`
- Supersedes: `web-muse-2026.12.16-r2`
- GitHub Release: **created** — https://github.com/shw097-team/CKRS/releases/tag/web-muse-2026.12.16-r2
  (release id `484612478`; published `2026-12-16T10:25:30Z`; `make_latest=false`, so
  `v0.2.1` remains the repository's Latest release)
- Owner authorization (2026-12-16, verbatim):
  > 用戶授權，把新版升格為可用，並且上推併入MAIN，並保持凍結原CKRS的主用位階和主MAIN位置
- Publication authorization (2026-12-16, verbatim):
  > 用戶授權要一併建立 `web-muse-2026.12.16-r2` 的 GitHub Release
- Earlier release authorization (2026-12-16, verbatim):
  > 用戶授權，把「CKRS 網頁端 MUSE 專用版」升格為可用，並且上推併入MAIN+授權發布。
  > 但同時保持原CKRS v0.2.1的主用位格和MAIN的位置。

## Placement

This release makes the additive `web-muse` profile usable and public. It does
not replace or demote CKRS v0.2.1 as the primary product, and `main` remains the
canonical CKRS branch. The frozen CKRS v0.2.1 subject and its `v0.2.1` tag are
preserved unchanged.

## r2 changes (2026-12-16)

The r2 release carries the discovery/operator-seed repair accepted on the Muse
VM at code commit `9bed488`; this release commit only updates this status file
on top of `9bed488`.

The `web-muse-2026.12.16-r2` tag points at `7ded333`; its tagged snapshot's
status file predates the separate Owner publication authorization. This
main-branch update records the subsequent GitHub Release creation without
moving the tag.

- Discovery probes `lite.duckduckgo.com/lite/` first with
  `html.duckduckgo.com/html/` as fallback. Zero candidates from a reachable
  response returns `DISCOVERY_EMPTY / NO_CANDIDATES` with search host, HTTP
  status, response bytes and sha256; all-endpoint HTTP/transport failures return
  `DISCOVERY_FAILED / ALL_ENDPOINTS_FAILED`.
- A PUBLIC HTML doctype is accepted only when decoding discovery HTML;
  `<!ENTITY>`, SYSTEM doctypes and evidence fetch snapshots remain strict.
- `approve --url` can seed an exact authorized host when discovery is empty or
  failed. Approvals and fetch receipts are labeled `operator_seeded`, the
  discovery stage reports `skipped_operator_seeded`, and the coverage ledger
  reports `HIT / EMPTY / FAILED / SEEDED` honestly (a seed is never reported as
  a discovery HIT).

## Evidence basis

- Muse VM (fake-IP + proxy) acceptance: **19 profile tests passed** in 25.53s;
  `discover` **HIT** via `lite.duckduckgo.com` (HTTP 200, 24,647 bytes, response
  sha256 `6f709d9eb7f1df651717239c830b50cf0c89b6d0fbf15cb8d0fcfc4de8b8108e`,
  10 candidates); official changelog fetch HIT and GitHub releases PARTIAL
  (256 KiB cap); **C1 VERIFIED / C2, C3 INSUFFICIENT / overall LIMITED**;
  `decision_digest`
  `b166d105ed6a43bb53dd80a709d99563043ef4c57ac8c11afd639c2e9ca14f9e`;
  seven deliverables. Machine-readable receipt `ACCEPTANCE-RECEIPT.json`
  sha256 `e9e1eb5f4c117eccca6f085bbf440fe2ecddf37256b551689c6f47c5843ffa8b`,
  `verdict=ACCEPTED`.
- Local profile tests: 19 passed.
- Existing CKRS tests: 58 passed.
- The 2026-12-16 AIF comparison regression keeps the same
  `decision_digest` `e9232b9832c7057df7663407846de0029a105b5d0d8c5b93318f72d09cf02a47`
  (C1 VERIFIED / C2 INSUFFICIENT / C3 UNVERIFIED / overall LIMITED).
- Frozen CKRS v0.2.1 core subject
  `21485568bae79feaa63a949496abee2379062fd776decae3cf0e0579d429022b`
  (237 files) unchanged; `v0.2.1` tag remains `7cfe492`.
- All local evidence is `TEST_ENV_ONLY`; this is not third-party certification
  or J5 independent qualification.

## GitHub Release readback

- Release id: `484612478`; tag: `web-muse-2026.12.16-r2`; target:
  `7ded3335b0c78a415698333390644637bd3c0476`; draft: `false`; prerelease: `false`.
- Published: `2026-12-16T10:25:30Z`; body bytes: 3,636; body sha256:
  `98dbef3d5dbb1f407bcbc7a53dbdf7d96ff76d533561601ee1afe320599438fc`.
- `make_latest=false`: `/releases/latest` still returns `v0.2.1` (release id
  `484293879`), so the frozen original CKRS remains the repository's Latest
  release while the additive web-muse profile is available via its own release.

## License / NOTICE

CR11 license/NOTICE selection remains pending. No open-source license is
selected or implied; CKRS original content remains All rights reserved until the
Owner specifies license terms. See `LICENSE-PENDING.md` and `NOTICE.md`.


## r3 changes (2026-12-17): U1-U8 + JIT/JIT+ governance

Owner authorization (2026-12-17, verbatim):
> 用戶授權你讀取並使用「已授權的本機 GitHub 憑證檔（路徑已於公開 repo 去識別化）」，把本次內容上推到REPO，並公佈可用

- U1-U8 upgrade: host normalization/subdomain inheritance, seed relaxation,
  multi-query discovery, auto-approve/fetch backfill, evidence automation,
  local-source leg, failure package, Bing RSS second index.
- JIT governance mode (`--mode pipeline|jit`, pipeline default unchanged):
  fetch/claims/deliver gates, hash-chain ledger, fail-closed delivery.
- Operator-fed intake leg with per-claim evidence classes
  (DIRECT_FETCH / OPERATOR_FED_NOT_DIRECT_FETCH / LOCAL_SOURCE),
  zero per-domain approval cards.
- JIT+ operating protocol + programmatic `jit-check` gate: exploration
  floors, eight-section completeness, source-URL traceability, local leg,
  parallel lanes, adversarial round, gap-fill loop, controlled budget
  2-3x native research cost.
- Source-quality gate: five-class grading, legacy+third-party share <=25%,
  material claims require current-primary or independent-measurement support.
- Verification (Muse VM, TEST_ENV_ONLY): pytest 57 passed; blind
  single-instruction verdicts JIT+ 92 vs native 89 (tie-band upper bound).
- Core CKRS v0.2.1 remains PRIMARY_UNCHANGED; profile remains
  ADDITIVE_PROFILE_NOT_PRIMARY. `make_latest=false` for the r3 release so
  `v0.2.1` remains the repository Latest.

## r4 changes (2026-12-19): base core upgraded v0.2.1 -> v0.5.0

Owner instruction (2026-12-19): 「做 profile r4 升級接線（0.5 core）」.
Profile version `0.5.0-web-muse.r4`, base_ckrs_version `0.5.0`,
base_core_primary_status `PRIMARY_RELEASED` (v0.5.0 is the formal primary
release on main e511d82; LKG v0.3.0).

Wiring: governance adapter consumes BriefReceipt/EvidenceVerifyReceipt
stdout contracts with receipt SHA-256 verification (legacy embedded form
still accepted); claims semantic_alignment passthrough to four-axis
evidence-verify (verbatim-quote validated); jit-audit and
jit-deliver --audit/--strict-audit run core report-audit with dimensions
from the brief OutcomeContract. Operator-fed intake remains the profile
compatibility layer. Not pushed/merged/tagged by this change; local
branch web-muse-r4 in the Muse VM pending Owner disposition.

## r5 (2026-12-19, local branch web-muse-r4, not pushed)
Native-collaboration layer: jit-plan (execplan.json single truth source,
mode classification, O0-O8 DAG projection), jit-lane-register/verify
(pre-registered lane artifacts, tamper-evident not host receipt),
plan-bound jit-deliver enforces lane gate + audit default.
Skill step 0: GOAL/EXECPLAN/todo mandatory on CKRS activation.
Local-leg degraded disclosure. Token cost remains UNMEASURED.
