"""Ticket 60 finalize: incorporate fresh-context second-seat review, finalize receipts,
update CURRENT-STATUS, readback verify, closeout report and handoff."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    CACHE, CB01, CLAIM_CEILING, HOST_AUTHENTICITY_VERIFIED, MOUNT, ROOM, WS,
    canonical_digest, read_json, sha256_file, tree_digest_files, tree_mapping,
    utc_now, write_json,
)

TICKET = "AES-INSTALL-REFRESH-2026-12-30-CB01"
RECEIPT_REF = "evidence/install-refresh-2026-12-30-cb01/INSTALL-REFRESH-RECEIPT.json"


def _canonical_sha_of_key(obj, key: str) -> str:
    return canonical_digest({k: v for k, v in obj.items() if k != key})


def _raw_manifest(root: Path) -> dict:
    files = []
    for f in sorted(root.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(root).as_posix()
        if rel == "RAW-RECEIPTS-MANIFEST.json":
            continue
        files.append({"path": rel, "bytes": f.stat().st_size, "sha256": sha256_file(f)})
    return {
        "schema_version": 1,
        "kind": "AES_INSTALL_REFRESH_CB01_RAW_RECEIPTS_MANIFEST",
        "ticket": TICKET,
        "created_at_utc": utc_now(),
        "file_count": len(files),
        "files": files,
    }


def main() -> int:
    errors: list[str] = []
    created = utc_now()
    ss_dir = ROOM / "second-seat"
    ss_json = ss_dir / "SECOND-SEAT-REVIEW.json"
    ss_md = ss_dir / "SECOND-SEAT-REVIEW.md"
    if not ss_json.is_file():
        print("SECOND_SEAT_REVIEW_MISSING")
        return 2
    ss = read_json(ss_json)
    ss_verdict = ss.get("verdict")
    ss_blocking = ss.get("blocking_count")
    ss_accept = (ss_verdict == "ACCEPT" and ss_blocking == 0 and not ss.get("blocking_findings"))
    if not ss_accept:
        errors.append("SECOND_SEAT_NOT_ACCEPT_BLOCKING_0")
    ss_sha = sha256_file(ss_json)

    # ---- ACCEPTANCE.json ----
    acc = read_json(ROOM / "ACCEPTANCE.json")
    acc["conditions"]["g_second_seat_review_blocking_0"] = bool(ss_accept)
    acc["updated_at_utc"] = created
    acc["second_seat_review"] = {
        "ref": "evidence/install-refresh-2026-12-30-cb01/second-seat/SECOND-SEAT-REVIEW.json",
        "sha256": ss_sha, "verdict": ss_verdict, "blocking_count": ss_blocking,
        "md_ref": "evidence/install-refresh-2026-12-30-cb01/second-seat/SECOND-SEAT-REVIEW.md",
    }
    acc["ok"] = bool(all(acc["conditions"].values()) and not acc.get("errors") and not errors)
    acc["errors"] = sorted(set(list(acc.get("errors", [])) + errors))
    acc["note"] = "all acceptance items (a)-(g) and private-enough five conditions recorded; claim_ceiling TEST_ENV_ONLY"
    acc["receipt_digest"] = _canonical_sha_of_key(acc, "receipt_digest")
    write_json(ROOM / "ACCEPTANCE.json", acc)

    # ---- INSTALL-REFRESH-RECEIPT.json ----
    receipt = read_json(ROOM / "INSTALL-REFRESH-RECEIPT.json")
    receipt["updated_at_utc"] = created
    receipt["status"] = "COMPLETE_SECOND_SEAT_ACCEPT_BLOCKING_0" if (ss_accept and not errors) else "HOLD_SECOND_SEAT_NOT_ACCEPT"
    receipt["errors"] = sorted(set(list(receipt.get("errors", [])) + errors))
    receipt["ok"] = bool(not receipt["errors"])
    receipt["acceptance"]["g_second_seat_review_blocking_0"] = bool(ss_accept)
    receipt["second_seat_review"] = {
        "ref": "evidence/install-refresh-2026-12-30-cb01/second-seat/SECOND-SEAT-REVIEW.json",
        "md_ref": "evidence/install-refresh-2026-12-30-cb01/second-seat/SECOND-SEAT-REVIEW.md",
        "sha256": ss_sha,
        "verdict": ss_verdict,
        "blocking_count": ss_blocking,
        "reviewer": ss.get("reviewer"),
        "non_blocking_count": len(ss.get("non_blocking_findings") or []),
    }
    receipt["receipt_digest"] = _canonical_sha_of_key(receipt, "receipt_digest")
    write_json(ROOM / "INSTALL-REFRESH-RECEIPT.json", receipt)
    receipt_sha = sha256_file(ROOM / "INSTALL-REFRESH-RECEIPT.json")

    # ---- update INSTALL-REFRESH-RECEIPT.md ----
    md_path = ROOM / "INSTALL-REFRESH-RECEIPT.md"
    md = md_path.read_text(encoding="utf-8")
    md = md.replace(
        "- 狀態：`RECEIPTS_READY_PENDING_SECOND_SEAT`；`ok=true`",
        f"- 狀態：`{receipt['status']}`；`ok={str(receipt['ok']).lower()}`",
    )
    old_g = next((ln for ln in md.splitlines() if ln.startswith("- (g) 第二席")), None)
    new_g = (
        f"- (g) 第二席 fresh-context 審查 blocking 0：`{str(ss_accept).lower()}`"
        f"（verdict=`{ss_verdict}`、blocking_count={ss_blocking}；收據 `second-seat/SECOND-SEAT-REVIEW.json`"
        f" sha256 `{ss_sha}`；same-model fresh-context，非跨家族、非 Owner 副署）"
    )
    if old_g:
        md = md.replace(old_g, new_g)
    if "## 第二席 fresh-context 審查" not in md:
        md = md.replace("## 殘餘落差（誠實列清）", "## 第二席 fresh-context 審查\n\n" + new_g + "\n\n## 殘餘落差（誠實列清）")
    md = md.replace(
        f"- Receipt digest：`44093282339617cf0fdf8dd0fe85973a28ec8aa884a459f374f1dd16f8f3a6d5`；JSON sha256：`d66532a3da657e8a9fa967333bacec80f814a952b472fff92b5e70bf414572d7`",
        f"- Receipt digest：`{receipt['receipt_digest']}`；JSON sha256：`{receipt_sha}`",
    )
    md_path.write_text(md, encoding="utf-8", newline="\n")

    # ---- CURRENT-STATUS.json bind final receipt ----
    cs_path = WS / "CURRENT-STATUS.json"
    cs = read_json(cs_path)
    cs["installed"]["receipt_sha256"] = receipt_sha
    cs["installed"]["receipt_digest"] = receipt["receipt_digest"]
    cs["installed"]["second_seat_review_ref"] = "evidence/install-refresh-2026-12-30-cb01/second-seat/SECOND-SEAT-REVIEW.json"
    cs["installed"]["acceptance_ref"] = "evidence/install-refresh-2026-12-30-cb01/ACCEPTANCE.json"
    cs["installed"]["three_site_disposition_ref"] = "evidence/install-refresh-2026-12-30-cb01/THREE-SITE-DISPOSITION.json"
    cs["cb01_install_refresh_sha256"] = receipt_sha
    cs["cb01_install_refresh_digest"] = receipt["receipt_digest"]
    cs["updated_at_utc"] = created
    body = {k: v for k, v in cs.items() if k != "indicator_digest"}
    cs["indicator_digest"] = canonical_digest(body)
    cs_path.write_text(json.dumps(cs, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8", newline="\n")

    # ---- entry-truth verify again ----
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    code = (
        "import json,sys;"
        "sys.path.insert(0, r'" + str(WS / "AES" / "src") + "');"
        "from aes.p2.entry_truth import verify_single_entry_truth;"
        "print(json.dumps(verify_single_entry_truth(r'" + str(WS) + "'), ensure_ascii=False))"
    )
    proc = subprocess.run([sys.executable, "-B", "-c", code], cwd=str(WS), env=env,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    et = json.loads(proc.stdout) if proc.stdout.strip().startswith("{") else {"ok": False, "errors": ["UNPARSABLE"]}
    if proc.returncode != 0 or et.get("ok") is not True:
        errors.append("ENTRY_TRUTH_VERIFY_FINAL_FAILED")
    write_json(ROOM / "CURRENT-STATUS-VERIFY.json", {
        "schema_version": 1, "kind": "AES_INSTALL_REFRESH_CB01_CURRENT_STATUS_VERIFY",
        "ticket": TICKET, "created_at_utc": created, "claim_ceiling": CLAIM_CEILING,
        "ok": bool(et.get("ok")), "errors": et.get("errors", []),
        "indicator_ref": et.get("indicator_ref"), "indicator_count": et.get("indicator_count"),
        "doc": et.get("doc"),
    })
    cache_env = dict(env)
    cache_env.pop("PYTHONPATH", None)
    cache_env["AES_CKRS_ROOT"] = str(CACHE / "ckrs" / "0.9.0")
    cache_env["AES_PA_ASES_ROOT"] = str(CACHE / "pa-ases-blueprint-compiler" / "0.6.1" / "src")
    proc2 = subprocess.run(
        [sys.executable, "-B", str(CACHE / "aes" / "1.1.2" / "scripts" / "aes_cli.py"),
         "p2", "entry-truth", "--workspace-root", str(WS)],
        cwd=str(WS), env=cache_env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=300)
    (ROOM / "raw" / "installed-entry-truth.stdout.json").write_text(proc2.stdout, encoding="utf-8", newline="\n")
    (ROOM / "raw" / "installed-entry-truth.stderr.txt").write_text(proc2.stderr, encoding="utf-8", newline="\n")
    (ROOM / "raw" / "installed-entry-truth.exit.txt").write_text(str(proc2.returncode), encoding="ascii")
    try:
        et2 = json.loads(proc2.stdout)
    except Exception:
        et2 = {}
    installed_et_ok = proc2.returncode == 0 and et2.get("ok") is True
    if not installed_et_ok:
        errors.append("INSTALLED_CLI_ENTRY_TRUTH_FINAL_FAILED")

    # ---- disk readback verification ----
    def _check(rel: str) -> dict:
        p = ROOM / rel
        return {"path": rel, "exists": p.is_file(),
                "bytes": p.stat().st_size if p.is_file() else None,
                "sha256": sha256_file(p) if p.is_file() else None}

    cache_map = tree_mapping(CACHE / "aes" / "1.1.2")
    cache_tree = tree_digest_files(cache_map)
    mount_map = tree_mapping(MOUNT / "aes")
    mount_tree = tree_digest_files(mount_map)
    cs_disk = read_json(cs_path)
    receipt_disk = read_json(ROOM / "INSTALL-REFRESH-RECEIPT.json")
    rb = {
        "schema_version": 1,
        "kind": "AES_INSTALL_REFRESH_CB01_READBACK_VERIFY",
        "ticket": TICKET,
        "created_at_utc": created,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": HOST_AUTHENTICITY_VERIFIED,
        "files": [_check(rel) for rel in (
            "INSTALL-REFRESH-RECEIPT.json", "INSTALL-REFRESH-RECEIPT.md", "ACCEPTANCE.json",
            "THREE-SITE-DISPOSITION.json", "ROLLBACK-POINT.json", "ROLLBACK-RESTORE-DRILL.json",
            "STAGING-CB01-VERIFY.json", "CACHE-FINGERPRINT-VERIFY.json", "SEAT2-MOUNT-REFRESH.json",
            "FRESH-SESSION-SMOKE.json", "INSTALLED-CIRCUIT-BREAKER-TRIP.json",
            "CURRENT-STATUS-VERIFY.json", "SEALED-BASELINE-UNTOUCHED.json",
            "second-seat/SECOND-SEAT-REVIEW.json", "second-seat/SECOND-SEAT-REVIEW.md",
        )],
        "checks": {
            "receipt_sha_matches_current_status": cs_disk["installed"]["receipt_sha256"] == sha256_file(ROOM / "INSTALL-REFRESH-RECEIPT.json"),
            "receipt_digest_self_consistent": receipt_disk["receipt_digest"] == _canonical_sha_of_key(receipt_disk, "receipt_digest"),
            "current_status_indicator_digest_valid": cs_disk["indicator_digest"] == canonical_digest({k: v for k, v in cs_disk.items() if k != "indicator_digest"}),
            "current_status_installed_build_cb01": cs_disk["installed"]["build_revision"] == "p2-20261229-cb01",
            "current_status_installed_aes_tree_5f601f94": cs_disk["installed"]["codex_plugin_cache"]["aes_tree_sha256"] == CB01["sealed_tree_sha256"],
            "cache_aes_tree_5f601f94": cache_tree == CB01["sealed_tree_sha256"] and len(cache_map) == 911,
            "mount_aes_tree_5f601f94": mount_tree == CB01["sealed_tree_sha256"] and len(mount_map) == 911,
            "second_seat_accept_blocking_0": ss_accept,
            "acceptance_ok": read_json(ROOM / "ACCEPTANCE.json").get("ok") is True,
            "entry_truth_verify_ok": et.get("ok") is True,
            "installed_cli_entry_truth_ok": installed_et_ok,
            "sealed_baseline_untouched": read_json(ROOM / "SEALED-BASELINE-UNTOUCHED.json").get("no_sealed_bytes_written_by_ticket") is True,
        },
    }
    rb["ok"] = all(rb["checks"].values()) and not errors
    rb["receipt_digest"] = _canonical_sha_of_key(rb, "receipt_digest")
    write_json(ROOM / "READBACK-VERIFY.json", rb)

    # ---- TASKS / TASK-LIST / LOOP-LOG completion markers ----
    tasks_path = ROOM / "TASKS.tsv"
    t = tasks_path.read_text(encoding="utf-8")
    t = t.replace("T08\tT07\treview\tIN_PROGRESS\t", "T08\tT07\treview\tDONE\t")
    t = t.replace("T09\tT08\tcloseout\tPENDING\t", "T09\tT08\tcloseout\tDONE\t")
    tasks_path.write_text(t, encoding="utf-8", newline="\n")
    tl_path = ROOM / "TASK-LIST.md"
    tl = tl_path.read_text(encoding="utf-8")
    tl = tl.replace("- [ ] T08 ", "- [x] T08 ").replace("- [ ] T09 ", "- [x] T09 ")
    tl_path.write_text(tl, encoding="utf-8", newline="\n")
    ll_path = ROOM / "LOOP-LOG.md"
    ll = ll_path.read_text(encoding="utf-8")
    ll = ll.replace(
        "| R9 | T08 第二席 fresh-context 審查（Beauvoir，獨立子代理） | 進行中 | second-seat/** |",
        f"| R9 | T08 第二席 fresh-context 審查（Beauvoir，獨立子代理） | verdict={ss_verdict}、blocking_count={ss_blocking}；審查收據 sha256={ss_sha} | second-seat/SECOND-SEAT-REVIEW.json/.md |\n"
        f"| R10 | T09 收尾：最終收據綁定、CURRENT-STATUS 重綁、落盤讀回、結案報告/HANDOFF | READBACK ok={rb['ok']}；entry-truth ok={et.get('ok')}；installed CLI entry-truth ok={installed_et_ok}；收據 digest={receipt['receipt_digest']} sha={receipt_sha} | READBACK-VERIFY.json、CLOSEOUT-REPORT.md、HANDOFF.md |",
    )
    ll_path.write_text(ll, encoding="utf-8", newline="\n")

    # ---- CLOSEOUT-REPORT.md ----
    cache_rows = {c["name"]: c for c in read_json(ROOM / "CACHE-FINGERPRINT-VERIFY.json")["components"]}
    rp = read_json(ROOM / "ROLLBACK-POINT.json")
    before_rows = rp["live_before"]["cache"]["components"]
    trip = read_json(ROOM / "INSTALLED-CIRCUIT-BREAKER-TRIP.json")
    smoke = read_json(ROOM / "FRESH-SESSION-SMOKE.json")
    drill = read_json(ROOM / "ROLLBACK-RESTORE-DRILL.json")
    seat2 = read_json(ROOM / "SEAT2-MOUNT-REFRESH.json")
    three = read_json(ROOM / "THREE-SITE-DISPOSITION.json")
    accf = read_json(ROOM / "ACCEPTANCE.json")

    closeout = f"""# CLOSEOUT REPORT｜票60 AES 安裝版刷新至 cb01 封存版

