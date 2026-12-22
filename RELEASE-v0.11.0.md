# RELEASE-v0.11.0 — AMBP 2026.12.22-r12 完整檢查、缺口修補與 trust hardening

- AES `0.11.0` / AMBP `2026.12.22-r12`；`CR-AES-029` / `OWNER-AUTHORIZATION-2026-12-22-r14.md`；發布 tag `v0.11.0`、GitHub Release `v0.11.0`、GitHub Actions `AES candidate validation`（狀態以 `evidence/r12/remote-readback.json` 與 `research/aes-fullstack-r12-2026-12-22/delivery-evidence/remote-readback.json` 的實測 readback 為準）。
- 範圍：106 REQ / 119 DAG / 177 AC；FSOC v2 committed universe 106（14 active + 92 inherited）；22 active exact cases `AC-AES-156..177`。
- 修補：FSOC/Oracle authority 與 CR sha、oracle case-outcome 精確映射與 metric schema 分離、`full_scope_evidence` 信任註冊與 runner sha、RoundGuard binding guard、`revise_plan` 同交易撤銷 stale tickets/grants/leases/results、SBB decision digest/fit-gap/why-reject、JIT strict trigger_basis/artifact digest、TRC 真實 probe/consumer 收據與 registry errors fail closed、EDL D5/D6 paired manifests、FSAR-R12-43/50/51 external detached trust anchor（`root_mode=snapshot|repo`、完整 TCB pins、strict pytest summary pin、snapshot rows/coverage、pycache/symlink 拒絕、loop_audit subject 重算）、文件/版本漂移修補與首頁重構。
- 封裝：`release/aes-0.11.0-plugin.zip`（83 files、392,118 bytes、SHA-256 `abf8318a1c7c5e1aac5017834f83d22b78d2ae82b86abbdacc3af292edd856ee`）；bundle `532f425b870fd474fb3af29e3d22c66d1c5b4f029209f5f7bd2b59555366dc9c`；GPT 升級包 `gpt-upgrade-2026-12-22-v0110/`；`DELIVERY-MANIFEST.json`。
- 證據：`evidence/r12/`、`AMBP/r12/`；FSAR/full-scope：`evidence/r12/full-scope/`（FSAR review／ledger／binding／raw／acceptance-result／mission-acceptance-e2e，實際內容以檔案為準）；`evidence/r12/state.db`。
- 驗收（以檔案為準）：AES full pytest＝`evidence/r12/pytest-aes.txt`（0 failed）；PA `750 passed, 1 skipped`；CKRS `45 passed`；loop audit `STRUCTURAL_PASS_ONLY`；secret scan 0；install probe `PASS_TREE_MATCH_LKG_PRESENT`；manifest verify ok。
- Claim ceiling：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；FSAR `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；CEE `DESCRIPTIVE_ONLY`。
- 外部評測、J5／宿主簽章與作品授權維持非阻斷可選；歷史 tags／ZIP bytes／evidence 不改寫；不改 GitHub ruleset／required checks。
