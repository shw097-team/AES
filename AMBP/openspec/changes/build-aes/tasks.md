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
