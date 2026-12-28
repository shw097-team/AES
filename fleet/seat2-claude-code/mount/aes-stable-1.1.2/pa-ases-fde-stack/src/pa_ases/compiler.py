"""Blueprint compiler: DISCOVERY / COMPILE / REVISE (S02)."""

from __future__ import annotations

from pathlib import Path

from .bundle import build_bundle, content_digest, validate_bundle
from .oirp import ROLES, strict_role
from .util import (PaAsesError, now_iso, read_file_bytes, read_json,
                   write_file_bytes, write_json)


def discover(sources: dict) -> dict:
    """Classify every Owner/assistant turn; missing evidence stays missing."""
    turns = sources.get("turns") or []
    if not turns:
        raise PaAsesError("MISSING_MEMBER", "沒有可編譯的對話來源")
    items, seen_conflicts, missing = [], set(), []
    for turn in turns:
        if not isinstance(turn, dict):
            raise PaAsesError("SCHEMA_UNSUPPORTED", "來源回合必須是物件")
        # R2-P8 / REQ-AES-039: never default a missing role to explicit, and
        # never let an AI/assistant suggestion become an Owner explicit turn.
        role = strict_role(turn)
        item = {
            "turn": turn.get("id"),
            "speaker": turn.get("speaker", "Owner"),
            "role": role,
            "text": turn.get("text", ""),
            "refs": turn.get("refs", []),
        }
        if turn.get("blocking"):
            item["blocking"] = True
        if role == "conflict":
            key = turn.get("conflict_id") or turn.get("id")
            if key in seen_conflicts:
                raise PaAsesError("SCHEMA_UNSUPPORTED", "衝突識別重複")
            seen_conflicts.add(key)
            item["supersedes"] = turn.get("supersedes", [])
        if role == "missing":
            missing.append(item)
        items.append(item)
    attachments = sources.get("attachments") or []
    missing_attachments = []
    for att in attachments:
        if not att.get("sha256") or not att.get("bytes"):
            missing.append({"turn": att.get("id"), "role": "missing",
                            "attachment": True,
                            "text": f"附件缺少 bytes/hash：{att.get('name')}"})
            missing_attachments.append(att.get("id") or att.get("name"))
    conflicts = [i for i in items if i["role"] == "conflict"]
    rejected = [i for i in items if i["role"] == "rejected"]
    return {
        "schema_version": 1,
        "mission_id": sources.get("mission_id", "PA-ASES-NATIVE-CONSTRUCTION"),
        "items": items,
        "missing": missing,
        "conflicts": conflicts,
        "rejected": rejected,
        "missing_attachments": missing_attachments,
        "blocked": bool(missing) and bool(any(i["role"] == "missing" and i.get("blocking") for i in items)),
    }


def _pack01(mission: str, discovery: dict, sources: dict) -> str:
    lines = [f"# PACK01 · 原意、成果與非目標（{mission}）", ""]
    lines.append("## 原意 ledger（逐輪，不升格推論）")
    for item in discovery["items"]:
        lines.append(f"- `{item['turn']}` [{item['role']}] {item['text']}")
    if discovery["conflicts"]:
        lines += ["", "## 已記錄衝突／取代", ""]
        for c in discovery["conflicts"]:
            lines.append(f"- `{c['turn']}` 取代 {c.get('supersedes')}: {c['text']}")
    if discovery["missing"]:
        lines += ["", "## 缺件（阻斷相依結論）", ""]
        for m in discovery["missing"]:
            lines.append(f"- `{m.get('turn')}` {m['text']}")
    lines += ["", "## 非目標", ""]
    for ng in sources.get("non_goals", []):
        lines.append(f"- {ng}")
    if sources.get("owner_intent_anchors") or sources.get("anchors"):
        lines += ["", "## Owner intent anchors（原文/定位/digest）", ""]
        for anchor in sources.get("owner_intent_anchors") or sources.get("anchors") or []:
            if isinstance(anchor, dict):
                lines.append(
                    f"- `{anchor.get('anchor_id') or anchor.get('id')}` "
                    f"[{anchor.get('role')}] {anchor.get('verbatim_text') or anchor.get('quote') or anchor.get('text')}")
    if sources.get("atoms"):
        lines += ["", "## Intent atoms / projections（quote-bound）", ""]
        for atom in sources.get("atoms") or []:
            if isinstance(atom, dict):
                lines.append(
                    f"- `{atom.get('atom_id') or atom.get('id')}` "
                    f"{atom.get('modality')}: {atom.get('quote')}")
        for proj in sources.get("projections") or []:
            if isinstance(proj, dict):
                lines.append(
                    f"- projection `{proj.get('projection_id') or proj.get('id')}` "
                    f"{proj.get('disposition')}: {proj.get('text')}")
    return "\n".join(lines) + "\n"


