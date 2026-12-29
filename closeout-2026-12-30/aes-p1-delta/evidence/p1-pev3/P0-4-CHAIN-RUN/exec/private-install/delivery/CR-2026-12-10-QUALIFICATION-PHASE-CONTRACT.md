# CR-2026-12-10 — Qualification phase contract (gate / check / promotion ordering)

Status: **APPROVED** (2026-12-10T21:06:25+08:00). The Owner approved this CR in
the mission thread, and the approval is recorded machine-readably in
`delivery/PHASE-CONTRACT-APPROVAL-R312.json`:

```text
approval_id  PA-ASES-NATIVE-CONSTRUCTION/PHASE-CONTRACT-2026-12-10
approved_by  唯一真人 Owner（本 thread）
case_count   291
case_set_sha256            f8847e42896aa183e2ed5673de7884f15bd272579aea3dd1169ae832ebb6bbe5
harness_case_set_sha256    f49d8cb03d93910f10143d6be2d15ab128e00d3d9c37b3309c75a3f4047c014b
adjudicated_case_set_sha256 51a9f0ddfdbbada553ce7018d23b31100d68c0ef57e70710eeb5ec00d049b67a
```

`phase_contract.py derive --cr` returns `APPROVED` for these digests.

**What the approval does not cover**: a publisher App id, trusted principal
identities, any release check, or any promotion. Those still do not exist, so
the gate keeps refusing and the product stays `PRODUCT_HOLD`.

Affected subjects: `delivery/tools/{release_gate,promote_safe,qualified_check,
phase_contract}.py`, `delivery/RELEASE-POLICY-TEMPLATE.json`, the protected
publisher job (trust-root), and the release policy.

## 1. Findings

### F-PHASE-01 (BLOCKER, HIGH) — the gate/check/promotion requirement is circular

Proved by code path, not by inspection of prose:

1. `qualified_check.build_payload(PASS)` requires a `RELEASE_GATE_VERDICT`
   with `verdict=ADMIT` for the same subject (`_success_bound`).
2. `release_gate.evaluate` requires `promotion_doc.verdict == "GO"` to admit.
3. `promote_safe.verify` requires `release_gate.verdict == ADMIT` **and**
   `required_check.conclusion == "success"` for the same subject.

So the check needs the gate, the gate needs the promotion, and the promotion
needs the check. From a state with no formal Check and no promotion (the live
state: `pa-ase/qualified` absent, ruleset `28904758` has no
`required_status_checks` rule), **no legal sequence exists**. This is why the
ES round could only produce `RELEASE_GATE_NOT_ADMIT` +
`REQUIRED_CHECK_NOT_ENFORCED/NOT_SUCCESS/SOURCE`.

### F-PHASE-02 (BLOCKER, HIGH) — the policy denominator and the trusted harness disagree

- Policy (`RELEASE-POLICY-TEMPLATE.json`): `full_prequal_cases = 291`.
- Trusted harness (`qualification/product/oracle.json` on `trust-root`
  `fb7c1a6`): exactly **226** cases.
- `acceptance/cases.tsv`: 291 cases.
- The 65 cases the harness does not cover are exactly the 65 rows of the
  independent docket (`CASE-DOCKET-R25`), verified set-equal on 2026-12-10.

`qualified_check._require_full_prequal` and `promote_safe.verify` both demand
`len(case_details) == 291`, so no manifest produced by the trusted harness can
ever satisfy the policy. Raising the harness oracle to 291 by hand would be
the forbidden move: 65 of those cases are host triggers, private
install/use/restore observations and governance gates that no static harness
can decide.

## 2. Proposal

### P1 — Ordering: four explicit stages, tagged in the artifacts

```
PREFLIGHT_READY   promote_safe(phase=PREFLIGHT)   no gate, no check, structural only
      |
      v
PRE_CHECK gate    release_gate(promotion.phase=PREFLIGHT)   -> phase="PRE_CHECK"
      |
      v
pa-ase/qualified  qualified_check build PASS   requires gate.phase == "PRE_CHECK"
      |
      v
FINAL promotion   promote_safe(phase=FINAL)   requires PRE_CHECK gate + enforced
                                               success check from the dedicated App
```

`release_gate` now rejects a `PREFLIGHT` record that claims a check success or
that is marked formal/promotable, and rejects an untagged or mismatched
promotion input. `qualified_check` refuses any gate that is not `PRE_CHECK`.
`promote_safe` refuses a FINAL gate that is not `PRE_CHECK`, and refuses a
preflight that carries a gate. The chain terminates and the loop is gone.

Implementation status: **done in this tree**, 17 new negative-first tests plus
the existing suites (`322 passed, 1 skipped`).

### P2 — Denominator unchanged: 291 = 226 harness + 65 adjudicated

The union stays 291. The partition is derived, not chosen:

```
python delivery/tools/phase_contract.py derive \
  --cases acceptance/cases.tsv --harness-oracle <trust-root oracle> \
  --cr <approved governance record> --out PHASE-CONTRACT.json
```

