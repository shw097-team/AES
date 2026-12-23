#!/usr/bin/env python3
"""AES R2-P8 integrated dogfood runner (AC-AES-72 / REQ-AES-046 / T-G28).

Runs seven representative scenarios (greenfield, brownfield, skill, doc,
bug, corpus, resume).  Four scenarios use the real AES SQLite RoundGuard /
plan_registry / orchestrator seams; the remaining scenarios still produce
real files, subprocess logs and verifiable artifacts.  Every scenario is
reviewed by a fresh reviewer subprocess that reads the raw output in a new
process context before an acceptance receipt may be bound.

All output is TEST_ENV_ONLY with host_authenticity_verified=false.  This
runner never writes outside its output directory (except temp copies of
fixtures inside that output directory) and never claims host attestation.
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import traceback
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


SCENARIOS = ("greenfield", "brownfield", "skill", "doc", "bug", "corpus", "resume")
MAX_ROUNDS = 3
MAX_STRATEGIES = 2
EVIDENCE_CLASS = "LOCAL_TEST_ENV_ONLY_STRUCTURAL"
STATUS = "LOCAL_TEST_ENV_ONLY"

# Loaded lazily after --repo-root is known.
RoundGuard = None
GuardError = None
AESError = None
plan_registry = None
orchestrator = None
canonical_digest = None
load_profile = None
validate_goal_card = None


def load_aes(repo_root: Path) -> None:
    global RoundGuard, GuardError, AESError, plan_registry, orchestrator
    global canonical_digest, load_profile, validate_goal_card
    src = str((repo_root / "src").resolve())
    if src not in sys.path:
        sys.path.insert(0, src)
    from aes import orchestrator as _orchestrator
    from aes import plan_registry as _plan_registry
    from aes.orchestration import (AESError as _AESError,
                                   canonical_digest as _canonical_digest,
                                   load_profile as _load_profile,
                                   validate_goal_card as _validate_goal_card)
    from aes.round_guard import GuardError as _GuardError
    from aes.round_guard import RoundGuard as _RoundGuard
    RoundGuard = _RoundGuard
    GuardError = _GuardError
    AESError = _AESError
    plan_registry = _plan_registry
    orchestrator = _orchestrator
    canonical_digest = _canonical_digest
    load_profile = _load_profile
    validate_goal_card = _validate_goal_card


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def canonical_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest(obj) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def child_env() -> dict:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    return env


def run_command(cmd: list[str], cwd: Path, *, timeout: int = 120) -> dict:
    proc = subprocess.run(
        [str(x) for x in cmd],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=child_env(),
        timeout=timeout,
    )
    return {
        "schema_version": 1,
        "kind": "DOGFOOD_RAW_COMMAND",
        "command": [str(x) for x in cmd],
        "cwd": str(cwd),
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "ran_at": utcnow(),
    }


def raw_command(scenario_dir: Path, log_name: str, cmd: list[str], cwd: Path,
                *, timeout: int = 120) -> dict:
    result = run_command(cmd, cwd, timeout=timeout)
    write_json(scenario_dir / "raw" / log_name, result)
    return result


def _skip_candidate_part(part: str) -> bool:
    return part in ("__pycache__", ".pytest_cache")


def build_candidate_entries(scenario_dir: Path) -> list[dict]:
    entries = []
    for root_name in ("artifacts", "raw"):
        root = scenario_dir / root_name
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            rel_parts = path.relative_to(scenario_dir).parts
            if any(_skip_candidate_part(part) for part in rel_parts):
                continue
            if path.suffix == ".pyc":
                continue
            data = path.read_bytes()
            entries.append({
                "path": path.relative_to(scenario_dir).as_posix(),
                "sha256": sha256_bytes(data),
                "bytes": len(data),
            })
    entries.sort(key=lambda e: e["path"])
    return entries


def prepare_scenario_dir(out_dir: Path, name: str) -> Path:
    root = out_dir.resolve()
    target = (root / name).resolve()
    if root not in target.parents:
        raise RuntimeError(f"unsafe scenario path {target}")
    if target.exists():
        shutil.rmtree(target)
    (target / "raw").mkdir(parents=True, exist_ok=True)
    (target / "artifacts").mkdir(parents=True, exist_ok=True)
    return target


# ---------------------------------------------------------------------------
# Fixture parsers used by both maker and fresh reviewer.
# ---------------------------------------------------------------------------

def parse_markdown_doc(text: str) -> dict:
    lines = text.splitlines()
    frontmatter: dict[str, str] = {}
    body_start = 0
    if lines and lines[0].strip() == "---":
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                for line in lines[1:idx]:
                    if ":" in line:
                        key, value = line.split(":", 1)
                        frontmatter[key.strip()] = value.strip()
                body_start = idx + 1
                break
    headings = []
    checklist = []
    for line in lines[body_start:]:
        if line.startswith("#"):
            hashes = line.split(" ", 1)[0]
            title = line[len(hashes):].strip()
            if title:
                headings.append({"level": len(hashes), "title": title})
        match = re.match(r"^\s*-\s*\[( |x|X)\]\s*(.*)$", line)
        if match:
            checklist.append({"checked": match.group(1).lower() == "x",
                              "text": match.group(2).strip()})
    return {
        "frontmatter": frontmatter,
        "headings": headings,
        "checklist": checklist,
        "line_count": len(lines),
    }


def parse_skill_text(text: str) -> dict:
    lines = text.splitlines()
    frontmatter: dict[str, str] = {}
    body_start = 0
    if lines and lines[0].strip() == "---":
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                for line in lines[1:idx]:
                    if ":" in line:
                        key, value = line.split(":", 1)
                        frontmatter[key.strip()] = value.strip()
                body_start = idx + 1
                break
    headings = [line.strip() for line in lines[body_start:]
                if line.strip().startswith("#")]
    return {
        "frontmatter": frontmatter,
        "headings": headings,
        "body_has_test_env_only": "TEST_ENV_ONLY" in text,
        "body_has_host_false": "host_authenticity_verified=false" in text,
    }


def build_corpus_entries(root: Path) -> list[dict]:
    entries = []
    files = sorted((p for p in root.rglob("*") if p.is_file()),
                   key=lambda p: p.relative_to(root).as_posix())
    for path in files:
        rel = path.relative_to(root).as_posix()
        data = path.read_bytes()
        text = data.decode("utf-8", errors="replace")
        entries.append({
            "path": rel,
            "sha256": sha256_bytes(data),
            "bytes": len(data),
            "lines": len(text.splitlines()),
        })
    return entries


def corpus_digest_of(entries: list[dict]) -> str:
    return _digest(entries)


def corpus_search(root: Path, query: str) -> list[dict]:
    needle = query.casefold()
    hits = []
    files = sorted((p for p in root.rglob("*") if p.is_file()),
                   key=lambda p: p.relative_to(root).as_posix())
    for path in files:
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        for line_no, line in enumerate(text.splitlines(), 1):
            if needle in line.casefold():
                hits.append({"path": rel, "line_no": line_no,
                             "line": line.strip(), "query": query})
    return hits


def build_organized_catalog(entries: list[dict], hits: list[dict], query: str) -> dict:
    documents = []
    for entry in sorted(entries, key=lambda e: e["path"]):
        rel = entry["path"]
        suffix = Path(rel).suffix.lstrip(".")
        documents.append({
            "path": rel,
            "sha256": entry["sha256"],
            "extension": suffix or "none",
        })
    hit_paths = sorted({hit["path"] for hit in hits})
    return {
        "query": query,
        "documents": documents,
        "hit_paths": hit_paths,
        "document_count": len(documents),
        "hit_count": len(hits),
        "sorted_by_path": True,
    }


# ---------------------------------------------------------------------------
# Mission / plan / RoundGuard helpers.
# ---------------------------------------------------------------------------

def make_goal_card(name: str) -> dict:
    return {
        "goal_id": f"goal-dogfood-{name}",
        "mission_id": f"dogfood-{name}",
        "objective": f"Execute AES R2-P8 {name} dogfood scenario with verifiable local artifacts",
        "constraints": ["TEST_ENV_ONLY", "host_authenticity_verified=false",
                        "write only the scenario output directory"],
        "verification": ["fresh reviewer verifies raw artifacts",
                         "RoundGuard terminal ACCEPTED"],
        "stop_conditions": ["3 rounds cap", "2 strategies per root cause"],
        "acceptance_ref": "AMBP/acceptance/cases.tsv",
        "scope_ref": "scope:r2-p8-dogfood",
        "source": "PORTABLE_GOAL",
    }


def make_lanes() -> list[dict]:
    return [{
        "lane_id": "lane-dogfood",
        "role": "implementer",
        "write_scope": ["artifacts"],
        "read_only": False,
        "canonical_writer": False,
        "single_lane_reason": "dogfood scenario runs one disjoint local lane",
    }]


def make_plan_doc(name: str, input_digest: str, expected: str,
                  change_reason: str = "initial dogfood plan") -> dict:
    return {
        "plan_id": f"plan-dogfood-{name}",
        "goal_id": f"goal-dogfood-{name}",
        "change_reason": change_reason,
        "tasks": [{
            "task_id": f"T-DOGFOOD-{name.upper()}",
            "depends_on": [],
            "lane_id": "lane-dogfood",
            "write_scope": [f"artifacts/{name}"],
            "expected": expected,
            "input_digest": input_digest,
            "acceptance_ref": "AC-AES-72",
            "rollback_ref": "delete scenario output directory",
        }],
    }


def write_oracle(scenario_dir: Path, name: str, expected_round_no: int,
                 scenario_expectations: dict) -> dict:
    oracle = {
        "schema_version": 1,
        "kind": "DOGFOOD_ORACLE",
        "scenario": name,
        "expected_round_no": expected_round_no,
        "max_rounds": MAX_ROUNDS,
        "max_same_root_cause_strategies": MAX_STRATEGIES,
        "terminal_state": "ACCEPTED",
        "early_stop_on_acceptance": True,
        "host_authenticity_verified": False,
        "evidence_scope": "TEST_ENV_ONLY",
        "scenario_expectations": scenario_expectations,
        "created_at": utcnow(),
    }
    write_json(scenario_dir / "oracle.json", oracle)
    return oracle


def start_mission(repo_root: Path, scenario_dir: Path, name: str, expected: str,
                  input_digest: str, *, revised: dict | None = None) -> dict:
    state_db = scenario_dir / "state.db"
    mission_id = f"dogfood-{name}"
    binding = f"binding-dogfood-{name}"
    goal = make_goal_card(name)
    plan_doc = make_plan_doc(name, input_digest, expected)
    imported = plan_registry.import_native_plan(state_db, mission_id, goal, plan_doc)
    write_json(scenario_dir / "raw" / "plan-import.json", imported)
    plan_id = imported["plan_revision"]["plan_id"]
    plan_rev = imported["plan_revision"]
    revise_result = None
    if revised is not None:
        new_doc = make_plan_doc(
            name, revised["input_digest"], revised["expected"],
            revised.get("change_reason", "revised dogfood plan"),
        )
        revise_result = plan_registry.revise_plan(
            state_db, plan_id, 1, plan_rev["digest"], new_doc,
        )
        write_json(scenario_dir / "raw" / "plan-revise.json", revise_result)
    goal_digest = validate_goal_card(goal)["canonical_digest"]
    deadline = time.time() + 3600.0
    rg = RoundGuard(state_db)
    init_result = rg.init(mission_id, binding, deadline, MAX_ROUNDS,
                          goal_key=goal_digest)
    write_json(scenario_dir / "raw" / "round-init.json", init_result)
    profile = load_profile(repo_root)
    activation_result = orchestrator.activate(
        state_db, mission_id, "M1", lanes=make_lanes(), profile=profile,
    )
    write_json(scenario_dir / "raw" / "activation.json", activation_result)
    activation = activation_result["activation"]
    begin_result = rg.begin(mission_id, binding)
    write_json(scenario_dir / "raw" / "round-begin.json", begin_result)
    return {
        "scenario": name,
        "rg": rg,
        "state_db": state_db,
        "mission_id": mission_id,
        "binding": binding,
        "goal": goal,
        "goal_digest": goal_digest,
        "deadline": deadline,
        "plan_import": imported,
        "plan_revise": revise_result,
        "activation": activation,
        "activation_result": activation_result,
        "plan_id": activation["plan_id"],
        "plan_revision": activation["plan_revision"],
        "plan_digest": activation["plan_digest"],
        "activation_id": activation["activation_id"],
        "begin": begin_result,
    }


def write_state_snapshot(scenario_dir: Path, ctx: dict) -> None:
    status = ctx["rg"].status(ctx["mission_id"])
    snapshot = {
        "schema_version": 1,
        "kind": "DOGFOOD_STATE_AT_REVIEW",
        "mission_id": ctx["mission_id"],
        "round_guard_status": status,
        "active_plan": plan_registry.get_current_plan(ctx["state_db"], ctx["mission_id"]),
        "plan_revisions": plan_registry.list_plan_revisions(ctx["state_db"], ctx["plan_id"]),
        "goal_binding": plan_registry.get_goal_binding(ctx["state_db"], ctx["mission_id"]),
        "captured_at": utcnow(),
        "host_authenticity_verified": False,
    }
    write_json(scenario_dir / "raw" / "state-at-review.json", snapshot)


# ---------------------------------------------------------------------------
# Fresh reviewer subprocess: reads raw output in a new process context.
# ---------------------------------------------------------------------------

def _review_check(checks: list[dict], check_id: str, ok, detail="") -> None:
    checks.append({"id": check_id, "ok": bool(ok), "detail": str(detail)[:2000]})


def verify_state_at_review(state_db: Path, request: dict, oracle: dict) -> list[tuple]:
    checks: list[tuple] = []

    def add(check_id: str, ok, detail=""):
        checks.append((check_id, bool(ok), str(detail)[:1000]))

    if not state_db.is_file():
        add("state.db.exists", False, str(state_db))
        return checks
    add("state.db.exists", True, state_db.name)
    try:
        con = sqlite3.connect(state_db.resolve().as_uri() + "?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
    except Exception as exc:  # noqa: BLE001
        add("state.db.readable", False, str(exc))
        return checks
    try:
        expected_round = request["expected_round_no"]
        mission = con.execute(
            "SELECT mission_id,binding,rounds_used,max_rounds,state FROM missions "
            "WHERE mission_id=?", (request["mission_id"],)).fetchone()
        add("state.mission_present", mission is not None)
        if mission is not None:
            add("state.mission_id", mission["mission_id"] == request["mission_id"])
            add("state.binding", mission["binding"] == request.get("binding"))
            add("state.rounds_used", mission["rounds_used"] == expected_round,
                f"rounds_used={mission['rounds_used']} expected={expected_round}")
            add("state.max_rounds", mission["max_rounds"] == MAX_ROUNDS,
                f"max_rounds={mission['max_rounds']}")
            add("state.in_flight", mission["state"] == "IN_FLIGHT", mission["state"])
        rounds = con.execute(
            "SELECT round_no,state,outcome FROM rounds WHERE mission_id=? ORDER BY round_no",
            (request["mission_id"],)).fetchall()
        add("state.round_count", len(rounds) == expected_round,
            f"round_count={len(rounds)} expected={expected_round}")
        if rounds:
            add("state.round_numbers",
                [r["round_no"] for r in rounds] == list(range(1, expected_round + 1)),
                str([r["round_no"] for r in rounds]))
            last = rounds[-1]
            add("state.last_round_in_flight",
                last["round_no"] == expected_round and last["state"] == "IN_FLIGHT",
                dict(last))
            prior_ok = all(r["state"] == "FAILED" and r["outcome"] == "FAILED"
                           for r in rounds[:-1])
            add("state.prior_rounds_failed", prior_ok,
                [dict(r) for r in rounds[:-1]])
        strategies = con.execute(
            "SELECT root_cause,strategy FROM strategies WHERE mission_id=?",
            (request["mission_id"],)).fetchall()
        counts = Counter(r["root_cause"] for r in strategies)
        add("state.strategy_cap", all(v <= MAX_STRATEGIES for v in counts.values()),
            dict(counts))
        expected_strategies = (oracle.get("scenario_expectations") or {}).get(
            "expected_strategies")
        if isinstance(expected_strategies, dict):
            add("state.expected_strategies",
                all(counts.get(k, 0) == v for k, v in expected_strategies.items()),
                f"actual={dict(counts)} expected={expected_strategies}")
        act_row = con.execute(
            "SELECT * FROM activations WHERE mission_id=?",
            (request["mission_id"],)).fetchone()
        add("state.activation_present", act_row is not None)
        if act_row is not None:
            keys = set(act_row.keys())
            add("state.activation_id", act_row["activation_id"] == request["activation_id"])
            add("state.activation_mode", act_row["mode"] == "M1", act_row["mode"])
            add("state.activation_active",
                ("state" in keys and act_row["state"] == "ACTIVE"),
                act_row["state"] if "state" in keys else None)
            add("state.activation_goal", act_row["goal_digest"] == request["goal_digest"])
            add("state.activation_plan", act_row["plan_digest"] == request["plan_digest"])
            if "receipt_json" in keys and act_row["receipt_json"]:
                try:
                    receipt = json.loads(act_row["receipt_json"])
                    body = {k: v for k, v in receipt.items() if k != "digest"}
                    add("state.activation_receipt_kind",
                        receipt.get("kind") == "AES_ACTIVATION_RECEIPT_V2")
                    add("state.activation_receipt_digest",
                        receipt.get("digest") == _digest(body))
                    add("state.activation_host_false",
                        receipt.get("host_authenticity_verified") is False
                        and receipt.get("status") == "LOCAL_TEST_ENV_ONLY")
                except Exception as exc:  # noqa: BLE001
                    add("state.activation_receipt_parse", False, str(exc))
        revisions = con.execute(
            "SELECT plan_id,revision,status,digest,plan_json FROM plan_revisions "
            "WHERE mission_id=? ORDER BY revision",
            (request["mission_id"],)).fetchall()
        active = [r for r in revisions if r["status"] == "ACTIVE"]
        add("state.one_active_plan", len(active) == 1, len(active))
        expected_rev = (oracle.get("scenario_expectations") or {}).get(
            "expected_plan_revision", 1)
        if len(active) == 1:
            row = active[0]
            add("state.active_plan_identity",
                row["plan_id"] == request["plan_id"]
                and row["revision"] == request["plan_revision"]
                and row["digest"] == request["plan_digest"],
                f"{row['plan_id']}@{row['revision']}")
            add("state.expected_plan_revision", row["revision"] == expected_rev,
                f"revision={row['revision']} expected={expected_rev}")
            try:
                plan_obj = json.loads(row["plan_json"])
                plan_registry.verify_plan_revision(plan_obj)
                add("state.plan_revision_digest_valid", True)
                add("state.plan_revision_digest_matches",
                    plan_obj.get("digest") == request["plan_digest"])
            except Exception as exc:  # noqa: BLE001
                add("state.plan_revision_digest_valid", False, str(exc))
        if expected_rev > 1:
            prior = [r for r in revisions if r["revision"] < expected_rev]
            add("state.prior_plan_superseded",
                bool(prior) and all(r["status"] == "SUPERSEDED" for r in prior),
                [(r["revision"], r["status"]) for r in revisions])
        gb = con.execute(
            "SELECT binding_json FROM goal_bindings WHERE mission_id=?",
            (request["mission_id"],)).fetchone()
        add("state.goal_binding_present", gb is not None and bool(gb["binding_json"]))
        if gb is not None and gb["binding_json"]:
            try:
                binding = json.loads(gb["binding_json"])
                plan_registry.verify_binding(binding)
                add("state.goal_binding_valid", True)
                add("state.goal_binding_identity",
                    binding.get("goal_key") == request["goal_digest"]
                    and binding.get("goal_digest") == request["goal_digest"])
            except Exception as exc:  # noqa: BLE001
                add("state.goal_binding_valid", False, str(exc))
    except Exception as exc:  # noqa: BLE001
        add("state.query_error", False, str(exc))
    finally:
        con.close()
    return checks


def _scenario_review_checks(scenario: str, scenario_dir: Path, repo_root: Path,
                            request: dict, oracle: dict) -> list[tuple]:
    checks: list[tuple] = []

    def add(check_id: str, ok, detail=""):
        checks.append((check_id, bool(ok), str(detail)[:1000]))

    def raw(name: str):
        path = scenario_dir / "raw" / name
        if not path.is_file():
            return None
        try:
            return read_json(path)
        except Exception:  # noqa: BLE001
            return None

    def raw_text(name: str) -> str:
        path = scenario_dir / "raw" / name
        return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""

    ey = oracle.get("scenario_expectations") or {}

    if scenario == "greenfield":
        before = raw("before-artifacts.json")
        add("greenfield.before_empty",
            isinstance(before, dict) and before.get("count") == 0
            and before.get("files") == [], before)
        greeter = scenario_dir / "artifacts" / "greenfield" / "app" / "greeter.py"
        test_file = scenario_dir / "artifacts" / "greenfield" / "test_greeter.py"
        add("greenfield.created_files",
            greeter.is_file() and test_file.is_file()
            and (scenario_dir / "artifacts" / "greenfield" / "app" / "__init__.py").is_file())
        if greeter.is_file():
            text = greeter.read_text(encoding="utf-8")
            add("greenfield.greeter_contract",
                "def greet(" in text and 'return f"hello {name}"' in text)
        if test_file.is_file():
            text = test_file.read_text(encoding="utf-8")
            add("greenfield.test_contract",
                'assert greet("AES") == "hello AES"' in text)
        green = raw("pytest-green.json")
        add("greenfield.pytest_green",
            isinstance(green, dict) and green.get("returncode") == 0
            and "1 passed" in (green.get("stdout") or ""), green.get("returncode") if green else None)
    elif scenario == "brownfield":
        fixture = repo_root / "scripts" / "dogfood_fixtures" / "brownfield"
        asset = scenario_dir / "artifacts" / "brownfield-project" / "assets" / "legacy-audit.txt"
        src = scenario_dir / "artifacts" / "brownfield-project" / "src" / "legacy_calc.py"
        fixture_asset = fixture / "assets" / "legacy-audit.txt"
        fixture_src = fixture / "src" / "legacy_calc.py"
        add("brownfield.asset_preserved",
            asset.is_file() and fixture_asset.is_file()
            and sha256_file(asset) == sha256_file(fixture_asset),
            "original fixture asset digest unchanged")
        add("brownfield.source_changed",
            src.is_file() and fixture_src.is_file()
            and sha256_file(src) != sha256_file(fixture_src))
        if src.is_file():
            text = src.read_text(encoding="utf-8")
            add("brownfield.legacy_and_new_functions",
                "def legacy_total(" in text and "def fee_total(" in text)
        base = raw("baseline-pytest.json")
        add("brownfield.baseline_green",
            isinstance(base, dict) and base.get("returncode") == 0
            and "passed" in (base.get("stdout") or "").lower())
        reg = raw("regression-pytest.json")
        add("brownfield.regression_green",
            isinstance(reg, dict) and reg.get("returncode") == 0
            and "passed" in (reg.get("stdout") or "").lower())
        ver = raw("asset-verification.json")
        if isinstance(ver, dict) and asset.is_file() and src.is_file():
            add("brownfield.digest_verification",
                ver.get("original_asset_preserved") is True
                and ver.get("source_changed") is True
                and (ver.get("after") or {}).get("original_asset_sha256") == sha256_file(asset)
                and (ver.get("after") or {}).get("source_sha256") == sha256_file(src))
        else:
            add("brownfield.digest_verification", False, "missing raw or files")
        revise = raw("plan-revise.json")
        add("brownfield.plan_revisioned",
            isinstance(revise, dict) and revise.get("revision") == 2
            and bool(revise.get("invalidated_tasks")),
            revise.get("invalidated_tasks") if isinstance(revise, dict) else None)
    elif scenario == "bug":
        red = raw("red-pytest.json")
        green = raw("green-pytest.json")
        add("bug.red_failed",
            isinstance(red, dict) and red.get("returncode") != 0
            and "failed" in ((red.get("stdout") or "") + (red.get("stderr") or "")).lower(),
            red.get("returncode") if red else None)
        add("bug.green_passed",
            isinstance(green, dict) and green.get("returncode") == 0
            and "passed" in (green.get("stdout") or "").lower(),
            green.get("returncode") if green else None)
        patch = raw_text("patch.diff")
        changed_lines = [line for line in patch.splitlines()
                         if (line.startswith("+") and not line.startswith("+++"))
                         or (line.startswith("-") and not line.startswith("---"))]
        add("bug.patch_diff",
            bool(changed_lines) and "slugify" in patch
            and '"-".join(text.lower().split())' in patch)
        src = scenario_dir / "artifacts" / "bug-project" / "calc.py"
        if src.is_file():
            text = src.read_text(encoding="utf-8")
            add("bug.fixed_source", "def slugify(" in text
                and '"-".join(text.lower().split())' in text)
        fixture_test = repo_root / "scripts" / "dogfood_fixtures" / "bug" / "test_calc.py"
        test_file = scenario_dir / "artifacts" / "bug-project" / "test_calc.py"
        add("bug.test_file_unchanged",
            test_file.is_file() and fixture_test.is_file()
            and sha256_file(test_file) == sha256_file(fixture_test))
        cap = raw("strategy-cap.json")
        add("bug.strategy_cap",
            isinstance(cap, dict) and cap.get("rejected_code") == "STRATEGY_CAP"
            and len(cap.get("recorded") or []) == 2, cap)
        failed1 = raw("round1-failed.json")
        add("bug.round1_failed",
            isinstance(failed1, dict) and failed1.get("outcome") == "FAILED"
            and failed1.get("state") == "READY")
        begin2 = raw("round2-begin.json")
        add("bug.round2_begin",
            isinstance(begin2, dict) and begin2.get("round") == 2
            and begin2.get("state") == "IN_FLIGHT")
    elif scenario == "doc":
        fixture_doc = repo_root / "scripts" / "dogfood_fixtures" / "doc" / "guide.md"
        before_path = scenario_dir / "artifacts" / "doc" / "guide.before.md"
        after_path = scenario_dir / "artifacts" / "doc" / "guide.md"
        add("doc.files_exist", before_path.is_file() and after_path.is_file())
        if before_path.is_file() and after_path.is_file() and fixture_doc.is_file():
            add("doc.before_matches_fixture",
                sha256_file(before_path) == sha256_file(fixture_doc))
            add("doc.after_changed",
                sha256_file(before_path) != sha256_file(after_path))
            before_parsed = parse_markdown_doc(before_path.read_text(encoding="utf-8"))
            after_parsed = parse_markdown_doc(after_path.read_text(encoding="utf-8"))
            add("doc.before_fields",
                before_parsed["frontmatter"].get("status") == "DRAFT"
                and before_parsed["frontmatter"].get("revision") == "1")
            add("doc.after_fields",
                after_parsed["frontmatter"].get("status") == "REVIEWED"
                and after_parsed["frontmatter"].get("revision") == "2")
            before_titles = [h["title"] for h in before_parsed["headings"]]
            after_titles = [h["title"] for h in after_parsed["headings"]]
            add("doc.headings_preserved_and_added",
                all(t in after_titles for t in before_titles)
                and "Verification" in after_titles)
            add("doc.checklist_progressed",
                sum(1 for i in before_parsed["checklist"] if i["checked"]) == 0
                and sum(1 for i in after_parsed["checklist"] if i["checked"]) >= 1)
            raw_before = raw("doc-parse-before.json")
            raw_after = raw("doc-parse-after.json")
            add("doc.raw_parse_matches",
                isinstance(raw_before, dict) and isinstance(raw_after, dict)
                and raw_before.get("frontmatter") == before_parsed["frontmatter"]
                and raw_after.get("frontmatter") == after_parsed["frontmatter"]
                and raw_after.get("headings") == after_parsed["headings"])
            diff = raw_text("doc-edit.diff")
            add("doc.diff_raw",
                "status: DRAFT" in diff and "status: REVIEWED" in diff)
    elif scenario == "skill":
        skill_path = repo_root / "plugin-dist" / "aes" / "skills" / "aes-workflow" / "SKILL.md"
        plugin_path = repo_root / "plugin-dist" / "aes" / "plugin.json"
        overlay_path = repo_root / "plugin-dist" / "aes" / ".codex-plugin" / "plugin.json"
        add("skill.source_files_exist",
            skill_path.is_file() and plugin_path.is_file() and overlay_path.is_file())
        if skill_path.is_file():
            parsed = parse_skill_text(skill_path.read_text(encoding="utf-8"))
            add("skill.frontmatter",
                parsed["frontmatter"].get("name") == "aes-workflow"
                and bool(parsed["frontmatter"].get("description")))
            required = ey.get("required_sections") or [
                "## Locate this plugin", "## Before work",
                "## Typical command sequence", "## Receipts and stop conditions",
            ]
            add("skill.required_sections",
                all(section in parsed["headings"] for section in required),
                [s for s in required if s not in parsed["headings"]])
            add("skill.boundary_text",
                parsed["body_has_test_env_only"] and parsed["body_has_host_false"])
            snap_skill = scenario_dir / "artifacts" / "skill-SKILL.md"
            snap_plugin = scenario_dir / "artifacts" / "skill-plugin.json"
            snap_overlay = scenario_dir / "artifacts" / "skill-codex-plugin.json"
            add("skill.snapshots_match_repo",
                snap_skill.is_file() and snap_plugin.is_file() and snap_overlay.is_file()
                and sha256_file(snap_skill) == sha256_file(skill_path)
                and sha256_file(snap_plugin) == sha256_file(plugin_path)
                and sha256_file(snap_overlay) == sha256_file(overlay_path))
            contract = scenario_dir / "artifacts" / "skill-contract.json"
            if contract.is_file():
                contract_obj = read_json(contract)
                add("skill.contract_artifact",
                    contract_obj.get("skill_sha256") == sha256_file(skill_path)
                    and contract_obj.get("frontmatter") == parsed["frontmatter"]
                    and contract_obj.get("required_sections_present") is True)
            else:
                add("skill.contract_artifact", False, "missing skill-contract.json")
        version_log = raw("skill-version.json")
        plugin_obj = read_json(plugin_path) if plugin_path.is_file() else {}
        overlay_obj = read_json(overlay_path) if overlay_path.is_file() else {}
        if isinstance(version_log, dict) and version_log.get("returncode") == 0:
            try:
                version_doc = json.loads(version_log.get("stdout") or "{}")
                add("skill.cli_version_matches_plugin",
                    version_doc.get("version") == plugin_obj.get("version") == overlay_obj.get("version")
                    and version_doc.get("profile") == "aes-joint")
            except Exception as exc:  # noqa: BLE001
                add("skill.cli_version_matches_plugin", False, str(exc))
        else:
            add("skill.cli_version_matches_plugin", False, "version subprocess failed")
        doctor_log = raw("skill-doctor.json")
        if isinstance(doctor_log, dict) and doctor_log.get("returncode") == 0:
            try:
                doctor_doc = json.loads(doctor_log.get("stdout") or "{}")
                add("skill.cli_doctor_ok",
                    doctor_doc.get("ok") is True
                    and (doctor_doc.get("checks") or {}).get("profile", {}).get("ok") is True)
            except Exception as exc:  # noqa: BLE001
                add("skill.cli_doctor_ok", False, str(exc))
        else:
            add("skill.cli_doctor_ok", False, "doctor subprocess failed")
    elif scenario == "corpus":
        fixture_dir = repo_root / "scripts" / "dogfood_fixtures" / "corpus"
        corpus_dir = scenario_dir / "artifacts" / "corpus"
        fixture_files = sorted(p.relative_to(fixture_dir).as_posix()
                               for p in fixture_dir.rglob("*") if p.is_file())
        actual_files = sorted(p.relative_to(corpus_dir).as_posix()
                              for p in corpus_dir.rglob("*") if p.is_file()) if corpus_dir.is_dir() else []
        add("corpus.files_match_fixture", fixture_files == actual_files and bool(actual_files),
            f"fixture={fixture_files} actual={actual_files}")
        if fixture_files == actual_files:
            copied_ok = all(sha256_file(corpus_dir / rel) == sha256_file(fixture_dir / rel)
                            for rel in actual_files)
            add("corpus.copied_bytes_match_fixture", copied_ok)
        entries = build_corpus_entries(corpus_dir) if corpus_dir.is_dir() else []
        idx = raw("corpus-index.json")
        idx2 = raw("corpus-index-run2.json")
        computed_digest = corpus_digest_of(entries)
        add("corpus.index_matches_files",
            isinstance(idx, dict) and idx.get("entries") == entries)
        add("corpus.digest_matches",
            isinstance(idx, dict) and idx.get("corpus_digest") == computed_digest)
        add("corpus.deterministic_run2",
            isinstance(idx2, dict) and idx2.get("corpus_digest") == computed_digest)
        search = raw("corpus-search.json")
        hit_paths = []
        if isinstance(search, dict):
            hits = search.get("hits") or []
            hit_paths = sorted({h.get("path") for h in hits})
            add("corpus.search_query", search.get("query") == "RoundGuard")
            add("corpus.search_min_hits", len(hits) >= 2, len(hits))
            hits_ok = True
            for hit in hits:
                rel = hit.get("path")
                path = corpus_dir / rel
                if not path.is_file():
                    hits_ok = False
                    break
                lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
                line_no = hit.get("line_no")
                if not isinstance(line_no, int) or line_no < 1 or line_no > len(lines):
                    hits_ok = False
                    break
                if "roundguard" not in lines[line_no - 1].casefold():
                    hits_ok = False
                    break
            add("corpus.search_hits_real", hits_ok)
        else:
            add("corpus.search_query", False, "missing corpus-search.json")
        organized_path = scenario_dir / "artifacts" / "corpus-organized.json"
        if organized_path.is_file():
            organized = read_json(organized_path)
            catalog = organized.get("catalog") or {}
            add("corpus.organized_digest",
                organized.get("digest") == _digest(catalog))
            add("corpus.organized_documents",
                catalog.get("document_count") == len(entries)
                and [d.get("path") for d in catalog.get("documents", [])]
                == [e["path"] for e in entries])
            add("corpus.organized_hit_paths",
                catalog.get("hit_paths") == hit_paths)
        else:
            add("corpus.organized_digest", False, "missing corpus-organized.json")
        tamper = raw("corpus-tamper-check.json")
        add("corpus.tamper_detected",
            isinstance(tamper, dict) and tamper.get("mismatch_detected") is True
            and tamper.get("tampered_digest") != tamper.get("original_digest"))
    elif scenario == "resume":
        phase_a = raw("phaseA.json")
        phase_b = raw("phaseB.json")
        add("resume.phase_logs", isinstance(phase_a, dict) and isinstance(phase_b, dict))
        if isinstance(phase_a, dict) and isinstance(phase_b, dict):
            add("resume.distinct_processes",
                isinstance(phase_a.get("pid"), int)
                and isinstance(phase_b.get("pid"), int)
                and phase_a["pid"] != phase_b["pid"],
                f"{phase_a.get('pid')} vs {phase_b.get('pid')}")
            add("resume.phaseA_round1_in_flight",
                phase_a.get("rounds_used_after_begin") == 1
                and phase_a.get("round") == 1
                and phase_a.get("begin_state") == "IN_FLIGHT")
            add("resume.phaseB_init_does_not_reset",
                phase_b.get("init_rounds_used") == 1
                and (phase_b.get("before") or {}).get("mission", {}).get("rounds_used") == 1
                and (phase_b.get("before") or {}).get("mission", {}).get("state") == "IN_FLIGHT")
            add("resume.phaseB_round2",
                phase_b.get("round_after_begin") == 2
                and (phase_b.get("finish_round1") or {}).get("state") == "READY"
                and (phase_b.get("after") or {}).get("mission", {}).get("rounds_used") == 2
                and (phase_b.get("after") or {}).get("mission", {}).get("state") == "IN_FLIGHT")
        out_file = scenario_dir / "artifacts" / "resume-output.txt"
        add("resume.output_artifact", out_file.is_file())
        if out_file.is_file():
            text = out_file.read_text(encoding="utf-8")
            add("resume.output_contract",
                "resumed_without_reset=true" in text
                and "round_after=2" in text
                and "rounds_used_before=1" in text
                and "rounds_used_after=2" in text)
            if isinstance(phase_b, dict):
                add("resume.output_digest",
                    phase_b.get("artifact_sha256") == sha256_file(out_file))
        proc_a = raw("phaseA-process.json")
        proc_b = raw("phaseB-process.json")
        add("resume.subprocess_exit_zero",
            isinstance(proc_a, dict) and proc_a.get("returncode") == 0
            and isinstance(proc_b, dict) and proc_b.get("returncode") == 0)
    return checks


def run_reviewer(scenario_dir: Path, repo_root: Path) -> int:
    review_dir = scenario_dir / "review"
    review_dir.mkdir(parents=True, exist_ok=True)
    checks: list[dict] = []
    reviewer_context_id = "reviewer-" + uuid.uuid4().hex[:16]
    request = {}
    try:
        request = read_json(scenario_dir / "review-request.json")
        scenario = request.get("scenario")
        _review_check(checks, "request.scenario_known", scenario in SCENARIOS, scenario)
        oracle = read_json(scenario_dir / request.get("oracle_ref", "oracle.json"))
        oracle_digest = _digest(oracle)
        _review_check(checks, "oracle.digest",
                      oracle_digest == request.get("oracle_digest"), oracle_digest)
        _review_check(checks, "oracle.scenario", oracle.get("scenario") == scenario)
        _review_check(checks, "oracle.limits",
                      oracle.get("max_rounds") == MAX_ROUNDS
                      and oracle.get("max_same_root_cause_strategies") == MAX_STRATEGIES)
        _review_check(checks, "oracle.scope",
                      oracle.get("host_authenticity_verified") is False
                      and oracle.get("evidence_scope") == "TEST_ENV_ONLY"
                      and oracle.get("terminal_state") == "ACCEPTED")
        _review_check(checks, "oracle.expected_round",
                      oracle.get("expected_round_no") == request.get("expected_round_no"))

        manifest = read_json(scenario_dir / request.get(
            "candidate_manifest_ref", "candidate-manifest.json"))
        actual_entries = build_candidate_entries(scenario_dir)
        claimed_entries = manifest.get("files")
        _review_check(checks, "candidate.manifest_files",
                      claimed_entries == actual_entries,
                      f"claimed={len(claimed_entries or [])} actual={len(actual_entries)}")
        computed_candidate_digest = _digest(actual_entries)
        _review_check(checks, "candidate.digest",
                      manifest.get("candidate_digest") == computed_candidate_digest
                      and request.get("candidate_digest") == computed_candidate_digest,
                      computed_candidate_digest)

        state_db = scenario_dir / request.get("state_db", "state.db")
        for check_id, ok, detail in verify_state_at_review(state_db, request, oracle):
            _review_check(checks, check_id, ok, detail)
        for check_id, ok, detail in _scenario_review_checks(
                scenario, scenario_dir, repo_root, request, oracle):
            _review_check(checks, check_id, ok, detail)
    except Exception as exc:  # noqa: BLE001
        _review_check(checks, "reviewer.exception", False,
                      f"{type(exc).__name__}: {exc}")

    verdict = "ACCEPT" if checks and all(c["ok"] for c in checks) else "REJECT"
    raw_lines = [
        "# Fresh reviewer raw notes (TEST_ENV_ONLY, host_authenticity_verified=false)",
        f"scenario: {request.get('scenario')}",
        f"reviewer_context_id: {reviewer_context_id}",
        f"reviewer_pid: {os.getpid()}",
        f"maker_context_id: {request.get('maker_context_id')}",
        f"candidate_digest: {request.get('candidate_digest')}",
        f"oracle_digest: {request.get('oracle_digest')}",
        f"plan_digest: {request.get('plan_digest')}",
        "checks:",
    ]
    for check in checks:
        raw_lines.append(
            f"- [{'PASS' if check['ok'] else 'FAIL'}] {check['id']}: {check['detail']}")
    raw_lines.append(f"verdict: {verdict}")
    raw_path = review_dir / "reviewer-raw.md"
    raw_path.write_text("\n".join(raw_lines) + "\n", encoding="utf-8")
    raw_digest = sha256_file(raw_path)
    failed = sum(1 for c in checks if not c["ok"])
    receipt = {
        "schema_version": 1,
        "kind": "REVIEWER_RECEIPT",
        "receipt_id": "rev-" + uuid.uuid4().hex[:16],
        "reviewer_context_id": reviewer_context_id,
        "maker_context_id": request.get("maker_context_id"),
        "fresh_context": True,
        "read_only": True,
        "no_repair": True,
        "candidate_digest": request.get("candidate_digest"),
        "plan_digest": request.get("plan_digest"),
        "oracle_digest": request.get("oracle_digest"),
        "verdict": verdict,
        "raw_ref": "review/reviewer-raw.md",
        "raw_digest": raw_digest,
        "created_at": utcnow(),
        "scenario": request.get("scenario"),
        "reviewer_pid": os.getpid(),
        "checks_total": len(checks),
        "checks_failed": failed,
        "checks_digest": _digest(checks),
        "status": STATUS,
        "host_authenticity_verified": False,
        "evidence_class": EVIDENCE_CLASS,
    }
    receipt["digest"] = _digest(receipt)
    write_json(review_dir / "review-receipt.json", receipt)
    return 0 if verdict == "ACCEPT" else 1


# ---------------------------------------------------------------------------
# Scenario finalization: fresh review -> acceptance -> RoundGuard ACCEPTED.
# ---------------------------------------------------------------------------

def finalize_scenario(repo_root: Path, scenario_dir: Path, name: str, ctx: dict,
                      oracle: dict, maker_context_id: str, expected_round_no: int,
                      test_raw_rel: str, extra: dict | None = None) -> dict:
    oracle_digest = _digest(oracle)
    write_state_snapshot(scenario_dir, ctx)
    entries = build_candidate_entries(scenario_dir)
    candidate_digest = _digest(entries)
    manifest = {
        "schema_version": 1,
        "kind": "DOGFOOD_CANDIDATE_MANIFEST",
        "scenario": name,
        "files": entries,
        "candidate_digest": candidate_digest,
        "created_at": utcnow(),
        "host_authenticity_verified": False,
    }
    write_json(scenario_dir / "candidate-manifest.json", manifest)
    request = {
        "schema_version": 1,
        "kind": "DOGFOOD_REVIEW_REQUEST",
        "scenario": name,
        "mission_id": ctx["mission_id"],
        "binding": ctx["binding"],
        "goal_digest": ctx["goal_digest"],
        "plan_id": ctx["plan_id"],
        "plan_revision": ctx["plan_revision"],
        "plan_digest": ctx["plan_digest"],
        "activation_id": ctx["activation_id"],
        "expected_round_no": expected_round_no,
        "maker_context_id": maker_context_id,
        "state_db": "state.db",
        "oracle_ref": "oracle.json",
        "oracle_digest": oracle_digest,
        "candidate_manifest_ref": "candidate-manifest.json",
        "candidate_digest": candidate_digest,
        "created_at": utcnow(),
    }
    write_json(scenario_dir / "review-request.json", request)
    cmd = [sys.executable, "-B", str(Path(__file__).resolve()),
           "--review", str(scenario_dir), "--repo-root", str(repo_root)]
    proc = subprocess.run(
        cmd, cwd=str(repo_root), capture_output=True, text=True,
        encoding="utf-8", errors="replace", env=child_env(), timeout=180,
    )
    write_json(scenario_dir / "review-invocation.json", {
        "kind": "DOGFOOD_REVIEWER_INVOCATION",
        "command": cmd,
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "ran_at": utcnow(),
    })
    receipt_path = scenario_dir / "review" / "review-receipt.json"
    if not receipt_path.is_file():
        raise RuntimeError(f"fresh reviewer produced no receipt (rc={proc.returncode})")
    receipt = read_json(receipt_path)
    if proc.returncode != 0 or receipt.get("verdict") != "ACCEPT":
        raise RuntimeError(
            f"fresh reviewer rejected scenario {name}: rc={proc.returncode} "
            f"verdict={receipt.get('verdict')} failed={receipt.get('checks_failed')}")
    orchestrator.verify_reviewer_receipt(
        receipt,
        candidate_digest=candidate_digest,
        plan_digest=ctx["plan_digest"],
        oracle_digest=oracle_digest,
        base_dir=scenario_dir,
        maker_context_id=maker_context_id,
    )
    if receipt.get("reviewer_context_id") == maker_context_id:
        raise RuntimeError("fresh reviewer context equals maker context")
    test_raw_path = scenario_dir / test_raw_rel
    if not test_raw_path.is_file():
        raise RuntimeError(f"test raw missing: {test_raw_rel}")
    acceptance = {
        "schema_version": 1,
        "kind": "ACCEPTANCE_RECEIPT",
        "mission_id": ctx["mission_id"],
        "activation_id": ctx["activation_id"],
        "plan_id": ctx["plan_id"],
        "plan_revision": ctx["plan_revision"],
        "plan_digest": ctx["plan_digest"],
        "goal_digest": ctx["goal_digest"],
        "subject_digest": candidate_digest,
        "exact_cases": ["AC-AES-72"],
        "oracle_digest": oracle_digest,
        "test_raw_ref": test_raw_rel,
        "test_raw_sha256": sha256_file(test_raw_path),
        "fresh_review_ref": "review/review-receipt.json",
        "round_no": expected_round_no,
        "verdict": "ACCEPTED",
        "maker_context_id": maker_context_id,
        "created_at": utcnow(),
        "status": STATUS,
        "host_authenticity_verified": False,
        "evidence_class": EVIDENCE_CLASS,
    }
    acceptance["digest"] = _digest(acceptance)
    acceptance_path = scenario_dir / "acceptance.json"
    write_json(acceptance_path, acceptance)
    verified_accept = orchestrator.verify_accept(ctx["state_db"], acceptance_path)
    if not (verified_accept.get("ok") is True and verified_accept.get("accepted") is True):
        raise RuntimeError("verify_accept did not accept receipt")
    finish = ctx["rg"].finish(
        ctx["mission_id"], ctx["binding"], expected_round_no,
        f"dogfood-{name}-accepted", "ACCEPTED",
        acceptance_digest=acceptance["digest"],
        evidence_ref="acceptance.json",
    )
    if finish.get("state") not in ("ACCEPTED", "READY"):
        raise RuntimeError(f"RoundGuard finish state {finish.get('state')}")
    round_state_only = (finish.get("round_state_only") is True
                        and finish.get("mission_terminal") is False)
    if not round_state_only:
        raise RuntimeError("TASK acceptance must be round-state-only, not a second mission terminal")
    terminal_check = {
        "kind": "DOGFOOD_TERMINAL_CHECK",
        "scenario": name,
        "early_stop_terminal_rejected": False,
        "terminal_error_code": None,
        "mission_state": finish.get("state"),
        "round_state_only": True,
        "mission_terminal": False,
        "single_mission_terminal_path": "orchestrator.verify_accept(MISSION)",
        "checked_at": utcnow(),
    }
    write_json(scenario_dir / "terminal-check.json", terminal_check)
    final_status = ctx["rg"].status(ctx["mission_id"])
    final_plan = plan_registry.get_current_plan(ctx["state_db"], ctx["mission_id"])
    if final_status["mission"]["state"] != "READY":
        raise RuntimeError("TASK acceptance must keep the mission open (READY)")
    raw_logs = sorted(
        f"{name}/{e['path']}" for e in build_candidate_entries(scenario_dir)
        if e["path"].startswith("raw/"))
    artifacts = sorted(
        f"{name}/{e['path']}" for e in build_candidate_entries(scenario_dir)
        if e["path"].startswith("artifacts/"))
    return {
        "scenario": name,
        "ok": True,
        "evidence_class": EVIDENCE_CLASS,
        "status": STATUS,
        "host_authenticity_verified": False,
        "mission_id": ctx["mission_id"],
        "binding": ctx["binding"],
        "goal_digest": ctx["goal_digest"],
        "plan_id": ctx["plan_id"],
        "plan_revision": ctx["plan_revision"],
        "plan_digest": ctx["plan_digest"],
        "plan_revision_digest": final_plan.get("digest"),
        "activation_id": ctx["activation_id"],
        "state_db": f"{name}/state.db",
        "maker_context_id": maker_context_id,
        "expected_round_no": expected_round_no,
        "rounds_used": final_status["mission"]["rounds_used"],
        "max_rounds": MAX_ROUNDS,
        "rounds": final_status["rounds"],
        "max_same_root_cause_strategies": MAX_STRATEGIES,
        "strategies": final_status["strategies"],
        "terminal_state": final_status["mission"]["state"],
        "early_stop_verified": round_state_only,
        "round_state_only_verified": round_state_only,
        "mission_terminal": False,
        "oracle_digest": oracle_digest,
        "candidate_digest": candidate_digest,
        "review_receipt": {
            "path": f"{name}/review/review-receipt.json",
            "digest": receipt["digest"],
            "reviewer_context_id": receipt["reviewer_context_id"],
            "fresh_context": True,
            "read_only": True,
            "no_repair": True,
            "verdict": receipt["verdict"],
            "raw_ref": receipt["raw_ref"],
            "raw_digest": receipt["raw_digest"],
            "checks_total": receipt.get("checks_total"),
            "checks_failed": receipt.get("checks_failed"),
        },
        "acceptance_digest": acceptance["digest"],
        "acceptance_ref": f"{name}/acceptance.json",
        "raw_logs": raw_logs,
        "artifacts": artifacts,
        "facts": extra or {},
    }


# ---------------------------------------------------------------------------
# Seven representative scenarios.
# ---------------------------------------------------------------------------

def scenario_greenfield(repo_root: Path, scenario_dir: Path, maker_id: str) -> dict:
    oracle = write_oracle(scenario_dir, "greenfield", 1, {
        "expected_files": [
            "artifacts/greenfield/app/__init__.py",
            "artifacts/greenfield/app/greeter.py",
            "artifacts/greenfield/test_greeter.py",
        ],
        "pytest_returncode": 0,
        "expected_plan_revision": 1,
    })
    ctx = start_mission(
        repo_root, scenario_dir, "greenfield",
        "create new greenfield artifacts and validated plan",
        sha256_text("dogfood-greenfield-input"),
    )
    artifacts_root = scenario_dir / "artifacts"
    before = sorted(p.relative_to(scenario_dir).as_posix()
                    for p in artifacts_root.rglob("*") if p.is_file())
    write_json(scenario_dir / "raw" / "before-artifacts.json", {
        "kind": "DOGFOOD_BEFORE_SNAPSHOT",
        "files": before,
        "count": len(before),
        "captured_at": utcnow(),
    })
    if before:
        raise RuntimeError("greenfield artifact directory was not empty")
    app_dir = artifacts_root / "greenfield" / "app"
    app_dir.mkdir(parents=True, exist_ok=True)
    (app_dir / "__init__.py").write_text("", encoding="utf-8")
    (app_dir / "greeter.py").write_text(
        'def greet(name: str) -> str:\n    return f"hello {name}"\n',
        encoding="utf-8",
    )
    test_file = artifacts_root / "greenfield" / "test_greeter.py"
    test_file.write_text(
        'from app.greeter import greet\n\n\n'
        'def test_greet():\n    assert greet("AES") == "hello AES"\n',
        encoding="utf-8",
    )
    green = raw_command(
        scenario_dir, "pytest-green.json",
        [sys.executable, "-B", "-m", "pytest", "-o", "addopts=", "-q",
         "-p", "no:cacheprovider",
         "test_greeter.py"],
        artifacts_root / "greenfield",
    )
    if green["returncode"] != 0 or "1 passed" not in green["stdout"]:
        raise RuntimeError(f"greenfield pytest failed: {green}")
    return finalize_scenario(
        repo_root, scenario_dir, "greenfield", ctx, oracle, maker_id, 1,
        "raw/pytest-green.json",
        {"before_count": 0, "pytest_returncode": green["returncode"],
         "created_files": 3},
    )


def scenario_brownfield(repo_root: Path, scenario_dir: Path, maker_id: str) -> dict:
    fixture = repo_root / "scripts" / "dogfood_fixtures" / "brownfield"
    fixture_src = fixture / "src" / "legacy_calc.py"
    fixture_asset = fixture / "assets" / "legacy-audit.txt"
    initial_digest = sha256_file(fixture_src)
    revised_digest = sha256_text(initial_digest + sha256_file(fixture_asset))
    oracle = write_oracle(scenario_dir, "brownfield", 1, {
        "expected_plan_revision": 2,
        "fixture_original_asset_rel": "assets/legacy-audit.txt",
        "preserve_original_asset": True,
        "modified_source_rel": "src/legacy_calc.py",
        "baseline_pytest_returncode": 0,
        "regression_pytest_returncode": 0,
    })
    ctx = start_mission(
        repo_root, scenario_dir, "brownfield",
        "update existing brownfield fixture",
        initial_digest,
        revised={
            "input_digest": revised_digest,
            "expected": "add fee_total while preserving legacy_total and legacy audit asset",
            "change_reason": "brownfield plan revised after inspecting existing fixture",
        },
    )
    project = scenario_dir / "artifacts" / "brownfield-project"
    shutil.copytree(fixture, project)
    asset = project / "assets" / "legacy-audit.txt"
    src = project / "src" / "legacy_calc.py"
    before = {
        "original_asset_sha256": sha256_file(asset),
        "source_sha256": sha256_file(src),
        "fixture_asset_sha256": sha256_file(fixture_asset),
        "fixture_source_sha256": sha256_file(fixture_src),
    }
    if before["original_asset_sha256"] != before["fixture_asset_sha256"]:
        raise RuntimeError("brownfield fixture copy mismatch")
    baseline = raw_command(
        scenario_dir, "baseline-pytest.json",
        [sys.executable, "-B", "-m", "pytest", "-o", "addopts=", "-q",
         "-p", "no:cacheprovider",
         "tests/test_legacy_calc.py"],
        project,
    )
    if baseline["returncode"] != 0 or "passed" not in baseline["stdout"].lower():
        raise RuntimeError(f"brownfield baseline pytest failed: {baseline}")
    old_text = src.read_text(encoding="utf-8")
    new_text = (
        old_text.rstrip()
        + "\n\n\ndef fee_total(values, fee):\n"
        + '    """New brownfield helper; legacy_total remains unchanged."""\n'
        + "    return legacy_total(values) + fee\n"
    )
    src.write_text(new_text, encoding="utf-8")
    (project / "tests" / "test_fee_feature.py").write_text(
        "from src.legacy_calc import legacy_total, fee_total\n\n\n"
        "def test_legacy_total_still_preserved():\n"
        "    assert legacy_total([4, 5]) == 9\n\n\n"
        "def test_fee_total_new_feature():\n"
        "    assert fee_total([4, 5], 2) == 11\n",
        encoding="utf-8",
    )
    regression = raw_command(
        scenario_dir, "regression-pytest.json",
        [sys.executable, "-B", "-m", "pytest", "-o", "addopts=", "-q",
         "-p", "no:cacheprovider",
         "tests/test_legacy_calc.py", "tests/test_fee_feature.py"],
        project,
    )
    if regression["returncode"] != 0 or "passed" not in regression["stdout"].lower():
        raise RuntimeError(f"brownfield regression pytest failed: {regression}")
    after = {
        "original_asset_sha256": sha256_file(asset),
        "source_sha256": sha256_file(src),
        "fixture_asset_sha256": sha256_file(fixture_asset),
        "fixture_source_sha256": sha256_file(fixture_src),
    }
    verification = {
        "kind": "DOGFOOD_BROWNFIELD_VERIFICATION",
        "before": before,
        "after": after,
        "original_asset_preserved": (
            after["original_asset_sha256"] == before["original_asset_sha256"]
            == after["fixture_asset_sha256"]
        ),
        "source_changed": after["source_sha256"] != before["source_sha256"],
        "legacy_function_present": "def legacy_total(" in new_text,
        "new_function_present": "def fee_total(" in new_text,
        "captured_at": utcnow(),
    }
    write_json(scenario_dir / "raw" / "asset-verification.json", verification)
    if not verification["original_asset_preserved"] or not verification["source_changed"]:
        raise RuntimeError("brownfield preservation/change verification failed")
    return finalize_scenario(
        repo_root, scenario_dir, "brownfield", ctx, oracle, maker_id, 1,
        "raw/regression-pytest.json",
        {
            "plan_revision_count": 2,
            "invalidated_tasks": ctx["plan_revise"]["invalidated_tasks"],
            "original_asset_preserved": True,
            "source_changed": True,
            "baseline_returncode": baseline["returncode"],
            "regression_returncode": regression["returncode"],
        },
    )


def scenario_bug(repo_root: Path, scenario_dir: Path, maker_id: str) -> dict:
    fixture = repo_root / "scripts" / "dogfood_fixtures" / "bug"
    oracle = write_oracle(scenario_dir, "bug", 2, {
        "root_cause": "slug-delimiter",
        "expected_strategies": {"slug-delimiter": 2},
        "red_returncode_nonzero": True,
        "green_returncode_zero": True,
        "expected_plan_revision": 1,
    })
    ctx = start_mission(
        repo_root, scenario_dir, "bug",
        "reproduce red test then patch slugify",
        sha256_file(fixture / "calc.py"),
    )
    project = scenario_dir / "artifacts" / "bug-project"
    shutil.copytree(fixture, project)
    red = raw_command(
        scenario_dir, "red-pytest.json",
        [sys.executable, "-B", "-m", "pytest", "-o", "addopts=", "-q",
         "-p", "no:cacheprovider",
         "test_calc.py"],
        project,
    )
    combined = (red["stdout"] + red["stderr"]).lower()
    if red["returncode"] == 0 or "failed" not in combined:
        raise RuntimeError(f"bug scenario expected red failure: {red}")
    failed1 = ctx["rg"].finish(
        ctx["mission_id"], ctx["binding"], 1, "red-reproduction", "FAILED",
    )
    write_json(scenario_dir / "raw" / "round1-failed.json", failed1)
    if failed1["state"] != "READY":
        raise RuntimeError(f"round1 failed state unexpected: {failed1}")
    s1 = ctx["rg"].record_strategy(
        ctx["mission_id"], "slug-delimiter", "reproduce-red-test", 1)
    s2 = ctx["rg"].record_strategy(
        ctx["mission_id"], "slug-delimiter", "minimal-whitespace-collapse", 1)
    if s1["count"] != 1 or s2["count"] != 2:
        raise RuntimeError("strategy recording counts unexpected")
    rejected_code = None
    try:
        ctx["rg"].record_strategy(
            ctx["mission_id"], "slug-delimiter", "rewrite-everything", 2)
    except GuardError as exc:
        rejected_code = exc.code
    strategy_cap = {
        "kind": "DOGFOOD_STRATEGY_CAP_CHECK",
        "root_cause": "slug-delimiter",
        "recorded": [s1, s2],
        "rejected_code": rejected_code,
        "rejected_ok": rejected_code == "STRATEGY_CAP",
        "checked_at": utcnow(),
    }
    write_json(scenario_dir / "raw" / "strategy-cap.json", strategy_cap)
    if rejected_code != "STRATEGY_CAP":
        raise RuntimeError("third strategy was not rejected")
    begin2 = ctx["rg"].begin(ctx["mission_id"], ctx["binding"])
    write_json(scenario_dir / "raw" / "round2-begin.json", begin2)
    if begin2["round"] != 2:
        raise RuntimeError(f"expected round 2, got {begin2}")
    calc = project / "calc.py"
    before_text = calc.read_text(encoding="utf-8")
    after_text = (
        '"""Patched fixture used by the R2-P8 dogfood bug scenario."""\n\n\n'
        "def slugify(text):\n"
        '    return "-".join(text.lower().split())\n'
    )
    calc.write_text(after_text, encoding="utf-8")
    diff = "\n".join(difflib.unified_diff(
        before_text.splitlines(), after_text.splitlines(),
        fromfile="calc.py.before", tofile="calc.py.after", lineterm="",
    ))
    (scenario_dir / "raw" / "patch.diff").write_text(diff + "\n", encoding="utf-8")
    green = raw_command(
        scenario_dir, "green-pytest.json",
        [sys.executable, "-B", "-m", "pytest", "-o", "addopts=", "-q",
         "-p", "no:cacheprovider",
         "test_calc.py"],
        project,
    )
    if green["returncode"] != 0 or "passed" not in green["stdout"].lower():
        raise RuntimeError(f"bug scenario green test failed: {green}")
    return finalize_scenario(
        repo_root, scenario_dir, "bug", ctx, oracle, maker_id, 2,
        "raw/green-pytest.json",
        {
            "root_cause": "slug-delimiter",
            "red_returncode": red["returncode"],
            "green_returncode": green["returncode"],
            "red_green_evidence": True,
            "strategy_cap_rejected_code": rejected_code,
            "rounds_executed": 2,
        },
    )


def scenario_doc(repo_root: Path, scenario_dir: Path, maker_id: str) -> dict:
    fixture_doc = repo_root / "scripts" / "dogfood_fixtures" / "doc" / "guide.md"
    oracle = write_oracle(scenario_dir, "doc", 1, {
        "doc_id": "dogfood-doc-01",
        "before_status": "DRAFT",
        "after_status": "REVIEWED",
        "before_revision": "1",
        "after_revision": "2",
        "added_heading": "Verification",
        "expected_plan_revision": 1,
    })
    ctx = start_mission(
        repo_root, scenario_dir, "doc",
        "parse, edit and re-validate a markdown document",
        sha256_file(fixture_doc),
    )
    doc_dir = scenario_dir / "artifacts" / "doc"
    doc_dir.mkdir(parents=True, exist_ok=True)
    before_path = doc_dir / "guide.before.md"
    after_path = doc_dir / "guide.md"
    original_text = fixture_doc.read_text(encoding="utf-8")
    before_path.write_bytes(fixture_doc.read_bytes())
    after_path.write_text(original_text, encoding="utf-8")
    parsed_before = parse_markdown_doc(original_text)
    write_json(scenario_dir / "raw" / "doc-parse-before.json", parsed_before)
    if (parsed_before["frontmatter"].get("doc_id") != "dogfood-doc-01"
            or parsed_before["frontmatter"].get("status") != "DRAFT"
            or parsed_before["frontmatter"].get("revision") != "1"):
        raise RuntimeError(f"unexpected doc fixture parse: {parsed_before}")
    edited = original_text
    edited = edited.replace("status: DRAFT", "status: REVIEWED", 1)
    edited = edited.replace("revision: 1", "revision: 2", 1)
    edited = edited.replace("- [ ] parse frontmatter", "- [x] parse frontmatter", 1)
    edited = edited.rstrip() + (
        "\n\n## Verification\n\n"
        "- [x] parsed after edit\n"
        "- reviewed_by: dogfood-doc-scenario\n"
    )
    after_path.write_text(edited, encoding="utf-8")
    parsed_after = parse_markdown_doc(edited)
    write_json(scenario_dir / "raw" / "doc-parse-after.json", parsed_after)
    before_titles = [h["title"] for h in parsed_before["headings"]]
    after_titles = [h["title"] for h in parsed_after["headings"]]
    if (parsed_after["frontmatter"].get("status") != "REVIEWED"
            or parsed_after["frontmatter"].get("revision") != "2"
            or "Verification" not in after_titles
            or not all(t in after_titles for t in before_titles)
            or sum(1 for i in parsed_after["checklist"] if i["checked"]) < 1):
        raise RuntimeError(f"doc edit validation failed: {parsed_after}")
    diff = "\n".join(difflib.unified_diff(
        original_text.splitlines(), edited.splitlines(),
        fromfile="guide.before.md", tofile="guide.md", lineterm="",
    ))
    (scenario_dir / "raw" / "doc-edit.diff").write_text(diff + "\n", encoding="utf-8")
    if sha256_file(before_path) == sha256_file(after_path):
        raise RuntimeError("doc digest did not change after edit")
    return finalize_scenario(
        repo_root, scenario_dir, "doc", ctx, oracle, maker_id, 1,
        "raw/doc-parse-after.json",
        {
            "before_sha256": sha256_file(before_path),
            "after_sha256": sha256_file(after_path),
            "headings_before": len(before_titles),
            "headings_after": len(after_titles),
            "checklist_checked": sum(1 for i in parsed_after["checklist"] if i["checked"]),
        },
    )


def scenario_skill(repo_root: Path, scenario_dir: Path, maker_id: str) -> dict:
    skill_path = repo_root / "plugin-dist" / "aes" / "skills" / "aes-workflow" / "SKILL.md"
    plugin_path = repo_root / "plugin-dist" / "aes" / "plugin.json"
    overlay_path = repo_root / "plugin-dist" / "aes" / ".codex-plugin" / "plugin.json"
    cli_path = repo_root / "plugin-dist" / "aes" / "scripts" / "aes_cli.py"
    required_sections = [
        "## Locate this plugin",
        "## Before work",
        "## Typical command sequence",
        "## Receipts and stop conditions",
    ]
    oracle = write_oracle(scenario_dir, "skill", 1, {
        "skill_rel": "plugin-dist/aes/skills/aes-workflow/SKILL.md",
        "expected_skill_name": "aes-workflow",
        "required_sections": required_sections,
        "cli_version_matches_plugin": True,
        "cli_doctor_ok": True,
        "expected_plan_revision": 1,
    })
    ctx = start_mission(
        repo_root, scenario_dir, "skill",
        "load and verify the AES workflow skill contract",
        sha256_file(skill_path),
    )
    skill_text = skill_path.read_text(encoding="utf-8")
    parsed = parse_skill_text(skill_text)
    if parsed["frontmatter"].get("name") != "aes-workflow":
        raise RuntimeError(f"skill name mismatch: {parsed['frontmatter']}")
    if not parsed["frontmatter"].get("description"):
        raise RuntimeError("skill description missing")
    missing = [s for s in required_sections if s not in parsed["headings"]]
    if missing:
        raise RuntimeError(f"skill required sections missing: {missing}")
    if not (parsed["body_has_test_env_only"] and parsed["body_has_host_false"]):
        raise RuntimeError("skill boundary text missing")
    artifacts = scenario_dir / "artifacts"
    (artifacts / "skill-SKILL.md").write_bytes(skill_path.read_bytes())
    (artifacts / "skill-plugin.json").write_bytes(plugin_path.read_bytes())
    (artifacts / "skill-codex-plugin.json").write_bytes(overlay_path.read_bytes())
    plugin_obj = read_json(plugin_path)
    overlay_obj = read_json(overlay_path)
    contract = {
        "kind": "DOGFOOD_SKILL_CONTRACT",
        "skill_path": "plugin-dist/aes/skills/aes-workflow/SKILL.md",
        "skill_sha256": sha256_file(skill_path),
        "frontmatter": parsed["frontmatter"],
        "headings": parsed["headings"],
        "required_sections": required_sections,
        "required_sections_present": True,
        "plugin_version": plugin_obj.get("version"),
        "overlay_version": overlay_obj.get("version"),
        "body_has_test_env_only": parsed["body_has_test_env_only"],
        "body_has_host_false": parsed["body_has_host_false"],
        "loaded_at": utcnow(),
    }
    write_json(artifacts / "skill-contract.json", contract)
    version_log = raw_command(
        scenario_dir, "skill-version.json",
        [sys.executable, "-B", str(cli_path), "version"], repo_root,
    )
    if version_log["returncode"] != 0:
        raise RuntimeError(f"skill CLI version failed: {version_log}")
    version_doc = json.loads(version_log["stdout"])
    if version_doc.get("version") != plugin_obj.get("version"):
        raise RuntimeError(f"skill CLI version mismatch: {version_doc}")
    doctor_log = raw_command(
        scenario_dir, "skill-doctor.json",
        [sys.executable, "-B", str(cli_path), "doctor", "--root",
         str(repo_root / "plugin-dist" / "aes" / "runtime")],
        repo_root,
    )
    if doctor_log["returncode"] != 0:
        raise RuntimeError(f"skill CLI doctor failed: {doctor_log}")
    doctor_doc = json.loads(doctor_log["stdout"])
    if doctor_doc.get("ok") is not True:
        raise RuntimeError(f"skill CLI doctor not ok: {doctor_doc}")
    return finalize_scenario(
        repo_root, scenario_dir, "skill", ctx, oracle, maker_id, 1,
        "raw/skill-doctor.json",
        {
            "skill_name": parsed["frontmatter"]["name"],
            "skill_sha256": contract["skill_sha256"],
            "plugin_version": plugin_obj.get("version"),
            "cli_version": version_doc.get("version"),
            "doctor_ok": doctor_doc.get("ok"),
        },
    )


def scenario_corpus(repo_root: Path, scenario_dir: Path, maker_id: str) -> dict:
    fixture_dir = repo_root / "scripts" / "dogfood_fixtures" / "corpus"
    oracle = write_oracle(scenario_dir, "corpus", 1, {
        "query": "RoundGuard",
        "expected_file_count": 4,
        "min_hits": 2,
        "require_deterministic_digest": True,
        "require_tamper_mismatch": True,
        "expected_plan_revision": 1,
    })
    ctx = start_mission(
        repo_root, scenario_dir, "corpus",
        "index, search and organize a corpus with digest verification",
        sha256_text("dogfood-corpus-input"),
    )
    corpus_dir = scenario_dir / "artifacts" / "corpus"
    shutil.copytree(fixture_dir, corpus_dir)
    entries = build_corpus_entries(corpus_dir)
    digest = corpus_digest_of(entries)
    index_doc = {
        "kind": "DOGFOOD_CORPUS_INDEX",
        "entries": entries,
        "corpus_digest": digest,
        "document_count": len(entries),
        "created_at": utcnow(),
    }
    write_json(scenario_dir / "raw" / "corpus-index.json", index_doc)
    entries2 = build_corpus_entries(corpus_dir)
    digest2 = corpus_digest_of(entries2)
    write_json(scenario_dir / "raw" / "corpus-index-run2.json", {
        "kind": "DOGFOOD_CORPUS_INDEX",
        "entries": entries2,
        "corpus_digest": digest2,
        "deterministic": digest2 == digest,
        "created_at": utcnow(),
    })
    if digest2 != digest:
        raise RuntimeError("corpus digest not deterministic")
    query = "RoundGuard"
    hits = corpus_search(corpus_dir, query)
    if len(hits) < 2:
        raise RuntimeError(f"corpus search insufficient hits: {hits}")
    write_json(scenario_dir / "raw" / "corpus-search.json", {
        "kind": "DOGFOOD_CORPUS_SEARCH",
        "query": query,
        "hits": hits,
        "hit_count": len(hits),
        "corpus_digest": digest,
        "searched_at": utcnow(),
    })
    catalog = build_organized_catalog(entries, hits, query)
    organized_digest = _digest(catalog)
    write_json(scenario_dir / "artifacts" / "corpus-organized.json", {
        "kind": "DOGFOOD_CORPUS_ORGANIZED",
        "catalog": catalog,
        "digest": organized_digest,
        "corpus_digest": digest,
        "created_at": utcnow(),
    })
    probe = scenario_dir / "tamper-probe"
    if probe.exists():
        shutil.rmtree(probe)
    shutil.copytree(corpus_dir, probe)
    probe_file = probe / "alpha.md"
    probe_file.write_bytes(probe_file.read_bytes() + b"\ntampered-by-dogfood-check\n")
    tampered_digest = corpus_digest_of(build_corpus_entries(probe))
    shutil.rmtree(probe)
    tamper = {
        "kind": "DOGFOOD_CORPUS_TAMPER_CHECK",
        "original_digest": digest,
        "tampered_digest": tampered_digest,
        "mismatch_detected": tampered_digest != digest,
        "checked_at": utcnow(),
    }
    write_json(scenario_dir / "raw" / "corpus-tamper-check.json", tamper)
    if not tamper["mismatch_detected"]:
        raise RuntimeError("corpus tamper check did not detect mismatch")
    return finalize_scenario(
        repo_root, scenario_dir, "corpus", ctx, oracle, maker_id, 1,
        "raw/corpus-search.json",
        {
            "corpus_digest": digest,
            "document_count": len(entries),
            "hit_count": len(hits),
            "organized_digest": organized_digest,
            "tamper_mismatch_detected": True,
        },
    )


def run_resume_worker(repo_root: Path, phase: str, scenario_dir: Path,
                      spec_path: Path) -> int:
    spec = read_json(spec_path)
    state_db = Path(spec["state_db"])
    if not state_db.is_absolute():
        state_db = scenario_dir / state_db
    mission_id = spec["mission_id"]
    binding = spec["binding"]
    goal = spec["goal"]
    deadline = spec["deadline"]
    goal_digest = validate_goal_card(goal)["canonical_digest"]
    if phase == "start":
        imported = plan_registry.import_native_plan(
            state_db, mission_id, goal, spec["plan_doc"])
        rg = RoundGuard(state_db)
        init_result = rg.init(mission_id, binding, deadline, MAX_ROUNDS,
                              goal_key=goal_digest)
        activation_result = orchestrator.activate(
            state_db, mission_id, "M1", lanes=make_lanes(),
            profile=load_profile(repo_root),
        )
        activation = activation_result["activation"]
        begin = rg.begin(mission_id, binding)
        status = rg.status(mission_id)
        out = {
            "schema_version": 1,
            "kind": "DOGFOOD_RESUME_PHASE",
            "phase": "start",
            "pid": os.getpid(),
            "mission_id": mission_id,
            "binding": binding,
            "goal_digest": goal_digest,
            "plan_id": activation["plan_id"],
            "plan_revision": activation["plan_revision"],
            "plan_digest": activation["plan_digest"],
            "activation_id": activation["activation_id"],
            "activation": activation,
            "plan_import_revision": imported["plan_revision"]["revision"],
            "init_rounds_used": init_result["mission"]["rounds_used"],
            "round": begin["round"],
            "begin_state": begin["state"],
            "rounds_used_after_begin": status["mission"]["rounds_used"],
            "status_after_begin": status,
            "ran_at": utcnow(),
        }
        write_json(scenario_dir / "raw" / "phaseA.json", out)
        return 0
    if phase == "resume":
        rg = RoundGuard(state_db)
        init_result = rg.init(mission_id, binding, deadline, MAX_ROUNDS,
                              goal_key=goal_digest)
        before = rg.status(mission_id)
        finish1 = rg.finish(
            mission_id, binding, 1, "interrupted-round-1", "FAILED")
        begin2 = rg.begin(mission_id, binding)
        after = rg.status(mission_id)
        plan = plan_registry.get_current_plan(state_db, mission_id)
        activation_row = before["activations"][0] if before["activations"] else {}
        out_file = scenario_dir / "artifacts" / "resume-output.txt"
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.write_text(
            f"mission_id={mission_id}\n"
            f"resumed_pid={os.getpid()}\n"
            "round_before=1\n"
            f"round_after={begin2['round']}\n"
            f"rounds_used_before={before['mission']['rounds_used']}\n"
            f"rounds_used_after={after['mission']['rounds_used']}\n"
            "resumed_without_reset=true\n",
            encoding="utf-8",
        )
        out = {
            "schema_version": 1,
            "kind": "DOGFOOD_RESUME_PHASE",
            "phase": "resume",
            "pid": os.getpid(),
            "mission_id": mission_id,
            "binding": binding,
            "goal_digest": goal_digest,
            "plan_id": plan["plan_id"],
            "plan_revision": plan["revision"],
            "plan_digest": plan["digest"],
            "activation_id": activation_row.get("activation_id"),
            "init_rounds_used": init_result["mission"]["rounds_used"],
            "before": before,
            "finish_round1": finish1,
            "round_after_begin": begin2["round"],
            "round2_state": begin2["state"],
            "after": after,
            "artifact_ref": "artifacts/resume-output.txt",
            "artifact_sha256": sha256_file(out_file),
            "ran_at": utcnow(),
        }
        write_json(scenario_dir / "raw" / "phaseB.json", out)
        return 0
    raise RuntimeError(f"unknown resume phase {phase}")


def scenario_resume(repo_root: Path, scenario_dir: Path, maker_id: str) -> dict:
    oracle = write_oracle(scenario_dir, "resume", 2, {
        "expected_rounds_used": 2,
        "resume_init_must_not_reset": True,
        "distinct_processes": True,
        "phaseA_rounds_used": 1,
        "phaseB_rounds_used": 2,
        "expected_plan_revision": 1,
    })
    mission_id = "dogfood-resume"
    binding = "binding-dogfood-resume"
    goal = make_goal_card("resume")
    plan_doc = make_plan_doc(
        "resume", sha256_text("resume-input"),
        "resume mission after in-flight interruption",
    )
    deadline = time.time() + 3600.0
    spec = {
        "schema_version": 1,
        "kind": "DOGFOOD_RESUME_SPEC",
        "mission_id": mission_id,
        "binding": binding,
        "deadline": deadline,
        "goal": goal,
        "plan_doc": plan_doc,
        "state_db": "state.db",
        "created_at": utcnow(),
    }
    spec_path = scenario_dir / "raw" / "resume-spec.json"
    write_json(spec_path, spec)
    cmd_a = [sys.executable, "-B", str(Path(__file__).resolve()),
             "--resume-phase", "start", "--scenario-dir", str(scenario_dir),
             "--spec", str(spec_path), "--repo-root", str(repo_root)]
    proc_a = subprocess.run(
        cmd_a, cwd=str(repo_root), capture_output=True, text=True,
        encoding="utf-8", errors="replace", env=child_env(), timeout=180,
    )
    write_json(scenario_dir / "raw" / "phaseA-process.json", {
        "schema_version": 1, "kind": "DOGFOOD_RAW_COMMAND",
        "command": cmd_a, "cwd": str(repo_root),
        "returncode": proc_a.returncode, "stdout": proc_a.stdout,
        "stderr": proc_a.stderr, "ran_at": utcnow(),
    })
    if proc_a.returncode != 0:
        raise RuntimeError(f"resume process A failed: {proc_a.stderr or proc_a.stdout}")
    phase_a = read_json(scenario_dir / "raw" / "phaseA.json")
    if phase_a.get("rounds_used_after_begin") != 1 or phase_a.get("round") != 1:
        raise RuntimeError(f"resume process A did not stop in round 1: {phase_a}")
    cmd_b = [sys.executable, "-B", str(Path(__file__).resolve()),
             "--resume-phase", "resume", "--scenario-dir", str(scenario_dir),
             "--spec", str(spec_path), "--repo-root", str(repo_root)]
    proc_b = subprocess.run(
        cmd_b, cwd=str(repo_root), capture_output=True, text=True,
        encoding="utf-8", errors="replace", env=child_env(), timeout=180,
    )
    write_json(scenario_dir / "raw" / "phaseB-process.json", {
        "schema_version": 1, "kind": "DOGFOOD_RAW_COMMAND",
        "command": cmd_b, "cwd": str(repo_root),
        "returncode": proc_b.returncode, "stdout": proc_b.stdout,
        "stderr": proc_b.stderr, "ran_at": utcnow(),
    })
    if proc_b.returncode != 0:
        raise RuntimeError(f"resume process B failed: {proc_b.stderr or proc_b.stdout}")
    phase_b = read_json(scenario_dir / "raw" / "phaseB.json")
    if phase_a["pid"] == phase_b["pid"]:
        raise RuntimeError("resume phase A and B used the same process")
    if (phase_b.get("init_rounds_used") != 1
            or phase_b["before"]["mission"]["rounds_used"] != 1):
        raise RuntimeError("resume process B reset rounds")
    if (phase_b.get("round_after_begin") != 2
            or phase_b["after"]["mission"]["rounds_used"] != 2):
        raise RuntimeError("resume process B did not advance to round 2")
    state_db = scenario_dir / "state.db"
    rg = RoundGuard(state_db)
    ctx = {
        "scenario": "resume",
        "rg": rg,
        "state_db": state_db,
        "mission_id": mission_id,
        "binding": binding,
        "goal": goal,
        "goal_digest": phase_a["goal_digest"],
        "plan_id": phase_a["plan_id"],
        "plan_revision": phase_a["plan_revision"],
        "plan_digest": phase_a["plan_digest"],
        "activation_id": phase_a["activation_id"],
    }
    return finalize_scenario(
        repo_root, scenario_dir, "resume", ctx, oracle, maker_id, 2,
        "raw/phaseB.json",
        {
            "phaseA_pid": phase_a["pid"],
            "phaseB_pid": phase_b["pid"],
            "phaseA_rounds_used_after_begin": phase_a["rounds_used_after_begin"],
            "phaseB_init_rounds_used": phase_b["init_rounds_used"],
            "phaseB_rounds_used_before": phase_b["before"]["mission"]["rounds_used"],
            "phaseB_round_after_begin": phase_b["round_after_begin"],
            "phaseB_rounds_used_after": phase_b["after"]["mission"]["rounds_used"],
            "resume_did_not_reset": True,
        },
    )


SCENARIO_FUNCS = {
    "greenfield": scenario_greenfield,
    "brownfield": scenario_brownfield,
    "skill": scenario_skill,
    "doc": scenario_doc,
    "bug": scenario_bug,
    "corpus": scenario_corpus,
    "resume": scenario_resume,
}


# ---------------------------------------------------------------------------
# Report validation (also used to reject tampered reports).
# ---------------------------------------------------------------------------

def validate_report_data(report: dict, out_dir: Path, repo_root: Path) -> list[str]:
    errors: list[str] = []
    if not isinstance(report, dict):
        return ["report is not a JSON object"]
    if report.get("kind") != "AES_R2_P8_INTEGRATED_DOGFOOD_REPORT":
        errors.append("REPORT_KIND_INVALID")
    if report.get("status") != STATUS:
        errors.append("REPORT_STATUS_INVALID")
    if report.get("host_authenticity_verified") is not False:
        errors.append("REPORT_HOST_AUTH_MUST_BE_FALSE")
    body = {k: v for k, v in report.items() if k != "report_digest"}
    if report.get("report_digest") != _digest(body):
        errors.append("REPORT_DIGEST_INVALID")
    scenarios = report.get("scenarios")
    if not isinstance(scenarios, dict):
        errors.append("REPORT_SCENARIOS_MISSING")
        return errors
    if set(scenarios) != set(SCENARIOS):
        errors.append("REPORT_SCENARIO_SET_INVALID")
    summary = report.get("summary") or {}
    passed = sum(1 for s in scenarios.values() if isinstance(s, dict) and s.get("ok") is True)
    if summary.get("scenario_count") != len(SCENARIOS):
        errors.append("SUMMARY_SCENARIO_COUNT_INVALID")
    if summary.get("passed") != passed or summary.get("failed") != len(SCENARIOS) - passed:
        errors.append("SUMMARY_COUNTS_INVALID")
    for name in SCENARIOS:
        record = scenarios.get(name)
        if not isinstance(record, dict):
            errors.append(f"{name}:missing")
            continue
        if record.get("ok") is not True:
            errors.append(f"{name}:scenario_not_ok:{record.get('error')}")
            continue
        rounds_used = record.get("rounds_used")
        if isinstance(rounds_used, bool) or not isinstance(rounds_used, int) \
                or not 1 <= rounds_used <= MAX_ROUNDS:
            errors.append(f"{name}:rounds_used_out_of_cap:{rounds_used}")
        if record.get("max_rounds") != MAX_ROUNDS:
            errors.append(f"{name}:max_rounds_invalid")
        rounds = record.get("rounds") or []
        if len(rounds) != rounds_used:
            errors.append(f"{name}:round_count_mismatch:{len(rounds)}!={rounds_used}")
        if [r.get("round_no") for r in rounds] != list(range(1, len(rounds) + 1)):
            errors.append(f"{name}:round_numbers_invalid")
        if not rounds or rounds[-1].get("state") != "ACCEPTED":
            errors.append(f"{name}:last_round_not_accepted")
        if record.get("terminal_state") != "READY":
            errors.append(f"{name}:terminal_state_not_ready_round_only")
        if record.get("mission_terminal") is not False:
            errors.append(f"{name}:mission_terminal_not_false")
        if record.get("early_stop_verified") is not True:
            errors.append(f"{name}:round_state_only_not_verified")
        strategy_counts = Counter()
        for row in record.get("strategies") or []:
            if isinstance(row, dict):
                strategy_counts[(row.get("root_cause"), row.get("strategy"))] += 1
        per_root = Counter()
        for (root, _strategy), count in strategy_counts.items():
            per_root[root] += 1
        if any(v > MAX_STRATEGIES for v in per_root.values()):
            errors.append(f"{name}:strategy_cap_violated:{dict(per_root)}")

        scenario_dir = out_dir / name
        maker_context_id = record.get("maker_context_id")
        review_meta = record.get("review_receipt") or {}
        receipt_path = out_dir / review_meta.get("path", f"{name}/review/review-receipt.json")
        if not receipt_path.is_file():
            errors.append(f"{name}:review_receipt_missing")
        else:
            try:
                receipt = read_json(receipt_path)
                receipt_body = {k: v for k, v in receipt.items() if k != "digest"}
                if receipt.get("kind") != "REVIEWER_RECEIPT":
                    errors.append(f"{name}:review_kind_invalid")
                if receipt.get("digest") != _digest(receipt_body):
                    errors.append(f"{name}:review_receipt_digest_invalid")
                if receipt.get("digest") != review_meta.get("digest"):
                    errors.append(f"{name}:review_receipt_meta_digest_mismatch")
                if receipt.get("verdict") != "ACCEPT":
                    errors.append(f"{name}:review_verdict_not_accept")
                if receipt.get("fresh_context") is not True \
                        or receipt.get("read_only") is not True \
                        or receipt.get("no_repair") is not True:
                    errors.append(f"{name}:review_flags_invalid")
                if not receipt.get("reviewer_context_id") \
                        or receipt.get("reviewer_context_id") == maker_context_id \
                        or receipt.get("reviewer_context_id") == receipt.get("maker_context_id"):
                    errors.append(f"{name}:reviewer_not_fresh_context")
                if receipt.get("candidate_digest") != record.get("candidate_digest"):
                    errors.append(f"{name}:review_candidate_digest_mismatch")
                if receipt.get("plan_digest") != record.get("plan_digest"):
                    errors.append(f"{name}:review_plan_digest_mismatch")
                if receipt.get("oracle_digest") != record.get("oracle_digest"):
                    errors.append(f"{name}:review_oracle_digest_mismatch")
                raw_ref = receipt.get("raw_ref")
                raw_path = scenario_dir / raw_ref if isinstance(raw_ref, str) else None
                if raw_path is None or not raw_path.is_file():
                    errors.append(f"{name}:review_raw_missing")
                elif sha256_file(raw_path) != receipt.get("raw_digest"):
                    errors.append(f"{name}:review_raw_digest_mismatch")
                try:
                    orchestrator.verify_reviewer_receipt(
                        receipt,
                        candidate_digest=record.get("candidate_digest"),
                        plan_digest=record.get("plan_digest"),
                        oracle_digest=record.get("oracle_digest"),
                        base_dir=scenario_dir,
                        maker_context_id=maker_context_id,
                    )
                except AESError as exc:
                    errors.append(f"{name}:verify_reviewer_failed:{exc.code}")
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{name}:review_receipt_invalid:{exc}")

        manifest_path = scenario_dir / "candidate-manifest.json"
        if not manifest_path.is_file():
            errors.append(f"{name}:candidate_manifest_missing")
        else:
            try:
                manifest = read_json(manifest_path)
                actual_entries = build_candidate_entries(scenario_dir)
                if manifest.get("files") != actual_entries:
                    errors.append(f"{name}:candidate_manifest_files_mismatch")
                actual_digest = _digest(actual_entries)
                if actual_digest != record.get("candidate_digest"):
                    errors.append(f"{name}:candidate_digest_mismatch")
                if manifest.get("candidate_digest") != actual_digest:
                    errors.append(f"{name}:manifest_digest_mismatch")
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{name}:candidate_manifest_invalid:{exc}")
        oracle_path = scenario_dir / "oracle.json"
        if not oracle_path.is_file():
            errors.append(f"{name}:oracle_missing")
        elif _digest(read_json(oracle_path)) != record.get("oracle_digest"):
            errors.append(f"{name}:oracle_digest_mismatch")

        acceptance_path = out_dir / record.get("acceptance_ref", f"{name}/acceptance.json")
        if not acceptance_path.is_file():
            errors.append(f"{name}:acceptance_missing")
        else:
            try:
                acceptance = read_json(acceptance_path)
                acc_body = {k: v for k, v in acceptance.items() if k != "digest"}
                if acceptance.get("kind") != "ACCEPTANCE_RECEIPT":
                    errors.append(f"{name}:acceptance_kind_invalid")
                if acceptance.get("digest") != _digest(acc_body):
                    errors.append(f"{name}:acceptance_digest_invalid")
                if acceptance.get("digest") != record.get("acceptance_digest"):
                    errors.append(f"{name}:acceptance_meta_digest_mismatch")
                if acceptance.get("subject_digest") != record.get("candidate_digest"):
                    errors.append(f"{name}:acceptance_subject_mismatch")
                if acceptance.get("verdict") != "ACCEPTED":
                    errors.append(f"{name}:acceptance_verdict_invalid")
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{name}:acceptance_invalid:{exc}")

        state_db = scenario_dir / "state.db"
        if not state_db.is_file():
            errors.append(f"{name}:state_db_missing")
        else:
            try:
                con = sqlite3.connect(state_db.resolve().as_uri() + "?mode=ro", uri=True)
                con.row_factory = sqlite3.Row
                try:
                    mission = con.execute(
                        "SELECT rounds_used,max_rounds,state FROM missions "
                        "WHERE mission_id=?", (record.get("mission_id"),)).fetchone()
                    if mission is None:
                        errors.append(f"{name}:state_mission_missing")
                    else:
                        if mission["state"] != "READY":
                            errors.append(f"{name}:state_mission_not_ready_round_only")
                        if mission["rounds_used"] != record.get("rounds_used"):
                            errors.append(f"{name}:state_rounds_used_mismatch")
                        if mission["max_rounds"] != MAX_ROUNDS:
                            errors.append(f"{name}:state_max_rounds_invalid")
                    ms = con.execute(
                        "SELECT state FROM mission_states WHERE mission_id=?",
                        (record.get("mission_id"),)).fetchone()
                    if ms is None:
                        errors.append(f"{name}:state_mission_states_missing")
                    elif ms["state"] not in ("ACCEPTED", "EXECUTING"):
                        errors.append(f"{name}:state_mission_states_not_accepted")
                    binding_row = con.execute(
                        "SELECT acceptance_digest,reviewer_receipt_digest,subject_digest,verdict "
                        "FROM acceptance_bindings WHERE mission_id=?",
                        (record.get("mission_id"),)).fetchone()
                    if binding_row is None:
                        errors.append(f"{name}:state_acceptance_binding_missing")
                    else:
                        if binding_row["acceptance_digest"] != record.get("acceptance_digest"):
                            errors.append(f"{name}:state_acceptance_digest_mismatch")
                        if binding_row["verdict"] != "ACCEPTED":
                            errors.append(f"{name}:state_acceptance_verdict_invalid")
                        if binding_row["reviewer_receipt_digest"] != review_meta.get("digest"):
                            errors.append(f"{name}:state_reviewer_digest_mismatch")
                finally:
                    con.close()
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{name}:state_db_invalid:{exc}")
    return errors


def validate_report_cli(report_path: Path, repo_root: Path) -> int:
    if not report_path.is_file():
        print(json.dumps({"ok": False, "errors": ["REPORT_MISSING"],
                          "report": str(report_path)}, ensure_ascii=False, indent=2))
        return 1
    try:
        report = read_json(report_path)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"ok": False, "errors": [f"REPORT_INVALID:{exc}"],
                          "report": str(report_path)}, ensure_ascii=False, indent=2))
        return 1
    errors = validate_report_data(report, report_path.parent, repo_root)
    print(json.dumps({"ok": not errors, "errors": errors,
                      "report": str(report_path)}, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


def run_all(repo_root: Path, out_dir: Path) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    runner_context_id = "maker-" + uuid.uuid4().hex[:16]
    lock_path = Path(repo_root) / "core" / "AES.lock.json"
    lock_obj = json.loads(lock_path.read_text(encoding="utf-8")) if lock_path.is_file() else {}
    aes_lock = (lock_obj.get("components") or {}).get("AES") or {}
    report = {
        "schema_version": 1,
        "kind": "AES_R2_P8_INTEGRATED_DOGFOOD_REPORT",
        "product": "AES",
        "version": aes_lock.get("version") or "UNKNOWN",
        "ambp_revision": aes_lock.get("ambp_revision") or "UNKNOWN",
        "requirement": "REQ-AES-046",
        "acceptance": "AC-AES-72",
        "task": "T-G28",
        "status": STATUS,
        "evidence_class": EVIDENCE_CLASS,
        "claim_ceiling": "TEST_ENV_ONLY_NOT_ATTESTATION",
        "host_authenticity_verified": False,
        "created_at": utcnow(),
        "runner_context_id": runner_context_id,
        "scenario_order": list(SCENARIOS),
        "scenarios": {},
        "limitations": [
            "LOCAL_TEST_ENV_ONLY_STRUCTURAL; not host attestation and not formal qualification/J5/release.",
            "Fresh reviewer is an independent local subprocess in a new context; it is not an external signer.",
            "P8 candidate construction evidence only; PA PRODUCT_HOLD, license PENDING and formal release boundaries unchanged.",
            "Resume uses a real second local process against the same SQLite RoundGuard DB; it does not simulate host crash guarantees.",
        ],
    }
    for name in SCENARIOS:
        scenario_dir = prepare_scenario_dir(out_dir, name)
        maker_id = f"{runner_context_id}-{name}"
        try:
            record = SCENARIO_FUNCS[name](repo_root, scenario_dir, maker_id)
        except Exception as exc:  # noqa: BLE001
            record = {
                "scenario": name,
                "ok": False,
                "error": f"{type(exc).__name__}: {exc}",
                "traceback": traceback.format_exc()[-4000:],
                "status": STATUS,
                "host_authenticity_verified": False,
                "maker_context_id": maker_id,
            }
            write_json(scenario_dir / "scenario-error.json", record)
        report["scenarios"][name] = record
    passed = sum(1 for n in SCENARIOS if report["scenarios"][n].get("ok") is True)
    failed = len(SCENARIOS) - passed
    report["summary"] = {
        "scenario_count": len(SCENARIOS),
        "passed": passed,
        "failed": failed,
        "all_rounds_within_cap": all(
            isinstance(report["scenarios"][n].get("rounds_used"), int)
            and 1 <= report["scenarios"][n]["rounds_used"] <= MAX_ROUNDS
            and report["scenarios"][n].get("max_rounds") == MAX_ROUNDS
            for n in SCENARIOS),
        "all_strategies_within_cap": all(
            all(v <= MAX_STRATEGIES for v in Counter(
                row.get("root_cause") for row in (report["scenarios"][n].get("strategies") or [])
                if isinstance(row, dict)).values())
            for n in SCENARIOS),
        "all_fresh_reviewed": all(
            (report["scenarios"][n].get("review_receipt") or {}).get("verdict") == "ACCEPT"
            for n in SCENARIOS),
        "all_terminal_accepted": all(
            report["scenarios"][n].get("terminal_state") == "READY"
            and report["scenarios"][n].get("mission_terminal") is False
            for n in SCENARIOS),
    }
    report["report_digest"] = _digest(
        {k: v for k, v in report.items() if k != "report_digest"})
    report_path = out_dir / "dogfood-report.json"
    write_json(report_path, report)
    errors = validate_report_data(report, out_dir, repo_root)
    validation = {
        "schema_version": 1,
        "kind": "DOGFOOD_REPORT_VALIDATION",
        "ok": not errors,
        "errors": errors,
        "report_ref": "dogfood-report.json",
        "report_digest": report["report_digest"],
        "ran_at": utcnow(),
    }
    write_json(out_dir / "dogfood-validation.json", validation)
    summary_out = {
        "ok": failed == 0 and not errors,
        "scenario_count": len(SCENARIOS),
        "passed": passed,
        "failed": failed,
        "report": str(report_path),
        "report_digest": report["report_digest"],
        "validation_errors": errors,
    }
    print(json.dumps(summary_out, ensure_ascii=False, indent=2))
    return 0 if failed == 0 and not errors else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AES R2-P8 integrated dogfood runner")
    parser.add_argument("--out", help="output directory for dogfood-report.json and raw artifacts")
    parser.add_argument("--repo-root", default=None, help="AES repository root (default: parent of scripts/)")
    parser.add_argument("--review", metavar="SCENARIO_DIR",
                        help=argparse.SUPPRESS)
    parser.add_argument("--resume-phase", choices=("start", "resume"),
                        help=argparse.SUPPRESS)
    parser.add_argument("--scenario-dir", help=argparse.SUPPRESS)
    parser.add_argument("--spec", help=argparse.SUPPRESS)
    parser.add_argument("--validate-report", metavar="REPORT_JSON",
                        help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    repo_root = (Path(args.repo_root).resolve() if args.repo_root
                 else Path(__file__).resolve().parents[1])
    load_aes(repo_root)
    if args.review:
        return run_reviewer(Path(args.review).resolve(), repo_root)
    if args.resume_phase:
        if not args.scenario_dir or not args.spec:
            print("--resume-phase requires --scenario-dir and --spec", file=sys.stderr)
            return 2
        return run_resume_worker(
            repo_root, args.resume_phase,
            Path(args.scenario_dir).resolve(), Path(args.spec).resolve())
    if args.validate_report:
        return validate_report_cli(Path(args.validate_report).resolve(), repo_root)
    if not args.out:
        parser.error("--out is required")
    return run_all(repo_root, Path(args.out).resolve())


if __name__ == "__main__":
    raise SystemExit(main())
