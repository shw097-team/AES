# AES v0.11.0 — AMBP 2026.12.22-r12 完整檢查、缺口修補與 trust hardening

- AES `0.11.0` / AMBP `2026.12.22-r12`；`CR-AES-029` / `OWNER-AUTHORIZATION-2026-12-22-r14.md`；本輪交付 tag `v0.11.0`（遠端 readback：`evidence/r12/remote-readback.json`）。
- 範圍：106 REQ / 119 DAG / 177 AC；FSOC v2 committed universe 106（14 active + 92 inherited）；22 active exact cases `AC-AES-156..177`。
- 修補：FSOC/Oracle authority 與 CR sha、oracle case-outcome 精確映射與 metric schema 分離、`full_scope_evidence` 信任註冊與 runner sha、RoundGuard binding guard、`revise_plan` 同交易撤銷 stale tickets/grants/leases/results、SBB decision digest/fit-gap/why-reject、JIT strict trigger_basis/artifact digest、TRC 真實 probe/consumer 收據與 registry errors fail closed、EDL D5/D6 paired manifests、文件/版本漂移修補。
- 封裝：`release/aes-0.11.0-plugin.zip`（83 files、391,660 bytes、SHA-256 `2252d368de8b1aeb2d6121f9c4bbf894de407351e04289a45fb2e636af68da91`）；bundle `532f425b870fd474fb3af29e3d22c66d1c5b4f029209f5f7bd2b59555366dc9c`；`DELIVERY-MANIFEST.json`。
- 證據：`evidence/r12/`、`AMBP/r12/`；FSAR/full-scope：`evidence/r12/full-scope/`（FSAR review／ledger／binding／raw）；FSAR ACCEPT 後 finalize 寫入 `acceptance-result.json` 與 `AMBP/r12/FULL-SCOPE-ACCEPTANCE.json`。
- Claim ceiling：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；FSAR `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；CEE `DESCRIPTIVE_ONLY`。
- 外部評測、J5／宿主簽章與作品授權維持非阻斷可選；歷史 tags／ZIP bytes／evidence 不改寫；不改 GitHub ruleset／required checks。
