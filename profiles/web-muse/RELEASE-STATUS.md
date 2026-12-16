# CKRS Web-Muse Profile — Release Status

- Profile: `web-muse`
- Profile version: `0.2.1-web-muse.1`
- Base core: CKRS `0.2.1` (`PRIMARY_UNCHANGED`)
- Profile placement: `ADDITIVE_PROFILE_NOT_PRIMARY`
- Release status: **Owner-authorized available profile release**
- Release tag: `web-muse-2026.12.16-r2`
- Supersedes: `web-muse-2026.12.16-r1` (`98d1da3`; GitHub Release not created)
- GitHub Release: **not created**; publication remains paused pending separate authorization
- Owner authorization (2026-12-16, verbatim):
  > 用戶授權，把新版升格為可用，並且上推併入MAIN，並保持凍結原CKRS的主用位階和主MAIN位置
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

## License / NOTICE

CR11 license/NOTICE selection remains pending. No open-source license is
selected or implied; CKRS original content remains All rights reserved until the
Owner specifies license terms. See `LICENSE-PENDING.md` and `NOTICE.md`.
