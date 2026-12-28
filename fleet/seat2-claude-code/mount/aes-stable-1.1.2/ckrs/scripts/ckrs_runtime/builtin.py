"""Built-in C01 commands: foundation only, never a claim of full product."""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

from .brief import RESEARCH_MODES, parse_brief
from .core import (
    CliError, SCHEMA_VERSION, BudgetLedger, read_file_checked, read_json,
    sha256_bytes, split_query_terms, utc_now, write_json_atomic,
)


class JsonParser(argparse.ArgumentParser):
    def error(self, message):
        raise CliError("BAD_ARGUMENTS", message, 2)


def _plugin_meta(plugin_root: Path) -> dict:
    return read_json(plugin_root / "plugin.json")


def _skill_entries(plugin_root: Path) -> list[str]:
    preferred = ["research", "knowledge-search", "technical-investigation"]
    names = []
    paths = list((plugin_root / "skills").glob("*/SKILL.md"))
    paths.sort(key=lambda p: (
        preferred.index(p.parent.name) if p.parent.name in preferred
        else len(preferred), p.parent.name))
    for path in paths:
        text = path.read_text(encoding="utf-8")
        m = re.search(r"^name:\s*(\S+)\s*$", text, re.M)
        names.append(m.group(1) if m else path.parent.name)
    return names


def _dependency_metadata(plugin_root: Path) -> tuple[dict, str]:
    """Read the single bundled dependency inventory inside this plugin root."""
    candidate = plugin_root / "dependencies.json"
    if candidate.is_file():
        return read_json(candidate), str(candidate)
    raise CliError(
        "DEPENDENCY_METADATA_MISSING",
        "找不到 bundled plugin dependencies.json；拒絕猜測執行期依賴狀態", 3)


def _plugin_tree_sha256(plugin_root: Path) -> str:
    """Stable content identity; excludes tests and runtime caches."""
    skip_parts = {"tests", "__pycache__", ".pytest_cache", ".git"}
    rows = []
    for path in plugin_root.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(plugin_root)
        if any(part in skip_parts for part in rel.parts):
            continue
        rows.append(
            rel.as_posix() + "\0" + sha256_bytes(path.read_bytes()) + "\n"
        )
    return sha256_bytes("".join(sorted(rows)).encode("utf-8"))


def _runtime_identity(plugin_root: Path) -> tuple[str, str, str]:
    """Return (manifest_version, runtime_version, knowledge_v1_sha256).

    Fail closed when the runtime package version and plugin manifest drift.
    """
    from . import __version__ as runtime_version

    meta = _plugin_meta(plugin_root)
    manifest_version = str(meta.get("version") or "")
    if str(runtime_version) != manifest_version:
        raise CliError(
            "RUNTIME_VERSION_MISMATCH",
            f"runtime __version__ {runtime_version} != plugin.json version {manifest_version}",
            2, {"runtime_version": str(runtime_version),
                "manifest_version": manifest_version})
    kv_path = Path(__file__).resolve().parent / "knowledge_v1.py"
    if not kv_path.is_file():
        raise CliError("KNOWLEDGE_RUNTIME_MISSING", "knowledge_v1.py 不在 runtime 套件內", 2)
    return manifest_version, str(runtime_version), sha256_bytes(kv_path.read_bytes())