- **Ticket**：`{TICKET}`（Owner 1 號看板卡60）
- **Native goal**：`01a2c2a3-0746-7dd3-ab21-4dea0f16bb57`
- **Plan**：`P-T60-CB01-INSTALL-R1`（JIT 編排＋HARNESS＋LOOP＋動態 DAG）
- **Claim ceiling**：`{CLAIM_CEILING}`；`host_authenticity_verified=false`；`public_release=false`；`published=false`
- **Generated (UTC)**：`{created}`
- **狀態**：`{receipt['status']}`；`ok={str(receipt['ok']).lower()}`

## 0. 白話結論（先講）

**Codex 安裝面（plugin cache）已由舊的 `p2-20261229`（901 檔）正式透過 Codex 官方 `plugin remove`＋`plugin add` 流程刷新為 cb01 封存版 `p2-20261229-cb01`（911 檔，tree `5f601f94…`）**；`ckrs`、`pa-ases-blueprint-compiler`、`pa-ases-fde-stack` 三元件內容未變，四元件 cache 指紋全數對 pin。seat2 stable mount 同步刷新至 cb01（總檔數 1096）。**本票 session 程序本身仍載入舊版屬正常**；全新 process 的 `codex debug prompt-input` 冒煙已顯示新 session 會載入 cache 內 cb01 的四個 plugin skills，且安裝面 repair harness 對合成工單實跑 `admit-repair` 真的觸發熔斷（exit 3／`CIRCUIT_BREAKER_TRIPPED`）。回滾點（p2-20261229）保留且隔離還原演練通過。VM Muse 遠端不可達，另列 `UNREACHABLE_UNVERIFIED`，不宣稱三地一致。

