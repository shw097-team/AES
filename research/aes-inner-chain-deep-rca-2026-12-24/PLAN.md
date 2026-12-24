# PLAN — AES 全棧內鏈版本實質內容深度 RCA

## 原則

- Main 唯一 canonical writer；子代理只在各自 `lanes/*/` 寫入，其餘唯讀。
- JIT + HARNESS + LOOP + 動態 DAG；先固定 current snapshot，再四路並行，T06 依反證動態新增缺口節點。
- 區分 **S0 初始交付 snapshot**、**S1 事後 ownership 修補 release** 與 **post-cutoff candidate evidence**。
- 不以版本號、tag 名稱或單一測試綠燈代替實質內容；需 commit diff、module/LOC、test/release receipt、實際 runtime wiring。

## 動態 DAG

| Task | 依賴 | Lane | 目標 |
|---|---|---|---|
| T01 | — | Main | Mount/toolchain baseline、S0/S1 snapshot、files |
| T02 | T01 | ckrs-versions | CKRS 各歷史版本（尤其 0.5.0→0.5.1→0.5.2→0.6.0→0.7.0）實質 diff／tests／release／ownership |
| T03 | T01 | compiler-fde-versions | Compiler/FDE 各 tag 版本實質 diff／tests／release／ownership |
| T04 | T01 | aes-ownership | AES 主體 S0 absorption → S1 facade/delegation；重複實作 vs adapter、殘留缺口 |
| T05 | T01 | sessions-intent | 歷史意圖＋前輪 corpus＋01:33Z 後新 sessions／v1 release decision 與 7 維度 coverage |
| T06 | T02..T05 | Main | 交叉比對、版本實質程度判級、RCA 根因、方案 |
| T07 | T06 | reviewer | fresh adversarial review |
| T08 | T07 | Main | JSON/secret/manifest、GitHub push、remote readback |

## 動態缺口節點

- G1：若 child tag/commit 內含真實新 runtime code，需量化並反駁「全部只有版號」。
- G2：若 S1 修補已把能力移入 child，需區分原缺陷已修 vs 歷史軌跡仍存在。
- G3：若 plugin-dist ZIP 不含 runtime 或 host cache 與 repo tag 不一致，需列為殘留 packaging/mount 缺口。
- G4：若 tests/receipts 是 post-hoc 或只引用舊版本，須標 `UNVERIFIED`。
- G5：若歷史意圖只 require 功能而非要求 child SemVer，不可把同號當必要條件。

## 完成條件

- 每個關鍵版本均有 commit/tag/diff/LOC/module/test/release 證據；S0/S1 清楚分離。
- 回答「多少是實質升級 vs 版號 only vs AES 吸收」並給證據比例。
- 根因與修補方案具體；fresh review ACCEPT 或 blocking 已修。
- push 後 remote readback 與本地 manifest/report hash 一致。
