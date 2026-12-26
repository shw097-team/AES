# PDP / PEP CONTRACT — pushed by AMBP r21

- **Policy evaluator:** pure deterministic lookup with closed schemas; no network, no LLM verdict authority, no second runtime.
- **Inputs (facts):** supplied by wrapper/PIP: action kind, target scope, change class, reversibility, externality, target paths, sole_copy, evidence booleans, budget (single/cumulative/24h), optional intent conflict.
- **Outputs:** `RUN_AUTO`, `STOP_FORBIDDEN`, `ESCALATE_OWNER` (only four exception classes), `INTERNAL_REMEDIATION` (missing facts/evidence; owner_facing=false); every decision emits `AES_POLICY_DECISION_V1` fields: decision_id, seq, mission/task/lane/step, policy id/version/digest, class/rule, verdict, exception class, owner_facing, obligations, input_digest, prev_receipt_hash, reason, digest.
- **Chain:** genesis prev hash 64 zeros; next prev = previous receipt_digest; tamper/seq gap/invalid digest/unknown field fails closed.
- **Enforcement boundary:** CLI-governed loop-step wrapper + host pre-tool gate if available; missing host hook => `HOST_NOT_ENFORCEABLE`; never claim unbypassable.
- **Activation:** enforcement/shadow per-class only after sealed evidence predicate: >=30 samples or 2 release cycles, high-severity false-allow/false-negative=0, historical high-risk replay 100%, unexplained shadow disagreement=0.
- **Policy digest:** `policy_pack_digest = SHA256(canonical policy pack)` = `955e3523714be7fa0e71dc2e88788d93983e42a5cbb3c3c7f95bab55e81df07e`; check-spec `policy_digest` composes pack digest + routing + oracle + severity policy, kept separate from historical anchors.
