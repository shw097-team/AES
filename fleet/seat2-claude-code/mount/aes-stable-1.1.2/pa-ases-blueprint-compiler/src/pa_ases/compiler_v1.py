"""PA-ASES Blueprint Compiler canonical AMBP 2.0 bundle/compiler v1 contract implementation."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path

from .v1_common import canonical_digest
from .oirp_v1 import COMPILE_PATHS, delta_impact, route_request

REQUIRED_ROLES = {
    "pack01": "packs/01-intent-outcomes.md",
    "pack02": "packs/02-domain-requirements.md",
    "pack03": "packs/03-architecture-contracts.md",
    "pack04": "packs/04-implementation-verification.md",
    "dag": "dag.tsv",
    "discovery": "discovery.json",
}
CLAIM_CEILING = "TEST_ENV_ONLY"


class CompilerV1Error(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _content_digest(bundle: dict) -> str:
    obj = {k: v for k, v in bundle.items() if k not in ("bundle_digest", "content_digest", "created_at")}
    return canonical_digest(obj)


def _bundle_digest(bundle: dict) -> str:
    obj = {k: v for k, v in bundle.items() if k != "bundle_digest"}
    return canonical_digest(obj)


def _split_deps(value: str) -> list[str]:
    return [x.strip() for x in re.split(r"[,;]", value or "") if x.strip()]


def _intent_ledger_path_from_ref(root: Path, ref: str) -> Path | None:
    candidates = []
    ref_path = Path(str(ref))
    if ref_path.is_absolute() or ".." in ref_path.parts:
        # One explicit sibling reference (../ledger.json) is allowed only
        # when it remains inside the bundle's parent directory.
        if ref_path.is_absolute():
            raise CompilerV1Error("INTENT_LEDGER_PATH_UNSAFE", "intent_ledger_ref 不可為絕對路徑")
        candidates.append((root / ref_path).resolve())
    else:
        candidates.extend([(root / ref_path).resolve(), (root.parent / ref_path).resolve()])
    allowed_root = root.parent.resolve()
    for candidate in candidates:
        try:
            candidate.relative_to(allowed_root)
        except ValueError as exc:
            raise CompilerV1Error("INTENT_LEDGER_PATH_UNSAFE",
                                  "intent_ledger_ref 越過 bundle parent") from exc
        if candidate.is_file():
            return candidate
    return None


def _intent_ledger_from_ref(root: Path, ref: str, bundle: dict):
    """Load a bundle-declared PA ledger without permitting path escape."""
    candidate = _intent_ledger_path_from_ref(root, ref)
    if candidate is None:
        raise CompilerV1Error("INTENT_LEDGER_MISSING",
                              "找不到 bundle intent_ledger_ref 指向的 ledger")
    try:
        doc = json.loads(candidate.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise CompilerV1Error("INTENT_LEDGER_INVALID",
                              f"intent ledger JSON 無效：{exc}") from exc
    if not isinstance(doc, dict):
        raise CompilerV1Error("INTENT_LEDGER_INVALID", "intent ledger 必須是物件")
    return doc


def validate_bundle_v1(bundle_dir: str | Path, *, require_exact_six: bool = True,
                       require_open: bool = False,
                       ledger: dict | None = None,
                       require_intent: bool = False,
                       trusted_pins=None, evidence_root=None) -> dict:
    """Fail-closed validation of the six-payload AMBP bundle."""
    root = Path(bundle_dir).resolve()
    bundle_path = root / "bundle.json"
    if not bundle_path.is_file():
        raise CompilerV1Error("MISSING_MEMBER", "bundle.json 不存在")
    try:
        bundle = json.loads(bundle_path.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise CompilerV1Error("SCHEMA_UNSUPPORTED", f"bundle.json 無效：{exc}") from exc
    if not isinstance(bundle, dict) or bundle.get("schema_version") != 1:
        raise CompilerV1Error("SCHEMA_UNSUPPORTED", "bundle schema_version 必須是 1")
    for key in ("mission_id", "revision", "base_ref", "target_ref", "acceptance_ref",
                "scope_ref", "scope_state", "files", "bundle_digest", "content_digest"):
        if not bundle.get(key):
            raise CompilerV1Error("SCHEMA_UNSUPPORTED", f"bundle 缺少必要欄位：{key}")
    if bundle["scope_state"] not in ("OPEN", "HOLD"):
        raise CompilerV1Error("SCHEMA_UNSUPPORTED", "scope_state 必須是 OPEN 或 HOLD")
    if require_open and bundle["scope_state"] != "OPEN":
        raise CompilerV1Error("SCOPE_HOLD", "scope_state=HOLD 不可施工")
    files = bundle.get("files")
    if not isinstance(files, list) or not files:
        raise CompilerV1Error("MISSING_MEMBER", "files 不可為空")
    seen: set[str] = set()
    roles: dict[str, str] = {}
    for item in files:
        if not isinstance(item, dict):
            raise CompilerV1Error("SCHEMA_UNSUPPORTED", "files 成員必須是物件")
        rel = item.get("path")
        role = item.get("role")
        sha = item.get("sha256")
        if not isinstance(rel, str) or not rel or rel.startswith("/") or ".." in Path(rel).parts:
            raise CompilerV1Error("UNSAFE_MEMBER_PATH", f"不安全成員路徑：{rel!r}")
        if rel in seen:
            raise CompilerV1Error("DUPLICATE_MEMBER", f"重複成員：{rel}")
        seen.add(rel)
        if not isinstance(role, str) or not role:
            raise CompilerV1Error("MISSING_MEMBER_ROLE", f"{rel} 缺 role")
        if not isinstance(sha, str) or len(sha) != 64:
            raise CompilerV1Error("DIGEST_MISMATCH", f"{rel} sha256 無效")
        p = root / rel
        if not p.is_file():
            raise CompilerV1Error("MISSING_MEMBER", f"缺少成員：{rel}")
        actual = _sha(p)
        if actual != sha:
            raise CompilerV1Error("DIGEST_MISMATCH", f"{rel} sha 不符")
        roles[role] = rel
    for role, expected_rel in REQUIRED_ROLES.items():
        if role not in roles or roles[role] != expected_rel:
            raise CompilerV1Error("MISSING_MEMBER", f"缺少或錯置必須成員：{role} -> {expected_rel}")
    actual_files = sorted(
        p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()
    )
    expected_files = sorted(list(seen) + ["bundle.json"])
    if require_exact_six:
        if len(files) != 6:
            raise CompilerV1Error("UNEXPECTED_MEMBER", "v1 bundle 必須恰有六個成員")
        if sorted(roles.values()) != sorted(REQUIRED_ROLES.values()):
            raise CompilerV1Error("UNEXPECTED_MEMBER", "v1 bundle 成員角色不符")
        extra = [x for x in actual_files if x not in expected_files]
        if extra:
            raise CompilerV1Error("UNEXPECTED_MEMBER", f"bundle 目錄有多餘檔案：{extra}")
        missing = [x for x in expected_files if x not in actual_files]
        if missing:
            raise CompilerV1Error("MISSING_MEMBER", f"bundle 目錄缺檔案：{missing}")
    if _content_digest(bundle) != bundle["content_digest"]:
        raise CompilerV1Error("DIGEST_MISMATCH", "content_digest 不符")
    if _bundle_digest(bundle) != bundle["bundle_digest"]:
        raise CompilerV1Error("DIGEST_MISMATCH", "bundle_digest 不符")
    dag_path = root / "dag.tsv"
    lines = [ln for ln in dag_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not lines or lines[0].split("\t")[:2] != ["task_id", "depends_on"]:
        raise CompilerV1Error("SCHEMA_UNSUPPORTED", "dag.tsv 表頭不符")
    task_ids = []
    for ln in lines[1:]:
        cols = ln.split("\t")
        if len(cols) < 2 or not cols[0].strip():
            raise CompilerV1Error("SCHEMA_UNSUPPORTED", "dag.tsv 列格式不符")
        task_ids.append(cols[0].strip())
    if len(task_ids) != len(set(task_ids)):
        raise CompilerV1Error("DAG_DUPLICATE", "dag.tsv task_id 重複")
    known = set(task_ids)
    for ln in lines[1:]:
        cols = ln.split("\t")
        deps = _split_deps(cols[1])
        if any(d not in known for d in deps):
            raise CompilerV1Error("DAG_UNKNOWN_DEPENDENCY", f"未知依賴：{cols[0]}")
    # cycle check
    graph = {ln.split("\t")[0].strip(): _split_deps(ln.split("\t")[1])
             for ln in lines[1:]}
    visiting, visited = set(), set()
    def dfs(node: str) -> None:
        if node in visiting:
            raise CompilerV1Error("DAG_CYCLE", "dag.tsv 有 cycle")
        if node in visited:
            return
        visiting.add(node)
        for dep in graph.get(node, []):
            dfs(dep)
        visiting.remove(node)
        visited.add(node)
    for node in graph:
        dfs(node)
    intent_info = None
    intent_bound = False
    intent_ref = bundle.get("intent_ledger_ref")
    intent_digest = bundle.get("intent_ledger_digest")
    if require_intent or intent_ref or intent_digest:
        if not intent_ref and not intent_digest:
            raise CompilerV1Error("INTENT_BINDING_MISSING",
                                  "bundle 缺少 intent_ledger_ref/digest")
        if not isinstance(intent_digest, str) or len(intent_digest) != 64:
            raise CompilerV1Error("INTENT_BINDING_MISSING",
                                  "bundle 缺少 64-hex intent_ledger_digest")
        ledger_file = None
        if isinstance(intent_ref, str) and intent_ref.strip():
            ledger_file = _intent_ledger_path_from_ref(root, intent_ref)
        if ledger is None:
            if not isinstance(intent_ref, str) or not intent_ref.strip():
                raise CompilerV1Error("INTENT_LEDGER_MISSING",
                                      "bundle 宣告 intent binding 但未提供 ledger/ref")
            if ledger_file is None:
                raise CompilerV1Error("INTENT_LEDGER_MISSING",
                                      "找不到 bundle intent_ledger_ref 指向的 ledger")
            ledger = _intent_ledger_from_ref(root, intent_ref, bundle)
        from .intent_projection_v1 import validate_intent_ledger, IntentProjectionError
        from .intent_projection_v1 import resolve_intent_trust_context
        pins_ctx, ev_ctx = resolve_intent_trust_context(
            trusted_pins=trusted_pins, evidence_root=evidence_root,
            ledger_path=ledger_file)
        try:
            v = validate_intent_ledger(ledger, trusted_pins=pins_ctx,
                                       evidence_root=ev_ctx)
        except IntentProjectionError as exc:
            raise CompilerV1Error(exc.code, exc.message) from exc
        if v["ledger_digest"] != intent_digest:
            raise CompilerV1Error("INTENT_LEDGER_DIGEST_MISMATCH",
                                  "bundle intent_ledger_digest 與 ledger 不符")
        active = set(v["active_atom_ids"])
        projections = ledger.get("projections") or ledger.get("intent_projections") or []
        atoms = ledger.get("atoms") or ledger.get("intent_atoms") or []
        covered = {sid for p in projections if isinstance(p, dict)
                   for sid in (p.get("source_atom_ids") or [])}
        if not active.issubset(covered):
            raise CompilerV1Error("INTENT_OBLIGATION_UNMAPPED",
                                  "bundle ledger 有 active atom 未投影")
        pack01_text = (root / REQUIRED_ROLES["pack01"]).read_text(
            encoding="utf-8", errors="replace")
        pack02_text = (root / REQUIRED_ROLES["pack02"]).read_text(
            encoding="utf-8", errors="replace")
        for atom in atoms:
            if not isinstance(atom, dict) or atom.get("status", "ACTIVE") != "ACTIVE":
                continue
            quote = atom.get("quote")
            if (not isinstance(quote, str) or not quote.strip()
                    or quote not in pack01_text or quote not in pack02_text):
                raise CompilerV1Error("INTENT_PACK_ATOM_MISSING",
                                      f"active atom 未出現在 PACK01/02：{atom.get('atom_id')!r}")
        for proj in projections:
            if not isinstance(proj, dict):
                continue
            text = proj.get("text")
            if (not isinstance(text, str) or not text.strip()
                    or text not in pack01_text or text not in pack02_text):
                raise CompilerV1Error("INTENT_PACK_PROJECTION_MISSING",
                                      f"projection 未出現在 PACK01/02：{proj.get('projection_id')!r}")
        intent_bound = True
        intent_info = {
            "ledger_digest": v["ledger_digest"],
            "active_atom_ids": sorted(active),
            "projection_count": v["projection_count"],
            "pack01_pack02_bound": True,
        }
    return {
        "schema_version": 1,
        "kind": "AES_V1_COMPILER_BUNDLE_RECEIPT",
        "ok": True,
        "bundle_digest": bundle["bundle_digest"],
        "content_digest": bundle["content_digest"],
        "revision": bundle["revision"],
        "scope_state": bundle["scope_state"],
        "member_count": len(files),
        "dag_tasks": len(task_ids),
        "roles": roles,
        "intent_binding": intent_info,
        "intent_status": "VERIFIED_INTENT_BOUND" if intent_bound else "UNVERIFIED_LEGACY",
        "claim_ceiling": CLAIM_CEILING if intent_bound else "UNVERIFIED_LEGACY",
    }


def legacy_reader_projection(bundle_dir: str | Path) -> dict:
    """Read a v1 bundle with a legacy five-member reader projection."""
    root = Path(bundle_dir)
    receipt = validate_bundle_v1(root, require_exact_six=False)
    bundle = json.loads((root / "bundle.json").read_text(encoding="utf-8-sig"))
    allowed = {"pack01", "pack02", "pack03", "pack04", "dag"}
    files = [x for x in bundle["files"] if x.get("role") in allowed]
    if {x["role"] for x in files} != allowed:
        raise CompilerV1Error("LEGACY_READER_INCOMPATIBLE", "舊 reader 無法投影五個基本成員")
    return {
        "schema_version": 1,
        "kind": "AES_V1_LEGACY_READER_PROJECTION",
        "revision": bundle["revision"],
        "members": {x["role"]: x["path"] for x in files},
        "unknown_fields_ignored": True,
        "sixth_payload_ignored_only_by_legacy_reader": True,
        "source_bundle_digest": receipt["bundle_digest"],
        "claim_ceiling": CLAIM_CEILING,
    }


def compile_path_receipt(bundle_dir: str | Path, *, route: str, compile_path: str,
                         change: dict | None = None,
                         base_sources: dict | None = None,
                         new_sources: dict | None = None) -> dict:
    """Exercise one of the five compiler logic paths on a canonical bundle."""
    if compile_path not in COMPILE_PATHS:
        raise CompilerV1Error("COMPILE_PATH_INVALID", f"未知編譯路徑：{compile_path}")
    routed = route_request(route, compile_path)
    base_receipt = validate_bundle_v1(bundle_dir)
    base = json.loads((Path(bundle_dir) / "bundle.json").read_text(encoding="utf-8-sig"))
    affected = None
    semantic = None
    semantic_status = "NOT_APPLICABLE"
    payload_ok = True
    if compile_path in ("REVISE", "DELTA", "RCA_REBUILD"):
        change = change or {"requirement_ids": [], "change_reason": compile_path}
        sources_path = Path(bundle_dir).parent / "sources.json"
        if sources_path.is_file():
            sources = json.loads(sources_path.read_text(encoding="utf-8-sig"))
        else:
            sources = base
        affected = delta_impact(sources, change)
        if new_sources is not None:
            from .intent_delta_v1 import semantic_delta
            semantic = semantic_delta(base_sources if base_sources is not None else sources,
                                      new_sources, change)
            semantic_status = "SEMANTIC_DELTA"
            payload_ok = bool(semantic.get("ok"))
        else:
            semantic_status = "LEGACY_ID_ONLY"
        if not payload_ok:
            base_receipt["ok"] = False
    intent_status = base_receipt.get("intent_status", "UNVERIFIED_LEGACY")
    intent_verified = intent_status == "VERIFIED_INTENT_BOUND"
    return {
        "schema_version": 1,
        "kind": "AES_V1_COMPILER_PATH_RECEIPT",
        "ok": bool(payload_ok),
        "route": routed["route"],
        "compile_path": compile_path,
        "bundle_digest": base_receipt["bundle_digest"],
        "revision": base_receipt["revision"],
        "delta_impact": affected,
        "semantic_delta": semantic,
        "semantic_status": semantic_status,
        "requires_recompile": bool(
            semantic.get("requires_recompile") if isinstance(semantic, dict) else False),
        "intent_status": intent_status,
        "intent_binding": base_receipt.get("intent_binding"),
        "claim_ceiling": (CLAIM_CEILING if payload_ok and intent_verified
                          and semantic_status != "LEGACY_ID_ONLY"
                          else "UNVERIFIED_LEGACY"),
    }


def migrate_legacy_bundle(legacy_dir: str | Path, out_dir: str | Path) -> dict:
    """Copy a legacy bundle into a fresh v1 directory without mutating input."""
    src = Path(legacy_dir).resolve()
    dst = Path(out_dir).resolve()
    if src == dst:
        raise CompilerV1Error("SAME_PATH", "migration 不得原地覆寫舊 bundle")
    if dst.exists():
        raise CompilerV1Error("OUT_EXISTS", f"輸出路徑已存在：{dst}")
    shutil.copytree(src, dst)
    bundle_path = dst / "bundle.json"
    bundle = json.loads(bundle_path.read_text(encoding="utf-8-sig"))
    # Legacy bundle may contain only four packs + dag.  Keep bytes intact and
    # write a migration receipt rather than inventing missing discovery.
    roles = {x.get("role") for x in bundle.get("files", [])}
    if "discovery" not in roles:
        receipt = {
            "schema_version": 1,
            "kind": "AES_V1_LEGACY_BUNDLE_MIGRATION",
            "status": "LEGACY_READABLE_NEEDS_DISCOVERY",
            "source_bundle_digest": bundle.get("bundle_digest"),
            "missing_role": "discovery",
            "claim_ceiling": CLAIM_CEILING,
        }
        return receipt
    return validate_bundle_v1(dst, require_exact_six=False)
