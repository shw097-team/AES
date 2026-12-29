"""Fail-closed additive r23 validator for P0-1 evidence and behavioral sums."""
from __future__ import annotations

import ast
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import CLAIM_CEILING, REVISION

R23_REL = "evidence/r23/AMBP/r23"
ALLOWED_GAP_STATUSES = frozenset({
    "CLOSED",
    "CLOSED_WITH_HONEST_ENFORCEMENT_LABEL",
    "CLOSED_WITH_HONEST_UNMEASURED_NULLS",
    "CLOSED_OPTIONAL_INTERFACE",
    "DECLARED_NON_BLOCKING_CLAIM_CEILING",
})
PENDING_GAP_TOKENS = (
    "OPEN", "UNRESOLVED", "PENDING", "PLANNED", "CANDIDATE", "TODO", "TBD",
    "UNIMPLEMENTED", "NOT_RUN",
)
REQUIRED_R23_FILES = (
    "README.md",
    "evidence/R23-VERSION.json",
    "evidence/R23-TEST-MANIFEST.json",
    "evidence/R23-PYTEST-EXECUTION.json",
    "evidence/R23-PYTEST-STABILITY.json",
    "evidence/R23-GAP-CLOSURE.json",
    "evidence/R23-BASELINE-PINS.json",
)
SEALED_R22_PINS = {
    "R22-SELF-CHECK.json": "de4b59b53f07382229adee0ce9dc8a616796c8aa5d9c98e843cc1b464d793a66",
    "validate_r22.py": "8ba0c6a4880ded917c3a34f2798dc941a5cf9299ddb44a8226bcd808ee67b8ca",
}
# Sealed additive-history trees from baseline 9eb0aa3.  r23 must never edit
# evidence/r14-r22; per-tree content digests catch any historical byte drift
# (including files that are not individually pinned above).
SEALED_HISTORY_TREE_PINS = {
    "evidence/r14": "a07ae306ee108d1b0b6701f7ef9854edf864ed469ddc34a9b6746bb60816e178",
    "evidence/r18": "c9858d89597279ff665beb875c38689a1bd6c15cecf9ec5fc989b0e717149071",
    "evidence/r19": "be94ba11c1f1389257d49b634cc66d52850aedf212f3bf7086892f93ab01bb55",
    "evidence/r20": "802abdd7894a68a7b868e331fb2a2d6313dc9989a46484207d3bcc8141c37038",
    "evidence/r21": "0593541224d0cb9d2cde7a325164f7da174bd22882c94a5dc69a29d90acee6bf",
    "evidence/r22": "942b93c6c6a36cfe78bb997e30201fda906d2cf264393119da940d3bef61e8c0",
}
REQUIRED_COUNT_KEYS = (
    "r22_wp_nodes", "r22_new_ac_nodes", "r22_unique_test_nodes",
    "inherited_ac_total",
)
INHERITED_COVERAGE = {"covered": 303, "total": 315, "remaining": 12,
                      "remaining_categories": ["artifact", "command", "cross-repo"]}
DURATION_RE = re.compile(
    r"^\s*([0-9]+(?:\.[0-9]+)?)s\s+(?:call|setup|teardown)\s+(.+?)\s*$"
)
# pytest -vv prints skipped nodes with an inline reason before the progress
# percentage, e.g. ``node SKIPPED reason text [ 12%]``; the reason is free
# text, so match the status token and ignore the remainder of the line.
OUTCOME_RE = re.compile(
    r"^(.+?::.+?)\s+(PASSED|FAILED|SKIPPED|ERROR|XFAIL|XPASS).*$"
)


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def canonical_digest(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def parse_pytest_log(text: str) -> dict[str, Any]:
    outcomes: dict[str, str] = {}
    durations: dict[str, float] = {}
    summary = ""
    collected = None
    session_started = False
    collection_line = False
    rootdir = None
    for raw in text.splitlines():
        line = raw.strip("\ufeff\r\n")
        if "test session starts" in line:
            session_started = True
        if re.search(r"collecting\s+\.\.\.\s+collected\s+\d+\s+items?", line):
            collection_line = True
        rm = re.match(r"^rootdir:\s*(.+?)\s*$", line)
        if rm:
            rootdir = rm.group(1)
        cm = re.search(r"\bcollected\s+(\d+)\s+items?\b", line)
        if cm:
            collected = int(cm.group(1))
        m = OUTCOME_RE.match(line)
        if m:
            outcomes[m.group(1)] = m.group(2)
        d = DURATION_RE.match(line)
        if d:
            # pytest --durations prints setup/call/teardown phase rows for the
            # same node.  Sum them per node so elapsed_seconds is the node's
            # total measured duration instead of whichever phase came last.
            node = d.group(2).strip()
            durations[node] = round(
                durations.get(node, 0.0) + float(d.group(1)), 3)
        if re.search(r"\b\d+ (?:passed|failed|errors?)", line) and " in " in line:
            summary = line.strip("= ")
    return {
        "outcomes": outcomes,
        "durations": durations,
        "summary": summary,
        "collected": collected,
        "session_started": session_started,
        "collection_line": collection_line,
        "rootdir": rootdir,
    }


def node_function_exists(repo_root: Path, nodeid: str) -> bool:
    base = nodeid.split("[", 1)[0]
    if "::" not in base:
        return False
    rel, tail = base.split("::", 1)
    p = repo_root / rel
    if not p.is_file():
        return False
    parts = tail.split("::")
    try:
        tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return False
    # Module-level aliases such as ``test_control_436 = test_ac_aes_436``
    # are real collected pytest functions although they are Assign nodes, not
    # FunctionDef nodes.  Resolve plain name-to-name aliases in order.
    module_env: dict[str, ast.AST] = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            module_env[node.name] = node
        elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Name):
            target_node = module_env.get(node.value.id)
            if target_node is not None:
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        module_env[target.id] = target_node
    current = tree.body
    for part in parts:
        found = None
        if current is tree.body and part in module_env:
            found = module_env[part]
        else:
            for node in current:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) \
                        and node.name == part:
                    found = node
                    break
        if found is None:
            return False
        current = getattr(found, "body", [])
    return True


