# AES v0.10.0 Goal（AMBP 2026.12.22-r11）

## 定案

| 項目 | 值 |
|---|---|
| Mission | `AES` |
| Product version | `0.10.0` |
| AMBP revision | `2026.12.22-r11` |
| Governance | `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`（主用＋可執行施工；AES 0.10.0） |
| Authorization | `OWNER-AUTHORIZATION-2026-12-22-r13.md` / `CR-AES-028` |
| Runtime | `V0100_FSCL_R11_IMPLEMENTED_LOCAL_TESTED` |
| Mounted plugin contracts | Blueprint Compiler `0.5.0`、FDE Stack `0.4.0`、CKRS `0.7.0`（product pin CKRS 0.6.0 保留） |
| Evidence ceiling | `TEST_ENV_ONLY`、`host_authenticity_verified=false`、`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED` |

## 目標

1. 以 FSOC 凍結完整必要成果；任何施工階段不得把 committed scope 改成 optional 或局部交付。
2. 以 Authoritative Oracle Lock 拒絕下游降低門檻，以 typed evidence/raw/producer receipt 僅接受真實驗收。
3. 以 FSAR 獨立全量審查、Mission Acceptance 交易式閘門、SBB-LI 單核雙入口、JIT/TRC 真消費與 EDL D3/D4 真修補閉合 FSCL。
4. 完成 AMBP r11 全量編制、v0.10.0 封裝/安裝/LKG/回歸/證據與 GitHub main/tag/Release readback。

## 硬邊界

- 單一 Owner、Main 唯一 canonical writer；無第四 plugin/runtime/scheduler。
- 歷史 v0.5.0–v0.9.0 tags/ZIP/evidence 與原始上游唯讀；不改 ruleset。
- 作品授權、外部評測、J5/宿主簽章只為非阻斷 advisory；CEE 固定 `DESCRIPTIVE_ONLY`。
