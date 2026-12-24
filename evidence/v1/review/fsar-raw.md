# AES v1.0.0 Ownership RCA 修正後 — 獨立 FSAR Review（fresh context, read-only）

## 0. 身份與判定

| 項目 | 值 |
|---|---|
| Reviewer context | `fresh-fsar-ownership-2026-12-24` |
| Maker context | `main-aes-v1` |
| Subject | `AES/` working tree（pre-commit） |
| `subject_digest` | `7c9d74d58b478b8398c0253497097ede49529458dd4e260958822a2cc0ecac70`（326 files） |
| `plan_digest` | `4c43ee634f0f9babfef81de5518892c8ca9f230bc42274365c6e3a7a5c328b96` |
| `oracle_digest` | `45ddf0b75f57eada7da5201ee2daeff3bef3e4e6ba48739cbe23861a7f57ad3f` |
| Verdict | **ACCEPT**（0 blocking，6 advisory） |
| Scope | ownership 修正落地、child commit/tag/receipt、版本/lock/profile/schema/ZIP/tree/checksum 一致、README/AGENTS 重構、RCA 證據完整性 |
| Claim ceiling | `TEST_ENV_ONLY`；`host_authenticity_verified=false`；FSAR `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；CEE `DESCRIPTIVE_ONLY` |

本審查只讀（唯一寫入為本報告與 `reviewer-output.json`）；未 commit、push、install、改狀態或修改其他檔案。所有檢查以 `$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'`、`python -B`、pytest `--basetemp` 於 workspace 外暫存目錄執行。`AES/` 內無 `__pycache__`；執行前後 subject digest 不變。

## 1. 唯讀核對命令與輸出摘要

1. **身份 digest**
   - `python -B -c "from aes.full_scope import _subject_from_root; _subject_from_root('AES')"` → `7c9d74d58b478b8398c0253497097ede49529458dd4e260958822a2cc0ecac70`，326 files；`git -C AES rev-parse HEAD` = `328e0e740a8ac20703828b97663ed23c6776b180`。
   - `sha256(AES/AMBP/sources.json)` → `4c43ee634f0f9babfef81de5518892c8ca9f230bc42274365c6e3a7a5c328b96`（等於 `plan_digest`）。
   - `full_scope.oracle_digest(oracle-lock.json)` → `45ddf0b75f57eada7da5201ee2daeff3bef3e4e6ba48739cbe23861a7f57ad3f`；`full_scope.scope_digest(scope.json)` → `b5c7b5894be9470d624d41e133d5c66302dba5b6b86b0cfce6b64adef8bccc1a`（等於 contract_digest）。
2. **Ownership boundary regression**
   - `python -B -m pytest -o addopts='' -q -p no:cacheprovider --basetemp=<temp> v1/tests/test_ownership_inner_chain.py` → `3 passed in 0.16s`。
   - 驗證 6 個 facade `_impl.__file__` 均解析到 `AES-CKRS` 或 `AES-PA-ASES`、AES facade 不含 forbidden domain 定義、`trust_anchors.pytest_summary_allowed.__module__ == "pa_ases.assure_v1"`、child canonical files 存在。
3. **Child owner 針對性測試（抽查）**
   - `AES-PA-ASES`: `python -B -m pytest ... tests/test_v1_ownership_modules.py`（`PYTHONPATH=AES-PA-ASES/src`）→ `6 passed in 0.13s`。
   - `AES-CKRS`: `python -B -m pytest ... plugin-dist/ckrs/tests/test_knowledge_v1.py` → `2 passed in 0.07s`。
   - 未跑全量 pytest（依指示收斂；且 `v1/tests/test_req_130_positive.py` 會呼叫 `v1_audit.run_audits(ROOT)` 寫入 tracked evidence，已避免執行）；`v1/tests/test_ambp_v1_final_audit.py` 依賴重生成之 review/audit/remote 產物，留待 finalization 後執行。
