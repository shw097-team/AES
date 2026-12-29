"""Fail-closed four-component release gate (REQ-AES-145, r19 hardened)."""
from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

from .orchestration import AESError, canonical_digest
from .runtime_distribution import inspect_four_artifacts

CLAIM_CEILING = "TEST_ENV_ONLY"
CLOSED_CR_STATUSES = {
    "CLOSED", "CLOSED_CONSTRUCTION_TESTED", "CLOSED_R18_CONSTRUCTION_TESTED",
    "CLOSED_R19_CONSTRUCTION_TESTED", "CLOSED_R19_BLUEPRINT_VERIFIED",
}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return None


def _git_run(root: Path, *args: str) -> tuple[bool, str]:
    try:
        p = subprocess.run(["git", "-C", str(root), *args],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=30)
        return p.returncode == 0, (p.stdout or "").strip()
    except Exception:  # noqa: BLE001
        return False, ""


def _within(root: Path, rel: str) -> Path | None:
    if not isinstance(rel, str) or not rel.strip():
        return None
    candidate = (root / rel).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return None
    return candidate


def _verify_plugin_dist_zip(root: Path, zip_path: Path) -> list[str]:
    errors: list[str] = []
    dist = root / "plugin-dist" / "aes"
    if not dist.is_dir():
        return ["PLUGIN_DIST_MISSING"]
    try:
        with zipfile.ZipFile(zip_path) as zf:
            members = {n for n in zf.namelist() if not n.endswith("/")}
            expected = {f"aes/{p.relative_to(dist).as_posix()}"
                        for p in dist.rglob("*") if p.is_file()
                        and "__pycache__" not in p.parts and p.suffix != ".pyc"}
            if members != expected:
                errors.append("RELEASE_ZIP_PLUGIN_DIST_FILE_SET_MISMATCH")
            for name in sorted(members & expected):
                rel = name[len("aes/"):]
                if (dist / rel).read_bytes() != zf.read(name):
                    errors.append("RELEASE_ZIP_PLUGIN_DIST_BYTES_MISMATCH")
                    break
    except Exception:  # noqa: BLE001
        errors.append("RELEASE_ZIP_UNREADABLE")
    return errors


def _verify_upgrade_checksums(root: Path, version: str, zip_path: Path) -> list[str]:
    errors: list[str] = []
    candidates = sorted(root.glob(f"gpt-upgrade-*-v{version.replace('.', '')}"))
    # Also accept the historical directory for 1.1.x if present.
    if not candidates and version.startswith("1.1"):
        candidates = sorted(root.glob("gpt-upgrade-*"))
    if not candidates:
        return errors
    upgrade = candidates[-1]
    sums_path = upgrade / "SHA256SUMS.txt"
    if not sums_path.is_file():
        return ["UPGRADE_SHA256SUMS_MISSING"]
    listed = {}
    for line in sums_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 2 or len(parts[0]) != 64:
            errors.append("UPGRADE_SHA256SUMS_INVALID")
            continue
        digest, name = parts
        target = _within(upgrade, name)
        if target is None:
            errors.append("UPGRADE_SHA256SUMS_PATH_UNSAFE")
            continue
        if not target.is_file() or _sha(target) != digest:
            errors.append(f"UPGRADE_ASSET_MISMATCH:{name}")
        listed[name] = digest
    if zip_path.name not in listed:
        errors.append("UPGRADE_AES_ZIP_NOT_LISTED")
    return errors