def _pack02(mission: str, sources: dict) -> str:
    lines = [f"# PACK02 · 領域與需求索引（{mission}）", "",
             "本檔只索引唯一 OpenSpec delta；不另立行為規格。", ""]
    for req in sources.get("requirements", []):
        lines.append(f"- {req['id']} — {req['text']}")
    if sources.get("projections"):
        lines += ["", "## Requirement projections", ""]
        for proj in sources.get("projections") or []:
            if isinstance(proj, dict):
                lines.append(
                    f"- `{proj.get('downstream_id')}` ← `{proj.get('projection_id') or proj.get('id')}` "
                    f"[{proj.get('disposition')}] {proj.get('text')}")
    lines += ["", "## 領域概念", ""]
    for term in sources.get("domain_terms", []):
        lines.append(f"- **{term['term']}**：{term['meaning']}")
    return "\n".join(lines) + "\n"


def _pack03(mission: str, sources: dict) -> str:
    lines = [f"# PACK03 · 架構、契約與宿主（{mission}）", "",
             "## 組件", ""]
    for comp in sources.get("components", []):
        lines.append(f"- **{comp['name']}**：{comp['role']}")
    lines += ["", "## 契約", ""]
    for c in sources.get("contracts", []):
        lines.append(f"- `{c['name']}`：{c['rule']}")
    lines += ["", "## 宿主角色", ""]
    for host in sources.get("hosts", []):
        lines.append(f"- {host['host']}：{host['role']}（{host.get('state','UNVERIFIED')}）")
    return "\n".join(lines) + "\n"


def _pack04(mission: str, sources: dict, dag_rows: list[dict]) -> str:
    lines = [f"# PACK04 · 施工、驗收與交付（{mission}）", "",
             "## 切片 DAG（投影原生 tasks.md，不另立清單）", "",
             "| 任務 | 依賴 | 退出 |", "|---|---|---|"]
    for row in dag_rows:
        lines.append(f"| {row['task_id']} | {row.get('depends_on','')} | {row.get('expected','')} |")
    lines += ["", "## 驗收", ""]
    for case in sources.get("acceptance_cases", []):
        lines.append(f"- `{case['id']}`：{case['expected']}")
    sbb = [c for c in sources.get("contracts", [])
           if str(c.get("name", "")).startswith("SBB_DECISION:")]
    if sbb:
        lines += ["", "## SBB decision consumption（PACK03→PACK04 投影）", ""]
        for c in sbb:
            lines.append(f"- `{c['name']}`：{c['rule']}")
    return "\n".join(lines) + "\n"