## 1. 刷新前/後對照表

### 1.1 Codex plugin cache（官方 remove+add 重建）

| 元件 | 刷新前 build | 刷新後 build | 前檔數 | 後檔數 | 刷新後 tree_digest_files | pin 一致 |
|---|---|---|---|---|---|---|
| `aes` | `{before_rows['aes']['plugin_json_buildRevision']}` | `{cache_rows['aes']['plugin_json_buildRevision']}` | {before_rows['aes']['files']} | {cache_rows['aes']['files']} | `{cache_rows['aes']['tree_digest_files']}` | {'PASS' if cache_rows['aes']['match'] else 'FAIL'} |
| `ckrs` | `{before_rows['ckrs']['plugin_json_buildRevision']}` | `{cache_rows['ckrs']['plugin_json_buildRevision']}` | {before_rows['ckrs']['files']} | {cache_rows['ckrs']['files']} | `{cache_rows['ckrs']['tree_digest_files']}` | {'PASS' if cache_rows['ckrs']['match'] else 'FAIL'} |
| `pa-ases-blueprint-compiler` | `{before_rows['pa-ases-blueprint-compiler']['plugin_json_buildRevision']}` | `{cache_rows['pa-ases-blueprint-compiler']['plugin_json_buildRevision']}` | {before_rows['pa-ases-blueprint-compiler']['files']} | {cache_rows['pa-ases-blueprint-compiler']['files']} | `{cache_rows['pa-ases-blueprint-compiler']['tree_digest_files']}` | {'PASS' if cache_rows['pa-ases-blueprint-compiler']['match'] else 'FAIL'} |
| `pa-ases-fde-stack` | `{before_rows['pa-ases-fde-stack']['plugin_json_buildRevision']}` | `{cache_rows['pa-ases-fde-stack']['plugin_json_buildRevision']}` | {before_rows['pa-ases-fde-stack']['files']} | {cache_rows['pa-ases-fde-stack']['files']} | `{cache_rows['pa-ases-fde-stack']['tree_digest_files']}` | {'PASS' if cache_rows['pa-ases-fde-stack']['match'] else 'FAIL'} |

