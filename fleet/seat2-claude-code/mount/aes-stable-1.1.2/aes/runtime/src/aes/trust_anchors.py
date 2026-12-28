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
import zipfile
from pathlib import Path

from .control_ledger import canonical_digest
from .child_runtime import load_pa_module as _load_pa_module

ANCHOR_ENV = "AES_TRUST_ANCHOR"
_assure_v1 = _load_pa_module("assure_v1")
SUMMARY_RE = _assure_v1.SUMMARY_RE
ANSI_RE = _assure_v1.ANSI_RE
SUMMARYISH_RE = _assure_v1.SUMMARYISH_RE
_undecorate = _assure_v1._undecorate
pytest_summary_allowed = _assure_v1.pytest_summary_allowed


def anchor_path(revision: str | None = None) -> Path:
    """Resolve the detached trust anchor for the requested revision.

    ``revision`` may be ``"r19"``/``"r14"`` or omitted.  When omitted, a
    provisioned r19 anchor takes precedence over the historical r14/r18
    anchor; callers handling historical evidence should pass ``"r14"``
    explicitly so a newer anchor can never silently replace it.
    """
    env = os.environ.get(ANCHOR_ENV)
    if env:
        return Path(env)
    if revision == "r20":
        names = ("r20-anchor.json",)
    elif revision == "r19":
        names = ("r19-anchor.json",)
    elif revision == "r14":
        names = ("r14-anchor.json",)
    else:
        names = ("r20-anchor.json", "r19-anchor.json", "r14-anchor.json")
    here = Path(__file__).resolve()
    for base in here.parents:
        for name in names:
            candidate = base / "trust-store" / name
            if candidate.is_file():
                return candidate
    # Deterministic missing path relative to the package/workspace, never a
    # hard-coded developer directory.
    return here.parents[2] / "trust-store" / names[0]


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


_TEXT_SUFFIXES = {
    ".md", ".json", ".py", ".txt", ".tsv", ".yaml", ".yml", ".ps1", ".toml",
}


def _lf_normalize(data: bytes, suffix: str) -> bytes:
    if suffix.lower() in _TEXT_SUFFIXES:
        return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return data


