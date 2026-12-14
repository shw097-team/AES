# Build Log

時間：2026-12-14（Asia/Taipei）。所有命令在 `<CKRS_Workspace>` 或 `CKRS_AMBP` 執行。

## 1. 接管與工具

```text
codex --version                      -> codex-cli 0.164.0
codex plugin list                    -> pa-ases-blueprint-compiler@pa-ases-local 0.3.4 installed, enabled
python --version                     -> 3.11.9
PYTHONPATH=<PA-ASES_PRIVATE>\src
python -m pa_ases --version          -> pa-ases 0.1.0
openspec --version                   -> 2.0.0
git --version                        -> 2.53.0.windows.1
where gh                             -> not found
node --version / npm --version       -> v24.19.0 / 11.17.0
rg --version                         -> ripgrep 15.2.0
```

## 2. 來源與規格

```text
MASTER-BLUEPRINT.md SHA-256 = 9e845cc8e2dfb26e2dc58116527241a4a5ec0edae136791936435a477c38eb94
FAR.zip / 三冊 ZIP testzip   = 4/4 OK
sources/source-manifest.tsv  = 18 attachments with bytes + sha256
python support/verify_blueprint_inputs.py
  -> {"state":"STRUCTURAL_PASS_ONLY","requirements":32,"tasks":10,"cases":64,"attachments":18}
openspec validate build-ckrs --strict
  -> Change 'build-ckrs' is valid
```

## 3. Native compile

```text
python -m pa_ases compile --sources sources\sources.json --out bundle
  -> bundle.json created
python -m pa_ases bundle-info --bundle bundle
  -> mission_id CKRS-NATIVE-CONSTRUCTION
     revision 2026.12.14-ckrs-1
     bundle_digest 9d746a446440a6bf35c4557212d385ecc72d9fab7bb7849b0734598b89d3589a
     file_count 6
python -m pa_ases import --bundle bundle --root candidate-root --candidate
  -> imports/50fd9975f55d174e, files 6, candidate (formal=false)
python support/verify_ambp.py
  -> state PASS; checks blueprint/member/bundle/content/pack/openspec/dag/trace/import
```

## 4. 說明

- `compile` 第一次執行時 stdout 因 `evidence/` 目錄尚未建立而未被 Tee 保存；
  Bundle 本身完整，`bundle.json`／`bundle-info`／`verify_ambp.py` 為實際證據，未事後補寫命令輸出。
- 未執行 `revise`：本次無 PACK 差量；DAG／來源／HOLD 變更一律走新 COMPILE。
- 公開 Repo 的建立、push 與讀回見 `public-readback.json`。