def _validate_release_grant(grant: dict | None, root: Path, version: str,
                            tag: str) -> list[str]:
    # F-06: the legacy r16 unsigned grant path can never authorize a release.
    # Any release/grant decision must go through the pinned r23 gate
    # (release_gate_pev3.evaluate_release_action) with objective facts,
    # a pinned Owner key, signed grant + signed remote readback.
    errors: list[str] = ["LEGACY_RELEASE_GRANT_PATH_DISABLED_USE_R23_RELEASE_GATE"]
    if grant is None:
        return errors
    if not isinstance(grant, dict):
        return ["RELEASE_GRANT_INVALID:not_object"]
    if grant.get("authority") not in ("OWNER", "OWNER_DELEGATED"):
        errors.append("RELEASE_GRANT_INVALID:authority")
    if not isinstance(grant.get("grant_id"), str) or not grant["grant_id"].strip():
        errors.append("RELEASE_GRANT_INVALID:grant_id")
    if str(grant.get("status") or "").upper() != "GRANTED":
        errors.append("RELEASE_GRANT_INVALID:status_not_granted")
    if grant.get("release_allowed") is not True:
        errors.append("RELEASE_GRANT_INVALID:release_not_allowed")
    if not isinstance(grant.get("release_scope"), list) or not grant["release_scope"]:
        errors.append("RELEASE_GRANT_INVALID:scope_missing")
    if version and str(grant.get("release_version") or "") != version:
        errors.append("RELEASE_GRANT_INVALID:version_mismatch")
    if tag and str(grant.get("release_tag") or "") != tag:
        errors.append("RELEASE_GRANT_INVALID:tag_mismatch")
    doc_ref = grant.get("authorization_doc")
    doc_sha = grant.get("authorization_doc_sha256")
    doc_path = _within(root, doc_ref) if isinstance(doc_ref, str) else None
    if doc_path is None or not doc_path.is_file():
        errors.append("RELEASE_GRANT_INVALID:authorization_doc_missing")
    elif not isinstance(doc_sha, str) or len(doc_sha) != 64 or _sha(doc_path) != doc_sha.lower():
        errors.append("RELEASE_GRANT_INVALID:authorization_doc_sha_mismatch")
    return errors


def _validate_installed_e2e(rec) -> list[str]:
    errors: list[str] = []
    if not isinstance(rec, dict):
        return ["INSTALLED_E2E_INVALID"]
    if rec.get("ok") is not True:
        errors.append("INSTALLED_E2E_NOT_OK")
    if rec.get("kind") != "AES_R16_INSTALLED_ONLY_E2E":
        errors.append("INSTALLED_E2E_KIND_INVALID")
    if rec.get("claim_ceiling") != CLAIM_CEILING:
        errors.append("INSTALLED_E2E_CLAIM_CEILING_INVALID")
    if rec.get("host_authenticity_verified") is not False:
        errors.append("INSTALLED_E2E_HOST_CLAIM_INVALID")
    if rec.get("loaded_path_escape"):
        errors.append("INSTALLED_E2E_PATH_ESCAPE")
    arts = rec.get("artifacts")
    if not isinstance(arts, list) or len(arts) != 4:
        errors.append("INSTALLED_E2E_ARTIFACTS_INVALID")
    else:
        for art in arts:
            if not isinstance(art, dict) or not art.get("name") or not art.get("file") \
                    or not isinstance(art.get("sha256"), str) or len(art["sha256"]) != 64:
                errors.append("INSTALLED_E2E_ARTIFACT_ROW_INVALID")
                break
    commands = rec.get("commands")
    if not isinstance(commands, list) or not commands or any(
            not isinstance(c, dict) or c.get("exit") != 0 for c in commands):
        errors.append("INSTALLED_E2E_COMMANDS_INVALID")
    chain = rec.get("chain_results")
    if not isinstance(chain, list) or len(chain) < 6 or any(
            not isinstance(c, dict) or c.get("ok") is not True for c in chain):
        errors.append("INSTALLED_E2E_CHAIN_INVALID")
    if rec.get("ckrs_intent_ok") is not True:
        errors.append("INSTALLED_E2E_CKRS_INTENT_INVALID")
    if rec.get("pythonpath") not in (None, "") or rec.get("pythonpath_unset") is not True:
        errors.append("INSTALLED_E2E_PYTHONPATH_UNSET_REQUIRED")
    return errors


