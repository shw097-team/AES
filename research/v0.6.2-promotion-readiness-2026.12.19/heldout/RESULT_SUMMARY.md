# CKRS v0.6.2 Held-Out Three-Arm Result

Verdict: **INVALID**
2x stretch: False

| Gate | Pass |
|---|---|
| validity | True |
| treatment | True |
| ckrs062 activation 4/4 | False |
| blind | True |
| calibration | False |
| ceiling | False |
| quality vs Native | False |
| quality vs v0.6.1 | False |
| cost target <=4x Native | False |

| Metric | ckrs062 | ckrs061 | Native | 062/Native | 062/061 |
|---|---:|---:|---:|---:|---:|
| activity_seconds | 909.9562500000001 | 430.02400000000006 | 135.93575 | 6.694× | 2.1161× |
| elapsed_seconds | 911.3204999999999 | 431.23425 | 137.2305 | 6.6408× | 2.1133× |
| total_tokens | 13829782.5 | 3776024.5 | 182844.75 | 75.6367× | 3.6625× |
| aggregate_total_tokens | 15218823.25 | 4487076.25 | 182844.75 | 83.2336× | 3.3917× |

## Judge arm means /24

| Judge | ckrs062 | ckrs061 | Native |
|---|---:|---:|---:|
| j1 | 20.0 | 21.25 | 20.25 |
| j2 | 20.5 | 21.75 | 20.0 |

Pairwise wins: {'ckrs062_vs_native': {'ckrs062': 6, 'native': 2, 'total': 8}, 'ckrs062_vs_ckrs061': {'ckrs062': 2, 'ckrs061': 6, 'total': 8}}
