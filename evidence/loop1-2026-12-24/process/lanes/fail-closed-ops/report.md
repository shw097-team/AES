# AES 全棧 LOOP L3 `fail-closed-ops` 審查報告

## 0. 執行邊界與狀態聲明

- 寫入範圍：僅本檔 `research/aes-fullstack-1.0.0-operational-loop-2026-12-24/lanes/fail-closed-ops/report.md`。
- 原 repo 全程唯讀；未修改 tracked 檔；最後一次 `git -C AES status --porcelain` 為空。
- Python 執行均使用 `PYTHONDONTWRITEBYTECODE=1`、`python -B`，未產生 bytecode。
- **重要**：本 lane 於完成原始碼閱讀與唯讀 baseline 實跑後被中止；原要求的完整隔離破壞性 fixture 矩陣（暫存 copy 上的 grant/lease/effect/zip/secret/child-runtime 動態測試）**尚未執行**。本報告僅納入已實際執行的 baseline raw，以及可由原始碼與既有測試直接確認的靜態發現；動態重現命令均標明「未執行」。
- 實際執行證據等級：
  - `EXEC`：本次實際執行並取得 stdout/exit。
  - `STATIC`：原始碼行號直接確認（必要時輔以現有測試斷言）。
  - `PENDING`：已設計重現但本次未執行。

## 1. 本次實際執行的 baseline 證據

環境：`PYTHONPATH=C:\Projects\Agent_Workspace\AES_Workspace\AES\src`、`PYTHONUTF8=1`、`PYTHONDONTWRITEBYTECODE=1`、工作目錄 `AES/`。

### E-01 `aes loop status`（EXEC）

Command:
```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
$env:PYTHONPATH='C:\Projects\Agent_Workspace\AES_Workspace\AES\src'
Set-Location C:\Projects\Agent_Workspace\AES_Workspace\AES
python -B -m aes loop status
```
Exit: `1`
stdout:
```json
{
  "ok": false,
  "status": "FAIL_CLOSED",
  "kind": "AES_LOOP_AUDIT_RECEIPT",
  "checks": {"dop": true, "rcc": true, "trc": true, "jit": true, "edl": true, "fsoc": false},
  "errors": ["FSOC:ANCHOR:ANCHOR_EVIDENCE_MISMATCH:evidence/v1/delivery/remote-readback.json"],
  "purpose": "PERSONAL_PRIVATE_COMMUNITY",
  "owner_decision_required": []
}
```
stderr: 空（工具回傳無 stderr）。
Observed vs Expected：目前 `loop status` **忠實反映** external trust anchor 失敗並以 exit 1 結束；這是目前 repo 的 blocking baseline 狀態，不是 fail-open。

### E-02 fresh full-scope + live bindings + manifest（EXEC）

Command:
```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
$env:PYTHONPATH='C:\Projects\Agent_Workspace\AES_Workspace\AES\src'
python -B -c "from pathlib import Path; import json; from aes import full_scope, binding_v1, evidence; root=Path(r'C:\Projects\Agent_Workspace\AES_Workspace\AES'); res=full_scope.evaluate_mission_files(root/'AMBP/full_scope/scope.json', root/'AMBP/full_scope/oracle-lock.json', root/'evidence/r14/full-scope/ledger.json', root/'evidence/r14/full-scope/fsar-review.json', root/'evidence/r14/full-scope/binding.json', root=root); print(json.dumps({k:res[k] for k in ('ok','status','errors','remaining_outcomes')}, ensure_ascii=False, indent=2)); b=binding_v1.check_live_bindings(root, root.parent, require_release_zip=True); print('live_bindings', b['ok'], b['status'], b['errors']); m=evidence.verify_manifest(root/'DELIVERY-MANIFEST.json', root); print('manifest', m['ok'], 'errors', m['errors'][:10], 'missing', len(m.get('missing',[])), 'unlisted', len(m.get('unlisted',[])), 'mismatch', len(m.get('hash_mismatch',[])))"
```
Exit: `0`（探針程式本身 exit 0；被測 gate 結果見 stdout）
stdout:
```text
{
  "ok": false,
  "status": "FAIL_CLOSED",
  "errors": ["ANCHOR_EVIDENCE_MISMATCH:evidence/v1/delivery/remote-readback.json"],
  "remaining_outcomes": []
}
live_bindings True PASS []
manifest True errors [] missing 0 unlisted 0 mismatch 0
```
stderr: 空。
Observed vs Expected：fresh `full_scope.evaluate_mission_files` 正確 `FAIL_CLOSED`；live bindings 與 delivery manifest 目前各自 PASS。full-scope 與 loop status 對同一 anchor mismatch 一致 fail-closed。

### E-03 v1 binding / final gate 現況（EXEC）