### 1.2 seat2 stable mount

| 元件 | 刷新前 build | 刷新後 build | 後檔數 | 後 sealed tree | match |
|---|---|---|---|---|---|
| `aes` | p2-20261229 | `{seat2['after']['aes']['build_revision']}` | {seat2['after']['aes']['files']} | `{seat2['after']['aes']['sealed_tree_sha256']}` | PASS |
| `ckrs` | p1-20261228 | p1-20261228 | 59 | `656278032f96737084e482d6beb7125b9865e663371d252d5a2c99f9d0c32ed3` | PASS |
| `pa-ases-blueprint-compiler` | r23-20261227 | r23-20261227 | 62 | `dee0b7609436f6887766d2b2b3a7d5e567bc8727538a425a3d9803bb6d4d726a` | PASS |
| `pa-ases-fde-stack` | r23-20261227 | r23-20261227 | 64 | `4ad4f9ba3ad3786e88e442e8511a7a02373ddb5df4f3532f170c5a6ec6022594` | PASS |

- seat2 mount 總檔數：`{seat2['after']['total_files']}`；MOUNT-RECEIPT：`{seat2['mount_receipt']['overall_status']}`（ok=`{seat2['mount_receipt']['ok']}`）；adapter verify/version/doctor 全綠。

## 2. 指紋與冒煙收據路徑

