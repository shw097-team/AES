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
import re
from pathlib import Path

from .control_ledger import canonical_digest

ANCHOR_ENV = "AES_TRUST_ANCHOR"
DEFAULT_ANCHOR = r"C:\Projects\Agent_Workspace\AES_Workspace\trust-store\r14-anchor.json"
# Strict full-line pytest final-summary form.  Anything trailing (e.g.
# ", 1 error") or an earlier forged summary line makes the pin fail.
SUMMARY_RE = re.compile(
    r"^(\d+) passed(?:, (\d+) skipped)?(?:, (\d+) failed)?(?:, (\d+) errors?)?"
    r"(?:, (\d+) warnings?)?(?:, (\d+) xfailed)?(?:, (\d+) xpassed)?"
    r" in [0-9.]+s(?: \([0-9:]+\))?$")
# ANSI colour/reset escape sequences are stripped before matching.
ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
# Broader detector for ANY pytest final-summary-shaped line regardless of token
# order or extra token kinds (e.g. "1 failed, 274 passed, 2 skipped, 2 deselected
# in 0.60s", "1 error in 0.01s", "1 rerun, ...").  A file must contain exactly
# one such line and it must match SUMMARY_RE with zero failed/error/xfailed/
# xpassed counts.
SUMMARYISH_RE = re.compile(
    r"^(?=[^\n]*\bin [0-9.]+s(?: \([0-9:]+\))?$)"
    r"[^\n]*\b\d+ (?:passed|failed|errors?|skipped|deselected|xfailed|xpassed|warnings?|reruns?)\b"
    r"[^\n]*$")


def _undecorate(line: str) -> str:
    """Normalize pytest's optional '==== ... ====' framing (A2)."""
    text = line.strip()
    if text.startswith("="):
        text = text.lstrip("=").strip()
    if text.endswith("="):
        text = text.rstrip("=").strip()
    return text


def pytest_summary_allowed(text: str, allowed_summaries) -> bool:
    """Strictly validate a pytest log summary against allowed passed/skipped."""
    lines = [ANSI_RE.sub("", ln).strip() for ln in text.splitlines() if ln.strip()]
    # Any failure/short-summary marker anywhere in the log rejects the pin.
    for ln in lines:
        if re.match(r"^(?:=+\s*)?(?:FAILED|ERROR)\b", ln):
            return False
        if "short test summary info" in ln:
            return False
    undecorated = [_undecorate(ln) for ln in lines]
    summary_like = [(i, ln) for i, ln in enumerate(undecorated) if SUMMARYISH_RE.match(ln)]
    if len(summary_like) != 1:
        return False
    summary_index, summary_line = summary_like[0]
    # A1: the summary must be the final non-empty line.  Accepting arbitrary
    # trailing prose after the summary allowed a forged PASS line to hide
    # later failure/error output.
    if summary_index != len(lines) - 1:
        return False
    m = SUMMARY_RE.match(summary_line)
    if not m:
        return False
    not_passed = sum(int(m.group(i) or 0) for i in (3, 4, 6, 7))
    if not_passed:
        return False
    cand = f"{m.group(1)} passed"
    if m.group(2):
        cand += f", {m.group(2)} skipped"
    return cand in allowed_summaries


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
    zp = rootp / "release/aes-1.0.0-plugin.zip"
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
