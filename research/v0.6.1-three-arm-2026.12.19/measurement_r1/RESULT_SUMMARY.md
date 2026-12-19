# CKRS v0.6.1 / v0.5.0 / Native — 三臂實測結果摘要

Verdict: **EVAL_INVALID_CEILING**

| Gate | Pass |
|---|---|
| validity | True |
| treatment | True |
| blind | True |
| ceiling | False |
| quality vs Native | False |
| upgrade vs v0.5.0 | False |
| cost mean ≤4× Native | False |

| Metric | CKRS v0.6.1 | CKRS v0.5.0 | Native | v0.6.1/Native | v0.5.0/Native | v0.6.1/v0.5.0 |
|---|---:|---:|---:|---:|---:|---:|
| activity_seconds | 552.01625 | 274.23325 | 148.17425 | 3.7255× | 1.8507× | 2.0129× |
| elapsed_seconds | 553.4490000000001 | 275.363 | 149.3005 | 3.7069× | 1.8444× | 2.0099× |
| total_tokens | 3861660.5 | 923466.25 | 160791.5 | 24.0166× | 5.7433× | 4.1817× |
| aggregate_total_tokens | 4512231.25 | 948873.0 | 160791.5 | 28.0626× | 5.9013× | 4.7554× |

## Judge case means /32

| Judge | v0.6.1 | v0.5.0 | Native |
|---|---:|---:|---:|
| j1 | 31.5 | 31.25 | 31.25 |
| j2 | 30.5 | 30.25 | 31.0 |

Combined preferences: {'ckrs061': 3, 'ckrs050': 1, 'native': 4, 'tie': 0}
Activation pass counts: {'ckrs061': {'cells': 4, 'pass': 4, 'mode_counts': {'full_native_orchestration': 2, 'non_research_atomic_lookup': 2, 'invalid': 0}}, 'ckrs050': {'cells': 4, 'pass': 4, 'mode_counts': {}}, 'native': {'cells': 4, 'pass': 4, 'mode_counts': {}}}