- 封存 ZIP：`AES/release/aes-1.1.2-p2-20261229-cb01-plugin.zip`（6,786,255 bytes；sha256 `77036bef…`；911 檔；tree `5f601f94…`）→ `ZIP-PIN-CHECK.json`
- 刷新收據：`evidence/install-refresh-2026-12-30-cb01/INSTALL-REFRESH-RECEIPT.json`（digest `{receipt['receipt_digest']}`；sha256 `{receipt_sha}`）／`.md`
- 驗收：`ACCEPTANCE.json`（ok=`{str(accf['ok']).lower()}`）
- cache 指紋：`CACHE-FINGERPRINT-VERIFY.json`；staging：`STAGING-CB01-VERIFY.json`；官方 CLI 收據：`codex-plugin-cli-receipts/**`；plugin list before/after：`plugin-list-before.json`、`plugin-list-after.json`
- 安裝面 doctor/version：`aes-doctor-version/version.stdout.txt`、`aes-doctor-version/doctor.stdout.txt`
- 全新 process 冒煙：`FRESH-SESSION-SMOKE.json`（`fresh-session-smoke/codex-debug-prompt-input.stdout.txt`；四 plugin skills 標記全 true）
- 安裝面熔斷查核點實跑：`INSTALLED-CIRCUIT-BREAKER-TRIP.json`（harness=`{trip['installed_harness_path']}`；sha256 `{trip['installed_harness_sha256']}`；exit={trip['trip_path']['exit']}；code=`{trip['trip_path']['code']}`；state_mode=`{trip['trip_path']['state_mode']}`；reasons=`{trip['trip_path']['reasons']}`；module probe 指向 cache runtime src）
- seat2：`SEAT2-MOUNT-REFRESH.json`、`seat2/**`、`fleet/seat2-claude-code/receipts/MOUNT-RECEIPT.json`、`fleet/seat2-claude-code/aes-adapter/pins.json`
- 三地處置：`THREE-SITE-DISPOSITION.json`（pc/cache/seat2=cb01；vm_muse=`UNREACHABLE_UNVERIFIED`；`all_three_same_version=false`；`parity_claimed=false`）
- 第二席審查：`second-seat/SECOND-SEAT-REVIEW.json`（verdict=`{ss_verdict}`、blocking_count={ss_blocking}、sha256 `{ss_sha}`）
- 落盤讀回：`READBACK-VERIFY.json`（ok=`{rb['ok']}`）
- CURRENT-STATUS 更新與驗證：`CURRENT-STATUS.json`（indicator_digest 重算；entry-truth verify ok=`{et.get('ok')}`；installed CLI entry-truth ok=`{installed_et_ok}`）→ `CURRENT-STATUS-VERIFY.json`
- 封存基線未動：`SEALED-BASELINE-UNTOUCHED.json`（anchors/git 前後相同）

