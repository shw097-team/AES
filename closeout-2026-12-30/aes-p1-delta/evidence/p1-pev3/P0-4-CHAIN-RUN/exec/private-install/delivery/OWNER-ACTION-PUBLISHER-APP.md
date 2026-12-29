# Owner / isolated authority action — dedicated `pa-ase/qualified` publisher

Status: **PREPARABLE**; not provisioned, not applied, not a Check.

The current `15368` (GitHub Actions) is **not** an acceptable publisher for
`pa-ase/qualified`. A fine-grained PAT cannot call the Checks API. The only
valid path is a dedicated GitHub App installed with Checks: write, used by the
protected publisher job.

## 0. First approve the phase contract (2026-12-10)

Read `delivery/CR-2026-12-10-QUALIFICATION-PHASE-CONTRACT.md`. Without it the
gate/check/promotion requirements form a closed loop and no legal sequence can
produce a check. Approve it by recording a `QUALIFICATION_PHASE_CONTRACT`
governance record with `status=APPROVED`, `case_count=291` and:

| field | value |
|---|---|
| `case_set_sha256` | `f8847e42896aa183e2ed5673de7884f15bd272579aea3dd1169ae832ebb6bbe5` |
| `harness_case_set_sha256` | `f49d8cb03d93910f10143d6be2d15ab128e00d3d9c37b3309c75a3f4047c014b` |
| `adjudicated_case_set_sha256` | `51a9f0ddfdbbada553ce7018d23b31100d68c0ef57e70710eeb5ec00d049b67a` |

Then `python delivery/tools/phase_contract.py derive … --cr <record>` must print
`APPROVED`. Do not edit the digests by hand; regenerate them from
`acceptance/cases.tsv` and the protected oracle.

## 1. Create the App

Use the manifest in `delivery/publisher-app-manifest.json` (GitHub App
manifest flow, or create it manually with the same permissions):

- Checks: **write**
- Contents: **read**
- Metadata: **read**
- Webhook: inactive
- Visibility: private

Record the numeric **App ID** and keep the private key in the isolated
management/secret store. Do not put the key in the Maker workspace, command
line, URL, Git, logs or artifacts.

## 2. Install it on `shw097-team/PA-ASES`

Install only on this repository. The installation must not have Contents:
write or Administration: write.

## 3. Fill the trusted policy

Copy `delivery/RELEASE-POLICY-TEMPLATE.json` to the protected policy location
and set, through the authorized surface:

- `publisher_app_id`: the numeric App ID
- `full_prequal_scope`: the approved full PREQUAL scope id
- `full_prequal_case_set_sha256`: the approved 291-case union digest above
- `trusted_principals`: the admitted independent signer identities

Leave `full_prequal_cases` at 291 unless an approved scope change says
otherwise. Empty principals, a null App ID, `15368`, or a 226 scoped result
must all be refused.

Set `PAASES_POLICY_SHA256` in the protected publisher/promotion environment to
the **canonical-JSON digest** of the approved policy, not the SHA-256 of the
file bytes. `check_publisher.py` and `promote_apply.py` both compare the pin to
`qualified_check.policy_digest(policy)`, which is
`sha256(json.dumps(policy, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8"))`.
The two values differ for the shipped template (indentation and `": "` separators
change the file bytes), so a file hash would be refused `POLICY_PIN_MISMATCH`
every time. Derive the pin with the runtime function itself:

```powershell
python -c "import sys,json; sys.path.insert(0,'delivery/tools'); import qualified_check; print(qualified_check.policy_digest(json.load(open('RELEASE-POLICY.json',encoding='utf-8'))))"
```

The live publisher and promotion executor refuse to act when this pin is missing
or does not match. Do not put the pin in the Maker workspace; it is part of the
protected environment.

## 4. Build and validate the ruleset proposal

Read the live ruleset first; do not apply a hand-written proposal:

```powershell
python delivery/tools/make_ruleset_proposal.py `
  --live LIVE-RULESET-28904758.json `
  --app-id <dedicated-app-id> `
  --out W1-REQUIRED-CHECK-PROPOSAL.json

python delivery/tools/ruleset_proposal_check.py `
  --proposal W1-REQUIRED-CHECK-PROPOSAL.json `
  --live LIVE-RULESET-28904758.json `
  --app-id <dedicated-app-id> `
  --out RULESET-PROPOSAL-CHECK.json
```

The proposal must preserve every live parameter, including
`require_extra_approval_for_unattributed_changes`. Apply only from the
isolated management plane; never disable/downgrade a rule.

## 5. Verification (read back)

- `GET /repos/shw097-team/PA-ASES/rulesets/28904758` shows
  `required_status_checks[].integration_id == <dedicated-app-id>`.
- `GET /repos/shw097-team/PA-ASES/commits/<subject>/check-runs` shows
  `pa-ase/qualified` with `app.id == <dedicated-app-id>`,
  `conclusion == success`, and the exact subject.
- The check `external_id` names the exact scope, 291 cases, run/attempt and
  manifest digest.

## 6. Rollback

Disable the App installation and stop the publisher job; keep the old
ruleset/main/LKG and the previous policy. Do not force-push or delete history.