Command:
```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
$env:PYTHONPATH='C:\Projects\Agent_Workspace\AES_Workspace\AES\src'
python -B -c "from pathlib import Path; from aes import v1_audit; import json, hashlib; root=Path(r'C:\Projects\Agent_Workspace\AES_Workspace\AES').resolve(); b=v1_audit.audit_subject_binding(root); print('current_binding', json.dumps(b, sort_keys=True)); s=json.loads((root/'evidence/v1/audits/summary.json').read_text(encoding='utf-8')); print('summary_binding', json.dumps(s.get('binding'), sort_keys=True)); print('binding_equal', s.get('binding')==b); rv=json.loads((root/'evidence/v1/review/review.json').read_text(encoding='utf-8')); print('review_subject_match', rv.get('subject_digest')==b['subject_digest'], 'plan_match', rv.get('plan_digest')==b['plan_digest'], 'oracle_match', rv.get('oracle_digest')==b['oracle_digest']); print('review_exists_raw', (root/rv['raw_ref']).is_file()); print('review_raw_digest_ok', (root/rv['raw_ref']).is_file() and hashlib.sha256((root/rv['raw_ref']).read_bytes()).hexdigest()==rv.get('raw_digest')); print('gate', json.dumps(v1_audit.final_gate(root), ensure_ascii=False))"
```
Exit: `0`
stdout:
```text
current_binding {"oracle_digest": "45ddf0b75f57eada7da5201ee2daeff3bef3e4e6ba48739cbe23861a7f57ad3f", "plan_digest": "4c43ee634f0f9babfef81de5518892c8ca9f230bc42274365c6e3a7a5c328b96", "subject_digest": "7c9d74d58b478b8398c0253497097ede49529458dd4e260958822a2cc0ecac70"}
summary_binding {"oracle_digest": "45ddf0b75f57eada7da5201ee2daeff3bef3e4e6ba48739cbe23861a7f57ad3f", "plan_digest": "4c43ee634f0f9babfef81de5518892c8ca9f230bc42274365c6e3a7a5c328b96", "subject_digest": "7c9d74d58b478b8398c0253497097ede49529458dd4e260958822a2cc0ecac70"}
binding_equal True
review_subject_match True plan_match True oracle_match True
review_exists_raw True
review_raw_digest_ok True
gate {"schema_version": 1, "kind": "AES_V1_FINAL_GATE", "ok": true, "status": "PASS", "blocking_findings": [], "audits_checked": 13, "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": false, "receipt_digest": "64e0d8951de519d2e5f2a5cc54b7066102bfea18b88f92d1134a8762ca91c15c"}
```
stderr: 空。
Observed vs Expected：v1 summary/review 目前確實綁到 current subject；但 v1 `final_gate` 宣稱 PASS，卻與 `loop status` / fresh full-scope 的 `FAIL_CLOSED` 不一致（見 F-07）。此外 `final_gate` 的 review 驗證有可繞過漏洞（見 F-01/F-02）。

### E-04 外部 anchor 與 stale evidence 檔案檢查（EXEC / 檔案讀取）

Commands:
```powershell
Get-Content -Raw AES\evidence\r14\full-scope\acceptance-result.json
Get-Content -Raw AES\evidence\r14\loop-audit.json
$a=(Get-Content -Raw trust-store\r14-anchor.json | ConvertFrom-Json)
$a.evidence.'evidence/v1/delivery/remote-readback.json'
(Get-FileHash AES\evidence\v1\delivery\remote-readback.json -Algorithm SHA256).Hash.ToLower()
```
Observed:
- `AES/evidence/r14/full-scope/acceptance-result.json`：`ok=true`, `mission_accepted=true`, `status="FULL_SCOPE_ACCEPTED"`, `errors=[]`（既有陳舊收據）。
- `AES/evidence/r14/loop-audit.json`：`ok=true`, `status="STRUCTURAL_PASS_ONLY"`, `errors=[]`（既有陳舊收據）。
- `trust-store/r14-anchor.json` 對 `evidence/v1/delivery/remote-readback.json` 的 pin：`663d1dd51a5a46039b2b90fd3cea5ef213ecdca30c719afdd6a3d2c36946d589`。
- 目前檔案實際 sha256：`6a9e01505367af402f886e1b0d76fc650ffeb0f02493bf415ca72dbb8c4b9a5b`。
Observed vs Expected：fresh evaluation 正確拒絕 stale evidence；但磁碟上既有 `acceptance-result.json` 與 `loop-audit.json` 仍宣稱 PASS/ACCEPTED，屬於 stale evidence 重用風險（見 F-07）。

## 2. Finding 總表

