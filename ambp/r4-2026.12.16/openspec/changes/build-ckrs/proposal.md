# Proposal

## Why

`CKRS_AMBP_藍圖_2026.12.14-r1`（SHA-256
`9e845cc8e2dfb26e2dc58116527241a4a5ec0edae136791936435a477c38eb94`）已完成產品定位、
領域、架構、32 條候選行為需求、C01–C10 施工 DAG 與 64 個正負驗收案例的設計候選。
本 change 把該設計候選物化為唯一 OpenSpec 行為／任務 SSOT，讓後續施工只依據此處，
不再平行修改藍圖正文。依本次 Owner 委派，本 Mission 只編制規格、任務、驗收與
PA-ASES Bundle，**不施工 C01–C10、不啟動 CKRS 產品**。

## What Changes

- 建立 `openspec/changes/build-ckrs/` 的 proposal、design、tasks 與六個 capability delta spec。
- 以 32 條 `REQ-CKRS-*` 作為唯一行為分母；每條保留正向與負向 scenario。
- 以 C01–C10 作為後續產品施工 DAG；本 Mission 只投影，不勾選、不執行。
- 以 64 個 `CKRS-xx-P/N` 作為凍結驗收 exact set，供 PA-ASES `sources.json` 與 Bundle 消費。
- 建立來源清冊、決策追溯、CR 登錄、四 PACK 投影、candidate Bundle 與公開交付。

### r2 修補差量（2026-12-14）

- 施工閘門拆為「施工就緒／切片就緒／產品驗收與發布」三層，移除 C01 開工循環。
- 新 Bundle `2026.12.14-ckrs-2`：`target_ref` 綁冷凍主體 SHA-256，`base_ref` 指 r1 bundle。
- C01–C10 寫域縮到互斥子目錄；非祖先任務不得重疊。
- 12 條弱覆蓋 scenario 補上 U1/U2/ledger/budget/loader 的可驗條件（仍 32 REQ／64 case）。
- 新增 `sources/tooling.candidates.tsv`、`sources/pins.json`、`sources/source-registry.tsv`、
  `sources/source-to-requirements.tsv`；traceability 加來源欄。
- `support/verify_ambp.py` 加語義對帳與負測；新增 `support/subject_manifest.py`、
  `support/construction_entry.py`。
- Owner 本輪預授權以 delegated approval + snapshot 落成正式匯入；產品 C01–C10 仍未執行。

## Capabilities

### New Capabilities

- `ckrs/product-foundation`: CKRS 產品獨立性、原生宿主復用、官方私人封裝與工程可施工契約。
- `ckrs/knowledge-sources`: 授權來源發現、Session／本地／專案／既有 KB 檢索、文件理解與受控公開網路。
- `ckrs/research-workflow`: 自然語言研究規劃、多代理、RLM、長程背景、專業研究與品質成本比較。
- `ckrs/evidence-verification`: 來源紀錄、證據核證、反證、持久研究知識與持續改善提案。
- `ckrs/engineering-research`: 工程全生命週期研究、Research→RCA 與 Dogfood 分離。
- `ckrs/delivery-governance`: 資源費用控制、共存隔離、回復同件交付、候選與正式權威邊界。

### Modified Capabilities

## Impact

- 新增 CKRS 專案規格與施工任務；不改 PA-ASES、FAR 歷史原件或其他 Repo。
- 不新增 Runtime、scheduler、router 或第二套 RAG/compiler。
- Bookmark: `openspec validate build-ckrs --strict` 為本 Mission 的規格閘門。

### r3 JIT 微重構修補差量（2026-12-16）

- 背景：V3 best-effort 實測 B2（CKRS v0.2.2）32/32、B1（v0.2.1）32/32、B0 原生 31/32，但 CKRS 兩臂時間與篇幅約為原生 2 倍；V2 預算受限時原生 48/48 高於 CKRS（46.25–46.75）。
- 差量：對 REQ-CKRS-03、09、10、12、13、14、24、27、29 原位修訂為「治理 JIT」分層（L0 硬不變量常駐／L1 風險分診／L2 事件觸發深驗／L3 自適應預算與熔斷）；需求 32、scenario 64、case 64、DAG C01–C10 不變。
- 同步更新 packs、sources、bundle（`2026.12.16-ckrs-3`）、approvals、snapshots、formal root（`ckrs-ambp-2026.12.16-r3`）、gate、VERSION、MANIFEST。
- 詳見 `research/jit-governance-refactor.md`。
