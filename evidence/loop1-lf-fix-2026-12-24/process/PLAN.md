# PLAN — split LF 雙變體 / anchor

1. 建立隔離 split workspace：官方 AES/CKRS/PA ZIP 解壓（非作者樹、LF），先跑 doctor/loop 重現 FAIL。
2. 檢查 `binding_v1`、`trust_anchors`、`full_scope`、anchor builder 的 tree pin／anchor digest 演算法。
3. 補齊 `binding_v1` pinned raw OR pinned LF-normalized CKRS tree 雙變體；anchor 改以出貨 ZIP bytes + LF 正規化 digest 重算。
4. 新增正反回歸：官方 LF split workspace doctor/loop ok:true；tamper／unknown tree FAIL_CLOSED。
5. 重建 release/evidence，fresh independent FSAR review，push main、更新 tag/Release/readback、local promote、hygiene 與 CLOSEOUT/HANDOFF。