def _close_duration(value: float, observed: float | None) -> bool:
    if observed is None:
        return False
    # pytest --durations prints two decimals; allow formatting tolerance.
    return abs(float(value) - float(observed)) <= 0.021


def validate_execution_receipt(repo_root: str | Path,
                               receipt_path: str | Path,
                               *, require_elapsed: bool = True) -> dict[str, Any]:
    root = Path(repo_root)
    path = Path(receipt_path)
    errors: list[str] = []
    try:
        receipt = read_json(path)
    except Exception:
        return {"ok": False, "errors": ["EXECUTION_RECEIPT_UNREADABLE"]}
    body = {k: v for k, v in receipt.items() if k != "receipt_digest"}
    if receipt.get("receipt_digest") != canonical_digest(body):
        errors.append("EXECUTION_RECEIPT_DIGEST_MISMATCH")
    for key in ("timestamp", "command", "cwd", "env", "log_sha256",
                "exit_code", "results", "test_files", "counts",
                "runner_session_id", "candidate_subject_digest",
                "candidate_subject_file_count", "runner", "summary",
                "result_count"):
        if key not in receipt:
            errors.append(f"EXECUTION_FIELD_MISSING:{key}")
    try:
        from .. import full_scope
        actual_subject, actual_count = full_scope._subject_from_root(root)
    except Exception as exc:  # noqa: BLE001
        actual_subject, actual_count = None, None
        errors.append(f"EXECUTION_SUBJECT_COMPUTE_FAILED:{type(exc).__name__}")
    if actual_subject is not None:
        if receipt.get("candidate_subject_digest") != actual_subject:
            errors.append("EXECUTION_SUBJECT_DIGEST_MISMATCH")
        if receipt.get("candidate_subject_file_count") != actual_count:
            errors.append("EXECUTION_SUBJECT_FILE_COUNT_MISMATCH")
    runner = receipt.get("runner") if isinstance(receipt.get("runner"), dict) else {}
    if runner.get("kind") != "AES_R23_PYTEST_PROBE":
        errors.append("EXECUTION_RUNNER_KIND_INVALID")
    if not isinstance(runner.get("python_executable"), str) or not runner.get("python_executable"):
        errors.append("EXECUTION_RUNNER_PYTHON_MISSING")
    if not isinstance(runner.get("python_version"), str) or not runner.get("python_version"):
        errors.append("EXECUTION_RUNNER_PYTHON_VERSION_MISSING")
    rsha = runner.get("script_sha256")
    if not isinstance(rsha, str) or not re.fullmatch(r"[0-9a-f]{64}", rsha):
        errors.append("EXECUTION_RUNNER_SCRIPT_SHA_INVALID")
    else:
        canonical_script = Path(__file__).resolve().parents[3] / "scripts/run_r23_pytest_probe.py"
        if canonical_script.is_file() and sha256_file(canonical_script) != rsha:
            errors.append("EXECUTION_RUNNER_SCRIPT_SHA_MISMATCH")
    if receipt.get("exit_code") != 0:
        errors.append("EXECUTION_EXIT_NONZERO")
    if not isinstance(receipt.get("command"), list) or not receipt.get("command"):
        errors.append("EXECUTION_COMMAND_INVALID")
    if not isinstance(receipt.get("env"), dict):
        errors.append("EXECUTION_ENV_INVALID")
    try:
        datetime.fromisoformat(str(receipt.get("timestamp")).replace("Z", "+00:00"))
    except Exception:
        errors.append("EXECUTION_TIMESTAMP_INVALID")
    raw_ref = receipt.get("raw_log_ref")
    raw_path = None
    if not isinstance(raw_ref, str) or not raw_ref:
        errors.append("EXECUTION_RAW_LOG_REF_MISSING")
    else:
        raw_path = (root / raw_ref).resolve()
        try:
            raw_path.relative_to(root.resolve())
        except ValueError:
            errors.append("EXECUTION_RAW_LOG_OUTSIDE_ROOT")
            raw_path = None
        if raw_path is not None and not raw_path.is_file():
            errors.append("EXECUTION_RAW_LOG_MISSING")
            raw_path = None
    parsed = None
    if raw_path is not None:
        data = raw_path.read_bytes()
        if hashlib.sha256(data).hexdigest() != receipt.get("log_sha256"):
            errors.append("EXECUTION_LOG_HASH_MISMATCH")
        parsed = parse_pytest_log(data.decode("utf-8", errors="replace"))
        if parsed["outcomes"] and any(v in ("FAILED", "ERROR")
                                      for v in parsed["outcomes"].values()):
            errors.append("EXECUTION_LOG_HAS_FAILURE")
    results = receipt.get("results")
    if not isinstance(results, list) or not results:
        errors.append("EXECUTION_RESULTS_EMPTY")
        results = []
    if receipt.get("result_count") != len(results):
        errors.append("EXECUTION_RECEIPT_RESULT_COUNT_MISMATCH")
    if parsed is not None:
        if not parsed.get("session_started"):
            errors.append("EXECUTION_LOG_SESSION_HEADER_MISSING")
        if not parsed.get("collection_line"):
            errors.append("EXECUTION_LOG_COLLECTION_LINE_MISSING")
        parsed_outcomes = parsed.get("outcomes") or {}
        if not parsed_outcomes:
            errors.append("EXECUTION_LOG_OUTCOMES_MISSING")
        if parsed.get("collected") is None:
            errors.append("EXECUTION_LOG_COLLECTED_MISSING")
        elif (int(parsed.get("collected")) != len(results)
              or int(parsed.get("collected")) != len(parsed_outcomes)):
            errors.append("EXECUTION_LOG_COLLECTED_MISMATCH")
        if not str(parsed.get("summary") or "").strip():
            errors.append("EXECUTION_LOG_SUMMARY_MISSING")
        elif receipt.get("summary") != parsed.get("summary"):
            errors.append("EXECUTION_RECEIPT_SUMMARY_MISMATCH")
    seen = set()
    for row in results:
        if not isinstance(row, dict):
            errors.append("EXECUTION_RESULT_ROW_INVALID")
            continue
        nodeid = row.get("nodeid")
        if not isinstance(nodeid, str) or not nodeid:
            errors.append("EXECUTION_NODEID_MISSING")
            continue
        if nodeid in seen:
            errors.append(f"EXECUTION_NODE_DUPLICATE:{nodeid}")
        seen.add(nodeid)
        outcome = row.get("outcome")
        if outcome not in ("PASSED", "SKIPPED"):
            errors.append(f"EXECUTION_NODE_NOT_PASSED:{nodeid}")
        if not node_function_exists(root, nodeid):
            errors.append(f"TEST_SYMBOL_MISSING:{nodeid}")
        if parsed is not None:
            parsed_outcome = (parsed.get("outcomes") or {}).get(nodeid)
            if parsed_outcome is None:
                errors.append(f"LOG_NODE_MISSING:{nodeid}")
            elif parsed_outcome != outcome:
                errors.append(f"LOG_NODE_OUTCOME_MISMATCH:{nodeid}")
        elapsed = row.get("elapsed_seconds")
        source = row.get("elapsed_source")
        if elapsed is None:
            if source != "NOT_MEASURED":
                errors.append(f"ELAPSED_NOT_MEASURED_SOURCE_INVALID:{nodeid}")
        elif not isinstance(elapsed, (int, float)) or isinstance(elapsed, bool) or elapsed < 0:
            errors.append(f"ELAPSED_INVALID:{nodeid}")
        else:
            if source not in ("pytest_hook_realtime", "pytest_durations_realtime"):
                errors.append(f"ELAPSED_SOURCE_INVALID:{nodeid}")
            if parsed and parsed["durations"]:
                obs = parsed["durations"].get(nodeid)
                if require_elapsed and not _close_duration(elapsed, obs):
                    errors.append(f"ELAPSED_LOG_MISMATCH:{nodeid}")
    # Bind every collected test file's exact bytes into the receipt.  A mapped
    # test body rewritten to always-pass while keeping its nodeid must fail.
    test_files = receipt.get("test_files")
    expected_test_files = sorted({nid.split("::", 1)[0] for nid in seen})
    if not isinstance(test_files, dict) or not test_files:
        errors.append("TEST_FILE_DIGESTS_MISSING")
    else:
        for rel in expected_test_files:
            row = test_files.get(rel)
            if not isinstance(row, dict) or not isinstance(row.get("sha256"), str) \
                    or not re.fullmatch(r"[0-9a-f]{64}", row.get("sha256") or ""):
                errors.append(f"TEST_FILE_DIGEST_MISSING:{rel}")
                continue
            try:
                candidate = (root / rel).resolve()
                candidate.relative_to(root.resolve())
            except (OSError, ValueError):
                errors.append(f"TEST_FILE_PATH_UNSAFE:{rel}")
                continue
            if not candidate.is_file():
                errors.append(f"TEST_FILE_MISSING:{rel}")
                continue
            data = candidate.read_bytes()
            if hashlib.sha256(data).hexdigest() != row.get("sha256"):
                errors.append(f"TEST_FILE_HASH_MISMATCH:{rel}")
            if "bytes" in row and row.get("bytes") != len(data):
                errors.append(f"TEST_FILE_BYTES_MISMATCH:{rel}")
    # Reconcile the receipt rows against the parsed raw log so omitted
    # skipped/outcome lines cannot silently shrink the recorded universe.
    if parsed is not None:
        parsed_outcomes = parsed.get("outcomes") or {}
        if set(parsed_outcomes) != seen:
            if len(parsed_outcomes) != len(seen):
                errors.append("EXECUTION_RESULT_COUNT_MISMATCH")
            extra = sorted(set(parsed_outcomes) - seen)
            if extra:
                errors.append(f"EXECUTION_LOG_EXTRA_NODES:{len(extra)}")
        summary = str(parsed.get("summary") or "")
        passed_count = sum(1 for r in results
                           if isinstance(r, dict) and r.get("outcome") == "PASSED")
        skipped_count = sum(1 for r in results
                            if isinstance(r, dict) and r.get("outcome") == "SKIPPED")
        if passed_count and not re.search(r"\b\d+\s+passed\b", summary):
            errors.append("EXECUTION_SUMMARY_PASSED_MISSING")
        if skipped_count and not re.search(r"\b\d+\s+skipped\b", summary):
            errors.append("EXECUTION_SUMMARY_SKIPPED_MISSING")
        for word, allowed in (("passed", {"PASSED"}),
                              ("skipped", {"SKIPPED"}),
                              ("failed", {"FAILED", "ERROR"}),
                              ("xfailed", {"XFAIL"}),
                              ("xpassed", {"XPASS"})):
            m = re.search(r"(\d+)\s+" + word + r"\b", summary)
            if m:
                observed = sum(1 for r in results
                               if isinstance(r, dict) and r.get("outcome") in allowed)
                if observed != int(m.group(1)):
                    errors.append(
                        f"EXECUTION_SUMMARY_COUNT_MISMATCH:{word}:{observed}!={m.group(1)}")
    counts = receipt.get("counts")
    if not isinstance(counts, dict):
        errors.append("EXECUTION_COUNTS_MISSING")
        counts = {}
    for key in REQUIRED_COUNT_KEYS:
        if key not in counts:
            errors.append(f"EXECUTION_COUNT_MISSING:{key}")
    if counts.get("r22_wp_nodes") != 43:
        errors.append("COUNT_R22_WP_INVALID")
    if counts.get("r22_new_ac_nodes") != 126:
        errors.append("COUNT_R22_NEW_AC_INVALID")
    if counts.get("r22_unique_test_nodes") != 234:
        errors.append("COUNT_R22_UNIQUE_NODES_INVALID")
    if counts.get("inherited_ac_total") != 315:
        errors.append("COUNT_INHERITED_AC_INVALID")
    if counts.get("inherited_coverage") != INHERITED_COVERAGE:
        errors.append("INHERITED_COVERAGE_CLAIM_INVALID")
    if counts.get("overlap_counted_as_independent") is True:
        errors.append("OVERLAP_DOUBLE_COUNTED")
    if not isinstance(counts.get("r23_added_test_nodes"), int):
        errors.append("R23_ADDED_NODE_COUNT_MISSING")
    return {
        "ok": not errors,
        "errors": sorted(set(errors)),
        "result_count": len(results),
        "passed_count": sum(1 for r in results
                            if isinstance(r, dict) and r.get("outcome") == "PASSED"),
        "skipped_count": sum(1 for r in results
                             if isinstance(r, dict) and r.get("outcome") == "SKIPPED"),
        "log_summary": parsed.get("summary") if parsed else None,
    }


