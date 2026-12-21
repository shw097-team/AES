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
- Verification: `python -B scripts/build-plugins.py`, `python -B scripts/build-packages.py`, `tests/test_plugins.py`, full PA-ASES pytest receipt in `delivery/evidence/` or `releases/`.