| ID | Severity | 狀態 | 摘要 |
|---|---|---|---|
| F-01 | **P0** | STATIC（既有測試亦固化） | `v1_audit.final_gate` 接受無 `receipt_digest` 的偽造 review，跳過正式 review receipt 驗證 |
| F-02 | **P1** | STATIC | `final_gate` 以 review 自報 `profile` 驗證，非 FSAR（如 RRR）可通過 |
| F-03 | **P1** | STATIC | `doctor`/`paases_bridge` 接受 `scope_state=HOLD`、缺 `discovery`、缺 `content_digest` 的 re-sealed bundle |
| F-04 | **P1** | STATIC | `verify-accept` 未強制/驗證 `test_raw_sha256`；TASK/PHASE `exact_cases` 未綁 oracle；maker context 可自報 |
| F-05 | **P1** | STATIC（既有測試亦固化） | legacy standalone `round finish --outcome ACCEPTED` 可以任意 hex + 字串將 mission 標成 ACCEPTED，無 AcceptanceReceipt/review |
| F-06 | **P1** | STATIC | `child_runtime` 無版本/pin 檢查，且顯式 env root 無效時靜默 fallback；`ckrs/9.9.9` 可被選中 |
| F-07 | **P1** | EXEC | 陳舊 full-scope/loop 收據仍宣稱 PASS/ACCEPTED；v1 final_gate PASS 而 loop/full-scope FAIL_CLOSED |
| A-01 | Advisory | STATIC | secret scan 僅限少數 pattern，跳過 `.zip` 與非 UTF-8，不偵測 credential-like 泛型內容 |
| A-02 | Advisory | STATIC | `loop_audit` 完全未檢查 AMBP bundle/compiler，bundle HOLD/壞損不影響 loop 結果 |
| A-03 | Advisory | STATIC | `audit_destructive_gap` 僅 6 個硬編碼合成 negative，未覆蓋本 lane 要求的 grant/lease/effect/child-runtime/HOLD/zip |
| A-04 | Advisory | STATIC | `delivery_v1.install_plugin` reuse 路徑未 readback 驗證；壞 ZIP 例外未包成 DeliveryError |

**Blocking 總數：7（P0=1、P1=6）；Advisory=4。**
其中 F-07 有本次實際 execution 基線輸出；其餘 6 項由原始碼與既有測試斷言確認，動態 fixture 重現因中斷尚未執行（已列於各發現的最小重現命令）。

---

## 3. P0 發現

### F-01 [P0] `v1_audit.final_gate` 接受未封存（無 `receipt_digest`）的偽造 review，正式 review 驗證可被整體跳過

- **Locators**
  - `AES/src/aes/v1_audit.py:663-691`：`review.json` 只檢查 `verdict=ACCEPT`、`blocking_findings` 空、`reviewer_context_id != maker_context_id`、subject/plan/oracle 相符；**只有 `if review.get("receipt_digest"):` 才呼叫 `stages_v1.verify_review_receipt`**。
  - `AES/src/aes/v1_audit.py:656-662`：`checker-negative-tests.json` 只檢查 `neg.get("ok") is True`，無 digest/binding/執行證明驗證。
  - 既有測試 `AES/v1/tests/test_req_130_negative.py:11-23` 直接以無 `receipt_digest`、無 `authority`、無 `raw_ref` 的合成 review 建立 temp audits，並斷言 `final_gate(...).ok is True`，證明這是可重用的繞過路徑。
- **Observed（靜態確認）**
  - 攻擊者/呼叫端可自行寫入 `review.json`：
    `{"kind":"AES_V1_REVIEW_RECEIPT","verdict":"ACCEPT","blocking_findings":[],"subject_digest":<current>,"plan_digest":<current>,"oracle_digest":<current>,"reviewer_context_id":"a","maker_context_id":"b"}`
  - `final_gate` 不要求 `AXES`、不要求 `raw_ref/raw_digest`、不檢查 `authority.fresh_context/read_only/no_repair/no_terminal`、不檢查 `expires_at`、不檢查 `profile` 為 FSAR；回傳 `ok=true, status=PASS`。
- **Expected（依 REQ-AES-126/130 與 architecture）**
  - final gate 必須要求有效的 `AES_V1_REVIEW_RECEIPT`，驗 `receipt_digest`、FSAR profile、authority flags、raw provenance/digest、expiry、subject/plan/oracle binding；缺少封存欄位必須 `FAIL_CLOSED`，不可把合成 JSON 當 fresh independent review。
- **最小重現命令（PENDING，未執行）**
```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
$env:PYTHONPATH='C:\Projects\Agent_Workspace\AES_Workspace\AES\src'
python -B -c "import json,shutil,tempfile; from pathlib import Path; from aes import v1_audit; ROOT=Path(r'C:\Projects\Agent_Workspace\AES_Workspace\AES'); b=v1_audit.audit_subject_binding(ROOT); td=Path(tempfile.mkdtemp()); audits=td/'audits'; shutil.copytree(ROOT/'evidence/v1/audits',audits); (td/'evidence/v1').mkdir(parents=True); shutil.copy(ROOT/'evidence/v1/checker-negative-tests.json', td/'evidence/v1/checker-negative-tests.json'); rv={'kind':'AES_V1_REVIEW_RECEIPT','verdict':'ACCEPT','blocking_findings':[],'subject_digest':b['subject_digest'],'plan_digest':b['plan_digest'],'oracle_digest':b['oracle_digest'],'reviewer_context_id':'forged-r','maker_context_id':'main'}; rp=td/'review.json'; rp.write_text(json.dumps(rv)); print(v1_audit.final_gate(td,audits_dir=audits,review_path=rp,subject_digest=b['subject_digest'],plan_digest=b['plan_digest'],oracle_digest=b['oracle_digest']))"
```
- **建議修補**：`final_gate` 必須無條件呼叫 `stages_v1.verify_review_receipt`（不得以有無 `receipt_digest` 跳過）；要求 `profile == "FSAR"` 與完整 raw/authority/expiry；`checker-negative-tests.json` 應驗證 receipt_digest 與 current subject binding，並由 final_gate 檢查其 digest 而非只檢查 `ok`。同時移除/改寫 `test_req_130_negative.py` 中以無封存 review 作為 baseline PASS 的測試假設。

