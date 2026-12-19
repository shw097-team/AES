"""CLI entry points for the CKRS web-muse profile."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import CORE_VERSION, PROFILE_ID, __version__
from .server import serve
from .service import WebMuseService
from .util import (
    BRIDGE_RETRIEVAL_LABEL, DEFAULT_BRIDGE_CLI, DEFAULT_CKRS_CLI,
    DEFAULT_POLICY, FORMAL_RELEASE, WebMuseError, read_json,
)


def _emit(obj, code: int = 0) -> int:
    print(json.dumps(obj, ensure_ascii=False, indent=2))
    return code


def _service(ns) -> WebMuseService:
    return WebMuseService(
        Path(ns.data_dir),
        policy_path=Path(ns.policy) if getattr(ns, "policy", None) else None,
        ckrs_cli=Path(ns.ckrs_cli) if getattr(ns, "ckrs_cli", None) else None,
        bridge_cli=Path(ns.bridge_cli) if getattr(ns, "bridge_cli", None) else None,
    )


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="ckrs-web-muse")
    ap.add_argument("--data-dir", default=str(Path.cwd() / "web-muse-data"))
    ap.add_argument("--policy", default=None, help=f"U1 policy JSON (default: {DEFAULT_POLICY})")
    ap.add_argument("--ckrs-cli", default=None, help=f"CKRS CLI (default: {DEFAULT_CKRS_CLI})")
    ap.add_argument("--bridge-cli", default=None, help=f"bridge CLI (default: {DEFAULT_BRIDGE_CLI})")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_serve = sub.add_parser("serve")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8765)

    sub.add_parser("list-tasks")

    p_state = sub.add_parser("state")
    p_state.add_argument("--task-id", required=True)

    p_create = sub.add_parser("create-task")
    p_create.add_argument("--question", required=True)
    p_create.add_argument("--scope-id", required=True)
    p_create.add_argument("--authorized-host", action="append", default=[])
    p_create.add_argument("--search-query", default=None)
    p_create.add_argument("--retries", type=int, default=2)
    p_create.add_argument("--local-root", action="append", default=[])
    p_create.add_argument("--local-file", action="append", default=[])
    p_create.add_argument("--no-upgrade", action="store_true")
    p_create.add_argument("--mode", choices=["pipeline", "jit"], default="pipeline")

    p_jfetch = sub.add_parser("jit-fetch")
    p_jfetch.add_argument("--url", required=True)
    p_jfetch.add_argument("--task-id", default=None)
    p_jfetch.add_argument("--question", default=None)
    p_jfetch.add_argument("--scope-id", default=None)
    p_jfetch.add_argument("--actor", choices=["agent"], default="agent")

    p_jintake = sub.add_parser("jit-intake")
    p_jintake.add_argument("--file", required=True,
                           help="intake JSON: object, list, or {items:[...]}")
    p_jintake.add_argument("--task-id", default=None)
    p_jintake.add_argument("--question", default=None)
    p_jintake.add_argument("--scope-id", default=None)
    p_jintake.add_argument("--actor", choices=["agent"], default="agent")

    p_jclaims = sub.add_parser("jit-claims")
    p_jclaims.add_argument("--task-id", required=True)
    p_jclaims.add_argument("--draft", required=True, help="path to draft markdown")
    p_jclaims.add_argument("--claims", default=None, help="path to claims JSON list")

    p_jcheck = sub.add_parser("jit-check")
    p_jcheck.add_argument("--task-id", required=True)
    p_jcheck.add_argument("--draft", required=True, help="path to draft markdown")
    p_jcheck.add_argument("--meta", required=True, help="path to META JSON")
    p_jcheck.add_argument("--waive", action="append", default=[])

    p_jdeliver = sub.add_parser("jit-deliver")
    p_jdeliver.add_argument("--task-id", required=True)
    p_jdeliver.add_argument("--draft", required=True, help="path to draft markdown")
    p_jdeliver.add_argument("--claims", default=None, help="path to claims JSON list")
    p_jdeliver.add_argument("--downgrade", action="append", default=[])
    p_jdeliver.add_argument("--meta", default=None,
                            help="META JSON; enforces jit-check pre-gate")
    p_jdeliver.add_argument("--waive", action="append", default=[])
    p_jdeliver.add_argument("--audit", action="store_true",
                            help="run CKRS 0.5 report-audit (advisory)")
    p_jdeliver.add_argument("--strict-audit", action="store_true",
                            help="report-audit --strict-coverage, fail closed")
    p_jdeliver.add_argument("--dimension", action="append", default=[])

    p_jplan = sub.add_parser("jit-plan")
    p_jplan.add_argument("--task-id", required=True)
    p_jplan.add_argument("--goal-ref", required=True)
    p_jplan.add_argument("--question", required=True)
    p_jplan.add_argument("--mode", default=None,
                         choices=["thin", "quick", "adaptive", "standard", "exhaustive"])
    p_jplan.add_argument("--est-sources", type=int, default=0)
    p_jplan.add_argument("--cross-document", action="store_true")
    p_jplan.add_argument("--stakes", default="normal")

    p_jlane = sub.add_parser("jit-lane-register")
    p_jlane.add_argument("--task-id", required=True)
    p_jlane.add_argument("--lane-id", required=True)
    p_jlane.add_argument("--role", required=True)
    p_jlane.add_argument("--artifact", required=True)

    p_jlverify = sub.add_parser("jit-lane-verify")
    p_jlverify.add_argument("--task-id", required=True)

    p_jaudit = sub.add_parser("jit-audit")
    p_jaudit.add_argument("--task-id", required=True)
    p_jaudit.add_argument("--draft", required=True, help="path to draft markdown")
    p_jaudit.add_argument("--dimension", action="append", default=[])
    p_jaudit.add_argument("--strict", action="store_true")

    p_disc = sub.add_parser("discover")
    p_disc.add_argument("--task-id", required=True)

    p_approve = sub.add_parser("approve")
    p_approve.add_argument("--task-id", required=True)
    p_approve.add_argument("--candidate-id", action="append", default=[])
    p_approve.add_argument("--url", action="append", default=[])
    p_approve.add_argument("--host", action="append", default=[])
    p_approve.add_argument("--actor", choices=["user", "agent"], default="user")
    p_approve.add_argument("--user-confirmed", action="store_true")
    p_approve.add_argument("--auto", action="store_true")
    p_approve.add_argument("--top", type=int, default=3)

    p_reject = sub.add_parser("reject-pending")
    p_reject.add_argument("--task-id", required=True)
    p_reject.add_argument("--pending-id", required=True)

    p_fail = sub.add_parser("failure-package")
    p_fail.add_argument("--task-id", required=True)
    p_fail.add_argument("--reason", default="")

    p_fetch = sub.add_parser("fetch")
    p_fetch.add_argument("--task-id", required=True)

    p_synth = sub.add_parser("synthesize")
    p_synth.add_argument("--task-id", required=True)
    p_synth.add_argument("--synthesis", required=True, help="path to Muse synthesis JSON")
    return ap


def main(argv: list[str] | None = None) -> int:
    ns = build_parser().parse_args(argv)
    try:
        if ns.cmd == "serve":
            service = _service(ns)
            serve(service, host=ns.host, port=ns.port)
            return 0
        service = _service(ns)
        if ns.cmd == "list-tasks":
            return _emit({"ok": True, "profile": PROFILE_ID, "version": __version__,
                          "tasks": service.list_tasks()})
        if ns.cmd == "state":
            return _emit(service.get_task(ns.task_id))
        if ns.cmd == "create-task":
            st = service.create_task(ns.question, ns.scope_id, ns.authorized_host,
                                     search_query=ns.search_query, retries=ns.retries,
                                     local_roots=ns.local_root, local_files=ns.local_file,
                                     upgrade_defaults=not ns.no_upgrade,
                                     mode=ns.mode)
            return _emit(st)
        if ns.cmd == "discover":
            return _emit(service.discover(ns.task_id))
        if ns.cmd == "failure-package":
            return _emit(service.failure_package(ns.task_id, ns.reason))
        if ns.cmd == "approve" and ns.auto:
            return _emit(service.approve_auto(ns.task_id, top=ns.top))
        if ns.cmd == "approve":
            st = service.approve(
                ns.task_id, candidate_ids=ns.candidate_id, urls=ns.url,
                hosts=ns.host, actor=ns.actor, user_confirmed=ns.user_confirmed,
            )
            return _emit(st)
        if ns.cmd == "reject-pending":
            return _emit(service.reject_pending(ns.task_id, ns.pending_id))
        if ns.cmd == "fetch":
            return _emit(service.fetch(ns.task_id))
        if ns.cmd == "synthesize":
            synthesis = read_json(Path(ns.synthesis))
            return _emit(service.synthesize(ns.task_id, synthesis))
        if ns.cmd == "jit-fetch":
            return _emit(service.jit_fetch(
                ns.url, task_id=ns.task_id, question=ns.question,
                scope_id=ns.scope_id, actor=ns.actor))
        if ns.cmd == "jit-intake":
            payload = read_json(Path(ns.file))
            return _emit(service.jit_intake(
                payload, task_id=ns.task_id, question=ns.question,
                scope_id=ns.scope_id, actor=ns.actor))
        if ns.cmd == "jit-check":
            from pathlib import Path as _P
            draft = _P(ns.draft).read_text(encoding="utf-8")
            meta = read_json(_P(ns.meta))
            result = service.jit_check(ns.task_id, draft, meta,
                                       waive=ns.waive)
            return _emit(result, 0 if result["ok"] else 2)
        if ns.cmd in ("jit-claims", "jit-deliver"):
            from pathlib import Path as _P
            draft = _P(ns.draft).read_text(encoding="utf-8")
            claims = read_json(_P(ns.claims)) if ns.claims else None
            if ns.cmd == "jit-claims":
                return _emit(service.jit_claims(ns.task_id, draft, claims))
            from pathlib import Path as _P2
            _plan_bound = (_P2(service.data_dir) / "tasks" / ns.task_id
                           / "execplan.json").is_file()
            if _plan_bound and not ns.meta:
                return _emit({"ok": False, "error": {
                    "code": "META_REQUIRED_PLAN_BOUND",
                    "message": "plan-bound delivery requires --meta; "
                               "exploration floors are not optional"}}, 2)
            if _plan_bound and any(w.startswith("floor_")
                                   for w in ns.waive):
                return _emit({"ok": False, "error": {
                    "code": "FLOOR_WAIVE_REFUSED_PLAN_BOUND",
                    "message": "exploration floors cannot be waived "
                               "on plan-bound tasks"}}, 2)
            if ns.meta:
                check = service.jit_check(
                    ns.task_id, draft, read_json(_P(ns.meta)),
                    waive=ns.waive)
                if not check["ok"]:
                    return _emit({"ok": False, "error": {
                        "code": "JIT_CHECK_BLOCKED",
                        "message": "jit-check pre-gate failed",
                        "failures": check["failures"]}}, 2)
            return _emit(service.jit_deliver(
                ns.task_id, draft, claims, downgrade_claim_ids=ns.downgrade,
                audit=ns.audit, strict_audit=ns.strict_audit,
                audit_dimensions=ns.dimension or None))
        if ns.cmd == "jit-plan":
            return _emit(service.jit_plan(
                ns.task_id, goal_ref=ns.goal_ref, question=ns.question,
                mode=ns.mode, est_sources=ns.est_sources,
                cross_document=ns.cross_document, stakes=ns.stakes))
        if ns.cmd == "jit-lane-register":
            return _emit(service.jit_lane_register(
                ns.task_id, lane_id=ns.lane_id, role=ns.role,
                artifact_path=ns.artifact))
        if ns.cmd == "jit-lane-verify":
            result = service.jit_lane_verify(ns.task_id)
            return _emit(result, 0 if result["ok"] else 2)
        if ns.cmd == "jit-audit":
            from pathlib import Path as _P
            draft = _P(ns.draft).read_text(encoding="utf-8")
            result = service.jit_audit(ns.task_id, draft,
                                       dimensions=ns.dimension or None,
                                       strict=ns.strict)
            return _emit(result, 0 if result.get("ok") else 2)
        raise WebMuseError("COMMAND_UNKNOWN", str(ns.cmd), 400)
    except WebMuseError as exc:
        _emit({"ok": False, "error": {"code": exc.code, "message": exc.message}})
        return 2 if exc.status_code >= 400 else 1
    except Exception as exc:  # noqa: BLE001
        _emit({"ok": False, "error": {"code": "INTERNAL_ERROR",
                                      "message": f"{type(exc).__name__}: {exc}"}})
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