def cmd_version(args: list[str], ctx: dict) -> dict:
    if args:
        raise CliError("BAD_ARGUMENTS", "version 不接受參數")
    plugin_root = ctx["plugin_root"]
    meta = _plugin_meta(plugin_root)
    deps, deps_source = _dependency_metadata(plugin_root)
    dep_runtime = deps.get("runtime_dependency_on_pa_ases")
    if dep_runtime is not False:
        raise CliError("DEPENDENCY_METADATA_INVALID",
                       "CKRS bundled dependency metadata 必須明示 runtime_dependency_on_pa_ases=false", 3)
    tree_sha = _plugin_tree_sha256(plugin_root)
    manifest_version, runtime_version, kv_sha = _runtime_identity(plugin_root)
    return {
        "ok": True,
        "schema_version": SCHEMA_VERSION,
        "name": meta.get("name"),
        "version": manifest_version,
        "runtime_version": runtime_version,
        "manifest_version": manifest_version,
        "runtime_module_version": runtime_version,
        "runtime_module_sha256": kv_sha,
        "plugin_root": str(plugin_root),
        "plugin_manifest_sha256": sha256_bytes(
            (plugin_root / "plugin.json").read_bytes()),
        "plugin_tree_sha256": tree_sha,
        "plugin_identity": {
            "name": meta.get("name"),
            "version": meta.get("version"),
            "tree_sha256": tree_sha,
            "identity_basis": "VERSION_AND_CONTENT_TREE_NOT_CACHE_PATH",
        },
        "schema": meta.get("$schema"),
        "entries": _skill_entries(plugin_root),
        "runtime_dependency_on_pa_ases": dep_runtime,
        "dependency_metadata_source": deps_source,
        "release_class": "formal_release",
        "foundation_level": "PRIMARY_RELEASED_GPT_UPGRADE",
        "release_status": "RELEASED_CKRS_0_9_0_MAIN_LOCAL_TEST_ENV_ONLY",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }


def cmd_capabilities(args: list[str], ctx: dict) -> dict:
    if args:
        raise CliError("BAD_ARGUMENTS", "capabilities 不接受參數")
    plugin_root = ctx["plugin_root"]
    product_root = ctx["product_root"]
    meta = _plugin_meta(plugin_root)
    manifest_version, runtime_version, kv_sha = _runtime_identity(plugin_root)
    deps = {}
    deps, deps_source = _dependency_metadata(plugin_root)
    rows = []
    for row in deps.get("dependencies") or []:
        rows.append({
            "role": row.get("role"), "name": row.get("name"),
            "state": row.get("state"), "wiring": row.get("wiring"),
            "fallback": row.get("fallback"),
        })
    mature_py = os.environ.get("CKRS_MATURE_PYTHON")
    if not mature_py:
        cand = Path(os.environ.get("USERPROFILE") or str(Path.home())) / \
            ".cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
        mature_py = str(cand) if cand.is_file() else None
    qmd_bin = os.environ.get("CKRS_QMD_BIN")
    qmd_node = os.environ.get("CKRS_QMD_NODE")
    if not qmd_bin:
        qmd_available = False
        qmd_basis = "CKRS_QMD_BIN not set; BM25/char-vector remains lexical fallback only"
    elif not Path(qmd_bin).is_file():
        qmd_available = False
        qmd_basis = (
            f"CKRS_QMD_BIN is not a file ({qmd_bin}); "
            "run qmd-doctor; BM25/char-vector remains fallback only"
        )
    else:
        qmd_path = Path(qmd_bin).resolve()
        requires_node = (os.name == "nt"
                         and qmd_path.suffix.lower() not in (".cmd", ".bat"))
        node_present = (not requires_node) or bool(
            qmd_node and Path(qmd_node).is_file())
        version = None
        package = qmd_path.parent.parent / "package.json"
        if package.is_file():
            try:
                version = read_json(package).get("version")
            except Exception:  # noqa: BLE001
                version = None
        if requires_node and not node_present:
            qmd_available = False
            qmd_basis = (
                "CKRS_QMD_NODE executable is required for a non-.cmd/.bat "
                "QMD launcher; run qmd-doctor; fallback remains lexical only"
            )
        else:
            qmd_available = True
            qmd_basis = (
                f"QMD {version or 'version-unverified'} wiring via "
                "CKRS_QMD_BIN/CKRS_QMD_NODE; run qmd-doctor for node/version/"
                "model-cache probe; BM25/char-vector remains named fallback"
            )
    capabilities = [
        {"capability": "authorized_local_search", "status": "AVAILABLE",
         "basis": "rg exact search with path/reparse/scope checks; lexical fallback is not semantic"},
        {"capability": "advanced_parser_mature_equivalent",
         "status": "AVAILABLE_CONFIGURED" if mature_py else "BLOCKED",
         "basis": ("parse-mature via existing pdfplumber/pypdfium2/python-docx/openpyxl/python-pptx runtime; Docling itself not claimed"
                   if mature_py else "mature runtime not configured; basic parser is LIMITED fallback")},
        {"capability": "hybrid_semantic_qmd",
         "status": "AVAILABLE_CONFIGURED" if qmd_available else "BLOCKED_CONFIGURATION_MISSING",
         "basis": qmd_basis},
        {"capability": "kb_fixture_contract", "status": "CONTRACT_TEST_ONLY",
         "basis": "local HTTP fixture ACL trusts caller-supplied account header; not real auth"},
        {"capability": "kb_production_connectors", "status": "WIRING_AVAILABLE_ENDPOINT_REQUIRED",
         "basis": "read-only bearer-token-file identity + server ACL wiring available; production endpoint must be explicitly configured; header fixture remains contract-only"},
        {"capability": "native_subagent_orchestration", "status": "HOST_RECEIPT_REQUIRED",
         "basis": "Python fanout is an explicit helper fixture, never claimed as Native subagents"},
        {"capability": "conditional_rlm", "status": "NATIVE_RECEIPT_PROVIDER_SUPPORTED_DEFAULT_HOLD",
         "basis": "rlm accepts a validated NativeRLMReceipt from real host-model recursive subagent sessions; default without receipt fails closed; deterministic helper unqualified"},
        {"capability": "background_research", "status": "LOCAL_RUNNER_AVAILABLE",
         "basis": "python bounded local runner executes real plan tasks; native_background=false"},
        {"capability": "evidence_challenge", "status": "RAW_DERIVED_AVAILABLE",
         "basis": "rejects prefilled conclusion/observed; derives from counterexample and executed stdout; material VERIFIED requires declared quote-bound semantic alignment, >=2 independent origins (mirror collapse) and non-vacuous executed challenge when required"},
        {"capability": "specialist_deep_positive", "status": "U1_DEPENDENT",
         "basis": "COMPLETE requires all U1 branches HIT; LIMITED is never positive PASS"},
        {"capability": "outcome_driven_jit_dag", "status": "AVAILABLE",
         "basis": "local executable O0-O8 state contract; native host executes retrieval/subagents and Main remains the single canonical writer"},
        {"capability": "portable_delivery_manifest", "status": "AVAILABLE",
         "basis": "manifest-build/manifest-verify with relative paths, SHA-256 and drift/omission checks"},
        {"capability": "knowledge_v1_single_source_store", "status": "AVAILABLE",
         "basis": "knowledge-v1 and knowledge production CLI consume canonical KnowledgeStore RAW/STRUCTURE/ACL/EvidenceSpan/invalidation/retrieval runtime with append-only persistent store journal"},
        {"capability": "canonical_knowledge_v1_runtime", "status": "AVAILABLE",
         "basis": (f"production CLI `knowledge` (query/inspect/validate-ledger/validate-aikd/evidence-span) "
                   f"and `knowledge-v1` consume canonical ckrs_runtime.knowledge_v1 "
                   f"(sha256 {kv_sha}; runtime_version {runtime_version}); "
                   f"append-only persistent store; STRUCTURAL_DECLARED_QUOTE_BOUND_NOT_SEMANTIC_TRUTH ceiling")},
        {"capability": "intent_ledger_evidence_consumer", "status": "AVAILABLE",
         "basis": "validate-ledger/evidence-span consume PA intent ledger JSON contract; raw-byte quote substring/span/sha verification fail-closed; semantic_pass stays false; semantic_review NOT_PERFORMED/INSUFFICIENT/OK with basis"},
        {"capability": "report_coverage_audit", "status": "AVAILABLE",
         "basis": "report-audit checks requested dimensions, locator counts, source inventory coverage and explicit file:line bounds"},
        {"capability": "aikd_runtime",
         "status": "AVAILABLE_CANDIDATE_PARTIAL_PREVIEW",
         "basis": "deterministic DOC-00/EEE boundary/five-route/12-slot/source-semantic-body denominators/capsule+prose runtime; replacement only when structural gates and signed external NRTV threshold are met; not formal qualification; never fabricates model scores"},
        {"capability": "aikd_nrtv_external_verdict",
         "status": "INTERFACE_AVAILABLE_EXTERNAL_SIGNATURE_REQUIRED",
         "basis": "caller-supplied verdict/signature binding only; unsigned NRTV is explicitly local unverified and cannot support replacement; cryptographic verification is NOT_PERFORMED_LOCAL_NO_TRUST_ROOT and no external signature is claimed"},
        {"capability": "evidence_semantic_challenge_gate",
         "status": "AVAILABLE_STRUCTURAL_QUOTE_BOUND",
         "basis": "material VERIFIED requires declared quote-bound semantic_alignment, >=2 independent origins (mirror/reuse collapse) and required challenge actually ran non-vacuous; structural ceiling only, not semantic truth"},
        {"capability": "strict_handoff_guard",
         "status": "AVAILABLE_FAIL_CLOSED",
         "basis": "aes-handoff wired through strict guard: pre-resolve symlink/reparse/hardlink rejection, exact ledger rows, duplicate JSON rejection, manifest membership/hash/extension allowlist, snapshot TOCTOU equality and optional strict binding fields"},
        {"capability": "tree_pin_verification",
         "status": "AVAILABLE_LOCAL_PIN_RECORDS",
         "basis": "tree-pin-verify checks local plugin tree sha256 against recorded full/prefix pins (1ba016ff, 6fbabda, dd09fa97, 0972acb, b5a4a6a) or caller full pin; local structural comparison only, not external attestation"},
    ]
    blocked = [c["capability"] for c in capabilities
               if c["status"] in ("BLOCKED", "BLOCKED_CONFIGURATION_MISSING",
                                  "HOLD", "NOT_CONFIGURED", "HOST_RECEIPT_REQUIRED")]
    return {
        "ok": True, "schema_version": SCHEMA_VERSION, "name": "ckrs",
        "version": manifest_version,
        "runtime_version": runtime_version,
        "manifest_version": manifest_version,
        "runtime_module_version": runtime_version,
        "runtime_module_sha256": kv_sha,
        "release_status": "RELEASED_CKRS_0_9_0_MAIN_LOCAL_TEST_ENV_ONLY",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "overall_status": "PARTIAL_BLOCKED_CAPABILITIES" if blocked else "COMPLETE",
        "dependency_metadata_source": deps_source,
        "capabilities": capabilities, "blocked_or_hold": blocked,
        "dependency_inventory": rows,
    }


