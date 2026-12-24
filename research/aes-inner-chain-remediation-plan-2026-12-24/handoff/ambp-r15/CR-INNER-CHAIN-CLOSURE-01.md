# CR-INNER-CHAIN-CLOSURE-01 — AES 全棧內鏈閉環 additive closure

| 項目 | 內容 |
|---|---|
| CR ID | `CR-INNER-CHAIN-CLOSURE-01` |
| Base | AES AMBP r14 `2026.12.23-r14`；r14 bundle `3bfb9bf05124b225904afa37799c16b7329733fbdec2563c053c5d0099d4dde4` |
| Candidate revision | `2026.12.24-r15-inner-chain-closure-candidate` |
| 本次 candidate bundle | `fac3badc26d912d6540c8b7bfd6351cddda8c28e9f359001628bae5c77bfdf43` |
| content digest | `36566c2042dce0c0ab983dff66f4d36e20aea70e5e6b1143a76edbe2d7aa832a` |
| 新增 REQ / tasks / AC | 16 / 17 / 48（保留 r14 130/208/228；總 146/225/276） |
| Target train | AES 1.1.0 / CKRS 0.8.0 / Compiler 0.6.0 / FDE 0.5.0（LKG 1.0.0/0.7.0/0.5.0/0.4.0） |

## 問題

r14 的 130 REQ / 208 DAG / 228 AC 與 v1 code relocation 已完成，但內鏈仍未形成可安裝、可消費、可治理的閉環：PA plugin ZIP 無 runtime；`child_runtime` 可命中舊 cache/回退 workspace；CKRS CLI 未消費 `knowledge_v1` 且 `__version__` 落後；PA production CLI 未全面消費 `*_v1`；AMBP wide write scope/overlap 仍可讓 AES 吸收 child 工程；CR closure evidence 仍指 AES facade；active root 與 r14 historical snapshot 狀態矛盾；`binding_v1` 硬編 legacy cache；缺 installed-only non-workspace E2E、actual remote publication/readback、docs freshness、CEE/JIT/prefab ownership 與 anti-substance-bypass release gate。

## Additive remediation

- Requirements：`REQ-AES-131..146`；Tasks：`T209..T225`；Acceptance：`AC-AES-229..276`；change units：`CU-01..16`。
- Runtime/CLI：PA plugin-dist 與 ZIP 內含 canonical `src/pa_ases` + runtime.json；CKRS/PA production entrypoints 消費 `*_v1`；deterministic LF ZIP、reproducible receipt。
- AES control plane：deterministic `child_runtime`、installed-only cache probe、fail-closed binding/doctor、installed-only E2E、release substance gate。
- Governance：`CR-CLOSURE-AMENDMENT-R15.tsv` 指向實際存在的 child canonical module/test/receipt（不改 r14 rows）；`AMBP/MIRROR-SYNC.json` 記錄 immutable r14 baseline_commit + 全檔 hash、active root/r15 逐檔 hash pairs；active root T138–T149 收斂為 closure-only scope；T209–T225 單一 repo/owner、無 broad/overlap、v1/tests 明列；`ADR-R15-SHARED-OWNER.md`、`OWNERSHIP-BOUNDARY.json`、`capability-placement.json` 正式化 shared owner。
- Remote：grant 後真 `git ls-remote` + actual Release asset bytes readback；無 grant 只准 sealed `HOLD_NO_RELEASE`（`claimed_published=false`、`assets=[]`、無 remote hashes），仍可條件式 required PASS，但不得宣稱 published。
- Receipts：remediation receipt 為 25-case `PAASES_ASSURANCE_RECORD`，PA `assure.consume` 可獨立重判；`subject_tree_digest` 由 harness 獨立重算綁定 lock/profile/product trees/child HEADs + oracle/exact hash。

## 邊界

- r14 130/208/228、歷史 tags/ZIP/evidence、`AMBP/r14/**` 不變；只做 additive r15 與 active root/r15 mirror。
- 未取得 Owner 簽署 `AMBP_AUTHORIZED_FOR_CONSTRUCTION` 與 clean preflight READY 前不得施工；Owner 簽署授權與 release grant 是分離的兩個閘門。
- 所有本地證據標 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；不自動 release、不 force-push、不移動歷史 tags、不改 GitHub ruleset。
