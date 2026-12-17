# CKRS_AMBP r7 — live-scope 能力收據條件化正式修補

- 日期：2026-12-17T21:08:06+08:00
- 前版 r6 bundle：`6c85d6d0a84642dcd47069ab55c5246ad5b2f0e99afb56c0d9d7a89e0227c090`
- r7 bundle：`b7ba7ee63be5cf403916fef5940fdad97d9ae0ad788cf928a219ec2cbda21523`；subject：`9df64f4245c3cfb54c3c64e9ecf3bb2938a05248f09677a6666682ae0650175a`

## RCA

- r6 行為集實跑顯示 12 個 live-scope 能力案例（01-P/02-P/07-P/08-P/09-P/15-P/16-P/17-P/18-P/25-P/26-P/29-P）在環境 receipt 未設定時直接 FAIL，與 r6 所述 live-scope receipts 僅能力條件化、不列 C10 基本前置不一致。
- 這造成 C10 基礎 exact-set 被外部 live 服務/主機收據綁死，貌似要求 Owner 手工補件；需修正為條件化分支。

## r7 修訂

- 原位修訂 12 案 expected：有有效 live-scope receipt 時維持嚴格真能力驗證；無 receipt 時本地 contract smoke 仍真跑，回 `EXPLICIT_CAPABILITY_SCOPE_LIMITED`，不宣能力 PASS 或 G05–G08。
- 新增 Assistant inferred turn A6 記錄 RCA；DEC17 記錄裁決；維持 32 REQ／64 scenario／64 case／C01–C10。
- gate 增列 `c10_verification_policy.capability_scope`，明確區分 C10 基本 exact-set 與能力/G05–G08 live-scope 宣稱。
- Owner 唯一最終權威不變；不需要 Owner 手工代簽；Maker 不代寫 reviewer 證據、不自簽、不造假 rollout。
