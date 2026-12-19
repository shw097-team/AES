"""AES command line interface (stdlib argparse; JSON receipts)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from . import AMBP_REVISION, PROFILE_NAME, PRODUCT_NAME, __version__
from . import evidence, orchestration, ckrs_bridge, ckrs_v050_bridge, paases_bridge
from .orchestration import AESError
from .round_guard import GuardError, RoundGuard


class _JsonArgumentParser(argparse.ArgumentParser):
    """argparse errors are emitted as JSON (exit 2), never raw usage text."""

    def error(self, message):
        _print({"ok": False, "error": {"code": "BAD_ARGUMENTS", "message": message}})
        raise SystemExit(2)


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
    expected_version = (profile.get("plugin_bindings") or {}).get("ckrs")
    expected_tree = profile.get("ckrs_plugin_tree_sha256")
    verified = (
        expected_tree is not None
        and observed.get("name") == "ckrs"
        and observed.get("version") == expected_version
        and observed.get("plugin_tree_sha256") == expected_tree
        and observed.get("runtime_dependency_on_pa_ases") is False
    )
    return {
        "ok": verified,
        "status": "VERIFIED_READBACK" if verified else "BINDING_MISMATCH",
        "obs_version": observed.get("version"),
        "obs_plugin_tree_sha256": observed.get("plugin_tree_sha256"),
        "expected_version": expected_version,
        "expected_plugin_tree_sha256": expected_tree,
        "runtime_dependency_on_pa_ases": observed.get("runtime_dependency_on_pa_ases"),
        "basis": "CLI_VERSION_AND_TREE_READBACK_NOT_ATTESTATION",
    }


def build_parser() -> argparse.ArgumentParser:
    ap = _JsonArgumentParser(prog="aes", description="AES — Agentic Engineering Stack CLI")
    ap.add_argument("--version", action="version", version=f"aes {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("version", help="版本、AMBP revision、profile")

    ps = sub.add_parser("profile", help="profile 查詢")
    psub = ps.add_subparsers(dest="profile_cmd", required=True)
    pshow = psub.add_parser("show", help="讀回 aes-joint profile")
    pshow.add_argument("--root", default=None)

    pd = sub.add_parser("doctor", help="唯讀自檢（profile、AMBP bundle）")
    pd.add_argument("--root", default=None)
    pd.add_argument("--ckrs-root", default=None,
                    help="可選：CKRS plugin 根目錄；唯讀跑 version 核對 0.5.0/tree")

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
    return ap


def _dispatch(args) -> dict:
    cmd = args.cmd
    if cmd == "version":
        return {"ok": True, "product": PRODUCT_NAME, "version": __version__,
                "ambp_revision": AMBP_REVISION, "profile": PROFILE_NAME,
                "python": sys.version.split()[0]}
    if cmd == "profile":
        root = args.root or _repo_root()
        return {"ok": True, "profile": orchestration.load_profile(root)}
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
        bundle_dir = root / "AMBP" / "bundle"
        if bundle_dir.is_dir():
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
                "note": "pass --ckrs-root to verify live ckrs@0.5.0 version/tree",
            }
        checks["version"] = {"ok": True, "version": __version__, "ambp_revision": AMBP_REVISION}
        return {"ok": ok, "checks": checks,
                "limitations": ["doctor is read-only and structural; no host attestation or formal qualification"]}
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
        plan = _read_json(args.plan)
        goal = _read_json(args.goal_card) if args.goal_card else None
        prof = None
        try:
            prof = orchestration.load_profile(args.root or _repo_root())
        except AESError:
            prof = None
        return orchestration.validate_plan(plan, goal_card=goal, profile=prof, strict=not args.lenient)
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
        g = RoundGuard(args.state)
        c = args.effect_cmd
        if c == "begin":
            return g.effect_begin(args.effect_id, args.mission, args.attempt_id)
        if c == "complete":
            return g.effect_complete(args.effect_id, args.attempt_id, args.mission)
        if c == "unknown":
            return g.effect_unknown(args.effect_id, args.attempt_id, args.reason, args.mission)
        if c == "reconcile":
            return g.effect_reconcile(args.effect_id, args.outcome, args.evidence, args.mission)
        return g.effect_status(args.effect_id, args.mission)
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
    raise AESError("UNKNOWN_COMMAND", str(cmd))


def main(argv: list[str] | None = None) -> int:
    ap = build_parser()
    args = ap.parse_args(argv)
    try:
        result = _dispatch(args)
        _print(result)
        if isinstance(result, dict) and result.get("ok") is False:
            return 1
        return 0
    except (AESError, GuardError) as exc:
        _print({"ok": False, "error": {"code": exc.code, "message": exc.message}})
        return 2
    except Exception as exc:  # noqa: BLE001
        code = getattr(exc, "code", None) or type(exc).__name__.upper()
        _print({"ok": False, "error": {"code": code, "message": str(exc)}})
        return 2
