# AES v0.10.0 — AMBP r11 FSCL Upgrade

AES 0.10.0 / AMBP 2026.12.22-r11（main + executable construction）lands FSOC, Authoritative Oracle Lock, FSAR, Mission Acceptance transaction gate, SBB-LI decision validation, strict JIT/TRC real consumption, and EDL D3/D4 repair.

- Version: `0.10.0`; AMBP: `2026.12.22-r11`; authorization: `AMBP/OWNER-AUTHORIZATION-2026-12-22-r13.md`; CR: `CR-AES-028`.
- Scope: 92 requirements, 105 DAG tasks, 155 acceptance cases.
- New runtime: `src/aes/full_scope.py`, `scripts/full_scope_gate.py`, `scripts/qualify_toolchain_r11.py`, `scripts/edl_r11_report.py`, `.codex/agents/aes_scope_reviewer.toml`.
- Evidence: `evidence/r11/`; release ZIP: `release/aes-0.10.0-plugin.zip`; manifest: `DELIVERY-MANIFEST.json`.
- Evidence ceiling: `TEST_ENV_ONLY`; `host_authenticity_verified=false`; FSAR independence `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`; CEE `DESCRIPTIVE_ONLY`.
- External evaluation, J5/host signature and license selection remain non-blocking advisory. Historical tags, ZIP bytes and evidence remain immutable.
