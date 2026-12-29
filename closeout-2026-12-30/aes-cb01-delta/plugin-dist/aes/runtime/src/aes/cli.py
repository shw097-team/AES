"""AES command line interface (stdlib argparse; JSON receipts)."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from . import AMBP_REVISION, PROFILE_NAME, PRODUCT_NAME, __version__
from . import (evidence, orchestration, ckrs_bridge, ckrs_v050_bridge,
               paases_bridge, host_adapter, plan_registry, orchestrator,
               delegation, research_adapter, paases_evidence, effects_v2)
from .orchestration import AESError
from .round_guard import GuardError, RoundGuard


class _JsonArgumentParser(argparse.ArgumentParser):
    """argparse errors are emitted as JSON (exit 2), never raw usage text."""

    def error(self, message):
        _print({"ok": False, "error": {"code": "BAD_ARGUMENTS", "message": message}})
        raise SystemExit(2)


def _split_dep_list(value) -> list[str]:
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip() and str(v).strip() != "-"]
    return [v.strip() for v in re.split(r"[,;]", str(value or ""))
            if v.strip() and v.strip() != "-"]


def _tasks_from_dag(doc) -> dict:
    """Accept canonical sources.json (dag list), {"tasks": {...}}, list or task map."""
    if isinstance(doc, dict) and isinstance(doc.get("tasks"), dict):
        return {str(k): {"depends_on": _split_dep_list(v.get("depends_on", []))}
                for k, v in doc["tasks"].items() if isinstance(v, dict)}
    rows = None
    if isinstance(doc, dict) and isinstance(doc.get("dag"), list):
        rows = doc["dag"]
    elif isinstance(doc, list):
        rows = doc
    if rows is not None:
        out = {}
        for r in rows:
            if isinstance(r, dict) and (r.get("task_id") or r.get("id")):
                out[str(r.get("task_id") or r.get("id"))] = {
                    "depends_on": _split_dep_list(r.get("depends_on", ""))}
        return out
    if isinstance(doc, dict):
        return {str(k): {"depends_on": _split_dep_list(v.get("depends_on", []) if isinstance(v, dict) else [])}
                for k, v in doc.items()}
    return {}


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _print(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def _read_json(path: str):
    p = Path(path)
    if not p.is_file():
        raise AESError("FILE_MISSING", f"檔案不存在：{path}")
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise AESError("JSON_INVALID", f"{path}: {exc}") from exc


def _write_out(obj, out: str | None):
    if out:
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


KNOWN_COMPATIBLE_CKRS_TREES = {
    # historical remote CKRS 0.5.0 build observed in plugin cache (kept as known-compatible only if version matches)
    "b5a4a6a76879428db96eade135d549db1b48099142bd1b8b840dacc1594feecf",
}


def _check_live_ckrs(plugin_root: str | Path, profile: dict) -> dict:
    """Run the official CKRS CLI read-only and compare pinned identity.

    This is an observable CLI/version/tree check, not a cryptographic plugin
    attestation.  AES never imports CKRS.
    """
    root = Path(plugin_root).resolve()
    script = root / "scripts" / "ckrs.py"
    if not script.is_file():
        return {"ok": False, "status": "CLI_MISSING", "error": f"missing {script}"}
    try:
        proc = subprocess.run(
            [sys.executable, "-B", str(script), "version"],
            cwd=str(root), capture_output=True, text=True, timeout=20,
            encoding="utf-8", errors="replace",
        )
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "status": "CLI_ERROR", "error": str(exc)}
    if proc.returncode != 0:
        return {"ok": False, "status": "CLI_EXIT_NONZERO", "exit": proc.returncode,
                "stderr": proc.stderr[-500:]}
    try:
        observed = json.loads(proc.stdout)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "status": "CLI_JSON_INVALID", "error": str(exc)}
    if not isinstance(observed, dict):
        return {"ok": False, "status": "CLI_JSON_INVALID", "error": "version output must be a JSON object"}
    pin = profile.get("ckrs_product_pin") if isinstance(profile.get("ckrs_product_pin"), dict) else {}
    expected_version = pin.get("version") or (profile.get("plugin_bindings") or {}).get("ckrs")
    expected_tree = pin.get("tree_sha256") or profile.get("ckrs_plugin_tree_sha256")
    expected_lf_tree = (profile.get("ckrs_plugin_tree_lf_sha256")
                        or pin.get("lf_tree_sha256"))
    obs_tree = observed.get("plugin_tree_sha256")
    same_identity = (
        observed.get("name") == "ckrs"
        and observed.get("version") == expected_version
        and observed.get("runtime_dependency_on_pa_ases") is False
    )
    exact_tree = expected_tree is not None and obs_tree == expected_tree
    lf_tree = expected_lf_tree is not None and obs_tree == expected_lf_tree
    verified = bool(same_identity and (exact_tree or lf_tree))
    compatible = (not verified and expected_tree is not None
                  and observed.get("name") == "ckrs"
                  and observed.get("version") == expected_version
                  and obs_tree in KNOWN_COMPATIBLE_CKRS_TREES
                  and observed.get("runtime_dependency_on_pa_ases") is False)
    return {
        "ok": bool(verified or compatible),
        "status": ("VERIFIED_READBACK" if verified else
                   "VERIFIED_READBACK_COMPATIBLE_TREE" if compatible else "BINDING_MISMATCH"),
        "tree_variant": (None if verified and exact_tree else
                         "LF_NORMALIZED_OFFICIAL_ZIP" if verified and lf_tree else
                         "KNOWN_COMPATIBLE_0_5_0_BUILD" if compatible else "UNKNOWN"),
        "obs_version": observed.get("version"),
        "obs_plugin_tree_sha256": observed.get("plugin_tree_sha256"),
        "expected_version": expected_version,
        "expected_plugin_tree_sha256": expected_tree,
        "expected_plugin_tree_lf_sha256": expected_lf_tree,
        "runtime_dependency_on_pa_ases": observed.get("runtime_dependency_on_pa_ases"),
        "basis": "CLI_VERSION_AND_TREE_READBACK_NOT_ATTESTATION",
    }


def build_parser() -> argparse.ArgumentParser:
    ap = _JsonArgumentParser(prog="aes", description="AES — Agentic Engineering Stack CLI")
    ap.add_argument("--version", action="version", version=f"aes {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("version", help="版本、AMBP revision、profile")

    runp = sub.add_parser("run", help="r23 單一 goal→成品入口（真宿主 rollout、oracle、diff）")
    runp.add_argument("--goal", required=True,
                      help="自然語言 goal 或 @檔路徑")
    runp.add_argument("--workspace", default=None,
                      help="被操作的暫存工作區（預設目前目錄）")
    runp.add_argument("--out", default=None,
                      help="本次 run 輸出目錄（預設 AES/construction/runs/<timestamp>）")
    runp.add_argument("--oracle", required=True,
                      help="施工前凍結的 oracle JSON 檔")
    runp.add_argument("--protected-root", default=None,
                      help="Main 無寫權的受保護 oracle/rollout 儲存根")
    runp.add_argument("--timeout", type=float, default=900.0)

    r23p = sub.add_parser("r23", help="r23 P0 closure 指令")
    r23sub = r23p.add_subparsers(dest="r23_cmd", required=True)
    for name in ("registry", "validate", "intent-constitution",
                 "effect-chain-verify", "run-verify", "role-audit",
                 "delivery-manifest"):
        sp = r23sub.add_parser(name)
        if name == "registry":
            sp.add_argument("--out", default=None)
        elif name == "validate":
            sp.add_argument("--require-review", action="store_true",
                            help="compatibility flag; closure validation requires signed review by default")
            sp.add_argument("--structural-only", action="store_true",
                            help="explicit non-closure structural check")
        elif name == "intent-constitution":
            sp.add_argument("--out", default=None)
        elif name == "effect-chain-verify":
            sp.add_argument("--state", required=True)
            sp.add_argument("--mission", required=True)
        elif name == "run-verify":
            sp.add_argument("--run", required=True)
        elif name == "role-audit":
            sp.add_argument("--agents-dir", default=None)
        elif name == "delivery-manifest":
            sp.add_argument("--out", default=None)
            sp.add_argument("--verify", default=None)
            sp.add_argument("--workspace", default=None)
    rv = r23sub.add_parser("review-verify")
    rv.add_argument("--r1", required=True)
    rv.add_argument("--r2", required=True)
    rv.add_argument("--trust-store", required=True)
    rv.add_argument("--pinned-digest", required=True)
    rv.add_argument("--subject-digest", required=True)
    rv.add_argument("--tree-digest", default=None)
    rv.add_argument("--file-count", type=int, default=None)
    rv.add_argument("--allow-unprotected-test-store", action="store_true")
    bpg_p = r23sub.add_parser("baseline-patch-gate",
                              help="卡21 mechanical baseline patch rule gate")
    bpg_p.add_argument("--input", required=True, help="patch plan JSON")
    bpg_p.add_argument("--root", default=None, help="AES root (default repo root)")
    bpg_p.add_argument("--out", default=None)

    # WP-PEV3 P1 additive commands (all read/write only existing canonical
    # artifacts; no new runtime/scheduler/DB).
    ts_p = r23sub.add_parser("touch-surface")
    ts_p.add_argument("--base", default="HEAD~1")
    ts_p.add_argument("--head", default="HEAD")
    ts_p.add_argument("--out", default=None)
    ts_v = r23sub.add_parser("touch-verify")
    ts_v.add_argument("--manifest", required=True)
    ts_v.add_argument("--check-worktree", action="store_true")
    rs_p = r23sub.add_parser("residual-summary")
    rs_p.add_argument("--ledger", default=None)
    rs_p.add_argument("--now", default=None)
    rp_p = r23sub.add_parser("residual-preflight")
    rp_p.add_argument("--ledger", default=None)
    rp_p.add_argument("--now", default=None)
    rp_p.add_argument("--scope", default=None)
    rp_p.add_argument("--subject", default=None)
    rp_p.add_argument("--trigger", action="append", default=[])
    ra_p = r23sub.add_parser("release-action")
    ra_p.add_argument("--input", required=True)
    fg_p = r23sub.add_parser("four-gates")
    fg_p.add_argument("--gate", choices=["R", "A", "I", "V"], required=True)
    fg_p.add_argument("--input", required=True)
    ar_p = r23sub.add_parser("ambp-r23")
    ar_p.add_argument("--write", action="store_true")
    ar_p.add_argument("--validate", action="store_true")
    bc_p = r23sub.add_parser("budget-calibration")
    bc_p.add_argument("--write", action="store_true")
    tr_p = r23sub.add_parser("transition-points")
    tr_p.add_argument("--manifest", default=None)
    cs_p = r23sub.add_parser("countersign-check")
    cs_p.add_argument("--input", required=True)
    tr_pre = r23sub.add_parser("trust-preflight")
    tr_pre.add_argument("--freeze", default=None)
    tr_pre.add_argument("--trust-store", default=None)
    tr_pre.add_argument("--trust-digest", default=None)
    tr_pre.add_argument("--subject-digest", default=None)

    bsp = sub.add_parser(
        "bootstrap-reviewers",
        help="P0-8 reviewer 閘門本機佈建（單次 UAC 提權；冪等；--remove 列出/移除）")
    bsp.add_argument("--workspace", default=None,
                     help="reviewer 唯讀的工作區路徑（預設自動偵測 AES workspace）")
    bsp.add_argument("--program-root", default=None,
                     help="受保護狀態根目錄（預設 %%ProgramData%%\\AES）")
    bsp.add_argument("--python", dest="python_exe", default=None,
                     help="reviewer 執行 review_runner 的 Python（預設自動偵測）")
    bsp.add_argument("--codex-exe", default=None,
                     help="受保護 Appx codex.exe 路徑（預設自動偵測）")
    bsp.add_argument("--codex-exe-sha256", default=None,
                     help="codex.exe 釘選 SHA-256（預設由所選檔案計算）")
    bsp.add_argument("--out", default=None, help="結果 JSON 路徑（預設 ProgramData 受保護 audit 目錄）")
    bsp.add_argument("--dry-run", action="store_true",
                     help="只解析參數並輸出冪等計畫，不提權、不改 OS 狀態")
    bsp.add_argument("--remove", action="store_true",
                     help="移除模式：先列出將刪除的帳號/排程/信任目錄（不提權刪除）")
    bsp.add_argument("--confirm-remove", action="store_true",
                     help="與 --remove 併用且經 Owner 核准：提權執行移除")
    bsp.add_argument("--timeout", type=float, default=1800.0)

    regp = sub.add_parser("registry", help="由程式生成 component registry 與孤兒數")
    regp.add_argument("--out", default=None)

    # AMBP r21 construction commands (WP-04B / WP-PP-12): one stable,
    # self-explaining entry point backed by the registry in r21.cli_contract.
    r21p = sub.add_parser("r21", help="AMBP r21 施工命令（help/example/錯誤目錄/治理控制面）")
    r21p.add_argument("--workspace", default=".", help="命令工作區（預設目前目錄）")
    r21p.add_argument(
        "r21_command",
        choices=[
            "help", "claim-verify", "finding-reconcile", "loop-step",
            "hygiene-plan", "governance-classify",
        ],
        help="r21 子命令；每個子命令均有 --help 與可複製 example",
    )
    r21p.add_argument("r21_args", nargs=argparse.REMAINDER,
                      help="傳給 r21 子命令的參數")

    # AES P2 additive surface (Wave 0/3, AE-P2-01..04, P1 wiring).
    from .p2 import cli_catalog as _p2_catalog
    p2p = sub.add_parser("p2", help="AES P2 升級修補施工命令（範例／錯誤碼／安全閘門）")
    p2p.add_argument(
        "p2_command",
        choices=["help"] + sorted(_p2_catalog.P2_COMMANDS),
        help="P2 子命令；每個子命令均有 --help、最小範例與錯誤碼目錄",
    )
    p2p.add_argument("p2_args", nargs=argparse.REMAINDER,
                     help="傳給 p2 子命令的參數")

    pol = sub.add_parser("policy", help="Owner Policy Pack v1.0（PDP explain / Owner 白話報告）")
    polsub = pol.add_subparsers(dest="policy_cmd", required=True)
    pex = polsub.add_parser("explain", help="以 pinned policy 評估 facts 並輸出穩定 JSON explain")
    pex.add_argument("--facts", required=True, help="facts JSON 檔路徑")
    pex.add_argument("--policy", default=None,
                     help="可選：policy JSON；省略時載入 core/OWNER_POLICY.lock.json 指向的釘選正本")
    pex.add_argument("--mission-id", default="M-POLICY-CLI")
    pex.add_argument("--task-id", default="")
    pex.add_argument("--lane-id", default="")
    pex.add_argument("--step-id", default="")
    pex.add_argument("--seq", type=int, default=0)
    pex.add_argument("--prev-receipt-hash", default="0" * 64)
    pex.add_argument("--out", default=None)
    preport = polsub.add_parser("owner-report", help="輸出四類 Owner 例外卡片的單頁白話報告")
    preport.add_argument("--receipts", default=None,
                         help="可選：AES_POLICY_DECISION_V1 receipt JSON（單筆或陣列）")
    preport.add_argument("--closeout", default=None,
                         help="可選：policy closeout receipt JSON")
    preport.add_argument("--out", default=None)

    ps = sub.add_parser("profile", help="profile 查詢")
    psub = ps.add_subparsers(dest="profile_cmd", required=True)
    pshow = psub.add_parser("show", help="讀回 aes-joint profile")
    pshow.add_argument("--root", default=None)

    pd = sub.add_parser("doctor", help="唯讀自檢（profile、AMBP bundle）")
    pd.add_argument("--root", default=None)
    pd.add_argument("--ckrs-root", default=None,
                    help="可選：CKRS plugin 根目錄；唯讀跑 version 核對 lock-pinned version/tree")
    pd.add_argument("--intent-ledger", default=None,
                    help="可選：PA intent ledger JSON；驗證 intent_fidelity")
    pd.add_argument("--skip-reviewer-gate", action="store_true",
                    help="僅測試/實驗室：略過 P0-8 reviewer gate readiness 檢查（預設 fail-closed）")

    iv = sub.add_parser("intent-verify", help="驗證 PA intent ledger 與 Goal/Plan/Request 綁定")
    iv.add_argument("--ledger", required=True)
    iv.add_argument("--goal-card", default=None)
    iv.add_argument("--plan", default=None)
    iv.add_argument("--request", default=None)
    iv.add_argument("--out", default=None)

    hv = sub.add_parser("handoff-verify", help="驗證自足 HandoffIntentCapsule")
    hv.add_argument("--handoff", required=True)
    hv.add_argument("--ledger", default=None)
    hv.add_argument("--out", default=None)

    hp = sub.add_parser("host-probe", help="以工具清單探測宿主能力（非 host 認證）")
    src = hp.add_mutually_exclusive_group(required=True)
    src.add_argument("--tools-file")
    src.add_argument("--tools-json")
    hp.add_argument("--out")

    pl = sub.add_parser("plan", help="ExecPlan 驗證")
    plsub = pl.add_subparsers(dest="plan_cmd", required=True)
    pv = plsub.add_parser("validate", help="schema/依賴/循環/toposort/write_scope 驗證")
    pv.add_argument("--plan", required=True)
    pv.add_argument("--goal-card", default=None)
    pv.add_argument("--lenient", action="store_true")
    pv.add_argument("--root", default=None)
    pbind = plsub.add_parser("bind-goal", help="vNext：建立唯一 GoalBinding")
    pbind.add_argument("--state", required=True)
    pbind.add_argument("--goal-card", required=True)
    pbind.add_argument("--host-binding", default=None)
    pbind.add_argument("--goal-key", default=None)
    pbind.add_argument("--out", default=None)
    pimp = plsub.add_parser("import-native", help="vNext：GoalBinding + 初始 append-only PlanRevision")
    pimp.add_argument("--state", required=True)
    pimp.add_argument("--mission", required=True)
    pimp.add_argument("--goal-card", required=True)
    pimp.add_argument("--plan", required=True)
    pimp.add_argument("--host-binding", default=None)
    pimp.add_argument("--goal-key", default=None)
    pimp.add_argument("--out", default=None)
    prev = plsub.add_parser("revise", help="vNext：append-only PlanRevision CAS revise")
    prev.add_argument("--state", required=True)
    prev.add_argument("--plan-id", required=True)
    prev.add_argument("--expected-revision", type=int, required=True)
    prev.add_argument("--base-digest", required=True)
    prev.add_argument("--plan", required=True)
    prev.add_argument("--out", default=None)
    pact = plsub.add_parser("activate", help="vNext：啟用 DRAFT PlanRevision（僅在無其他 ACTIVE）")
    pact.add_argument("--state", required=True)
    pact.add_argument("--plan-id", required=True)
    pact.add_argument("--revision", type=int, default=None)
    pact.add_argument("--out", default=None)
    psup = plsub.add_parser("supersede", help="vNext：標記 PlanRevision SUPERSEDED")
    psup.add_argument("--state", required=True)
    psup.add_argument("--plan-id", required=True)
    psup.add_argument("--revision", type=int, required=True)
    psup.add_argument("--out", default=None)
    plist = plsub.add_parser("list", help="vNext：列出 PlanRevision lineage")
    plist.add_argument("--state", required=True)
    plist.add_argument("--plan-id", required=True)
    pcur = plsub.add_parser("current", help="vNext：讀回 mission 現行 ACTIVE PlanRevision")
    pcur.add_argument("--state", required=True)
    pcur.add_argument("--mission", required=True)

    host = sub.add_parser("host", help="vNext：Native Goal/Plan adapter")
    hostsub = host.add_subparsers(dest="host_cmd", required=True)
    hbind = hostsub.add_parser("bind-native", help="解析 raw export，產生 NativeBindingReceipt（只本機 TEST_ENV_ONLY）")
    hbind.add_argument("--raw", required=True)
    hbind.add_argument("--goal-card", default=None)
    hbind.add_argument("--plan", default=None)
    hbind.add_argument("--cooperative", action="store_true",
                       help="沒有 raw 檔時只產生 COOPERATIVE_OBSERVATION；不得進 strict")
    hbind.add_argument("--out", default=None)

    hexp = hostsub.add_parser("export-raw", help="候選：將 caller 提供的 Goal/Plan 投影為 raw export（需置於 AES_HOST_RAW_ROOT 才可 HOST_RAW_VERIFIED_LOCAL）")
    hexp.add_argument("--out", required=True)
    hexp.add_argument("--goal-ref", required=True)
    hexp.add_argument("--goal-digest", required=True)
    hexp.add_argument("--plan-ref", required=True)
    hexp.add_argument("--plan-digest", required=True)
    hexp.add_argument("--host-version", default="local-codex-export-1")

    ln = sub.add_parser("lanes", help="LaneMatrix 驗證（2–4 read-only、disjoint scope、worktree isolation）")
    lnsub = ln.add_subparsers(dest="lanes_cmd", required=True)
    lv = lnsub.add_parser("validate")
    lv.add_argument("--lanes", required=True)
    lv.add_argument("--ckrs-full", action="store_true")
    lv.add_argument("--root", default=None)

    act = sub.add_parser("activation", help="AES activation gate：驗 GoalCard/ExecPlan/LaneMatrix/HostReceipt/CKRS binding 並可登記單一 active Goal/Plan")
    actsub = act.add_subparsers(dest="activation_cmd", required=True)
    av = actsub.add_parser("validate", help="驗證 activation；--state 提供時寫入 SQLite（單一 active Goal/Plan + 衝突拒）")
    av.add_argument("--root", default=None)
    av.add_argument("--mode", required=True, choices=["M0", "M1", "M2", "M3", "M4"])
    av.add_argument("--goal-card", default=None)
    av.add_argument("--plan", default=None)
    av.add_argument("--host-receipt", default=None)
    av.add_argument("--ckrs-binding", default=None)
    av.add_argument("--ckrs-full", action="store_true",
                    help="要求 CKRS full；必須提供 bind-ckrs-v050 binding receipt")
    av.add_argument("--lanes", default=None, help="LaneMatrix JSON（list 或 {lanes:[...]}）")
    av.add_argument("--mission-id", default=None)
    av.add_argument("--state", default=None)
    av.add_argument("--out", default=None)

    orc = sub.add_parser("orchestrate", help="vNext：thin execution control plane")
    orcsub = orc.add_subparsers(dest="orchestrate_cmd", required=True)
    oa = orcsub.add_parser("activate")
    oa.add_argument("--state", required=True)
    oa.add_argument("--mission", required=True)
    oa.add_argument("--mode", required=True, choices=["M0", "M1", "M2", "M3", "M4"])
    oa.add_argument("--goal-binding", default=None)
    oa.add_argument("--plan", default=None)
    oa.add_argument("--lanes", required=True)
    oa.add_argument("--host-receipt", default=None)
    oa.add_argument("--ckrs-binding", default=None)
    oa.add_argument("--ckrs-full", action="store_true")
    oa.add_argument("--root", default=None)
    oa.add_argument("--out", default=None)
    on = orcsub.add_parser("next")
    on.add_argument("--state", required=True)
    on.add_argument("--mission", required=True)
    on.add_argument("--activation", default=None)
    on.add_argument("--expires-seconds", type=float, default=300.0)
    on.add_argument("--out", default=None)
    oe = orcsub.add_parser("record-event")
    oe.add_argument("--state", required=True)
    oe.add_argument("--ticket", required=True)
    oe.add_argument("--event", required=True)
    oe.add_argument("--raw", default=None)
    oe.add_argument("--out", default=None)
    og = orcsub.add_parser("grant")
    og.add_argument("--state", required=True)
    og.add_argument("--ticket", required=True)
    og.add_argument("--ttl-seconds", type=float, default=300.0)
    og.add_argument("--issuer", default="main")
    og.add_argument("--out", default=None)
    ov = orcsub.add_parser("verify-grant", help="每次執行前新鮮驗證 grant/lease/plan；DENY exit 2")
    ov.add_argument("--state", required=True)
    ov.add_argument("--grant", required=True)
    ov.add_argument("--task-id", required=True)
    ov.add_argument("--lane-id", required=True)
    ov.add_argument("--write-scope", action="append", required=True)
    ov.add_argument("--json", action="store_true")
    ov.add_argument("--out", default=None)
    orr = orcsub.add_parser("record-result")
    orr.add_argument("--state", required=True)
    orr.add_argument("--ticket", required=True)
    orr.add_argument("--raw-result", required=True)
    orr.add_argument("--effect-id", default=None)
    orr.add_argument("--attempt-id", default=None)
    orr.add_argument("--out", default=None)
    od = orcsub.add_parser("record-delegation")
    od.add_argument("--state", required=True)
    od.add_argument("--ticket", required=True)
    od.add_argument("--out", default=None)
    om = orcsub.add_parser("merge")
    om.add_argument("--state", required=True)
    om.add_argument("--delegation", required=True)
    om.add_argument("--merge-commit", required=True)
    om.add_argument("--out", default=None)
    ovac = orcsub.add_parser("verify-accept")
    ovac.add_argument("--state", required=True)
    ovac.add_argument("--acceptance", required=True)
    ovac.add_argument("--reviewer", default=None)
    ovac.add_argument("--out", default=None)
    ost = orcsub.add_parser("stop")
    ost.add_argument("--state", required=True)
    ost.add_argument("--mission", required=True)
    ost.add_argument("--reason", default="operator_stop")
    for name in ("effect-begin", "effect-complete", "effect-unknown",
                 "effect-reconcile", "effect-status"):
        epar = orcsub.add_parser(name)
        epar.add_argument("--state", required=True)
        epar.add_argument("--mission", default=None)
        if name == "effect-begin":
            epar.add_argument("--ticket", default=None)
            epar.add_argument("--scope", default=None)
            epar.add_argument("--goal-digest", default=None)
            epar.add_argument("--operation", required=True)
            epar.add_argument("--target", required=True)
            epar.add_argument("--semantic-input-digest", required=True)
            epar.add_argument("--plan-revision", type=int, default=None)
            epar.add_argument("--round", type=int, default=1, dest="round_no")
            epar.add_argument("--lane", default=None)
            epar.add_argument("--nonce", default=None)
            epar.add_argument("--grant", default=None)
            epar.add_argument("--lease", default=None)
            epar.add_argument("--action-kind", default=None)
            epar.add_argument("--change-class", default=None)
            epar.add_argument("--out", default=None)
        elif name in ("effect-complete", "effect-unknown"):
            epar.add_argument("--effect-id", required=True)
            epar.add_argument("--attempt-id", required=True)
            if name == "effect-unknown":
                epar.add_argument("--reason", default="crash")
        elif name == "effect-reconcile":
            epar.add_argument("--effect-id", required=True)
            epar.add_argument("--outcome", required=True, choices=["APPLIED", "NOT_APPLIED"])
            epar.add_argument("--evidence-ref", required=True)
        else:
            epar.add_argument("--effect-id", required=True)

    ort = orcsub.add_parser("route", help="vNext：profile-driven need/risk -> M0-M4 route decision（候選）")
    ort.add_argument("--risk", choices=["low", "medium", "high"], default="low")
    ort.add_argument("--atomic", action="store_true")
    ort.add_argument("--need-full-research", action="store_true")
    ort.add_argument("--multi-slice", action="store_true")
    ort.add_argument("--evaluation", action="store_true")
    ort.add_argument("--host-receipt", default=None)
    ort.add_argument("--root", default=None)

    rsearch = sub.add_parser("research", help="vNext：CKRS v0.5 research request/collect/handoff")
    rsub = rsearch.add_subparsers(dest="research_cmd", required=True)
    rrq = rsub.add_parser("request")
    rrq.add_argument("--out-dir", required=True)
    rrq.add_argument("--question", required=True)
    rrq.add_argument("--scope-json", required=True)
    rrq.add_argument("--mission", default=None)
    rrq.add_argument("--request-id", default=None)
    rrq.add_argument("--ckrs-root", default=None)
    rrq.add_argument("--state", default=None)
    rcol = rsub.add_parser("collect")
    rcol.add_argument("--state", default=None)
    rcol.add_argument("--run-dir", required=True)
    rcol.add_argument("--request-id", required=True)
    rcol.add_argument("--mission", required=True)
    rcol.add_argument("--goal-digest", required=True)
    rcol.add_argument("--plan-id", required=True)
    rcol.add_argument("--plan-revision", type=int, required=True)
    rcol.add_argument("--plan-digest", required=True)
    rcol.add_argument("--lane", default="research-lane")
    rcol.add_argument("--task-id", default=None)
    rcol.add_argument("--task-input-digest", default=None)
    rcol.add_argument("--task-expected-digest", default=None)
    rcol.add_argument("--evidence-ref", default=None)
    rcol.add_argument("--out", default=None)

    ev2 = sub.add_parser("evidence-v2", help="vNext：PA assure/install receipt 與統一 manifest")
    ev2sub = ev2.add_subparsers(dest="evidence_v2_cmd", required=True)
    e2a = ev2sub.add_parser("verify-assure")
    e2a.add_argument("--receipt", required=True)
    e2a.add_argument("--raw-root", default=None)
    e2a.add_argument("--subject-digest", default=None)
    e2a.add_argument("--strict", action="store_true", help="strict：必須 trusted expected subject、raw_ref 與 raw_sha256")
    e2a.add_argument("--out", default=None)
    e2i = ev2sub.add_parser("verify-install")
    e2i.add_argument("--receipt", required=True)
    e2i.add_argument("--dist-digest", default=None)
    e2i.add_argument("--out", default=None)
    e2m = ev2sub.add_parser("manifest-build")
    e2m.add_argument("--run-dir", required=True)
    e2m.add_argument("--out", required=True)
    e2m.add_argument("--exclude", action="append", default=[])
    e2v = ev2sub.add_parser("manifest-verify")
    e2v.add_argument("--manifest", required=True)
    e2v.add_argument("--run-dir", required=True)

    rg = sub.add_parser("round", help="三輪 round guard（單一 SQLite state）")
    rgsub = rg.add_subparsers(dest="round_cmd", required=True)
    ri = rgsub.add_parser("init")
    ri.add_argument("--state", required=True)
    ri.add_argument("--mission", required=True)
    ri.add_argument("--binding", required=True)
    ri.add_argument("--deadline", type=float, required=True)
    ri.add_argument("--max-rounds", type=int, default=3)
    ri.add_argument("--goal-key", required=True,
                    help="穩定 64-hex logical goal key（建議 GoalCard canonical_digest）；同一 key 不得換 mission_id 重開")
    rb = rgsub.add_parser("begin")
    rb.add_argument("--state", required=True)
    rb.add_argument("--mission", required=True)
    rb.add_argument("--binding", required=True)
    rb.add_argument("--activation", default=None, help="可選 activation receipt JSON；未登記時同時登記")
    rf = rgsub.add_parser("finish")
    rf.add_argument("--state", required=True)
    rf.add_argument("--mission", required=True)
    rf.add_argument("--binding", required=True)
    rf.add_argument("--round", type=int, required=True, dest="round_no")
    rf.add_argument("--candidate", required=True)
    rf.add_argument("--outcome", required=True, choices=["ACCEPTED", "FAILED", "UNKNOWN"])
    rf.add_argument("--acceptance-digest", default=None,
                    help="ACCEPTED 必填：same-digest oracle/acceptance 64 hex")
    rf.add_argument("--evidence-ref", default=None,
                    help="ACCEPTED 必填：raw/acceptance receipt 證據定位")
    rs = rgsub.add_parser("status")
    rs.add_argument("--state", required=True)
    rs.add_argument("--mission", required=True)

    st = sub.add_parser("strategy", help="每根因最多兩策略")
    stsub = st.add_subparsers(dest="strategy_cmd", required=True)
    sr = stsub.add_parser("record")
    sr.add_argument("--state", required=True)
    sr.add_argument("--mission", required=True)
    sr.add_argument("--root-cause", required=True)
    sr.add_argument("--strategy", required=True)
    sr.add_argument("--round", type=int, default=None, dest="round_no")

    ef = sub.add_parser("effect", help="穩定 effect_id / attempt_id 與 UNKNOWN reconcile（全部要求 mission 隔離）")
    efsub = ef.add_subparsers(dest="effect_cmd", required=True)
    eb = efsub.add_parser("begin")
    eb.add_argument("--state", required=True)
    eb.add_argument("--mission", required=True)
    eb.add_argument("--effect-id", required=True)
    eb.add_argument("--attempt-id", required=True)
    ec = efsub.add_parser("complete")
    ec.add_argument("--state", required=True)
    ec.add_argument("--effect-id", required=True)
    ec.add_argument("--attempt-id", required=True)
    ec.add_argument("--mission", required=True)
    eu = efsub.add_parser("unknown")
    eu.add_argument("--state", required=True)
    eu.add_argument("--effect-id", required=True)
    eu.add_argument("--attempt-id", required=True)
    eu.add_argument("--reason", default="")
    eu.add_argument("--mission", required=True)
    er = efsub.add_parser("reconcile")
    er.add_argument("--state", required=True)
    er.add_argument("--effect-id", required=True)
    er.add_argument("--outcome", required=True, choices=["APPLIED", "NOT_APPLIED"])
    er.add_argument("--evidence", required=True)
    er.add_argument("--mission", required=True)
    es = efsub.add_parser("status")
    es.add_argument("--state", required=True)
    es.add_argument("--effect-id", required=True)
    es.add_argument("--mission", required=True)

    bc = sub.add_parser("bind-ckrs", help="LEGACY：只作讀取既有 CKRS 0.6.1 歷史 run 的遷移審計")
    bc.add_argument("--run-dir", required=True)
    bc.add_argument("--mission-id", required=True)
    bc.add_argument("--goal-digest", required=True)
    bc.add_argument("--plan-digest", required=True)
    bc.add_argument("--out")

    b5 = sub.add_parser("bind-ckrs-v050", help="驗證 CKRS v0.5.0 OutcomeContract/JIT run 並產生父子綁定 receipt")
    b5.add_argument("--run-dir", required=True)
    b5.add_argument("--mission-id", required=True)
    b5.add_argument("--goal-digest", required=True)
    b5.add_argument("--plan-digest", required=True)
    b5.add_argument("--out")

    cee = sub.add_parser("cee", help="CEE 預登記/封存/試驗/判定")
    csub = cee.add_subparsers(dest="cee_cmd", required=True)
    cp = csub.add_parser("preregister")
    cp.add_argument("--study", required=True)
    cp.add_argument("--record-file", required=True)
    cs = csub.add_parser("status")
    cs.add_argument("--study", required=True)
    cseal = csub.add_parser("seal-holdout")
    cseal.add_argument("--study", required=True)
    cseal.add_argument("--path", required=True)
    copen = csub.add_parser("open-holdout")
    copen.add_argument("--study", required=True)
    crt = csub.add_parser("record-trial")
    crt.add_argument("--study", required=True)
    crt.add_argument("--record-file", required=True)
    cev = csub.add_parser("evaluate")
    cev.add_argument("--study", required=True)

    mb = sub.add_parser("manifest-build", help="建立相對路徑 SHA-256 delivery manifest")
    mb.add_argument("--run-dir", required=True)
    mb.add_argument("--out", required=True)
    mb.add_argument("--exclude", action="append", default=[])
    mv = sub.add_parser("verify-manifest", help="唯讀驗證 manifest 與 run dir")
    mv.add_argument("--manifest", required=True)
    mv.add_argument("--run-dir", required=True)

    # ---- AMBP r9: RCC / TRC / JIT routing / purpose governance projections ----
    cl = sub.add_parser("closure", help="RCC：需求→能力→任務→驗收閉合投影")
    csub2 = cl.add_subparsers(dest="closure_cmd", required=True)
    cproj = csub2.add_parser("project", help="從 sources/cases 投影 closure contract")
    cproj.add_argument("--sources", default=None)
    cproj.add_argument("--cases", default=None)
    cproj.add_argument("--out", default=None)
    cver = csub2.add_parser("verify", help="以 ledger 檢驗 closure contract")
    cver.add_argument("--contract", required=True)
    cver.add_argument("--ledger", required=True)
    cver.add_argument("--out", default=None)
    csum = csub2.add_parser("summary", help="Owner 摘要（缺值 NOT_MEASURED）")
    csum.add_argument("--metrics", required=True)
    csum.add_argument("--out", default=None)

    tl = sub.add_parser("tools", help="TRC：工具落地義務投影與判定")
    tsub = tl.add_subparsers(dest="tools_cmd", required=True)
    tproj = tsub.add_parser("project", help="由 tool spec 與 DAG 投影義務")
    tproj.add_argument("--spec", required=True)
    tproj.add_argument("--dag", required=True)
    tproj.add_argument("--out", default=None)
    tver = tsub.add_parser("verify", help="驗證 tool realization receipt")
    tver.add_argument("--obligation", required=True)
    tver.add_argument("--receipt", required=True)
    tver.add_argument("--accepted-tasks", default=None)
    tver.add_argument("--out", default=None)

    cp = sub.add_parser("capability", help="JIT：能力清冊與 routing decision 檢核")
    cpsub = cp.add_subparsers(dest="capability_cmd", required=True)
    cpreg = cpsub.add_parser("registry", help="列出全部被考慮的能力")
    cpreg.add_argument("--out", default=None)
    cpv = cpsub.add_parser("verify", help="檢核 task 能力 routing decisions")
    cpv.add_argument("--decisions", required=True)
    cpv.add_argument("--out", default=None)

    pp = sub.add_parser("purpose", help="DOP：用途驅動治理路由")
    ppsub = pp.add_subparsers(dest="purpose_cmd", required=True)
    ppc = ppsub.add_parser("check", help="路由單一治理項目")
    ppc.add_argument("--item", required=True)
    ppc.add_argument("--out", default=None)

    lp = sub.add_parser("loop", help="r10 全棧 LOOP 稽核（RCC/TRC/JIT/EDL/DOP 整合）")
    lsub = lp.add_subparsers(dest="loop_cmd", required=True)
    la = lsub.add_parser("audit", help="執行整合稽核並輸出 AES_LOOP_AUDIT_RECEIPT")
    la.add_argument("--root", default=None)
    la.add_argument("--toolchain", default=None)
    la.add_argument("--decisions", default=None)
    la.add_argument("--edl", default=None)
    la.add_argument("--out", default=None)
    ls = lsub.add_parser("status", help="唯讀回報全棧 LOOP 稽核摘要")
    ls.add_argument("--root", default=None)
    ls.add_argument("--toolchain", default=None)
    ls.add_argument("--decisions", default=None)
    ls.add_argument("--edl", default=None)
    ls.add_argument("--out", default=None)
    return ap


def _dispatch(args) -> dict:
    cmd = args.cmd
    if cmd == "p2":
        from .p2.p2_cli import run_p2_command
        workspace_root = Path(__file__).resolve().parents[3]
        return run_p2_command(
            args.p2_command, list(args.p2_args or []), workspace_root=workspace_root)
    if cmd == "r21":
        from .r21 import cli_contract
        if args.r21_command == "help":
            reg = cli_contract.registry()
            return {
                "ok": True,
                "kind": "AES_R21_CLI_HELP_INDEX",
                "commands": {
                    name: cli_contract.help_for(name) for name in sorted(reg)
                },
                "exit_code": 0,
            }
        code, payload = cli_contract.run_command(
            args.r21_command, list(args.r21_args or []), workspace=args.workspace)
        out = dict(payload)
        out["exit_code"] = code
        return out
    if cmd == "policy":
        from .r21 import policy_runtime as pr
        if args.policy_cmd == "explain":
            facts = _read_json(args.facts)
            if args.policy:
                policy, policy_digest = pr.load_policy(args.policy) if hasattr(pr, "load_policy") else (None, None)
                if policy is None:
                    from .r21.policy_engine import load_policy
                    policy, policy_digest = load_policy(args.policy)
            else:
                policy, policy_digest, _pin = pr.load_pinned_policy(aes_root=_repo_root())
            res = pr.explain(
                policy, facts, policy_digest=policy_digest,
                mission_id=args.mission_id, task_id=args.task_id,
                lane_id=args.lane_id, step_id=args.step_id,
                seq=args.seq, prev_receipt_hash=args.prev_receipt_hash,
            )
            res["exit_code"] = 0 if res.get("allowed") is True else 3
            _write_out(res, args.out)
            return res
        if args.policy_cmd == "owner-report":
            receipts = None
            closeout = None
            if args.receipts:
                loaded = _read_json(args.receipts)
                receipts = loaded if isinstance(loaded, list) else [loaded]
            if args.closeout:
                closeout = _read_json(args.closeout)
            res = pr.owner_plain_report(receipts, closeout=closeout)
            res["exit_code"] = 0
            _write_out(res, args.out)
            return res
    if cmd == "version":
        return {"ok": True, "product": PRODUCT_NAME, "version": __version__,
                "ambp_revision": AMBP_REVISION, "profile": PROFILE_NAME,
                "python": sys.version.split()[0],
                "construction_revision": "2026.12.27-r23-p0-rca-closure",
                "release_status": "PRIVATE_DELIVERABLE_R23_TEST_ENV_ONLY",
                "claim_ceiling": "TEST_ENV_ONLY",
                "host_authenticity_verified": False}
    if cmd == "run":
        from .r23.run_facade import run_goal
        workspace = Path(args.workspace).resolve() if args.workspace else Path.cwd()
        if args.out:
            out = Path(args.out).resolve()
        else:
            stamp = datetime.now().strftime("%Y%m%dT%H%M%SZ")
            out = _repo_root() / "construction" / "runs" / stamp
        res = run_goal(
            args.goal, workspace=workspace, out_dir=out,
            oracle_path=args.oracle, protected_root=args.protected_root,
            timeout_seconds=float(args.timeout),
        )
        from .r23.consequence_card import derive_acceptance_state
        state = derive_acceptance_state(res)
        res["acceptance_state"] = state
        # Exit code only reads the derived split state (0 accepted by Owner,
        # 2 awaiting Owner, 3 hold/rejected); never accepted=not errors.
        res["exit_code"] = state["exit_code"]
        return res
    if cmd == "registry":
        from .r23.component_registry import build_registry, render_markdown
        reg = build_registry(_repo_root().parent)
        if args.out:
            _write_out(reg, args.out)
        return {"ok": not reg["summary"]["unresolved_orphans"],
                "registry_digest": reg["registry_digest"],
                "summary": reg["summary"],
                "markdown": render_markdown(reg),
                **({"out": args.out} if args.out else {})}
    if cmd == "r23":
        from .r23 import validator as rv
        c = args.r23_cmd
        if c == "registry":
            from .r23.component_registry import build_registry, render_markdown
            reg = build_registry(_repo_root().parent)
            if args.out:
                _write_out(reg, args.out)
            return {"ok": not reg["summary"]["unresolved_orphans"],
                    "registry_digest": reg["registry_digest"],
                    "summary": reg["summary"],
                    "markdown": render_markdown(reg)}
        if c == "validate":
            require_review = not bool(getattr(args, "structural_only", False))
            res = rv.validate_r23(
                _repo_root(),
                require_independent_review=require_review,
            )
            if getattr(args, "structural_only", False):
                res["closure_eligible"] = False
                res["claim_scope"] = "NON_CLOSURE_STRUCTURAL_ONLY"
                res["non_closure_reason"] = "STRUCTURAL_ONLY_FLAG_NEVER_SATISFIES_CLOSURE"
            return res
        if c == "intent-constitution":
            from .r23.intent_constitution import build_source_manifest, build_intent_ledger
            manifest = build_source_manifest(_repo_root().parent)
            ledger = build_intent_ledger(manifest)
            out_doc = {"manifest": manifest, "ledger": ledger}
            if args.out:
                _write_out(out_doc, args.out)
            return {"ok": True, **out_doc}
        if c == "effect-chain-verify":
            from .r23.effect_policy import verify_effect_policy_chain
            return verify_effect_policy_chain(args.state, args.mission)
        if c == "run-verify":
            from .r23.run_facade import verify_run_receipt
            return verify_run_receipt(args.run)
        if c == "role-audit":
            from .r23.role_routing import audit_agents_load_chain, validate_role_tomls
            agents_dir = (Path(args.agents_dir) if args.agents_dir
                          else _repo_root() / ".codex" / "agents")
            roles = validate_role_tomls(agents_dir)
            chain = audit_agents_load_chain(_repo_root().parent)
            return {"ok": roles["ok"] and chain["ok"], "roles": roles, "agents_chain": chain}
        if c == "delivery-manifest":
            from .r23.delivery_manifest import (build_delivery_manifest,
                                                verify_delivery_manifest)
            ws = Path(args.workspace).resolve() if args.workspace else _repo_root().parent
            if args.verify:
                return verify_delivery_manifest(args.verify, ws)
            manifest = build_delivery_manifest(ws)
            if args.out:
                _write_out(manifest, args.out)
            return {"ok": True, "manifest": manifest}
        if c == "baseline-patch-gate":
            from .r23 import baseline_patch_gate as bpg
            plan = _read_json(args.input)
            aes_root = Path(args.root).resolve() if args.root else _repo_root()
            res = bpg.evaluate_patch(plan, aes_root=aes_root)
            if args.out:
                _write_out(res, args.out)
            res["exit_code"] = 0 if res.get("allowed") else 3
            return res
        if c == "touch-surface":
            from .r23 import touch_surface
            man = touch_surface.generate_manifest(_repo_root(), base_ref=args.base,
                                                  head_ref=args.head)
            if args.out:
                _write_out(man, args.out)
            return {"ok": True, "manifest": man}
        if c == "touch-verify":
            from .r23 import touch_surface
            doc = _read_json(args.manifest)
            return touch_surface.verify_manifest(
                doc, root=_repo_root(), check_worktree=bool(args.check_worktree))
        if c == "residual-summary":
            from .r23 import residual_ledger as rl
            path = Path(args.ledger) if args.ledger else rl.default_ledger_path()
            return rl.summary(rl.ResidualLedger(path), now=args.now)
        if c == "residual-preflight":
            from .r23 import residual_ledger as rl
            if (args.ledger is None and args.subject is None
                    and not (args.trigger or ())):
                return rl.production_preflight(
                    scope=args.scope or "CLI_RESIDUAL_PREFLIGHT", now=args.now)
            return rl.preflight_if_present(
                now=args.now, scope=args.scope, subject_digest=args.subject,
                active_triggers=args.trigger or (),
                ledger_path=args.ledger)
        if c == "release-action":
            from .r23 import release_gate_pev3 as rgp
            doc = _read_json(args.input)
            return rgp.evaluate_release_action(
                _repo_root(), target_ref=str(doc.get("target_ref") or ""),
                target_commit=str(doc.get("target_commit") or ""),
                grant=doc.get("grant"), readback=doc.get("readback"),
                visibility_receipt=doc.get("visibility_receipt"),
                is_release_artifact=bool(doc.get("is_release_artifact", False)),
                external_commitment=bool(doc.get("external_commitment", False)),
                payment=bool(doc.get("payment", False)),
                data_classification=str(doc.get("data_classification") or "UNKNOWN"),
                reversibility=str(doc.get("reversibility") or "UNKNOWN"),
                secret_scan_clean=bool(doc.get("secret_scan_clean", False)),
                force=bool(doc.get("force", False)),
                artifact_paths=doc.get("artifact_paths") or [],
                private_acceptance=doc.get("private_acceptance"),
                now=doc.get("now"))
        if c == "four-gates":
            from .r23 import four_gates as fg
            doc = _read_json(args.input)
            raw = doc.get("raw_sources") if isinstance(doc, dict) else None
            if args.gate == "R":
                return fg.gate_r_research(doc, raw_sources=raw)
            if args.gate == "A":
                return fg.gate_a_ambp(doc)
            if args.gate == "I":
                return fg.gate_i_implementation(doc)
            return fg.gate_v_acceptance(doc)
        if c == "ambp-r23":
            from .r23 import ambp_r23 as ar23
            if args.write:
                man = ar23.write_package(_repo_root())
                return {"ok": True, "manifest": man,
                        "validation": ar23.validate_package(_repo_root())}
            return ar23.validate_package(_repo_root())
        if c == "budget-calibration":
            from .r23 import budget_calibration as bcal
            if args.write:
                return {"ok": True, "calibration": bcal.write_calibration(_repo_root())}
            return {"ok": True, "calibration": bcal.build_calibration(_repo_root())}
        if c == "transition-points":
            from .r23 import transition_points as tp
            path = (Path(args.manifest) if args.manifest else
                    _repo_root() / "AMBP/governance/FOUR-TRANSITION-POINTS.json")
            return tp.verify_transition_manifest(_read_json(path))
        if c == "countersign-check":
            from .r23 import countersign_sampling as cs
            doc = _read_json(args.input)
            return cs.validate_downgrade(
                doc["decision"], target_grade=doc["target_grade"],
                base_tree_digest=doc["base_tree_digest"],
                head_tree_digest=doc["head_tree_digest"],
                graph_digest=doc["graph_digest"], reason=doc["reason"],
                countersigns=doc.get("countersigns") or [],
                now=doc.get("now"),
                semantic_empty_evidence=doc.get("semantic_empty_evidence"))
        if c == "trust-preflight":
            from .r23 import trust_root_slice as trs
            return trs.canonical_preflight(
                _repo_root(), freeze_path=args.freeze,
                trust_store_path=args.trust_store,
                expected_trust_digest=args.trust_digest,
                expected_subject_digest=args.subject_digest)
        if c == "review-verify":
            from .r23.review_gate import validate_review_bundle
            res = validate_review_bundle(
                args.r1, args.r2, trust_store_path=args.trust_store,
                pinned_trust_digest=args.pinned_digest,
                subject_digest=args.subject_digest,
                expected_tree_digest=args.tree_digest,
                expected_file_count=args.file_count,
                require_protected_path=not args.allow_unprotected_test_store,
            )
            if getattr(args, "allow_unprotected_test_store", False):
                res["closure_eligible"] = False
                res["claim_scope"] = "NON_CLOSURE_UNPROTECTED_TEST_STORE"
                res["non_closure_reason"] = "UNPROTECTED_TEST_TRUST_STORE_NOT_CLOSURE"
            return res
        raise AESError("UNKNOWN_COMMAND", f"r23 {c}")
    if cmd == "profile":
        root = args.root or _repo_root()
        return {"ok": True, "profile": orchestration.load_profile(root)}
    if cmd == "bootstrap-reviewers":
        from .r23 import bootstrap_control as bc
        cfg = bc.resolve_bootstrap_config(
            workspace=args.workspace, program_root=args.program_root,
            python_exe=args.python_exe, codex_exe=args.codex_exe,
            codex_exe_sha256=args.codex_exe_sha256)
        plan = bc.bootstrap_plan(cfg)
        if args.dry_run:
            return {"ok": True, "dry_run": True, "config": cfg, "plan": plan,
                    "note": "parameter resolution + idempotent plan only; no elevation, no OS changes"}
        if args.remove and not args.confirm_remove:
            return {"ok": True, "remove_listing_only": True, "config": cfg,
                    "plan": bc.remove_plan(cfg),
                    "note": "nothing deleted; re-run with --confirm-remove after Owner approval"}
        res = bc.run_bootstrap(
            cfg, remove=bool(args.remove), confirm_remove=bool(args.confirm_remove),
            timeout=float(args.timeout), result_path=args.out)
        return {"ok": bool(res.get("ok")), "config": cfg, "plan": plan, "result": res}
    if cmd == "doctor":
        root = Path(args.root or _repo_root()).resolve()
        checks = {}
        ok = True
        try:
            prof = orchestration.load_profile(root)
            checks["profile"] = {"ok": True, "profile": prof["profile"], "version": prof.get("product_version")}
        except AESError as exc:
            checks["profile"] = {"ok": False, "error": exc.code, "message": exc.message}
            ok = False
        from .doctor import current_ambp_bundle_dir
        bundle_dir = current_ambp_bundle_dir(root)
        if bundle_dir is not None and bundle_dir.is_dir():
            try:
                b = paases_bridge.verify_bundle(bundle_dir)
                checks["ambp_bundle"] = {"ok": True, "bundle_digest": b["bundle_digest"],
                                         "revision": b["revision"], "files_verified": b["files_verified"]}
            except AESError as exc:
                checks["ambp_bundle"] = {"ok": False, "error": exc.code, "message": exc.message}
                ok = False
        else:
            checks["ambp_bundle"] = {"ok": False, "error": "BUNDLE_MISSING"}
            ok = False
        if args.ckrs_root:
            if checks.get("profile", {}).get("ok"):
                live = _check_live_ckrs(args.ckrs_root, prof)
                checks["ckrs_live_binding"] = live
                if not live.get("ok"):
                    ok = False
            else:
                checks["ckrs_live_binding"] = {"ok": False, "status": "SKIPPED_PROFILE_INVALID"}
        else:
            checks["ckrs_live_binding"] = {
                "ok": None, "checked": False, "status": "NOT_PROVIDED",
                "note": "pass --ckrs-root to verify live ckrs@0.9.0 version/tree",
            }
        workspace = root.parent
        if (workspace / "AES-PA-ASES").is_dir() and (workspace / "AES-CKRS").is_dir():
            try:
                from . import binding_v1
                live_v1 = binding_v1.check_live_bindings(root, workspace, require_release_zip=False)
                checks["v1_live_bindings"] = {
                    "ok": live_v1["ok"],
                    "status": live_v1["status"],
                    "errors": live_v1["errors"],
                    "matrix_digest": live_v1["matrix"]["matrix_digest"],
                }
                if not live_v1["ok"]:
                    ok = False
            except Exception as exc:  # noqa: BLE001
                checks["v1_live_bindings"] = {"ok": False, "status": "BINDING_CHECK_ERROR",
                                              "error": str(exc)}
                ok = False
        else:
            # Installed-cache mode: resolve the pinned child runtimes by exact
            # version/content hash rather than claiming an unchecked green.
            try:
                from . import child_runtime as _cr
                ck = _cr.resolve_ckrs_root()
                pa = _cr.resolve_pa_root()
                child_ok = bool(ck is not None and pa is not None)
                checks["v1_live_bindings"] = {
                    "ok": child_ok,
                    "checked": True,
                    "status": "INSTALLED_CACHE_RESOLVED" if child_ok else "CHILD_RUNTIME_MISSING",
                    "ckrs_root": str(ck) if ck else None,
                    "pa_root": str(pa) if pa else None,
                }
                if not child_ok:
                    ok = False
            except Exception as exc:  # noqa: BLE001
                checks["v1_live_bindings"] = {
                    "ok": False, "checked": True, "status": "CHILD_RUNTIME_RESOLUTION_ERROR",
                    "error": str(exc),
                }
                ok = False
        try:
            from . import runtime_distribution as _rd
            rd = _rd.inspect_four_artifacts(root, workspace)
            checks["runtime_distribution"] = {
                "ok": rd["ok"],
                "artifact_count": rd["artifact_count"],
                "errors": rd["errors"],
            }
            if not rd["ok"]:
                ok = False
        except Exception as exc:  # noqa: BLE001
            checks["runtime_distribution"] = {
                "ok": False, "error": "RUNTIME_DISTRIBUTION_CHECK_FAILED",
                "message": str(exc),
            }
            ok = False
        if getattr(args, "skip_reviewer_gate", False):
            checks["reviewer_gate"] = {
                "ok": None, "status": "SKIPPED_BY_EXPLICIT_TEST_FLAG",
                "note": "default doctor is fail-closed; this flag is for lab/test only",
            }
        else:
            try:
                from .r23 import readiness as _rg
                gate = _rg.check_reviewer_gate(live=True)
                checks["reviewer_gate"] = gate
                if gate.get("ok") is not True:
                    ok = False
            except Exception as exc:  # noqa: BLE001
                checks["reviewer_gate"] = {
                    "ok": False, "status": "NOT_READY",
                    "errors": ["REVIEWER_GATE_CHECK_FAILED"],
                    "remediation": ["aes bootstrap-reviewers"],
                    "message": str(exc),
                }
                ok = False
        checks["version"] = {"ok": True, "version": __version__,
                             "ambp_revision": AMBP_REVISION,
                             "construction_revision": "2026.12.27-r23-p0-rca-closure"}
        if getattr(args, "intent_ledger", None):
            try:
                from .intent_binding_v1 import (load_intent_ledger,
                                                resolve_intent_trust_context,
                                                validate_intent_ledger)
                lp = Path(args.intent_ledger)
                ledger_doc = load_intent_ledger(lp)
                pins, ev_root = resolve_intent_trust_context(
                    ledger_path=lp, root=root)
                iv = validate_intent_ledger(ledger_doc, trusted_pins=pins,
                                            evidence_root=ev_root)
                checks["intent_fidelity"] = {
                    "ok": True, "status": "VALID",
                    "ledger_digest": iv["ledger_digest"],
                    "active_atom_count": iv["active_atom_count"],
                }
            except AESError as exc:
                checks["intent_fidelity"] = {
                    "ok": False, "status": "FAIL", "error": exc.code,
                    "message": exc.message,
                }
                ok = False
        else:
            checks["intent_fidelity"] = {
                "ok": None, "status": "UNVERIFIED_LEGACY",
                "note": "no --intent-ledger supplied; legacy artifacts remain read-only",
            }
        return {"ok": ok, "checks": checks,
                "limitations": ["doctor is read-only and structural; no host attestation or formal qualification"]}
    if cmd == "intent-verify":
        from .intent_binding_v1 import (load_intent_ledger,
                                        resolve_intent_trust_context,
                                        trace_intent_chain,
                                        validate_goal_card_intent,
                                        validate_plan_intent,
                                        validate_research_request_intent)
        lp = Path(args.ledger)
        ledger_doc = load_intent_ledger(lp)
        pins, ev_root = resolve_intent_trust_context(ledger_path=lp)
        goal = _read_json(args.goal_card) if args.goal_card else None
        plan = _read_json(args.plan) if args.plan else None
        req = _read_json(args.request) if args.request else None
        result = trace_intent_chain(goal, plan, req, ledger_doc,
                                    trusted_pins=pins, evidence_root=ev_root)
        _write_out(result, args.out)
        return result
    if cmd == "handoff-verify":
        from .intent_handoff_v1 import validate_handoff_intent
        from .intent_binding_v1 import load_intent_ledger, resolve_intent_trust_context
        handoff_doc = _read_json(args.handoff)
        ledger_doc = load_intent_ledger(args.ledger) if args.ledger else None
        pins, ev_root = (resolve_intent_trust_context(ledger_path=Path(args.ledger))
                         if args.ledger else (None, None))
        result = validate_handoff_intent(handoff_doc, ledger=ledger_doc,
                                         strict=True, trusted_pins=pins,
                                         evidence_root=ev_root)
        _write_out(result, args.out)
        return result
    if cmd == "host-probe":
        raw = Path(args.tools_file).read_text(encoding="utf-8-sig") if args.tools_file else args.tools_json
        try:
            tools = json.loads(raw)
        except Exception as exc:  # noqa: BLE001
            raise AESError("BAD_TOOLS_JSON", str(exc)) from exc
        receipt = orchestration.probe_host(tools)
        _write_out(receipt, args.out)
        return receipt
    if cmd == "plan":
        if args.plan_cmd == "validate":
            plan = _read_json(args.plan)
            goal = _read_json(args.goal_card) if args.goal_card else None
            prof = None
            try:
                prof = orchestration.load_profile(args.root or _repo_root())
            except AESError:
                prof = None
            return orchestration.validate_plan(plan, goal_card=goal, profile=prof,
                                               strict=not args.lenient)
        if args.plan_cmd == "bind-goal":
            gc = _read_json(args.goal_card)
            hb = _read_json(args.host_binding) if args.host_binding else None
            res = plan_registry.bind_goal(args.state, gc, host_binding=hb,
                                          goal_key=args.goal_key)
            _write_out(res, args.out)
            return res
        if args.plan_cmd == "import-native":
            gc = _read_json(args.goal_card)
            plan_doc = _read_json(args.plan)
            hb = _read_json(args.host_binding) if args.host_binding else None
            res = plan_registry.import_native_plan(
                args.state, args.mission, gc, plan_doc, host_binding=hb,
                goal_key=args.goal_key)
            _write_out(res, args.out)
            return res
        if args.plan_cmd == "revise":
            res = plan_registry.revise_plan(
                args.state, args.plan_id, args.expected_revision, args.base_digest,
                _read_json(args.plan))
            _write_out(res, args.out)
            return res
        if args.plan_cmd == "activate":
            res = plan_registry.activate_plan(args.state, args.plan_id, args.revision)
            _write_out(res, args.out)
            return res
        if args.plan_cmd == "supersede":
            res = plan_registry.supersede_plan(args.state, args.plan_id, args.revision)
            _write_out(res, args.out)
            return res
        if args.plan_cmd == "list":
            res = plan_registry.list_plan_revisions(args.state, args.plan_id)
            _write_out(res, args.out) if hasattr(args, "out") else None
            return res
        if args.plan_cmd == "current":
            return {"ok": True, "plan_revision": plan_registry.get_current_plan(args.state, args.mission)}
        raise AESError("UNKNOWN_COMMAND", f"plan {args.plan_cmd}")
    if cmd == "host":
        if args.host_cmd == "export-raw":
            raw = host_adapter.build_raw_export(
                args.goal_ref, args.goal_digest, args.plan_ref, args.plan_digest,
                host_version=args.host_version)
            out = Path(args.out)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            return {"ok": True, "kind": "RAW_EXPORT_WRITTEN", "out": str(out),
                    "note": "local structural export only; not host attestation"}
        if args.host_cmd == "bind-native":
            raw = _read_json(args.raw)
            gc = _read_json(args.goal_card) if args.goal_card else None
            pl = _read_json(args.plan) if args.plan else None
            receipt = host_adapter.build_native_binding(
                raw, args.raw, goal_card=gc, plan=pl,
                require_raw=not args.cooperative)
            _write_out(receipt, args.out)
            return receipt
        raise AESError("UNKNOWN_COMMAND", f"host {args.host_cmd}")
    if cmd == "lanes":
        prof = orchestration.load_profile(args.root or _repo_root())
        data = _read_json(args.lanes)
        if isinstance(data, dict) and "lanes" in data:
            data = data["lanes"]
        return orchestration.validate_lanes(data, prof, ckrs_full=args.ckrs_full)
    if cmd == "activation":
        prof = orchestration.load_profile(args.root or _repo_root())
        gc = _read_json(args.goal_card) if args.goal_card else None
        pl = _read_json(args.plan) if args.plan else None
        hr = _read_json(args.host_receipt) if args.host_receipt else None
        cb = _read_json(args.ckrs_binding) if args.ckrs_binding else None
        lanes = _read_json(args.lanes) if args.lanes else None
        receipt = orchestration.validate_activation(
            prof, args.mode, goal_card=gc, plan=pl, host_receipt=hr,
            ckrs_binding=cb, mission_id=args.mission_id, lanes=lanes,
            ckrs_full=args.ckrs_full)
        registered = None
        if args.state:
            registered = RoundGuard(args.state).register_activation(receipt["mission_id"], receipt)
        _write_out(receipt, args.out)
        return {"ok": True, "activation": receipt, "registered": registered, "out": args.out}
    if cmd == "round":
        g = RoundGuard(args.state)
        if args.round_cmd == "init":
            return g.init(args.mission, args.binding, args.deadline, args.max_rounds,
                          goal_key=args.goal_key)
        if args.round_cmd == "begin":
            act_receipt = _read_json(args.activation) if args.activation else None
            return g.begin(args.mission, args.binding, act_receipt)
        if args.round_cmd == "finish":
            return g.finish(args.mission, args.binding, args.round_no, args.candidate, args.outcome,
                            acceptance_digest=args.acceptance_digest, evidence_ref=args.evidence_ref)
        return g.status(args.mission)
    if cmd == "strategy":
        return RoundGuard(args.state).record_strategy(args.mission, args.root_cause, args.strategy, args.round_no)
    if cmd == "effect":
        if args.effect_cmd == "begin":
            raise AESError(
                "LEGACY_EFFECT_BEGIN_DENIED",
                "舊 aes effect begin 已停用；所有 effect 必走 orchestrate 的 "
                "單一 pinned policy gate 與受管 effect_attempts",
            )
        raise AESError(
            "LEGACY_EFFECT_DENIED",
            "舊 aes effect 子命令已停用；所有 effect 必走 orchestrate 的 "
            "單一 pinned policy gate 與受管 effect_attempts",
        )
    if cmd == "orchestrate":
        c = args.orchestrate_cmd
        if c == "activate":
            prof = orchestration.load_profile(args.root or _repo_root())
            res = orchestrator.activate(
                args.state, args.mission, args.mode, goal_binding=args.goal_binding,
                plan=args.plan, lanes=args.lanes, host_receipt=args.host_receipt,
                ckrs_binding=args.ckrs_binding, ckrs_full=args.ckrs_full, profile=prof)
            _write_out(res["activation"], args.out)
            return res
        if c == "next":
            res = orchestrator.issue_ticket(
                args.state, args.mission, activation=args.activation,
                expires_seconds=args.expires_seconds)
            if res.get("ticket") is not None:
                _write_out(res["ticket"], args.out)
            return res
        if c == "record-event":
            res = orchestrator.record_event(args.state, args.ticket, args.event,
                                            raw_path=args.raw)
            _write_out(res["verification"], args.out)
            return res
        if c == "grant":
            res = orchestrator.issue_grant(args.state, args.ticket,
                                           actor=args.issuer, ttl_seconds=args.ttl_seconds)
            _write_out(res["grant"], args.out)
            return res
        if c == "verify-grant":
            scope_arg = (args.write_scope[0] if len(args.write_scope) == 1
                         else args.write_scope)
            res = orchestrator.verify_grant(args.state, args.grant, args.task_id,
                                            args.lane_id, scope_arg)
            _write_out(res, args.out)
            return res
        if c == "record-result":
            res = orchestrator.record_result(
                args.state, args.ticket, args.raw_result,
                effect_id=args.effect_id, attempt_id=args.attempt_id)
            _write_out(res, args.out)
            return res
        if c == "record-delegation":
            res = orchestrator.record_delegation(args.state, args.ticket)
            _write_out(res["delegation"], args.out)
            return res
        if c == "merge":
            res = orchestrator.merge(args.state, args.delegation, args.merge_commit)
            _write_out(res["delegation"], args.out)
            return res
        if c == "verify-accept":
            res = orchestrator.verify_accept(args.state, args.acceptance,
                                             reviewer_receipt=args.reviewer)
            _write_out(res["binding"], args.out)
            return res
        if c == "stop":
            res = orchestrator.stop(args.state, args.mission, args.reason)
            _write_out(res, getattr(args, "out", None))
            return res
        if c == "route":
            prof = orchestration.load_profile(args.root or _repo_root())
            hr = _read_json(args.host_receipt) if args.host_receipt else None
            return orchestration.route_mode(
                prof, risk=args.risk, atomic=args.atomic,
                need_full_research=args.need_full_research, multi_slice=args.multi_slice,
                evaluation=args.evaluation, host_receipt=hr)
        if c == "effect-begin":
            res = orchestrator.begin_effect(
                args.state, args.ticket, mission_id=args.mission,
                scope=args.scope, goal_digest=args.goal_digest,
                logical_operation=args.operation, target=args.target,
                semantic_input_digest=args.semantic_input_digest,
                plan_revision=args.plan_revision, round_no=args.round_no,
                lane_id=args.lane, nonce=args.nonce, grant_id=args.grant,
                lease_id=args.lease, action_kind=args.action_kind,
                change_class=args.change_class)
            _write_out(res, getattr(args, "out", None))
            return res
        if c == "effect-complete":
            return orchestrator.complete_effect(
                args.state, args.effect_id, args.attempt_id, args.mission)
        if c == "effect-unknown":
            return orchestrator.mark_unknown_effect(
                args.state, args.effect_id, args.attempt_id,
                args.mission, args.reason)
        if c == "effect-reconcile":
            return orchestrator.reconcile_effect(
                args.state, args.effect_id, args.outcome,
                args.evidence_ref, args.mission)
        if c == "effect-status":
            return orchestrator.effect_status(args.state, args.effect_id, args.mission)
        raise AESError("UNKNOWN_COMMAND", f"orchestrate {c}")
    if cmd == "research":
        if args.research_cmd == "request":
            res = research_adapter.create_request(
                args.out_dir, args.question, args.scope_json, mission_id=args.mission,
                request_id=args.request_id, ckrs_root=args.ckrs_root, state_path=args.state)
            return res
        if args.research_cmd == "collect":
            res = research_adapter.collect_handoff(
                args.state, args.run_dir, request_id=args.request_id,
                mission_id=args.mission, goal_digest=args.goal_digest,
                plan_id=args.plan_id, plan_revision=args.plan_revision,
                plan_digest=args.plan_digest, lane_id=args.lane,
                task_id=args.task_id, task_input_digest=args.task_input_digest,
                task_expected_digest=args.task_expected_digest,
                evidence_ref=args.evidence_ref)
            _write_out(res["handoff"], args.out)
            return res
        raise AESError("UNKNOWN_COMMAND", f"research {args.research_cmd}")
    if cmd == "evidence-v2":
        c = args.evidence_v2_cmd
        if c == "verify-assure":
            res = paases_evidence.validate_assure_receipt(
                args.receipt, raw_root=args.raw_root,
                expected_subject_digest=args.subject_digest,
                strict=getattr(args, "strict", False))
            _write_out(res, args.out)
            return res
        if c == "verify-install":
            res = paases_evidence.validate_install_receipt(
                args.receipt, expected_dist_digest=args.dist_digest)
            _write_out(res, args.out)
            return res
        if c == "manifest-build":
            res = paases_evidence.build_integration_manifest(
                args.run_dir, args.out, exclude=args.exclude)
            return res
        if c == "manifest-verify":
            return paases_evidence.verify_integration_manifest(args.manifest, args.run_dir)
        raise AESError("UNKNOWN_COMMAND", f"evidence-v2 {c}")
    if cmd == "bind-ckrs":
        res = ckrs_bridge.verify_and_bind(args.run_dir, args.mission_id, args.goal_digest, args.plan_digest)
        _write_out(res, args.out)
        return res
    if cmd == "bind-ckrs-v050":
        res = ckrs_v050_bridge.verify_and_bind(
            args.run_dir, args.mission_id, args.goal_digest, args.plan_digest)
        _write_out(res, args.out)
        return res
    if cmd == "cee":
        from .cee import Study
        st = Study(args.study)
        if args.cee_cmd == "preregister":
            return {"ok": True, "study": st.preregister(_read_json(args.record_file))}
        if args.cee_cmd == "status":
            return {"ok": True, "study": st.status()}
        if args.cee_cmd == "seal-holdout":
            return {"ok": True, "holdout": st.seal_holdout(args.path)}
        if args.cee_cmd == "open-holdout":
            return {"ok": True, "holdout": st.open_holdout()}
        if args.cee_cmd == "record-trial":
            return {"ok": True, "trial": st.record_trial(_read_json(args.record_file))}
        return st.evaluate()
    if cmd == "manifest-build":
        return evidence.build_manifest(args.run_dir, args.out, exclude=args.exclude)
    if cmd == "verify-manifest":
        return evidence.verify_manifest(args.manifest, args.run_dir)
    if cmd == "closure":
        from . import closure
        if args.closure_cmd == "project":
            src = args.sources or str(_repo_root() / "AMBP" / "sources.json")
            cases = args.cases or str(_repo_root() / "AMBP" / "acceptance" / "cases.tsv")
            sources, sdig = closure.read_sources(src)
            rows, cdig = closure.read_cases(cases)
            contract = closure.project_universe(sources, rows)
            contract["source_digest"] = sdig
            contract["cases_digest"] = cdig
            errs = closure.validate_contract(contract)
            contract["ok"] = not errs
            contract["status"] = "STRUCTURAL_PASS_ONLY" if not errs else "FAIL_CLOSED"
            contract["errors"] = sorted(set(contract.get("errors", []) + errs))
            _write_out(contract, args.out)
            return contract
        if args.closure_cmd == "verify":
            contract = _read_json(args.contract)
            ledger = _read_json(args.ledger)
            res = closure.evaluate_ledger(contract, ledger)
            _write_out(res, args.out)
            return res
        if args.closure_cmd == "summary":
            res = closure.owner_summary(_read_json(args.metrics))
            _write_out(res, args.out)
            return res
        raise AESError("UNKNOWN_COMMAND", f"closure {args.closure_cmd}")
    if cmd == "tools":
        from . import tool_realization
        if args.tools_cmd == "project":
            specs = _read_json(args.spec)
            if isinstance(specs, dict) and isinstance(specs.get("tools"), list):
                specs = specs["tools"]
            dag = _read_json(args.dag)
            tasks = _tasks_from_dag(dag)
            res = tool_realization.project_obligations(specs, tasks)
            _write_out(res, args.out)
            return res
        if args.tools_cmd == "verify":
            ob = _read_json(args.obligation)
            receipt = _read_json(args.receipt)
            accepted = None
            if args.accepted_tasks:
                accepted = [x.strip() for x in args.accepted_tasks.split(",") if x.strip()]
            res = tool_realization.evaluate_realization(ob, receipt, accepted)
            _write_out(res, args.out)
            return res
        raise AESError("UNKNOWN_COMMAND", f"tools {args.tools_cmd}")
    if cmd == "capability":
        from . import capability_routing
        if args.capability_cmd == "registry":
            res = capability_routing.registry()
            _write_out(res, args.out)
            return res
        if args.capability_cmd == "verify":
            payload = _read_json(args.decisions)
            decisions = payload.get("decisions") if isinstance(payload, dict) else payload
            res = capability_routing.evaluate_routing(decisions)
            _write_out(res, args.out)
            return res
        raise AESError("UNKNOWN_COMMAND", f"capability {args.capability_cmd}")
    if cmd == "purpose":
        from . import purpose
        if args.purpose_cmd == "check":
            res = purpose.governance_route(_read_json(args.item))
            _write_out(res, args.out)
            return res
        raise AESError("UNKNOWN_COMMAND", f"purpose {args.purpose_cmd}")
    if cmd == "loop":
        from . import loop_audit
        root = Path(args.root or _repo_root()).resolve()
        res = loop_audit.audit_loop(
            root,
            toolchain_path=args.toolchain,
            decisions_path=args.decisions,
            edl_path=args.edl,
        )
        if args.loop_cmd == "status":
            res = {"ok": res["ok"], "status": res["status"], "kind": res["kind"],
                   "checks": {k: v.get("ok") for k, v in res["checks"].items()},
                   "errors": res["errors"], "purpose": res["purpose"],
                   "owner_decision_required": res["owner_decision_required"]}
        _write_out(res, getattr(args, "out", None))
        return res
    raise AESError("UNKNOWN_COMMAND", str(cmd))


def main(argv: list[str] | None = None) -> int:
    ap = build_parser()
    args = ap.parse_args(argv)
    try:
        result = _dispatch(args)
        _print(result)
        if isinstance(result, dict):
            if "exit_code" in result and result["exit_code"] is not None:
                try:
                    return int(result["exit_code"])
                except (TypeError, ValueError):
                    return 2
            if result.get("ok") is False:
                return 1
        return 0
    except (AESError, GuardError) as exc:
        _print({"ok": False, "error": {"code": exc.code, "message": exc.message}})
        return 2
    except Exception as exc:  # noqa: BLE001
        code = getattr(exc, "code", None) or type(exc).__name__.upper()
        _print({"ok": False, "error": {"code": code, "message": str(exc)}})
        return 2