4. **Doctor / live binding**
   - `python -B -m aes version` → `ok=true, product=AES, version=1.0.0, ambp_revision=2026.12.23-r14, profile=aes-joint`。
   - `python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs` → `ok=true`；`ambp_bundle ok=true`（digest `3bfb9bf0...dde4`, 6 files）；`ckrs_live_binding ok=true`（obs/expected tree `0b37a6ee...7f7c`）；`v1_live_bindings ok=true, status=PASS, errors=[]`；`matrix_digest=7518a7767f3c878421aa829d8f35baf2f7e2b9495446b9519fac4933525156f4`。
   - 直接呼叫 `binding_v1.check_live_bindings(AES, workspace, require_release_zip=True)` → `PASS []`；三 plugin declared/dist/archive/source 版本一致且 `source_dirty=false`；matrix digest 同上。
5. **Child repo git 狀態**
   - `git -C AES-CKRS status --porcelain` → 空；HEAD `7104d26814309ac4635366db44775df5d9710447`（tree `c938a602...0d51`）；tag `v0.7.0` 指向 HEAD；檔案 `plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py` 54370 bytes（HEAD commit 新增 1284 行）＋ `plugin-dist/ckrs/tests/test_knowledge_v1.py`。
   - `git -C AES-PA-ASES status --porcelain` → 空；HEAD `633358414f4d98318646799dda250a323e9d4008`（tree `625c1f6a...a62`）；tags `pa-ases-blueprint-compiler-v0.5.0`、`pa-ases-fde-stack-v0.4.0` 均指向 HEAD；`src/pa_ases/{oirp_v1,compiler_v1,sbb_v1,fde_v1,delivery_v1,assure_v1,v1_common}.py` 存在。
6. **ZIP / tree / checksum / receipt / probe**
   - SHA-256：AES release `86fee136...7638`（805253 bytes，148 files）；CKRS `ad804c38...cfcea`（265421 bytes，57 files）；PA compiler `4fa8e6ad...19b`（8483 bytes，8 files）；PA fde `1b744e28...1ee3`（10830 bytes，10 files）。`gpt-upgrade-2026-12-23-v100/SHA256SUMS.txt` 與四 zip + README 全部相符；`core/release-pin.json` 與 AES zip 相符；AES lock 的 PA zip hashes 相符。
   - `release/aes-1.0.0-plugin.zip` 148 members 與 `plugin-dist/aes` 148 files 位元組逐一相符；`src/aes` 44 py 與 `plugin-dist/aes/runtime/src/aes` 44 py 完全一致；PA zips 8/8、10/10 與 plugin-dist 位元組相符；CKRS zip sha 與 `ckrs-0.7.0-package-manifest.json`、release receipt 一致；`plugin.json` version 三 plugin 均等於 declared 0.5.0/0.4.0/0.7.0。
   - PA release receipt（`delivery/evidence/v1-owner-runtime-2026-12-24/release-receipt.json`）7 個 runtime_sha256 全數吻合、兩 plugin manifest_sha256 吻合、`build-plugins.py` 已更新 0.5.0/0.4.0；CKRS release receipt `plugin_tree_sha256=0b37a6ee...`、manifest sha、zip sha、pytest 124 passed（raw log sha/bytes 吻合）、install probe tree_match=true、LKG rollback ok；PA pytest receipt 756 passed/1 skipped（raw log sha/bytes 吻合）。
   - `AES/evidence/v1/delivery/install-probe.json` / `install-readback.json` / `rollback-receipt.json`：`ok=true`，1.0.0 安裝 148 files readback 通過、rollback 至 LKG 0.11.0（83 files）、再安裝回 1.0.0，皆綁定目前 release zip sha `86fee136...`。CKRS 0.7.0 install probe 綁 tree，Pd/fde receipt 綁 zip sha。
