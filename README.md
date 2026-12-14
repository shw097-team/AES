# CKRS — Composable Knowledge & Research Stack

## Product plugin

The C01 product foundation is a single private Codex plugin at
`plugin-dist/ckrs/`, registered by `.agents/plugins/marketplace.json`
(`ckrs@ckrs-local`, version `0.1.0`). It contains the three own Skills
`research`, `knowledge-search` and `technical-investigation`, plus the Python
entry `plugin-dist/ckrs/scripts/ckrs.py`.

The plugin runs independently of PA-ASES and uses Native Codex as its only host.
Install with the official CLI:

```powershell
codex plugin marketplace add <CKRS-repository-root>
codex plugin add ckrs@ckrs-local
codex plugin list --marketplace ckrs-local --json
```

Try the local C01 entry:

```powershell
python plugin-dist/ckrs/scripts/ckrs.py version
python plugin-dist/ckrs/scripts/ckrs.py brief --question "請研究這個問題" --scope-json "{\"scope_id\":\"local\",\"allowed_sources\":[{\"family\":\"knowledge\",\"root_id\":\"explicit\"}]}"
```

C01 output is explicitly `C01_BOOTSTRAP_NOT_FULL` / `LIMITED`; full capabilities
are added slice by slice under their OpenSpec write scopes. Dependency roles,
versions, licenses, wiring and fallbacks are in `config/ckrs/dependencies.json`.

---

# CKRS AMBP — 2026.12.14-r2

**施工藍圖｜CKRS-AMBP｜2026.12.14-r2｜Mission CKRS-AMBP-REPAIR**

> 狀態：`REPAIR_COMPLETE`／`PRIVATE_CANDIDATE`。
> 施工閘門：`READY`，下一 READY 是 **C01**。
> Owner 已明確授權 C01–C10 可執行施工（`approvals/OWNER-CONSTRUCTION-AUTHORIZATION-2026.12.14.json`）；
> 本 Session 未執行產品任務。
> CKRS 產品 C01–C10 **尚未執行**；G05–G08 與正式發布仍 `NOT_RUN`／`NOT_APPLICABLE`。

本 Repo 是 CKRS 的可施工 AMBP：唯一 OpenSpec（32 REQ／64 scenario）、C01–C10 施工 DAG、
64 案凍結驗收、PA-ASES native Bundle、正式匯入 readback、來源／決策／CR／工具選型追溯。
它不是已完成的產品，也不是正式發布。

## 快速導覽

| 目的 | 路徑 |
|---|---|
| 主藍圖（r2 閱讀投影） | [`MASTER-BLUEPRINT.md`](MASTER-BLUEPRINT.md) |
| 唯一行為規格（32 REQ） | [`openspec/changes/build-ckrs/specs/`](openspec/changes/build-ckrs/specs/) |
| 施工任務與依賴 | [`openspec/changes/build-ckrs/tasks.md`](openspec/changes/build-ckrs/tasks.md)、[`dag.tsv`](dag.tsv) |
| 驗收 exact set（64 案） | [`cases/cases.tsv`](cases/cases.tsv)、[`cases/expected-case-ids.json`](cases/expected-case-ids.json) |
| 施工閘門 | [`CONSTRUCTION-GATE.md`](CONSTRUCTION-GATE.md)、[`construction-gate.json`](construction-gate.json) |
| 架構與契約 | [`packs/03-architecture-contracts.md`](packs/03-architecture-contracts.md) |
| 工具選型／pin | [`sources/tooling.candidates.tsv`](sources/tooling.candidates.tsv)、[`sources/pins.json`](sources/pins.json) |
| 來源／追溯／CR | [`sources/`](sources/) |
| 研究與工具鏈 | [`research/`](research/)、[`evidence/tool-baseline.json`](evidence/tool-baseline.json) |
| 接續入口 | [`BOOTSTRAP-START.md`](BOOTSTRAP-START.md)、[`RESUME.md`](RESUME.md)、[`STATUS.md`](STATUS.md) |
| 檔案 digest | [`MANIFEST.json`](MANIFEST.json) |
| native Bundle | [`bundle/`](bundle/) |
| 驗證讀回 | [`evidence/`](evidence/) |

## 身分與同件

| 欄位 | 值 |
|---|---|
| AMBP revision | `2026.12.14-r2` |
| Bundle revision | `2026.12.14-ckrs-2-public`（私有 `2026.12.14-ckrs-2`） |
| bundle_digest | `71e293e821c5b1a09d7d0362bbf673f7f98f1e5746ffa852472f6ccb9a7f9a6c`（私有 `0bf8feec…`） |
| content_digest | `6ffd52cdf4eedc7917ca928ed49743806048ec1c9f00ced6cfd5ae22501fd684` |
| subject_sha256（target_ref） | `57490ce5e750dd6eb9e4ffd95ec6cc9db0894f5d22ee8c790fd2d8d79a65d5df` |
| base_ref（r1 bundle） | `9d746a446440a6bf35c4557212d385ecc72d9fab7bb7849b0734598b89d3589a` |
| formal root | 私有；`formal=true`、`scope OPEN` |
| product checkout | `私有 product checkout`（`product/c01`，baseline `f5299d7`） |

> 本 Repo 是公開去敏投影：與私有版同 subject，但 PACK01 已去敏，bundle digest 不同。
> 正式 formal root、approval 與 product checkout 只在私有 AMBP，不隨本 Repo 發布。

## 實際跑過的驗證

```text
openspec validate build-ckrs --strict       -> valid
preflight (verify_blueprint_inputs.py)     -> STRUCTURAL_PASS_ONLY 32/10/64/18
pa_ases compile                            -> 2026.12.14-ckrs-2 (6 files)
pa_ases bundle-info                        -> 0bf8feec…8822069
formal import (approval + snapshot)        -> formal=true / scope OPEN
verify_ambp.py                             -> PASS（digest＋語義＋gate＋subject）
verify_ambp.py --selftest                  -> PASS（7 個負測全拒）
construction_entry.py                      -> C01 READY
```

## 施工入口（下一 Mission）

```powershell
python support\construction_entry.py --root .
python support\construction_execute.py --product-root ..\product\CKRS-c01 `
  --registry support\ckrs_registry.py --max-tasks 1
```

直接 `pa_ases execute/import` 不是合法入口；native 不讀本 gate、product_root 預設指
PA-ASES、import 只給 approval 也會 formal=true。詳見 `CONSTRUCTION-GATE.md`。

## 產品定位

CKRS 是獨立的 Composable Knowledge & Research Stack：以 Native Codex 為唯一通用宿主，
組合既有研究／檢索／文件／專業工具，主動發現已授權來源、取得可定位證據、處理反證，
交付研究報告／知識 note／RCA／改善提案；PA-ASES 是建造工具與可選協作者，不是 Runtime 依賴。

## 邊界

- 不把 `scope_state=OPEN`、`READY` 或 Goal 完成當產品 PASS。
- 不改 PA-ASES、FAR 原件、plugin cache 或其他 Repo。
- 不把 research 子代理或 UI 名稱升為規格；唯一行為規格在 OpenSpec。
- 未安裝的 specialist 一律 UNVERIFIED／NOT_INSTALLED，不以工具名冒充已用。