## 4. P1 發現

### F-02 [P1] `final_gate` 以 review 自報 profile 驗證，非 FSAR（RRR/ABAR）可通過 final gate

- **Locators**：`AES/src/aes/v1_audit.py:684-689` 呼叫 `stages_v1.verify_review_receipt(review, expected_profile=review.get("profile", "FSAR"), ...)`；`AES/src/aes/stages_v1.py:139-192` 只檢查 profile 存在且與自報 expected 相同，非 ABAR 不檢查 axes（RRR 可任意 axes）。
- **Observed（靜態）**：以 `stages_v1.issue_review_receipt(profile="RRR", ...)` 產生一份有效 `receipt_digest` 的 review（即便完全沒有 FSAR 12 軸/FSAR 要求），`final_gate` 會把 RRR 當 expected_profile 驗證並接受。final gate 未強制 `profile == "FSAR"`。
- **Expected**：v1 final gate 只接受 FSAR profile 的 fresh review receipt；RRR/ABAR 不可冒充 FSAR。
- **最小重現（PENDING）**：在 temp 目錄以 `stages_v1.issue_review_receipt(profile="RRR", reviewer_context_id="r", maker_context_id="m", subject_digest=..., plan_digest=..., oracle_digest=..., revision="r14", axes=[{"axis":"x","status":"PASS"}], raw_ref=<temp raw>)` 產生 receipt，放入 temp audits 後呼叫 `v1_audit.final_gate(...)`，檢查是否 `ok=true`。
- **建議修補**：`expected_profile="FSAR"` 寫死；`verify_review_receipt` 對 FSAR 應驗證必要 axes 集合與 review 狀態（不得只相信 caller 傳入 profile）。

### F-03 [P1] `doctor` / `paases_bridge.verify_bundle` 接受 `scope_state=HOLD`、缺 `discovery.json`、缺 `content_digest`

- **Locators**
  - `AES/src/aes/cli.py:589-600`：`aes doctor` 以 `paases_bridge.verify_bundle(bundle_dir)` 檢查 AMBP bundle，例外才 fail。
  - `AES/src/aes/paases_bridge.py:14-20`：`_REQUIRED_MEMBERS` 只有四 pack + `dag.tsv`，**沒有 `discovery.json`**；`discovery.json` 只列在 `28` 行 `optional`。
  - `AES/src/aes/paases_bridge.py:94-95`：接受 `scope_state in ("OPEN","HOLD")`；`verify_bundle` 回傳 `ok: True`（172 行）而不對 HOLD fail。
  - `AES/src/aes/paases_bridge.py:160-165`：`if "content_digest" in bundle:` 才驗證；缺欄位即接受。
  - 對照 canonical child：`AES-PA-ASES/src/pa_ases/compiler_v1.py:50-70` 有 `require_open` 參數但預設 `False`；`AES/v1/tests/test_req_112_negative.py` 只測 `require_open=True` 與刪檔未重封，未測 doctor/`paases_bridge` 的 re-sealed 缺 discovery/HOLD。
  - 需求：`AES/AMBP/blueprint/02-domain-requirements.md:115`（REQ-AES-112：bundle 六 payload、schema_version=1、`scope_state=OPEN` 才可施工）；negative `AC-AES-189` 要求 scope HOLD 拒收。
- **Observed（靜態）**：將複製品 bundle 的 `bundle.json` 改為 `scope_state="HOLD"` 並重算 `content_digest`/`bundle_digest`，或刪掉 `files` 裡 `discovery.json` 後重算，或移除 `content_digest` 後重算，`aes doctor --root <temp_copy>` 仍會 `ambp_bundle.ok=true`、整體 `ok=true`；`compiler_v1.validate_bundle_v1` 預設也不拒 HOLD。
- **Expected**：doctor/CLI 施工前 gate 必須以 OPEN 為前提（HOLD 必 `SCOPE_HOLD`/fail-closed），六 payload 缺任一（含 discovery）與缺 content_digest 均拒絕。
- **最小重現命令（PENDING，未執行）**
```powershell
# copy AES\AMBP\bundle and AES\core\profiles\aes-joint.json to temp root
# edit bundle.json: scope_state="HOLD" (or remove discovery.json entry / remove content_digest)
# recompute content_digest + bundle_digest with canonical_json
python -B -m aes doctor --root <temp_root>
# 預期 exit!=0 / ambp_bundle.ok=false；靜態閱讀顯示 paases_bridge 會回 ok=true
```
- **建議修補**：doctor 改用 canonical child `compiler_v1.validate_bundle_v1(..., require_open=True)`（或讓 `paases_bridge.verify_bundle` 接受 `require_open` 並在 CLI doctor 預設 true）；補齊六成員 exact profile、要求 `content_digest`、拒絕 `scope_state=HOLD`；新增 re-sealed HOLD/缺 discovery/缺 content_digest 的 doctor 正反測試。

