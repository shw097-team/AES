"""Fail-closed four-component release gate for r15/r16 closure (REQ-AES-145)."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .orchestration import AESError, canonical_digest
from .runtime_distribution import inspect_four_artifacts

CLAIM_CEILING = "TEST_ENV_ONLY"


def _git(root: Path, *args: str) -> str:
    try:
        p = subprocess.run(["git", "-C", str(root), *args],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=30)
        return (p.stdout or "").strip() if p.returncode == 0 else ""
    except Exception:  # noqa: BLE001
        return ""


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return None


def evaluate_release_gate(root: str | Path, workspace_root: str | Path | None = None,
                          *, release_grant: dict | None = None,
                          claim_release: bool = False,
                          require_closure: bool = True) -> dict:
    repo = Path(root).resolve()
    ws = Path(workspace_root).resolve() if workspace_root else repo.parent
    errors: list[str] = []
    evidence: list[dict] = []

    def add(path: Path, ok: bool, note: str | None = None):
        item = {"path": str(path.relative_to(ws)) if path.is_relative_to(ws) else str(path),
                "ok": bool(ok)}
        if note:
            item["note"] = note
        if path.is_file():
            import hashlib
            item["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        evidence.append(item)

    # 1) Four components present, versions/runtime digests consistent.
    for name in ("AES", "AES-PA-ASES", "AES-CKRS"):
        comp = ws / name
        exists = comp.is_dir()
        add(comp, exists, "component root")
        if not exists:
            errors.append(f"MISSING_COMPONENT:{name}")
    dist = inspect_four_artifacts(repo, ws)
    evidence.append({"path": "RUNTIME_DISTRIBUTION", "ok": dist["ok"]})
    if not dist["ok"]:
        errors.extend(f"RUNTIME_DISTRIBUTION:{e}" for e in dist["errors"])

    # 2) Clean committed state; dirty WIP never earns release credit.
    for name in ("AES", "AES-PA-ASES", "AES-CKRS"):
        comp = ws / name
        if comp.is_dir() and (comp / ".git").exists():
            dirty = _git(comp, "status", "--porcelain")
            add(comp, not dirty, "clean git worktree" if not dirty else "dirty WIP")
            if dirty:
                errors.append(f"DIRTY_WIP:{name}")

    # 3) Version-only / cache-only / AES-only cannot satisfy gate: verify
    # child plugin manifests and release receipts exist and are substantive.
    ckrs_plugin = _read_json(ws / "AES-CKRS" / "plugin-dist/ckrs/plugin.json")
    pa_bc = _read_json(ws / "AES-PA-ASES" / "plugin-dist/pa-ases-blueprint-compiler/plugin.json")
    pa_fde = _read_json(ws / "AES-PA-ASES" / "plugin-dist/pa-ases-fde-stack/plugin.json")
    aes_plugin = _read_json(repo / "plugin-dist/aes/plugin.json")
    for label, obj in (("CKRS", ckrs_plugin), ("PA_BC", pa_bc),
                       ("PA_FDE", pa_fde), ("AES", aes_plugin)):
        if not isinstance(obj, dict) or not obj.get("version") or not obj.get("buildRevision"):
            errors.append(f"MANIFEST_INCOMPLETE:{label}")
        else:
            add(ws / ("AES-CKRS" if label == "CKRS" else
                      "AES-PA-ASES" if label.startswith("PA_") else "AES") /
                ("plugin-dist/ckrs/plugin.json" if label == "CKRS" else
                 "plugin-dist/pa-ases-blueprint-compiler/plugin.json" if label == "PA_BC" else
                 "plugin-dist/pa-ases-fde-stack/plugin.json" if label == "PA_FDE" else
                 "plugin-dist/aes/plugin.json"), True)
    # 4) Required evidence receipts exist and are real JSON.
    evidence_files = (
        repo / "AMBP/r17/evidence/R17-SELF-CHECK.json",
        repo / "AMBP/r17/evidence/R17-NEGATIVE-TESTS.json",
        repo / "AMBP/r17/evidence/R17-AUDIT-REPORT.md",
    )
    for p in evidence_files:
        present = p.is_file() and (p.suffix != ".json" or isinstance(_read_json(p), dict))
        add(p, present)
        if not present:
            errors.append(f"REQUIRED_EVIDENCE_MISSING:{p.name}")
    # 5) Installed E2E receipt if present and requested by caller; otherwise
    # hold-only must explicitly be HOLD_NO_RELEASE.
    installed_receipt = repo / "evidence/r18/installed-e2e/summary.json"
    if not installed_receipt.is_file():
        installed_receipt = repo / "evidence/r16/installed-e2e/summary.json"
    if installed_receipt.is_file():
        rec = _read_json(installed_receipt)
        ok = isinstance(rec, dict) and rec.get("ok") is True
        add(installed_receipt, ok)
        if not ok:
            errors.append("INSTALLED_E2E_NOT_OK")
    elif claim_release:
        errors.append("INSTALLED_E2E_RECEIPT_MISSING")

    # 6) Release grant separation: no grant => sealed HOLD_NO_RELEASE.
    if release_grant is not None:
        if not isinstance(release_grant, dict) or release_grant.get("authority") not in (
                "OWNER", "OWNER_DELEGATED") or not release_grant.get("grant_id"):
            errors.append("RELEASE_GRANT_INVALID")
    if claim_release and release_grant is None:
        errors.append("RELEASE_GRANT_MISSING")
    if claim_release and not _git(repo, "remote", "get-url", "origin"):
        errors.append("REMOTE_UNVERIFIED")

    # 7) Closure gate: open construction CRs block a release claim, but the
    # no-grant HOLD receipt remains truthful.
    if require_closure:
        cr_paths = (
            repo / "AMBP/r18/governance/R17-CHANGE-REQUESTS.tsv",
            repo / "AMBP/r18/governance/R16-CHANGE-REQUESTS.tsv",
        )
        if not any(p.is_file() for p in cr_paths):
            cr_paths = (
                repo / "AMBP/r17/governance/R17-CHANGE-REQUESTS.tsv",
                repo / "AMBP/r17/governance/R16-CHANGE-REQUESTS.tsv",
            )
        for cp in cr_paths:
            if cp.is_file():
                import csv
                with cp.open(encoding="utf-8-sig", newline="") as fh:
                    rows = list(csv.DictReader(fh, delimiter="\t"))
                open_rows = [r for r in rows if str(r.get("status", "")).startswith("OPEN")]
                add(cp, not open_rows, f"open={len(open_rows)}")
                if open_rows:
                    errors.append(f"OPEN_CR:{cp.name}:{len(open_rows)}")

    # Ignore any caller-supplied self-report; recompute everything above.
    release_allowed = not errors and release_grant is not None and claim_release
    hold_ok = not errors and release_grant is None and not claim_release
    ok = release_allowed or hold_ok
    decision = ("RELEASE_GRANTED_LOCAL_TEST_ENV_ONLY" if release_allowed else
                "HOLD_NO_RELEASE" if hold_ok else "BLOCK")
    out = {
        "schema_version": 1,
        "kind": "AES_R16_RELEASE_GATE_RECEIPT",
        "ok": ok,
        "decision": decision,
        "published": release_allowed,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "errors": sorted(set(errors)),
        "evidence": evidence,
    }
    out["receipt_digest"] = canonical_digest(out)
    return out