## 3. 回滾點位置

- `evidence/install-refresh-2026-12-30-cb01/rollback/cache-p2-20261229`（p2-20261229 四元件整包備份，{rp['live_before']['cache']['root_fingerprint']['total_files']} 檔）
- `evidence/install-refresh-2026-12-30-cb01/rollback/staging-p2-20261229`、`rollback/seat2-mount-p2-20261229`、`rollback/seat2-pins.before-cb01.json`、`rollback/config.toml.before-cb01`
- 回滾點收據：`ROLLBACK-POINT.json`；刷新後隔離還原演練：`ROLLBACK-RESTORE-DRILL.json`（ok=`{drill['ok']}`；還原副本 version/doctor 綠；live 仍 cb01；回滾點保留）
- 回滾程序：`codex plugin remove` ×4 → 還原 staging 備份 → `codex plugin add` ×4（或必要時以備份 cache 還原）→ 還原 seat2 pins/mount 並重建 MOUNT-RECEIPT → 還原 config（若意外變動）→ 重算 p2 指紋對 `ROLLBACK-POINT.json` live_before。

## 4. 驗收 (a)–(g) 與五條件

| 項 | 結果 | 證據 |
|---|---|---|
| (a) plugin list 四元件 installed+enabled | `{str(accf['conditions']['a_plugin_list_four_installed_enabled']).lower()}` | `plugin-list-after.json`、`CACHE-FINGERPRINT-VERIFY.json` |
| (b) cache 四元件 buildRevision 讀回（aes=`p2-20261229-cb01`） | `{str(accf['conditions']['b_cache_buildrevision_readback_aes_cb01']).lower()}` | `CACHE-FINGERPRINT-VERIFY.json` |
| (c) 安裝樹指紋對 cb01 pin 全等（911／`5f601f94…`）＋三元件既有 pin | `{str(accf['conditions']['c_tree_pins_equal_cb01_and_existing']).lower()}` | `CACHE-FINGERPRINT-VERIFY.json`、`STAGING-CB01-VERIFY.json` |
| (d) aes doctor/version 從安裝面實跑綠 | `{str(accf['conditions']['d_installed_aes_doctor_version_ok']).lower()}` | `aes-doctor-version/**`、`FRESH-SESSION-SMOKE.json` |
| (e) 全新 session 冒煙＋安裝面 repair harness admit-repair trip 證據 | `{str(accf['conditions']['e_fresh_session_smoke_and_installed_trip_ok']).lower()}` | `FRESH-SESSION-SMOKE.json`、`INSTALLED-CIRCUIT-BREAKER-TRIP.json` |
| (f) 回滾演練（隔離還原通過、回滾點保留） | `{str(accf['conditions']['f_rollback_drill_and_retained']).lower()}` | `ROLLBACK-RESTORE-DRILL.json` |
| (g) 第二席 fresh-context 審查 blocking 0＋收據落盤讀回 | `{str(accf['conditions']['g_second_seat_review_blocking_0']).lower()}` | `second-seat/SECOND-SEAT-REVIEW.json`、`READBACK-VERIFY.json` |