### F-04 [P1] `orchestrator.verify_accept` 不強制 `test_raw_sha256`、TASK/PHASE `exact_cases` 未綁 oracle、maker context 可自報

- **Locators**
  - `AES/src/aes/orchestrator.py:1012-1015`：解析 `test_raw_ref` 後計算 `test_raw_digest`，但僅 `if acc.get("test_raw_sha256") is not None and acc["test_raw_sha256"] != test_raw_digest: raise`；欄位缺省時完全不比對、不綁定。
  - `AES/src/aes/orchestrator.py:1001-1003`：`exact_cases` 僅要求非空且唯一；`1049-1050` 只在 `scope == "MISSION"` 時比對 `full_result.required_cases`；TASK/PHASE 可自報任意 case id。
  - `AES/src/aes/orchestrator.py:1024-1026` 呼叫 `verify_reviewer_receipt(..., maker_context_id=acc.get("maker_context_id"))`；而 `AES/src/aes/orchestrator.py:962` 為 `maker = maker_context_id or receipt.get("maker_context_id")`，acceptance 省略 maker_context_id 時信任 reviewer receipt 自報。
  - 需求/契約：`AES/AMBP/blueprint/03-architecture-contracts.md:111`（AcceptanceReceipt 必須有 raw digest；缺任一 raw digest 不得 ACCEPT）；`REQ-AES-032`。
- **Observed（靜態）**：可由任意存在檔案（甚至 stale raw 或 arbitrary case id）建立 `ACCEPTANCE_RECEIPT` 與自簽 `REVIEWER_RECEIPT`，`verify_accept` 在 TASK scope 可回 `ok=true, accepted=true`；即使替換 `test_raw_ref` 指向的檔案內容，沒有 `test_raw_sha256` 就不會被偵測。若用 `fresh_review_ref` 指向檔案且 nested reviewer receipt 存在，`fresh_review_ref` 也不必解析存在。
- **Expected**：acceptance 必須要求 `test_raw_sha256` 為 64 hex 並實際比對；TASK/PHASE 的 exact_cases 應對應 task/phase 的 frozen case set（至少不可任意字串）；maker context 必由 acceptance 明確提供或由 state 綁定，不可由 reviewer 自報。
- **最小重現（PENDING）**：以既有 `AES/tests/test_vnext_runtime.py:280-307` 的 acceptance fixture 為基礎，移除 `test_raw_sha256`（原本亦未要求）或替換 `test_raw` 內容後呼叫 `orchestrator.verify_accept`；預期應拒 `ACCEPTANCE_EVIDENCE_REQUIRED`，靜態路徑會接受。TASK exact_cases 改為 `["ARBITRARY-CASE"]` 亦然。
- **建議修補**：強制 `require_hex64(acc.get("test_raw_sha256"))` 並比對 `test_raw_digest`；acceptance 納入 raw digest 欄位；TASK/PHASE case set 對 `AMBP/acceptance/cases.tsv` 或 task acceptance_ref 驗證；`maker_context_id` 必填且優先於 reviewer receipt。

### F-05 [P1] legacy standalone `RoundGuard.finish(OUTCOME=ACCEPTED)` 可以任意 hex + 任意字串終結 mission，無 AcceptanceReceipt/review 綁定

- **Locators**
  - `AES/src/aes/round_guard.py:339-413`：`finish` 的 ACCEPTED 分支只在 `integrated`（DB 存在 `acceptance_bindings` 表，`368-370`）時查 binding；standalone legacy DB 走 `393-395`：`new_state = "ACCEPTED"`，只驗 `acceptance_digest` 是 64 hex、`evidence_ref` 非空字串（`349-354`）。
  - CLI 暴露：`AES/src/aes/cli.py:420-428`（`round finish` 接受 `--outcome ACCEPTED --acceptance-digest --evidence-ref`）、`738-749`。
  - 既有測試 `AES/tests/test_round_guard.py:13-14, 88-90, 415-418` 直接使用 `ACCEPTANCE_DIGEST="e"*64` 與 `evidence://test/acceptance-receipt.json` 假字串，斷言 `state == ACCEPTED` 且 `acceptance_bound is True`。
  - 需求：REQ-AES-032「ACCEPTED 必須綁完整 AcceptanceReceipt…缺任一 receipt 或只格式字串不得 ACCEPT」；`REQ-AES-116`/`AES/src/aes/round_guard.py:388-391` 註解亦稱 RoundGuard 不得成為第二個 Mission terminal writer（但只在 integrated DB 成立）。
