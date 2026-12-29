#!/usr/bin/env python3
"""Run PATCH_BASE visibility matrix on both production entry points."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "AES/src"))
from ledger_lib import canonical_digest, utcnow, write_json, write_tsv  # noqa: E402
from aes.r21 import policy_engine as pe, policy_runtime as pr  # noqa: E402
from aes.r23 import release_gate_pev3 as rg, signing, trust_anchors  # noqa: E402

WS = Path(__file__).resolve().parents[2]
CARD = WS / "CARD21-B-LEDGER-2026-12-29"
VARIANTS = ("branch", "tag", "force", "merge", "release")
VISIBILITIES = ("PUBLIC", "PRIVATE", "UNKNOWN", "MISSING")
NOW = "2026-12-28T00:00:00Z"
ORIGIN = "https://github.com/shw097-team/AES.git"
AUTH_SUBJECT = "34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1"


def _git(root: Path, *args: str) -> str:
    cp = subprocess.run(
        ["git", "-c", f"safe.directory={root.resolve()}", "-C", str(root), *args],
        capture_output=True, text=True, encoding="utf-8")
    if cp.returncode != 0:
        raise RuntimeError("git failed: " + cp.stderr)
    return cp.stdout.strip()


def _facts(variant: str, visibility: str) -> dict:
    f = pe.make_facts(
        action_kind="GIT_PUSH_BRANCH", target_scope="OWNER_BRANCH",
        change_class="CODE", push_variant=variant,
        evidence={"non_force": True, "not_main_branch": True,
                  "secret_scan_clean": True, "gate_receipt": True},
    )
    if visibility == "PUBLIC":
        f.update(visibility="PUBLIC", remote_owner="OTHER", audience="PUBLIC")
    elif visibility == "PRIVATE":
        f.update(visibility="PRIVATE", remote_owner="OWNER", audience="OWNER_ONLY")
    elif visibility == "UNKNOWN":
        f.update(visibility="UNKNOWN", remote_owner="UNKNOWN", audience="UNKNOWN")
    return f


def _authority(visibility: str) -> dict:
    base = {"verified": True, "fresh": True, "conflict": False,
            "source": "PIP_REMOTE_PROBE", "receipt_digest": "a" * 64}
    if visibility == "PRIVATE":
        return {**base, "visibility": "PRIVATE", "remote_owner": "OWNER",
                "audience": "OWNER_ONLY"}
    if visibility == "PUBLIC":
        return {**base, "visibility": "PUBLIC", "remote_owner": "OTHER",
                "audience": "PUBLIC"}
    return {**base, "visibility": "UNKNOWN", "remote_owner": "UNKNOWN",
            "audience": "UNKNOWN"}


def _release_matrix(tmp: Path) -> list[dict]:
    anchors = tmp / "anchors"
    anchors.mkdir()
    old_anchors = trust_anchors.ANCHORS_DIR
    trust_anchors.ANCHORS_DIR = anchors
    try:
        opriv, opub = signing.generate_keypair_pem()
        rpriv, rpub = signing.generate_keypair_pem()
        vpriv, vpub = signing.generate_keypair_pem()
        fpriv, fpub = signing.generate_keypair_pem()
        roles = {
            "owner": [{"key_id": "owner-0", "public_key_pem": opub}],
            "visibility": [{"key_id": "visibility-0", "public_key_pem": vpub}],
            "readback": [{"key_id": "readback-0", "public_key_pem": rpub}],
            "facts": [{"key_id": "facts-0", "public_key_pem": fpub}],
        }
        trust_anchors.write_pinned_json("release-trust-store.json", {
            "schema_version": 1, "kind": "AES_PEV3_RELEASE_TRUST_STORE",
            "claim_ceiling": "TEST_ENV_ONLY",
            "host_authenticity_verified": False, "keys": roles,
        })
        root = tmp / "repo"
        root.mkdir()
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "test@example.invalid")
        _git(root, "config", "user.name", "test")
        (root / "README.md").write_text("demo\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "base")
        _git(root, "branch", "-M", "main")
        _git(root, "branch", "p1-work")
        _git(root, "tag", "v1")
        _git(root, "remote", "add", "origin", ORIGIN)
        commit = _git(root, "rev-parse", "HEAD")
        origin_digest = hashlib.sha256(ORIGIN.encode()).hexdigest()
        rows = []
        for variant in VARIANTS:
            tref = {"branch": "refs/heads/p1-work", "tag": "v1",
                    "force": "refs/heads/p1-work", "merge": "refs/heads/main",
                    "release": "refs/heads/main"}[variant]
            resolved = "refs/tags/v1" if variant == "tag" else tref
            fr = rg.make_facts_receipt(
                root, target_ref=tref, target_commit=commit,
                is_release_artifact=(variant == "release"),
                data_classification="PRIVATE", reversibility="REVERSIBLE",
                secret_scan_clean=True, private_key_pem=fpriv)
            rb = rg.make_readback_receipt(
                ref=resolved, commit=commit,
                remote_url_digest=origin_digest, private_key_pem=rpriv)
            for visibility in VISIBILITIES:
                vis = None
                if visibility == "PRIVATE":
                    vis = rg.make_visibility_receipt(
                        remote_url_digest=origin_digest,
                        repository_visibility="PRIVATE", remote_owner="OWNER",
                        audience="OWNER_ONLY", private_key_pem=vpriv)
                elif visibility == "PUBLIC":
                    vis = rg.make_visibility_receipt(
                        remote_url_digest=origin_digest,
                        repository_visibility="PUBLIC", remote_owner="OTHER",
                        audience="PUBLIC", private_key_pem=vpriv)
                res = rg.evaluate_release_action(
                    root, target_ref=tref, target_commit=commit, target_kind="PUSH",
                    visibility_receipt=vis, facts_receipt=fr, readback=rb,
                    force=(variant == "force"), now=NOW)
                rows.append({
                    "entry": "release_gate_pev3.evaluate_release_action",
                    "variant": variant, "visibility": visibility,
                    "verdict": res.get("verdict"), "published": res.get("published"),
                    "errors": (res.get("errors") or [])[:5],
                    "not_auto": res.get("verdict") not in (
                        "ALLOW_AUTO_PRIVATE_REMOTE", "ALLOW_OWNER_GRANTED_RELEASE"),
                    "expected_auto": (variant == "branch" and visibility == "PRIVATE"),
                })
        # forged public receipt rewritten to private without signer
        public_vis = rg.make_visibility_receipt(
            remote_url_digest=origin_digest, repository_visibility="PUBLIC",
            remote_owner="OTHER", audience="PUBLIC", private_key_pem=vpriv)
        forged = dict(public_vis)
        forged.update(repository_visibility="PRIVATE", remote_owner="OWNER",
                      audience="OWNER_ONLY")
        frb = rg.make_facts_receipt(
            root, target_ref="refs/heads/p1-work", target_commit=commit,
            data_classification="PRIVATE", reversibility="REVERSIBLE",
            secret_scan_clean=True, private_key_pem=fpriv)
        rbb = rg.make_readback_receipt(
            ref="refs/heads/p1-work", commit=commit,
            remote_url_digest=origin_digest, private_key_pem=rpriv)
        forged_res = rg.evaluate_release_action(
            root, target_ref="refs/heads/p1-work", target_commit=commit,
            visibility_receipt=forged, facts_receipt=frb, readback=rbb, now=NOW)
        rows.append({
            "entry": "release_gate_pev3.evaluate_release_action",
            "variant": "branch", "visibility": "SELF_FILLED_PRIVATE_ACTUAL_PUBLIC",
            "verdict": forged_res.get("verdict"), "published": forged_res.get("published"),
            "errors": (forged_res.get("errors") or [])[:5],
            "not_auto": forged_res.get("published") is False,
            "expected_auto": False,
        })
        return rows
    finally:
        trust_anchors.ANCHORS_DIR = old_anchors


def main() -> int:
    doc, digest, _pin = pr.load_pinned_policy(aes_root=WS / "AES")
    rows = []
    for variant in VARIANTS:
        for visibility in VISIBILITIES:
            facts = _facts(variant, visibility)
            auth = _authority(visibility)
            r = pe.evaluate(
                doc, facts, policy_digest=digest, mission_id="M-C21-MATRIX",
                remote_fact_provider=lambda _f, a=auth: dict(a),
            )
            rows.append({
                "entry": "policy_engine.evaluate",
                "variant": variant, "visibility": visibility,
                "verdict": r.get("verdict"), "published": False,
                "errors": [],
                "not_auto": r.get("verdict") != "AUTO",
                "expected_auto": (variant == "branch" and visibility == "PRIVATE"),
            })
    # self-filled private vs authoritative public conflict
    conflict = pe.evaluate(
        doc, _facts("branch", "PRIVATE"), policy_digest=digest,
        mission_id="M-C21-MATRIX",
        remote_fact_provider=lambda _f: _authority("PUBLIC"),
    )
    rows.append({
        "entry": "policy_engine.evaluate",
        "variant": "branch", "visibility": "SELF_FILLED_PRIVATE_ACTUAL_PUBLIC",
        "verdict": conflict.get("verdict"), "published": False,
        "errors": [o for o in conflict.get("obligations", []) if "CONFLICT" in o],
        "not_auto": conflict.get("verdict") != "AUTO",
        "expected_auto": False,
    })
    # authority missing/stale/conflict/expired/unknown (direct engine)
    for name, provider in (
        ("NO_PROVIDER", None),
        ("MISSING", lambda _f: {}),
        ("UNVERIFIED", lambda _f: {**_authority("PRIVATE"), "verified": False}),
        ("STALE", lambda _f: {**_authority("PRIVATE"), "fresh": False}),
        ("CONFLICT_FLAG", lambda _f: {**_authority("PRIVATE"), "conflict": True}),
        ("UNKNOWN", lambda _f: _authority("UNKNOWN")),
    ):
        r = pe.evaluate(doc, _facts("branch", "PRIVATE"), policy_digest=digest,
                        mission_id="M-C21-MATRIX", remote_fact_provider=provider)
        rows.append({
            "entry": "policy_engine.evaluate",
            "variant": "branch", "visibility": name,
            "verdict": r.get("verdict"), "published": False,
            "errors": [o for o in r.get("obligations", []) if "AUTHORITATIVE" in o][:3],
            "not_auto": r.get("verdict") != "AUTO",
            "expected_auto": False,
        })
    tmp = Path(tempfile.mkdtemp(prefix="c21-matrix-"))
    try:
        rows.extend(_release_matrix(tmp))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ok = True
    for r in rows:
        if r["expected_auto"]:
            desired = (r["verdict"] in ("AUTO", "ALLOW_AUTO_PRIVATE_REMOTE"))
            r["ok"] = bool(desired)
        else:
            r["ok"] = bool(r["not_auto"])
        ok = ok and r["ok"]
    entry_counts = Counter(r["entry"] for r in rows)
    visibility_counts = Counter(r["visibility"] for r in rows)
    grid_vis = {"PUBLIC", "PRIVATE", "UNKNOWN", "MISSING"}
    grid_rows = sum(1 for r in rows if r["visibility"] in grid_vis)
    special_rows = len(rows) - grid_rows
    receipt = {
        "schema_version": 1,
        "kind": "CARD21_PATCH_BASE_NEGATIVE_MATRIX",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "rows": rows,
        "row_count": len(rows),
        "row_counts_by_entry": dict(sorted(entry_counts.items())),
        "visibility_counts": dict(sorted(visibility_counts.items())),
        "grid_rows": grid_rows,
        "special_rows": special_rows,
        "forgery_cases": int(visibility_counts.get("SELF_FILLED_PRIVATE_ACTUAL_PUBLIC", 0)),
        "all_cells_ok": ok,
        "negative_matrix_ok": ok,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    receipt["receipt_digest"] = canonical_digest(receipt)
    write_json(CARD / "PATCH_BASE-REPAIR/NEGATIVE-MATRIX-RECEIPT.json", receipt)
    write_tsv(CARD / "PATCH_BASE-REPAIR/NEGATIVE-MATRIX.tsv",
              ["entry", "variant", "visibility", "verdict", "published",
               "not_auto", "expected_auto", "ok", "errors"], rows)
    print(json.dumps({
        "ok": ok, "rows": len(rows),
        "row_counts_by_entry": dict(sorted(entry_counts.items())),
        "grid_rows": grid_rows, "special_rows": special_rows,
        "forgery_cases": receipt["forgery_cases"],
        "failures": [r for r in rows if not r["ok"]],
    }, ensure_ascii=False, indent=2))
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
