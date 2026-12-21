# Tasks — build-aes v0.7.0（AMBP 2026.12.21-r8）

## 歷史里程碑

- [x] T01–T26：v0.1–v0.3 baseline、CLI、RoundGuard、activation、CKRS bridge、freeze 與交付。
- [x] T27–T38：v0.4–v0.5 AMBP、R2 契約、P0–P7 runtime 與版本化 release。
- [x] T39：AMBP r7 主用＋可執行施工定案（歷史）。
- [x] r7 sources／bundle／evidence 保留於 git 歷史。

## r8 R2-P8 全量修補（2026.12.21-r8）

- [x] T40／REQ-045：CKRS 兩紅修復、strict_guard 接入 exporter、request/brief/scope/plan/task binding、tree pin 對帳。
- [x] T41／REQ-038：同 DB goal binding adoption、binding_json NULL、activation 單一權威。
- [x] T42／REQ-037：Adaptive Routing need/risk→M0–M4；無 host receipt 不升 M3。
- [x] T43／REQ-039/040：OIRP＋AIKD executable runtime、負測與 CLI。
- [x] T44／REQ-041：CEE DESCRIPTIVE_ONLY、退役 claim 拒、evidence-verify 加嚴。
- [x] T45／REQ-042/043：SBB 狀態機＋RCA Specialist runtime、agent config、CKRS C08 接入。
- [x] T46／REQ-044：strict gate/Assure/Deliver/evidence 加嚴、trusted root/DB/ACL/fencing。
- [x] T47／REQ-046：host raw export、真實本機 probe、local lanes receipts、hash-pinned CI candidate。
- [x] T48／REQ-046：T-G28 七類 dogfood、fresh reviewer、recompile、manifest/secret scan。
- [x] T49／REQ-037/047：AMBP r8、plugin-dist runtime 同步、lock/profile/bundle。
- [x] T50／REQ-046/047：版本化 promotion、install/readback、工具鏈掛載。
- [x] T51／REQ-048：全量回歸、fresh review、manifest/secret scan、push readback。
- [x] sources r8：21 turns／48 REQ／51 DAG／77 AC；P8 runtime AC 全數 PASS_TESTED。

## Verification

- [x] `python -B -m pytest -o addopts='' -q -p no:cacheprovider`（AES、PA、CKRS）
- [x] `python -B scripts/dogfood_p8.py --out evidence/r8/dogfood`
- [x] `python -B scripts/secret_scan.py`
- [x] `python -B -m aes doctor --ckrs-root ../AES-CKRS/plugin-dist/ckrs`
- [x] bundle recompile + `verify_bundle`
- [x] versioned build + install/readback
- [x] `git push` + remote readback

## r9 FSC 全棧閉環（2026.12.21-r9）

- [x] T52／PASS_TESTED（REQ-049）：DOP purpose/nonblocking profile＋governance_route 正負測
- [x] T53／PASS_TESTED（REQ-049）：advisory 非阻斷、安全仍阻、REPAIR_INTERNAL/DEGRADE_SCOPED_LIMITED
- [x] T54／PASS_TESTED（REQ-050）：RCC universe/lineage exact-set；孤兒/cycle/降級拒
- [x] T55／PASS_TESTED（REQ-051）：closure CLI project/verify/summary 正負測
- [x] T56／PASS_TESTED（REQ-052）：TRC obligation 15 欄位/deadline/狀態分離；SBB 零副作用
- [x] T57／PASS_TESTED（REQ-053）：tools project/verify CLI；UNRESOLVED pin/orphan/unqualified 拒
- [x] T58／PASS_TESTED（REQ-054）：14 能力路由四狀態；triggered 未調用/orphan/未考慮拒
- [x] T59／PASS_TESTED（REQ-055）：EDL Tier B 真缺陷 same-task red→green；動態 metadata；REJECTED 負測
- [x] T60／PASS_TESTED（REQ-056）：CI pinned sibling/hash-locked/root harness；native missing 負測；ruleset 不變
- [x] T61／PASS_TESTED（REQ-057）：closure_preflight positive STRUCTURAL_PASS_ONLY；4 負測 FAIL_CLOSED exit1
- [x] T62／PASS_TESTED（REQ-058）：Owner summary；缺值 NOT_MEASURED、不填零
- [x] T63／DOC_CONTRACT_TESTED（REQ-059）：具名工具/選型/工作流矩陣；防降級/退役 claim 檢查
- [x] T64／PASS_TESTED（REQ-060）：AMBP r9 四 PACK/bundle/OpenSpec/CR-AES-026/AC-78..97；版本 0.8.0；PLANNED=0
- [x] T65／PASS_TESTED（REQ-060）：plugin-dist runtime/profile/lock/bundle 同步；verify_bundle digest 一致
- [x] T66／PASS_TESTED（REQ-060）：release ZIP v0.8.0、manifest/secret scan/install readback
- [x] T67／PASS_TESTED（REQ-060）：AES/PA/CKRS 全量回歸＋Tier A dogfood＋EDL＋closure preflight raw
- [x] T68／PASS_TESTED（REQ-060）：r9 自檢（破壞性缺漏/來源反向/整合回歸/飄移/覆蓋/防降級/可行/治理）
- [x] T69／PASS_TESTED（REQ-060）：commit/push/tag v0.8.0/remote readback；歷史 bytes 不改寫
- [x] sources r9：27 turns／60 REQ／69 DAG／97 AC；AC-78..97 PASS_TESTED（AC-93 DOC_CONTRACT_TESTED）。
