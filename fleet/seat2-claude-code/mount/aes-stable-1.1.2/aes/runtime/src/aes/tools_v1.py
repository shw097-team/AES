"""AES v1.0.0 — single tool/technology/selection registry + anti-degradation.

Implements AMBP r14 REQ-AES-120 (tool registry / anti-degradation) with a pure
standard-library, deterministic validator and coverage receipt projector.

Canonical v1 input is ``AES/AMBP/TOOLCHAIN-REGISTRY.json`` once the Main
writer copies the r14 bundle there.  While that copy has not happened yet the
read-only r14 research deliverable is used as the input fallback.

Honesty boundary: the r14 registry carries ``PENDING_*`` inventory placeholders
for probes/qualification/license/consumer receipts.  Pending placeholders are
NEVER counted as verified receipts.  Live mandatory-tool qualification is
reported separately when ``core/toolchains/r14-toolchain.json`` is supplied;
only audited ACTIVE realizations with matching observed pin, returncode 0 and
consumer receipts count toward the 8/8 mandatory toolchain.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path

SCHEMA_VERSION = 1
REGISTRY_KIND = "AES_V1_TOOLCHAIN_REGISTRY"
COVERAGE_KIND = "AES_V1_TOOL_COVERAGE_RECEIPT"

DISPOSITIONS = (
    "ACTIVE_REQUIRED",
    "JIT_ON_DEMAND",
    "CANDIDATE_EVAL",
    "REJECTED",
    "NOT_APPLICABLE",
    "SUPPORT_ONLY",
)

# REQ-AES-120 mandatory minimum toolchain: 8 required tools.  ``node`` is the
# requirement name; the canonical registry id is ``nodejs``.
MANDATORY_TOOL_IDS = (
    "openspec",
    "mise",
    "rea",
    "zizmor",
    "node",
    "python",
    "pytest",
    "git",
)
MANDATORY_REGISTRY_ID = {"node": "nodejs"}
MANDATORY_VERSION_PINS = {
    "openspec": "2.4.1",
    "mise": "2026.12.14",
    "rea": "7.2.0",
    "zizmor": "1.33.1",
    "node": "24.24.0",
    "python": "3.11.9",
    "pytest": "9.1.1",
    "git": "2.53.0",
}

# r12 TOOLCHAIN-COVERAGE.tsv rejected external frameworks.  These may not be
# silently revived in v1.
R12_REJECTED_FRAMEWORKS = {
    "temporal": "Temporal",
    "langgraph": "LangGraph",
    "llama-index": "LlamaIndex",
    "graphrag": "GraphRAG",
    "raptor": "RAPTOR",
    "crag": "CRAG",
    "haystack": "Haystack",
    "langchain": "LangChain",
    "dify": "Dify",
    "openclaw": "OpenClaw",
    "dspy": "DSPy",
    "phoenix-otel": "Phoenix/OTel",
}

# Named items in the combined r10/r12 tool coverage tables -> canonical v1 ids.
R12_NAMED_UNION = {
    "OpenSpec": ("openspec",),
    "mise": ("mise",),
    "REA": ("rea",),
    "zizmor": ("zizmor",),
    "Node": ("nodejs",),
    "Python": ("python",),
    "pytest": ("pytest",),
    "Git": ("git",),
    "Native Codex": ("codex-native",),
    "CKRS": ("aes-ckrs",),
    "QMD": ("qmd",),
    "rg": ("ripgrep",),
    "Docling": ("docling",),
    "Playwright": ("playwright",),
    "MCP": ("mcp",),
    "Dev Container": ("devcontainers",),
    "Spec Kit": ("spec-kit",),
    "Superpowers": ("superpowers",),
    "Matt Pocock": ("matt-pocock-skills",),
    "Promptfoo": ("promptfoo",),
    "Inspect AI": ("inspect-ai",),
    "Ragas": ("ragas",),
    "TruLens": ("trulens",),
    "DeepEval": ("deepeval",),
    "Temporal": ("temporal",),
    "LangGraph": ("langgraph",),
    "CEE": ("cee",),
    "Scope authority validator": ("scope-authority-validator",),
    "Trusted full-scope evidence": ("trusted-full-scope-evidence",),
}

ANTI_PATTERN_IDS = (
    "X-Runtime4",
    "X-ScopeShrink",
    "X-ReplaceRaw",
    "X-CallerAuth",
    "X-SilentTool",
    "X-Unbounded",
    "X-GovernanceBloat",
    "X-Overclaim",
)

REQUIRED_TOOL_FIELDS = (
    "id",
    "name",
    "category",
    "disposition",
    "purpose",
    "consumer",
    "required_by",
    "anti_degradation_rule",
    "authorization",
    "rollback",
    "version_pin",
    "sha256",
    "probe",
    "probe_receipt",
    "consumer_receipt",
    "trigger",
    "expiry",
)

PENDING_MARKERS = ("PENDING", "NOT_RUN", "TODO", "TBD")
NOT_APPLICABLE = "NOT_APPLICABLE"
RECEIPT_FIELDS = ("probe", "probe_receipt", "consumer_receipt")
RECEIPT_KINDS = (
    "AES_TOOL_PROBE_RECEIPT",
    "AES_TOOL_CONSUMPTION_RECEIPT",
    "AES_TOOL_CONSUMER_RECEIPT",
)

R14_RESEARCH_REL = (
    "research/aes-v1.0.0-ambp-r14-review-2026-12-23/deliverable/AMBP"
)

_REQ_RE = re.compile(r"^REQ-AES-\d{3}$")
_ADR_RE = re.compile(r"ADR-\d{2}")
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


def canonical_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def canonical_digest(obj) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def is_sha256_hex(value) -> bool:
    return isinstance(value, str) and bool(_HEX64_RE.match(value))


def _norm_token(value: str) -> str:
    return re.sub(r"\s+", " ", str(value).strip()).casefold()


def repo_root_default() -> Path:
    # AES/src/aes/tools_v1.py -> repo root
    return Path(__file__).resolve().parents[3]


def resolve_registry_path(repo_root: str | Path | None = None) -> Path:
    root = Path(repo_root) if repo_root is not None else repo_root_default()
    candidates = (
        root / "AES" / "AMBP" / "TOOLCHAIN-REGISTRY.json",
        root / "AMBP" / "r19" / "TOOLCHAIN-REGISTRY.json",
        root / "AMBP" / "TOOLCHAIN-REGISTRY.json",
        root / "runtime" / "AMBP" / "r19" / "TOOLCHAIN-REGISTRY.json",
        root / R14_RESEARCH_REL / "TOOLCHAIN-REGISTRY.json",
    )
    for cand in candidates:
        if cand.is_file():
            return cand
    raise FileNotFoundError("TOOLCHAIN-REGISTRY.json not found in canonical or r14 fallback")


def resolve_sources_path(repo_root: str | Path | None = None) -> Path:
    root = Path(repo_root) if repo_root is not None else repo_root_default()
    candidates = (
        root / "AES" / "AMBP" / "sources.json",
        root / "AMBP" / "r19" / "sources.json",
        root / "AMBP" / "sources.json",
        root / "runtime" / "AMBP" / "r19" / "sources.json",
        root / R14_RESEARCH_REL / "sources.json",
    )
    for cand in candidates:
        if cand.is_file():
            return cand
    raise FileNotFoundError("sources.json not found in canonical or r14 fallback")


def load_json(path: str | Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_registry(path: str | Path | None = None,
                  repo_root: str | Path | None = None) -> dict:
    target = Path(path) if path is not None else resolve_registry_path(repo_root)
    return load_json(target)


def load_required_req_ids(repo_root: str | Path | None = None,
                          sources_path: str | Path | None = None) -> list[str]:
    target = Path(sources_path) if sources_path is not None else resolve_sources_path(repo_root)
    data = load_json(target)
    return [str(r["id"]) for r in data.get("requirements", []) if isinstance(r, dict) and r.get("id")]


def is_pending_placeholder(value) -> bool:
    if isinstance(value, str):
        upper = value.upper()
        return any(marker in upper for marker in PENDING_MARKERS)
    return False


def is_verified_receipt(value) -> bool:
    """Only a structured, executed, exit-0, non-pending receipt is verified.

    A bare string such as ``VERIFIED`` or any ``PENDING_*`` placeholder is
    never a verified receipt.  No faked receipts are accepted.
    """
    if not isinstance(value, dict):
        return False
    if value.get("executed") is not True or value.get("exit") != 0:
        return False
    if value.get("kind") not in RECEIPT_KINDS:
        return False
    ref = value.get("receipt_ref")
    if not isinstance(ref, str) or not ref.strip() or is_pending_placeholder(ref):
        return False
    return not is_pending_placeholder(canonical_json(value))


def _split_required_by(value) -> list[str]:
    if not isinstance(value, str):
        return []
    return [tok.strip() for tok in value.split(",") if tok.strip()]


def _adr_refs(value) -> set[str]:
    if not isinstance(value, str):
        return set()
    return set(_ADR_RE.findall(value))


def expected_adr_ids() -> list[str]:
    return [f"ADR-{i:02d}" for i in range(1, 31)]


def validate_registry(registry: dict, *, required_req_ids=None,
                      repo_root: str | Path | None = None) -> list[str]:
    """Validate the single v1 tool registry. Returns sorted unique error codes."""
    errors: set[str] = set()
    if not isinstance(registry, dict):
        return ["REGISTRY_NOT_OBJECT"]
    if registry.get("schema_version") != SCHEMA_VERSION:
        errors.add("REGISTRY_SCHEMA_INVALID")
    if registry.get("kind") != REGISTRY_KIND:
        errors.add("REGISTRY_KIND_INVALID")
    tools = registry.get("tools")
    if not isinstance(tools, list) or not tools:
        return sorted(errors | {"REGISTRY_TOOLS_MISSING"})
    if registry.get("tool_count") != len(tools):
        errors.add("REGISTRY_TOOL_COUNT_MISMATCH")
    if registry.get("mandatory_toolchain_count") != len(MANDATORY_TOOL_IDS):
        errors.add("REGISTRY_MANDATORY_COUNT_INVALID")

    req_universe = set(required_req_ids) if required_req_ids is not None else None

    # 30 ADR binding definitions.
    adr_defs = registry.get("anti_degradation_rules")
    expected_adrs = expected_adr_ids()
    defined_adrs: list[str] = []
    if not isinstance(adr_defs, list) or len(adr_defs) != 30:
        errors.add("ADR_DEFINITIONS_COUNT_INVALID")
    if isinstance(adr_defs, list):
        for entry in adr_defs:
            if not isinstance(entry, dict) or not isinstance(entry.get("id"), str):
                errors.add("ADR_DEFINITION_INVALID")
                continue
            defined_adrs.append(entry["id"])
        if len(set(defined_adrs)) != len(defined_adrs):
            errors.add("ADR_DEFINITION_DUPLICATE")
        if sorted(set(defined_adrs)) != expected_adrs:
            errors.add("ADR_DEFINITIONS_INVALID")

    by_id: dict[str, dict] = {}
    name_tokens: dict[str, str] = {}
    alias_tokens: dict[str, set[str]] = {}
    token_dispositions: dict[str, set[str]] = {}
    adr_referenced: set[str] = set()
    mandatory_category_ids: list[str] = []

    for tool in tools:
        if not isinstance(tool, dict):
            errors.add("TOOL_NOT_OBJECT")
            continue
        tid = tool.get("id")
        if not isinstance(tid, str) or not tid.strip():
            errors.add("TOOL_ID_MISSING")
            continue
        tid = tid.strip()
        if tid in by_id:
            errors.add(f"TOOL_ID_DUPLICATE:{tid}")
        by_id[tid] = tool

        for field in REQUIRED_TOOL_FIELDS:
            val = tool.get(field)
            if not isinstance(val, str) or not val.strip():
                errors.add(f"TOOL_FIELD_MISSING:{tid}:{field}")
        if not isinstance(tool.get("source_refs"), list) or not tool.get("source_refs"):
            errors.add(f"TOOL_FIELD_MISSING:{tid}:source_refs")
        elif any(not isinstance(x, str) or not x.strip() for x in tool["source_refs"]):
            errors.add(f"TOOL_SOURCE_REF_INVALID:{tid}")
        if not isinstance(tool.get("license"), str) or not tool["license"].strip():
            errors.add(f"TOOL_FIELD_MISSING:{tid}:license")

        disp = tool.get("disposition")
        if disp not in DISPOSITIONS:
            errors.add(f"TOOL_DISPOSITION_INVALID:{tid}:{disp}")

        if tool.get("category") == "mandatory_toolchain":
            mandatory_category_ids.append(tid)

        name = tool.get("name")
        if not isinstance(name, str) or not name.strip():
            errors.add(f"TOOL_NAME_MISSING:{tid}")
        else:
            ntok = _norm_token(name)
            if ntok in name_tokens:
                errors.add(f"TOOL_NAME_DUPLICATE:{ntok}")
            name_tokens[ntok] = tid

        aliases = tool.get("aliases", [])
        if not isinstance(aliases, list):
            errors.add(f"ALIAS_INVALID:{tid}")
            aliases = []
        own_tokens = {_norm_token(tid)}
        if isinstance(name, str) and name.strip():
            own_tokens.add(_norm_token(name))
        for alias in aliases:
            if not isinstance(alias, str) or not alias.strip():
                errors.add(f"ALIAS_INVALID:{tid}")
                continue
            tok = _norm_token(alias)
            if tok in own_tokens:
                errors.add(f"ALIAS_DUPLICATE_WITHIN_TOOL:{tid}:{tok}")
            own_tokens.add(tok)
            alias_tokens.setdefault(tok, set()).add(tid)
        for tok in own_tokens:
            token_dispositions.setdefault(tok, set()).add(str(disp))

        # required_by references are explicit, unique, known REQ ids.
        raw_req = tool.get("required_by")
        tokens = _split_required_by(raw_req) if isinstance(raw_req, str) else []
        if not tokens:
            errors.add(f"REQUIRED_BY_EMPTY:{tid}")
        seen_req: set[str] = set()
        for tok in tokens:
            if not _REQ_RE.match(tok):
                errors.add(f"REQUIRED_BY_REF_INVALID:{tid}:{tok}")
                continue
            if tok in seen_req:
                errors.add(f"REQUIRED_BY_DUPLICATE:{tid}:{tok}")
            seen_req.add(tok)
            if req_universe is not None and tok not in req_universe:
                errors.add(f"REQUIRED_BY_UNKNOWN:{tid}:{tok}")

        # ADR binding present and valid for every tool.
        refs = _adr_refs(tool.get("anti_degradation_rule"))
        if not refs:
            errors.add(f"ADR_BINDING_MISSING:{tid}")
        for ref in sorted(refs):
            if ref not in expected_adrs:
                errors.add(f"ADR_REF_UNKNOWN:{tid}:{ref}")
            else:
                adr_referenced.add(ref)

        # Pre-install forbidden for anything that is not ACTIVE_REQUIRED.
        install_state = tool.get("install_state")
        if (tool.get("preinstalled") is True
                or (isinstance(install_state, str)
                    and install_state.strip().upper() in {"INSTALLED", "PREINSTALLED"})):
            if disp != "ACTIVE_REQUIRED":
                errors.add(f"PREINSTALLED_WITHOUT_GATE:{tid}")

        # Pending receipts must never be claimed verified.
        if tool.get("receipt_verified") is True or tool.get("verified") is True:
            pending_hit = any(
                is_pending_placeholder(tool.get(f))
                for f in ("probe", "probe_receipt", "consumer_receipt", "sha256")
            )
            if pending_hit:
                errors.add(f"RECEIPT_PENDING_CLAIMED_VERIFIED:{tid}")

    # Duplicate tool names across distinct ids.
    # (name_tokens already only records the last id; detect duplicates directly.)
    seen_names: dict[str, str] = {}
    for tool in tools:
        if not isinstance(tool, dict):
            continue
        name = tool.get("name")
        tid = tool.get("id")
        if isinstance(name, str) and name.strip() and isinstance(tid, str):
            ntok = _norm_token(name)
            if ntok in seen_names and seen_names[ntok] != tid:
                errors.add(f"TOOL_NAME_DUPLICATE:{ntok}")
            seen_names[ntok] = tid

    # Alias collisions across tools (including aliases that collide with an id
    # or canonical name of a different tool) and disposition conflicts.
    owners: dict[str, set[str]] = {}
    for tool in tools:
        if not isinstance(tool, dict):
            continue
        tid = tool.get("id")
        if not isinstance(tid, str) or not tid.strip():
            continue
        toks = {_norm_token(tid)}
        if isinstance(tool.get("name"), str) and tool["name"].strip():
            toks.add(_norm_token(tool["name"]))
        for alias in tool.get("aliases", []) if isinstance(tool.get("aliases"), list) else []:
            if isinstance(alias, str) and alias.strip():
                toks.add(_norm_token(alias))
        for tok in toks:
            owners.setdefault(tok, set()).add(tid)
    for tok, ids in owners.items():
        if len(ids) > 1:
            errors.add(f"ALIAS_COLLISION:{tok}")
            disps = {str(by_id[i].get("disposition")) for i in ids if i in by_id}
            if len(disps) > 1:
                errors.add(f"ALIAS_DISPOSITION_CONFLICT:{tok}")

    # 8 mandatory tools must exist, stay ACTIVE_REQUIRED, keep pins/trigger.
    for req_id in MANDATORY_TOOL_IDS:
        actual_id = MANDATORY_REGISTRY_ID.get(req_id, req_id)
        tool = by_id.get(actual_id)
        if tool is None:
            errors.add(f"MANDATORY_TOOL_MISSING:{req_id}")
            continue
        if tool.get("disposition") != "ACTIVE_REQUIRED":
            errors.add(f"MANDATORY_TOOL_DOWNGRADED:{req_id}:{tool.get('disposition')}")
        pin_blob = f"{tool.get('version_pin', '')} {tool.get('name', '')}"
        if MANDATORY_VERSION_PINS[req_id] not in pin_blob:
            errors.add(f"MANDATORY_VERSION_PIN_MISMATCH:{req_id}")
        if tool.get("trigger") != "MANDATORY_SCOPE":
            errors.add(f"MANDATORY_TRIGGER_INVALID:{req_id}")
        if tool.get("category") != "mandatory_toolchain":
            errors.add(f"MANDATORY_CATEGORY_INVALID:{req_id}")
    if len(set(mandatory_category_ids)) != len(MANDATORY_TOOL_IDS):
        errors.add("MANDATORY_CATEGORY_COUNT_INVALID")

    # Every ADR definition must be bound by at least one tool.
    for adr in expected_adrs:
        if adr not in adr_referenced:
            errors.add(f"ADR_UNBOUND:{adr}")

    # r12 rejected external frameworks stay rejected.
    for rid in sorted(R12_REJECTED_FRAMEWORKS):
        tool = by_id.get(rid)
        if tool is None:
            errors.add(f"R12_REJECTED_MISSING:{rid}")
        elif tool.get("disposition") != "REJECTED":
            errors.add(f"R12_REJECTED_REVIVED:{rid}:{tool.get('disposition')}")

    # Anti-patterns are fail-closed negative entries.
    for aid in ANTI_PATTERN_IDS:
        tool = by_id.get(aid)
        if tool is None:
            errors.add(f"ANTI_PATTERN_MISSING:{aid}")
        elif tool.get("disposition") != "REJECTED":
            errors.add(f"ANTI_PATTERN_NOT_REJECTED:{aid}")

    return sorted(errors)


def pending_field_counts(registry: dict) -> dict[str, int]:
    counts: dict[str, int] = {}
    for tool in registry.get("tools", []):
        if not isinstance(tool, dict):
            continue
        for key, value in tool.items():
            if is_pending_placeholder(value):
                counts[key] = counts.get(key, 0) + 1
    return dict(sorted(counts.items()))


def qualified_realizations(toolchain: dict | None, *,
                           base_dir: str | Path | None = None) -> dict[str, dict]:
    """Return audited mandatory realizations from an r14 toolchain receipt.

    Inventory placeholders in AMBP/TOOLCHAIN-REGISTRY.json are intentionally
    never treated as receipts.  This helper accepts only live realization rows
    for the eight mandatory tools whose state/pin/probe/returncode/consumer
    receipts are all internally consistent.
    """
    if not isinstance(toolchain, dict) \
            or toolchain.get("kind") != "AES_TOOLCHAIN_REALIZATION" \
            or toolchain.get("errors"):
        return {}
    realizations = toolchain.get("realizations")
    if not isinstance(realizations, dict):
        return {}
    root = Path(base_dir) if base_dir is not None else None
    out: dict[str, dict] = {}
    for req_id in MANDATORY_TOOL_IDS:
        actual_id = MANDATORY_REGISTRY_ID.get(req_id, req_id)
        row = realizations.get(actual_id)
        if not isinstance(row, dict):
            row = realizations.get(req_id)
        if not isinstance(row, dict):
            continue
        allowed_ids = {req_id, actual_id}
        if row.get("tool_id") not in allowed_ids or row.get("state") != "ACTIVE":
            continue
        if row.get("returncode") != 0:
            continue
        pin = str(row.get("pin") or "")
        if not pin or pin != str(row.get("observed_version") or ""):
            continue
        if pin != str(MANDATORY_VERSION_PINS.get(req_id) or ""):
            continue
        if not row.get("probe_ref") or not row.get("consumption_ref"):
            continue
        receipts = row.get("consumer_receipts")
        if not isinstance(receipts, list) or not receipts:
            continue
        if not all(
            isinstance(r, dict)
            and r.get("tool_id") in allowed_ids
            and str(r.get("pin") or "") == pin
            and r.get("receipt_ref")
            for r in receipts
        ):
            continue
        if root is not None:
            probe_p = root / str(row.get("probe_ref"))
            cons_p = root / str(row.get("consumption_ref"))
            if not probe_p.is_file() or not cons_p.is_file():
                continue
            try:
                probe = json.loads(probe_p.read_text(encoding="utf-8-sig"))
                cons = json.loads(cons_p.read_text(encoding="utf-8-sig"))
            except Exception:  # noqa: BLE001
                continue
            qual = probe.get("qualification") if isinstance(probe, dict) else None
            if not isinstance(qual, dict) or qual.get("ok") is not True \
                    or qual.get("returncode") != 0 \
                    or probe.get("tool_id") != row.get("tool_id") \
                    or str(probe.get("observed_version") or "") != pin \
                    or str(qual.get("output_sha256") or "") != str(row.get("output_sha256") or ""):
                continue
            if not isinstance(cons, dict) \
                    or cons.get("kind") != "AES_TOOL_CONSUMPTION_RECEIPT" \
                    or cons.get("tool_id") != row.get("tool_id") \
                    or str(cons.get("pin") or "") != pin \
                    or cons.get("exit") != 0 \
                    or str(cons.get("input_digest") or "") != str(row.get("output_sha256") or "") \
                    or cons.get("task_id") not in (row.get("consumed_by") or []):
                continue
        out[req_id] = row
    return out


def _mandatory_coverage(by_id: dict[str, dict],
                        qualified: dict[str, dict]) -> list[dict]:
    rows: list[dict] = []
    for req_id in MANDATORY_TOOL_IDS:
        actual_id = MANDATORY_REGISTRY_ID.get(req_id, req_id)
        tool = by_id.get(actual_id, {})
        probe_ok = is_verified_receipt(tool.get("probe_receipt"))
        consumer_ok = is_verified_receipt(tool.get("consumer_receipt"))
        sha_ok = is_sha256_hex(tool.get("sha256"))
        live = qualified.get(req_id)
        live_ok = isinstance(live, dict)
        rows.append({
            "required_id": req_id,
            "registry_id": actual_id,
            "name": tool.get("name"),
            "disposition": tool.get("disposition"),
            "version_pin": tool.get("version_pin"),
            "probe_receipt_status": "VERIFIED" if probe_ok
            else ("PENDING" if is_pending_placeholder(tool.get("probe_receipt"))
                  else str(tool.get("probe_receipt"))),
            "consumer_receipt_status": "VERIFIED" if consumer_ok
            else ("PENDING" if is_pending_placeholder(tool.get("consumer_receipt"))
                  else str(tool.get("consumer_receipt"))),
            "sha256_status": "VERIFIED" if sha_ok
            else ("PENDING" if is_pending_placeholder(tool.get("sha256"))
                  else str(tool.get("sha256"))),
            "registry_inventory_qualified_consumed": bool(probe_ok and consumer_ok and sha_ok),
            "qualified_consumed": bool(probe_ok and consumer_ok and sha_ok) or live_ok,
            "qualification_source": (
                "R14_LIVE_TOOLCHAIN_RECEIPT" if live_ok
                else ("REGISTRY_RECEIPTS" if (probe_ok and consumer_ok and sha_ok)
                      else "NONE")
            ),
            "live_probe_ref": live.get("probe_ref") if live_ok else None,
            "live_consumption_ref": live.get("consumption_ref") if live_ok else None,
            "replacement_cr": None,
        })
    return rows


def build_coverage_receipt(registry: dict, *, required_req_ids=None,
                           as_of: str | None = None,
                           registry_source: str | None = None,
                           qualified_toolchain: dict | None = None,
                           toolchain_base_dir: str | Path | None = None) -> dict:
    """Project a deterministic tool-coverage receipt.

    Pending placeholders are never counted as verified receipts.
    """
    tools = [t for t in registry.get("tools", []) if isinstance(t, dict)]
    by_id = {t.get("id"): t for t in tools if isinstance(t.get("id"), str)}
    disp_counts = {d: 0 for d in DISPOSITIONS}
    for tool in tools:
        d = tool.get("disposition")
        if d in disp_counts:
            disp_counts[d] += 1

    pending_counts = pending_field_counts(registry)
    pending_total = sum(pending_counts.values())

    verified_probe = sum(1 for t in tools if is_verified_receipt(t.get("probe_receipt")))
    verified_consumer = sum(1 for t in tools if is_verified_receipt(t.get("consumer_receipt")))
    verified_sha = sum(1 for t in tools if is_sha256_hex(t.get("sha256")))

    qualified = qualified_realizations(
        qualified_toolchain, base_dir=toolchain_base_dir)
    mandatory_rows = _mandatory_coverage(by_id, qualified)
    mandatory_ok = sum(1 for r in mandatory_rows if r["qualified_consumed"])

    # alias collision metric (recomputed independently from validator).
    owners: dict[str, set[str]] = {}
    alias_total = 0
    for tool in tools:
        tid = tool.get("id")
        if not isinstance(tid, str):
            continue
        toks = {_norm_token(tid)}
        if isinstance(tool.get("name"), str) and tool["name"].strip():
            toks.add(_norm_token(tool["name"]))
        aliases = tool.get("aliases", []) if isinstance(tool.get("aliases"), list) else []
        for alias in aliases:
            if isinstance(alias, str) and alias.strip():
                alias_total += 1
                toks.add(_norm_token(alias))
        for tok in toks:
            owners.setdefault(tok, set()).add(tid)
    collisions = sorted(tok for tok, ids in owners.items() if len(ids) > 1)

    missing_adr = [t.get("id") for t in tools if not _adr_refs(t.get("anti_degradation_rule"))]
    r12_union_missing = [
        label for label, ids in R12_NAMED_UNION.items()
        if not any(i in by_id for i in ids)
    ]
    r12_rejected_ok = all(
        by_id.get(rid, {}).get("disposition") == "REJECTED"
        for rid in R12_REJECTED_FRAMEWORKS
    )
    anti_patterns_ok = sum(
        1 for aid in ANTI_PATTERN_IDS
        if by_id.get(aid, {}).get("disposition") == "REJECTED"
    )
    not_covered = registry.get("not_covered", [])

    adr_defs = registry.get("anti_degradation_rules", [])
    adr_ids = sorted({
        d.get("id") for d in adr_defs
        if isinstance(d, dict) and isinstance(d.get("id"), str)
    }) if isinstance(adr_defs, list) else []

    receipt = {
        "schema_version": SCHEMA_VERSION,
        "kind": COVERAGE_KIND,
        "registry_kind": registry.get("kind"),
        "registry_digest": canonical_digest(registry),
        "tool_count": len(tools),
        "declared_tool_count": registry.get("tool_count"),
        "disposition_counts": disp_counts,
        "mandatory_required_count": len(MANDATORY_TOOL_IDS),
        "mandatory_toolchain_count": registry.get("mandatory_toolchain_count"),
        "mandatory_tools": mandatory_rows,
        "mandatory_qualified_consumed": mandatory_ok,
        "mandatory_qualified_consumed_display": f"{mandatory_ok}/{len(MANDATORY_TOOL_IDS)}",
        "mandatory_replacement_cr": [],
        "mandatory_status_note": (
            "QUALIFIED_ACTIVE_CONSUMED: live r14 toolchain receipts (8/8)"
            if mandatory_ok == len(MANDATORY_TOOL_IDS)
            else "AWAITING_LIVE_TOOLCHAIN_RECEIPTS: registry inventory placeholders are not receipts"
        ),
        "pending_receipt_placeholders": pending_total,
        "pending_placeholder_by_field": pending_counts,
        "verified_receipt_fields": {
            "probe_receipt": verified_probe,
            "consumer_receipt": verified_consumer,
            "sha256": verified_sha,
            "total": verified_probe + verified_consumer,
        },
        "verified_claim": False if (verified_probe + verified_consumer) == 0
        else (verified_probe + verified_consumer) == len(tools),
        "adr_definitions_count": len(adr_ids),
        "adr_ids": adr_ids,
        "adr_bound_tool_count": len(tools) - len(missing_adr),
        "tools_missing_adr": len(missing_adr),
        "anti_degradation_rule_count": len(adr_defs) if isinstance(adr_defs, list) else 0,
        "alias_count": alias_total,
        "alias_collisions": len(collisions),
        "alias_collision_tokens": collisions,
        "rejected_count": disp_counts["REJECTED"],
        "r12_rejected_preserved": bool(r12_rejected_ok),
        "r12_rejected_checked": len(R12_REJECTED_FRAMEWORKS),
        "anti_patterns_rejected": anti_patterns_ok,
        "anti_patterns_expected": len(ANTI_PATTERN_IDS),
        "r12_named_union_total": len(R12_NAMED_UNION),
        "r12_named_union_covered": len(R12_NAMED_UNION) - len(r12_union_missing),
        "r12_named_union_missing": r12_union_missing,
        "not_covered_count": len(not_covered) if isinstance(not_covered, list) else 0,
        "required_by_refs_checked": required_req_ids is not None,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "receipt_honesty": (
            "AMBP registry PENDING placeholders are inventory-only and NOT verified receipts; "
            "live mandatory qualification is sourced separately from the audited r14 "
            "toolchain realization receipts"
        ),
    }
    if qualified_toolchain is not None:
        receipt["qualified_toolchain"] = {
            "kind": (qualified_toolchain.get("kind")
                     if isinstance(qualified_toolchain, dict) else None),
            "digest": canonical_digest(qualified_toolchain),
            "required": len(MANDATORY_TOOL_IDS),
            "qualified_consumed": len(qualified),
            "qualified_ids": sorted(qualified),
        }
    if as_of is not None:
        receipt["as_of"] = as_of
    if registry_source is not None:
        receipt["registry_source"] = registry_source
    return receipt


def _first_candidate_id(registry: dict) -> str | None:
    for tool in registry.get("tools", []):
        if isinstance(tool, dict) and tool.get("disposition") == "CANDIDATE_EVAL":
            return tool.get("id")
    return None


def _run_case(name: str, mutation: str, expected_prefix: str,
              errors: list[str], invariant: bool = False) -> dict:
    if invariant:
        matched = not errors
    else:
        matched = any(e == expected_prefix or e.startswith(expected_prefix)
                      for e in errors)
    return {
        "case": name,
        "mutation": mutation,
        "expected_error_prefix": expected_prefix,
        "errors": sorted(set(errors))[:12],
        "passed": bool(matched),
    }


def run_anti_degradation_negatives(registry: dict, *, required_req_ids=None) -> dict:
    """Apply deterministic in-memory mutations and assert fail-closed detection."""
    cases: list[dict] = []

    base = copy.deepcopy(registry)
    tools = base["tools"]

    # 1. mandatory tool downgraded to optional/deferred disposition
    m = copy.deepcopy(registry)
    for t in m["tools"]:
        if t.get("id") == "openspec":
            t["disposition"] = "JIT_ON_DEMAND"
    cases.append(_run_case(
        "mandatory_downgrade", "openspec disposition -> JIT_ON_DEMAND",
        "MANDATORY_TOOL_DOWNGRADED:openspec",
        validate_registry(m, required_req_ids=required_req_ids)))

    # 2. mandatory tool removed
    m = copy.deepcopy(registry)
    m["tools"] = [t for t in m["tools"] if t.get("id") != "git"]
    m["tool_count"] = len(m["tools"])
    cases.append(_run_case(
        "mandatory_missing", "remove git from tools",
        "MANDATORY_TOOL_MISSING:git",
        validate_registry(m, required_req_ids=required_req_ids)))

    # 3. duplicate tool id
    m = copy.deepcopy(registry)
    m["tools"][1]["id"] = m["tools"][0]["id"]
    cases.append(_run_case(
        "duplicate_id", "tools[1].id := tools[0].id",
        "TOOL_ID_DUPLICATE",
        validate_registry(m, required_req_ids=required_req_ids)))

    # 4. duplicate tool name
    m = copy.deepcopy(registry)
    m["tools"][1]["name"] = m["tools"][0]["name"]
    cases.append(_run_case(
        "duplicate_name", "tools[1].name := tools[0].name",
        "TOOL_NAME_DUPLICATE",
        validate_registry(m, required_req_ids=required_req_ids)))

    # 5. invalid disposition value
    m = copy.deepcopy(registry)
    m["tools"][0]["disposition"] = "OPTIONAL"
    cases.append(_run_case(
        "invalid_disposition", "tools[0].disposition -> OPTIONAL",
        "TOOL_DISPOSITION_INVALID",
        validate_registry(m, required_req_ids=required_req_ids)))

    # 6. alias collision / silent rename onto another tool id
    m = copy.deepcopy(registry)
    m["tools"][1].setdefault("aliases", [])
    m["tools"][1]["aliases"] = list(m["tools"][1].get("aliases") or []) + [m["tools"][0]["id"]]
    cases.append(_run_case(
        "alias_collision", "tools[1] aliases += tools[0].id",
        "ALIAS_COLLISION",
        validate_registry(m, required_req_ids=required_req_ids)))

    # 7. silent rename of a mandatory tool
    m = copy.deepcopy(registry)
    for t in m["tools"]:
        if t.get("id") == "openspec":
            t["id"] = "openspec-renamed"
    cases.append(_run_case(
        "silent_mandatory_rename", "openspec id -> openspec-renamed",
        "MANDATORY_TOOL_MISSING:openspec",
        validate_registry(m, required_req_ids=required_req_ids)))

    # 8. unknown required_by ref
    m = copy.deepcopy(registry)
    m["tools"][0]["required_by"] = "REQ-AES-999"
    cases.append(_run_case(
        "required_by_unknown", "tools[0].required_by -> REQ-AES-999",
        "REQUIRED_BY_UNKNOWN",
        validate_registry(m, required_req_ids=required_req_ids)))

    # 9. empty required_by
    m = copy.deepcopy(registry)
    m["tools"][0]["required_by"] = " , "
    cases.append(_run_case(
        "required_by_empty", "tools[0].required_by -> ' , '",
        "REQUIRED_BY_EMPTY",
        validate_registry(m, required_req_ids=required_req_ids)))

    # 10. duplicate required_by ref
    m = copy.deepcopy(registry)
    m["tools"][0]["required_by"] = "REQ-AES-111,REQ-AES-111"
    cases.append(_run_case(
        "required_by_duplicate", "tools[0].required_by -> duplicate REQ-AES-111",
        "REQUIRED_BY_DUPLICATE",
        validate_registry(m, required_req_ids=required_req_ids)))

    # 11. tool without ADR binding
    m = copy.deepcopy(registry)
    m["tools"][0]["anti_degradation_rule"] = "no adr binding"
    cases.append(_run_case(
        "adr_binding_missing", "tools[0].anti_degradation_rule -> no ADR",
        "ADR_BINDING_MISSING",
        validate_registry(m, required_req_ids=required_req_ids)))

    # 12. r12 rejected framework revived
    m = copy.deepcopy(registry)
    for t in m["tools"]:
        if t.get("id") == "temporal":
            t["disposition"] = "JIT_ON_DEMAND"
    cases.append(_run_case(
        "r12_rejected_revived", "temporal disposition -> JIT_ON_DEMAND",
        "R12_REJECTED_REVIVED:temporal",
        validate_registry(m, required_req_ids=required_req_ids)))

    # 13. candidate preinstalled without SBB/grant
    cand_id = _first_candidate_id(registry)
    m = copy.deepcopy(registry)
    for t in m["tools"]:
        if t.get("id") == cand_id:
            t["preinstalled"] = True
    cases.append(_run_case(
        "candidate_preinstalled", f"{cand_id} candidate marked preinstalled",
        "PREINSTALLED_WITHOUT_GATE",
        validate_registry(m, required_req_ids=required_req_ids)))

    # 14. pending placeholder claimed as verified receipt
    m = copy.deepcopy(registry)
    for t in m["tools"]:
        if t.get("id") == "openspec":
            t["receipt_verified"] = True
    cases.append(_run_case(
        "pending_claimed_verified", "openspec PENDING consumer_receipt + receipt_verified=true",
        "RECEIPT_PENDING_CLAIMED_VERIFIED:openspec",
        validate_registry(m, required_req_ids=required_req_ids)))

    # 15. invariant: pending placeholders never count as verified receipts
    receipt = build_coverage_receipt(registry, required_req_ids=required_req_ids)
    invariant_errors = []
    if receipt["verified_receipt_fields"]["total"] != 0:
        invariant_errors.append("PENDING_COUNTED_VERIFIED")
    if receipt["mandatory_qualified_consumed"] != 0:
        invariant_errors.append("PENDING_MANDATORY_COUNTED_QUALIFIED")
    if receipt["pending_receipt_placeholders"] <= 0:
        invariant_errors.append("PENDING_PLACEHOLDERS_NOT_DETECTED")
    cases.append(_run_case(
        "pending_not_verified_invariant",
        "coverage receipt on pristine registry: pending placeholders stay unverified",
        "NO_ERROR",
        invariant_errors, invariant=True))

    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_V1_TOOL_ANTI_DEGRADATION_NEGATIVES",
        "case_count": len(cases),
        "passed_count": sum(1 for c in cases if c["passed"]),
        "all_rejected": all(c["passed"] for c in cases),
        "cases": cases,
        "claim_ceiling": "TEST_ENV_ONLY",
        "note": "all mutations are in-memory copies; the canonical registry is unchanged",
    }
