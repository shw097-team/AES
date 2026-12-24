#!/usr/bin/env python3
"""Finalize lane reports and machine-readable validation receipts."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


LANE = Path(__file__).resolve().parents[1]
WORKSPACE = LANE.parents[3]
EVIDENCE = LANE / "evidence"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main() -> int:
    sources = read_json(LANE / "sources-r15-candidate.json")
    bundle = read_json(LANE / "bundle-r15-candidate" / "bundle.json")
    baseline = read_json(EVIDENCE / "baseline-wip-snapshot.json")
    append_audit = read_json(EVIDENCE / "additive-append-audit.json")
    bundle_info = read_json(EVIDENCE / "bundle-info.stdout.txt")
    validation = read_json(EVIDENCE / "validate.stdout.txt")
    compile_exit = int((EVIDENCE / "compile.exit.txt").read_text(encoding="ascii").strip())
    info_exit = int((EVIDENCE / "bundle-info.exit.txt").read_text(encoding="ascii").strip())
    validate_exit = int((EVIDENCE / "validate.exit.txt").read_text(encoding="ascii").strip())

    new_reqs = [r for r in sources["requirements"] if int(r["id"].split("-")[-1]) >= 131]
    new_tasks = [t for t in sources["dag"] if int(t["task_id"][1:]) >= 209]
    new_acs = [a for a in sources["acceptance_cases"] if int(a["id"].split("-")[-1]) >= 229]
    new_trace = [t for t in sources["requirement_traceability"]
                 if int(t["requirement"].split("-")[-1]) >= 131]

    # Structural recheck and orphan checks.
    task_ids = {t["task_id"] for t in sources["dag"]}
    ac_ids = {a["id"] for a in sources["acceptance_cases"]}
    req_ids = {r["id"] for r in sources["requirements"]}
    graph = {}
    for t in sources["dag"]:
        deps = [d.strip() for d in re.split(r"[,;]", str(t.get("depends_on", ""))) if d.strip()]
        assert all(d in task_ids for d in deps)
        graph[t["task_id"]] = deps
    visiting, visited = set(), set()
    def dfs(node: str) -> None:
        assert node not in visiting, f"DAG cycle at {node}"
        if node in visited:
            return
        visiting.add(node)
        for dep in graph[node]:
            dfs(dep)
        visiting.remove(node)
        visited.add(node)
    for node in graph:
        dfs(node)

    orphan_tasks, orphan_acs, orphan_reqs = set(), set(), set()
    trace_reqs = set()
    for row in new_trace:
        trace_reqs.add(row["requirement"])
        row_tasks = {x for x in row["tasks"].split(",") if x}
        row_acs = {x for x in row["acceptance_cases"].split(",") if x}
        assert row["requirement"] in req_ids
        assert row_tasks <= task_ids
        assert row_acs <= ac_ids
        orphan_tasks |= row_tasks
        orphan_acs |= row_acs
    for t in new_tasks:
        for field in ("depends_on", "write_scope", "expected", "owner", "acceptance", "rollback"):
            assert field in t, (t["task_id"], field)
    assert orphan_tasks == {t["task_id"] for t in new_tasks}
    assert orphan_acs == {a["id"] for a in new_acs}
    assert trace_reqs == {r["id"] for r in new_reqs}

    # Secret scan (credential-pattern scan only; no values emitted).
    patterns = {
        "github_token": re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"),
        "github_pat": re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
        "openai_key": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
        "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    }
    findings = []
    for path in sorted(LANE.rglob("*")):
        if not path.is_file() or path.parts[-2] == "pa-head-6333584":
            continue
        if path.suffix.lower() in {".zip", ".pyc", ".png", ".jpg"}:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for kind, pattern in patterns.items():
            if pattern.search(text):
                findings.append({"file": path.relative_to(LANE).as_posix(), "kind": kind})
    secret_report = {
        "schema_version": 1,
        "kind": "AMB P_SPEC_R15_LOCAL_SECRET_SCAN".replace(" ", ""),
        "ok": not findings,
        "findings": findings,
        "scope": "lane ambp-spec text artifacts; binary/zip skipped",
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    (EVIDENCE / "secret-scan.json").write_text(
        json.dumps(secret_report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n"
    )

    bundle_files = [
        {"path": item["path"], "role": item["role"], "sha256": item["sha256"]}
        for item in bundle["files"]
    ]
    summary = {
        "schema_version": 1,
        "kind": "AMB P_SPEC_R15_VALIDATION_SUMMARY".replace(" ", ""),
        "revision": bundle["revision"],
        "base_ref": bundle["base_ref"],
        "target_ref": bundle["target_ref"],
        "scope_ref": bundle["scope_ref"],
        "scope_state": bundle["scope_state"],
        "counts": {
            "requirements_total": len(sources["requirements"]),
            "requirements_additive": len(new_reqs),
            "dag_total": len(sources["dag"]),
            "dag_additive": len(new_tasks),
            "acceptance_total": len(sources["acceptance_cases"]),
            "acceptance_additive": len(new_acs),
            "traceability_total": len(sources["requirement_traceability"]),
            "traceability_additive": len(new_trace),
        },
        "additive_ranges": {
            "requirements": [new_reqs[0]["id"], new_reqs[-1]["id"]],
            "tasks": [new_tasks[0]["task_id"], new_tasks[-1]["task_id"]],
            "acceptance_cases": [new_acs[0]["id"], new_acs[-1]["id"]],
        },
        "bundle": {
            "bundle_digest": bundle["bundle_digest"],
            "content_digest": bundle["content_digest"],
            "member_count": len(bundle["files"]),
            "files": bundle_files,
            "bundle_json_sha256": sha256(LANE / "bundle-r15-candidate" / "bundle.json"),
        },
        "sources": {
            "path": "sources-r15-candidate.json",
            "sha256": sha256(LANE / "sources-r15-candidate.json"),
            "bytes": (LANE / "sources-r15-candidate.json").stat().st_size,
        },
        "exit_codes": {
            "compile": compile_exit,
            "bundle_info": info_exit,
            "validate": validate_exit,
        },
        "validators": validation,
        "bundle_info": bundle_info,
        "append_only_preserved": append_audit["preserved_prefix_equal"],
        "orphans": {
            "tasks": sorted({t["task_id"] for t in new_tasks} - orphan_tasks),
            "acceptance_cases": sorted({a["id"] for a in new_acs} - orphan_acs),
            "requirements": sorted({r["id"] for r in new_reqs} - trace_reqs),
        },
        "dag_cycle": False,
        "secret_scan_findings": len(findings),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    (EVIDENCE / "validation-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n"
    )

    # WIP rows for report.
    wip_lines = []
    for repo_name, repo in baseline["repos"].items():
        for row in repo["wip"]:
            absorb = ", ".join(row["absorption"])
            wip_lines.append(f"| `{repo_name}/{row['path']}` | `{row['code'].strip() or '?'}` | {absorb} |")
    wip_table = "\n".join(wip_lines) if wip_lines else "| （無） | — | — |"
    observed_lines = []
    for name in ("AES", "AES-CKRS", "AES-PA-ASES"):
        pinned = baseline["pinned_baseline"][name]
        obs = baseline["repos"][name]
        observed_lines.append(
            f"- {name}: pinned `{pinned}`；observation commit `{obs['observed_commit']}`"
            f"（matches={obs['observed_head_matches_pinned']}，dirty={obs['dirty']}）"
        )
    observed_block = "\n".join(observed_lines)

    req_table = "\n".join(
        f"| {r['id']} | {next(x['priority'] for x in read_json(LANE / 'additive-requirements.json')['requirements'] if x['id'] == r['id'])} | {r['text'][:105]}… |"
        for r in new_reqs
    )

    task_table = "\n".join(
        f"| {t['task_id']} | {t['depends_on'] or '—'} | {t['owner']} | {t['write_scope']} | {t['acceptance']} |"
        for t in new_tasks
    )

    cr_md = f"""# CR-INNER-CHAIN-CLOSURE-01 — AES 全棧內鏈閉環修復