def _validate_r17_evidence(repo: Path) -> list[str]:
    errors: list[str] = []
    self_p = repo / "AMBP/r17/evidence/R17-SELF-CHECK.json"
    neg_p = repo / "AMBP/r17/evidence/R17-NEGATIVE-TESTS.json"
    rep_p = repo / "AMBP/r17/evidence/R17-AUDIT-REPORT.md"
    self_doc = _read_json(self_p) if self_p.is_file() else None
    if not self_p.is_file():
        errors.append("REQUIRED_EVIDENCE_MISSING:R17-SELF-CHECK.json")
    if not isinstance(self_doc, dict) or self_doc.get("kind") != "AES_AMBP_R17_SELF_CHECK":
        errors.append("R17_SELF_CHECK_INVALID")
    else:
        errs = self_doc.get("errors") or []
        historical_ok = self_doc.get("ok") is True and not errs
        replayed_expected = (self_doc.get("ok") is False and len(errs) == 78 and all(
            str(e).startswith("status_honesty:PLANNED_TEST_ALREADY_EXISTS:") for e in errs))
        if not (historical_ok or replayed_expected):
            errors.append("R17_SELF_CHECK_NOT_EXPECTED_HISTORICAL_STATE")
    neg_doc = _read_json(neg_p) if neg_p.is_file() else None
    if not neg_p.is_file():
        errors.append("REQUIRED_EVIDENCE_MISSING:R17-NEGATIVE-TESTS.json")
    if not isinstance(neg_doc, dict) or neg_doc.get("ok") is not True \
            or neg_doc.get("all_rejected") is not True \
            or int(neg_doc.get("mutant_count") or 0) < 30:
        errors.append("R17_NEGATIVE_TESTS_INVALID")
    text = rep_p.read_text(encoding="utf-8", errors="replace") if rep_p.is_file() else ""
    if not rep_p.is_file():
        errors.append("REQUIRED_EVIDENCE_MISSING:R17-AUDIT-REPORT.md")
    axes = ("destructive gap", "source reverse", "integration", "drift",
            "requirements coverage", "intent fidelity", "tool coverage",
            "feasibility", "single owner", "native e2e", "unattended",
            "internal conflict", "blocker linkage", "governance weight", "full-scope")
    if any(x not in text.lower() for x in axes):
        errors.append("R17_AUDIT_REPORT_INVALID")
    return errors


def _validate_cr_and_acceptance(repo: Path, require_closure: bool) -> list[str]:
    errors: list[str] = []
    cr_expect = {
        "R16-CHANGE-REQUESTS.tsv": 26,
        "R17-CHANGE-REQUESTS.tsv": 29,
    }
    if require_closure:
        for name, expected in cr_expect.items():
            p = repo / "AMBP/r20/governance" / name
            if not p.is_file():
                p = repo / "AMBP/r19/governance" / name
            if not p.is_file():
                p = repo / "AMBP/r18/governance" / name
            if not p.is_file():
                p = repo / "AMBP/r17/governance" / name
            if not p.is_file():
                errors.append(f"CR_REGISTER_MISSING:{name}")
                continue
            with p.open(encoding="utf-8-sig", newline="") as fh:
                rows = list(csv.DictReader(fh, delimiter="\t"))
            if len(rows) != expected:
                errors.append(f"CR_REGISTER_ROW_COUNT_MISMATCH:{name}:{len(rows)}")
            if any(str(r.get("status") or "") not in CLOSED_CR_STATUSES for r in rows):
                errors.append(f"CR_REGISTER_NOT_CLOSED:{name}")
    # Validate latest additive acceptance baseline when present.
    for rnd in ("r20", "r19", "r18"):
        cases = repo / f"AMBP/{rnd}/acceptance/cases.tsv"
        src = repo / f"AMBP/{rnd}/sources.json"
        if not cases.is_file() or not src.is_file():
            continue
        with cases.open(encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh, delimiter="\t"))
        if len(rows) != 315 or any(r.get("status") != "PASS_TESTED" for r in rows):
            errors.append(f"ACCEPTANCE_NOT_ALL_PASS_TESTED:{rnd}")
        doc = _read_json(src)
        if not isinstance(doc, dict) or len(doc.get("acceptance_cases") or []) != 315:
            errors.append(f"SOURCES_ACCEPTANCE_CASES_INVALID:{rnd}")
        else:
            by_id = {c.get("id"): c for c in doc["acceptance_cases"]}
            if any(by_id.get(r.get("case_id"), {}).get("status") != "PASS_TESTED"
                   for r in rows):
                errors.append(f"ACCEPTANCE_SOURCE_STATUS_MISMATCH:{rnd}")
        break
    return errors


