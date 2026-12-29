# P2 read-only lane task

Read only the listed known source file. Return ONLY one compact JSON object, no markdown, no prose.

- objective: P2 lane: read-only compact check of a pinned governance manifest
- scope: AES/AMBP/governance/FOUR-TRANSITION-POINTS.json
- known source sha256: 6e293df1f50b107035205be8729a4de0ea7c20ca1e1b2a6cb9c8b945482dc9e6
- constraints: read-only; compact; never include file text; TEST_ENV_ONLY
- output JSON schema exactly:
  {"verdict":"PASS","evidence_refs":["AES/AMBP/governance/FOUR-TRANSITION-POINTS.json"],"artifacts":[],"unresolved":[],"limitations":["TEST_ENV_ONLY"]}
Use verdict PASS if the file exists and is readable; otherwise FAIL/PARTIAL/BLOCKED. evidence_refs must contain the exact path string above.