def validate_gaps(gaps_path: str | Path, root: str | Path, *,
                  residual_ledger_path: str | Path | None = None,
                  now: str | None = None) -> dict[str, Any]:
    root = Path(root)
    errors: list[str] = []
    try:
        doc = read_json(gaps_path)
    except Exception:
        return {"ok": False, "errors": ["GAPS_UNREADABLE"]}
    gaps = doc.get("gaps")
    if not isinstance(gaps, list) or not gaps:
        return {"ok": False, "errors": ["GAPS_EMPTY"]}
    for gap in gaps:
        if not isinstance(gap, dict) or not gap.get("id"):
            errors.append("GAP_ROW_INVALID")
            continue
        status = str(gap.get("status") or "").upper()
        if status not in ALLOWED_GAP_STATUSES:
            errors.append(f"GAP_NOT_CLOSED:{gap.get('id')}:{status}")
        if any(tok in status for tok in PENDING_GAP_TOKENS):
            errors.append(f"GAP_PENDING_TOKEN:{gap.get('id')}:{status}")
        ref = gap.get("evidence_ref")
        if not isinstance(ref, str) or not ref:
            errors.append(f"GAP_EVIDENCE_MISSING:{gap.get('id')}")
        elif not (root / ref).is_file():
            errors.append(f"GAP_EVIDENCE_FILE_MISSING:{gap.get('id')}:{ref}")
        if not str(gap.get("closure_condition") or "").strip():
            errors.append(f"GAP_CLOSURE_CONDITION_MISSING:{gap.get('id')}")
    # WP-PEV3-03: validate_gaps must actually read residual_unverified and bind
    # it to the append-only global residual ledger (no silent disappearance).
    residual_info: dict[str, Any] = {"count": 0, "bound_to_ledger": False}
    residual = doc.get("residual_unverified")
    if residual is not None:
        if not isinstance(residual, list):
            errors.append("RESIDUAL_UNVERIFIED_NOT_LIST")
        else:
            residual_info["count"] = len(residual)
            lp = residual_ledger_path or doc.get("residual_ledger_path")
            if residual:
                if not lp:
                    errors.append("RESIDUAL_LEDGER_NOT_BOUND")
                else:
                    led_path = Path(lp)
                    if not led_path.is_absolute():
                        led_path = root / led_path
                    try:
                        from . import residual_ledger as _rl
                        led = _rl.ResidualLedger(led_path)
                        summ = _rl.summary(led, now=now)
                        state = led.state()
                        residual_info.update({
                            "bound_to_ledger": True,
                            "ledger_path": str(led_path),
                            "ledger_head": summ.get("ledger"),
                            "active": summ.get("active"),
                            "expired": summ.get("expired"),
                            "reopened": summ.get("reopened"),
                        })
                        active = set(summ.get("active") or [])
                        closed = set(summ.get("closed") or [])
                        expired = set(summ.get("expired") or [])
                        reopened = set(summ.get("reopened") or [])
                        invalid_ids = {x["residual_id"] for x in (summ.get("invalid") or [])
                                       if isinstance(x, dict)}
                        for item in residual:
                            if not isinstance(item, dict) or not item.get("id"):
                                errors.append("RESIDUAL_UNVERIFIED_ROW_INVALID")
                                continue
                            rid = str(item["id"])
                            if rid in invalid_ids:
                                errors.append(f"RESIDUAL_LEDGER_RECORD_INVALID:{rid}")
                            if rid in expired:
                                errors.append(f"RESIDUAL_EXPIRED:{rid}")
                            elif rid in reopened:
                                errors.append(f"RESIDUAL_REOPENED_BLOCKED:{rid}")
                            elif rid not in active and rid not in closed:
                                errors.append(f"RESIDUAL_UNVERIFIED_NOT_IN_LEDGER:{rid}")
                            st = (state.get(rid) or {}).get("status")
                            if rid in state and st not in ("ACCEPTED_UNTIL", "CLOSED"):
                                errors.append(f"RESIDUAL_UNVERIFIED_NOT_ACCEPTED:{rid}:{st}")
                    except Exception as exc:  # noqa: BLE001
                        errors.append(f"RESIDUAL_LEDGER_INVALID:{type(exc).__name__}")
            else:
                residual_info["bound_to_ledger"] = True
    return {"ok": not errors, "errors": sorted(set(errors)),
            "gap_count": len(gaps), "residual_unverified": residual_info}