def _validate_closure_receipt(repo: Path) -> list[str]:
    errors: list[str] = []
    for rnd in ("r20", "r19", "r18"):
        p = repo / f"AMBP/{rnd}/evidence/R{rnd[1:]}-CLOSURE-RECEIPT.json"
        if not p.is_file():
            continue
        doc = _read_json(p)
        src = repo / f"AMBP/{rnd}/sources.json"
        if not isinstance(doc, dict) or doc.get("ok") is not True:
            errors.append(f"CLOSURE_RECEIPT_INVALID:{rnd}")
            break
        if doc.get("closed_product_acceptance") != 78:
            errors.append(f"CLOSURE_RECEIPT_PRODUCT_COUNT_INVALID:{rnd}")
        if int(doc.get("closed_construction_crs") or 0) < 26:
            errors.append(f"CLOSURE_RECEIPT_CR_COUNT_INVALID:{rnd}")
        if src.is_file():
            for key in ("r18_sources_sha256", "r19_sources_sha256",
                        "r20_sources_sha256"):
                if doc.get(key) and _sha(src) != doc[key]:
                    errors.append(f"CLOSURE_RECEIPT_SOURCES_SHA_MISMATCH:{rnd}")
        break
    return errors


def evaluate_release_gate(root: str | Path, workspace_root: str | Path | None = None,
                          *, release_grant: dict | None = None,
                          claim_release: bool = False,
                          require_closure: bool = True) -> dict:
    repo = Path(root).resolve()
    ws = Path(workspace_root).resolve() if workspace_root else repo.parent
    errors: list[str] = []
    evidence: list[dict] = []
    residual_preflight = None
    try:
        from .r23.residual_ledger import production_preflight
        residual_preflight = production_preflight(scope="AES_RELEASE_GATE", mutate=True)
        if residual_preflight.get("ok") is not True:
            errors.append("RESIDUAL_PREFLIGHT_BLOCKED")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"RESIDUAL_PREFLIGHT_FAILED:{type(exc).__name__}")

    def add(path: Path, ok: bool, note: str | None = None):
        item = {"path": str(path.relative_to(ws)) if path.is_relative_to(ws) else str(path),
                "ok": bool(ok)}
        if note:
            item["note"] = note
        if path.is_file():
            item["sha256"] = _sha(path)
        evidence.append(item)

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

    # Fail-closed clean/dirty check: missing .git or unreadable git status is
    # never treated as clean.
    for name in ("AES", "AES-PA-ASES", "AES-CKRS"):
        comp = ws / name
        if not comp.is_dir():
            continue
        git_ok, inside = _git_run(comp, "rev-parse", "--is-inside-work-tree")
        if not git_ok or inside != "true":
            add(comp, False, "git status unavailable")
            errors.append(f"GIT_STATUS_UNAVAILABLE:{name}")
            continue
        status_ok, status = _git_run(comp, "status", "--porcelain")
        if not status_ok:
            add(comp, False, "git status failed")
            errors.append(f"GIT_STATUS_UNAVAILABLE:{name}")
        else:
            clean = not status
            add(comp, clean, "clean git worktree" if clean else "dirty WIP")
            if not clean:
                errors.append(f"DIRTY_WIP:{name}")

    ckrs_plugin = _read_json(ws / "AES-CKRS" / "plugin-dist/ckrs/plugin.json")
    pa_bc = _read_json(ws / "AES-PA-ASES" / "plugin-dist/pa-ases-blueprint-compiler/plugin.json")
    pa_fde = _read_json(ws / "AES-PA-ASES" / "plugin-dist/pa-ases-fde-stack/plugin.json")
    aes_plugin = _read_json(repo / "plugin-dist/aes/plugin.json")
    for label, obj in (("CKRS", ckrs_plugin), ("PA_BC", pa_bc),
                       ("PA_FDE", pa_fde), ("AES", aes_plugin)):
        if not isinstance(obj, dict) or not obj.get("version") or not obj.get("buildRevision"):
            errors.append(f"MANIFEST_INCOMPLETE:{label}")
    manifest_version = str((aes_plugin or {}).get("version") or "")
    pin = _read_json(repo / "core" / "release-pin.json")
    lock = _read_json(repo / "core" / "AES.lock.json")
    if pin is not None or claim_release:
        if not isinstance(pin, dict):
            errors.append("RELEASE_PIN_MISSING")
        else:
            if pin.get("version") != manifest_version:
                errors.append("RELEASE_PIN_VERSION_MISMATCH")
            zip_path = _within(repo, str(pin.get("release_zip") or ""))
            if zip_path is None or not zip_path.is_file():
                errors.append("RELEASE_ZIP_PATH_INVALID")
            else:
                if pin.get("bytes") != zip_path.stat().st_size:
                    errors.append("RELEASE_ZIP_BYTES_MISMATCH")
                if pin.get("sha256") != _sha(zip_path):
                    errors.append("RELEASE_ZIP_SHA_MISMATCH")
                errors.extend(_verify_plugin_dist_zip(repo, zip_path))
                errors.extend(_verify_upgrade_checksums(repo, manifest_version, zip_path))
    if claim_release:
        manifest_path = repo / "DELIVERY-MANIFEST.json"
        if not manifest_path.is_file():
            errors.append("DELIVERY_MANIFEST_MISSING")
        else:
            try:
                from .evidence import verify_manifest
                mrec = verify_manifest(manifest_path, repo)
                if mrec.get("ok") is not True:
                    errors.append("DELIVERY_MANIFEST_VERIFY_FAILED")
            except Exception:  # noqa: BLE001
                errors.append("DELIVERY_MANIFEST_VERIFY_ERROR")
    if isinstance(lock, dict):
        comps = lock.get("components") or {}
        ck_lock = comps.get("AES-CKRS") or {}
        expected_tree = str(ck_lock.get("plugin_tree_sha256") or "")
        if expected_tree:
            try:
                from .binding_v1 import ckrs_tree_digest
                observed = ckrs_tree_digest(ws / "AES-CKRS/plugin-dist/ckrs")
                if observed != expected_tree:
                    errors.append("LOCK_CKRS_TREE_MISMATCH")
            except Exception:  # noqa: BLE001
                errors.append("LOCK_CKRS_TREE_UNAVAILABLE")
        pa_lock = comps.get("AES-PA-ASES") or {}
        locked_plugins = pa_lock.get("plugins") or {}
        if locked_plugins:
            if locked_plugins.get("pa-ases-blueprint-compiler") != (pa_bc or {}).get("version"):
                errors.append("LOCK_PA_COMPILER_VERSION_MISMATCH")
            if locked_plugins.get("pa-ases-fde-stack") != (pa_fde or {}).get("version"):
                errors.append("LOCK_PA_FDE_VERSION_MISMATCH")
        if str(ck_lock.get("product_version") or "") != str((ckrs_plugin or {}).get("version") or ""):
            errors.append("LOCK_CKRS_VERSION_MISMATCH")
    elif claim_release:
        errors.append("INTEGRATION_LOCK_MISSING")

    errors.extend(_validate_r17_evidence(repo))
    errors.extend(_validate_cr_and_acceptance(repo, require_closure))
    errors.extend(_validate_closure_receipt(repo))

    installed_receipt = None
    for rel in ("evidence/r20/installed-e2e/summary.json",
                "evidence/r19/installed-e2e/summary.json",
                "evidence/r18/installed-e2e/summary.json",
                "evidence/r16/installed-e2e/summary.json"):
        candidate = repo / rel
        if candidate.is_file():
            installed_receipt = candidate
            break
    if installed_receipt is not None:
        rec = _read_json(installed_receipt)
        inst_errs = _validate_installed_e2e(rec)
        add(installed_receipt, not inst_errs)
        errors.extend(inst_errs)
    elif claim_release:
        errors.append("INSTALLED_E2E_RECEIPT_MISSING")

    if release_grant is not None or claim_release:
        errors.extend(_validate_release_grant(release_grant, repo, manifest_version,
                                              f"v{manifest_version}" if manifest_version else ""))
    if claim_release and release_grant is None:
        errors.append("RELEASE_GRANT_MISSING")
    if claim_release and not _git_run(repo, "remote", "get-url", "origin")[0]:
        errors.append("REMOTE_UNVERIFIED")

    # De-duplicate while preserving deterministic sorted output.
    errors = sorted(set(errors))
    # F-06: legacy grant path is disabled; never release_allowed from here.
    if release_grant is not None or claim_release:
        if "LEGACY_RELEASE_GRANT_PATH_DISABLED_USE_R23_RELEASE_GATE" not in errors:
            errors.append("LEGACY_RELEASE_GRANT_PATH_DISABLED_USE_R23_RELEASE_GATE")
        errors = sorted(set(errors))
    release_allowed = False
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
        "legacy_release_grant_path": "DISABLED_USE_R23_RELEASE_GATE",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "errors": errors,
        "evidence": evidence,
        "residual_preflight": residual_preflight,
    }
    out["receipt_digest"] = canonical_digest(out)
    return out