- **Observed（靜態，且由既有測試直接固化）**：在全新 DB 以 `round init → activation validate --mode M0 --state db → round begin → round finish --outcome ACCEPTED --acceptance-digest <任意64hex> --evidence-ref "anything"`，`integrated` 為 false，回傳 `state=ACCEPTED` 且無需任何 acceptance/review/full-scope；CLI 公共入口仍然可用。
- **Expected**：任何 ACCEPTED（含 legacy CLI 路徑）必須有真實 orchestrator 驗過的 acceptance binding，或 legacy 路徑也必須 fail-closed 拒絕 ACCEPTED；任意 hex/字串不得 terminal。
- **最小重現命令（PENDING，未執行）**
```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'; $env:PYTHONPATH='C:\Projects\Agent_Workspace\AES_Workspace\AES\src'
$s="$env:TEMP\aes-legacy.db"; if(Test-Path $s){Remove-Item $s}
python -B -m aes round init --state $s --mission m --binding b --deadline 9999999999 --goal-key 1111111111111111111111111111111111111111111111111111111111111111
python -B -m aes activation validate --mode M0 --mission-id m --state $s
python -B -m aes round begin --state $s --mission m --binding b
python -B -m aes round finish --state $s --mission m --binding b --round 1 --candidate x --outcome ACCEPTED --acceptance-digest eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee --evidence-ref fabricated
```
- **建議修補**：legacy RoundGuard ACCEPTED 預設 fail-closed（要求 `acceptance_bindings` 必須存在，且要由已驗證 orchestrator binding 對應）；或移除 CLI/legacy ACCEPTED terminal 能力；更新 test_round_guard 的舊預期，改為要求 rejected。

### F-06 [P1] `child_runtime` 無版本/pin 檢查，且顯式 env root 無效時靜默 fallback；任意版本目錄可被選中

- **Locators**
  - `AES/src/aes/child_runtime.py:41-61`：`_normalize_ckrs` 直接列舉 `base / "ckrs"` 下所有版本目錄，依名稱反向排序取第一個含 `scripts/ckrs_runtime/__init__.py` 者；無版本 `0.7.0` 或 tree sha 檢查。
  - `AES/src/aes/child_runtime.py:64-92`：`resolve_ckrs_root` 遇到 `AES_CKRS_ROOT`/`CKRS_PLUGIN_ROOT`/`CKRS_HOME` 無效（`_normalize_ckrs` 回 None）時不報錯，靜默繼續下一個 env 與 ancestors/home cache 搜尋。
  - `AES/src/aes/child_runtime.py:95-119`：PA root 同樣只找 `pa_ases/__init__.py`，顯式 env 無效時靜默 fallback；`122-142` 的 `_load` 只在完全找不到 import 時才 `CHILD_RUNTIME_MISSING`，找到錯誤版本/偽 root 後直接 `importlib.import_module`。
  - 對照需求：REQ-AES-107（live binding 必須檢查具體版本/tree，不得 label/metadata/舊版冒充）；D2/D3 禁止靜默降級到舊 child。
- **Observed（靜態）**：若呼叫端設定 `AES_CKRS_ROOT=<temp>` 且 `<temp>/ckrs/9.9.9/scripts/ckrs_runtime/__init__.py` 存在，`resolve_ckrs_root()` 會回傳 9.9.9；在子進程中以該 env import `aes.knowledge_v1` 會載入 9.9.9 的 `knowledge_v1`（不是 workspace 0.7.0）。若 `AES_CKRS_ROOT` 指向空目錄或損壞 root，解析器不 fail-closed 而會 fallback 到 workspace sibling 或 `~/.codex/plugins/cache`。`AES_PA_ASES_ROOT` 同理。
- **Expected**：顯式指定的 owner runtime root 無效或版本/tree 不符時必須立即 `CHILD_RUNTIME_*` fail-closed；版本解析必須固定 0.7.0 / 0.5.0 / 0.4.0 並比對 `binding_v1` tree digest，不可選最高字典序目錄或靜默 fallback。
- **最小重現（PENDING，未執行）**：建立 temp `<base>/ckrs/9.9.9/scripts/ckrs_runtime/{__init__.py,knowledge_v1.py}`（knowledge_v1.py 放 marker 常數）；以 `AES_CKRS_ROOT=<base>` 執行 `python -B -c "from aes import child_runtime; print(child_runtime.resolve_ckrs_root()); import aes.knowledge_v1 as k; print(k.MARKER)"`；預期 `CHILD_RUNTIME_*` 拒絕，靜態會回傳 9.9.9 並印出 marker。
- **建議修補**：`resolve_ckrs_root`/`resolve_pa_root` 對顯式 env root 無效時直接 raise `ChildRuntimeError`；版本目錄只接受鎖定版本且驗 `ckrs_tree_digest`/plugin manifest/tree；移除或嚴格限制 home cache fallback（或只作 metadata 觀測，不當 runtime）。

