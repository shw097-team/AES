#!/usr/bin/env python3
"""CLI wrapper for the sole AES work-order repair admission harness.

This is the real work-order path used to prove the breaker is wired:
review rounds are persisted in the work-order directory, and a repair action
is invoked only when ``run_harness_repair`` admits it.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from aes.p2 import circuit_breaker as cb
from aes.p2 import repair_harness as harness


def _read_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def _inside(root: Path, relative: str) -> Path:
    if not relative or Path(relative).is_absolute() or ".." in Path(relative).parts:
        raise ValueError("repair target must be a relative path inside work_order_dir")
    target = (root / relative).resolve()
    try:
        target.relative_to(root.resolve())
    except ValueError as exc:
        raise ValueError("repair target escapes work_order_dir") from exc
    return target


def _cmd_record(args: argparse.Namespace) -> dict[str, Any]:
    doc = _read_json(args.findings)
    if isinstance(doc, dict):
        findings = doc.get("blocking_findings")
        blocking_total = doc.get("blocking_total", args.blocking_total)
        repair_kind_before = doc.get(
            "repair_kind_before", args.repair_kind_before
        )
        probe_batch_result = doc.get(
            "probe_batch_result", args.probe_batch_result
        )
    else:
        findings = doc
        blocking_total = args.blocking_total
        repair_kind_before = args.repair_kind_before
        probe_batch_result = args.probe_batch_result
    return cb.record_review_round(
        args.work_order_dir,
        round_id=args.round_id,
        blocking_findings=findings or [],
        work_order_id=args.work_order_id,
        ticket_id=args.ticket_id,
        blocking_total=blocking_total,
        repair_kind_before=repair_kind_before,
        probe_batch_result=probe_batch_result,
    )


def _cmd_admit(args: argparse.Namespace) -> dict[str, Any]:
    root = Path(args.work_order_dir).resolve()
    finding = _read_json(args.finding)
    deputy_ruling = (
        _read_json(args.deputy_ruling) if args.deputy_ruling else None
    )
    action = None
    action_result = None
    if args.repair_target and not args.dry_run:
        target = _inside(root, args.repair_target)
        content = (
            Path(args.repair_source).read_bytes()
            if args.repair_source
            else str(args.repair_content or "").encode("utf-8")
        )

        def action() -> dict[str, Any]:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            return {
                "target": args.repair_target,
                "bytes": len(content),
            }

    result = harness.run_harness_repair(
        root,
        blocking_id=args.blocking_id,
        finding=finding,
        strategy_class=args.strategy_class,
        action=action,
        deputy_ruling=deputy_ruling,
        action_id=args.action_id,
    )
    if args.out:
        out = Path(args.out)
        if not out.is_absolute():
            out = _inside(root, args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    return result


def _cmd_inspect(args: argparse.Namespace) -> dict[str, Any]:
    return cb.inspect_state(args.work_order_dir)


def _cmd_unlock(args: argparse.Namespace) -> dict[str, Any]:
    return cb.half_open_unlock(
        args.work_order_dir,
        deputy_ruling=_read_json(args.deputy_ruling),
        mechanism_change=_read_json(args.mechanism_change),
        review_pass=_read_json(args.review_pass),
        probe_batch_plan=_read_json(args.probe_batch_plan),
    )


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        description="AES work-order repair harness (circuit-breaker enforced)"
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    rec = sub.add_parser("record-round")
    rec.add_argument("--work-order-dir", required=True)
    rec.add_argument("--round-id", required=True)
    rec.add_argument("--work-order-id", default=None)
    rec.add_argument("--ticket-id", default=None)
    rec.add_argument("--findings", required=True)
    rec.add_argument("--blocking-total", type=int, default=None)
    rec.add_argument(
        "--repair-kind-before",
        choices=["INITIAL", "INSTANCE", "MECHANISM", "PROBE_BATCH"],
        default=None,
    )
    rec.add_argument("--probe-batch-result", choices=["PASS", "FAIL"], default=None)
    rec.set_defaults(func=_cmd_record)

    adm = sub.add_parser("admit-repair")
    adm.add_argument("--work-order-dir", required=True)
    adm.add_argument("--blocking-id", required=True)
    adm.add_argument("--finding", required=True)
    adm.add_argument(
        "--strategy-class",
        choices=["INSTANCE", "MECHANISM", "PROBE_BATCH"],
        required=True,
    )
    adm.add_argument("--deputy-ruling", default=None)
    adm.add_argument("--action-id", default=None)
    adm.add_argument("--repair-target", default=None)
    adm.add_argument("--repair-source", default=None)
    adm.add_argument("--repair-content", default=None)
    adm.add_argument("--out", default=None)
    adm.add_argument("--dry-run", action="store_true")
    adm.set_defaults(func=_cmd_admit)

    ins = sub.add_parser("inspect")
    ins.add_argument("--work-order-dir", required=True)
    ins.set_defaults(func=_cmd_inspect)

    unl = sub.add_parser("unlock")
    unl.add_argument("--work-order-dir", required=True)
    unl.add_argument("--deputy-ruling", required=True)
    unl.add_argument("--mechanism-change", required=True)
    unl.add_argument("--review-pass", required=True)
    unl.add_argument("--probe-batch-plan", required=True)
    unl.set_defaults(func=_cmd_unlock)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = args.func(args)
    except Exception as exc:  # noqa: BLE001
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": f"{type(exc).__name__}:{exc}",
                    "claim_ceiling": "TEST_ENV_ONLY",
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 5
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if (
        result.get("ok") is False
        or result.get("allowed") is False
        or result.get("admission_allowed") is False
    ):
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
