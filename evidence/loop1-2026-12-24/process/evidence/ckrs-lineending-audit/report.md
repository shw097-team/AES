# CKRS Official ZIP LF vs doctor CRLF tree-pin audit

## Verdict: CONFIRMED REAL DEFECT — REPAIRED

- Official CKRS loop1 GPT Chat ZIP: `AES-CKRS/releases/ckrs-0.7.0-loop1-20261224-skills-plugin.zip`
  - sha256 `bad94f3e4a4dabe1a15c8c140c6f8c0a318356b8692fbc7b1b1f0a633ae31062`, 267,144 bytes, 58 files, LF normalized package.
  - Extracted to isolated temp root `tmp/ckrs_zip_repro`.
- `scripts/ckrs.py version` reports:
  - official ZIP extract: `plugin_tree_sha256 = 4d208cb9c9727dde6f000047b45cd070e6734855ac3a8ed510937aa536aaa2bb` (LF-normalized raw path-NUL-sha digest)
  - workspace `AES-CKRS/plugin-dist/ckrs` (Windows mixed CRLF checkout): `plugin_tree_sha256 = 266f35a8d579ba48bb667f7e7101d6f627ef1852d0e895259edb031995924f7b`
  - LF-normalized digest of `plugin-dist/ckrs` computed by `child_runtime._ckrs_tree_digest`: same `4d208cb9…`.
- Before repair, `aes doctor --ckrs-root <official-zip-extract>` returned `ok=false`, `status=BINDING_MISMATCH`, `tree_variant=UNKNOWN`, observed LF `4d208cb9…` compared only with expected raw `266f35a8…` from `core/profiles/aes-joint.json` / `ckrs_product_pin`.
- This is a real fail-closed false negative: an operator installing the official ZIP could not pass the product doctor even though the package is the exact pinned LF-normalized tree.

## Repair

- `core/profiles/aes-joint.json`: added pinned `ckrs_plugin_tree_lf_sha256 = 4d208cb9c9727dde6f000047b45cd070e6734855ac3a8ed510937aa536aaa2bb`.
- `src/aes/orchestration.py`: added `CKRS_V050_PLUGIN_TREE_LF` and profile validation; missing/wrong LF pin fails profile load.
- `src/aes/cli.py::_check_live_ckrs`: accepts either exact raw pinned tree or exact LF-normalized pinned tree for ckrs@0.7.0 with `runtime_dependency_on_pa_ases=false`; unknown trees remain `BINDING_MISMATCH`; `tree_variant` is `None` for raw checkout and `LF_NORMALIZED_OFFICIAL_ZIP` for the official ZIP digest.
- Regression tests: `tests/test_cli_and_isolation.py` (LF official tree accepted, raw still accepted, other/unknown still BINDING_MISMATCH), `tests/test_profile_contract.py` (LF pin missing/tampered rejected).

## After repair evidence

- `aes doctor --ckrs-root <official-zip-extract>`: exit 0, `ok=true`, `VERIFIED_READBACK`, `tree_variant=LF_NORMALIZED_OFFICIAL_ZIP`, observed LF `4d208cb9…`, expected raw `266f35a8…`, expected LF `4d208cb9…`.
- `aes doctor --ckrs-root AES-CKRS/plugin-dist/ckrs`: exit 0, `ok=true`, `VERIFIED_READBACK`, `tree_variant=null`, observed raw `266f35a8…`.
- Targeted tests: `tests/test_cli_and_isolation.py`, `tests/test_profile_contract.py`, `v1/tests/test_inner_chain_runtime_resolution.py`, `tests/test_vnext_runtime.py`, `tests/test_binding_ckrs_archive_pin.py`, `tests/test_dag_scope_audit.py` -> all passed.

## Raw files

- `aes-doctor-zip-extract.txt` (pre-fix BINDING_MISMATCH)
- `aes-doctor-zip-extract-after.txt` (post-fix VERIFIED_READBACK)
- `aes-doctor-plugin-dist-after.txt`
- `ckrs-version-zip-extract.txt`
- `ckrs-version-plugin-dist.txt`