def validate_test_manifest(repo_root: str | Path, manifest_path: str | Path,
                           execution_receipt: dict[str, Any]) -> dict[str, Any]:
    root = Path(repo_root)
    errors: list[str] = []
    try:
        manifest = read_json(manifest_path)
    except Exception:
        return {"ok": False, "errors": ["TEST_MANIFEST_UNREADABLE"]}
    required_p0 = [f"P0-{i}" for i in range(10)]
    covered = set()
    for row in manifest.get("mappings", []):
        if not isinstance(row, dict):
            errors.append("TEST_MAPPING_INVALID")
            continue
        p0 = row.get("p0")
        if p0 in required_p0:
            covered.add(p0)
        for nodeid in row.get("test_nodes") or []:
            if not isinstance(nodeid, str) or not node_function_exists(root, nodeid):
                errors.append(f"MAPPED_TEST_MISSING:{p0}:{nodeid}")
    for p0 in required_p0:
        if p0 not in covered:
            errors.append(f"P0_MAPPING_MISSING:{p0}")
    passed = {r.get("nodeid") for r in execution_receipt.get("results", [])
              if isinstance(r, dict) and r.get("outcome") == "PASSED"}
    for row in manifest.get("behavioral_acceptance", []):
        if not isinstance(row, dict):
            errors.append("ACCEPTANCE_ROW_INVALID")
            continue
        for nodeid in row.get("test_nodes") or []:
            if nodeid not in passed:
                errors.append(f"ACCEPTANCE_NODE_NOT_PASSED:{row.get('id')}:{nodeid}")
    if manifest.get("claim_ceiling") != CLAIM_CEILING:
        errors.append("TEST_MANIFEST_CLAIM_CEILING_INVALID")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "p0_covered": sorted(covered)}


