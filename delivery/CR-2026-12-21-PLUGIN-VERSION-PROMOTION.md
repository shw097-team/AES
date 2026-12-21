# CR-2026-12-21 — PA-ASES plugin version promotion (Owner-authorized)

- Date: 2026-12-21 (Asia/Taipei)
- Disposition: AUTHORIZED_BY_OWNER_TASK_2026_12_21 (explicit versioned promotion request)
- Scope: plugin package version promotion only; product `0.1.0` / core `core/2026.12.07-r1` unchanged.
- Changes:
  - `pa-ases-blueprint-compiler`: `0.3.4` → `0.3.5` (skills: blueprint-compile, owner-intent-reconstruct, comparative-evaluation).
  - `pa-ases-fde-stack`: `0.1.0` → `0.1.1` (skills: fde-execute, fde-assure, fde-deliver, fde-sbb, fde-rca).
- Authority: Owner 2026-12-21 explicit instruction to open the versioned promotion CR and promote the session's construction content.
- Preserved old bytes: `archive/plugin-zips-v0.1.0-v0.3.4/pa-ases-blueprint-compiler.zip` (old 0.3.4) and `pa-ases-fde-stack.zip` (old 0.1.0).
- Non-claims (unchanged): `PRODUCT_HOLD`, `release_allowed=false`, J5 `PENDING_INDEPENDENT_SIGNOFF`, `protected_context=false`, no `PRODUCT_QUALIFIED` / `DELIVERED` / `CLOSED`, no formal promotion of the product; this CR promotes plugin package versions only under the Owner's explicit authorization.
- Verification: `python -B scripts/build-plugins.py`, `python -B scripts/build-packages.py`, `tests/test_plugins.py`; pytest: **674 passed, 1 skipped, 1 deselected in 94.85s** (`delivery/evidence/pytest-v0.3.5-v0.1.1-2026-12-21.txt` / `...-receipt.json`); deselected test is a pre-existing clock-dependent fixture (`test_adjudication_merge.py::test_cli_exit_codes`, fixed NOW=2026-12-10 with max_age_hours=72).
- New zip SHA-256: blueprint-compiler `5da4ad6f25d1683a4ecdb6acb0d504a47f73f0870e9ed5b5e561e2672529f77d` (0.3.5); fde-stack `7320aedd4d4aadb7849ec7bf9135dfaeeffe508fdb45b1894e480bd0764f4d71` (0.1.1). Old zip SHA-256 preserved: blueprint-compiler `0d360c829cc4c944bf264b95be08c5aae1f0e2505ae3be6c345a0c6ce1ac37fd` (0.3.4); fde-stack `7f6500d601f3e6cdd3c1846a009f8505dbfa69405db79f6d1f86cd18430d21cb` (0.1.0).
