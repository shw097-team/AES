# HANDOFF｜AES 工程收斂與鏈路優化研究

**Goal**：`G-AES-CONVERGENCE-LINK-OPT-20261226`  
**Run**：`research/aes-convergence-link-optimization-2026-12-26/`  
**狀態**：研究／RCA／規劃已交付，最終 manifest、remote readback 與 closeout 見本目錄收據。  
**Claim ceiling**：`RESEARCH_AND_PLANNING_ONLY` / `TEST_ENV_ONLY`；無 runtime 修改授權，無 production release claim。

## 接手先讀

1. `research-report.md`（canonical；Root Cause／Evidence／Recommendation／Limitations／Owner Decisions）。
2. `deliverables/OWNER_DECISIONS.md`（D1–D5）。
3. `deliverables/ROADMAP.md`（G0→G5）。
4. `deliverables/ARCHITECTURE_CONTRACT.md` + `UPGRADE_BACKLOG.json` + `EXECUTION_DAG.json`。
5. `evidence/review/reviewer-verdict.json`（fresh-context 獨立審查）與 `evidence/verification/self-check.json`。

## 下一步（需新 Owner grant/CR；本研究不自行施工）

1. 把 errata（`RCA_MATRIX.json.errata`）記入下一 additive AMBP revision 的決策資料。
2. **先 G0**：WP-00C negative validator `--out`/temp；WP-00D CI 跑 `v1/tests tests` 與 release gate 直接驗 current full-scope/FSAR/anchor；WP-00B convergence receipt；WP-00A generated CURRENT（active writer 未清空前不搬 root）。
3. G1 先 shadow：WP-01A evidence graph → WP-01B cache（raw/semantic 分離）→ WP-01E replay → WP-01C shadow only；high-severity false-negative=0 + Owner 明批才啟用。
4. G2–G4 依 `EXECUTION_DAG.json`；任何 protected severity 不得自動降級；不建立新 runtime/scheduler/daemon。
5. 模型鏈先重收實際 wired catalog；A/B 未做前保留 router；VM Muse 先驗可連線與 rollback，不以 MEMORY 當證據。
6. 衛生只准非 tracked/可重生副本；禁止對 66 個 tracked ZIP/history 去重。
7. JIT 三要素（`WP-JH-01 / WP-JF-01 / WP-JS-01`）只納入 G0–G4 增補規劃；不新增 runtime/scheduler，研究交付後即停，不自動展開施工。Owner 未給新 grant 前保持 `PROPOSED_NOT_IMPLEMENTED`。

## 重跑／驗證命令

```powershell
$run = "C:\Projects\Agent_Workspace\AES_Workspace\research\aes-convergence-link-optimization-2026-12-26"
$env:PYTHONDONTWRITEBYTECODE="1"; $env:PYTHONUTF8="1"
python -B -m unittest discover -s "$run\scripts" -p "test_convergence_harness.py" -v
python -B "$run\scripts\verify_deliverables.py"
```

CKRS 工具路徑（由本次安裝快照；重建環境請以 pin 為準）：

```powershell
$f = "C:\Projects\Agent_Workspace\AES_Workspace\codex-local-plugins\fullstack-v112-20261226"
python -B "$f\ckrs\scripts\ckrs.py" report-audit `
  --report "$run\research-report.md" --brief-file "$run\brief.json" `
  --source-root "$run\evidence\report-corpus" --strict-coverage --out "$run\report-audit.json"
python -B "$f\ckrs\scripts\ckrs.py" manifest-build --run-dir "$run" --out "$run\deliverables\MANIFEST.json"
python -B "$f\ckrs\scripts\ckrs.py" manifest-verify --manifest "$run\deliverables\MANIFEST.json" --run-dir "$run"
```

若重跑 `build_report_corpus.py`，它只重寫本研究 run 內的 `evidence/report-corpus/`；若原 workspace 檔案已變，corpus 會反映新快照，需重建 report-audit。

## 重要邊界／反證

- `AES/`、`AES-CKRS/`、`AES-PA-ASES/` 未被本研究修改；被審基準 HEAD 為 `037a561…`。
- 另一並行 session 在觀測期間仍修改 root/E12 目標；任何 archive cutover 需 active-writer lock 與副本 hash 驗證。
- r20 的 554-test/153-test/34-mutant/87-case 數字是封存收據重讀；本研究未重跑 full-scope。
- 41m/6h16/1h、2–3 倍 unit cost、239 檔重複缺原始 ledger，維持 INSUFFICIENT/QUALIFIED。
- 33 篇窗口內外部來源只支持機制與反例，不支持 AES 自身倍率。
- 所有正式升級仍需 Owner authority、fresh full-scope/FSAR（或後續經校準的 additve gate）與 readback；本研究收據不代替它們。

## 分支／遠端

交付分支 `research/aes-convergence-link-optimization-20261226`；remote readback 見 `deliverables/REMOTE_READBACK.json`。非 force、不直接改 main、不覆寫 tag/release。

