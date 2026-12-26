# OWNER DECISIONS｜等待 Owner 裁決

> 本研究只提出可施工方案與 owner-gated WPs，不自行升格為 grant，也不修改 active writer 的目標。**研究交付後即停，不自動展開施工。**

| # | 待決策 | 建議 | 對應 owner-gated WPs | 不做/延後的代價 |
|---|---|---|---|---|
| D1 | 是否承認 errata、把 G0–G4 規劃轉為下一 additive revision 的 CR 候選，並在 Owner grant 下施工？ | **是；先批 additive G0：WP-00C/00D/00B，以及三地驗證矩陣 WP-05A**。`AMBP/r20/**` 不動。 | WP-00C, WP-00D, WP-05A | 政策全量仍非自動強制；300/557 CI 缺口與 negative validator 覆寫仍存在；三地/legacy 無統一矩陣 |
| D2 | 是否允許 active writer 結束後以兩階段 cutover 處理頂層入口？ | **是；只 additive CURRENT pointer；quiescence 後才 copy/hash/redirect→Owner move** | WP-00A | 新 session 續讀 r17；現在搬會踩 active GOAL/PLAN/TASKS |
| D3 | 是否批准 G1 證據 graph/cache 的 shadow 與後續啟用？ | **是；shadow only 先跑，非 full skip 需另一次 Owner 明批**；LIGHT 仍含 fresh FSAR。 | WP-01C, WP-01E2 | 全量重封與重複 deterministic evidence 繼續支費；無 baseline 證改善 |
| D4 | 是否批准五鏈/治理/宿主/eval 的 additive 工作包？ | **是，依 DAG 分階段：WP-04A 先重收 catalog/A/B，WP-04E 先接 loop step，宿主/eval 後續。** | WP-04A, WP-04E, WP-05B, WP-06A | 模型說法矛盾、治理仍靠手動、宿主仍 Codex 形狀、價值無評測 |
| D5 | 是否授權 policy 與衛生清理？ | **WP-02C/03A/04C 收斂成封閉 policy 與單一證據通道；衛生只准非 tracked/可重生副本，拒絕 tracked ZIP/manifest/history 去重。VM Muse 先驗連線與 LKG rollback。** | WP-02C, WP-03A, WP-04C, WP-07A | 保護級存在被誤降級的風險；evidence body 重複；372 ZIP/雜項增掃描負擔；魯莽去重破壞 pins/歷史 |
| D6 | 是否接納 JIT 三要素為 G0–G4 增補規劃？ | **接納為 `WP-JH-01 / WP-JF-01 / WP-JS-01`，只規劃、不啟動施工；研究交付後即停。任何實作需新 CR/grant，且不得新增 runtime/scheduler/daemon/registry。** | WP-JH-01, WP-JF-01, WP-JS-01 | Dynamic Harness/Feedback/Stopping 仍是散落 helper，無統一 policy/evidence/stop decision 契約 |

## Owner-gated WP ↔ 決策對照（覆蓋全部 17 項）

| 決策 | WPs | 數量 |
|---|---|---:|
| D1 | WP-00C, WP-00D, WP-05A | 3 |
| D2 | WP-00A | 1 |
| D3 | WP-01C, WP-01E2 | 2 |
| D4 | WP-04A, WP-04E, WP-05B, WP-06A | 4 |
| D5 | WP-02C, WP-03A, WP-04C, WP-07A | 4 |
| D6 | WP-JH-01, WP-JF-01, WP-JS-01 | 3 |
| **合計** | **17/17 `owner_decision_required=true` 全數映射** | **17** |

## 已明確不做

- 不覆寫 r14–r20 歷史 bytes、tags、ZIP、evidence；WP-00C 只做新 additive wrapper。
- 不建立第二 runtime/registry/scheduler/daemon/第四插件；不重建自製 router。
- 不將 CKRS 0.9.0 推公開歷史 remote；不把 `TEST_ENV_ONLY` 升格為 production/qualification。
- 不把 CEE 改成 relative-advantage gate；不自動降級安全/證據偽造/scope bypass。
- 不用「減少 token」取代 correctness/fidelity；不把 budget/no-progress/UNKNOWN 寫成 ACCEPTED。
- 不在本研究交付後自動展開任何施工；D1–D6 未獲新 grant 前，狀態維持 `PROPOSED_NOT_IMPLEMENTED`。

