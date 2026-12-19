#!/usr/bin/env python3
"""Run an isolated CKRS v0.5.0 vs Native A/B gate.

This harness never reads, copies, prints, or installs credentials. The Owner
must provide four *fresh, pre-authenticated, isolated* CODEX_HOME directories
under --homes-root: native-01, native-02, ckrs-01, ckrs-02. For CKRS homes the
official Codex CLI installs the local matching-version plugin (or it must already be
installed) and the installed tree digest is verified against the product tree.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import secrets
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def resolve_codex_command(value: str) -> str:
    if value == "codex":
        if os.name == "nt":
            return shutil.which("codex.cmd") or shutil.which("codex") or value
        return shutil.which("codex") or value
    return value


def command_argv(codex_cmd: str, args: list[str]) -> list[str]:
    if codex_cmd.lower().endswith(".py"):
        return [sys.executable, "-B", codex_cmd, *args]
    if os.name == "nt" and codex_cmd.lower().endswith((".cmd", ".bat")):
        cmdline = subprocess.list2cmdline([codex_cmd, *args])
        return [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/s", "/c", cmdline]
    return [codex_cmd, *args]


def run_codex(codex_cmd: str, args: list[str], *, env: dict, cwd: Path,
              stdin_text: str | None = None, timeout: int = 3600):
    started = time.monotonic()
    try:
        proc = subprocess.run(
            command_argv(codex_cmd, args),
            cwd=str(cwd), env=env, input=stdin_text, text=True,
            capture_output=True, encoding="utf-8", errors="replace",
            timeout=timeout, check=False,
        )
        return {
            "returncode": proc.returncode,
            "stdout": proc.stdout or "",
            "stderr": proc.stderr or "",
            "elapsed_seconds": round(time.monotonic() - started, 3),
            "timed_out": False,
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "returncode": None,
            "stdout": exc.stdout or "",
            "stderr": exc.stderr or "",
            "elapsed_seconds": round(time.monotonic() - started, 3),
            "timed_out": True,
        }


def product_version(product: Path) -> dict:
    cli = product / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
    proc = subprocess.run(
        [sys.executable, "-B", str(cli), "version"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=60, check=False,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"},
    )
    if proc.returncode != 0:
        raise RuntimeError("cannot read product version: " + proc.stderr[-500:])
    return json.loads(proc.stdout)


def installed_ckrs_version(home: Path, expected_version: str) -> dict | None:
    cache = home / "plugins" / "cache" / "ckrs-local" / "ckrs"
    if not cache.is_dir():
        return None
    cli = cache / expected_version / "scripts" / "ckrs.py"
    if not cli.is_file():
        return None
    proc = subprocess.run(
        [sys.executable, "-B", str(cli), "version"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=60, check=False,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
             "PYTHONUTF8": "1", "CODEX_HOME": str(home)},
    )
    if proc.returncode != 0:
        return {"error": proc.stderr[-500:]}
    return json.loads(proc.stdout)


def install_ckrs(home: Path, product: Path, codex_cmd: str,
                 logs_dir: Path) -> None:
    env = {
        **os.environ,
        "CODEX_HOME": str(home),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
    }
    commands = [
        (["plugin", "marketplace", "add", str(product), "--json"],
         "marketplace-add.json"),
        (["plugin", "add", "ckrs@ckrs-local", "--json"], "plugin-add.json"),
    ]
    for args, name in commands:
        result = run_codex(codex_cmd, args, env=env, cwd=product, timeout=180)
        (logs_dir / name).write_text(
            result["stdout"] + ("\n[stderr]\n" + result["stderr"]
                                if result["stderr"] else ""),
            encoding="utf-8", newline="\n",
        )
        if result["returncode"] != 0:
            raise RuntimeError(
                f"official plugin install failed ({name}): rc={result['returncode']}")


def validate_home(home: Path, arm: str, product: Path,
                  expected_tree: str, expected_version: str, codex_cmd: str, *,
                  install_if_missing: bool, logs_dir: Path) -> dict:
    if not home.is_dir():
        raise RuntimeError(f"{arm}: CODEX_HOME missing: {home}")
    # Do not read auth.json contents. Presence only.
    auth_present = (home / "auth.json").is_file()
    config_path = home / "config.toml"
    config_text = config_path.read_text(encoding="utf-8", errors="replace") \
        if config_path.is_file() else ""
    if arm == "native":
        if (home / "plugins" / "cache" / "ckrs-local").exists():
            raise RuntimeError(f"{home}: Native home contains CKRS cache")
        for needle in ("ckrs-local", "ckrs@ckrs-local", "marketplaces.ckrs-local"):
            if needle in config_text:
                raise RuntimeError(f"{home}: Native config contains {needle!r}")
        return {
            "arm": arm, "home_ref": home.name, "auth_json_present": auth_present,
            "config_present": config_path.is_file(), "ckrs_absent": True,
        }
    if install_if_missing and installed_ckrs_version(
            home, expected_version) is None:
        install_ckrs(home, product, codex_cmd, logs_dir)
    ver = installed_ckrs_version(home, expected_version)
    if not ver or ver.get("version") != expected_version:
        raise RuntimeError(
            f"{home}: CKRS {expected_version} is not installed")
    if ver.get("plugin_tree_sha256") != expected_tree:
        raise RuntimeError(
            f"{home}: installed tree {ver.get('plugin_tree_sha256')} != {expected_tree}")
    return {
        "arm": arm, "home_ref": home.name, "auth_json_present": auth_present,
        "config_present": config_path.is_file(), "ckrs_absent": False,
        "installed_version": ver.get("version"),
        "installed_tree_sha256": ver.get("plugin_tree_sha256"),
    }


def parse_rollout(path: Path) -> dict:
    first_ts = None
    last_ts = None
    last_total = None
    last_usage = None
    duration_ms = None
    task_complete = False
    tool_call_events = 0
    session_id = None
    cwd = None
    ordinal_count = 0
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                obj = json.loads(line)
            except Exception:
                continue
            ordinal_count += 1
            ts = obj.get("timestamp")
            if ts:
                if first_ts is None:
                    first_ts = ts
                last_ts = ts
            typ = obj.get("type")
            payload = obj.get("payload") or {}
            if typ == "session_meta":
                session_id = payload.get("id") or payload.get("session_id")
                cwd = payload.get("cwd")
            if typ == "event_msg":
                ptype = payload.get("type")
                if ptype == "token_count":
                    info = payload.get("info") or {}
                    usage = info.get("total_token_usage") or {}
                    if isinstance(usage, dict) and "total_tokens" in usage:
                        last_total = int(usage["total_tokens"])
                        last_usage = usage
                elif ptype == "task_complete":
                    task_complete = True
                    value = payload.get("duration_ms")
                    if isinstance(value, (int, float)):
                        duration_ms = float(value)
            if typ == "response_item":
                ptype = payload.get("type")
                if ptype in ("function_call", "custom_tool_call", "mcp_tool_call"):
                    tool_call_events += 1
    span = None
    if first_ts and last_ts:
        try:
            a = datetime.fromisoformat(first_ts.replace("Z", "+00:00"))
            b = datetime.fromisoformat(last_ts.replace("Z", "+00:00"))
            span = round((b - a).total_seconds(), 3)
        except Exception:
            span = None
    activity = round(duration_ms / 1000.0, 3) if duration_ms is not None else span
    return {
        "rollout_ref": path.name,
        "sha256": sha256_file(path),
        "session_id": session_id,
        "cwd": cwd,
        "task_complete": task_complete,
        "event_count": ordinal_count,
        "activity_seconds": activity,
        "duration_ms": duration_ms,
        "timestamp_span_seconds": span,
        "total_tokens": last_total,
        "total_token_usage": last_usage,
        "tool_call_events": tool_call_events,
    }


def list_rollouts(home: Path) -> set[Path]:
    root = home / "sessions"
    if not root.is_dir():
        return set()
    return set(root.rglob("rollout-*.jsonl"))


def copy_delivery(work: Path, dest: Path,
                  seed_manifest: dict[str, str] | None = None
                  ) -> tuple[list[str], list[str]]:
    copied = []
    seed_mutated = []
    if not work.is_dir():
        return copied, seed_mutated
    for path in sorted(work.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(work)
        if any(part == "__pycache__" for part in rel.parts):
            continue
        rel_posix = rel.as_posix()
        if seed_manifest and rel_posix in seed_manifest:
            if sha256_file(path) == seed_manifest[rel_posix]:
                continue
            seed_mutated.append(rel_posix)
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        copied.append(rel_posix)
    return copied, seed_mutated


def run_cell(spec: dict, *, prompt: str, codex_cmd: str,
             timeout: int, expected_tree: str) -> dict:
    cell_dir = Path(spec["cell_dir"])
    work = cell_dir / "work"
    tmp = cell_dir / "tmp"
    raw = cell_dir / "raw"
    work.mkdir(parents=True, exist_ok=True)
    tmp.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    seed_manifest: dict[str, str] = {}
    seed_dir = spec.get("seed_dir")
    if seed_dir:
        seed = Path(seed_dir)
        if not seed.is_dir():
            raise RuntimeError(f"seed dir missing: {seed}")
        shutil.copytree(seed, work, dirs_exist_ok=True)
        seed_manifest = {
            p.relative_to(seed).as_posix(): sha256_file(p)
            for p in sorted(seed.rglob("*")) if p.is_file()
        }
    home = Path(spec["home"])
    before = list_rollouts(home)
    env = {
        **os.environ,
        "CODEX_HOME": str(home),
        "TEMP": str(tmp),
        "TMP": str(tmp),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
    }
    last_message = cell_dir / "last-message.txt"
    args = [
        "exec", "-C", str(work), "--skip-git-repo-check",
        "--json", "--color", "never", "--approve-for-me",
        "-o", str(last_message), "-",
    ]
    result = run_codex(
        codex_cmd, args, env=env, cwd=work,
        stdin_text=prompt, timeout=timeout)
    (raw / "stdout.jsonl").write_text(result["stdout"], encoding="utf-8")
    (raw / "stderr.txt").write_text(result["stderr"], encoding="utf-8")
    after = list_rollouts(home)
    new_rollouts = sorted(after - before)
    rollout_metrics = [parse_rollout(p) for p in new_rollouts]
    main_rollout = None
    if rollout_metrics:
        work_ref = os.path.normcase(str(work.resolve()))
        matching = [
            r for r in rollout_metrics
            if r.get("cwd") and os.path.normcase(str(Path(r["cwd"]).resolve())) == work_ref
        ]
        pool = matching or rollout_metrics
        main_rollout = max(pool, key=lambda r: r.get("total_tokens") or 0)
    delivery = cell_dir / "delivery"
    delivery.mkdir(parents=True, exist_ok=True)
    copied, seed_mutated = copy_delivery(work, delivery, seed_manifest)
    cell = {
        "cell_id": spec["cell_id"],
        "arm": spec["arm"],
        "repeat": spec["repeat"],
        "exit_code": result["returncode"],
        "timed_out": result["timed_out"],
        "elapsed_seconds": result["elapsed_seconds"],
        "last_message_present": last_message.is_file(),
        "delivery_files": copied,
        "seed_files": len(seed_manifest),
        "seed_mutated": seed_mutated,
        "stdout_sha256": sha256_file(raw / "stdout.jsonl"),
        "stderr_sha256": sha256_file(raw / "stderr.txt"),
        "new_rollouts": rollout_metrics,
        "main_rollout": main_rollout,
        "aggregate_total_tokens": sum(
            int(r.get("total_tokens") or 0) for r in rollout_metrics),
        "valid": bool(
            result["returncode"] == 0 and not result["timed_out"]
            and main_rollout and main_rollout.get("task_complete")
            and main_rollout.get("total_tokens") is not None
        ),
    }
    write_json(cell_dir / "cell.json", cell)
    return cell


def blind_copy(out_root: Path, cells: list[dict], mapping: dict,
               task_label: str = "SUNF-VNMCE") -> None:
    blind_root = out_root / "blind"
    for cell in cells:
        cid = cell["cell_id"]
        src = out_root / "cells" / cid
        dst = blind_root / cid
        dst.mkdir(parents=True, exist_ok=True)
        for name in ("last-message.txt",):
            p = src / name
            if p.is_file():
                shutil.copyfile(p, dst / name)
        if (src / "delivery").is_dir():
            shutil.copytree(src / "delivery", dst / "delivery",
                            dirs_exist_ok=True)
        write_json(dst / "CASE.json", {
            "case_id": cid,
            "task": task_label,
            "rubric_ref": "rubric.json",
        })
    write_json(out_root / "control" / "mapping.json", mapping)


def summarize(cells: list[dict]) -> dict:
    by_arm = {"native": [], "ckrs": []}
    for c in cells:
        m = c.get("main_rollout") or {}
        by_arm[c["arm"]].append({
            "cell_id": c["cell_id"],
            "repeat": c["repeat"],
            "valid": c["valid"],
            "activity_seconds": m.get("activity_seconds"),
            "total_tokens": m.get("total_tokens"),
            "aggregate_total_tokens": c.get("aggregate_total_tokens"),
            "elapsed_seconds": c.get("elapsed_seconds"),
        })

    def avg(rows, key):
        vals = [r[key] for r in rows if isinstance(r.get(key), (int, float))]
        return round(sum(vals) / len(vals), 3) if vals else None

    summary = {"arms": by_arm, "telemetry_means": {}}
    for arm, rows in by_arm.items():
        summary["telemetry_means"][arm] = {
            "activity_seconds": avg(rows, "activity_seconds"),
            "total_tokens": avg(rows, "total_tokens"),
            "aggregate_total_tokens": avg(rows, "aggregate_total_tokens"),
            "elapsed_seconds": avg(rows, "elapsed_seconds"),
            "valid_cells": sum(1 for r in rows if r["valid"]),
            "cell_count": len(rows),
        }
    n = summary["telemetry_means"]["native"]
    c = summary["telemetry_means"]["ckrs"]
    ratios = {}
    for key in ("activity_seconds", "total_tokens",
                "aggregate_total_tokens", "elapsed_seconds"):
        if n.get(key) and c.get(key) is not None:
            ratios[key] = round(c[key] / n[key], 4)
    summary["ratios_ckrs_over_native"] = ratios
    valid_all = all(r["valid"] for rows in by_arm.values() for r in rows)
    summary["gate_status"] = {
        "telemetry_valid_all_cells": valid_all,
        "wall_le_1_5x": ratios.get("activity_seconds") is not None
        and ratios["activity_seconds"] <= 1.5,
        "tokens_le_2_0x": ratios.get("total_tokens") is not None
        and ratios["total_tokens"] <= 2.0,
        "quality_blind_judgment": "PENDING",
        "overall": "TELEMETRY_ONLY_NOT_JUDGED",
    }
    return summary


def self_test() -> int:
    sample = Path(os.environ.get("TEMP") or ".") / (
        "ckrs-ab-synthetic-" + secrets.token_hex(4) + ".jsonl")
    try:
        records = [
            {"timestamp": "2026-12-18T00:00:00Z", "ordinal": 0,
             "type": "session_meta",
             "payload": {"id": "s1", "cwd": str(Path.cwd())}},
            {"timestamp": "2026-12-18T00:00:02Z", "ordinal": 1,
             "type": "event_msg",
             "payload": {"type": "token_count", "info": {
                 "total_token_usage": {"total_tokens": 100}}}},
            {"timestamp": "2026-12-18T00:00:03Z", "ordinal": 2,
             "type": "event_msg",
             "payload": {"type": "token_count", "info": {
                 "total_token_usage": {"total_tokens": 250}}}},
            {"timestamp": "2026-12-18T00:00:04Z", "ordinal": 3,
             "type": "event_msg",
             "payload": {"type": "task_complete", "duration_ms": 2000}},
        ]
        sample.write_text(
            "\n".join(json.dumps(x) for x in records) + "\n",
            encoding="utf-8")
        m = parse_rollout(sample)
        assert m["total_tokens"] == 250
        assert m["activity_seconds"] == 2.0
        assert m["task_complete"] is True
        print(json.dumps({"self_test": "PASS", "metrics": m}, ensure_ascii=False))
        return 0
    finally:
        try:
            sample.unlink()
        except OSError:
            pass


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--homes-root", type=Path)
    parser.add_argument("--out-root", type=Path)
    parser.add_argument("--product", type=Path, required=False)
    parser.add_argument("--expected-tree-sha")
    parser.add_argument("--prompts", type=Path)
    parser.add_argument("--seed-dir", type=Path,
                        help="read-only corpus directory copied into each cell work dir")
    parser.add_argument("--codex-cmd", default="codex")
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--max-parallel", type=int, default=2)
    parser.add_argument("--timeout", type=int, default=3600)
    parser.add_argument("--install-ckrs", action="store_true")
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.homes_root or not args.product:
        parser.error("--homes-root and --product are required unless --self-test")
    if not args.prompts:
        args.prompts = Path(__file__).resolve().parent / "prompts.json"
    prompts = read_json(args.prompts)
    if prompts.get("repeats_per_arm") != args.repeats:
        raise SystemExit(
            f"repeats mismatch: prompts.json says {prompts.get('repeats_per_arm')}, "
            f"CLI says {args.repeats}")
    codex_cmd = resolve_codex_command(args.codex_cmd)
    pv = product_version(args.product.resolve())
    if prompts.get("plugin_version") not in (None, pv.get("version")):
        raise SystemExit(
            f"prompt plugin_version {prompts.get('plugin_version')!r} != "
            f"product version {pv.get('version')!r}")
    expected_tree = args.expected_tree_sha or pv["plugin_tree_sha256"]
    if args.out_root and args.out_root.exists():
        raise SystemExit(f"out-root already exists; refusing overwrite: {args.out_root}")
    out_root = (args.out_root or Path.cwd() / "ab-check-only")
    out_root.mkdir(parents=True, exist_ok=True)
    control = out_root / "control"
    control.mkdir(parents=True, exist_ok=True)
    validations = []
    specs = []
    for arm, prefix in (("native", "native"), ("ckrs", "ckrs")):
        for idx in range(1, args.repeats + 1):
            home = args.homes_root / f"{prefix}-{idx:02d}"
            validations.append(validate_home(
                home, arm, args.product.resolve(), expected_tree,
                pv["version"], codex_cmd,
                install_if_missing=args.install_ckrs,
                logs_dir=control))
            specs.append({"arm": arm, "repeat": idx,
                          "home": str(home), "prompt": prompts["arms"][arm],
                          "seed_dir": str(args.seed_dir) if args.seed_dir else None})
    write_json(control / "preflight.json", {
        "schema_version": 1, "kind": "ABPreflight",
        "at": datetime.now(timezone.utc).isoformat(),
        "product_version": pv.get("version"),
        "expected_tree_sha256": expected_tree,
        "homes_root_ref": str(args.homes_root),
        "validations": validations,
        "credential_handling": "runner does not read, copy, print or store credentials",
    })
    if args.check_only:
        print(json.dumps({"preflight": "PASS", "validations": validations},
                         ensure_ascii=False, indent=2))
        return 0
    # Neutral, shuffled cell ids keep blind copies arm-free.
    rng = random.Random(secrets.randbits(64))
    rng.shuffle(specs)
    cells_dir = out_root / "cells"
    cells_dir.mkdir(parents=True, exist_ok=True)
    mapping = {}
    for idx, spec in enumerate(specs, start=1):
        cid = f"cell-{idx:02d}"
        spec["cell_id"] = cid
        spec["cell_dir"] = str(cells_dir / cid)
        mapping[cid] = {
            "arm": spec["arm"], "repeat": spec["repeat"],
            "home_ref": Path(spec["home"]).name,
        }
    # Execute in paired waves (one native + one CKRS per wave) while keeping
    # neutral shuffled cell ids for blind copies.
    ordered_specs = []
    for repeat in range(1, args.repeats + 1):
        for arm in ("native", "ckrs"):
            ordered_specs.append(next(
                s for s in specs if s["arm"] == arm and s["repeat"] == repeat))
    write_json(control / "mapping.json", mapping)
    cells = []
    with ThreadPoolExecutor(max_workers=max(1, args.max_parallel)) as pool:
        futs = {
            pool.submit(
                run_cell, spec, prompt=spec["prompt"],
                codex_cmd=codex_cmd, timeout=args.timeout,
                expected_tree=expected_tree): spec
            for spec in ordered_specs
        }
        for fut in as_completed(futs):
            spec = futs[fut]
            try:
                cells.append(fut.result())
            except Exception as exc:  # noqa: BLE001
                cid = spec["cell_id"]
                cell = {
                    "cell_id": cid, "arm": spec["arm"], "repeat": spec["repeat"],
                    "valid": False, "error": f"{type(exc).__name__}: {exc}",
                }
                write_json(cells_dir / cid / "cell.json", cell)
                cells.append(cell)
    cells.sort(key=lambda c: c["cell_id"])
    blind_copy(out_root, cells, mapping,
               task_label=str(prompts.get("task_id")
                              or prompts.get("task") or "unknown"))
    summary = summarize(cells)
    summary["subject_commit"] = subprocess.run(
        ["git", "-C", str(args.product.resolve()), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=False).stdout.strip()
    summary["expected_tree_sha256"] = expected_tree
    summary["finished_at"] = datetime.now(timezone.utc).isoformat()
    summary["limitations"] = [
        "Logical cwd/CODEX_HOME separation is not an OS security boundary",
        "Quality judgment is pending a fresh-context blind judge stage",
    ]
    write_json(out_root / "summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["gate_status"]["telemetry_valid_all_cells"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