### F-07 [P1] 陳舊 evidence 仍宣稱 ACCEPTED/PASS；v1 final_gate PASS 與 loop/full-scope FAIL_CLOSED 不一致

- **Locators / 證據**
  - `AES/evidence/r14/full-scope/acceptance-result.json`：`ok=true, mission_accepted=true, status=FULL_SCOPE_ACCEPTED, errors=[]`。
  - `AES/evidence/r14/loop-audit.json`：`ok=true, status=STRUCTURAL_PASS_ONLY, errors=[]`。
  - `trust-store/r14-anchor.json` 對 `evidence/v1/delivery/remote-readback.json` pin `663d1d...`，實際 sha256 `6a9e01...`。
  - `AES/src/aes/full_scope.py:1259-1347`、`AES/src/aes/trust_anchors.py:154-172`：anchor evidence 不符即 fail。
  - `AES/src/aes/loop_audit.py:224-278`：FSOC check 把 anchor error 加入 errors。
  - `AES/src/aes/v1_audit.py:615-703`：`final_gate` 完全不檢查外部 anchor、full-scope/loop status；因此 v1 `final_gate` 回 `ok=true PASS`。
- **Command / Output**：見 §1 E-01、E-02、E-03、E-04（皆已執行）。
- **Observed vs Expected**
  - 好的部分：fresh `loop status`（exit 1）與 fresh `full_scope.evaluate_mission_files`（ok=false）忠實反映目前 anchor evidence mismatch，沒有 fail-open。
  - 問題：磁碟上的 `acceptance-result.json` 與 `loop-audit.json` 仍是 stale PASS（stale evidence 重用會讓只看收據者誤判完成）；v1 final_gate 在同樣 root 仍宣稱 PASS，與 loop/full-scope 失敗不一致，且無 cross-gate 檢查。
- **建議修補**：重建整個 evidence chain（remote-readback、anchor、full-scope、loop audit、v1 audits/final gate）使同一 subject/digest；v1 final_gate 應至少檢驗 anchor/loop/full-scope 相關 receipt 或拒絕在 loop/full-scope 失敗時宣稱 final PASS；移除任何 stale 收據作為目前狀態依據。

## 5. Advisory

### A-01 [Advisory] secret scan 只覆蓋少數 pattern，跳過 `.zip`/非 UTF-8，不偵測 credential-like 泛型內容

- **Locators**：`AES/src/aes/security_v1.py:13-18`（僅 github_token/openai_key/aws_access_key/private_key 四 pattern）、`34-59`（`scan_files` 跳過 `.zip,.png,.jpg,.pyc`，`read_text(..., errors="ignore")` 靜默略過不可讀內容）；`AES/scripts/secret_scan.py:17-22`（有 bearer_header 但無 generic password/token/JWT）、`54-61`（`read_text(encoding="utf-8")` 遇 `UnicodeDecodeError/OSError` 直接 continue，不掃 release ZIP 內容）。
- **影響**：`ghp_`/`sk-`/`AKIA`/PEM 可被抓到，但 `password = "..."`、`Authorization: Bearer ...`（在 security_v1 中無）、JWT、一般高熵 API key、或包在 release ZIP 內的憑證不會被偵測；`v1/tests/test_req_127_negative.py` 只測 `ghp_`、argv、host allowlist 與 readback guard，不覆蓋上述。
- **建議**：釋出前 secret scan 應同時掃 ZIP 內文（解壓掃描或先掃 staging 全檔）、對 binary/不可讀檔 fail-closed 或明列 skipped inventory、加入 credential-like patterns 與 high-entropy detections；新增 negative tests（zip 內 token、generic password、Bearer）。

### A-02 [Advisory] `loop_audit` 完全不檢查 AMBP bundle/compiler，bundle HOLD/壞損不影響 loop status

- **Locators**：`AES/src/aes/loop_audit.py:62-281` 僅有 dop/rcc/trc/jit/edl/fsoc；全程未 import/call `paases_bridge.verify_bundle` 或 `compiler_v1.validate_bundle_v1`；`fsoc` 讀 `AMBP/full_scope/scope.json`、`oracle-lock.json`，不讀 `AMBP/bundle`。
- **影響**：即使 AMBP bundle digest 壞、缺 PACK/dag/discovery 或 `scope_state=HOLD`，`loop status` 也不會新增 bundle error；若其他 checks 通過，loop 可回 `STRUCTURAL_PASS_ONLY`。目前 baseline 只因為 anchor error 才是 FAIL_CLOSED。
- **建議**：在 `loop_audit` 新增 bundle check（呼叫 canonical compiler_v1 with require_open=True），並 negative test HOLD/缺成員/digest tamper。

### A-03 [Advisory] `v1_audit.audit_destructive_gap` 僅 6 個合成 negative，與 REQ-AES-130 破壞性範圍有落差