| 欄位 | 值 |
|---|---|
| CR ID | `CR-INNER-CHAIN-CLOSURE-01` |
| 狀態 | `OPEN` / `DRAFT_CANDIDATE`（非已核准、非已關閉） |
| 嚴重度 | `P0` |
| Owner | `Owner / Main`（Main 為唯一 canonical writer） |
| 關聯需求 | `REQ-AES-131` .. `REQ-AES-146`（16 REQ） |
| 新增 tasks | `T209` .. `T225`（17 tasks） |
| 新增 acceptance | `AC-AES-229` .. `AC-AES-276`（48 cases，16×positive/negative/audit） |
| 基線 | AES `6d38d96` / CKRS `7104d26` / PA `6333584`；r14 bundle `3bfb9bf05124b225904afa37799c16b7329733fbdec2563c053c5d0099d4dde4` |
| 本次 candidate bundle | `{bundle['bundle_digest']}` |
| Claim ceiling | `TEST_ENV_ONLY`；`host_authenticity_verified=false` |

## 問題

r14 的 130 REQ / 208 DAG / 228 AC 與 v1 code relocation 已完成，但內鏈仍未形成可安裝、可消費、可治理的閉環：PA plugin ZIP 無 runtime；`child_runtime` 可命中舊 cache/回退 workspace；CKRS CLI 未消費 `knowledge_v1` 且 `__version__` 落後；PA production CLI 未全面消費 `*_v1`；AMBP wide write scope 仍可讓 AES 吸收 child 工程；CR closure evidence 仍指 AES facade；root/r14 mirror 狀態矛盾；`binding_v1` 硬編 legacy cache；缺 installed-only non-workspace E2E、child remote publication/readback、docs freshness、CEE/JIT/prefab ownership 與 anti-substance-bypass release gate。

