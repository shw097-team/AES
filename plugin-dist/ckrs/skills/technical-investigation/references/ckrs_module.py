"""C08 engineering research and evidence-led RCA with isolated experiments."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from ckrs_runtime.core import (
    CliError, SCHEMA_VERSION, read_file_checked, sha256_bytes, utc_now,
    write_json_atomic,
)
from ckrs_runtime.core import is_reparse_point
from ckrs_runtime.orchestration import (
    charge_tool_budget, enforce_research_gate,
)


class JsonParser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)

    def error(self, message):
        raise CliError("BAD_ARGUMENTS", message, 2)


def _tree_hash(root: Path) -> dict:
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts:
            out[p.relative_to(root).as_posix()] = sha256_bytes(p.read_bytes())
    return out


def _copy_project(src: Path, dst: Path):
    shutil.copytree(src, dst,
                    ignore=shutil.ignore_patterns("__pycache__", ".git", "*.pyc"))


def _run_repro(project: Path, repro: list[str], timeout: float = 20.0) -> dict:
    if not isinstance(repro, list) or not repro:
        raise CliError("REPRO_INVALID", "repro 必須是非空 argv list", 2)
    args = list(map(str, repro))
    if args[0] in ("python", "{python}", "sys.executable"):
        args[0] = sys.executable
    allowed = (sys.executable, Path(sys.executable).name)
    if args[0] not in allowed:
        raise CliError("REPRO_COMMAND_DISALLOWED",
                       "只允許本專案 python repro script", 3)
    for a in args[1:]:
        if os.path.isabs(a) and not str(Path(a).resolve()).startswith(
                str(project.resolve())):
            raise CliError("REPRO_PATH_OUTSIDE_PROJECT", a, 3)
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
    try:
        proc = subprocess.run(args, cwd=str(project), env=env, capture_output=True,
                              text=True, encoding="utf-8", errors="replace",
                              timeout=timeout, check=False)
        return {
            "argv": ["python" if i == 0 else a for i, a in enumerate(repro)],
            "exit": proc.returncode, "stdout": proc.stdout,
            "stderr": proc.stderr, "timed_out": False,
        }
    except subprocess.TimeoutExpired as exc:
        return {"argv": repro, "exit": None, "stdout": str(exc.stdout or ""),
                "stderr": str(exc.stderr or ""), "timed_out": True}


def _apply_mutations(dst: Path, mutations: list[dict]) -> tuple[bool, list[dict]]:
    applied = []
    for mut in mutations:
        rel = Path(str(mut.get("file") or ""))
        if rel.is_absolute() or ".." in rel.parts:
            return False, [{"error": "MUTATION_PATH_OUTSIDE_PROJECT"}]
        p = dst / rel
        if not p.is_file():
            return False, [{"error": f"MUTATION_FILE_MISSING:{rel}"}]
        text = p.read_text(encoding="utf-8")
        old, new = str(mut.get("old") or ""), str(mut.get("new") or "")
        if not old or text.count(old) != 1:
            return False, [{"error": f"MUTATION_NOT_UNIQUE:{rel}"}]
        p.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")
        applied.append({
            "file": rel.as_posix(), "old": old, "new": new,
            "rollback": {"file": rel.as_posix(), "old": new, "new": old},
        })
    return True, applied


def _rca_core(case: dict, work_dir: Path):
    project_raw = Path(str(case.get("project_path") or ""))
    if not project_raw.is_absolute():
        project_raw = (Path(case.get("_input_dir") or ".") / project_raw).resolve()
    if not project_raw.is_dir():
        raise CliError("PROJECT_MISSING", f"project 不存在：{project_raw}", 2)
    if is_reparse_point(project_raw):
        raise CliError("PROJECT_UNSAFE", "拒絕 reparse project", 3)
    original_hashes = _tree_hash(project_raw)
    work_dir.mkdir(parents=True, exist_ok=True)
    baseline_dir = work_dir / "baseline"
    if baseline_dir.exists():
        shutil.rmtree(baseline_dir)
    _copy_project(project_raw, baseline_dir)
    baseline = _run_repro(baseline_dir, case.get("repro"))
    failure_sig = str(case.get("expected_failure_signature") or "")
    reproduced = (baseline["exit"] not in (0, None)
                  and (not failure_sig or failure_sig in (
                      baseline["stdout"] + baseline["stderr"])))
    result = {
        "schema_version": SCHEMA_VERSION, "kind": "RCAInvestigation",
        "case_id": case.get("case_id"), "created_at": utc_now(),
        "project_name": case.get("project_name"), "version": case.get("version"),
        "project_path_original_hashes": original_hashes,
        "baseline_repro": baseline, "failure_reproduced": reproduced,
        "external_sources": case.get("external_sources") or [],
        "hypotheses": [], "root_cause": None,
        "root_cause_status": "UNVERIFIED", "minimal_fix": None,
        "affected_tests": case.get("affected_tests") or [],
        "regression": None, "product_modified": False,
        "proposal": None,
    }
    if not reproduced:
        result["reason"] = "NO_REPRODUCED_FAILURE"
        return result
    supporting = []
    for h in case.get("hypotheses") or []:
        hid = str(h.get("id"))
        hyp_dir = work_dir / f"hyp-{re.sub(r'[^A-Za-z0-9_.-]', '_', hid)}"
        if hyp_dir.exists():
            shutil.rmtree(hyp_dir)
        _copy_project(project_raw, hyp_dir)
        ok, applied = _apply_mutations(hyp_dir, h.get("mutations") or [])
        run = _run_repro(hyp_dir, case.get("repro")) if ok else None
        passed = bool(ok and run and run["exit"] == 0)
        hres = {
            "id": hid, "statement": h.get("statement"),
            "mutation_applied": ok, "applied_delta": applied,
            "repro_exit": run["exit"] if run else None,
            "repro_stdout": (run or {}).get("stdout"),
            "repro_stderr": (run or {}).get("stderr"),
            "supports_cause": passed,
            "status": "CONFIRMED_EXPERIMENT" if passed else "REJECTED_EXPERIMENT",
        }
        result["hypotheses"].append(hres)
        if passed:
            supporting.append(hres)
    if len(supporting) == 1:
        sel = supporting[0]
        result["root_cause_status"] = "CONFIRMED_BY_DIFFERENTIAL_EXPERIMENT"
        result["root_cause"] = {
            "hypothesis_id": sel["id"], "statement": sel["statement"],
            "why": "isolated mutation made the same repro exit 0 while baseline failed",
            "evidence_ref": f"raw/hyp-{sel['id']}-result",
        }
        result["minimal_fix"] = sel["applied_delta"]
        result["regression"] = {
            "oracle_command": baseline["argv"],
            "baseline_exit": baseline["exit"], "fixed_exit": 0,
            "same_oracle": True,
            "handoff": "engineering owner applies minimal_fix and runs oracle",
        }
        result["proposal"] = {
            "kind": "ImprovementProposal", "status": "CANDIDATE_ONLY",
            "subject": case.get("project_name"),
            "evidence": [
                {"kind": "baseline", "exit": baseline["exit"]},
                {"kind": "hypothesis", "id": sel["id"], "exit": 0},
            ],
            "affected_tests": result["affected_tests"],
            "rollback": [x.get("rollback") for x in sel["applied_delta"]],
            "applied": False,
        }
    elif len(supporting) > 1:
        result["root_cause_status"] = "UNVERIFIED"
        result["reason"] = "MULTIPLE_HYPOTHESES_FIX_REPRO"
    else:
        result["root_cause_status"] = "UNVERIFIED"
        result["reason"] = "NO_CAUSAL_DIFFERENTIAL_EVIDENCE"
    if _tree_hash(project_raw) != original_hashes:
        raise CliError("ORIGINAL_PROJECT_MODIFIED",
                       "RCA 不可修改原工程", 3)
    return result


def cmd_rca(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs rca-investigate", add_help=False)
    p.add_argument("--case", type=Path, required=True)
    p.add_argument("--work-dir", type=Path, required=True)
    p.add_argument("--out", type=Path)
    p.add_argument("--method", default="native")
    ns = p.parse_args(args)
    if ns.method not in ("native", "single_primary"):
        raise CliError("SINGLE_PRIMARY_METHOD_REQUIRED",
                       "不得啟動兩套完整 RCA 主流程", 3)
    raw, resolved, _ = read_file_checked(ns.case)
    case = json.loads(raw.decode("utf-8-sig"))
    if case.get("alternate_full_workflow") is True:
        raise CliError("SINGLE_PRIMARY_METHOD_REQUIRED",
                       "偵測到第二套完整 RCA workflow", 3)
    case["_input_dir"] = str(resolved.parent)
    result = _rca_core(case, ns.work_dir)
    if ns.out:
        ns.out.mkdir(parents=True, exist_ok=True)
        write_json_atomic(ns.out / "rca-result.json", result)
        for h in result.get("hypotheses", []):
            write_json_atomic(ns.out / "raw" / f"hyp-{h['id']}-result.json", h)
    return {"ok": True, "result": result}


def cmd_rca_verify_fix(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs rca-verify-fix", add_help=False)
    p.add_argument("--case", type=Path, required=True)
    p.add_argument("--hypothesis-id", required=True)
    p.add_argument("--work-dir", type=Path, required=True)
    p.add_argument("--out", type=Path)
    ns = p.parse_args(args)
    raw, resolved, _ = read_file_checked(ns.case)
    case = json.loads(raw.decode("utf-8-sig"))
    case["_input_dir"] = str(resolved.parent)
    hyp = next((h for h in case.get("hypotheses") or []
                if h.get("id") == ns.hypothesis_id), None)
    if hyp is None:
        raise CliError("HYPOTHESIS_MISSING", ns.hypothesis_id, 2)
    project = Path(str(case.get("project_path") or ""))
    if not project.is_absolute():
        project = (resolved.parent / project).resolve()
    original = _tree_hash(project)
    ns.work_dir.mkdir(parents=True, exist_ok=True)
    fresh = ns.work_dir / f"verify-{ns.hypothesis_id}"
    if fresh.exists():
        shutil.rmtree(fresh)
    _copy_project(project, fresh)
    ok, applied = _apply_mutations(fresh, hyp.get("mutations") or [])
    run = _run_repro(fresh, case.get("repro")) if ok else None
    result = {
        "schema_version": SCHEMA_VERSION, "kind": "RCAFixRegression",
        "case_id": case.get("case_id"), "hypothesis_id": ns.hypothesis_id,
        "project_modified": False, "mutation_applied": ok,
        "applied_delta": applied, "oracle_exit": run["exit"] if run else None,
        "oracle_stdout": (run or {}).get("stdout"),
        "oracle_stderr": (run or {}).get("stderr"),
        "same_oracle_regression_ok": bool(run and run["exit"] == 0),
        "original_unchanged": _tree_hash(project) == original,
    }
    if ns.out:
        ns.out.mkdir(parents=True, exist_ok=True)
        write_json_atomic(ns.out / "regression-result.json", result)
    return {"ok": True, "result": result}


def cmd_eng_research(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs engineering-research", add_help=False)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--out", type=Path)
    p.add_argument("--run-dir", type=Path)
    p.add_argument("--actor")
    p.add_argument("--non-research-atomic", action="store_true")
    ns = p.parse_args(args)
    if ns.run_dir is not None and ns.non_research_atomic:
        raise CliError(
            "BAD_ARGUMENTS",
            "--run-dir 與 --non-research-atomic 不可同時使用", 2)
    if ns.run_dir is None and not ns.non_research_atomic:
        raise CliError(
            "ORCHESTRATION_REQUIRED",
            "engineering-research 需要 --run-dir；相容舊呼叫必須顯式 "
            "--non-research-atomic（不是研究 treatment）", 3)
    raw, resolved, _ = read_file_checked(ns.input)
    case = json.loads(raw.decode("utf-8-sig"))
    if case.get("apply_canonical") is True:
        raise CliError("CANONICAL_WRITE_FORBIDDEN",
                       "CKRS 只交研究候選，不寫工程 canonical spec", 3)
    project = Path(str(case.get("project_path") or ""))
    if not project.is_absolute():
        project = (resolved.parent / project).resolve()
    if not project.is_dir():
        raise CliError("PROJECT_MISSING", str(project), 2)
    budget = None
    if ns.run_dir:
        enforce_research_gate(ns.run_dir, "engineering-research", ns.actor)
        budget = charge_tool_budget(
            ns.run_dir, "engineering-research", queries=0, drilldown=False)
    original = _tree_hash(project)
    files = [p for p in sorted(project.rglob("*")) if p.is_file()
             and "__pycache__" not in p.parts and ".git" not in p.parts][:64]
    terms = {t.lower() for t in re.findall(r"[A-Za-z0-9_\u4e00-\u9fff-]{3,}",
                                           str(case.get("question") or ""))}
    findings, locators, corpus_lines = [], [], []
    for f in files:
        if f.suffix.lower() not in (".md", ".txt", ".py", ".json", ".toml", ".yaml"):
            continue
        text = f.read_bytes()[:512 * 1024].decode("utf-8-sig", errors="replace")
        for i, line in enumerate(text.splitlines(), start=1):
            low = line.lower()
            loc = f"{f.relative_to(project).as_posix()}:{i}"
            if line.strip() and len(corpus_lines) < 1000:
                corpus_lines.append((loc, line.strip()[:500]))
            if any(t in low for t in terms):
                locators.append(loc)
                findings.append({"locator": loc, "excerpt": line.strip()[:500]})
    options = case.get("options") or []
    scored = []
    for opt in options:
        name = str(opt.get("name") or "")
        option_matches = [
            (loc, line) for loc, line in corpus_lines
            if name and name.casefold() in line.casefold()]
        score = len(option_matches)
        scored.append({**opt, "evidence_score": score,
                       "supported_locators": [
                           loc for loc, _ in option_matches]})
    scored.sort(key=lambda x: (-x["evidence_score"], str(x.get("name"))))
    selected = scored[0] if scored and scored[0]["evidence_score"] > 0 else None
    stale = case.get("evidence_status") == "STALE" or any(
        e.get("stale") is True for e in case.get("evidence") or [])
    result = {
        "schema_version": SCHEMA_VERSION, "kind": "EngineeringResearch",
        "created_at": utc_now(), "project_name": case.get("project_name"),
        "project_kind": case.get("project_kind") or "independent",
        "question": case.get("question"), "findings": findings[:50],
        "source_locators": locators[:100],
        "selection": {
            "recommended_option": selected.get("name") if selected else None,
            "options": scored,
            "basis": "local_evidence_support_not_authority",
        },
        "spec_candidates": [
            {"text": "Adopt requirement supported by local evidence",
             "evidence_refs": locators[:3]},
            {"text": "Add regression acceptance for the chosen behaviour",
             "evidence_refs": []},
        ],
        "task_candidates": [
            {"title": "Implement candidate delta", "status": "CANDIDATE",
             "evidence_refs": locators[:3]},
            {"title": "Verify affected acceptance tests", "status": "CANDIDATE"},
        ],
        "authority": "candidate_input_only",
        "canonical_writes": 0,
        "project_unchanged": _tree_hash(project) == original,
        "status": "HOLD_STALE_EVIDENCE" if stale else "CANDIDATE_READY",
        "limitations": ["Research material only; engineering owner owns canonical changes"],
    }
    if stale:
        result["selection"]["recommended_option"] = None
        result["reason"] = "STALE_OR_OLD_EVIDENCE_CANNOT_REWRITE_SPEC"
    if ns.out:
        ns.out.mkdir(parents=True, exist_ok=True)
        write_json_atomic(ns.out / "engineering-research.json", result)
    receipt = {"ok": True, "result": result}
    if budget is not None:
        receipt["budget"] = budget
    else:
        receipt["treatment_class"] = "NON_RESEARCH_ATOMIC"
    return receipt


def register(api) -> None:
    api.command("engineering-research", cmd_eng_research,
                "工程需求/選型/架構/任務研究候選，不寫 canonical")
    api.command("rca-investigate", cmd_rca,
                "真重現、假設隔離鑑別、根因/UNVERIFIED、修補/回歸交接")
    api.command("rca-verify-fix", cmd_rca_verify_fix,
                "隔離套用建議修補，以同一 oracle 回歸，不改原工程")
