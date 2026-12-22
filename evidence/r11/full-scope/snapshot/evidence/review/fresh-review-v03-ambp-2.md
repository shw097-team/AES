# Fresh Review — AMBP / Assurance（AES v0.3.0，第 2 輪）

- **受審快照**：`AES` HEAD `243196a538f31196d1490a03af09ff42b2234726`（工作樹 clean）；審查為 fresh-context、唯讀，唯一寫入為本報告。
- **判定**：**HOLD — 不可 ACCEPT**。P0 × 0、P1 × 2、P2 × 5。AC-35 仍為 `HOLD` 屬等待本輪 re-review／後驗交付的正常狀態，不列為 P0。

## P1（阻擋驗收）

### P1-1　AC-26／AC-16 已標 PASS_TESTED，但「fresh review 0 P0/P1、最終交付、LOOP 已完成」目前不成立
- `AMBP/acceptance/cases.tsv:27` AC-AES-26 的 expected 明含「fresh review 0 P0/P1」與最終交付，現況卻仍為 `PASS_TESTED`；`AES/evidence/review/` 內最新兩份 v0.3 初次審查仍是 `HOLD`（本輪尚未產生可供其引用的通過結果），`cases.tsv` 的 AC-35 也仍是 `HOLD`。最終項未閉合前把 AC-26 寫成已通過是過度宣稱。
- `cases.tsv:17` AC-AES-16 為 `PASS_TESTED`，但 `AES/evidence/loop/LOOP-LOG-v0.3.0.md:3` 只有 Iteration 1；`AES/docs/LOOP-REPORT.md:9-15` 卻宣稱已跑 Iteration 2–4；workspace `upgrade-2026.12.20-v03/LOOP-LOG.md:5,9` 仍是 `IN_PROGRESS`／`Evidence: pending`，`TASKS.md:6-20` 的 E01–E15 全為 `TODO`。現有紀錄不足以支撐 AC-16／AC-26 的 PASS_TESTED。
- 建議：在真正完成最終 fresh re-review 與交付收斂前，AC-26 應維持 `HOLD`；同步更新 repo 與 workspace 的 LOOP log／tasks，且使 `docs/LOOP-REPORT.md` 的迭代數與實際 log 相同。

### P1-2　現行 OpenSpec 設計與任務清單仍和已修正的 GoalKey 契約／驗收狀態衝突
- `AMBP/openspec/changes/build-aes/design.md:185` 的 v0.3 delta 仍寫「`init(..., goal_key=None)` 預設 derive SHA256(binding)」；這正是前輪 code-review F1 被判 P1 的 fail-open，現行 `spec.md` REQ-AES-020、`src/aes/round_guard.py:217-223`、`tests/test_round_guard.py:388-396` 都要求 goal_key 必填。現行 active change 的設計文件不能保留這個已被否決的契約。
- `AMBP/openspec/changes/build-aes/tasks.md:117-124` 的 T19–T26 仍全部 `[ ]`，但 `cases.tsv:34` AC-AES-33 宣稱「四 PACK 與 acceptance/OpenSpec 同步」且為 `PASS_TESTED`；前輪 P1-2 的 tasks 未同步問題未修正。
- 建議：把 design.md 的 goal_key 條文改為「必填 64-hex、缺則 GOAL_KEY_REQUIRED」；依真實已完成項勾選 T19–T26（未完成的最終項保持未勾並對應 HOLD），並讓 AC-33 的同步宣稱與之相符。

## P2（文件／可追溯性衛生）