7. **RCA 證據**
   - `research/aes-v1.0.0-release-2026-12-24/RCA-OWNERSHIP.md` 與 JSON 存在；4 lanes（lane-ambp 34K/305 行、lane-child 48K/324 行、lane-history 28K/316 行、lane-impl 34K/261 行）＋ `pre-fix-hashes.json`（記錄 pre-fix AES 6 facade、trust_anchors、child plugin.json 與三 repo HEAD）。
   - `ckrs-engineering/`：5 個 input/out/receipt（aes-src, ambp, blueprint, ckrs, pa），receiver `ok=true`、kind `EngineeringResearch`、findings 非空。
   - `ckrs-rca/`：3 cases（ckrs-knowledge, pa-compiler, pa-fde），每案 `rca-result.json` hypotheses H1=`CONFIRMED_EXPERIMENT`、H2=`REJECTED_EXPERIMENT`；`verify-out/regression-result.json` `oracle_exit=0`、`same_oracle_regression_ok=true`、`original_unchanged=true`。
   - `ckrs-research-run/`：JIT run 檔案齊（brief/goal/registry/scope/report-audit/query-summary/5 searches/query-ledger/roots-snapshot/delivery-manifest/jit-state/search receipts）；`report-audit.json ok=true, missing_dimensions=[], covered=[root_cause,evidence,limitations], locator_count=41, distinct=37`；`research-report.md` 與 `RCA-OWNERSHIP.md` 位元組相同（SHA-256 `029768ce...e2a4`）。
8. **README/AGENTS 與殘留 stale 檢查**
   - `AES/README.md`（4186 bytes）與 `AES/AGENTS.md`（5646 bytes）已完整重構：版本 1.0.0/r14、內鏈 0.7.0/0.5.0/0.4.0、ownership 表、thin adapter 說明、RCA 證據位置、v1 快速命令、fail-closed 表；grep `PLANNED|TODO|TBD|待辦|blocker|BLOCKING|0.11.0|0.6.0|0.2.0|r13|未實作` 無殘留 stale/PLANNED；「非阻斷可選」正確列出外部評測/J5/宿主簽章/授權，未誤列阻斷。
   - 但封裝內 `AES/plugin-dist/aes/README.md`（359 bytes，且隨 release zip 出貨）仍為 v0.11.0/r12 舊文案（見 AF-01）。

## 2. 20 Axes

