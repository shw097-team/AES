# Post-run aggregation fix

The frozen `aggregate_rfc_results.py` in the protocol directory raised `KeyError: 'critical_errors'` when summing judge critical-error totals because it read `judges[label]` instead of `score_by_judge[label]`. The one-line lookup fix was applied only to this post-run copy; raw cell telemetry, judge JSON files, and all protocol-manifest files are unchanged. This script produced `result.json` and `AB_RESULT.md`.