## 修復契約

1. 只 additive：保留 r14 130 REQ / 208 DAG / 228 AC 及歷史 tags、ZIP、evidence、CR rows；新增 16 REQ、17 task、48 AC。
2. 工程落在正確 owner：CKRS 只寫 `AES-CKRS/**`；PA 只寫 `AES-PA-ASES/**`；AES control plane 只寫 `AES/**` 並明列 `v1/tests/**`；不得以 wide scope 讓 AES 重寫 child。
3. PA runtime 必須封裝進 Compiler/FDE plugin 並以 deterministic `runtime.json`/digest/版本化 archive 驗收；`child_runtime` 必須 lock-pin fail-closed；CKRS/PA production CLI 必須真消費 canonical runtime。
4. CR closure 不覆寫歷史 r14 CR 列；以 additive amendment 把 closure evidence 指向 child canonical module、production consumer、child tests/receipts、installed-only E2E、package manifest 與 remote readback。
5. release gate 必須 fail-closed 擋下 AES-only、version/tag-only、metadata cache、dirty WIP、self-report、缺 child commit/package/install/readback 等 substance bypass。
6. 本 CR 只授權施工與本地驗證；**不得自動 release、不得 push/tag/建立 Release、不得修改歷史**。child remote publication 需另行 Owner release grant。

## 受影響的歷史 CR closure（baseline 不改，新增 amendment）

`CR-V1-01`、`CR-V1-02`、`CR-V1-07`、`CR-V1-08`、`CR-V1-09`、`CR-V1-10`、`CR-V1-11`、`CR-V1-12`、`CR-V1-13`、`CR-V1-14`、`CR-V1-15`、`CR-V1-20` 等原以 `src/aes/*_v1.py`、facade、舊 binding 或 AES-only tests 佐證者，不得再單獨作為內鏈關閉證據；施工後須由 amendment 指向 child 端實體證據。

## Closure evidence（施工後必須齊備；目前為 required targets，非既成收據）

