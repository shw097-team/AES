# CKRS v0.6.1 Protocol Gates

Local, stdlib-only helpers implementing the RCA's evaluation safeguards.
They do not certify semantic quality or host authenticity.

- `blind_audit.py audit --judge-root <dir> --out <json>`: fail-closed scan for
  CKRS arm markers, `.ckrs*` artifacts, tool ledgers and reparse paths.
- `blind_audit.py sanitize --src <dir> --dst <dir> --out <json>`: copy only
  neutral answer files to a clean judge tree; refuse partial output on failure.
- `treatment_gate.py check --input <case.json> --out <json>`: valid CKRS cell
  requires bootstrap before retrieval, native Goal/Plan, >=2 spawned and
  completed agents, activation receipt before first retrieval, completion
  before closeout. Native cells must have zero CKRS activity.
- `ceiling_gate.py check --input <scores.json> --max-score 32 --threshold 0.25
  --out <json>`: flags saturated evaluation instruments (`EVAL_INVALID_CEILING`)
  before any quality interpretation.

Run tests:

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
python -B -m pytest -q -p no:cacheprovider protocol-v061/tests
```

Scope note: these gates harden protocol evidence only. Formal acceptance
still requires an independently controlled judge/oracle and a pre-registered
held-out A/B; no new quality or cost-superiority claim follows from these
local fixtures.