def cmd_plugins(args: list[str], ctx: dict) -> dict:
    if args:
        raise CliError("BAD_ARGUMENTS", "plugins 不接受參數")
    info = ctx["registry"].describe()
    return {"ok": True, **info}


def cmd_brief(args: list[str], ctx: dict) -> dict:
    del ctx
    parser = JsonParser(prog="ckrs brief", add_help=False)
    parser.add_argument("--question", required=True)
    parser.add_argument("--scope-json")
    parser.add_argument("--scope-file", type=Path)
    parser.add_argument("--mode", "--research-mode", dest="mode",
                        choices=RESEARCH_MODES,
                        help="研究模式；未指定時預設 adaptive")
    parser.add_argument("--out", type=Path)
    ns = parser.parse_args(args)
    scope = None
    if ns.scope_json and ns.scope_file:
        raise CliError("BAD_ARGUMENTS", "scope-json 與 scope-file 只能擇一")
    if ns.scope_json:
        try:
            scope = json.loads(ns.scope_json)
        except Exception as exc:  # noqa: BLE001
            raise CliError("BAD_SCOPE", f"scope-json 無效：{exc}") from exc
    elif ns.scope_file:
        if not ns.scope_file.is_file():
            raise CliError("BAD_SCOPE", f"scope-file 不存在：{ns.scope_file}")
        try:
            scope = read_json(ns.scope_file)
        except Exception as exc:  # noqa: BLE001
            raise CliError("BAD_SCOPE", f"scope-file 無效：{exc}") from exc
    brief = parse_brief(ns.question, scope, research_mode=ns.mode)
    if ns.out:
        write_json_atomic(ns.out, brief)
        return {
            "ok": True,
            "kind": "BriefReceipt",
            "brief_ref": ns.out.name,
            "brief_sha256": sha256_bytes(ns.out.read_bytes()),
            "research_mode": brief["research_mode"],
            "status": brief["status"],
            "outcome_contract_kind": brief["outcome_contract"]["kind"],
        }
    return {"ok": True, "brief": brief, "out": None}