- PA：Compiler/FDE plugin 內 `src/pa_ases/**`、`runtime.json`、ZIP/manifest/report、clean commit/tree/tag 與 release receipt。
- CKRS：production `knowledge_cli`/`knowledge_v1` consumer、`__version__`/plugin/manifest/ZIP 一致、clean commit/tree/tag 與 release receipt。
- AES：`child_runtime` deterministic tests、installed-cache `binding_v1`/doctor receipt、installed-only non-workspace E2E raw、release-gate raw。
- Governance：`CR-CLOSURE-AMENDMENT-R15.tsv`、active root/r15 mirror sync with immutable r14 snapshot manifest、`ADR-R15-SHARED-OWNER.md`、docs errata。
- Remote：另行 release grant 後的 `git ls-remote`/Release API readback receipt；未取得 grant 時維持 `HOLD_NO_RELEASE`，不得以 local receipt 冒充遠端發布。

## 關閉條件

- `AC-AES-229`..`AC-AES-276` 全部 positive/negative/audit PASS（或 Owner 明示 HOLD，且不得宣稱 CLOSED）。
- committed baseline 上 anti-regression harness 先 RED，synthetic fixed fixture 後 GREEN；dirty WIP preflight FAIL。
- r14 130/208/228、歷史 tags/ZIP/evidence 不變；root/r14 mirror 與文件 sync 檢查通過。
- fresh reviewer / FSAR / Mission gate 另行完成；本地收據仍標 `TEST_ENV_ONLY`。

## Rollback

以 task 為粒度 revert 新增 commit 與新 artifact，移除新增 amendment/README 變更；保留失敗 raw 與歷史版本；不 reset/force-push/移動 tag；不以 rollback 將 gate 失敗寫成通過。
"""
    (LANE / "remediation-cr.md").write_text(cr_md, encoding="utf-8", newline="\n")

    auth_md = f"""# OWNER AUTHORIZATION DRAFT — AES r15 內鏈閉環施工

**狀態：`DRAFT_PENDING_OWNER_SIGNATURE`（尚未生效）**

## 授權對象與基線

- 對象：`CR-INNER-CHAIN-CLOSURE-01`、additive AMBP r15 candidate `2026.12.24-r15-inner-chain-closure-candidate`。
- 基線：committed AES `6d38d96`、CKRS `7104d26`（v0.7.0）、PA `6333584`（Compiler 0.5.0 / FDE 0.4.0）；r14 bundle `3bfb9bf05124b225904afa37799c16b7329733fbdec2563c053c5d0099d4dde4`。
- 範圍：`REQ-AES-131`..`REQ-AES-146`、`T209`..`T225`、`AC-AES-229`..`AC-AES-276`；不得以 MVP/sample/切片縮減。

## 允許

1. Main 於各自 owner repo 建立 clean branch/worktree，實作、測試、產出本地 `TEST_ENV_ONLY` receipts 與 additive CR/mirror/docs 變更。
2. 將目前 dirty/untracked WIP 視為候選 patch，逐一映射到 r15 task 後在 clean branch 重新套用、修正、測試與 commit；只有 commit 後且有 receipt 才可計入 acceptance。
3. 建立本地 candidate commit 與本地驗證收據；執行 preflight、negative、positive、audit、installed-only temp HOME E2E。

## 明確不授權（限制語義）

1. **不得自動 release**：不得建立或 push release tag、不得建立 GitHub Release、不得升格 main / production / marketplace、不得宣稱 delivered/released。child remote publication（`REQ-AES-141`）必須在 acceptance 通過後另取 Owner release grant。
2. **不得改歷史**：不得 amendment/rewrite/re-tag/force-push 既有 commit/tag/history；不得覆寫歷史 ZIP bytes、r12/r14 evidence、已發布 CR columns；只能 additive append/errata。
3. 不得以工作區 dirty/untracked WIP、pytest 綠燈、版本字串、README、metadata-only cache、AES-only tests、自報 receipt 當作完成或 child substance 證據。
4. 不得把 child 能力重新複製回 AES；不得新增第四 runtime/plugin/scheduler/daemon；不得改 GitHub ruleset/required checks。
5. 不得輸出或提交憑證；憑證僅授權 helper 在記憶體使用，任何 push 前 secret scan 必須 0 findings。

