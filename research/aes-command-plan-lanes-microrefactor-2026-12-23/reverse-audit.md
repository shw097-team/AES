# Reverse Audit — 指揮官／PLAN LANE／各審查 LANE R0

1. **主計畫存在是否等於 Commander/PLAN/Reviewer v1 已完成？** 否。主計畫 L3/L5/L1500 明示 FAIL-CLOSED、研究 NOT_RUN、施工未授權；本輪只是 LIMITED R0。
2. **藍圖定義四 Reviewer Profile 是否等於 RRR/ABAR 已實作？** 否。AES `src/tests/scripts/.codex/core` 無 `ABAR|RRR|ADMITTED_FOR_AMBP|ADMITTED_FOR_CONSTRUCTION`；只有 FSAR TOML 與 full_scope `AES_FULL_SCOPE_REVIEW`；`test_core_lane_admission.py` 不存在。
3. **RoundGuard.finish 回傳 mission_terminal=false 是否代表沒有第二終態？** 否。`round_guard.py:382-394` 仍以 `new_state="ACCEPTED"` 寫自身 `missions.state`，且未以 binding `terminal=true`／scope MISSION 限制；AGENTS:27 明禁。
4. **plan revise 是否只失效受影響 tasks？** 否。`plan_registry.py:367-381` 以 mission_id + plan_revision<new_rev 全量撤銷 tickets/grants/leases/results；invalidated_tasks 僅回傳欄位。
5. **reviewer receipt 的 fresh_context/read_only 是否可證明 OS 獨立？** 否。只是 caller JSON boolean＋digest/context id 比對；full_scope 只拒空/PROMPT_ONLY/SELF_DECLARED；無 host/sandbox raw。
6. **279 collected 是否等於 tests 通過？** 否。本輪只 `--collect-only`，未執行；279 是既有 tests，不是 TT-01P..18N 36 nodes。
7. **AES 0.11.0 是否與 CKRS/PA 版本一致？** 否。doctor `--ckrs-root` 回 BINDING_MISMATCH；PA plugin-dist 0.4/0.2 vs AES labels 0.5/0.4；dirty compiler.py 未解。
8. **AES_HOST_RAW_ROOT 未設但 probe_host 有旗標，可否稱 Native 多代理？** 否。多數旗標來自 caller token，host_adapter 只容許未 attestation 的 local raw，無實際 child/session/time overlap。
9. **CEE 可支持 1+1>2？** 否。profile 固定 DESCRIPTIVE_ONLY；無 matched Native/r12/candidate telemetry 或 heldout；缺測 null。
10. **G01–G18 是 GitHub required checks？** 否。是候選內部 Gate；workflow 只觀測到 `validate` job；ruleset 遠端未回讀；不得改 required identity。
11. **舊 r12 FSAR ACCEPT 可借作 v1 ABAR/FSAR？** 否。它是施工後舊 subject、TEST_ENV_ONLY、7 advisory；RRR 是研究充分、ABAR 施工前、FSAR 施工後，不可互代。
12. **歷史版本／dirty 已修好？** 否。本輪再次量得 PA plugin-dist 與 ZIP、AES label、CKRS mismatch、dirty compiler.py（+6 lines）；未修改、未清除。
13. **外部資料是 DIRECT_U1/VERIFIED？** 否。全部 SEARCH_SURFACED/ATTACHMENT_CITED，只 SUPPORT，無本地效能/安全證明。
14. **本輪有修改 repo state 或發 Grant？** 否。只寫 run dir；AES main clean，PA/CKRS 未改；Owner CR/AMBP/ABAR/FSAR/Grant/Release 仍未授權。