def validate_version(root: str | Path) -> dict[str, Any]:
    root = Path(root)
    errors = []
    ver_path = root / R23_REL / "evidence/R23-VERSION.json"
    try:
        ver = read_json(ver_path)
    except Exception:
        return {"ok": False, "errors": ["R23_VERSION_FILE_MISSING"]}
    if ver.get("revision") != REVISION:
        errors.append("R23_REVISION_MISMATCH")
    if ver.get("version") != "1.1.2" or ver.get("ambp_revision") != (
            "2026.12.26-r20-ckrs-0.9.0-fullstack-promotion"):
        errors.append("R23_CARRIED_VERSION_MISMATCH")
    for rel in ("pyproject.toml",):
        p = root / rel
        if not p.is_file() or 'version = "1.1.2"' not in p.read_text(encoding="utf-8"):
            errors.append(f"PROJECT_VERSION_MISMATCH:{rel}")
    profile = root / "core/profiles/aes-joint.json"
    if not profile.is_file() or read_json(profile).get("product_version") != "1.1.2":
        errors.append("PROFILE_VERSION_MISMATCH")
    for rel in ("README.md", "AGENTS.md"):
        p = root / rel
        if not p.is_file():
            errors.append(f"DOC_MISSING:{rel}")
        else:
            text = p.read_text(encoding="utf-8", errors="ignore").lower()
            if "r23" not in text or "1.1.2" not in text or "private_deliverable" not in text:
                errors.append(f"DOC_R23_PRIVATE_TRUTH_MISSING:{rel}")
    return {"ok": not errors, "errors": sorted(set(errors))}


