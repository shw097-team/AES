# OWNER-RELEASE-GRANT — 2026-12-25

- **Authority:** Owner (session instruction, 2026-12-25)
- **Object:** Promote the reviewed AMBP r18 / AES `1.1.0` full-stack upgrade from the local construction candidate to main-use, merge it into `main`, publish the GitHub release, and push the related test evidence.
- **Release tag:** `v1.1.0`
- **Release scope:** AES `1.1.0`, AMBP `2026.12.25-r18-fullstack-construction-closure`, PA Blueprint Compiler `0.6.0`, PA FDE Stack `0.5.0`, CKRS `0.8.0`
- **Process constraints:**
  - Merge into `main` without force-push or rewriting history; historical tags/ZIP bytes and AMBP r14/r16/r17 bytes remain immutable.
  - Push code, evidence, and test receipts to `shw097-team/AES`; publish release tag/assets `v1.1.0`; keep claim ceiling `TEST_ENV_ONLY` and `host_authenticity_verified=false`.
  - Rebuild repo homepage `README.md` and `AGENTS.md` for the released version; complete local engineering-hygiene and CLOSEOUT/HANDOFF.
  - Credentials are used only from memory/subprocess environment and never written to repo/log/argv/artifacts.
- **Resulting release status:** `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`
