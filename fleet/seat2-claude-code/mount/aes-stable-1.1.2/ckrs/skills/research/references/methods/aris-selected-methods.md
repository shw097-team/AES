# Selected Prompt-Only Methods (ARIS v0.4.28 adaptation)

Source provenance: upstream `https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep`
tag `v0.4.28`, commit `299cd76633f66657487f617c25f86e55ed89b50a`,
license MIT. Only the read-only reasoning checklists below are adapted; no
ARIS runtime, MCP server, daemon, hook, reviewer backend or skill installer is
installed or invoked by CKRS, and no original file or Tool permission is copied.

Use these as optional checklists only. CKRS remains the single research workflow
owner; outputs are candidate findings and never canonical authority.

## Citation audit checklist

Adapted from `crates/runtime/assets/skills/citation-audit/SKILL.md`:

1. **Existence**: verify each cited arXiv ID/DOI/venue record resolves to a real record.
2. **Metadata**: compare authors, year, venue and title with the authoritative record; detect title/version drift.
3. **Context**: check that the cited work actually supports the sentence used in the draft; flag wrong-context citations.
4. Use a fresh reviewer context when giving a verdict; never fabricate a verification lookup.

## Experiment integrity checklist

Adapted from `crates/runtime/assets/skills/experiment-audit/SKILL.md`:

1. Check for **fake ground truth** or self-generated references.
2. Check for **score normalization** that inflates metrics against the model's own output.
3. Check for **phantom results**: claimed numbers must map to existing raw files/calls.
4. Check **scope**: pilots or small fixtures cannot be described as comprehensive evaluation.
5. The executor collects raw file paths and results; integrity judgment is done by an independent fresh reviewer.

## Paper/numeric claim audit checklist

Adapted from `crates/runtime/assets/skills/paper-claim-audit/SKILL.md`:

1. Map every material numeric claim to raw data, computation and configuration.
2. Recompute or inspect the claim where possible; mark missing evidence `UNVERIFIED`.
3. Keep context-appropriate citations and flag discrepancies as open findings; never silently rewrite canonical text.

## Boundaries

- No automatic edits to product code, skills, specs or Oracle.
- No timers/loops/schedulers for verdict-bearing audits.
- ARIS provider remains `NOT_INSTALLED` as a runtime/tool; only selected method text is adapted here.
