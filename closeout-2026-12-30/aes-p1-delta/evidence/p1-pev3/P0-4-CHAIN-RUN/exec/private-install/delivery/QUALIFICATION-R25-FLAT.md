# R25 完整 Product-Scope 資格（2026-12-09）

## 一句話

`candidate-r25-flat` @ `4765ad129dfc34542bda19543abd944c478f2670` 已由受保護 workflow 在 **product scope** 完成 226 案資格：verdict PASS、`product_subject.required=true`、`ok=true`、`required_checks_ok=true`、0 rejected。JQ **J1–J4 全 true**，只剩 **J5 獨立簽署**。

## 受保護 run

| 欄位 | 值 |
|---|---|
| run | `48086973977` attempt 1 |
| event | `repository_dispatch`（Maker） |
| 受保護入口 | `.github/workflows/qualification-trigger.yml@refs/heads/main` |
| trusted workflow SHA-256 | `147197fac64b2d1e120442cab47df749599c48f641c27da8ded9499475210481` |
| trusted harness SHA-256 | `8534a4454227e8a6cfa9eb8e0ebf28528ddb6b76f93ccc8eeb5c5b13b69b20ff` |
| candidate | `4765ad129dfc34542bda19543abd944c478f2670` |
| scope | `product-r25-flat-final` |
| verdict | **PASS** |
| cases | 226 |

## required checks

`candidate_map`、`metamorphic`、`trace_integrity`、`structural`、`behaviour`、`extended_calibration`、`product_subject` 全 true。

## JQ

| 維度 | 結果 |
|---|---|
| J1 exact set | true |
| J2 oracle immutable | true |
| J3 raw adjudication | true |
| J4 required checks | true |
| J5 independent authority | **PENDING_INDEPENDENT_SIGNOFF** |

## 本輪修正的真缺陷

1. **套件 lock 的 EOL 敏感**：`build-packages.py` 與 `admission.check_plugin` 改為對文字檔使用 LF 正規化 SHA-256；在 Windows CRLF 與 Linux LF checkout 都能通過 `SRC05:T14`。
2. **扁平 candidate 與 projection 混層**：`product/projection` 內的 `token`／`secret` 檔名會讓 `SRC05:T05/G6` 拒收；扁平候選只含產品與必要 acceptance/b2/openspec，排除 projection scratch。
3. **凍結 core version**：受保護 observed 綁 `core/2026.12.07-r1`，不可只為對齊版本而改；本輪保留 r1，只把 baseline revision 更新為 `2026.12.08-local.5-step0a`。
4. **Plugin 同版**：blueprint compiler 重建為 0.3.0，內容與 host 0.3.0 skill 正規化後一致；fde-stack 維持 0.1.0。

## Artifacts

| Artifact | bytes | SHA-256 |
|---|---:|---|
| candidate-result | 6084 | `53cdf96f135e10184f6c3241b5162816fa5d59541bc7d031b6cd0abbc62f0922` |
| product-subject | 17078992 | `d005c6a9554f8580afd75cc429136ad0cb44e2caf202badcaaf317c006521f2f` |
| attested-result | 6084 | `0893f00d11b4272838057793d6a6fd98788aaac6911759bfbe7d181d06b3472c` |

## 尚未成立

- J5 獨立 authority 簽署。
- 65 案（226 之外）逐案獨立裁定。
- Chat／Work 真宿主使用。
- `pa-ase/qualified` 平台 required check 與正式 promotion（需隔離管理面）。
- `PRODUCT_QUALIFIED → DELIVERED → CLOSED` 整體合取。