1. **AC-29 的測試節點不可解析**：`cases.tsv:30` 引用 `tests/test_round_guard.py::test_default_goal_key_from_binding_blocks_new_mission`，但 pytest collect 無此節點；實際新負測為 `test_goal_key_required_and_same_key_blocks_changed_binding_alias`（`tests/test_round_guard.py:388`）。
2. **AC-35 的 repo 證據路徑目前不存在**：`cases.tsv:36` 指向 `evidence/delivery/remote-readback.json`、`evidence/delivery/clean-clone.json`；`AES/evidence/delivery/` 尚無此二檔（現只存在於 workspace `delivery-final/`）。AC-35 現為 `HOLD`，可在後驗收斂時複製或改指正確路徑，但目前是未解析 locator。
3. **AC-18 的 PASS 依據仍是前版 v0.2**：`cases.tsv:19` 的 verification 仍指 `upgrade-2026.12.19-r2/delivery/readback-v02.json`、`clean-clone-verify-v02.json`、`evidence/delivery/README-v02.md`，未指向 v0.3 的 `delivery-final`／remote readback；雖 `delivery-final/remote-readback.json` 與 `clean-clone.json` 顯示目前 commit/tree 相符，acceptance 的證據定位仍錯版。
4. **OpenSpec scenario／traceability 測試仍不完整**：`spec.md:209-228` 的 REQ-AES-018、023、024 各自仍無專屬 `#### Scenario`；`tests/test_manifest_bundle.py` 的 traceability 測試只驗 ID 字串、總數與 status 白名單，不驗 each-REQ-scenario、test node 存在、tasks 勾選或證據路徑可解析。
5. **文件衛生**：`AMBP/openspec/changes/build-aes/proposal.md:1-7` 仍自稱 v0.1.0／r1（v0.3 只追加在文末）；`CLOSEOUT.md:28` 引用的 workspace `FINAL-REMOTE-READBACK.json` 及 `docs/EVIDENCE-MAP.md:10` 的「final readback to be appended」仍屬待收斂狀態。另 secret scan 回執 `secret-scan-v03.json` 早於最終 manifest rebuild（記載 168 files；現行 repo 重新唯讀掃描為 154 text files、0 findings），最終交付時宜重產一份與 HEAD 同件的 scan receipt。

## 已獨立核對且通過的部分（非 finding）

- **Repo／manifest／bundle**：`git status --porcelain` 空；實跑 `python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .` 得 `ok=true`、`files_verified=153/153`、無 missing/unlisted/hash/bytes/unsafe/duplicate；`pa_ases bundle-info` 得 r3、6 成員、digest `32b35490…`。
- **測試與 skip**：實跑全套 pytest 得 `121 passed, 1 skipped`、exit 0；唯一 skip 為 host 無 symlink privilege 的 `test_manifest_bundle.py:123` 具名 skip，與 `pytest-v03.txt`／`pytest-v03-receipt.json` 相符。
- **秘密掃描**：唯讀重新掃描現行 repo 154 個文字檔（含精確本機 token 比對）為 0 findings；`secret-scan-v03.json` 亦為 0。
- **P-1 freeze／doctor**：`AES-PA-ASES` HEAD `8a9493e`／tree `54b886d`、`AES-CKRS` HEAD `2ec7090`／tree `b48c570…` 相符，工作樹乾淨、無 remote；`doctor --ckrs-root` 回 `VERIFIED_READBACK`，觀測插件版本 `0.5.0`、plugin tree `6fbabda…`、`runtime_dependency_on_pa_ases=false`。
- **交付後驗證據（workspace）**：`delivery-drill.json` `ok=true`，wheel SHA-256 `76462742…` 與 `delivery-final/wheel` 同件；`remote-readback.json` 與 `clean-clone.json` 均對到 `243196a`、tree `a396e3b…`，isolated clean clone manifest 153/153、pytest 121 pass/1 named skip、exit 0。此部分目前一致，AC-35 待本輪審查後更新屬正常後驗。
- **前輪主要缺陷已修**：CKRS 0.6.1 現行規範衝突已改為歷史／反例；sources r3 與 bundle 的 0.2 舊期望、`N<=3` 已同步；goal_key 已改必填；doctor live fail-closed；M1 錯誤碼／非物件 lane 已修；CEE synthetic `evidence_provenance_verified=false`／`synergy=false`；v0.5 bridge manifest／triggered O6 收緊；manifest 現行可驗證。

## Acceptance 判斷

**HOLD。** 現無 P0；但 P1-1（最終 acceptance／LOOP 狀態過度宣稱）與 P1-2（現行 OpenSpec design 的 GoalKey fail-open 條文、tasks 全未勾與 AC-33 同步宣稱矛盾）需修正後重審。修正上述 P1 與可解析 P2 後，本輪所列的實作、測試、manifest、freeze、secret scan 與 delivery-final 證據均支持轉為 ACCEPT（AC-35 再由後驗程序更新為 PASS）。