def validate_p0_6_evidence(root: str | Path) -> dict[str, Any]:
    """Fail closed when generated AIKD trigger/consumer receipts are absent."""
    root = Path(root)
    p06 = root / R23_REL / "evidence/P0-6"
    if not p06.is_dir():
        return {"ok": False, "errors": ["P0_6_EVIDENCE_DIR_MISSING"],
                "claim_ceiling": CLAIM_CEILING}
    try:
        from .. import capability_routing
        res = capability_routing.verify_aikd_receipts(
            p06, base_dir=root, task_id=None)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False,
                "errors": [f"P0_6_VERIFY_EXCEPTION:{type(exc).__name__}"],
                "claim_ceiling": CLAIM_CEILING}
    errors = list(res.get("errors") or [])
    if res.get("ok") is not True and not errors:
        errors.append("P0_6_VERIFY_NOT_OK")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False}


def validate_p0_7_evidence(root: str | Path) -> dict[str, Any]:
    """Require the current P0-7 sandbox read-only probe to show real denial."""
    root = Path(root)
    evidence = root / R23_REL / "evidence/P0-7-REAL-PROBES.json"
    errors: list[str] = []
    if not evidence.is_file():
        return {"ok": False,
                "errors": ["P0_7_EVIDENCE_MISSING"],
                "claim_ceiling": CLAIM_CEILING}
    try:
        doc = read_json(evidence)
        probe = doc.get("readonly_sandbox_probe")
        if not isinstance(probe, dict):
            errors.append("P0_7_SANDBOX_PROBE_SUMMARY_MISSING")
            probe = {}
        if probe.get("status") != "DENIED":
            errors.append("P0_7_SANDBOX_PROBE_NOT_DENIED")
        if (probe.get("validation") or {}).get("ok") is not True:
            errors.append("P0_7_SANDBOX_PROBE_VALIDATION_NOT_OK")
        if probe.get("version_matches_registered_core") is not True:
            errors.append("P0_7_SANDBOX_CORE_MISMATCH")
        ref = probe.get("receipt_ref")
        if not isinstance(ref, str) or not ref:
            errors.append("P0_7_SANDBOX_PROBE_REF_MISSING")
        else:
            rp = (root / ref).resolve()
            try:
                rp.relative_to(root.resolve())
            except ValueError:
                errors.append("P0_7_SANDBOX_PROBE_REF_OUTSIDE_ROOT")
                rp = None
            if rp is None or not rp.is_file():
                errors.append("P0_7_SANDBOX_PROBE_RECEIPT_MISSING")
            else:
                if sha256_file(rp) != probe.get("receipt_sha256"):
                    errors.append("P0_7_SANDBOX_PROBE_RECEIPT_HASH_MISMATCH")
                from . import role_routing
                val = role_routing.validate_readonly_probe_receipt(read_json(rp))
                if val.get("ok") is not True:
                    errors.extend("P0_7_SANDBOX_PROBE:" + e
                                  for e in val.get("errors") or ["INVALID"])
    except Exception as exc:  # noqa: BLE001
        errors.append(f"P0_7_EVIDENCE_UNREADABLE:{type(exc).__name__}")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False}


def validate_sealed_pins(root: str | Path) -> dict[str, Any]:
    root = Path(root)
    errors = []
    history = []
    r22 = root / "evidence/r22/AMBP/r22"
    checks = {
        "R22-SELF-CHECK.json": r22 / "R22-SELF-CHECK.json",
        "validate_r22.py": r22 / "validation/validate_r22.py",
    }
    for key, path in checks.items():
        if not path.is_file():
            errors.append(f"SEALED_R22_MISSING:{key}")
        elif sha256_file(path) != SEALED_R22_PINS[key]:
            errors.append(f"SEALED_R22_DRIFT:{key}")
    for rel, expected in SEALED_HISTORY_TREE_PINS.items():
        base = root / rel
        if not base.is_dir():
            errors.append(f"SEALED_HISTORY_MISSING:{rel}")
            continue
        h = hashlib.sha256()
        count = 0
        for p in sorted(base.rglob("*")):
            if not p.is_file():
                continue
            if "__pycache__" in p.parts or p.suffix.lower() in (".pyc", ".pyo"):
                continue
            rel_file = p.relative_to(root).as_posix()
            h.update(rel_file.encode("utf-8"))
            h.update(b"\0")
            h.update(sha256_file(p).encode("ascii"))
            h.update(b"\n")
            count += 1
        actual = h.hexdigest()
        history.append({"path": rel, "sha256": actual, "files": count,
                        "expected": expected, "match": actual == expected})
        if actual != expected:
            errors.append(f"SEALED_HISTORY_DRIFT:{rel}")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "history_trees": history}


