# Fresh-context Review（原文）

審查者：獨立子代理（fresh context；唯讀；未參與規格撰寫）。審查對象：v1 編制候選（bundle `50fd9975…`）。

## Findings

### BLOCKER

1. `MASTER-BLUEPRINT.md` 公開版含逐字 Owner prompt、U1/U2 全文、Appendix A/C 歷史矩陣與 ZIP 成員清冊；README 卻稱不含完整對話／私人資料。
2. `bundle/discovery.json` 把 N6 升為 Owner `explicit`，文字是 EP 摘要而非逐字；`bundle.json`、PACK01 同。
3. `dag.tsv` C01 寫域含 `openspec/`；C10 含 `acceptance/`、`tests/`，無獨立 Verifier，違反 Builder 不改 SSOT/oracle。
4. `bundle.json` `scope_state=OPEN`，但 CR01/03/05/11/12 未關；native `execute` 只擋 HOLD。
5. 公開 commit 缺 `evidence/fresh-review.md`、`public-readback.json`；STATUS 卻列 M16/M18 完成；`candidate-root` 指向不存在的 imports；STATUS 引用不存在的 `codex-plugin-list.txt`。

### MAJOR

6. C03/C04、C05/C06 寫域重疊但可同時 READY；C05 的 `references/` 未限定根路徑。
7. 32 條 REQ 的 `source_refs` 完全相同，與各 REQ 自帶來源矛盾。
8. CR03 寫「OpenSpec 採納」但無批准；G02 稱已採納；STATUS 因判 SUCCESS。
9. `target_ref=refs/heads/main` 未綁產品 repo/commit；C01 寫域若用在交付 repo 會覆蓋 AMBP。

### MINOR

10. proposal 的 capability 描述與 REQ-22/29 實際歸屬不一致。
11. 衝突 turn ID `C01` 與產品 task `C01` 同名。
12. README 以未採納的英文全名作正式標題。

## 已核對無誤

- 32 REQ 與 §5.10 逐條比對（標題／SHALL／P/N scenario）無差異。
- 64 案＝§8.6＝expected set＝OpenSpec scenarios；32 POS＋32 NEG，全部 REQUIRED。
- C01–C10 依賴可解析、無 cycle、無未知 task、無 T01 佔位；task→REQ 映射一致。
- Bundle 6 檔 roles、member SHA-256、bundle/content digest 全部重算相符。
- 18 附件 bytes/SHA-256 相符；FAR 4 ZIP CRC OK。
- OpenSpec strict valid；`verify_ambp.py` PASS。
- U1/U2 核心未被靜默取消。
- 公開 tracked 檔未見 token、私鑰、絕對磁碟路徑。
- candidate import 為 `formal=false`，文件未稱 activation。

## 判定

**REJECT** — 公開私料、N6 升格、SSOT/oracle 寫域、OPEN 可 execute、證據未提交，皆為實質缺陷；修正並重編前不接受。