| # | Axis | Status | 摘要 |
|---|---|---|---|
| 1 | identity_and_digests | PASS | recomputed subject `7c9d74...` 326 files、plan sha `4c43...`、oracle `45ddf...`、scope `b5c7...` 全相符；無 pycache。 |
| 2 | ownership_boundary_adapters | PASS | `src/aes/{knowledge,oirp,compiler,sbb,fde,delivery}_v1.py` 均 521–527 bytes、只 import `child_runtime` 並轉發公開名稱；grep 無 domain 定義；`plugin-dist` mirror 一致。 |
| 3 | child_canonical_knowledge_v1 | PASS | CKRS `ckrs_runtime/knowledge_v1.py` 54370 bytes；test_knowledge_v1.py 2 passed；`KnowledgeStore`/RAW/STRUCTURE/SEMANTICS/ACL/invalidation 實作在 child；CKRS tree pin 相符。 |
| 4 | child_canonical_pa_compiler_oirp_sbb | PASS | PA `oirp_v1.py`(10305)/`compiler_v1.py`(10753)/`sbb_v1.py`(26460) 在 child 且受測試；test_v1_ownership_modules 6 passed；AES 只保留 adapter。 |
| 5 | child_canonical_pa_fde_delivery_assure | PASS | PA `fde_v1.py`(2819)/`delivery_v1.py`(10945)/`assure_v1.py`(2144)/`v1_common.py` 在 child；release receipt runtime_sha256 全吻合；A1/A2 在 assure_v1。 |
| 6 | trust_anchors_a1_a2_delegation | PASS | `trust_anchors.py` import `pa_ases.assure_v1` 並綁 SUMMARY_RE/ANSI_RE/SUMMARYISH_RE/_undecorate/pytest_summary_allowed；AES 內無其他定義；module check 通過。 |
| 7 | child_git_commit_tag_receipts | PASS | CKRS commit `7104d26` + tag `v0.7.0`；PA commit `6333584` + tags `pa-ases-blueprint-compiler-v0.5.0`/`pa-ases-fde-stack-v0.4.0` 均指向 HEAD；release receipts/probe/pytest 齊全且 raw hash 吻合。 |
| 8 | child_clean_worktrees | PASS | `git status --porcelain` 兩 child repo 皆空；無 dirty 版本字串；seed commit/tree 與 lock 一致。 |
| 9 | live_binding_and_version_matrix | PASS | doctor `v1_live_bindings ok=true`、`check_live_bindings(require_release_zip=True)` → `PASS []`；matrix digest `7518a776...`；三 plugin version/dist/archive/source 一致、cache 非 runtime。 |
| 10 | lock_profile_schema_consistency | PASS | `AES.lock.json`/`aes-joint.json`/`release-pin.json`/orchestration schema 版本 1.0.0/r14 與實作一致；lock commits/trees/zips 等於 child HEAD；advisory：PA `previous_main_commit` 仍為 `b891ff4` 而非 direct parent `cca5fbe`（AF-04）。 |
| 11 | release_zip_tree_manifest_bytes | PASS | AES zip 148 members == plugin-dist 148 files；src/runtime mirror 0 diff；release-pin sha/bytes 相符；PA/CKRS zip 與 plugin-dist/package-manifest 相符；GMP 升級包 SHA256SUMS 全部相符。 |
| 12 | gpt_upgrade_package | PASS | 4 zips + README.md 均與 SHA256SUMS.txt/來源一致（aes 86fee1、ckrs ad804c、pa compiler 4fa8e6、pa fde 1b744e、README 60a4ba）。 |
| 13 | child_release_receipts_and_probes | PASS | CKRS receipt/probe/pytest raw 綁 tree `0b37a6ee...`、124 passed；PA receipt 綁 zip sha/runtime sha、756 passed/1 skipped；install probe tree_match=true、rollback LKG ok。 |
| 14 | delivery_install_readback_rollback | PASS | install-probe/install-readback/rollback-receipt `ok=true`，1.0.0→0.11.0→1.0.0 皆 readback 148/83 files；binding sha 對齊目前 zip。 |
| 15 | readme_refactor_consistency | PASS | 頂層 `AES/README.md` 完整重構，版本/ownership/quick verify/evidence/claim ceiling 與實作一致，無 PLANNED/stale。 |
| 16 | agents_refactor_and_blocker_wording | PASS | `AES/AGENTS.md` 完整重構，狀態表、10 條不可違反、repo ownership、快速命令、fail-closed 表正確；外部評估/J5/授權明確非阻斷。 |
| 17 | packaged_docs_consistency | ADVISORY | `plugin-dist/aes/README.md` 仍寫「v0.11.0 / AMBP r12」且隨 zip 出貨（AF-01）；不影響 byte binding 與 runtime，但為封裝文件 stale。 |
| 18 | ownership_boundary_tests | PASS | AES ownership regression 3 passed；PA v1 ownership 6 passed；CKRS knowledge_v1 2 passed（皆 temp basetemp，無 tracked 寫入）。 |
| 19 | rca_evidence_completeness | PASS | RCA-OWNERSHIP.md/JSON、4 lanes、pre-fix-hashes、5 engineering receipts（ok=true）、3 rca-investigate + 3 verify-fix（H1 confirmed/H2 rejected、exit 0、original_unchanged true）、JIT research run（report-audit ok、dimensions 全覆蓋）。 |
| 20 | pre_finalization_staleness_and_claim_ceiling | ADVISORY | 預期 pre-finalization：DELIVERY-MANIFEST 1333 files/3 unlisted/many hash mismatch；full-scope ledger/binding/acceptance/review/audit 綁舊 subject `a08e...`/plan_revision 13；CR-REGISTER 與 AMBP r14 mirror 仍指 `src/aes/*_v1.py`/PLANNED（AF-02/03/05/06）；claim ceiling 正確維持 TEST_ENV_ONLY/host false/LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED。 |

## 3. Blocking Findings

**無（0 個）。** Ownership 修正真正落地：6 個 capability canonical 實作在 child runtime，AES 為不含實作的 thin adapter，`child_runtime.py` 解析 owner root 並 fail-closed；A1/A2 parser 委派 PA `assure_v1`。Child repos 已 commit、tag 指向 HEAD、worktree clean，release receipts/probe/zip/tree/checksum/版本矩陣一致，doctor/live binding PASS，README/AGENTS 重構完整，RCA 證據齊全且可追溯。

## 4. Advisory Findings

