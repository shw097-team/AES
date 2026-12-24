# -*- coding: utf-8 -*-
"""External detached trust anchor verification for AES v1.0.0 r14 full-scope evidence.

The anchor lives outside the candidate repo/snapshot (workspace trust-store) and
is never part of the candidate digest computation.  It pins the trusted
computing base (TCB) code hashes plus contract/candidate/release/execution/
evidence/snapshot identities so a candidate cannot re-seal tampered artifacts
inside its own root.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from .control_ledger import canonical_digest
from .child_runtime import load_pa_module as _load_pa_module

ANCHOR_ENV = "AES_TRUST_ANCHOR"
DEFAULT_ANCHOR = r"C:\Projects\Agent_Workspace\AES_Workspace\trust-store\r14-anchor.json"
_assure_v1 = _load_pa_module("assure_v1")
SUMMARY_RE = _assure_v1.SUMMARY_RE
ANSI_RE = _assure_v1.ANSI_RE
SUMMARYISH_RE = _assure_v1.SUMMARYISH_RE
_undecorate = _assure_v1._undecorate
pytest_summary_allowed = _assure_v1.pytest_summary_allowed


def anchor_path() -> Path:
    env = os.environ.get(ANCHOR_ENV)
    return Path(env) if env else Path(DEFAULT_ANCHOR)


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _tree_digest(base: Path) -> str:
    entries = []
    for p in sorted(base.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
            entries.append({"path": p.relative_to(base).as_posix(), "sha256": _sha(p)})
    return hashlib.sha256(json.dumps(entries, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def release_zip_path(root: str | Path) -> Path:
    """Resolve the current release ZIP from release-pin, confined to root.

    Historical releases remain on disk, so verification must not hardcode the
    first v1.0.0 archive name.  A missing, malformed or unsafe pin resolves to
    a sentinel path inside the root that does not exist, which fails closed.
    """
    rootp = Path(root).resolve()
    pin_p = rootp / "core/release-pin.json"
    if not pin_p.is_file():
        return rootp / "release/__missing_release_pin__.zip"
    try:
        pin = json.loads(pin_p.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return rootp / "release/__invalid_release_pin__.zip"
    if not isinstance(pin, dict) or not isinstance(pin.get("release_zip"), str) \
            or not pin["release_zip"].strip():
        return rootp / "release/__invalid_release_pin__.zip"
    rel = pin["release_zip"].strip()
    candidate = (rootp / rel).resolve()
    try:
        candidate.relative_to(rootp)
    except ValueError:
        return rootp / "release/__unsafe_release_path__.zip"
    return candidate


def verify(anchor: dict, root: str | Path, *, scope_digest: str, oracle_digest: str,
           ledger: dict, ledger_digest_val: str, binding: dict, review,
           require_review: bool, subject_digest: str, cases_sha256: str,
           sources_sha256: str) -> list[str]:
    errors: list[str] = []
    rootp = Path(root).resolve()
    try:
        anchor_path().resolve().relative_to(rootp)
        errors.append("ANCHOR_INSIDE_ROOT")
    except Exception:  # noqa: BLE001
        pass
    if anchor.get("kind") != "AES_EXTERNAL_TRUST_ANCHOR" or anchor.get("schema_version") != 1:
        return ["ANCHOR_SCHEMA_INVALID"]
    # 0) reject bytecode caches and symlinked/junction directories anywhere in
    #    the candidate root: Python can load unchecked-hash .pyc even under -B,
    #    and pathlib.rglob does not descend symlink directories.
    try:
        for dirpath, dirnames, filenames in os.walk(rootp, followlinks=False):
            d = Path(dirpath)
            rel_dir = d.relative_to(rootp)
            if ".git" in rel_dir.parts:
                dirnames[:] = []
                continue
            for dn in list(dirnames):
                if dn == ".git":
                    continue
                dp = d / dn
                if dp.is_symlink() or bool(getattr(dp, "is_junction", lambda: False)()):
                    errors.append("ANCHOR_SYMLINK_PRESENT")
                    dirnames.remove(dn)
            if "__pycache__" in rel_dir.parts:
                errors.append("ANCHOR_PYCACHE_PRESENT")
                continue
            for fn in filenames:
                if fn.endswith((".pyc", ".pyo")):
                    errors.append("ANCHOR_PYCACHE_PRESENT")
                    break
    except OSError:
        errors.append("ANCHOR_ROOT_UNREADABLE")
    # 1) TCB code hashes
    tcb = anchor.get("tcb_sha256")
    if not isinstance(tcb, dict) or not tcb:
        errors.append("ANCHOR_TCB_MISSING")
    else:
        for rel, want in tcb.items():
            p = rootp / rel
            if not p.is_file() or _sha(p) != want:
                errors.append("ANCHOR_TCB_MISMATCH:" + str(rel))
    # 2) contract pins
    con = anchor.get("contract") or {}
    for key, val in (("sources_sha256", sources_sha256), ("scope_digest", scope_digest),
                     ("oracle_digest", oracle_digest), ("cases_sha256", cases_sha256),
                     ("plan_digest", binding.get("plan_digest"))):
        if not isinstance(con, dict) or con.get(key) != val:
            errors.append("ANCHOR_CONTRACT_MISMATCH:" + key)
    # 3) candidate subject/build (must equal the anchor, the binding AND the
    #    caller-supplied digest, which must be an actual recomputed tree hash)
    cand = anchor.get("candidate") or {}
    if not isinstance(cand, dict) \
            or cand.get("subject_digest") != binding.get("subject_digest") \
            or cand.get("build_digest") != binding.get("build_digest") \
            or cand.get("subject_digest") != subject_digest \
            or cand.get("build_digest") != subject_digest:
        errors.append("ANCHOR_CANDIDATE_MISMATCH")
    # 4) release ZIP + plugin-dist tree
    rel_a = anchor.get("release") or {}
    zp = release_zip_path(rootp)
    pd = rootp / "plugin-dist/aes"
    if not zp.is_file() or not pd.is_dir():
        errors.append("ANCHOR_RELEASE_MISSING")
    else:
        if not isinstance(rel_a, dict) or rel_a.get("sha256") != _sha(zp) \
                or rel_a.get("bytes") != zp.stat().st_size:
            errors.append("ANCHOR_RELEASE_MISMATCH")
        if rel_a.get("plugin_dist_tree_digest") != _tree_digest(pd):
            errors.append("ANCHOR_PLUGIN_TREE_MISMATCH")
        try:
            import zipfile
            with zipfile.ZipFile(zp) as zf:
                names = set(zf.namelist())
                files = [p for p in pd.rglob("*") if p.is_file()
                         and "__pycache__" not in p.parts and p.suffix != ".pyc"]
                if len(names) != len(files):
                    errors.append("ANCHOR_ZIP_TREE_MISMATCH")
                else:
                    for p in files:
                        rel = "aes/" + p.relative_to(pd).as_posix()
                        if rel not in names or zf.read(rel) != p.read_bytes():
                            errors.append("ANCHOR_ZIP_TREE_MISMATCH")
                            break
        except Exception:  # noqa: BLE001
            errors.append("ANCHOR_ZIP_TREE_MISMATCH")
    # 5) ledger / binding / raw exact set
    led_a = anchor.get("ledger") or {}
    if not isinstance(led_a, dict) \
            or led_a.get("ledger_digest") != ledger_digest_val \
            or led_a.get("binding_digest") != binding.get("binding_digest"):
        errors.append("ANCHOR_LEDGER_MISMATCH")
    raw_dir = rootp / "evidence/r14/full-scope/raw"
    raw_actual = {}
    if raw_dir.is_dir():
        for p in sorted(raw_dir.glob("*.json")):
            raw_actual[p.name] = _sha(p)
    raw_pin = led_a.get("raw") if isinstance(led_a, dict) else None
    if not isinstance(raw_pin, dict) or raw_pin != raw_actual:
        errors.append("ANCHOR_RAW_SET_MISMATCH")
    # 6) evidence pins (exact sha or allowed summary)
    ev = anchor.get("evidence") or {}
    if not isinstance(ev, dict) or not ev:
        errors.append("ANCHOR_EVIDENCE_MISSING")
    else:
        for rel, pin in ev.items():
            p = rootp / rel
            if not p.is_file():
                errors.append("ANCHOR_EVIDENCE_MISSING:" + rel)
                continue
            if isinstance(pin, str):
                if _sha(p) != pin:
                    errors.append("ANCHOR_EVIDENCE_MISMATCH:" + rel)
            elif isinstance(pin, dict) and isinstance(pin.get("allowed_summaries"), list):
                txt = p.read_text(encoding="utf-8", errors="replace")
                if not pytest_summary_allowed(txt, pin["allowed_summaries"]):
                    errors.append("ANCHOR_EVIDENCE_MISMATCH:" + rel)
            else:
                errors.append("ANCHOR_EVIDENCE_INVALID:" + rel)
    # 7) snapshot digest / manifest bytes / REVIEW-BRIEF bytes.
    #    The root layout is declared explicitly in the anchor (root_mode) and
    #    is NEVER inferred from deletable marker files or a .git directory, so
    #    removing harness files (or creating .git) cannot switch to a weaker
    #    fallback layout.
    snap = anchor.get("snapshot") or {}
    mode = anchor.get("root_mode")
    if mode not in ("snapshot", "repo"):
        errors.append("ANCHOR_ROOT_MODE_INVALID")
    if not isinstance(snap, dict) or not snap.get("snapshot_digest") \
            or not snap.get("manifest_sha256") or not snap.get("brief_sha256"):
        errors.append("ANCHOR_SNAPSHOT_MISSING")
    elif mode == "snapshot":
        # Immutable snapshot: MANIFEST.json, snapshot-MANIFEST.json and
        # REVIEW-BRIEF.json MUST exist at root with the pinned bytes.  `.git`
        # is ignored (temp-copy test reproduction may synthetic-init git) but
        # it can never weaken this requirement.
        for rel in ("MANIFEST.json", "snapshot-MANIFEST.json"):
            p = rootp / rel
            if not p.is_file():
                errors.append("ANCHOR_SNAPSHOT_HARNESS_MISSING:" + rel)
            elif _sha(p) != snap.get("manifest_sha256"):
                errors.append("ANCHOR_SNAPSHOT_HARNESS_MISMATCH:" + rel)
        brief = rootp / "REVIEW-BRIEF.json"
        if not brief.is_file():
            errors.append("ANCHOR_SNAPSHOT_HARNESS_MISSING:REVIEW-BRIEF.json")
        elif _sha(brief) != snap.get("brief_sha256"):
            errors.append("ANCHOR_SNAPSHOT_HARNESS_MISMATCH:REVIEW-BRIEF.json")
        man = rootp / "MANIFEST.json"
        if man.is_file():
            try:
                md = json.loads(man.read_text(encoding="utf-8-sig"))
            except Exception:  # noqa: BLE001
                md = None
            if not isinstance(md, dict) \
                    or md.get("snapshot_digest") != snap.get("snapshot_digest"):
                errors.append("ANCHOR_SNAPSHOT_MISMATCH")
    elif mode == "repo":
        # Source-workspace (repo root) layout used only by finalize / mission
        # E2E after FSAR ACCEPT.  It requires a real .git, forbids root-level
        # snapshot harness files (so the repo cannot impersonate a snapshot),
        # and validates the pinned evidence copy of the frozen manifest.
        if not (rootp / ".git").exists():
            errors.append("ANCHOR_ROOT_MODE_VIOLATION:repo_missing_git")
        for rel in ("MANIFEST.json", "snapshot-MANIFEST.json", "REVIEW-BRIEF.json"):
            if (rootp / rel).exists():
                errors.append("ANCHOR_ROOT_MODE_VIOLATION:repo_has_root_harness:" + rel)
        sm = rootp / "evidence/r14/full-scope/snapshot-MANIFEST.json"
        if not sm.is_file():
            errors.append("ANCHOR_SNAPSHOT_MANIFEST_MISSING")
        else:
            if _sha(sm) != snap.get("manifest_sha256"):
                errors.append("ANCHOR_SNAPSHOT_MANIFEST_MISMATCH")
            try:
                md = json.loads(sm.read_text(encoding="utf-8-sig"))
            except Exception:  # noqa: BLE001
                md = None
            if not isinstance(md, dict) \
                    or md.get("snapshot_digest") != snap.get("snapshot_digest"):
                errors.append("ANCHOR_SNAPSHOT_MISMATCH")
    if isinstance(review, dict) and review.get("snapshot_digest") is not None \
            and isinstance(snap, dict) and snap.get("snapshot_digest") is not None \
            and review.get("snapshot_digest") != snap.get("snapshot_digest"):
        errors.append("ANCHOR_SNAPSHOT_MISMATCH")
    # 8) review seal (finalize / verify_accept time)
    rv = anchor.get("review")
    if require_review:
        if not isinstance(rv, dict) or not rv.get("review_digest"):
            errors.append("ANCHOR_REVIEW_PIN_MISSING")
        elif not isinstance(review, dict) or review.get("review_digest") != rv.get("review_digest") \
                or review.get("raw_sha256") != rv.get("raw_sha256") \
                or review.get("reviewer_context_id") != rv.get("reviewer_context_id"):
            errors.append("ANCHOR_REVIEW_MISMATCH")
        elif review.get("review_digest") != canonical_digest(
                {k: v for k, v in review.items() if k != "review_digest"}):
            errors.append("ANCHOR_REVIEW_DIGEST_INVALID")
    return sorted(set(errors))