def _entries_digest(entries: list[dict]) -> str:
    ordered = sorted(entries, key=lambda e: e["path"])
    return hashlib.sha256(
        json.dumps(ordered, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode()
    ).hexdigest()


def zip_plugin_dist_pins(zip_path: str | Path) -> dict:
    """Compute raw and LF-normalized plugin-dist tree pins from shipped ZIP bytes."""
    zp = Path(zip_path)
    raw_entries: list[dict] = []
    lf_entries: list[dict] = []
    with zipfile.ZipFile(zp) as zf:
        names = sorted(n for n in zf.namelist() if not n.endswith("/"))
        for name in names:
            if not name.startswith("aes/"):
                raise ValueError(f"unexpected release member: {name}")
            rel = name[len("aes/"):]
            data = zf.read(name)
            raw_entries.append({"path": rel,
                                "sha256": hashlib.sha256(data).hexdigest()})
            lf = _lf_normalize(data, Path(rel).suffix)
            lf_entries.append({"path": rel,
                               "sha256": hashlib.sha256(lf).hexdigest()})
    return {
        "plugin_dist_tree_digest": _entries_digest(raw_entries),
        "plugin_dist_tree_lf_digest": _entries_digest(lf_entries),
        "file_count": len(raw_entries),
    }


def zip_tcb_pins(zip_path: str | Path, rels: list[str]) -> tuple[dict, dict]:
    """Compute raw and LF-normalized TCB hashes from shipped AES ZIP bytes."""
    raw: dict[str, str] = {}
    lf: dict[str, str] = {}
    with zipfile.ZipFile(zip_path) as zf:
        names = set(zf.namelist())
        for rel in rels:
            member = ("aes/runtime/" + rel) if rel.startswith(("src/", "core/")) \
                else ("aes/" + rel)
            if member not in names:
                raise KeyError(f"TCB member missing from release ZIP: {member}")
            data = zf.read(member)
            raw[rel] = hashlib.sha256(data).hexdigest()
            lf[rel] = hashlib.sha256(_lf_normalize(data, Path(rel).suffix)).hexdigest()
    return raw, lf


def _tree_digest(base: Path) -> str:
    entries = []
    for p in base.rglob("*"):
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
            entries.append({"path": p.relative_to(base).as_posix(), "sha256": _sha(p)})
    return _entries_digest(entries)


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
    anchor_rev = str(anchor.get("revision") or "")
    match = re.search(r"-(r\d+)-", anchor_rev)
    round_tag = match.group(1) if match and int(match.group(1)[1:]) >= 19 else "r14"
    try:
        anchor_path().resolve().relative_to(rootp)
        errors.append("ANCHOR_INSIDE_ROOT")
    except Exception:  # noqa: BLE001
        pass
    if anchor.get("kind") != "AES_EXTERNAL_TRUST_ANCHOR" or anchor.get("schema_version") != 1:
        return ["ANCHOR_SCHEMA_INVALID"]
    anchor_digest = anchor.get("anchor_digest")
    if not isinstance(anchor_digest, str) or canonical_digest(
            {k: v for k, v in anchor.items() if k != "anchor_digest"}
    ) != anchor_digest:
        errors.append("ANCHOR_DIGEST_MISMATCH")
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
    tcb_lf = anchor.get("tcb_sha256_lf")
    if not isinstance(tcb, dict) or not tcb:
        errors.append("ANCHOR_TCB_MISSING")
    else:
        if not isinstance(tcb_lf, dict) or set(tcb_lf) != set(tcb):
            errors.append("ANCHOR_TCB_MISMATCH:tcb_lf_pin_set")
        zp_for_tcb = release_zip_path(rootp)
        if zp_for_tcb.is_file():
            try:
                zip_raw, zip_lf = zip_tcb_pins(zp_for_tcb, list(tcb))
            except Exception:  # noqa: BLE001
                errors.append("ANCHOR_TCB_MISMATCH:zip_pin")
            else:
                for rel in tcb:
                    if tcb.get(rel) != zip_raw.get(rel) or not isinstance(tcb_lf, dict) \
                            or tcb_lf.get(rel) != zip_lf.get(rel):
                        errors.append("ANCHOR_TCB_MISMATCH:" + str(rel))
        for rel, want in tcb.items():
            p = rootp / rel
            raw_ok = p.is_file() and _sha(p) == want
            lf_ok = False
            if not raw_ok and p.is_file() and isinstance(tcb_lf, dict) \
                    and isinstance(tcb_lf.get(rel), str):
                lf_ok = hashlib.sha256(
                    _lf_normalize(p.read_bytes(), p.suffix)
                ).hexdigest() == tcb_lf[rel]
            if not raw_ok and not lf_ok:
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
        try:
            zip_pd_pins = zip_plugin_dist_pins(zp)
        except Exception:  # noqa: BLE001
            errors.append("ANCHOR_PLUGIN_TREE_MISMATCH")
        else:
            if not isinstance(rel_a, dict) \
                    or rel_a.get("plugin_dist_tree_digest") != zip_pd_pins["plugin_dist_tree_digest"] \
                    or rel_a.get("plugin_dist_tree_lf_digest") != zip_pd_pins["plugin_dist_tree_lf_digest"]:
                errors.append("ANCHOR_PLUGIN_TREE_MISMATCH")
        pin_raw = rel_a.get("plugin_dist_tree_digest") if isinstance(rel_a, dict) else None
        pin_lf = rel_a.get("plugin_dist_tree_lf_digest") if isinstance(rel_a, dict) else None
        pd_raw = _tree_digest(pd)
        if not isinstance(pin_raw, str) or (
                pd_raw != pin_raw
                and not (isinstance(pin_lf, str) and pd_raw == pin_lf)):
            errors.append("ANCHOR_PLUGIN_TREE_MISMATCH")
            variant = None
        else:
            variant = "raw" if pd_raw == pin_raw else "lf"
        try:
            with zipfile.ZipFile(zp) as zf:
                names = {n for n in zf.namelist() if not n.endswith("/")}
                files = [p for p in pd.rglob("*") if p.is_file()
                         and "__pycache__" not in p.parts and p.suffix != ".pyc"]
                if len(names) != len(files):
                    errors.append("ANCHOR_ZIP_TREE_MISMATCH")
                elif variant is None:
                    errors.append("ANCHOR_ZIP_TREE_MISMATCH")
                else:
                    for p in files:
                        rel = "aes/" + p.relative_to(pd).as_posix()
                        if rel not in names:
                            errors.append("ANCHOR_ZIP_TREE_MISMATCH")
                            break
                        expected = zf.read(rel)
                        if variant == "lf":
                            expected = _lf_normalize(expected, p.suffix)
                        if expected != p.read_bytes():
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
    raw_dir = rootp / f"evidence/{round_tag}/full-scope/raw"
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
        sm = rootp / f"evidence/{round_tag}/full-scope/snapshot-MANIFEST.json"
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
