# AES v0.8.0 — FSC Full-Stack Loop Upgrade (AMBP 2026.12.21-r9)

- **Version**: `0.8.0`
- **AMBP**: `2026.12.21-r9`（`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`）
- **Release tag**: `v0.8.0`
- **Runtime**: `V080_FULLSTACK_FSC_IMPLEMENTED_LOCAL_TESTED`；R2-P8 維持 `IMPLEMENTED_LOCAL_TESTED`
- **Rollback LKG**: `v0.7.0`（tag/bytes preserved）
- **Blueprints**: 《AES全棧工程閉環_升級藍圖》(AES-FSC-2026.12.21-r1) + 《AES 全棧閉環_升級_討論》

## Highlights

- **DOP 用途驅動治理**：profile `purpose=PERSONAL_PRIVATE_COMMUNITY`、`nonblocking` 三項；`aes purpose check` 將已裁定 optional 轉 ADVISORY，安全/授權仍 scoped block。
- **RCC 需求閉合**：`src/aes/closure.py` + `aes closure project|verify|summary`；`AES_RCC_CLOSURE_CONTRACT`；r8 baseline VERIFIED_SAME_OUTCOME，r9 cohort REQ-049..060 必具 task+case；exact-set/孤兒/cycle/降級 fail-closed。
- **TRC 工具落地義務**：`src/aes/tool_realization.py` + `aes tools project|verify`；15 欄位 obligation、7 policy、DAG deadline、Resolved≠Installed≠Wired≠Qualified≠Active。
- **JIT 能力路由**：`src/aes/capability_routing.py` + `aes capability registry|verify`；14 能力逐一被考慮、四狀態、routing violation/orphan 檢核。
- **EDL 實質進化 Dogfood**：`scripts/edl_dogfood.py` Tier B；動態 version/ambp_revision；before 紅→修補→after 綠且 same oracle digest → IMPROVED，否則 REJECTED；缺值 NOT_MEASURED。
- **結構預檢**：`scripts/closure_preflight.py`；positive STRUCTURAL_PASS_ONLY，缺 install/stale subject/unmet dependency/wrong case → FAIL_CLOSED exit 1。
- **CI 修補**：validate.yml + non-required candidate checkout pinned CKRS sibling (1323841667cacc78aa30caf397e5c3415c32b1af)、hash-locked runner、doctor --ckrs-root、verify-manifest；conftest deterministic process probe + missing-codex negative；required check identity/ruleset 不變。
- **AMBP r9**：27 turns / 60 REQ / 69 DAG / 97 AC；CR-AES-026；Owner authorization r11；四 Blueprint/OpenSpec/acceptance/bundle 同步；PLANNED gap = 0。
- **工具選型矩陣**：Native Codex REUSE、OpenSpec 2.4.1 / mise / REA v7.2.0 candidate、zizmor optional、外部評測 suites SKIPPED_BY_OWNER、重複控制面框架 REJECT；無第四 runtime/scheduler。

## Release artifact

- `release/aes-0.8.0-plugin.zip`
- Size: 199,031 bytes; 43 files
- SHA-256: `c22a945eff772072f714f8cbfcf007aaa2dbb0e4c3689d2c782dd6d8d05c0f0c`
- AMBP bundle digest: `35d7241c6175e22029c5eaa0de5f1589ff9b0ea85e6798e29f01a146b7d6173a`
- AMBP content digest: `ab1fde9a318d6004ee1a9d2db39f432d6902f9fec7966e80a976668913cc77f0`
- Plugins: Blueprint Compiler `0.4.0`、FDE Stack `0.2.0`、CKRS `0.6.0`
- CKRS tree: `6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1`

## Verification

- AES full pytest：`evidence/r9/pytest-aes.txt`
- PA full pytest：`evidence/r9/pytest-pa.txt`
- CKRS plugin-dist tests：`evidence/r9/pytest-ckrs.txt`（45 passed）
- EDL Tier B：`evidence/r9/dogfood/edl-report.json`
- RCC closure contract：`evidence/r9/closure/closure-contract.json`
- Secret scan：`evidence/r9/secret-scan.json`（0 findings）
- Manifest / install probe：`DELIVERY-MANIFEST.json`、`evidence/r9/install-probe.json`
- Release receipt：`evidence/r9/RELEASE-RECEIPT.json`

## Boundaries

- `TEST_ENV_ONLY`、`host_authenticity_verified=false`；不是宿主簽章或 formal qualification。
- 作品授權維持現狀；外部獨立評測、J5／宿主簽章為可選待辦不阻斷。
- 舊 v0.5.0/v0.6.0/v0.6.1/v0.7.0 tags／bytes／歷史 evidence（含 r8）保留；原始上游唯讀；CEE 固定 `DESCRIPTIVE_ONLY`；ruleset 未改。
