# AES evidence r21 — admitted AMBP construction blueprint

- **Status:** `AMBP_R21_ADMITTED_PRIMARY_EXECUTABLE_CONSTRUCTION_LOCAL_TEST_ENV_ONLY`
- **Canonical blueprint:** `evidence/r21/AMBP/r21/`
- **Canonical run/evidence/handoff:** `evidence/r21/run/`
- **Self-check:** `e543bf2d8f6094532ff477a6b9ab8148c0ef3418abd8119f5fd85adedbc2136f`; **negative harness:** `113/113` rejected
- **Full baseline regression:** 554 passed / 3 skipped / exit 0
- **Independent review:** R1 and R2 both ACCEPT, 0 blocking
- **r21 tree digest:** `cfe3464897bee77bbf07ea894baf4f30dfc0f0152fda12c13f5b81002bfd5f2a` (89 files)
- **r21 bundle digest:** `117e39b2b7912ef2600a054373d01665c271b4c44024e11d465f2e8f81739159`
- **Policy digest:** `95f3faf4ea033a4fbb82faba74609aec6f221aba6f4fbe52be9195f7ed015938`
- **Claim ceiling:** `TEST_ENV_ONLY`; `host_authenticity_verified=false`; runtime remains AES `1.1.2`.
- **Boundary:** r21 is additive under `evidence/` because r20's sealed external anchor binds the subject tree; no r20 release bytes, tags, manifests or subject files were modified. All 43 source WPs remain `NOT_STARTED` in the product; this is an executable construction baseline.