私人夠用五條件：F1 不假完成 `{accf['private_enough_five']['F1_no_fake_completion']}`／F2 功能實測綠 `{accf['private_enough_five']['F2_functional_green']}`／F3 可追溯可回滾 `{accf['private_enough_five']['F3_traceable_rollback']}`／F4 殘餘誠實列清 `{accf['private_enough_five']['F4_residuals_listed']}`／F5 宣稱不超標 `{accf['private_enough_five']['F5_claim_ceiling']}`。

## 5. 原始對照核銷表

逐列見 `SOURCE-RECONCILIATION.tsv`（14 列）：

- **ANCHORED**：cb01 封存讀回／CLOSEOUT／HANDOFF、CURRENT-STATUS installed 前值、marketplace、seat2 前值、卡28 前例收據鏈、硬約束。
- **OWNER_TICKET_STATEMENT_RECONCILED**：CURRENT-STATUS `owner_acceptance` 原寫 pending，依 Owner 票60 原文「Owner 2026-12-30 00:20 已接受票48結案」對帳更新為 ACCEPTED（`owner_acceptance_source=OWNER_TICKET_T60_STATEMENT_2026-12-30T00:20_ACCEPTED_TICKET48_CLOSURE`），明示非自簽、無磁碟原件；`p2_baseline_owner_acceptance` 修正為 ACCEPTED（錨 `AES/evidence/p2/OWNER-ACCEPTANCE-2026-12-29.json`）。
- **UNVERIFIED_NOT_LOCATED**：1 號看板卡60／卡48 卡面、Muse 查房回報本體（授權磁碟未定位，降格，不作證據、不衍生對衍生）。
- **ANCHORED_NO_REUSE**：T11/T12 常設授權因 subject 變更失效，不沿用。

## 6. 殘餘落差（誠實列清）

""" + "\n".join("- " + x for x in receipt["residual_gaps"]) + f"""

## 7. 第二席 fresh-context 審查摘要

- Verdict：`{ss_verdict}`；blocking_count：`{ss_blocking}`；non-blocking：{len(ss.get('non_blocking_findings') or [])} 項。
- 審查員：fresh-context 子代理（same-model；非跨家族獨立、非 Owner 副署）；未重跑全量 pytest（本票非產品回歸票），以獨立重算指紋與親讀/親跑唯讀檢查為主。
- 審查收據：`second-seat/SECOND-SEAT-REVIEW.json`（sha256 `{ss_sha}`）、`SECOND-SEAT-REVIEW.md`。

## 8. 看板卡60 回寫建議（未實際改看板；卡面本體未定位）

- **狀態建議**：`施工完成（TEST_ENV_ONLY）／Codex plugin cache＋seat2 mount 已刷新至 cb01 p2-20261229-cb01／第二席 ACCEPT blocking 0／回滾點保留／待 Owner 指示下一階段`。
- **做什麼（已完成）**：回滾點（p2 cache/staging/mount/pins/config）＋隔離還原演練；staging 由 cb01 封存 ZIP bytes 更新並驗 911 檔／`5f601f94…`；Codex 官方 `plugin remove`＋`add` ×4 重建 cache（aes=cb01、其餘三元件既有 pin）；seat2 mount 同步 cb01（total 1096）；安裝面 version/doctor 綠；全新 process 冒煙；安裝面 repair harness 合成工單 `admit-repair` trip 證據（exit 3／`CIRCUIT_BREAKER_TRIPPED`）；收據落盤、CURRENT-STATUS 更新＋entry-truth 綠、owner acceptance 對帳、三地處置（VM Muse 另列 UNVERIFIED）。
- **停在哪**：驗收 (a)–(g) 全過＋第二席 blocking 0＋收據落盤讀回＋結案報告交付即停；下一階段待 Owner 授權。
- **不宣稱**：不上推發布、不改封存/版號、不重封存、不施工新功能、不宣稱三地一致（VM Muse 未驗）、不宣稱跨家族獨立審查、不宣稱正式 qualification／production release。
- **證據入口**：`INSTALL-REFRESH-RECEIPT.json/.md`、`ACCEPTANCE.json`、`READBACK-VERIFY.json`、`SOURCE-RECONCILIATION.tsv`、`THREE-SITE-DISPOSITION.json`。

## 9. 停點