def compile_bundle(sources_path: Path, out_dir: Path) -> dict:
    sources = read_json(sources_path)
    discovery = discover(sources)
    mission = discovery["mission_id"]
    if discovery["blocked"]:
        raise PaAsesError("MISSING_MEMBER", "來源缺件阻斷編譯，已停止且未產生 bundle")
    dag_rows = sources.get("dag") or []
    if not dag_rows:
        raise PaAsesError("MISSING_MEMBER", "缺少 DAG 切片")
    if not sources.get("requirements"):
        raise PaAsesError("MISSING_MEMBER", "缺少需求索引，不得產生四 PACK")
    target_ref = sources.get("target_ref")
    if not isinstance(target_ref, str) or not target_ref.strip():
        # ``build_bundle`` refuses an empty target_ref, so a compile that
        # defaulted it wrote a bundle it could never validate.
        raise PaAsesError("INVALID_REFERENCE", "sources 缺少 target_ref")
    for turn in sources.get("turns") or []:
        if not turn.get("id") or not turn.get("text"):
            raise PaAsesError("INVALID_REFERENCE", "每個來源回合需有 id 與原文")
    for att in sources.get("attachments") or []:
        digest = att.get("sha256") or ""
        if digest and (len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest)):
            raise PaAsesError("DIGEST_MISMATCH", f"附件 digest 格式不符：{att.get('name')}")
    packs = {
        "pack01": _pack01(mission, discovery, sources),
        "pack02": _pack02(mission, sources),
        "pack03": _pack03(mission, sources),
        "pack04": _pack04(mission, sources, dag_rows),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    bundle = build_bundle(
        out_dir,
        mission_id=mission,
        revision=sources.get("revision", "v1"),
        base_ref=sources.get("base_ref", "empty-greenfield"),
        target_ref=target_ref,
        acceptance_ref=sources.get("acceptance_ref", "acceptance/cases.tsv"),
        scope_ref=sources.get("scope_ref", "scope:thin"),
        packs=packs,
        dag_rows=dag_rows,
        source_refs=[{"turn": i["turn"], "role": i["role"]} for i in discovery["items"]],
        extra_files=[("discovery.json", "discovery",
                      __import__("json").dumps(discovery, ensure_ascii=False, indent=2) + "\n")],
        scope_state="HOLD" if discovery["missing"] else "OPEN",
    )
    validate_bundle(out_dir)
    return {"bundle": bundle, "discovery": discovery, "out": str(out_dir)}


def revise(base_bundle_dir: Path, change: dict, out_dir: Path) -> dict:
    """Produce vN+1 from vN while keeping the vN bytes and affected cases visible."""
    base_bundle_dir = Path(base_bundle_dir)
    out_dir = Path(out_dir)
    if not isinstance(change, dict):
        raise PaAsesError("INVALID_REFERENCE", "REVISE 需要物件")
    affected = change.get("affected_cases")
    if (not isinstance(affected, list) or not affected
            or any(not isinstance(c, str) or not c.strip() for c in affected)):
        raise PaAsesError("INVALID_REFERENCE", "REVISE 需原因與受影響案例")
    refs = change.get("source_refs", [])
    if not isinstance(refs, list) or any(not isinstance(r, str) for r in refs):
        raise PaAsesError("INVALID_REFERENCE", "REVISE source_refs 必須是字串清單")
    base = validate_bundle(base_bundle_dir)
    revision = change.get("revision") or (base["revision"] + "+rev")
    if not isinstance(revision, str) or not revision.strip():
        raise PaAsesError("INVALID_REFERENCE", "REVISE revision 必須是文字")
    from .util import PathGuard, sha256_bytes, write_json as wj, canonical_json
    # A revision may only tighten scope.  A base HOLD survives unless the
    # change explicitly resolves the base's missing items.
    hold = bool(change.get("missing")) or base.get("scope_state") == "HOLD"
    record = {
        "schema_version": 1,
        "base_digest": base["bundle_digest"],
        "base_revision": base["revision"],
        "new_revision": revision,
        "reason": change.get("reason", ""),
        "affected_cases": affected,
        "source_refs": refs,
        "resolution": change.get("resolution"),
        "missing": change.get("missing", []),
        "scope_state": "HOLD" if hold else change.get(
            "scope_state", base.get("scope_state", "OPEN")),
    }
    if not record["reason"] or not record["affected_cases"]:
        raise PaAsesError("INVALID_REFERENCE", "REVISE 需原因與受影響案例")
    base_paths = {item["path"] for item in base["files"]}
    packs = change.get("packs") or {}
    if not isinstance(packs, dict):
        raise PaAsesError("INVALID_REFERENCE", "REVISE packs 必須是物件")
    replacements = {}
    for rel, text in packs.items():
        if not isinstance(text, str):
            raise PaAsesError("INVALID_REFERENCE", f"REVISE 成員必須是文字 {rel}")
        member = PathGuard.member_name(rel)
        if member not in base_paths:
            raise PaAsesError("UNEXPECTED_MEMBER",
                              f"REVISE 只能替換既有成員 {member}")
        if not member.startswith("packs/"):
            # The DAG, bundle metadata and the revision record are structural:
            # replacing dag.tsv with an empty file used to delete every slice
            # while the revision still validated and imported.
            raise PaAsesError("REVISE_MEMBER_FORBIDDEN",
                              f"REVISE 只能替換 packs/ 下的成員 {member}")
        replacements[member] = text
    if out_dir.exists():
        raise PaAsesError("OUT_EXISTS", f"輸出路徑已存在 {out_dir}")
    import shutil
    try:
        out_dir.mkdir(parents=True, exist_ok=False)
        shutil.copytree(base_bundle_dir, out_dir, dirs_exist_ok=True)
    except FileExistsError:
        raise PaAsesError("OUT_EXISTS", f"輸出路徑已存在 {out_dir}") from None
    except OSError as exc:
        raise PaAsesError("COPY_FAILED", str(exc)) from None
    try:
        write_json(out_dir / "revision.json", record)
        # rewrite bundle metadata (packs unchanged unless supplied)
        for rel, text in replacements.items():
            target = out_dir / rel
            write_file_bytes(target, text.encode("utf-8"))
        files = []
        for item in base["files"]:
            rel = item["path"]
            # The new revision record replaces the base one.  Carrying the old
            # entry and appending the new one lists revision.json twice, which
            # validate_bundle refuses; a second REVISE is a normal operation.
            if rel == "revision.json":
                continue
            data = read_file_bytes(out_dir / rel)
            files.append({"path": rel, "role": item["role"], "sha256": sha256_bytes(data)})
        rev_bytes = read_file_bytes(out_dir / "revision.json")
        files.append({"path": "revision.json", "role": "revision",
                      "sha256": sha256_bytes(rev_bytes)})
        bundle = {
            "schema_version": 1,
            "mission_id": base["mission_id"],
            "revision": revision,
            "base_ref": base["bundle_digest"],
            "target_ref": change.get("target_ref", base["target_ref"]),
            "acceptance_ref": change.get("acceptance_ref", base["acceptance_ref"]),
            "scope_ref": change.get("scope_ref", base["scope_ref"]),
            "source_refs": base["source_refs"] + [{"turn": r, "role": "revision"} for r in record["source_refs"]],
            "scope_state": record["scope_state"],
            "files": files,
            "created_at": now_iso(),
        }
        bundle["content_digest"] = content_digest(bundle)
        bundle["bundle_digest"] = sha256_bytes(canonical_json(bundle).encode("utf-8"))
        wj(out_dir / "bundle.json", bundle)
        validate_bundle(out_dir)
    except BaseException:
        # Never leave a half-written directory that advertises the base
        # revision but describes a new one, and that blocks every retry with
        # OUT_EXISTS.
        shutil.rmtree(out_dir, ignore_errors=True)
        raise
    return {"bundle": bundle, "revision_record": record}
