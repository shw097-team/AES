# 宿主、工具鏈與載入證據（r2）

版本：`2026.12.14-r2`｜範圍：AMBP 修補與施工入口；不代表 CKRS 產品 Runtime。

## 1. 實際讀回

| 項目 | 實際值 | 來源 |
|---|---|---|
| Codex CLI | `codex-cli 0.164.0` | `codex --version` |
| Blueprint Compiler plugin | `pa-ases-blueprint-compiler` 0.3.4（created-by-me-remote；enabled） | plugin manifest／宿主技能 |
| Plugin 來源 cache | `<codex-home>\plugins\cache\created-by-me-remote\pa-ases-blueprint-compiler\0.3.4` | 本 Session |
| PA-ASES CLI | `pa-ases 0.1.0`（`PYTHONPATH=<PA-ASES_PRIVATE>\src`） | `python -m pa_ases --version` |
| OpenSpec | `2.0.0`（schema `spec-driven`） | `openspec --version` |
| Git | `2.53.0.windows.1` | `git --version` |
| Python | `3.11.9` | `python --version` |
| Node／npm | `v24.19.0`／`11.17.0` | `node --version`／`npm --version` |
| `gh` CLI | 未安裝 | `where gh` 無結果 |

版本漂移見 `sources/pins.json`；local 與 upstream 分欄，不得互冒充。
r1 曾引用 `evidence/codex-plugin-list.txt`；本版以實際插件 cache manifest 與宿主技能清單為準，
不再引用不存在於交付樹的清單檔。

## 2. 本次使用的原生路徑

```powershell
$env:PYTHONPATH = "<pa-ases-private>/src"
python -m pa_ases --version
openspec validate build-ckrs --strict
python -m pa_ases compile --sources sources\sources.json --out <new-dir>
python -m pa_ases bundle-info --bundle bundle
python support\formal_import.py --root <formal-root> --approval <approval> --snapshot <snapshot>
python support\verify_ambp.py --source-root ..\source
python support\verify_ambp.py --selftest
python support\construction_entry.py --root .
```

不修改 PA-ASES cache／安裝、不改 plugin-dist、不手寫 digest。Bundle 由 native compiler 產生，
digest 由 `support/verify_ambp.py` 獨立重算；正式匯入由 wrapper 先驗 DAG、approval+snapshot、
member bytes，再呼叫 native import。

## 3. 隔離與權限

- Main 是唯一 canonical writer；子代理只回傳候選文字，不寫正式規格、不接觸憑證、不推送。
- 正式 root 與產品 checkout 分離：`formal-roots/ckrs-ambp-2026.12.14-r2`（執行根）與
  `product/CKRS-c01`（product/c01 worktree）；不在公開交付 checkout 施工。
- GitHub 憑證只在短生命週期子程序內使用；不進 argv、URL、log 或工件。
- 公開 Repo 採 allowlist stage＋staged diff＋secret scan。

## 4. 已知限制

- native `pa_ases execute` 不讀 gate，且 `product_root` 預設指 PA-ASES_PRIVATE；必須經
  `support/construction_execute.py` 與 `CKRS_PRODUCT_ROOT` registry。
- native `pa_ases import` 只給 approval 也會 formal=true、同 digest 會 no-op、不驗 DAG；
  必須經 `support/formal_import.py`。
- 宿主背景／長程與真 RLM 未驗（CR08/09）；不以分塊或同步續跑冒充。
- 本輪不執行 CKRS 產品 C01–C10；G05–G08 保持 NOT_RUN。
