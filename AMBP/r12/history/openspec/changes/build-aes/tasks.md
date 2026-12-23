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

## r10 全棧落地（2026.12.21-r10）

- [x] T70／PASS_TESTED（REQ-061）：OpenSpec 2.4.1/mise 2026.12.14/REA 7.2.0/Node 24.24.0/zizmor 1.33.1 實際安裝＋版本探針
- [x] T71／PASS_TESTED（REQ-062）：qualify_toolchain_r10.py 執行 8 工具真實命令並產生 ACTIVE TRC receipts
- [x] T72／PASS_TESTED（REQ-063）：D1 closure strict plan_revision/contract_digest/mission identity 修補
- [x] T73／PASS_TESTED（REQ-064）：D2 tools project canonical sources.json DAG 與逗號/分號解析修補
- [x] T74／PASS_TESTED（REQ-067）：真實缺陷 D1/D2 red→修補→同 oracle 綠 EDL Tier B 報告
- [x] T75／PASS_TESTED（REQ-065）：loop audit|status 整合 RCC/TRC/JIT/EDL/DOP fail-closed
- [x] T76／PASS_TESTED（REQ-066）：14 能力 JIT routing decisions 全量具名並由 loop audit 驗證
- [x] T77／PASS_TESTED（REQ-068）：DOP purpose/nonblocking 強制、owner_decision_required=[]、optional 非阻斷
- [x] T78／DOC_CONTRACT_TESTED（REQ-069）：r10 具名工具矩陣、無候選/缺口詞樣、防降級
- [x] T79／PASS_TESTED（REQ-070）：AMBP r10 sources/四 Blueprint/OpenSpec/CR-027/auth r12/bundle 重編
- [x] T80／PASS_TESTED（REQ-070）：版本 0.9.0/r10 profile/lock/plugin-dist/release zip 同步
- [x] T81／PASS_TESTED（REQ-071）：r10 evidence（toolchain/EDL/loop audit/pytest/secret scan/install probe/release receipt/self-check）
- [x] T82／PASS_TESTED（REQ-071）：AES full pytest＋PA/CKRS 回歸＋CI 同 SHA success
- [x] T83／PASS_TESTED（REQ-072）：commit/push/tag v0.9.0/Release/readback；歷史 r9/舊 tags bytes 保留

## AMBP r11 / AES 0.10.0

- [x] T84 — PASS_TESTED（REQ-077）：8 工具真實 probe＋下游 consumer receipts；qualification 與 consumption 分離
- [x] T85 — PASS_TESTED（REQ-073,REQ-074）：generic FSOC/lineage/Oracle Lock/scope preservation
- [x] T86 — PASS_TESTED（REQ-076,REQ-077）：verified execution ledger + FSAR review + 真消費
- [x] T87 — PASS_TESTED（REQ-075）：TASK/PHASE/MISSION 分離、CAS、idempotent full-scope terminal gate
- [x] T88 — PASS_TESTED（REQ-077）：derived trigger + strict JIT 檔案/kind/digest/consumer 驗證
- [x] T89 — PASS_TESTED（REQ-078）：SBB decision records、fit-gap、consumer task、rollback
- [x] T90 — PASS_TESTED（REQ-078,REQ-087）：Compiler PACK03 消費 SBB decision_id/output_digest；單核雙入口
- [x] T91 — PASS_TESTED（REQ-080）：structural projection 隔離、generic IDs、can_accept_mission=false
- [x] T92 — PASS_TESTED（REQ-079）：remaining outcomes、next ready tasks、phase open、bounded counters
- [x] T93 — PASS_TESTED（REQ-081）：D3/D4 red→修補→same oracle 機械比對 report；動態版本
- [x] T94 — PASS_TESTED（REQ-082）：DF-01..20 + FS/SBB 負向/正向實際測試
- [x] T95 — PASS_TESTED（REQ-083,REQ-084）：FSAR role + distinct-context 全量 review
- [x] T96 — PASS_TESTED（REQ-085）：lineage、CR-028、auth-r13、current truth
- [x] T97 — DOC_CONTRACT_TESTED（REQ-086）：具名工具/技術/工作流覆蓋矩陣、防降級
- [x] T98 — PASS_TESTED（REQ-087）：AMBP r11 92 REQ/105 task/153 AC、四 Blueprint/OpenSpec/bundle
- [x] T99 — PASS_TESTED（REQ-087）：GOAL/MASTER/README/profile/plugin bindings 同步
- [x] T100 — PASS_TESTED（REQ-088）：0.10.0/r11 版本、plugin runtime/scripts、release ZIP
- [x] T101 — PASS_TESTED（REQ-088）：manifest verify、isolated install tree match、LKG rollback
- [x] T102 — PASS_TESTED（REQ-089）：full-scope runner/FSAR acceptance、loop audit STRUCTURAL_PASS_ONLY
- [x] T103 — PASS_TESTED（REQ-089）：AES/PA/CKRS pytest 全綠、secret scan 0
- [x] T104 — PASS_TESTED（REQ-090）：commit/push/tag v0.10.0/Release/readback；歷史 tags 保留
- [x] T105 — PASS_TESTED（REQ-091,REQ-092）：self-check/漂移/覆蓋/非阻斷/交接完整


## AMBP r12 / AES 0.11.0

- [x] T106 — PASS_TESTED（REQ-093,REQ-094,REQ-095）：FSOC v2 full universe/authority/parent/CR/Oracle mapping/metric
- [x] T107 — PASS_TESTED（REQ-096）：full_scope_evidence registration + runner sha + unregistered reject
- [x] T108 — PASS_TESTED（REQ-097）：RoundGuard binding guard / no second Mission terminal
- [x] T109 — PASS_TESTED（REQ-098）：revise_plan revoke tickets/grants, release leases, invalidate results
- [x] T110 — PASS_TESTED（REQ-099）：SBB digest/fit-gap/why-reject/consumer proof
- [x] T111 — PASS_TESTED（REQ-100）：strict derived trigger_basis + artifact digest/kind integrity
- [x] T112 — PASS_TESTED（REQ-101）：TRC probe/consumer strict fields + registry errors fail closed
- [x] T113 — PASS_TESTED（REQ-102）：D5/D6 paired manifests, computed same_oracle, dynamic regression count
- [x] T114 — PASS_TESTED（REQ-103）：docs/version/AGENTS drift sync + forbidden token scan
- [x] T115 — PASS_TESTED（REQ-104）：AMBP r12 106/119/177 + auth r14/CR029 + bundle compile
- [x] T116 — PASS_TESTED（REQ-106）：version 0.11.0/r12 profile/lock/plugin-dist/zip
- [x] T117 — PASS_TESTED（REQ-105,REQ-106）：full pytest + r12 evidence + loop audit + secret/install/manifest
- [x] T118 — LOCAL_MECHANISM_TESTED（REQ-105）：full-scope runner/ledger/trusted registration/Mission Gate E2E 機制本地測試；交付 FSAR ACCEPT/finalization 由 FSAR 後 gate 寫入並以 AMBP/r12/FULL-SCOPE-ACCEPTANCE.json 為準
- [x] T119 — PENDING_REMOTE_DELIVERY（REQ-106）：commit/push/tag v0.11.0/Release/readback/CI 於交付階段執行，以 evidence/r12/remote-readback.json 為準