Derived on 2026-12-10 from `acceptance/cases.tsv` and the `trust-root`
`fb7c1a6` oracle:

| stage | count | exact-set SHA-256 |
|---|---:|---|
| `PRE_PROMOTION_HARNESS` | 226 | `f49d8cb03d93910f10143d6be2d15ab128e00d3d9c37b3309c75a3f4047c014b` |
| `PRE_PROMOTION_ADJUDICATED` | 65 | `51a9f0ddfdbbada553ce7018d23b31100d68c0ef57e70710eeb5ec00d049b67a` |
| union (denominator) | 291 | `f8847e42896aa183e2ed5673de7884f15bd272579aea3dd1169ae832ebb6bbe5` |

Artifact: `delivery/PHASE-CONTRACT-R312.json` (`verdict=NOT_APPROVED` because
no approval record exists yet; the sets and digests are real).

> **2026-12-11 status.** The governance record now exists:
> `delivery/PHASE-CONTRACT-APPROVAL-R312.json` (`status=APPROVED`,
> `approval_id=PA-ASES-NATIVE-CONSTRUCTION/PHASE-CONTRACT-2026-12-10`,
> approved 2026-12-10T21:06:25+08:00). Re-running the command above against
> that record reproduces the same three digests and now emits
> `verdict=APPROVED`. Only the derived projection was regenerated; no case,
> count, partition or scope changed, and the approval record itself was not
> edited.

Refusals preserved: a missing/foreign/duplicate case, an empty harness or
adjudicated set, or a CR whose digests do not match the derived sets all
yield `NOT_APPROVED`. No case is renamed, re-weighted or dropped.

### P3 — What the trusted producer must merge

The full PREQUAL manifest for the exact subject must contain all 291
`case_details`, built from two attested inputs:

1. the 226 harness results from the unprivileged product-subject job; and
2. 65 per-case adjudication records, each machine-verifiable and bound to
   `subject`, `tree`, `run`, `attempt`, the frozen expectation hash, the
   observation digest, the oracle entry, the independent signer and a
   timestamp no older than the policy `max_age_hours`.

Both input digests and the merged exact-set digest are reported in the
manifest. A missing adjudication record is a missing case, so the merged set
is short of 291 and the check is refused. A duplicated or foreign case is
refused by `phase_contract.py`.

### P4 — Pre-promotion obligations for the 65

No adjudicated case may be deferred to after the merge. Where a case describes
delivery or real use (`CTRL01:AC16`, `CTRL01:AC17`, `SRC05:T22`,
`SRC06:G-UX`, `SRC06:T-UX`, `CTRL01:BX04`–`BX10`, `CTRL01:AC15`,
`CTRL01:G04`, `CTRL01:G06`, `CTRL01:AC07`, `SRC05:G8`, `SRC05:AC-006`), the
evidence is obtained pre-promotion on a **scoped** private install of the
candidate with real host triggers, then re-read at B7 for the same digest
(S09 → S10 ordering in `openspec/changes/build-private-ase-stack/tasks.md`).
Post-merge re-observation may only confirm an existing pre-promotion verdict;
it may never create the first one.

## 3. What this CR does not do

- It does not change the 27 requirements, 156 scenarios, 291 cases, the
  expected text, the 12 slices, PB/G/AC/BX/D, JQ/OVE/PoC0–2 or the two plugins.
- It does not lower `full_prequal_cases`, add a scoped 226 path to formal
  success, accept a self-signature, or relax `max_age_hours`.
- It does not grant Maker any management power, and it does not approve the
  trust-root harness change needed to merge adjudications (separate protected
  change, separate approval).

## 4. Authorization required

1. ~~Owner: approve this CR~~ — **done** (see the status block above).
2. Isolated authority: set `full_prequal_scope`, `full_prequal_cases=291`,
   `full_prequal_case_set_sha256=f8847e42…`, `publisher_app_id`,
   `trusted_principals` in the protected policy.
3. Isolated management plane: land the protected producer change that merges
   harness + adjudication inputs, and the ruleset delta that makes
   `pa-ase/qualified` required and pinned to the dedicated App.

Until all three exist, the gate stays `REFUSE` by construction.

> **2026-12-11 producer candidate (still not approved to land).**
> `delivery/tools/producer_full291.py` assembles the 291-case publication
> manifest from the attested 226 harness result and the 65 adjudications. It
> refuses an unapproved contract, an unpinned policy union digest, a missing
> observation root, a harness run/attempt that does not match, a foreign or
> duplicate case, a missing adjudication, and a tampered observation; the
> merged output is the `QUALIFICATION_RESULT_MANIFEST` shape that
> `qualified_check` and `check_publisher` already consume (that reshape did
> not exist before). `delivery/W1-full291-producer-job.yml` is the protected
> job fragment that calls it and re-derives the exact set before upload; it is
> a candidate file, not part of any workflow. Landing either is item 3 above
> and needs the separate protected approval.