- **Locators**：`AES/src/aes/v1_audit.py:85-136` 只測 bundle extra member、member tamper、A1 trailing prose、self-review、MVP substitute、secret token 六類；未涵蓋 scope HOLD、缺 discovery re-sealed、grant/lease 越界/過期、UNKNOWN/NOT_APPLIED effect、child runtime 缺失/版本錯、ZIP traversal/缺 manifest、secret credential-like、stale review/acceptance。
- **影響**：destructive-gap audit 回 PASS 僅代表這 6 個合成例子被拒，不代表本 lane 要求的破壞性面已覆蓋（容易形成「結構 PASS 被當語義 PASS」）。
- **建議**：把本 lane 的隔離 fixture 案例正式接入 `audit_destructive_gap` 或另增 destructive suite，至少覆蓋 F-01~F-06 的 negative。

### A-04 [Advisory] `delivery_v1.install_plugin` reuse 與壞 ZIP 例外處理

- **Locators**：`AES-PA-ASES/src/pa_ases/delivery_v1.py:135-147`（若 installed 存在且 prev receipt archive_sha256/version 符合即直接 `ok:true, reused:true`，未重驗 installed 檔案完整性；需靠後續 `verify_install` 才發現 tamper）；`100-112`（`_extract_archive` 對壞 ZIP 直接拋 `zipfile.BadZipFile`，非 `DeliveryError`，CLI/上層若未捕捉會變成 generic exception）。
- **建議**：reuse 前跑 readback/verify_install；把 ZipFile 錯誤包成 `DeliveryError("ARCHIVE_INVALID", ...)`；為壞 zip、缺 plugin.json、path traversal、version mismatch、SHA256SUMS mismatch 補正式 negative tests（本 lane 未及執行）。

## 6. 原任務測試類別覆蓋狀態（截至中斷）

| 要求類別 | 狀態 | 證據/備註 |
|---|---|---|
| 損壞 bundle/digest、缺 PACK/dag/discovery、scope_state=HOLD | STATIC 發現 F-03；PENDING 動態 | 既有 `test_req_112_negative` 只測部分；doctor/bridge 路徑 fail-open 已定位 |
| 無效/越界/過期 grant/lease、未授權 writer | STATIC 審閱（未執行） | `orchestrator.py:556-667` 對 wrong task/lane/scope/expiry/mission/activation 有 DENY reason；`verify_grant` exit 2 路徑存在；未有本次 raw |
| stale plan/review/acceptance | F-04/F-07；plan CAS 靜態審閱（未執行） | `plan_registry.py:321-467` CAS/撤銷/lease release/reviewer stale/acceptance stale SQL 存在；`verify_accept` raw digest 缺口見 F-04 |
| UNKNOWN effect 不重試、NOT_APPLIED 恰一次重試 | STATIC 審閱（未執行） | `effects_v2.py:120-134` 有 `UNKNOWN_BLOCKS_RECONCILE` 與 `RETRY_EXHAUSTED`（count>=2）；`effects_v2.py:191-229` reconcile；`round_guard.py:440-467` legacy 亦同；未有本次動態 raw |
| 缺 child runtime、錯誤 child root、版本/binding mismatch | F-06 STATIC；PENDING 動態 | `child_runtime.py` 靜默 fallback/無版本檢查；`binding_v1` live check 本次 EXEC PASS；doctor ckrs live binding 未跑 |
| 壞 ZIP/path traversal/缺 manifest、secret scan/credential-like | A-01/A-04 STATIC；PENDING 動態 | `delivery_v1.py:34-43` 有 `..`/絕對路徑拒；`install_plugin` manifest 檢查；secret gaps 見 A-01 |
| 缺 archive 不破壞原檔（只複製品） | 未執行 | 未對任何原檔操作；報告僅唯讀檢查 |
| fail-open/靜默 fallback/結構 PASS 當語義 PASS/verify-accept 旁路 | F-01~F-06 STATIC；F-07 EXEC | 主要 blocking 在此 |
| loop status/full-scope/v1 audit 是否忠實反映失敗 | EXEC 基線 | loop/full-scope 忠實 FAIL_CLOSED；v1 final_gate PASS 與 stale 檔案不一致見 F-07 |

## 7. 結論與 Blocking

- **Blocking：7 項** — P0=1（F-01）、P1=6（F-02、F-03、F-04、F-05、F-06、F-07）。
- **Advisory：4 項** — A-01~A-04。
- 已實跑（EXEC）的 baseline 顯示：`aes loop status` 與 fresh full-scope 均因 external anchor evidence mismatch 正確 `FAIL_CLOSED`（exit 1 / ok=false）；但磁碟陳舊 `acceptance-result.json`、`loop-audit.json` 仍宣稱 PASS/ACCEPTED，且 v1 `final_gate` 仍回 PASS。這必須在 Main 重建整條 evidence chain 後才可宣告結案。
- 因本次 turn 被要求立即停止探測，F-01~F-06 的隔離動態重現未執行；但原始碼路徑、既有測試斷言與需求條文已足以確認 fail-open 行為，最小重現命令已列於各節。Main 修補時應按 F-01~F-07 逐一 RED→GREEN 並把 A-01~A-03 納入 negative suite。