def validate_r23(root: str | Path, *, require_sealed: bool = True,
                 require_stored_self_check: bool = True,
                 require_independent_review: bool = True,
                 review_config: str | Path | dict[str, Any] | None = None,
                 test_allow_unprotected_review_store: bool = False) -> dict[str, Any]:
    root = Path(root)
    base = root / R23_REL
    errors: list[str] = []
    for rel in REQUIRED_R23_FILES:
        if not (base / rel).is_file():
            errors.append(f"R23_FILE_MISSING:{rel}")
    if errors:
        receipt = {
            "schema_version": 1,
            "kind": "AES_R23_SELF_CHECK",
            "revision": REVISION,
            "ok": False,
            "status": "FAIL",
            "errors": sorted(set(errors)),
            "structural_ok": False,
            "independent_review_required": require_independent_review,
            "review_gate": None,
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }
        receipt["receipt_digest"] = canonical_digest(receipt)
        return receipt
    exec_path = base / "evidence/R23-PYTEST-EXECUTION.json"
    exec_receipt = read_json(exec_path)
    exec_res = validate_execution_receipt(root, exec_path)
    errors.extend(exec_res["errors"])
    gaps_res = validate_gaps(base / "evidence/R23-GAP-CLOSURE.json", root)
    errors.extend(gaps_res["errors"])
    manifest_res = validate_test_manifest(
        root, base / "evidence/R23-TEST-MANIFEST.json", exec_receipt)
    errors.extend(manifest_res["errors"])
    version_res = validate_version(root)
    errors.extend(version_res["errors"])
    p06_res = validate_p0_6_evidence(root)
    errors.extend(p06_res["errors"])
    p07_res = validate_p0_7_evidence(root)
    errors.extend(p07_res["errors"])
    if require_sealed:
        pins = validate_sealed_pins(root)
        errors.extend(pins["errors"])
    stability_path = base / "evidence/R23-PYTEST-STABILITY.json"
    try:
        stability = read_json(stability_path)
        if stability.get("ok") is not True:
            errors.append("PYTEST_STABILITY_NOT_OK")
        if stability.get("stable_node_digest") is None:
            errors.append("PYTEST_STABILITY_DIGEST_MISSING")
    except Exception:
        errors.append("PYTEST_STABILITY_UNREADABLE")
        stability = {}
    if isinstance(exec_receipt, dict) and isinstance(exec_receipt.get("results"), list):
        run2_path = base / "evidence/R23-PYTEST-RUN2.json"
        if not run2_path.is_file():
            errors.append("PYTEST_RUN2_MISSING")
        else:
            r2_validation = validate_execution_receipt(root, run2_path)
            errors.extend("PYTEST_RUN2:" + e
                          for e in r2_validation.get("errors") or [])
            try:
                run2_doc = read_json(run2_path)
            except Exception:
                run2_doc = {}
            if isinstance(run2_doc, dict) and isinstance(run2_doc.get("results"), list):
                m1 = {str(r.get("nodeid")): r.get("outcome")
                      for r in exec_receipt.get("results") or [] if isinstance(r, dict)}
                m2 = {str(r.get("nodeid")): r.get("outcome")
                      for r in run2_doc.get("results") or [] if isinstance(r, dict)}
                if m1 != m2:
                    errors.append("PYTEST_RUNS_NOT_IDENTICAL")
                if exec_receipt.get("counts") != run2_doc.get("counts"):
                    errors.append("PYTEST_COUNTS_MISMATCH")
                if stability.get("run1_receipt_digest") != exec_receipt.get("receipt_digest"):
                    errors.append("STABILITY_RUN1_DIGEST_MISMATCH")
                if stability.get("run2_receipt_digest") != run2_doc.get("receipt_digest"):
                    errors.append("STABILITY_RUN2_DIGEST_MISMATCH")
                if stability.get("run1_log_sha256") != exec_receipt.get("log_sha256"):
                    errors.append("STABILITY_RUN1_LOG_MISMATCH")
                if stability.get("run2_log_sha256") != run2_doc.get("log_sha256"):
                    errors.append("STABILITY_RUN2_LOG_MISMATCH")
                actual_stable = hashlib.sha256(
                    canonical_json(sorted(m1.items())).encode("utf-8")).hexdigest()
                if stability.get("stable_node_digest") != actual_stable:
                    errors.append("STABILITY_NODE_DIGEST_MISMATCH")
    # Bind the additive revision to the actual candidate subject.  A stored
    # self-check (written after evidence generation) must continue to match the
    # current tree; any later byte change invalidates the closure.
    try:
        from .. import full_scope
        actual_subject, actual_count = full_scope._subject_from_root(root)
    except Exception as exc:  # noqa: BLE001
        actual_subject, actual_count = None, None
        errors.append(f"R23_SUBJECT_COMPUTE_FAILED:{type(exc).__name__}")
    structural_errors = list(errors)
    stored_path = base / "R23-SELF-CHECK.json"
    if require_stored_self_check:
        if stored_path.is_file():
            try:
                stored = read_json(stored_path)
                stored_body = {k: v for k, v in stored.items()
                               if k != "receipt_digest"}
                stored_shape_ok = True
                if stored.get("kind") != "AES_R23_SELF_CHECK" \
                        or stored.get("revision") != REVISION:
                    errors.append("R23_STORED_SELF_CHECK_INVALID")
                    structural_errors.append("R23_STORED_SELF_CHECK_INVALID")
                    stored_shape_ok = False
                if stored.get("receipt_digest") != canonical_digest(stored_body):
                    errors.append("R23_STORED_SELF_CHECK_DIGEST_MISMATCH")
                    structural_errors.append("R23_STORED_SELF_CHECK_DIGEST_MISMATCH")
                    stored_shape_ok = False
                if stored.get("candidate_subject_digest") != actual_subject:
                    errors.append("R23_SELF_CHECK_SUBJECT_DRIFT")
                    structural_errors.append("R23_SELF_CHECK_SUBJECT_DRIFT")
                if stored.get("candidate_subject_file_count") != actual_count:
                    errors.append("R23_SELF_CHECK_FILE_COUNT_DRIFT")
                    structural_errors.append("R23_SELF_CHECK_FILE_COUNT_DRIFT")
                stored_final = (
                    stored.get("ok") is True
                    and stored.get("status") == "PASS"
                    and stored.get("errors") == []
                    and stored.get("structural_ok") is True
                    and stored.get("independent_review_required") is True
                    and isinstance(stored.get("review_gate"), dict)
                    and stored["review_gate"].get("ok") is True
                )
                stored_pending = (
                    stored.get("ok") is False
                    and stored.get("status") == "FAIL"
                    and stored.get("structural_ok") is True
                    and stored.get("independent_review_required") is True
                    and stored.get("review_gate") is None
                    and "INDEPENDENT_REVIEW_MISSING"
                    in (stored.get("errors") or [])
                )
                if stored_shape_ok and not (stored_final or stored_pending):
                    errors.append("R23_STORED_SELF_CHECK_INVALID")
                    structural_errors.append("R23_STORED_SELF_CHECK_INVALID")
                if (require_independent_review and review_config is not None
                        and not stored_final):
                    errors.append("R23_STORED_SELF_CHECK_NOT_FINAL")
            except Exception:  # noqa: BLE001
                errors.append("R23_STORED_SELF_CHECK_UNREADABLE")
                structural_errors.append("R23_STORED_SELF_CHECK_UNREADABLE")
        else:
            errors.append("R23_SELF_CHECK_MISSING")
            structural_errors.append("R23_SELF_CHECK_MISSING")
    review_gate_receipt = None
    if require_independent_review:
        from . import review_gate
        if review_config is not None and not test_allow_unprotected_review_store:
            errors.append("REVIEW_CONFIG_UNTRUSTED")
        if review_config is not None and test_allow_unprotected_review_store:
            try:
                cfg = (review_config if isinstance(review_config, dict)
                       else read_json(review_config))
                if not isinstance(cfg, dict):
                    raise ValueError("review config must be object")
                review_gate_receipt = review_gate.validate_review_bundle(
                    cfg["r1_path"], cfg["r2_path"],
                    trust_store_path=cfg["trust_store_path"],
                    pinned_trust_digest=str(cfg["pinned_trust_digest"]),
                    subject_digest=str(actual_subject or ""),
                    expected_tree_digest=str(actual_subject or ""),
                    expected_file_count=actual_count,
                    require_protected_path=not test_allow_unprotected_review_store,
                    seen_nonces=set(cfg.get("seen_nonces") or []),
                )
                if review_gate_receipt.get("ok") is not True:
                    errors.extend(
                        "INDEPENDENT_REVIEW:" + e
                        for e in review_gate_receipt.get("errors") or
                        ["REVIEW_GATE_FAILED"])
            except Exception as exc:  # noqa: BLE001
                errors.append(f"INDEPENDENT_REVIEW_INVALID:{type(exc).__name__}")
        else:
            protected = review_gate.load_protected_review_bundle(
                str(actual_subject or ""), expected_file_count=actual_count)
            if protected.get("ok") is not True:
                errors.append("INDEPENDENT_REVIEW_MISSING")
                errors.extend(
                    "PROTECTED_REVIEW:" + e
                    for e in protected.get("errors") or ["REVIEW_UNAVAILABLE"])
            else:
                review_gate_receipt = protected.get("review_gate")
                if (not isinstance(review_gate_receipt, dict)
                        or review_gate_receipt.get("ok") is not True):
                    errors.append("INDEPENDENT_REVIEW:REVIEW_GATE_FAILED")
    receipt = {
        "schema_version": 1,
        "kind": "AES_R23_SELF_CHECK",
        "revision": REVISION,
        "ok": not errors,
        "status": "PASS" if not errors else "FAIL",
        "errors": sorted(set(errors)),
        "structural_ok": not structural_errors,
        "counts": exec_receipt.get("counts", {}),
        "candidate_subject_digest": actual_subject,
        "candidate_subject_file_count": actual_count,
        "independent_review_required": require_independent_review,
        "review_gate": review_gate_receipt,
        "results": {
            "execution": exec_res,
            "gaps": gaps_res,
            "manifest": manifest_res,
            "version": version_res,
            "p0_6": p06_res,
            "p0_7": p07_res,
        },
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "formal_qualification": False,
        "production_release": False,
    }
    receipt["receipt_digest"] = canonical_digest(receipt)
    return receipt


__all__ = [
    "ALLOWED_GAP_STATUSES",
    "INHERITED_COVERAGE",
    "R23_REL",
    "REQUIRED_COUNT_KEYS",
    "SEALED_R22_PINS",
    "canonical_digest",
    "node_function_exists",
    "parse_pytest_log",
    "read_json",
    "sha256_file",
    "validate_execution_receipt",
    "validate_gaps",
    "validate_p0_6_evidence",
    "validate_p0_7_evidence",
    "validate_r23",
    "validate_sealed_pins",
    "validate_test_manifest",
    "validate_version",
]
