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

    p_disc = sub.add_parser("discover")
    p_disc.add_argument("--task-id", required=True)

    p_approve = sub.add_parser("approve")
    p_approve.add_argument("--task-id", required=True)
    p_approve.add_argument("--candidate-id", action="append", default=[])
    p_approve.add_argument("--url", action="append", default=[])
    p_approve.add_argument("--host", action="append", default=[])
    p_approve.add_argument("--actor", choices=["user", "agent"], default="user")
    p_approve.add_argument("--user-confirmed", action="store_true")

    p_reject = sub.add_parser("reject-pending")
    p_reject.add_argument("--task-id", required=True)
    p_reject.add_argument("--pending-id", required=True)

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
                                     search_query=ns.search_query, retries=ns.retries)
            return _emit(st)
        if ns.cmd == "discover":
            return _emit(service.discover(ns.task_id))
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
