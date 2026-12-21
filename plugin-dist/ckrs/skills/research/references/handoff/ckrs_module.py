"""Read-only AES research handoff exporter for CKRS v0.5 candidate branch.

Additive extension only; research core, brief/JIT/search/audit algorithms are
unchanged.  Never writes to the run directory and never depends on PA-ASES.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath

from ckrs_runtime.core import CliError
from ckrs_runtime.builtin import _dependency_metadata, _plugin_meta, _plugin_tree_sha256

LEGACY_NAMES = {
    "research-gate.json", "goal-card.json", "execplan.json",
    "host-activation.json", "host-activation-probe.json", "host-completion.json",
    "closeout-receipt.json", "tool-budget.json",
}
REQUIRED = ("brief.json", "jit-state.json", "query-summary.json",
            "report-audit.json")
HEX = set("0123456789abcdef")


def _is_hex64(v):
    return isinstance(v, str) and len(v) == 64 and all(c in HEX for c in v)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise CliError("CKRS_V050_HANDOFF_INVALID", f"{path.name} JSON 無效：{exc}", 2) from exc
    if not isinstance(data, dict):
        raise CliError("CKRS_V050_HANDOFF_INVALID", f"{path.name} 必須是物件", 2)
    return data


def _safe_rel(rel) -> bool:
    if not isinstance(rel, str) or not rel or "\\" in rel or ":" in rel or rel.startswith("/"):
        return False
    p = PurePosixPath(rel)
    return p.as_posix() == rel and ".." not in p.parts and "." not in p.parts


def _safe_child(root: Path, rel: str) -> Path:
    if not _safe_rel(rel):
        raise CliError("CKRS_UNSAFE_PATH", f"不安全路徑：{rel!r}", 2)
    p = (root / rel).resolve()
    try:
        p.relative_to(root)
    except ValueError as exc:
        raise CliError("CKRS_UNSAFE_PATH", f"路徑越界：{rel!r}", 2) from exc
    if p.is_symlink() or not p.is_file():
        raise CliError("CKRS_V050_HANDOFF_INVALID", f"缺少或不安全檔案：{rel}", 2)
    return p


def _legacy_present(root: Path) -> list[str]:
    found = []
    for p in root.rglob("*"):
        if p.is_file():
            n = p.name
            if n in LEGACY_NAMES or n.startswith("host-receipt-") or n.startswith("host-activation"):
                found.append(p.relative_to(root).as_posix())
    return sorted(found)


def _verify_manifest(root: Path):
    mp = _safe_child(root, "delivery-manifest.json")
    m = _read_json(mp)
    if m.get("kind") != "DeliveryManifest" or m.get("schema_version") != 1 or m.get("ok") is not True:
        raise CliError("CKRS_V050_HANDOFF_INVALID", "delivery-manifest 基本欄位不符", 2)
    if m.get("issues"):
        raise CliError("CKRS_V050_HANDOFF_INVALID", "delivery-manifest 有 issues", 2)
    fs = m.get("files")
    if not isinstance(fs, list) or not fs:
        raise CliError("CKRS_V050_HANDOFF_INVALID", "manifest files 不可空", 2)
    declared = {}
    total = 0
    canonical = []
    for item in fs:
        if not isinstance(item, dict) or not _safe_rel(item.get("path")):
            raise CliError("CKRS_UNSAFE_PATH", "manifest 含不安全 path", 2)
        rel = item["path"]
        if rel in declared:
            raise CliError("CKRS_V050_HANDOFF_INVALID", f"manifest 重複 path：{rel}", 2)
        if not _is_hex64(item.get("sha256")) or not isinstance(item.get("bytes"), int) or item["bytes"] < 0:
            raise CliError("CKRS_V050_HANDOFF_INVALID", f"manifest 欄位無效：{rel}", 2)
        declared[rel] = item
        total += item["bytes"]
        if item.get("role") == "canonical_report":
            canonical.append(rel)
    if len(canonical) != 1 or canonical[0] != m.get("canonical_report"):
        raise CliError("CKRS_V050_HANDOFF_INVALID", "canonical_report 綁定不唯一", 2)
    if m.get("file_count") != len(declared) or m.get("total_bytes") != total:
        raise CliError("CKRS_V050_HANDOFF_INVALID", "manifest file_count/total_bytes 不符", 2)
    actual = set()
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if rel == "delivery-manifest.json":
            continue
        if p.is_symlink():
            raise CliError("CKRS_UNSAFE_PATH", f"symlink：{rel}", 2)
        actual.add(rel)
    if actual != set(declared):
        raise CliError("CKRS_V050_HANDOFF_INVALID",
                       f"manifest inventory 不符 missing={sorted(set(declared)-actual)[:3]} "
                       f"unlisted={sorted(actual-set(declared))[:3]}", 2)
    for rel, item in declared.items():
        p = root / rel
        if p.stat().st_size != item["bytes"] or _sha(p) != item["sha256"]:
            raise CliError("CKRS_V050_HANDOFF_INVALID", f"manifest 成員不符：{rel}", 2)
    for req in REQUIRED:
        if req not in declared:
            raise CliError("CKRS_V050_HANDOFF_INVALID", f"manifest 缺少必要成員 {req}", 2)
    return m, declared


def cmd_aes_handoff(argv, context):
    p = argparse.ArgumentParser(prog="ckrs aes-handoff")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--evidence-ref", default=None)
    try:
        a = p.parse_args(argv)
    except SystemExit as exc:
        raise CliError("BAD_ARGUMENTS", "aes-handoff 參數錯誤", 2) from exc
    root = Path(a.run_dir).resolve()
    if not root.is_dir():
        raise CliError("CKRS_V050_HANDOFF_INVALID", "run_dir 不存在", 2)
    legacy = _legacy_present(root)
    if legacy:
        raise CliError("CKRS_LEGACY_0_6_REJECTED",
                       f"偵測到 legacy 0.6.x artifacts：{legacy[:5]}", 2)
    plugin_root = Path(context["plugin_root"])
    meta = _plugin_meta(plugin_root)
    deps, _ = _dependency_metadata(plugin_root)
    if (meta.get("name") != "ckrs" or meta.get("version") != "0.5.1"
            or deps.get("runtime_dependency_on_pa_ases") is not False):
        raise CliError("CKRS_VERSION_UNSUPPORTED", "只支援獨立 ckrs@0.5.1", 2)
    tree = _plugin_tree_sha256(plugin_root)
    manifest, declared = _verify_manifest(root)
    brief_path = _safe_child(root, "brief.json")
    jit_path = _safe_child(root, "jit-state.json")
    qs_path = _safe_child(root, "query-summary.json")
    audit_path = _safe_child(root, "report-audit.json")
    brief = _read_json(brief_path)
    jit = _read_json(jit_path)
    qs = _read_json(qs_path)
    audit = _read_json(audit_path)
    if brief.get("kind") != "ResearchBrief" or brief.get("status") != "READY_FOR_RESEARCH":
        raise CliError("CKRS_V050_HANDOFF_INVALID", "brief 不是 v0.5 READY ResearchBrief", 2)
    if jit.get("kind") != "OutcomeJitDag" or jit.get("status") != "COMPLETE":
        raise CliError("CKRS_V050_HANDOFF_INVALID", "jit-state 非 COMPLETE", 2)
    if jit.get("brief_sha256") != _sha(brief_path):
        raise CliError("CKRS_V050_HANDOFF_INVALID", "jit.brief_sha256 與 brief 不符", 2)
    nodes = jit.get("nodes") or {}
    for nid in ("O0", "O1", "O2", "O3", "O4", "O5", "O7", "O8"):
        if not isinstance(nodes.get(nid), dict) or nodes[nid].get("status") != "DONE":
            raise CliError("CKRS_V050_HANDOFF_INVALID", f"JIT node {nid} 未完成", 2)
    trig = jit.get("triggered")
    if not isinstance(trig, bool):
        raise CliError("CKRS_V050_HANDOFF_INVALID", "triggered 非布林", 2)
    o6 = nodes.get("O6") or {}
    if trig and o6.get("status") != "DONE":
        raise CliError("CKRS_V050_HANDOFF_INVALID", "triggered=true 但 O6 未 DONE", 2)
    if not trig and o6.get("status") != "NOT_TRIGGERED":
        raise CliError("CKRS_V050_HANDOFF_INVALID", "triggered=false 但 O6 非 NOT_TRIGGERED", 2)
    if jit.get("required_missing"):
        raise CliError("CKRS_V050_HANDOFF_INVALID", "required_missing 非空", 2)
    if qs.get("kind") != "QuerySummary" or qs.get("ok") is not True or qs.get("errors"):
        raise CliError("CKRS_V050_HANDOFF_INVALID", "query-summary 無效", 2)
    # Recompute ledger count/total from actual QueryLedger files.
    ledgers = []
    for p in sorted(root.rglob("query-ledger.json")):
        if not p.is_file() or p.is_symlink():
            raise CliError("CKRS_UNSAFE_PATH", f"ledger 不安全：{p}", 2)
        rel = p.relative_to(root).as_posix()
        if rel not in declared:
            raise CliError("CKRS_LEDGER_SUMMARY_MISMATCH", f"ledger 未列 manifest：{rel}", 2)
        led = _read_json(p)
        if led.get("kind") != "QueryLedger" or led.get("schema_version") != 1:
            raise CliError("CKRS_V050_HANDOFF_INVALID", f"ledger 形狀不符：{rel}", 2)
        total = sum(int(r.get("result_count") or 0) for r in (led.get("roots") or [])
                    if isinstance(r, dict))
        ledgers.append({"ref": rel, "sha256": _sha(p), "total_hits": total,
                        "query": led.get("query"), "scope_id": led.get("scope_id")})
    if qs.get("ledger_count") != len(ledgers):
        raise CliError("CKRS_LEDGER_SUMMARY_MISMATCH", "query-summary ledger_count 不符", 2)
    if qs.get("total_hits") != sum(x["total_hits"] for x in ledgers):
        raise CliError("CKRS_LEDGER_SUMMARY_MISMATCH", "query-summary total_hits 不符", 2)
    for q in qs.get("queries") or []:
        if not isinstance(q, dict):
            raise CliError("CKRS_LEDGER_SUMMARY_MISMATCH", "queries row 非物件", 2)
        match = next((x for x in ledgers if x["ref"] == q.get("ledger_ref")), None)
        if match is None or match["total_hits"] != q.get("findings_total"):
            raise CliError("CKRS_LEDGER_SUMMARY_MISMATCH", "query row 與 ledger 不符", 2)
    if audit.get("kind") != "ReportAudit" or audit.get("ok") is not True or audit.get("errors") \
            or audit.get("missing_dimensions"):
        raise CliError("CKRS_V050_HANDOFF_INVALID", "report-audit 非 ok", 2)
    canon_rel = manifest["canonical_report"]
    if audit.get("report_ref") != canon_rel:
        raise CliError("CKRS_V050_HANDOFF_INVALID", "audit report_ref 不符", 2)
    canon_path = _safe_child(root, canon_rel)
    if audit.get("report_sha256") != _sha(canon_path) or audit.get("report_sha256") != declared[canon_rel]["sha256"]:
        raise CliError("CKRS_V050_HANDOFF_INVALID", "canonical report digest 不符", 2)
    ev_ref = a.evidence_ref
    ev_digest = None
    if ev_ref is not None:
        if not _safe_rel(ev_ref) or ev_ref not in declared:
            raise CliError("CKRS_UNSAFE_PATH", "evidence_ref 必須是 manifest 收錄的安全相對路徑", 2)
        ev_digest = _sha(_safe_child(root, ev_ref))
    out = {
        "schema_version": 1,
        "kind": "AES_CKRS_V050_HANDOFF",
        "contract_family": "ckrs-v0.5.0",
        "ok": True,
        "run_id": root.name,
        "plugin_binding": {
            "id": "ckrs", "version": "0.5.1", "plugin_tree_sha256": tree,
            "runtime_dependency_on_pa_ases": False,
            "identity_basis": "VERSION_AND_CONTENT_TREE_NOT_CACHE_PATH",
        },
        "canonical_report": canon_rel,
        "jit_status": "COMPLETE",
        "digests": {
            "brief": _sha(brief_path), "jit_state": _sha(jit_path),
            "query_summary": _sha(qs_path), "report_audit": _sha(audit_path),
            "delivery_manifest": _sha(_safe_child(root, "delivery-manifest.json")),
            "canonical_report": _sha(canon_path),
            "query_ledgers": [{"ref": x["ref"], "sha256": x["sha256"]} for x in ledgers],
        },
        "evidence_ref": ev_ref, "evidence_digest": ev_digest,
        "checks": {
            "v050_contract_shape": True, "no_legacy_0_6_artifacts": True,
            "brief_jit_bound": True, "jit_complete": True, "required_nodes_done": True,
            "triggered_o6_consistent": True, "query_summary_matches_ledgers": True,
            "report_audit_consistent": True, "manifest_verified": True,
            "canonical_report_bound": True,
        },
        "warnings": list(audit.get("warnings") or []),
        "limitations": [
            "Structural file/hash consistency only; semantic truth and research quality are NOT_ASSESSED.",
            "LOCAL_TEST_ENV_ONLY_STRUCTURAL; host_authenticity_verified=false.",
        ],
    }
    return out


def register(api) -> None:
    api.command("aes-handoff", cmd_aes_handoff,
                "唯讀匯出 CKRS v0.5 run 的 AES research handoff（候選 add-on）")