def _select_findings(question: str, lines: list[str]) -> tuple[list[dict], list[str]]:
    terms = split_query_terms(question)
    scored = []
    for idx, line in enumerate(lines, start=1):
        low = line.lower()
        matched = [t for t in terms if t in low]
        if not matched:
            continue
        score = sum(len(t) * (3 if re.fullmatch(r"[a-z0-9._:-]+", t) else 1)
                    for t in matched)
        best = max(matched, key=len)
        col = low.find(best) + 1
        scored.append((score, idx, col, line.strip(), matched))
    scored.sort(key=lambda x: (-x[0], x[1]))
    findings = []
    for score, idx, col, line, matched in scored[:5]:
        findings.append({
            "excerpt": line[:800],
            "locator": {
                "path": None, "line": idx, "column": col,
            },
            "match_score": score,
            "matched_terms_count": len(matched),
        })
    return findings, terms


def cmd_bootstrap_research(args: list[str], ctx: dict) -> dict:
    parser = JsonParser(prog="ckrs bootstrap-research", add_help=False)
    parser.add_argument("--question", required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--scope-id", required=True)
    parser.add_argument("--root-id", default="explicit-file")
    parser.add_argument("--out", type=Path, required=True)
    ns = parser.parse_args(args)

    data, resolved, truncated = read_file_checked(ns.source)
    text = data.decode("utf-8-sig", errors="replace")
    lines = text.splitlines()
    findings, terms = _select_findings(ns.question, lines)
    rel_name = Path(ns.source).name
    for finding in findings:
        finding["locator"]["path"] = rel_name
        finding["origin_key"] = f"knowledge:{ns.root_id}:{rel_name}"
    source_sha = sha256_bytes(data)
    outcome = "HIT" if findings else "NO_MATCH"
    scope = {
        "scope_id": ns.scope_id,
        "allowed_sources": [{
            "family": "knowledge", "root_id": ns.root_id,
            "path": rel_name,
        }],
    }
    brief = parse_brief(ns.question, scope, research_mode="standard")
    out = Path(ns.out)
    if out.exists() and (out.is_symlink()):
        raise CliError("OUTPUT_UNSAFE", f"拒絕 symlink 輸出目錄：{out}")
    out.mkdir(parents=True, exist_ok=True)
    raw_dir = out / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    query_raw = {
        "schema_version": SCHEMA_VERSION,
        "kind": "QueryLedgerEntry",
        "at": utc_now(),
        "question": ns.question,
        "scope_id": ns.scope_id,
        "root_id": ns.root_id,
        "query_terms": terms,
        "family": "knowledge",
        "attempted": True,
        "outcome": outcome,
        "result_count": len(findings),
        "locator": ({"path": rel_name, "line": findings[0]["locator"]["line"]}
                    if findings else None),
    }
    source_raw = {
        "schema_version": SCHEMA_VERSION,
        "kind": "SourceReadRaw",
        "at": utc_now(),
        "path": rel_name,
        "sha256": source_sha,
        "bytes": len(data),
        "line_count": len(lines),
        "truncated": truncated,
        "encoding": "utf-8-sig/replace",
        "source_as_data": True,
    }
    write_json_atomic(raw_dir / "query.json", query_raw)
    write_json_atomic(raw_dir / "source-read.json", source_raw)
    coverage = [
        {
            "family": "knowledge", "source_id": ns.root_id, "attempted": True,
            "outcome": outcome, "count": len(findings),
            "raw_ref": "raw/query.json",
            "locator": query_raw["locator"],
        },
        {
            "family": "memory", "source_id": "none", "attempted": False,
            "outcome": "NOT_CONFIGURED", "count": 0,
            "reason": "NO_AUTHORIZED_MEMORY_SOURCE",
        },
        {
            "family": "web", "source_id": "none", "attempted": False,
            "outcome": "SKIPPED", "count": 0,
            "reason": "U1_PUBLIC_WEB_NOT_CONFIGURED",
        },
    ]
    report = {
        "schema_version": SCHEMA_VERSION,
        "kind": "ResearchReport",
        "report_id": f"c01-{source_sha[:16]}",
        "created_at": utc_now(),
        "release_class": "C01_BOOTSTRAP_NOT_FULL",
        "status": "LIMITED",
        "question": ns.question,
        "brief": brief,
        "coverage": coverage,
        "findings": findings,
        "source": source_raw,
        "limitations": [
            "C01 bootstrap research only; full discovery/parser/evidence workflow is delivered in later slices",
            "Memory not configured and public Web is skipped under unset U1 configuration",
            "Source content was treated as data and never executed",
        ],
    }
    artifact = write_json_atomic(out / "report.json", report)
    return {
        "ok": True,
        "report": report,
        "artifacts": [
            str(raw_dir / "query.json"), str(raw_dir / "source-read.json"),
            str(artifact),
        ],
    }


def cmd_budget(args: list[str], ctx: dict) -> dict:
    del ctx
    parser = JsonParser(prog="ckrs budget", add_help=False)
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--limits-json")
    parser.add_argument("--readback", action="store_true")
    parser.add_argument("--charge")
    parser.add_argument("--amount", type=float, default=1.0)
    parser.add_argument("--reason", default="")
    parser.add_argument("--approve-extension")
    parser.add_argument("--approved-by", default="")
    parser.add_argument("--scope-ref", default="")
    parser.add_argument("--ttl", default="")
    parser.add_argument("--approval-provenance", default="")
    parser.add_argument("--approval-ref", default="")
    parser.add_argument("--approval-file", type=Path)
    ns = parser.parse_args(args)
    ledger = BudgetLedger(ns.file)
    if ns.limits_json is not None:
        try:
            limits = json.loads(ns.limits_json)
        except Exception as exc:  # noqa: BLE001
            raise CliError("BUDGET_INVALID", f"limits-json 無效：{exc}") from exc
        ledger.configure(limits)
    else:
        ledger.ensure()
    if ns.approve_extension:
        ledger.approve_extension(ns.approve_extension, ns.approved_by,
                                 ns.scope_ref, ns.ttl,
                                 approval_provenance=ns.approval_provenance,
                                 approval_ref=ns.approval_ref,
                                 approval_file=ns.approval_file)
    if ns.charge:
        ledger.charge(ns.charge, ns.amount, ns.reason,
                      scope_ref=ns.scope_ref)
    return {"ok": True, "ledger": ledger.readback()}


def register(api, context: dict) -> None:
    api.command("version", cmd_version, "版本與已安裝入口讀回", aliases=("--version",))
    api.command("capabilities", cmd_capabilities, "已矩陣化能力與 BLOCKED/HOLD 狀態讀回")
    api.command("plugins", cmd_plugins, "列出已註冊能力與 extension 載入狀態")
    api.command("brief", cmd_brief, "將自然語言問題轉為 Research Brief")
    api.command("bootstrap-research", cmd_bootstrap_research,
                "C01 小型授權來源研究（非完整產品）")
    api.command("budget", cmd_budget, "六類 budget ledger 讀回與累計限制")
    from . import aikd, artifacts, audit, jit, knowledge_cli
    aikd.register(api)
    jit.register(api)
    artifacts.register(api)
    audit.register(api)
    knowledge_cli.register(api)