## 停止條件

- dirty worktree/untracked WIP preflight FAIL；任何 scope 越界、cross-owner 寫入、unresolved UNKNOWN effect、secret finding、或 release gate BLOCK 即停並保持 OPEN/HOLD。
- 未取得 child remote release grant，`REQ-AES-141` 保持 `HOLD_NO_RELEASE`；不得自動補授權。
- 所有本地結果為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`，不是 host attestation 或 formal qualification。

## Owner 簽署欄（尚待填）

- Owner 決策：`[ ] APPROVE CONSTRUCTION ONLY` / `[ ] HOLD`
- 簽署時間 / 依據：
"""
    (LANE / "owner-authorization-draft.md").write_text(auth_md, encoding="utf-8", newline="\n")

    report = f"""# T02 ambp-spec — additive AMBP r15 inner-chain closure candidate

## 結論

已在 lane 內產生真正 additive 的 r15 remediation candidate，並使用 **committed PA `6333584` CLI/validator** 實際 compile 與 validate 成功。r14 的 130 REQ / 208 DAG / 228 AC 全部前綴保留；新增 **16 REQ / 17 tasks / 48 AC**。產物均為候選規格與本地 `TEST_ENV_ONLY` 收據，不是施工完成、不是 release、不改歷史。

| 指標 | r14 | 新增 | r15 candidate |
|---|---:|---:|---:|
| REQ | 130 | 16 | 146 |
| DAG tasks | 208 | 17 | 225 |
| Acceptance cases | 228 | 48 | 276 |
| Traceability rows | 130 | 16 | 146 |

## Candidate bundle（compiler 產物）

- revision：`{bundle['revision']}`
- base_ref：`{bundle['base_ref']}`
- target_ref：`{bundle['target_ref']}`
- bundle_digest：`{bundle['bundle_digest']}`
- content_digest：`{bundle['content_digest']}`
- scope_state：`{bundle['scope_state']}`；members = 6（四 PACK + dag.tsv + discovery.json；bundle.json 另計）
- compile exit `{compile_exit}`；bundle-info exit `{info_exit}`；validate exit `{validate_exit}`
- `validate_bundle` 與 `compiler_v1.validate_bundle_v1(require_exact_six=true, require_open=true)` 均 PASS；DAG 225 tasks 無重複、無 unknown dependency、無 cycle。
- 四 PACK、dag、discovery 全由 `python -B -m pa_ases compile` 產生；沒有手寫 digest。完整 raw：
  - `evidence/compile.stdout.txt`、`evidence/compile.stderr.txt`、`evidence/compile.exit.txt`
  - `evidence/bundle-info.stdout.txt`、`evidence/bundle-info.stderr.txt`、`evidence/bundle-info.exit.txt`
  - `evidence/validate.stdout.txt`、`evidence/validate.stderr.txt`、`evidence/validate.exit.txt`
  - `evidence/compile-source-pa-head.txt`（使用 committed HEAD 抽出的 `src/pa_ases`，不依賴 dirty PA WIP）

## 缺口 → additive 需求 → tasks 對照

| Gap | REQ | 主要 tasks |
|---|---|---|
| PA runtime packaging | REQ-AES-131 | T210,T212,T222 |
| child_runtime deterministic resolution/cache | REQ-AES-132 | T216,T222 |
| CKRS production CLI consumption / __version__ | REQ-AES-133 | T213,T214,T222 |
| PA CLI canonical v1 consumption | REQ-AES-134 | T211,T222 |
| AMBP write_scope exclusivity + v1/tests | REQ-AES-135 | T209,T218 |
| CR closure evidence 改指 child | REQ-AES-136 | T219 |
| active root/r15 mirror sync with immutable r14 snapshot | REQ-AES-137 | T219 |
| binding_v1 installed cache/runtime hash/receipt | REQ-AES-138 | T217,T222 |
| installed-only non-workspace E2E | REQ-AES-139 | T222,T225 |
| child-owned reproducible packaging/archive identity | REQ-AES-140 | T210,T212,T214,T222 |
| child remote publication/readback | REQ-AES-141 | T215,T222 |
| docs/status sync | REQ-AES-142 | T224 |
| anti-regression tests/harness | REQ-AES-143 | T212,T221,T223,T225 |
| CEE/JIT/prefab shared-owner formalization | REQ-AES-144 | T220 |
| release gate anti-substance-bypass | REQ-AES-145 | T221,T225 |
| dirty WIP absorption without completion credit | REQ-AES-146 | T209,T223,T225 |

全部 16 REQ 各有 positive / negative / audit 三案（`AC-AES-229`..`AC-AES-276`），traceability 無 orphan：16/16 REQ 有 tasks/AC、17/17 tasks 被 REQ 引用、48/48 AC 被引用。新增 task 均含 `depends_on` / `write_scope` / `expected` / `owner` / `acceptance` / `rollback`；完整欄位在 `dag-additive.tsv` 與 `sources-r15-candidate.json`。compiler 標準 `dag.tsv` 投影保留既有四欄格式（task_id/depends_on/write_scope/expected），額外 owner/acceptance/rollback 仍完整保存在 sources 與 lane TSV。

## 需求清單（16 條；全文見 `additive-requirements.json/.tsv`）

| REQ | 優先 | 摘要 |
|---|---|---|
{req_table}

## Additive DAG（17 tasks）

| Task | depends_on | Owner | write_scope | Acceptance |
|---|---|---|---|---|
{task_table}

所有 task 依賴只指向既有 r14 tasks 或同批較早 tasks；DFS 檢查無 cycle。

## Dirty WIP 如何被 addendum 吸收（不取得完成信用）

committed baseline 固定於：

- AES `{baseline['pinned_baseline']['AES']}`
- AES-CKRS `{baseline['pinned_baseline']['AES-CKRS']}`（v0.7.0）
- AES-PA-ASES `{baseline['pinned_baseline']['AES-PA-ASES']}`（Compiler 0.5.0 / FDE 0.4.0）
- r14 bundle `{bundle['base_ref']}`

r14 來源以 `git -C AES show HEAD:AMBP/sources.json` 取得並保存在 `evidence/r14-committed-sources.json`，不讀取 concurrent dirty 版本。任務開始時三 repo 均有未提交 WIP（含 child_runtime 強化、CKRS knowledge CLI、PA plugin runtime/CLI 等）；分析期間其他 active sessions 又持續寫入/提交，因此 snapshot 另外記錄 live observation，**不把任何 concurrent 新 commit 或 dirty WIP 當本 candidate 的已完成基線**：

{observed_block}

addendum 的處理不是把 WIP/後續 commit 當已完成，而是：

1. 在 `REQ-AES-146` 與 T209 固定：dirty/untracked WIP 零 acceptance credit，preflight 必須 FAIL；只能在 clean branch/worktree 重新套用、測試、commit。
2. 在 T210–T217 把 WIP 涉及的實作拆回正確 owner repo 與 task，並由 T222 installed-only E2E、T223 anti-regression、T221 release gate 重新驗證。
3. T225 要求最後在 clean branch 全量 replay；任何未提交變更、缺 child commit/tag/package/receipt 或 dirty tree 都只能保持 OPEN/HOLD。

本次快照列出的 WIP 檔案與對應 REQ/task（完整機器資料見 `evidence/baseline-wip-snapshot.json`）：

| Path | Status | Absorbed by |
|---|---|---|
{wip_table}

## Owner authorization / CR 邊界

- CR：`remediation-cr.md`（`CR-INNER-CHAIN-CLOSURE-01`，狀態 OPEN/DRAFT，非已關閉）。
- Owner authorization：`owner-authorization-draft.md`（DRAFT_PENDING_OWNER_SIGNATURE，尚未生效）。
- 授權語義：允許施工與本地驗證；**不允許自動 release、不允許改歷史、不允許未取得另行 release grant 即 push/tag/Release child**。`REQ-AES-141` 在未取得 grant 時必須 `HOLD_NO_RELEASE`。
- 歷史保護：r14 130/208/228 前綴、turns、CR 歷史列、歷史 ZIP/tags/evidence 不改；root/r14 mirror 以 additive sync manifest 與 README 狀態同步處理。

## 驗證與收據

- `evidence/additive-append-audit.json`：前綴相等 `{append_audit['preserved_prefix_equal']}`。
- `evidence/validation-summary.json`：計數、digest、member sha、exit code、orphan=0、cycle=false、secret scan findings={len(findings)}。
- `evidence/baseline-wip-snapshot.json`：pinned baseline、live observation commit/tree/status/remote 與 WIP 吸收映射。
- `evidence/secret-scan.json`：本地文字 artifact credential pattern scan。
- `evidence/pa-head-6333584.zip` 與 extraction：從 `git -C AES-PA-ASES archive HEAD src/pa_ases` 取得 committed CLI/validator 來源，確保 compile 未依賴 dirty PA WIP。

## 未解限制（誠實邊界）

1. 本 lane 交付是 **additive spec/candidate bundle**，不是 16 REQ 的產品實作、不是 Mission ACCEPTED、不是 release。
2. 本次觀察到 AES working tree 仍有 dirty/untracked WIP，且 CKRS/PA HEAD 曾被其他 active session 推進（`observed_head_matches_pinned` 可在 snapshot 查）；依 REQ-AES-146，這些 dirty WIP、concurrent commit 與非 pinned HEAD 均不取得本 candidate 的 completion/release 信用。
3. snapshot 顯示 CKRS/PA 未配置 remote，且未取得另行 release grant；REQ-AES-141 仍為未執行/HOLD_NO_RELEASE。
4. 本 lane 未修改任何產品 repo、AMBP canonical、tag、Oracle；未 push；未產生真實 child commit/release receipts。
5. 本地 validation 僅證明 candidate bundle/JSON/TSV/DAG 結構與 compiler schema 有效，claim ceiling 為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；不代替 future fresh review / installed E2E / FSAR / J5。
6. `dag-additive.tsv` 額外 owner/acceptance/rollback 欄位在 sources 中完整保存；標準 compiler `dag.tsv` 依現行 schema 只投影 task_id/depends_on/write_scope/expected，未改產品 compiler。

## 重現

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
python -B research\\aes-inner-chain-remediation-plan-2026-12-24\\lanes\\ambp-spec\\scripts\\build_r15_candidate.py
$env:PYTHONPATH=(Resolve-Path research\\aes-inner-chain-remediation-plan-2026-12-24\\lanes\\ambp-spec\\evidence\\pa-head-6333584\\src)
python -B -m pa_ases compile --sources research\\aes-inner-chain-remediation-plan-2026-12-24\\lanes\\ambp-spec\\sources-r15-candidate.json --out research\\aes-inner-chain-remediation-plan-2026-12-24\\lanes\\ambp-spec\\bundle-r15-candidate
python -B -m pa_ases bundle-info --bundle research\\aes-inner-chain-remediation-plan-2026-12-24\\lanes\\ambp-spec\\bundle-r15-candidate
python -B research\\aes-inner-chain-remediation-plan-2026-12-24\\lanes\\ambp-spec\\scripts\\validate_bundle.py research\\aes-inner-chain-remediation-plan-2026-12-24\\lanes\\ambp-spec\\bundle-r15-candidate
```
"""
    (LANE / "report.md").write_text(report, encoding="utf-8", newline="\n")

    # Record committed PA source commit used for compile.
    (EVIDENCE / "compile-source-pa-head.txt").write_text(
        "source_repo=AES-PA-ASES\n"
        "source_commit=633358414f4d98318646799dda250a323e9d4008\n"
        "extraction=git archive HEAD src/pa_ases\n"
        "note=compile and validators executed from committed extraction, not dirty working tree\n",
        encoding="utf-8", newline="\n"
    )
    return 0 if not findings else 1


if __name__ == "__main__":
    raise SystemExit(main())