- **AF-01（封裝文件 stale）**：`AES/plugin-dist/aes/README.md:1-7` 仍為「AES v0.11.0 Plugin Package / AMBP r12 / 0.6.0-era」文案，且被收入 `release/aes-1.0.0-plugin.zip` 與 `plugin-dist` tree。頂層 `AES/README.md` 已更新且 zip/tree 位元組一致，故不列阻斷；建議 next release build 或 finalization 一併更新該 stub README（並確保 zip/release-pin/receipt 重綁）。
- **AF-02（DELIVERY-MANIFEST 未重建）**：`AES/DELIVERY-MANIFEST.json`（created_at 2026-12-23T18:30:31Z, 1333 files）與目前 worktree 不一致：`verify-manifest` 回報 3 unlisted（`src/aes/child_runtime.py`、`plugin-dist/aes/runtime/src/aes/child_runtime.py`、`v1/tests/test_ownership_inner_chain.py`）及 60+ hash/bytes mismatch（README/AGENTS/lock/profile/release zip/gpt/plugin-dist/audits/delivery 等）。屬 pre-finalization 預期；Main 需在 ACCEPT 後重建 manifest、release-pin、remote readback、manifest-verify/secret-scan。
- **AF-03（full-scope / review / audit 產物仍綁舊 subject）**：`AES/evidence/r14/full-scope/{binding.json,ledger.json,acceptance-result.json,fsar-review.json}` 綁舊 `subject_digest=a08e765b...`、`subject_files=324`、`plan_revision=13`；`AES/evidence/v1/audits/summary.json` 綁 `07ed2402...`；`AES/evidence/v1/review/{review.json,fsar-raw.md,reviewer-output.json}` 為舊 review round。以上皆為 pre-finalization 舊綁定；Main 需於 fresh review ACCEPT 後重建 final-gate/ledger/ledger-pin/anchor/acceptance/E2E/review.json/loop-audit。
- **AF-04（lock metadata 小不一致）**：`AES/core/AES.lock.json` 的 `components.AES-PA-ASES.previous_main_commit` 仍為 `b891ff4255...`，但目前 child HEAD `6333584` 的直接 parent 是 `cca5fbe2df...`；此欄不參與 `binding_v1` PASS 判定（source_commit/source_tree/zips/tag 均正確），建議 finalization 對齊。
- **AF-05（治理/規格層殘留，RCA 已明列）**：`AES/AMBP/governance/CR-REGISTER.tsv` 的 CR-V1-07/08/09/10/11/12/15 等 closure_evidence 仍列 `src/aes/*_v1.py`/現為 adapter 的 `trust_anchors.py`；`AES/AMBP/r14/` mirror 與 root 狀態欄位仍有 `PLANNED_V1`/`MUST_CLOSE_BEFORE_GATE` 對 `PASS_TESTED`/closed 的矛盾。RCA-OWNERSHIP.md「Limitations」與 README 已誠實揭露需 additive 治理收斂；不影響本次 code ownership 落地，列 advisory。
- **AF-06（未跑全量／2 個後期測試未跑）**：依指示僅跑 ownership regression（AES 3、PA 6、CKRS 2 passed）＋ doctor/live binding＋靜態一致性；未跑全量 pytest。`AES/v1/tests/test_req_130_positive.py` 會寫入 tracked audits，未在唯讀審查中執行；`test_ambp_v1_final_audit.py` 依賴 finalization 後新 review/audit，Main 需於 finalization 後執行。`plugin-dist/aes/skills/aes-workflow/SKILL.md:48-52` 仍列歷史 0.8.0–0.11.0 bullets（無 1.0.0 ownership bullet），屬歷史資訊非阻斷。

## 5. Claim Ceiling / 邊界

- 全部本地證據與本 review 皆為 `TEST_ENV_ONLY`；`host_authenticity_verified=false`；FSAR 獨立性為 `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`（fresh read-only context，非宿主簽章）；CEE `DESCRIPTIVE_ONLY`。
- 未執行／不宣稱：external public-web、外部獨立評測、J5/host signature、formal host attestation、license selection；依 Owner 裁決為非阻斷可選，不列 blocking。
- 本次審查為 working tree（pre-commit）review；commit/push/tag/release 由 Main 依流程完成，完成後舊 manifest/full-scope/review 綁定需重生成（AF-02/AF-03）。
- 結論：**ACCEPT**。
