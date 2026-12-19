# CKRS Report Audit Delta

## ADDED Requirements

### Requirement: Coverage Obligations
`brief` SHALL emit coverage obligations and audit thresholds for requested
dimensions, source inventory, later/contrary sources and locator coverage.

### Requirement: Report Audit
`report-audit` SHALL report covered/missing dimensions, locator counts,
source-inventory coverage, explicit file-locator validation, errors and
warnings. With `--strict-coverage`, low coverage or locator thresholds SHALL
fail closed; missing dimensions and invalid explicit file locators SHALL always
fail closed.