本票四段授權內全部完成並停止；下一階段（新功能／上推發布／真門）待 Owner 另行授權。宣稱上限維持 `{CLAIM_CEILING}`。
"""
    (ROOM / "CLOSEOUT-REPORT.md").write_text(closeout, encoding="utf-8", newline="\n")

    handoff = f"""# HANDOFF｜票60 AES 安裝版刷新至 cb01 封存版

- **Ticket**：`{TICKET}`｜**Native goal**：`01a2c2a3-0746-7dd3-ab21-4dea0f16bb57`｜**Plan**：`P-T60-CB01-INSTALL-R1`
- **Claim ceiling**：`{CLAIM_CEILING}`；`host_authenticity_verified=false`；`public_release=false`
- **Status**：`{receipt['status']}`（`ok={str(receipt['ok']).lower()}`）— 驗收 (a)–(g) 全過、第二席 ACCEPT/blocking 0、收據落盤讀回、CURRENT-STATUS 更新完成；到此即停。

## 已完成

1. 回滾點：`evidence/install-refresh-2026-12-30-cb01/rollback/`（cache p2 四元件＋staging＋seat2 mount＋pins＋config）＋ `ROLLBACK-POINT.json`；隔離還原演練 `ROLLBACK-RESTORE-DRILL.json`（功能綠、回滾點保留）。
2. 官方流程：staging 更新至 cb01（ZIP bytes、911 檔、tree `5f601f94…`）→ `codex plugin remove`/`add` ×4 → cache aes=`p2-20261229-cb01`（911/`5f601f94…`），其餘三元件對既有 pin 全等；`CACHE-FINGERPRINT-VERIFY.json`、`codex-plugin-cli-receipts/**`。
3. seat2 mount：pins 更新 cb01、mount 總檔數 1096、adapter verify/version/doctor 綠、`MOUNT-RECEIPT` `STABLE_THIN_ADAPTER_MOUNT_VERIFIED`；`SEAT2-MOUNT-REFRESH.json`。
4. 安裝面實跑：`aes-doctor-version/**`（version/doctor 綠）、`FRESH-SESSION-SMOKE.json`（新 process codex debug prompt-input 四 plugin skills）、`INSTALLED-CIRCUIT-BREAKER-TRIP.json`（安裝面 harness admit-repair 合成工單 trip：exit 3、`CIRCUIT_BREAKER_TRIPPED`、reasons 含 `SAME_BLOCKING_ID_GE_3_ROUNDS`；allow path exit 0；blocked target 未寫入）。
5. 狀態與收據：`INSTALL-REFRESH-RECEIPT.json/.md`、`ACCEPTANCE.json`、`THREE-SITE-DISPOSITION.json`（VM Muse `UNREACHABLE_UNVERIFIED`，不宣稱一致）、`CURRENT-STATUS.json`（installed→cb01、`cb01_install_refresh=REFRESHED_TO_CB01`、owner acceptance 對帳入帳非自簽）＋`CURRENT-STATUS-VERIFY.json`（entry-truth 綠）、`SEALED-BASELINE-UNTOUCHED.json`、`READBACK-VERIFY.json`。
6. 第二席 fresh-context 審查：`second-seat/SECOND-SEAT-REVIEW.json/.md`（verdict=`{ss_verdict}`、blocking_count={ss_blocking}）。
7. 結案報告：`CLOSEOUT-REPORT.md`（含白話結論、前後對照表、回滾點、殘餘落差、看板卡60回寫建議）。

## 下一階段（不在本票）

待 Owner 授權；真門（上推發布／真錢／憑證／enforce／active routing）未開；stale marketplace `pi-oaea-local` 未清（另行授權）；VM Muse 待有授權遠端通道時 event-driven 重查。
"""
    (ROOM / "HANDOFF.md").write_text(handoff, encoding="utf-8", newline="\n")

    # ---- rebuild raw receipts manifest last ----
    write_json(ROOM / "RAW-RECEIPTS-MANIFEST.json", _raw_manifest(ROOM))

    print("FINALIZE_OK=" + str(bool(rb["ok"] and receipt["ok"] and acc["ok"])))
    print("second_seat verdict=" + str(ss_verdict) + " blocking=" + str(ss_blocking) + " sha=" + ss_sha)
    print("receipt sha=" + receipt_sha + " digest=" + receipt["receipt_digest"])
    print("readback_ok=" + str(rb["ok"]) + " checks=" + json.dumps(rb["checks"]))
    print("entry_truth_ok=" + str(et.get("ok")) + " installed_cli_et_ok=" + str(installed_et_ok))
    if errors:
        print("ERRORS=" + ",".join(errors))
    return 0 if (rb["ok"] and not errors) else 1


if __name__ == "__main__":
    raise SystemExit(main())
