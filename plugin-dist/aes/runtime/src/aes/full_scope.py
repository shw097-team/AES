"""Full-scope evidence-gated loop primitives (AMBP r12 / AES 0.11.0).

FSOC locks the committed outcome universe, Oracle Lock prevents downstream
threshold weakening, and the final evaluator accepts a Mission only from
verified execution evidence plus a distinct full-scope review.  This module is
pure stdlib control logic; it adds no scheduler, database or plugin.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
from pathlib import Path

from .control_ledger import canonical_digest
from .orchestration import AESError

NECESSITIES = ("REQUIRED", "OPTIONAL_OWNER", "DEFERRED_OWNER", "WITHDRAWN_OWNER")
EVIDENCE_KINDS = ("EXECUTION", "METRIC", "STATIC", "REVIEW", "INHERITED")
DECISIONS = ("REUSE_AS_IS", "REUSE_WITH_ADAPTER", "REUSE_WITH_EXIT",
             "BUILD_MINIMUM", "DEFER_NOT_REQUIRED", "BLOCKED")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
R12_SOURCES_SHA256 = "4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1"
R12_SCOPE_DIGEST = "d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759"
R12_ORACLE_DIGEST = "5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9"
R12_CASES_TSV_SHA256 = "f0121e590dbea4403ae28a63d9b5e356910b33eeae1713e9b39239fbbd09ff3f"
ADDITIVE_REVISIONS = {
    "r19": "2026.12.26-r19-fullstack-audit-remediation",
    "r20": "2026.12.26-r20-ckrs-0.9.0-fullstack-promotion",
}


def _intent_round_from_ref(ref) -> str | None:
    match = re.match(r"^AMBP/(r\d+)/", str(ref or ""))
    if not match:
        return None
    tag = match.group(1)
    return tag if int(tag[1:]) >= 19 else None


def _scope_round(scope: dict) -> str | None:
    if not isinstance(scope, dict):
        return None
    return (_intent_round_from_ref(scope.get("source_manifest_ref"))
            or _intent_round_from_ref(scope.get("owner_authority_ref")))


def _text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _nonempty_list(value) -> bool:
    return isinstance(value, list) and bool(value) and all(_text(v) for v in value)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read_json(path: str | Path) -> dict:
    p = Path(path)
    if not p.is_file():
        raise AESError("FILE_MISSING", f"檔案不存在：{p}")
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise AESError("JSON_INVALID", f"{p}: {exc}") from exc


def _subject_from_root(root: str | Path) -> tuple[str, int]:
    """Recompute the candidate tree digest (same exclusions as the gate runner)."""
    base = Path(root).resolve()
    skip_prefix = ("evidence/", "release/", "plugin-dist/", "gpt-upgrade-")
    skip_exact = {"DELIVERY-MANIFEST.json", "AMBP/r11/FULL-SCOPE-ACCEPTANCE.json",
                  "AMBP/r12/FULL-SCOPE-ACCEPTANCE.json", "AMBP/r12/SELF-CHECK-REPORT.md",
                  "AMBP/r14/FULL-SCOPE-ACCEPTANCE.json", "AMBP/r14/SELF-CHECK-REPORT.md",
                  "MANIFEST.json", "REVIEW-BRIEF.json", "snapshot-MANIFEST.json",
                  "core/release-pin.json", "core/ledger-pin.json"}
    entries = []
    for p in base.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(base).as_posix()
        if ".git" in p.parts or "__pycache__" in p.parts or p.suffix == ".pyc":
            continue
        if rel.startswith(skip_prefix) or rel in skip_exact:
            continue
        entries.append({"path": rel, "bytes": p.stat().st_size,
                        "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
    entries.sort(key=lambda e: e["path"])
    return canonical_digest(entries), len(entries)


def validate_snapshot_manifest(root: str | Path) -> list[str]:
    """Validate a frozen FSAR snapshot root MANIFEST (rows, duplicates, coverage).

    Shared by evaluate_execution (AES context) and loop_audit.  Never skips rows
    because a marker was deleted: a missing/invalid MANIFEST is fail-closed.
    """
    root = Path(root)
    snap_man = root / "MANIFEST.json"
    if not snap_man.is_file():
        return ["SNAPSHOT_MANIFEST_MISSING"]
    try:
        sm_doc = json.loads(snap_man.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return ["SNAPSHOT_MANIFEST_INVALID"]
    if not isinstance(sm_doc, dict) or sm_doc.get("kind") != "AES_FSAR_FROZEN_SNAPSHOT" \
            or not isinstance(sm_doc.get("files"), list):
        return ["SNAPSHOT_MANIFEST_INVALID"]
    errors: list[str] = []
    stored = sm_doc.get("snapshot_digest")
    actual_snap = canonical_digest({k: v for k, v in sm_doc.items() if k != "snapshot_digest"})
    if not _text(stored) or stored != actual_snap:
        errors.append("SNAPSHOT_DIGEST_MISMATCH")
    bad_rows = 0
    row_paths: list[str] = []
    root_res = root.resolve()
    for rw in sm_doc.get("files") or []:
        if not isinstance(rw, dict):
            bad_rows += 1
            continue
        rel = str(rw.get("path", ""))
        row_paths.append(rel)
        try:
            relp = Path(rel)
            safe = bool(rel) and not relp.is_absolute() and ".." not in relp.parts
            fp = (root / relp)
            ok_f = False
            if safe and fp.is_file():
                fr = fp.resolve()
                inside = fr != root_res and root_res in fr.parents
                ok_f = (inside and fp.stat().st_size == rw.get("bytes")
                        and hashlib.sha256(fp.read_bytes()).hexdigest() == rw.get("sha256"))
        except Exception:  # noqa: BLE001
            ok_f = False
        if not ok_f:
            bad_rows += 1
    if bad_rows:
        errors.append("SNAPSHOT_MANIFEST_ROWS_INVALID")
    harness_names = {"MANIFEST.json", "REVIEW-BRIEF.json", "snapshot-MANIFEST.json"}
    actual_paths: set[str] = set()
    try:
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            d = Path(dirpath)
            rel_dir = d.relative_to(root)
            if ".git" in rel_dir.parts:
                dirnames[:] = []
                continue
            keep: list[str] = []
            for dn in dirnames:
                if dn == ".git":
                    continue
                dp = d / dn
                try:
                    is_link = dp.is_symlink() or bool(
                        getattr(dp, "is_junction", lambda: False)())
                except OSError:
                    is_link = True
                if is_link:
                    # rglob does not descend symlink/junction directories; an
                    # attacker could hide unpinned payloads there.
                    errors.append("SNAPSHOT_SYMLINK_PRESENT")
                    continue
                keep.append(dn)
            dirnames[:] = keep
            for fn in filenames:
                fp = d / fn
                rel = fp.relative_to(root).as_posix()
                try:
                    is_link = fp.is_symlink()
                except OSError:
                    is_link = True
                if is_link:
                    errors.append("SNAPSHOT_SYMLINK_PRESENT")
                    continue
                if "__pycache__" in Path(rel).parts or fp.suffix == ".pyc":
                    # Python can load unchecked-hash .pyc even under -B; any
                    # bytecode in an immutable snapshot is rejected.
                    errors.append("SNAPSHOT_PYCACHE_PRESENT")
                    continue
                if d == root and fn in harness_names:
                    continue
                actual_paths.add(rel)
    except OSError:
        errors.append("SNAPSHOT_COVERAGE_UNREADABLE")
    if len(row_paths) != len(set(row_paths)):
        errors.append("SNAPSHOT_MANIFEST_DUPLICATE_ROWS")
    if set(row_paths) != actual_paths:
        errors.append("SNAPSHOT_MANIFEST_COVERAGE_MISMATCH")
    return sorted(set(errors))


def _is_governance_ref(ref: str) -> bool:
    p = str(ref).split("#", 1)[0].replace("\\", "/")
    return p in (
        "AMBP/OWNER-AUTHORIZATION-2026-12-22-r14.md",
        "AMBP/OWNER-AUTHORIZATION-2026-12-23-r14.md",
        "AMBP/OWNER-AUTHORIZATION-2026-12-23-r14-construction.md",
        "AMBP/r16/OWNER-AUTHORIZATION-2026-12-24-r16.md",
        "AMBP/r17/OWNER-AUTHORIZATION-2026-12-25-r17.md",
        "AMBP/r19/OWNER-AUTHORIZATION-2026-12-26.md",
        "AMBP/r20/OWNER-AUTHORIZATION-2026-12-26.md",
        "evidence/r21/AMBP/r21/OWNER-AUTHORIZATION-2026-12-27.md",
        "evidence/r22/AMBP/r22/OWNER-AUTHORIZATION-2026-12-27.md",
        "evidence/r21/AMBP/r21/governance/CR-REGISTER.tsv",
        "evidence/r22/AMBP/r22/governance/CR-REGISTER.tsv",
        "AMBP/governance/CR-REGISTER.md",
        "AMBP/governance/CR-REGISTER.tsv",
        "AMBP/r16/governance/CR-REGISTER.md",
        "AMBP/r16/governance/CR-REGISTER.tsv",
        "AMBP/r17/governance/R17-CHANGE-REQUESTS.tsv",
        "AMBP/r19/governance/R19-CHANGE-REQUESTS.tsv",
        "AMBP/r19/governance/CR-REGISTER.tsv",
    )


_GOV_CONTENT = re.compile(
    r"CR-AES-029|CR-V1-|OWNER-AUTHORIZATION-2026-12-2[23]-r14|"
    r"OWNER-AUTHORIZATION-2026-12-25-r17|OWNER-AUTHORIZATION-2026-12-26|"
    r"OWNER-AUTHORIZATION-2026-12-27|OWNER_DIRECT_INSTRUCTION|Owner\s*授權|"
    r"Owner\s+direct\s+instruction|Authority\s+class:\s*\**\s*OWNER"
)


def _authority_file(root: str | Path | None, ref, expected_sha: str | None = None,
                    *, require_sha: bool = False, governance_only: bool = False) -> list[str]:
    """Resolve an authority/CR file under root; never accept a self-asserted token."""
    if not _text(ref):
        return ["AUTHORITY_REF_MISSING"]
    if root is None:
        return ["AUTHORITY_ROOT_REQUIRED"]
    p = Path(ref)
    if p.is_absolute() or ".." in p.parts:
        return ["UNSAFE_AUTHORITY_REF"]
    root = Path(root).resolve()
    target = (root / p).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        return ["UNSAFE_AUTHORITY_REF"]
    if not target.is_file():
        return ["AUTHORITY_FILE_MISSING"]
    if governance_only:
        if not _is_governance_ref(str(ref)):
            return ["AUTHORITY_PATH_NOT_APPROVED"]
        try:
            if not _GOV_CONTENT.search(target.read_text(encoding="utf-8", errors="replace")):
                return ["AUTHORITY_CONTENT_INVALID"]
        except OSError:
            return ["AUTHORITY_CONTENT_INVALID"]
    if require_sha and not HEX64.match(str(expected_sha or "")):
        return ["AUTHORITY_SHA_MISSING"]
    if expected_sha:
        if not HEX64.match(str(expected_sha)) or _sha256_bytes(target.read_bytes()) != expected_sha:
            return ["AUTHORITY_SHA_MISMATCH"]
    return []


def digest_without(obj: dict, key: str) -> str:
    return canonical_digest({k: v for k, v in obj.items() if k != key})


def scope_digest(scope: dict) -> str:
    return digest_without(scope, "contract_digest")


def oracle_digest(oracle: dict) -> str:
    return digest_without(oracle, "contract_digest")


def ledger_digest(ledger: dict) -> str:
    return digest_without(ledger, "ledger_digest")


def review_digest(review: dict) -> str:
    return digest_without(review, "review_digest")


def seal(obj: dict, key: str = "contract_digest") -> dict:
    out = dict(obj)
    out[key] = digest_without(out, key)
    return out


def _check_metrics(spec: dict, measured: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(spec, dict):
        return ["METRIC_SPEC_INVALID"]
    if not isinstance(measured, dict):
        return ["MEASUREMENT_MISSING"]
    for name, rule in spec.items():
        if not isinstance(rule, dict):
            errors.append(f"METRIC_RULE_INVALID:{name}")
            continue
        row = measured.get(name)
        if not isinstance(row, dict):
            errors.append(f"METRIC_NOT_MEASURED:{name}")
            continue
        value, unit = row.get("value"), row.get("unit")
        rv = rule.get("value")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            errors.append(f"METRIC_NOT_NUMERIC:{name}")
            continue
        if unit != rule.get("unit"):
            errors.append(f"METRIC_UNIT_MISMATCH:{name}")
        op = rule.get("op")
        ok = False
        if op == ">=":
            ok = value >= rv
        elif op == ">":
            ok = value > rv
        elif op == "<=":
            ok = value <= rv
        elif op == "<":
            ok = value < rv
        elif op == "==":
            ok = value == rv
        elif op == "in":
            ok = value in (rv if isinstance(rv, list) else [])
        else:
            errors.append(f"METRIC_OP_UNSUPPORTED:{name}:{op}")
            continue
        if not ok:
            errors.append(f"METRIC_NOT_MET:{name}")
    return errors


def _validate_metric_spec(spec) -> list[str]:
    errors: list[str] = []
    if spec is None:
        return errors
    if not isinstance(spec, dict):
        return ["METRIC_SPEC_INVALID"]
    for name, rule in spec.items():
        if not isinstance(rule, dict):
            errors.append(f"METRIC_RULE_INVALID:{name}")
            continue
        if rule.get("op") not in (">=", ">", "<=", "<", "==", "in"):
            errors.append(f"METRIC_OP_UNSUPPORTED:{name}:{rule.get('op')}")
        if not _text(rule.get("unit")):
            errors.append(f"METRIC_UNIT_MISSING:{name}")
        value = rule.get("value")
        if rule.get("op") != "in" and (isinstance(value, bool) or not isinstance(value, (int, float))
                                       or not math.isfinite(value)):
            errors.append(f"METRIC_VALUE_INVALID:{name}")
        if rule.get("op") == "in" and not isinstance(value, list):
            errors.append(f"METRIC_SET_INVALID:{name}")
    return errors


def commit_bundle_digest(bundle: dict) -> str:
    return canonical_digest(bundle)


def register_evidence(state_path: str | Path, bundle: dict, *,
                      runner_path: str | Path, root: str | Path) -> dict:
    """Persist a trusted full-scope evidence digest for Mission verification."""
    from . import control_ledger as ledger
    if not isinstance(bundle, dict) or not all(
            isinstance(bundle.get(k), dict) for k in ("contract", "oracle", "ledger", "review", "binding")):
        raise AESError("FULL_SCOPE_BUNDLE_INVALID", "bundle 缺少 contract/oracle/ledger/review/binding")
    rp = Path(runner_path)
    if not rp.is_file():
        raise AESError("TRUSTED_RUNNER_MISSING", f"缺少 runner: {rp}")
    result = evaluate_execution(bundle["contract"], bundle["oracle"], bundle["ledger"],
                                bundle["review"], bundle["binding"], root=root, require_review=True)
    if not result.get("ok"):
        raise AESError("TRUSTED_EVIDENCE_REJECTED", ";".join(result.get("errors", [])))
    b = bundle["binding"]
    bundle_digest = commit_bundle_digest(bundle)
    row = {
        "mission_id": b["mission_id"], "bundle_digest": bundle_digest,
        "scope_digest": b["scope_digest"], "oracle_digest": b["oracle_digest"],
        "ledger_digest": bundle["ledger"].get("ledger_digest"),
        "subject_digest": b["subject_digest"], "build_digest": b["build_digest"],
        "plan_digest": b["plan_digest"], "plan_revision": b["plan_revision"],
        "runner": "scripts/full_scope_gate.py", "runner_sha256": _sha256_bytes(rp.read_bytes()),
        "receipt_json": json.dumps({"result": result, "binding": b}, ensure_ascii=False, sort_keys=True),
        "created_at": json.loads(json.dumps(__import__("datetime").datetime.now(__import__("datetime").timezone.utc)
                                             .strftime("%Y-%m-%dT%H:%M:%SZ"))),
    }
    with ledger.tx(state_path) as con:
        con.execute(
            "INSERT INTO full_scope_evidence(mission_id,bundle_digest,scope_digest,oracle_digest,"
            "ledger_digest,subject_digest,build_digest,plan_digest,plan_revision,runner,"
            "runner_sha256,receipt_json,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(mission_id,bundle_digest) DO UPDATE SET receipt_json=excluded.receipt_json,"
            "created_at=excluded.created_at",
            (row["mission_id"], row["bundle_digest"], row["scope_digest"], row["oracle_digest"],
             row["ledger_digest"], row["subject_digest"], row["build_digest"], row["plan_digest"],
             row["plan_revision"], row["runner"], row["runner_sha256"], row["receipt_json"], row["created_at"]))
    return {"ok": True, "kind": "FULL_SCOPE_EVIDENCE_REGISTERED", **row}


def validate_scope_contract(scope: dict, *, root: str | Path | None = None) -> list[str]:
    errors: list[str] = []
    if not isinstance(scope, dict):
        return ["SCOPE_NOT_OBJECT"]
    if scope.get("schema_version") not in (1, 2) or scope.get("kind") != "AES_FULL_SCOPE_CONTRACT":
        errors.append("SCOPE_SCHEMA_INVALID")
    for key in ("mission_id", "source_manifest_ref", "owner_authority_ref", "claim_ceiling"):
        if not _text(scope.get(key)):
            errors.append(f"SCOPE_FIELD_MISSING:{key}")
    if scope.get("schema_version") == 2:
        for skey in ("owner_authority_sha256", "source_manifest_sha256"):
            if not HEX64.match(str(scope.get(skey) or "")):
                errors.append(f"SCOPE_SHA_MISSING:{skey}")
        if not HEX64.match(str(scope.get("parent_scope_digest") or "")):
            errors.append("PARENT_SCOPE_DIGEST_MISSING")
        if root is not None:
            errors.extend(_authority_file(root, scope.get("owner_authority_ref"),
                                          scope.get("owner_authority_sha256"),
                                          require_sha=True, governance_only=True))
            errors.extend(_authority_file(root, scope.get("source_manifest_ref"),
                                          scope.get("source_manifest_sha256"), require_sha=True))
    if isinstance(scope.get("scope_revision"), bool) or not isinstance(scope.get("scope_revision"), int) \
            or scope.get("scope_revision", 0) < 1:
        errors.append("SCOPE_REVISION_INVALID")
    additive_round = _scope_round(scope)
    if scope.get("schema_version") == 2 and additive_round \
            and scope.get("intent_binding_required") is not True:
        errors.append("INTENT_SCOPE_BINDING_REQUIRED")
    if (scope.get("intent_binding_required") is True or scope.get("intent_ledger_digest")
            or (scope.get("schema_version") == 2 and additive_round)):
        if not HEX64.match(str(scope.get("intent_ledger_digest") or "")):
            errors.append("INTENT_SCOPE_LEDGER_DIGEST_INVALID")
        if not _text(scope.get("intent_projection_id")):
            errors.append("INTENT_SCOPE_PROJECTION_ID_MISSING")
        if not _text(scope.get("intent_projection_text")):
            errors.append("INTENT_SCOPE_PROJECTION_TEXT_MISSING")
        atoms = scope.get("intent_active_atoms")
        if not _nonempty_list(atoms):
            errors.append("INTENT_SCOPE_ACTIVE_ATOMS_MISSING")
    outcomes = scope.get("outcomes")
    if not isinstance(outcomes, list) or not outcomes:
        return sorted(set(errors + ["EMPTY_OUTCOME_UNIVERSE"]))
    seen, required_ids, required_cases, excluded_cases = set(), set(), set(), set()
    for row in outcomes:
        if not isinstance(row, dict):
            errors.append("OUTCOME_INVALID")
            continue
        oid = row.get("id")
        if not _text(oid) or oid in seen:
            errors.append(f"OUTCOME_ID_INVALID:{oid}")
            continue
        seen.add(oid)
        if row.get("necessity") not in NECESSITIES:
            errors.append(f"OUTCOME_NECESSITY_INVALID:{oid}")
        if not _text(row.get("statement")):
            errors.append(f"OUTCOME_STATEMENT_MISSING:{oid}")
        if row.get("necessity") == "REQUIRED":
            required_ids.add(oid)
            if not _nonempty_list(row.get("source_refs")):
                errors.append(f"OUTCOME_SOURCE_REFS_MISSING:{oid}")
            cases = row.get("cases")
            if not _nonempty_list(cases) or len(set(cases)) != len(cases):
                errors.append(f"OUTCOME_CASES_INVALID:{oid}")
            else:
                overlap = required_cases.intersection(cases)
                if overlap:
                    errors.append(f"DUPLICATE_REQUIRED_CASE:{sorted(overlap)[0]}")
                required_cases.update(cases)
            if row.get("inherited_from_revision") and not _text(row.get("inheritance_evidence_ref")):
                errors.append(f"INHERITANCE_EVIDENCE_MISSING:{oid}")
            if scope.get("schema_version") == 2:
                if not _nonempty_list(row.get("task_ids")):
                    errors.append(f"OUTCOME_TASK_IDS_MISSING:{oid}")
                if not _nonempty_list(row.get("capability_ids")):
                    errors.append(f"OUTCOME_CAPABILITY_IDS_INVALID:{oid}")
                if not _text(row.get("priority")):
                    errors.append(f"OUTCOME_PRIORITY_MISSING:{oid}")
                if row.get("acceptance_kind") not in EVIDENCE_KINDS:
                    errors.append(f"OUTCOME_ACCEPTANCE_KIND_INVALID:{oid}")
                if not _text(row.get("oracle_env")):
                    errors.append(f"OUTCOME_ORACLE_ENV_MISSING:{oid}")
        else:
            if not _text(row.get("owner_decision_ref")):
                errors.append(f"OWNER_DECISION_REQUIRED:{oid}")
    exclusions = scope.get("authorized_exclusions") or []
    if not isinstance(exclusions, list):
        errors.append("AUTHORIZED_EXCLUSIONS_INVALID")
        exclusions = []
    for row in exclusions:
        if not isinstance(row, dict) or not _text(row.get("case_id")) or not _text(row.get("owner_authority_ref")):
            errors.append("AUTHORIZED_EXCLUSION_INVALID")
            continue
        cid = row["case_id"]
        if scope.get("schema_version") == 2:
            if not HEX64.match(str(row.get("owner_authority_sha256") or "")):
                errors.append(f"AUTHORIZED_EXCLUSION_AUTH_INVALID:{cid}")
            elif root is not None:
                errors.extend(f"AUTHORIZED_EXCLUSION_AUTH_INVALID:{cid}:{e}" for e in
                              _authority_file(root, row.get("owner_authority_ref"),
                                              row.get("owner_authority_sha256"),
                                              require_sha=True, governance_only=True))
        if cid in excluded_cases:
            errors.append(f"AUTHORIZED_EXCLUSION_DUPLICATE:{cid}")
        excluded_cases.add(cid)
        if cid in required_cases:
            errors.append(f"REQUIRED_CASE_CANNOT_BE_EXCLUDED:{cid}")
    if not required_cases:
        errors.append("EMPTY_REQUIRED_CASES")
    changes_list = scope.get("authorized_scope_changes")
    if changes_list is not None:
        if not isinstance(changes_list, list):
            errors.append("AUTHORIZED_SCOPE_CHANGES_INVALID")
        else:
            for ci, ch in enumerate(changes_list):
                if not isinstance(ch, dict) or not _text(ch.get("outcome_id")) \
                        or ch.get("change") not in ("REMOVED", "OPTIONALIZED", "REVISED"):
                    errors.append(f"AUTHORIZED_SCOPE_CHANGE_INVALID:{ci}")
                    continue
                if scope.get("schema_version") == 2:
                    cid = ch["outcome_id"]
                    for refk, shak, label in (
                            ("owner_authority_ref", "owner_authority_sha256", "AUTH"),
                            ("change_ref", "change_ref_sha256", "CR")):
                        if not _text(ch.get(refk)) or not HEX64.match(str(ch.get(shak) or "")):
                            errors.append(f"SCOPE_CHANGE_{label}_INVALID:{cid}")
                        elif root is not None:
                            errors.extend(f"SCOPE_CHANGE_{label}_INVALID:{cid}:{e}" for e in
                                          _authority_file(root, ch.get(refk), ch.get(shak),
                                                          require_sha=True, governance_only=True))
    inherited = scope.get("inherited_outcomes")
    if inherited is not None:
        if not isinstance(inherited, list):
            errors.append("INHERITED_OUTCOMES_INVALID")
            inherited = []
        inherited_ids, inherited_cases = set(), set()
        for row in inherited:
            if not isinstance(row, dict) or not _text(row.get("id")):
                errors.append("INHERITED_OUTCOME_INVALID")
                continue
            iid = row["id"]
            if iid in seen or iid in inherited_ids:
                errors.append(f"INHERITED_OUTCOME_DUPLICATE:{iid}")
            inherited_ids.add(iid)
            if not _nonempty_list(row.get("source_refs")) or not _nonempty_list(row.get("cases")):
                errors.append(f"INHERITED_OUTCOME_MAPPING_MISSING:{iid}")
            if not _text(row.get("parent_revision")) or not _text(row.get("parent_bundle_digest")):
                errors.append(f"INHERITED_OUTCOME_LINEAGE_MISSING:{iid}")
            elif not HEX64.match(str(row.get("parent_bundle_digest"))):
                errors.append(f"INHERITED_BUNDLE_DIGEST_INVALID:{iid}")
            if not _text(row.get("parent_evidence_ref")):
                errors.append(f"INHERITED_OUTCOME_EVIDENCE_MISSING:{iid}")
            inherited_cases.update(row.get("cases") or [])
            if inherited_cases.intersection(required_cases):
                errors.append(f"INHERITED_ACTIVE_CASE_OVERLAP:{iid}")
        if scope.get("committed_outcome_count") != len(required_ids | inherited_ids):
            errors.append("COMMITTED_OUTCOME_COUNT_MISMATCH")
    elif scope.get("schema_version") == 2:
        errors.append("INHERITED_OUTCOMES_MISSING")
    if scope.get("contract_digest") is not None and scope.get("contract_digest") != scope_digest(scope):
        errors.append("SCOPE_CONTRACT_DIGEST_MISMATCH")
    return sorted(set(errors))


def validate_oracle_lock(oracle: dict, scope: dict | None = None) -> list[str]:
    errors: list[str] = []
    if not isinstance(oracle, dict):
        return ["ORACLE_NOT_OBJECT"]
    if oracle.get("schema_version") != 1 or oracle.get("kind") != "AES_ORACLE_LOCK":
        errors.append("ORACLE_SCHEMA_INVALID")
    for key in ("mission_id", "owner_authority_ref", "scope_digest"):
        if not _text(oracle.get(key)):
            errors.append(f"ORACLE_FIELD_MISSING:{key}")
    if scope is not None:
        errors.extend(validate_scope_contract(scope))
        if oracle.get("mission_id") != scope.get("mission_id"):
            errors.append("ORACLE_MISSION_MISMATCH")
        if oracle.get("scope_digest") != scope_digest(scope):
            errors.append("ORACLE_SCOPE_MISMATCH")
        required = {o["id"]: o for o in scope.get("outcomes", [])
                    if isinstance(o, dict) and o.get("necessity") == "REQUIRED"}
        want_cases = {c for o in required.values() for c in o.get("cases", [])}
    else:
        required, want_cases = {}, None
    rows = oracle.get("cases")
    if not isinstance(rows, list) or not rows:
        errors.append("ORACLE_CASES_MISSING")
        return sorted(set(errors))
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            errors.append("ORACLE_CASE_INVALID")
            continue
        cid = row.get("id")
        if not _text(cid) or cid in seen:
            errors.append(f"ORACLE_CASE_ID_INVALID:{cid}")
            continue
        seen.add(cid)
        if row.get("kind") not in EVIDENCE_KINDS:
            errors.append(f"ORACLE_EVIDENCE_KIND_INVALID:{cid}")
        if not _text(row.get("assertion_id")):
            errors.append(f"ORACLE_ASSERTION_MISSING:{cid}")
        if not _text(row.get("outcome_id")):
            errors.append(f"ORACLE_OUTCOME_MISSING:{cid}")
        if required and row.get("outcome_id") not in required:
            errors.append(f"ORACLE_OUTCOME_UNKNOWN:{cid}")
        if required and row.get("outcome_id") in required:
            if cid not in (required[row["outcome_id"]].get("cases") or []):
                errors.append(f"ORACLE_CASE_OUTCOME_MISMATCH:{cid}")
        errors.extend(f"{cid}:{e}" for e in _validate_metric_spec(row.get("metrics")))
    if scope is not None:
        for oid, o in required.items():
            for cid in o.get("cases") or []:
                match = next((r for r in rows if isinstance(r, dict) and r.get("id") == cid), None)
                if match is not None and match.get("outcome_id") != oid:
                    errors.append(f"ORACLE_CASE_OUTCOME_MISMATCH:{cid}")
    if want_cases is not None and seen != want_cases:
        missing = sorted(want_cases - seen)
        extra = sorted(seen - want_cases)
        if missing:
            errors.append(f"ORACLE_CASE_SET_MISSING:{missing[0]}")
        if extra:
            errors.append(f"ORACLE_CASE_SET_EXTRA:{extra[0]}")
    if oracle.get("contract_digest") is not None and oracle.get("contract_digest") != oracle_digest(oracle):
        errors.append("ORACLE_CONTRACT_DIGEST_MISMATCH")
    return sorted(set(errors))


def check_scope_preservation(parent: dict, child: dict, *, root: str | Path | None = None) -> dict:
    """Reject silent removal/optionalisation of parent REQUIRED outcomes."""
    # The parent is an immutable historical baseline; its authority/source
    # hashes refer to that revision's bytes, so validate its structural shape
    # without re-resolving current root files.  The child is validated fully
    # against the current root.
    errors = validate_scope_contract(parent) + validate_scope_contract(child, root=root)
    if errors:
        return {"ok": False, "errors": sorted(set(errors)), "checked": 0}
    if parent.get("schema_version") == 2:
        if child.get("parent_scope_digest") != scope_digest(parent):
            errors.append("PARENT_SCOPE_DIGEST_MISMATCH")
        if child.get("scope_revision") != parent.get("scope_revision", 0) + 1:
            errors.append("SCOPE_REVISION_NOT_INCREMENTAL")
    v2 = child.get("schema_version") == 2

    def _change_errors(prefix: str, oid: str, ch) -> list[str]:
        out = []
        if not isinstance(ch, dict) or not _text(ch.get("owner_authority_ref")) \
                or not _text(ch.get("change_ref")):
            out.append(prefix)
            return out
        if v2 or root is not None:
            out.extend(f"SCOPE_CHANGE_AUTH:{oid}:{e}" for e in
                       _authority_file(root, ch.get("owner_authority_ref"),
                                       ch.get("owner_authority_sha256"),
                                       require_sha=True, governance_only=True))
            out.extend(f"SCOPE_CHANGE_CR:{oid}:{e}" for e in
                       _authority_file(root, ch.get("change_ref"),
                                       ch.get("change_ref_sha256"),
                                       require_sha=True, governance_only=True))
        return out

    changes = {(c.get("outcome_id"), c.get("change")): c
               for c in (child.get("authorized_scope_changes") or [])
               if isinstance(c, dict)}
    child_map = {o["id"]: o for o in child["outcomes"]}
    for inh in (child.get("inherited_outcomes") or []):
        if isinstance(inh, dict) and _text(inh.get("id")) and inh["id"] not in child_map:
            child_map[inh["id"]] = {"id": inh["id"], "necessity": "REQUIRED",
                                    "cases": inh.get("cases") or [],
                                    "_inherited_preserved": True}
    checked = 0
    for p in parent["outcomes"]:
        if p.get("necessity") != "REQUIRED":
            continue
        checked += 1
        c = child_map.get(p["id"])
        if c is None:
            ch = changes.get((p["id"], "REMOVED"))
            errors.extend(_change_errors(f"SCOPE_OUTCOME_REMOVED:{p['id']}", p["id"], ch))
            continue
        if c.get("_inherited_preserved"):
            if not set(p.get("cases", [])).issubset(set(c.get("cases") or [])):
                errors.append(f"SCOPE_CASES_REMOVED:{p['id']}")
            continue
        if c.get("necessity") != "REQUIRED":
            ch = changes.get((p["id"], "OPTIONALIZED"))
            errors.extend(_change_errors(f"SCOPE_REQUIRED_OPTIONALIZED:{p['id']}", p["id"], ch))
        if c.get("statement") != p.get("statement"):
            ch = changes.get((p["id"], "REVISED"))
            errors.extend(_change_errors(f"SCOPE_STATEMENT_CHANGED:{p['id']}", p["id"], ch))
        if not set(p.get("cases", [])).issubset(set(c.get("cases", []))):
            ch = changes.get((p["id"], "REVISED"))
            errors.extend(_change_errors(f"SCOPE_CASES_REMOVED:{p['id']}", p["id"], ch))
    return {"ok": not errors, "errors": sorted(set(errors)), "checked": checked}


def _metric_strength(rule: dict):
    op, val = rule.get("op"), rule.get("value")
    if op in (">=", ">"):
        return ("lower", float(val) + (1e-12 if op == ">" else 0.0))
    if op in ("<=", "<"):
        return ("upper", float(val) - (1e-12 if op == "<" else 0.0))
    return ("equal", val)


def compare_oracle_locks(authoritative: dict, candidate: dict,
                         *, authorized_change_ref: str | None = None,
                         authority_root: str | Path | None = None,
                         change_ref_sha256: str | None = None) -> dict:
    """Detect a weaker downstream oracle.  Opaque/domain values stay opaque."""
    errors = validate_oracle_lock(authoritative) + validate_oracle_lock(candidate)
    if errors:
        return {"ok": False, "errors": sorted(set(errors)), "downgraded": []}
    auth = {r["id"]: r for r in authoritative["cases"]}
    cand = {r["id"]: r for r in candidate["cases"]}
    downgraded: list[str] = []
    if set(auth) != set(cand):
        errors.append("ORACLE_CASE_UNIVERSE_CHANGED")
    for cid, a in auth.items():
        c = cand.get(cid)
        if c is None:
            downgraded.append(cid)
            continue
        if a.get("kind") != c.get("kind") or a.get("assertion_id") != c.get("assertion_id"):
            downgraded.append(cid)
            continue
        if a.get("metrics"):
            cmetrics = c.get("metrics") or {}
            for name, ar in a["metrics"].items():
                cr = cmetrics.get(name)
                if not isinstance(cr, dict):
                    downgraded.append(f"{cid}:{name}")
                    continue
                if ar.get("unit") != cr.get("unit"):
                    downgraded.append(f"{cid}:{name}")
                    continue
                at, av = _metric_strength(ar)
                ct, cv = _metric_strength(cr)
                if at != ct:
                    downgraded.append(f"{cid}:{name}")
                    continue
                weaker = (at == "lower" and (isinstance(av, float) and cv < av)) or \
                         (at == "upper" and cv > av) or (at == "equal" and cv != av)
                if weaker:
                    downgraded.append(f"{cid}:{name}")
        elif a.get("expected") is not None and c.get("expected") != a.get("expected"):
            downgraded.append(cid)
    if downgraded:
        if not _text(authorized_change_ref):
            errors.append("ORACLE_DOWNGRADE_DENIED")
        else:
            auth_errors = _authority_file(authority_root, authorized_change_ref,
                                          change_ref_sha256, require_sha=True,
                                          governance_only=True)
            errors.extend(f"ORACLE_CHANGE_AUTH:{e}" for e in auth_errors)
    return {"ok": not errors and (not downgraded or (bool(_text(authorized_change_ref))
                                                     and not any(e.startswith("ORACLE_CHANGE_AUTH:")
                                                                 for e in errors))),
            "errors": sorted(set(errors)), "downgraded": sorted(set(downgraded)),
            "authorized_change_ref": authorized_change_ref}


def _safe_raw(root: Path, ref: str, expected_sha: str) -> list[str]:
    errors: list[str] = []
    if not _text(ref) or not HEX64.match(str(expected_sha or "")):
        return ["RAW_REF_INVALID"]
    p = Path(ref)
    if p.is_absolute() or ".." in p.parts:
        return ["UNSAFE_RAW_REF"]
    target = (root / p).resolve()
    try:
        target.relative_to(root.resolve())
    except ValueError:
        return ["UNSAFE_RAW_REF"]
    if not target.is_file():
        return ["RAW_REF_MISSING"]
    if _sha256_bytes(target.read_bytes()) != expected_sha:
        errors.append("RAW_HASH_MISMATCH")
    return errors


def _validate_r19_sources_execution(root: Path, src_doc: dict, scope: dict,
                                    oracle: dict, *, round_tag: str = "r19") -> list[str]:
    """Validate the r19 source manifest and its active/inherited split.

    r19 carries the completed 159-requirement universe.  REQ-AES-131..159 are
    the 29 active outcomes; REQ-AES-001..130 are inherited lineage frozen from
    the r16 baseline.  This is deliberately separate from the legacy r14
    130/106/24 layout so historical checks keep their original strictness.
    """
    errors: list[str] = []
    round_dir = root / "AMBP" / round_tag
    src_path = round_dir / "sources.json"
    if not src_path.is_file():
        return ["SOURCE_MANIFEST_INVALID"]
    if scope.get("source_manifest_ref") != f"AMBP/{round_tag}/sources.json":
        errors.append("SOURCE_MANIFEST_REF_INVALID")
    if hashlib.sha256(src_path.read_bytes()).hexdigest() != str(
            scope.get("source_manifest_sha256") or ""):
        errors.append("PINNED_SOURCES_SHA_MISMATCH")
    if src_doc.get("revision") != ADDITIVE_REVISIONS.get(round_tag):
        errors.append("R19_SOURCE_REVISION_INVALID")
    reqs = [r for r in src_doc.get("requirements") or []
            if isinstance(r, dict) and _text(r.get("id"))]
    cases_decl = src_doc.get("acceptance_cases")
    if len(reqs) != 159 or not isinstance(cases_decl, list) or len(cases_decl) != 315:
        errors.append("R19_SOURCE_COUNT_INVALID")
    req_ids = [r["id"] for r in reqs]
    expected_all = [f"REQ-AES-{i:03d}" for i in range(1, 160)]
    if sorted(req_ids) != expected_all:
        errors.append("R19_SOURCE_REQUIREMENT_IDS_INVALID")
    text_by_req = {r["id"]: r.get("text") for r in reqs}
    want_by_req: dict[str, set] = {}
    ver_map: dict[str, str] = {}
    if isinstance(cases_decl, list):
        for c in cases_decl:
            if not isinstance(c, dict) or not _text(c.get("id")):
                continue
            for rq in str(c.get("requirement") or "").split(","):
                rq = rq.strip()
                if rq:
                    want_by_req.setdefault(rq, set()).add(c["id"])
            if _text(c.get("verification")):
                ver_map[c["id"]] = str(c["verification"]).strip()
    active_map = {o.get("id"): o for o in scope.get("outcomes") or []
                  if isinstance(o, dict)}
    inherited_rows = [o for o in scope.get("inherited_outcomes") or []
                      if isinstance(o, dict)]
    inherited_map = {o.get("id"): o for o in inherited_rows}
    want_active = {f"OUT-REQ-AES-{i}" for i in range(131, 160)}
    want_inherited = {f"OUT-REQ-AES-{i:03d}" for i in range(1, 131)}
    if set(active_map) != want_active \
            or any(active_map[oid].get("necessity") != "REQUIRED" for oid in want_active):
        errors.append("R19_ACTIVE_OUTCOME_SET_INVALID")
    if set(inherited_map) != want_inherited:
        errors.append("R19_INHERITED_OUTCOME_SET_INVALID")
    if scope.get("committed_outcome_count") != 159:
        errors.append("R19_COMMITTED_OUTCOME_COUNT_INVALID")

    # r16 baseline is the frozen lineage for inherited outcomes.
    r16_scope_p = root / "AMBP/r16/full_scope/scope.json"
    r16_scope = None
    if r16_scope_p.is_file():
        try:
            r16_scope = json.loads(r16_scope_p.read_text(encoding="utf-8-sig"))
        except Exception:  # noqa: BLE001
            r16_scope = None
    r16_map: dict[str, dict] = {}
    if isinstance(r16_scope, dict):
        for o in (r16_scope.get("outcomes") or []) + (r16_scope.get("inherited_outcomes") or []):
            if isinstance(o, dict) and _text(o.get("id")):
                r16_map[o["id"]] = o
    r16_bundle_p = root / "AMBP/r16/bundle/bundle.json"
    r16_bundle_digest = ""
    if r16_bundle_p.is_file():
        try:
            r16_bundle_digest = str(json.loads(
                r16_bundle_p.read_text(encoding="utf-8-sig")).get("bundle_digest") or "")
        except Exception:  # noqa: BLE001
            r16_bundle_digest = ""
    if r16_scope is None or not r16_bundle_digest:
        errors.append("R19_INHERITED_BASELINE_MISSING")
    for oid in sorted(want_inherited):
        rid = oid[4:]
        row = inherited_map.get(oid)
        if not isinstance(row, dict):
            continue
        if set(row.get("cases") or []) != want_by_req.get(rid, set()):
            errors.append(f"R19_INHERITED_CASE_SET_MISMATCH:{oid}")
        base_row = r16_map.get(oid)
        if not isinstance(base_row, dict) \
                or set(row.get("cases") or []) != set(base_row.get("cases") or []):
            errors.append(f"R19_INHERITED_BASELINE_MISMATCH:{oid}")
        if row.get("parent_revision") != "2026.12.24-r16-fullstack-intent-fidelity-construction" \
                or row.get("parent_bundle_digest") != r16_bundle_digest \
                or row.get("parent_evidence_ref") != "AMBP/r16/full_scope/scope.json":
            errors.append(f"R19_INHERITED_LINEAGE_MISMATCH:{oid}")
    active_cases: set[str] = set()
    for oid in sorted(want_active):
        rid = oid[4:]
        row = active_map.get(oid)
        if not isinstance(row, dict):
            continue
        if _text(text_by_req.get(rid)) and row.get("statement") != text_by_req[rid]:
            errors.append(f"R19_SOURCE_OUTCOME_STATEMENT_MISMATCH:{rid}")
        if set(row.get("cases") or []) != want_by_req.get(rid, set()):
            errors.append(f"R19_SOURCE_CASE_SET_MISMATCH:{rid}")
        active_cases.update(row.get("cases") or [])
    oracle_rows = oracle.get("cases") if isinstance(oracle, dict) else []
    if not isinstance(oracle_rows, list) or {r.get("id") for r in oracle_rows
                                             if isinstance(r, dict)} != active_cases:
        errors.append("R19_ORACLE_ACTIVE_CASE_SET_MISMATCH")
    for oc_row in oracle_rows or []:
        if not isinstance(oc_row, dict):
            continue
        cid = oc_row.get("id")
        if cid not in active_cases:
            continue
        node = oc_row.get("test_node")
        want_node = ver_map.get(cid) or ""
        if want_node.startswith("planned:"):
            want_node = want_node[len("planned:"):]
        # r19 active oracle nodes are exact pytest function nodes, never a
        # weaker whole-file selector.
        if not _text(node) or "::" not in str(node) or node != want_node:
            errors.append(f"R19_ORACLE_TEST_NODE_MISMATCH:{cid}")
            continue
        if oc_row.get("assertion_id") != f"{node}#{cid}":
            errors.append(f"R19_ORACLE_ASSERTION_ID_MISMATCH:{cid}")
        if not (root / str(node).split("::", 1)[0]).is_file():
            errors.append(f"R19_ORACLE_TEST_NODE_FILE_MISSING:{cid}")
    return errors


def evaluate_execution(scope: dict, oracle: dict, ledger: dict, review: dict,
                       binding: dict, *, root: str | Path | None = None,
                       require_review: bool = True,
                       intent_ledger: dict | None = None) -> dict:
    """Validate actual evidence + full-scope review against frozen identities."""
    from .closure import validate_contract  # local import avoids cycle

    errors: list[str] = []
    errors.extend(validate_scope_contract(scope, root=root))
    errors.extend(validate_oracle_lock(oracle, scope))
    intent_required = bool(
        isinstance(scope, dict)
        and (scope.get("intent_binding_required") is True
             or scope.get("intent_ledger_digest"))
    )
    intent_validation = None
    if intent_required:
        intent_round = _scope_round(scope)
        intent_path = None
        if not isinstance(intent_ledger, dict) and root is not None:
            intent_path = (Path(root) / (f"AMBP/{intent_round}/evidence/INTENT-LEDGER.json"
                                         if intent_round else
                                         "AMBP/evidence/INTENT-LEDGER.json"))
            if intent_path.is_file():
                try:
                    intent_ledger = _read_json(intent_path)
                except Exception:  # noqa: BLE001
                    intent_ledger = None
        if not isinstance(intent_ledger, dict):
            errors.append("INTENT_LEDGER_MISSING")
        else:
            try:
                from .intent_binding_v1 import (resolve_intent_trust_context,
                                                validate_intent_ledger)
                if intent_round and root is not None:
                    # The additive repo context is authoritative; test/process env
                    # vars must not override the frozen AMBP evidence root.
                    ev_root = Path(root) / f"AMBP/{intent_round}/evidence"
                    pins_p = ev_root / "TRUSTED-PINS.json"
                    pins = (json.loads(pins_p.read_text(encoding="utf-8-sig"))
                            if pins_p.is_file() else None)
                else:
                    pins, ev_root = resolve_intent_trust_context(
                        ledger_path=intent_path, root=root)
                intent_validation = validate_intent_ledger(
                    intent_ledger, trusted_pins=pins, evidence_root=ev_root)
                if intent_validation["ledger_digest"] != str(
                        scope.get("intent_ledger_digest") or "").lower():
                    errors.append("INTENT_LEDGER_DIGEST_MISMATCH")
                projections = (intent_ledger.get("projections")
                               or intent_ledger.get("intent_projections") or [])
                pid = scope.get("intent_projection_id")
                proj = next((p for p in projections if isinstance(p, dict)
                             and (p.get("projection_id") or p.get("id")) == pid), None)
                if proj is None:
                    errors.append("INTENT_SCOPE_PROJECTION_UNKNOWN")
                else:
                    if proj.get("text") != scope.get("intent_projection_text"):
                        errors.append("INTENT_SCOPE_PROJECTION_TEXT_MISMATCH")
                all_covered = {
                    sid for p in projections if isinstance(p, dict)
                    for sid in (p.get("source_atom_ids") or [])
                }
                required_atoms = set(scope.get("intent_active_atoms") or [])
                if not required_atoms.issubset(all_covered):
                    errors.append("INTENT_ORPHAN_ACTIVE_ATOM")
                scope_atoms = set(scope.get("intent_active_atoms") or [])
                ledger_atoms = set(intent_validation.get("active_atom_ids") or [])
                if scope_atoms != ledger_atoms:
                    errors.append("INTENT_ACTIVE_ATOM_SET_MISMATCH")
            except Exception as exc:  # noqa: BLE001
                code = getattr(exc, "code", None) or type(exc).__name__
                errors.append(str(code))
    aes_ctx = (scope.get("mission_id") == "AES") or (
        root is not None and (Path(root) / "AMBP").is_dir())
    if aes_ctx:
        if scope.get("schema_version") != 2:
            errors.append("SCOPE_SCHEMA_DOWNGRADE")
        if scope.get("mission_id") != "AES":
            errors.append("MISSION_ID_MISMATCH")
        if root is None and scope.get("mission_id") == "AES":
            errors.append("AES_ROOT_REQUIRED")
    parent_scope_loaded = False
    parent_scope_rev_ok = False
    additive_round = _scope_round(scope)
    if root is not None and scope.get("schema_version") == 2:
        round_tag = additive_round or "r14"
        ob_path = Path(root) / f"evidence/{round_tag}/full-scope/oracle-baseline.json"
        if not ob_path.is_file():
            errors.append("ORACLE_BASELINE_MISSING")
        else:
            try:
                baseline_oracle = json.loads(ob_path.read_text(encoding="utf-8-sig"))
            except Exception:  # noqa: BLE001
                errors.append("ORACLE_BASELINE_INVALID")
            else:
                ocmp = compare_oracle_locks(baseline_oracle, oracle)
                if not ocmp.get("ok"):
                    errors.append("ORACLE_BASELINE_VIOLATION")
    if root is not None and scope.get("schema_version") == 2:
        round_tag = additive_round or "r14"
        pb_path = Path(root) / f"evidence/{round_tag}/full-scope/parent-scope-baseline.json"
        if not pb_path.is_file():
            errors.append("PARENT_SCOPE_BASELINE_MISSING")
        else:
            try:
                parent_scope = json.loads(pb_path.read_text(encoding="utf-8-sig"))
            except Exception:  # noqa: BLE001
                errors.append("PARENT_SCOPE_BASELINE_INVALID")
            else:
                pres = check_scope_preservation(parent_scope, scope, root=root)
                parent_scope_loaded = True
                parent_scope_rev_ok = (
                    pres.get("ok") is True
                    and scope.get("scope_revision") == parent_scope.get("scope_revision", 0) + 1
                )
                if not pres.get("ok"):
                    extra = list(pres.get("errors", []))
                    if additive_round == "r19" and scope.get("scope_revision") == 19 \
                            and parent_scope.get("scope_revision") == 17:
                        # r18 was the closure-only redistribution of the r17
                        # baseline; r19 is the first additive scope change
                        # (17 -> 19) and is explicitly revision-checked below.
                        extra = [e for e in extra if e != "SCOPE_REVISION_NOT_INCREMENTAL"]
                        if not extra and pres.get("checked", 0) > 0:
                            parent_scope_rev_ok = True
                    errors.extend(f"SCOPE_PRESERVATION:{e}" for e in extra)
                if additive_round:
                    if scope.get("scope_revision") != int(additive_round[1:]) \
                            or scope.get("parent_scope_digest") != scope_digest(parent_scope):
                        errors.append("SCOPE_REVISION_NOT_INCREMENTAL")
                elif scope.get("scope_revision") != parent_scope.get("scope_revision", 0) + 1:
                    errors.append("SCOPE_REVISION_NOT_INCREMENTAL")
        if additive_round:
            sm_path = Path(root) / f"AMBP/{additive_round}/sources.json"
        else:
            if scope.get("source_manifest_ref") != "AMBP/sources.json":
                errors.append("SOURCE_MANIFEST_REF_INVALID")
            sm_path = Path(root) / "AMBP/sources.json"
        src_doc = None
        if not sm_path.is_file():
            errors.append("SOURCE_MANIFEST_INVALID")
        else:
            try:
                src_doc = json.loads(sm_path.read_text(encoding="utf-8-sig"))
            except Exception:  # noqa: BLE001
                errors.append("SOURCE_MANIFEST_INVALID")
        if src_doc is not None and not (
                isinstance(src_doc, dict) and isinstance(src_doc.get("requirements"), list)
                and isinstance(src_doc.get("acceptance_cases"), list)
                and isinstance(src_doc.get("lineage"), dict)):
            errors.append("SOURCE_MANIFEST_SCHEMA_INVALID")
        if additive_round and isinstance(src_doc, dict) \
                and isinstance(src_doc.get("requirements"), list) \
                and isinstance(src_doc.get("acceptance_cases"), list) \
                and isinstance(src_doc.get("lineage"), dict):
            errors.extend(_validate_r19_sources_execution(
                Path(root), src_doc, scope, oracle, round_tag=additive_round))
            # Skip the legacy 130-requirement source-map walk below; r19 was
            # validated by the dedicated checker above.
            src_doc = None
        if isinstance(src_doc, dict) and isinstance(src_doc.get("requirements"), list) \
                and isinstance(src_doc.get("acceptance_cases"), list) \
                and isinstance(src_doc.get("lineage"), dict):
            reqs = [r for r in src_doc["requirements"]
                    if isinstance(r, dict) and _text(r.get("id"))]
            req_ids = [r["id"] for r in reqs]
            text_by_req = {r["id"]: r.get("text") for r in reqs}
            lin = src_doc.get("lineage") if isinstance(src_doc.get("lineage"), dict) else {}
            verified = [x for x in (lin.get("verified_same_outcome") or []) if isinstance(x, str)]
            verified_set = set(verified)
            active_map = {o.get("id"): o for o in scope.get("outcomes", []) if isinstance(o, dict)}
            inherited_map = {o.get("id"): o for o in (scope.get("inherited_outcomes") or [])
                             if isinstance(o, dict)}
            required_ids = {oid for oid, o in active_map.items()
                            if o.get("necessity") == "REQUIRED"}
            if not verified:
                errors.append("INHERITED_LINEAGE_EMPTY")
            elif (len(verified) != 106 or len(req_ids) != 130
                  or len(required_ids) != 24 or len(inherited_map) != 106):
                errors.append("COMMITTED_UNIVERSE_COUNT_INVALID")
            if req_ids:
                expected_base = {f"REQ-AES-{i:03d}" for i in range(1, 107)}
                expected_active = {f"REQ-AES-{i:03d}" for i in range(107, 131)}
                if verified_set != expected_base:
                    errors.append("INHERITED_BASELINE_IDS_INVALID")
                if set(req_ids) != (expected_base | expected_active):
                    errors.append("SOURCE_REQUIREMENT_IDS_INVALID")
                if required_ids != {f"OUT-{x}" for x in expected_active}:
                    errors.append("ACTIVE_OUTCOME_IDS_INVALID")
                if set(inherited_map) != {f"OUT-{x}" for x in expected_base}:
                    errors.append("INHERITED_OUTCOME_IDS_INVALID")
                req_id_set = set(req_ids)
                for oid in active_map:
                    if not (isinstance(oid, str) and oid.startswith("OUT-")
                            and oid[4:] in req_id_set):
                        errors.append(f"ACTIVE_OUTCOME_NOT_IN_SOURCES:{oid}")
                # 1) inherited universe is frozen to lineage.verified_same_outcome
                if verified:
                    expected_inh = {f"OUT-{x}" for x in verified}
                    missing_i = sorted(expected_inh - set(inherited_map))
                    extra_i = sorted(set(inherited_map) - expected_inh)
                    if missing_i:
                        errors.append(f"INHERITED_OUTCOME_MISSING:{missing_i[0]}")
                    if extra_i:
                        errors.append(f"INHERITED_OUTCOME_NOT_IN_BASELINE:{extra_i[0]}")
                # 2) every current requirement must be an ACTIVE REQUIRED outcome
                for rid in req_ids:
                    oid = f"OUT-{rid}"
                    if verified and rid in verified_set:
                        if oid not in inherited_map and oid not in required_ids:
                            errors.append(f"INHERITED_REQUIREMENT_UNMAPPED:{rid}")
                    elif oid not in required_ids:
                        errors.append(f"SOURCE_REQUIREMENT_NOT_ACTIVE_REQUIRED:{rid}")
                # 3) active outcome statements/cases are anchored to sources.json
                cases_decl = src_doc.get("acceptance_cases")
                want_by_req: dict[str, set] = {}
                ver_map: dict[str, str] = {}
                if isinstance(cases_decl, list):
                    for c in cases_decl:
                        if not isinstance(c, dict) or not _text(c.get("id")):
                            continue
                        rq = c.get("requirement")
                        if isinstance(rq, str) and rq:
                            want_by_req.setdefault(rq, set()).add(c["id"])
                        if _text(c.get("verification")):
                            ver_map[c["id"]] = c["verification"]
                for rid in req_ids:
                    oid = f"OUT-{rid}"
                    if oid in inherited_map:
                        continue
                    o = active_map.get(oid)
                    if not isinstance(o, dict) or o.get("necessity") != "REQUIRED":
                        continue
                    if _text(text_by_req.get(rid)) and o.get("statement") != text_by_req[rid]:
                        errors.append(f"SOURCE_OUTCOME_STATEMENT_MISMATCH:{rid}")
                    if isinstance(cases_decl, list) and set(o.get("cases") or []) != want_by_req.get(rid, set()):
                        errors.append(f"SOURCE_CASE_SET_MISMATCH:{rid}")
                # 3b) oracle test_node/assertion_id anchored to source mapping
                active_cases = {cid for rid in req_ids
                                if not (verified and rid in verified_set)
                                for cid in ((active_map.get(f"OUT-{rid}") or {}).get("cases") or [])}
                for oc_row in (oracle.get("cases") if isinstance(oracle, dict) else []) or []:
                    if not isinstance(oc_row, dict):
                        continue
                    cid = oc_row.get("id")
                    if cid not in active_cases:
                        continue
                    node = oc_row.get("test_node")
                    want_node = ver_map.get(cid)
                    if isinstance(want_node, str) and want_node.startswith("planned:"):
                        want_node = want_node[len("planned:"):]
                    if not _text(node) or not _text(want_node) or node != want_node:
                        errors.append(f"ORACLE_TEST_NODE_MISMATCH:{cid}")
                        continue
                    if oc_row.get("assertion_id") != f"{node}#{cid}":
                        errors.append(f"ORACLE_ASSERTION_ID_MISMATCH:{cid}")
                    if root is not None and not (Path(root) / str(node).split("::", 1)[0]).is_file():
                        errors.append(f"ORACLE_TEST_NODE_FILE_MISSING:{cid}")
                # 4) inherited lineage verified against exact parent artifacts
                if inherited_map:
                    prev_bundle: dict[str, str] = {}
                    lp = Path(root) / "core/AES.lock.json"
                    if lp.is_file():
                        try:
                            lock = json.loads(lp.read_text(encoding="utf-8-sig"))
                        except Exception:  # noqa: BLE001
                            lock = {}
                        up = lock.get("ambp_upgrade") if isinstance(lock, dict) else None
                        if isinstance(up, dict) and _text(up.get("previous_revision")) \
                                and _text(up.get("previous_bundle_digest")):
                            prev_bundle[str(up["previous_revision"])] = up["previous_bundle_digest"]
                    rp = Path(root) / "evidence/r10/RELEASE-RECEIPT.json"
                    if rp.is_file():
                        try:
                            rd = json.loads(rp.read_text(encoding="utf-8-sig"))
                        except Exception:  # noqa: BLE001
                            rd = {}
                        ambp = rd.get("ambp") if isinstance(rd, dict) else None
                        if isinstance(ambp, dict) and _text(ambp.get("bundle_digest")):
                            prev_bundle[str(rd.get("ambp_revision") or "2026.12.21-r10")] = \
                                ambp["bundle_digest"]
                    case_req_map: dict[str, set] = {}
                    tp = Path(root) / "AMBP/acceptance/cases.tsv"
                    if tp.is_file():
                        for ln in tp.read_text(encoding="utf-8").splitlines()[1:]:
                            f = ln.split("\t")
                            if len(f) > 2:
                                for rq in f[2].split(","):
                                    if rq.strip():
                                        case_req_map.setdefault(rq.strip(), set()).add(f[0])
                    r10_ids = {f"REQ-AES-{i:03d}" for i in range(1, 73)}
                    r11_ids = {f"REQ-AES-{i:03d}" for i in range(73, 93)}
                    r12_ids = {f"REQ-AES-{i:03d}" for i in range(93, 107)}
                    r12_rev = str(lin.get("r12_baseline_revision")
                                  or "2026.12.22-r12")
                    r12_bundle = str(
                        lin.get("r12_baseline_bundle_digest")
                        or prev_bundle.get(r12_rev) or ""
                    )
                    parent_spec = {
                        "2026.12.21-r10": {
                            "bundle": "8679e17e9f2d5b06cef5793648b2e4d083fde3905b82a45eff11cbdbbff1a730",
                            "evidence": "evidence/r10/SELF-CHECK.json",
                            "ids": r10_ids,
                            "check_scope_digest": False,
                        },
                        "2026.12.22-r11": {
                            "bundle": "16a3ed072bb4de2467b28f4e39418184a9ab8f0fdb87f3b7c739e563019986b5",
                            "evidence": "evidence/r11/full-scope/acceptance-result.json",
                            "ids": r11_ids,
                            "check_scope_digest": False,
                        },
                        r12_rev: {
                            "bundle": r12_bundle,
                            "evidence": "evidence/r12/full-scope/acceptance-result.json",
                            "ids": r12_ids,
                            "check_scope_digest": True,
                        },
                    }
                    if not r12_bundle or len(verified_set) != 106 \
                            or not r10_ids.issubset(verified_set) \
                            or not r11_ids.issubset(verified_set) \
                            or not r12_ids.issubset(verified_set):
                        errors.append("INHERITED_PARENT_R12_MISMATCH")
                    for iid, row in sorted(inherited_map.items()):
                        rid = iid[4:] if iid.startswith("OUT-") else iid
                        if verified:
                            if rid in r10_ids:
                                expected_rev = "2026.12.21-r10"
                            elif rid in r11_ids:
                                expected_rev = "2026.12.22-r11"
                            elif rid in r12_ids:
                                expected_rev = r12_rev
                            else:
                                expected_rev = None
                            spec = parent_spec.get(expected_rev) if expected_rev else None
                            if spec is None or not _text(spec.get("bundle")):
                                errors.append(f"INHERITED_PARENT_REVISION_UNVERIFIED:{iid}")
                            else:
                                if row.get("parent_revision") != expected_rev:
                                    errors.append(f"INHERITED_PARENT_MISMATCH:{iid}")
                                if row.get("parent_bundle_digest") != spec["bundle"]:
                                    errors.append(f"INHERITED_PARENT_BUNDLE_MISMATCH:{iid}")
                                pe = row.get("parent_evidence_ref")
                                evp = Path(root) / spec["evidence"]
                                ok_ev = pe == spec["evidence"] and evp.is_file()
                                if ok_ev and spec.get("check_scope_digest"):
                                    try:
                                        evd = json.loads(evp.read_text(encoding="utf-8-sig"))
                                    except Exception:  # noqa: BLE001
                                        evd = {}
                                    ok_ev = isinstance(evd, dict) \
                                        and evd.get("scope_digest") == scope.get("parent_scope_digest")
                                if not ok_ev:
                                    errors.append(f"INHERITED_PARENT_EVIDENCE_MISMATCH:{iid}")
                        else:
                            want_b = prev_bundle.get(str(row.get("parent_revision")))
                            if want_b is None:
                                errors.append(f"INHERITED_PARENT_REVISION_UNVERIFIED:{iid}")
                            elif row.get("parent_bundle_digest") != want_b:
                                errors.append(f"INHERITED_PARENT_BUNDLE_MISMATCH:{iid}")
                            pe = row.get("parent_evidence_ref")
                            if not _text(pe) or not (Path(root) / str(pe).split("#", 1)[0]).is_file():
                                errors.append(f"INHERITED_PARENT_EVIDENCE_MISMATCH:{iid}")
                        if case_req_map:
                            want_c = case_req_map.get(rid)
                            if want_c is not None and set(row.get("cases") or []) != want_c:
                                errors.append(f"INHERITED_CASE_SET_MISMATCH:{iid}")
            if _text(lin.get("baseline_revision")):
                m = re.search(r"-r(\d+)$", str(lin.get("baseline_revision")))
                if not m:
                    errors.append("SOURCE_LINEAGE_BASELINE_INVALID")
                    errors.append("SCOPE_REVISION_NOT_INCREMENTAL")
                if m:
                    prev = int(m.group(1))
                    if scope.get("scope_revision") != prev + 1 and not parent_scope_rev_ok:
                        errors.append("SCOPE_REVISION_NOT_INCREMENTAL")
                    parent_digest = None
                    for rel in (f"evidence/r{prev}/SELF-CHECK.json",
                                f"AMBP/r{prev}/FULL-SCOPE-ACCEPTANCE.json"):
                        q = Path(root) / rel
                        if q.is_file():
                            try:
                                d = json.loads(q.read_text(encoding="utf-8-sig"))
                            except Exception:  # noqa: BLE001
                                d = {}
                            val = d.get("full_scope_digest") or d.get("scope_digest")
                            if _text(val):
                                parent_digest = val
                                break
                    if parent_digest is not None \
                            and scope.get("parent_scope_digest") != parent_digest:
                        errors.append("PARENT_SCOPE_DIGEST_MISMATCH")
    if errors:
        return {"ok": False, "mission_accepted": False, "status": "FAIL_CLOSED",
                "errors": sorted(set(errors)), "remaining_outcomes": [], "authority": "EXECUTION"}
    if not isinstance(binding, dict):
        return {"ok": False, "mission_accepted": False, "status": "FAIL_CLOSED",
                "errors": ["BINDING_INVALID"], "remaining_outcomes": [], "authority": "EXECUTION"}
    if binding.get("kind") != "AES_FULL_SCOPE_BINDING" or binding.get("schema_version") != 1:
        errors.append("BINDING_SCHEMA_INVALID")
    if not _text(binding.get("binding_digest")) \
            or binding.get("binding_digest") != digest_without(binding, "binding_digest"):
        errors.append("BINDING_DIGEST_MISMATCH")
    if not _text(binding.get("ledger_digest")):
        errors.append("BINDING_FIELD_MISSING:ledger_digest")
    if binding.get("plan_revision") != scope.get("scope_revision"):
        errors.append("PLAN_REVISION_SCOPE_MISMATCH")
    required_outcomes = {o["id"]: o for o in scope["outcomes"] if o["necessity"] == "REQUIRED"}
    expected_cases = {c for o in required_outcomes.values() for c in o["cases"]}
    sd, od = scope_digest(scope), oracle_digest(oracle)
    for key, want in {
        "mission_id": scope["mission_id"], "scope_digest": sd,
        "oracle_digest": od,
    }.items():
        if binding.get(key) != want:
            errors.append(f"BINDING_MISMATCH:{key}")
    for key in ("subject_digest", "build_digest", "plan_digest", "plan_revision"):
        if not _text(binding.get(key)) and key.endswith("revision") is False:
            errors.append(f"BINDING_FIELD_MISSING:{key}")
    if binding.get("plan_revision") in (None, ""):
        errors.append("BINDING_FIELD_MISSING:plan_revision")
    if not isinstance(ledger, dict) or ledger.get("kind") != "AES_VERIFIED_EXECUTION_LEDGER":
        errors.append("STRUCTURAL_NOT_EXECUTION")
        return {"ok": False, "mission_accepted": False, "status": "FAIL_CLOSED",
                "errors": sorted(set(errors)), "remaining_outcomes": sorted(required_outcomes),
                "authority": "EXECUTION"}
    if ledger.get("structural_projection") is True:
        errors.append("STRUCTURAL_NOT_EXECUTION")
    if not _text(ledger.get("ledger_digest")) or ledger.get("ledger_digest") != ledger_digest(ledger):
        errors.append("LEDGER_DIGEST_MISMATCH")
    if not _text(binding.get("ledger_digest")) or binding.get("ledger_digest") != ledger_digest(ledger):
        errors.append("BINDING_LEDGER_MISMATCH")
    for key, want in {
        "mission_id": scope["mission_id"], "scope_digest": sd,
        "oracle_digest": od, "subject_digest": binding.get("subject_digest"),
        "build_digest": binding.get("build_digest"), "plan_digest": binding.get("plan_digest"),
        "plan_revision": binding.get("plan_revision"),
    }.items():
        if ledger.get(key) != want:
            errors.append(f"LEDGER_BINDING_MISMATCH:{key}")
    if ledger.get("unknown_effects"):
        errors.append("EFFECTS_UNRECONCILED")
    if ledger.get("blocking_findings"):
        errors.append("BLOCKING_FINDINGS")
    rows = ledger.get("cases")
    if not isinstance(rows, list):
        errors.append("LEDGER_CASES_INVALID")
        rows = []
    by_case: dict[str, dict] = {}
    for row in rows:
        if not isinstance(row, dict) or not _text(row.get("case_id")) or row["case_id"] in by_case:
            errors.append("LEDGER_CASE_INVALID_OR_DUPLICATE")
            continue
        by_case[row["case_id"]] = row
    if set(by_case) != expected_cases:
        for cid in sorted(expected_cases - set(by_case)):
            errors.append(f"REQUIRED_CASE_MISSING:{cid}")
        for cid in sorted(set(by_case) - expected_cases):
            errors.append(f"UNEXPECTED_CASE:{cid}")
    oracle_by_case = {r["id"]: r for r in oracle["cases"]}
    for cid in sorted(expected_cases):
        row, expect = by_case.get(cid), oracle_by_case.get(cid)
        if row is None or expect is None:
            continue
        if row.get("status") != "PASS":
            errors.append(f"NOT_PASSED:{cid}")
        if row.get("kind") != expect["kind"] or row.get("outcome_id") not in (None, expect["outcome_id"]):
            errors.append(f"EVIDENCE_SEMANTIC_MISMATCH:{cid}")
        if row.get("assertion_id") != expect["assertion_id"]:
            errors.append(f"ASSERTION_MISMATCH:{cid}")
        if not _text(row.get("producer_receipt_ref")):
            errors.append(f"EXECUTION_PROVENANCE_MISSING:{cid}")
        elif row.get("producer_receipt_ref") != row.get("raw_ref"):
            errors.append(f"EXECUTION_PRODUCER_MISMATCH:{cid}")
        for fld in ("subject_digest", "build_digest", "oracle_digest"):
            if row.get(fld) != binding.get(fld):
                errors.append(f"STALE_CASE:{cid}:{fld}")
        if row.get("scope_digest") not in (None, sd):
            errors.append(f"STALE_CASE:{cid}:scope_digest")
        if row.get("plan_revision") not in (None, binding.get("plan_revision")):
            errors.append(f"STALE_CASE:{cid}:plan_revision")
        if row.get("structural_projection") is True or row.get("synthetic") is True:
            errors.append(f"STRUCTURAL_NOT_EXECUTION:{cid}")
        if root is not None:
            raw_errs = _safe_raw(Path(root), row.get("raw_ref"), row.get("raw_sha256"))
            errors.extend(f"{cid}:{e}" for e in raw_errs)
            if not raw_errs:
                try:
                    raw_doc = json.loads(
                        (Path(root) / str(row["raw_ref"]).split("#", 1)[0]).read_text(encoding="utf-8-sig"))
                except Exception:  # noqa: BLE001
                    raw_doc = None
                if not isinstance(raw_doc, dict) \
                        or raw_doc.get("kind") != "AES_VERIFIED_EXECUTION_RAW":
                    errors.append(f"EXECUTION_RAW_INVALID:{cid}")
                else:
                    if raw_doc.get("case_id") != cid \
                            or raw_doc.get("assertion_id") != expect["assertion_id"]:
                        errors.append(f"EXECUTION_RAW_MISMATCH:{cid}")
                    if expect.get("test_node") and raw_doc.get("test_node") != expect.get("test_node"):
                        errors.append(f"EXECUTION_RAW_MISMATCH:{cid}:test_node")
                    if raw_doc.get("exit") != row.get("exit"):
                        errors.append(f"EXECUTION_RAW_MISMATCH:{cid}:exit")
                    if _text(expect.get("test_node")):
                        canonical_argv = ["python", "-B", "-m", "pytest", "-q", "-p",
                                          "no:cacheprovider", str(expect["test_node"])]
                        if raw_doc.get("argv") != canonical_argv \
                                or row.get("argv") != canonical_argv:
                            errors.append(f"EXECUTION_RAW_ARGV_MISMATCH:{cid}")
                    for fld, wantv in (("scope_digest", sd), ("oracle_digest", od),
                                       ("subject_digest", binding.get("subject_digest")),
                                       ("build_digest", binding.get("build_digest"))):
                        if raw_doc.get(fld) != wantv:
                            errors.append(f"EXECUTION_RAW_MISMATCH:{cid}:{fld}")
                    raw_argv = raw_doc.get("argv")
                    row_argv = row.get("argv")
                    if not isinstance(raw_argv, list) or not raw_argv \
                            or any(not _text(v) for v in raw_argv):
                        errors.append(f"EXECUTION_RAW_ARGV_MISSING:{cid}")
                    elif isinstance(row_argv, list) and raw_argv != row_argv:
                        errors.append(f"EXECUTION_RAW_MISMATCH:{cid}:argv")
        if expect["kind"] in ("EXECUTION", "METRIC"):
            argv = row.get("argv")
            if not isinstance(argv, list) or not argv or any(not _text(v) for v in argv):
                errors.append(f"EXECUTION_PROVENANCE_MISSING:{cid}")
            if isinstance(row.get("exit"), bool) or not isinstance(row.get("exit"), int) or row.get("exit") != 0:
                errors.append(f"RUN_FAILED:{cid}")
        if expect["kind"] == "REVIEW":
            if not _text(row.get("review_method")) or not _text(row.get("reviewer_receipt_ref")):
                errors.append(f"REVIEW_PROVENANCE_MISSING:{cid}")
        if expect["kind"] == "INHERITED":
            outcome = required_outcomes.get(expect["outcome_id"], {})
            if not outcome.get("inherited_from_revision") or not _text(row.get("inheritance_ref")):
                errors.append(f"INHERITANCE_PROVENANCE_MISSING:{cid}")
            if scope.get("parent_scope_digest") and row.get("parent_scope_digest") != scope.get("parent_scope_digest"):
                errors.append(f"INHERITANCE_PARENT_MISMATCH:{cid}")
        if expect.get("metrics"):
            errors.extend(f"{cid}:{e}" for e in _check_metrics(expect["metrics"], row.get("measurements")))
    if require_review:
        if not isinstance(review, dict) or review.get("kind") != "AES_FULL_SCOPE_REVIEW":
            errors.append("FSAR_REVIEW_MISSING")
        else:
            if review.get("schema_version") != 1:
                errors.append("FSAR_SCHEMA_INVALID")
            if not _text(review.get("review_digest")) \
                    or review.get("review_digest") != review_digest(review):
                errors.append("FSAR_REVIEW_DIGEST_MISMATCH")
            for key in ("frozen_scope_digest", "candidate_digest", "build_digest",
                        "oracle_digest", "plan_digest", "reviewer_context_id", "snapshot_digest"):
                if not _text(review.get(key)):
                    errors.append(f"REVIEW_SUBJECT_BINDING_MISSING:{key}")
            if review.get("frozen_scope_digest") != sd:
                errors.append("REVIEW_SCOPE_MISMATCH")
            if review.get("candidate_digest") != binding.get("subject_digest") \
                    or review.get("build_digest") != binding.get("build_digest"):
                errors.append("REVIEW_SUBJECT_BINDING_MISSING")
            if review.get("oracle_digest") != od or review.get("plan_digest") != binding.get("plan_digest"):
                errors.append("STALE_REVIEW_DENIED")
            if review.get("ledger_digest") != ledger_digest(ledger):
                errors.append("REVIEW_LEDGER_MISMATCH")
            if review.get("plan_revision") != binding.get("plan_revision"):
                errors.append("REVIEW_PLAN_REVISION_MISMATCH")
            if review.get("full_scope") is not True or review.get("verdict") not in ("ACCEPT", "ACCEPTED", "PASS"):
                errors.append("FSAR_VERDICT_NOT_ACCEPT")
            if set(review.get("covered_outcomes") or []) != set(required_outcomes):
                errors.append("FSAR_COVERAGE_MISMATCH")
            if review.get("missing_outcomes"):
                errors.append("FSAR_MISSING_OUTCOMES")
            if review.get("unsupported_acceptances"):
                errors.append("FSAR_UNSUPPORTED_ACCEPTANCES")
            if review.get("blocking_findings"):
                errors.append("FSAR_BLOCKING_FINDINGS")
            if intent_required:
                try:
                    from .stages_v1 import validate_intent_fidelity_axis
                    validate_intent_fidelity_axis(review, required=True)
                except Exception as exc:  # noqa: BLE001
                    errors.append(getattr(exc, "code", None) or "INTENT_FIDELITY_INVALID")
                if review.get("intent_ledger_digest") != scope.get("intent_ledger_digest"):
                    errors.append("REVIEW_INTENT_LEDGER_MISMATCH")
            ctx, maker = review.get("reviewer_context_id"), binding.get("maker_context_id")
            if review.get("independent_context") is not True or not _text(maker) or ctx == maker:
                errors.append("REVIEWER_CONTEXT_NOT_INDEPENDENT")
            mech = str(review.get("isolation_mechanism") or "")
            if mech in ("", "PROMPT_ONLY", "SELF_DECLARED"):
                errors.append("INDEPENDENCE_UNVERIFIED")
            if review.get("host_authenticity_verified") is not False:
                errors.append("FSAR_CLAIM_CEILING_INVALID")
            if review.get("claim_ceiling") not in ("LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED", "TEST_ENV_ONLY"):
                errors.append("FSAR_CLAIM_CEILING_INVALID")
            if not _text(review.get("raw_ref")) \
                    or not HEX64.match(str(review.get("raw_sha256") or "")):
                errors.append("REVIEW_PROVENANCE_MISSING")
            else:
                if root is not None:
                    errors.extend(f"FSAR:{e}" for e in
                                  _safe_raw(Path(root), review.get("raw_ref"), review.get("raw_sha256")))
                # snapshot_digest must equal the actual frozen snapshot manifest
                found_snap = False
                for mp in ((Path(root) / "MANIFEST.json",
                            Path(root) / (f"evidence/{additive_round}/full-scope/snapshot-MANIFEST.json"
                                          if additive_round else
                                          "evidence/r14/full-scope/snapshot-MANIFEST.json"))
                           if root is not None else ()):
                    if mp.is_file():
                        try:
                            md = json.loads(mp.read_text(encoding="utf-8-sig"))
                        except Exception:  # noqa: BLE001
                            md = {}
                        if isinstance(md, dict) and md.get("kind") == "AES_FSAR_FROZEN_SNAPSHOT":
                            found_snap = True
                            actual_snap = canonical_digest(
                                {k: v for k, v in md.items() if k != "snapshot_digest"})
                            if review.get("snapshot_digest") != actual_snap \
                                    or md.get("snapshot_digest") != actual_snap:
                                errors.append("REVIEW_SNAPSHOT_MISMATCH")
                            break
                if not found_snap:
                    errors.append("REVIEW_SNAPSHOT_UNVERIFIED")
    if aes_ctx and root is not None:
        try:
            subj_calc, _ = _subject_from_root(root)
        except Exception:  # noqa: BLE001
            subj_calc = ""
        if subj_calc != binding.get("subject_digest") \
                or binding.get("build_digest") != subj_calc:
            errors.append("SUBJECT_TREE_DIGEST_MISMATCH")
        # Load the external detached trust anchor first.  Its explicit
        # root_mode (never inferred from deletable markers or .git) decides
        # which snapshot layout must be enforced.
        from . import trust_anchors
        a_path = trust_anchors.anchor_path(additive_round or "r14")
        anchor_doc = None
        a_err = None
        if not a_path.is_file():
            a_err = "TRUST_ANCHOR_MISSING"
        else:
            try:
                anchor_doc = json.loads(a_path.read_text(encoding="utf-8-sig"))
            except Exception:  # noqa: BLE001
                a_err = "TRUST_ANCHOR_INVALID"
        root_mode = anchor_doc.get("root_mode") if isinstance(anchor_doc, dict) else None
        snap_man = Path(root) / "MANIFEST.json"
        if root_mode == "snapshot":
            # Frozen candidate snapshot: ALWAYS validate MANIFEST rows,
            # duplicates, digest self-consistency and exact file coverage.
            errors.extend(validate_snapshot_manifest(root))
        elif root_mode == "repo":
            # Source workspace (finalize / mission E2E): repo subject digest is
            # checked above; the pinned snapshot manifest copy lives in evidence.
            pass
        else:
            # Anchor missing/invalid: already fail-closed; still validate any
            # snapshot-shaped root that carries harness markers.
            snap_markers = ((Path(root) / "REVIEW-BRIEF.json").is_file()
                            or snap_man.is_file()
                            or (Path(root) / "snapshot-MANIFEST.json").is_file())
            if snap_markers:
                errors.extend(validate_snapshot_manifest(root))
        if additive_round:
            additive_plan = Path(root) / f"AMBP/{additive_round}/sources.json"
            additive_plan_sha = (hashlib.sha256(additive_plan.read_bytes()).hexdigest()
                                 if additive_plan.is_file() else "")
            if not additive_plan_sha \
                    or binding.get("plan_digest") != additive_plan_sha \
                    or ledger.get("plan_digest") != additive_plan_sha:
                errors.append("PLAN_DIGEST_PIN_MISMATCH")
        elif binding.get("plan_digest") != R12_SOURCES_SHA256 \
                or ledger.get("plan_digest") != R12_SOURCES_SHA256:
            errors.append("PLAN_DIGEST_PIN_MISMATCH")
        rp_file = Path(root) / "core/release-pin.json"
        if not rp_file.is_file():
            errors.append("RELEASE_PIN_MISSING")
        else:
            try:
                rpin = json.loads(rp_file.read_text(encoding="utf-8-sig"))
            except Exception:  # noqa: BLE001
                rpin = {}
            zp = trust_anchors.release_zip_path(Path(root))
            if not zp.is_file() or not isinstance(rpin, dict) \
                    or hashlib.sha256(zp.read_bytes()).hexdigest() != rpin.get("sha256") \
                    or zp.stat().st_size != rpin.get("bytes"):
                errors.append("RELEASE_ZIP_PIN_MISMATCH")
        if not additive_round:
            lp_file = Path(root) / "core/ledger-pin.json"
            if not lp_file.is_file():
                errors.append("LEDGER_PIN_MISSING")
            else:
                try:
                    lpin = json.loads(lp_file.read_text(encoding="utf-8-sig"))
                except Exception:  # noqa: BLE001
                    lpin = {}
                raw_dir = Path(root) / "evidence/r14/full-scope/raw"
                raw_entries = []
                if raw_dir.is_dir():
                    for rp in sorted(raw_dir.glob("*.json")):
                        raw_entries.append({"path": rp.name,
                                            "sha256": hashlib.sha256(rp.read_bytes()).hexdigest()})
                if not isinstance(lpin, dict) \
                        or ledger_digest(ledger) != lpin.get("ledger_digest") \
                        or canonical_digest(raw_entries) != lpin.get("raw_digest"):
                    errors.append("LEDGER_PIN_MISMATCH")
        if additive_round:
            # The additive external anchor pins ledger, binding, subject and all
            # raw evidence hashes; self-referential core/ledger-pin.json from
            # r14 is not reused for the additive revision.
            if scope.get("source_manifest_sha256") != additive_plan_sha:
                errors.append("PINNED_SOURCES_SHA_MISMATCH")
        else:
            if scope.get("source_manifest_sha256") != R12_SOURCES_SHA256:
                errors.append("PINNED_SOURCES_SHA_MISMATCH")
            if sd != R12_SCOPE_DIGEST:
                errors.append("PINNED_SCOPE_DIGEST_MISMATCH")
            if od != R12_ORACLE_DIGEST:
                errors.append("PINNED_ORACLE_DIGEST_MISMATCH")
        ct_path = Path(root) / (f"AMBP/{additive_round}/acceptance/cases.tsv" if additive_round
                                else "AMBP/acceptance/cases.tsv")
        if not ct_path.is_file():
            errors.append("CASES_TSV_MISSING")
        elif not additive_round \
                and hashlib.sha256(ct_path.read_bytes()).hexdigest() != R12_CASES_TSV_SHA256:
            errors.append("CASES_TSV_PIN_MISMATCH")
        if a_err or not isinstance(anchor_doc, dict):
            errors.append(a_err or "TRUST_ANCHOR_INVALID")
        else:
            cases_sha = (hashlib.sha256(ct_path.read_bytes()).hexdigest()
                         if ct_path.is_file() else "")
            try:
                errors.extend(trust_anchors.verify(
                    anchor_doc, root, scope_digest=sd, oracle_digest=od,
                    ledger=ledger, ledger_digest_val=ledger_digest(ledger),
                    binding=binding, review=review, require_review=require_review,
                    subject_digest=subj_calc,
                    cases_sha256=cases_sha,
                    sources_sha256=str(scope.get("source_manifest_sha256") or "")))
            except Exception:  # noqa: BLE001
                errors.append("TRUST_ANCHOR_ERROR")
    remaining = []
    for oid, outcome in required_outcomes.items():
        if any((by_case.get(c) or {}).get("status") != "PASS" for c in outcome["cases"]):
            remaining.append(oid)
    ok = not errors
    return {
        "schema_version": 1,
        "kind": "AES_FULL_SCOPE_ACCEPTANCE_RESULT",
        "ok": ok, "mission_accepted": ok, "status": "FULL_SCOPE_ACCEPTED" if ok else "FAIL_CLOSED",
        "errors": sorted(set(errors)), "remaining_outcomes": remaining,
        "required_outcomes": sorted(required_outcomes), "required_cases": sorted(expected_cases),
        "scope_digest": sd, "oracle_digest": od, "ledger_digest": ledger_digest(ledger),
        "authority": "EXECUTION", "host_authenticity_verified": False,
        "claim_ceiling": "TEST_ENV_ONLY",
    }


def evaluate_mission_files(scope_path: str | Path, oracle_path: str | Path,
                           ledger_path: str | Path, review_path: str | Path,
                           binding_path: str | Path, *, root: str | Path) -> dict:
    scope_doc = _read_json(scope_path)
    intent_path = None
    intent_round = _scope_round(scope_doc)
    if intent_round:
        candidate = Path(root) / f"AMBP/{intent_round}/evidence/INTENT-LEDGER.json"
        if candidate.is_file():
            intent_path = candidate
    intent_doc = _read_json(intent_path) if intent_path is not None else None
    return evaluate_execution(
        scope_doc, _read_json(oracle_path), _read_json(ledger_path),
        _read_json(review_path), _read_json(binding_path), root=root,
        require_review=True, intent_ledger=intent_doc)


def remaining_outcomes(scope: dict, ledger: dict) -> list[str]:
    passed = {r.get("case_id") for r in (ledger.get("cases") or [])
              if isinstance(r, dict) and r.get("status") == "PASS"}
    out = []
    for o in scope.get("outcomes", []):
        if o.get("necessity") == "REQUIRED" and not set(o.get("cases") or []).issubset(passed):
            out.append(o["id"])
    return sorted(out)


def next_ready_tasks(tasks: dict[str, dict], accepted_tasks: list[str] | set[str]) -> list[str]:
    done = set(accepted_tasks)
    ready = []
    for tid, spec in tasks.items():
        if tid in done:
            continue
        if all(d in done for d in (spec.get("depends_on") or [])):
            ready.append(tid)
    return sorted(ready)


def validate_sbb_decision(record: dict, *, tasks: dict | None = None,
                          root: str | Path | None = None) -> list[str]:
    """SBB-LI decision record must be fit-gap bound before architecture freeze."""
    errors: list[str] = []
    if not isinstance(record, dict):
        return ["SBB_DECISION_NOT_OBJECT"]
    if record.get("kind") != "SBB_DECISION_RECORD" or record.get("schema_version") != 1:
        errors.append("SBB_DECISION_SCHEMA_INVALID")
    for key in ("decision_id", "outcome_id", "trigger_basis", "source_refs",
                "candidates", "decision", "fit_gap", "evidence_kind", "pin",
                "authority", "consumer_phase", "consumer_task_id", "rollback", "output_digest"):
        val = record.get(key)
        if key in ("source_refs", "candidates"):
            if not isinstance(val, list) or not val:
                errors.append(f"SBB_FIELD_MISSING:{key}")
        elif not _text(val):
            errors.append(f"SBB_FIELD_MISSING:{key}")
    if record.get("decision") not in DECISIONS:
        errors.append("SBB_DECISION_INVALID")
    if record.get("output_digest") and record.get("output_digest") != digest_without(record, "output_digest"):
        errors.append("SBB_OUTPUT_DIGEST_MISMATCH")
    candidates = record.get("candidates")
    if isinstance(candidates, list):
        for cand in candidates:
            if not isinstance(cand, dict) or not _text(cand.get("name")) \
                    or not _text(cand.get("disposition")) or not _text(cand.get("fit_gap")) \
                    or not _text(cand.get("why_or_reject")):
                errors.append("SBB_CANDIDATE_FIT_GAP_MISSING")
                break
    if tasks is not None and record.get("consumer_task_id") not in tasks:
        errors.append("SBB_CONSUMER_TASK_MISSING")
    if root is not None:
        have_sha = record.get("source_sha256")
        if not isinstance(have_sha, dict):
            have_sha = {}
        for ref in record.get("source_refs") or []:
            if not isinstance(ref, str) or not ref:
                errors.append("SBB_SOURCE_REF_INVALID")
                continue
            # owner:/turn: refs carry owner provenance; every other ref must be
            # a repo-relative source file pinned by source_sha256.
            rel = ref.split("#", 1)[0]
            if rel.startswith(("owner:", "turn:")):
                continue
            if not Path(rel).suffix:
                errors.append(f"SBB_SOURCE_REF_INVALID:{ref}")
                continue
            sha = have_sha.get(ref)
            if not sha:
                errors.append(f"SBB_SOURCE_SHA_MISSING:{ref}")
                continue
            errors.extend(f"SBB:{e}" for e in _safe_raw(Path(root), rel, sha))
    return sorted(set(errors))


def validate_fsar_findings(findings, *, tasks: dict | None = None,
                           root: str | Path | None = None) -> list[str]:
    """Every FSAR finding must drive an exact repair/regression obligation."""
    errors: list[str] = []
    if not isinstance(findings, list):
        return ["FSAR_FINDINGS_NOT_LIST"]
    seen = set()
    for item in findings:
        if not isinstance(item, dict):
            errors.append("FSAR_FINDING_NOT_OBJECT")
            continue
        fid = item.get("id")
        if not _text(fid) or fid in seen:
            errors.append(f"FSAR_FINDING_ID_INVALID:{fid}")
            continue
        seen.add(fid)
        for key in ("source", "case", "expected", "actual", "raw_ref",
                    "classification", "repair_task_id", "repair_owner"):
            if not _text(item.get(key)):
                errors.append(f"FSAR_FINDING_FIELD_MISSING:{fid}:{key}")
        if not _nonempty_list(item.get("affected_outcomes")):
            errors.append(f"FSAR_FINDING_AFFECTED_OUTCOMES_MISSING:{fid}")
        if not _nonempty_list(item.get("regression_case_ids")):
            errors.append(f"FSAR_FINDING_REGRESSION_MISSING:{fid}")
        if item.get("repair_owner") != "Main":
            errors.append(f"FSAR_FINDING_OWNER_NOT_MAIN:{fid}")
        if tasks is not None and item.get("repair_task_id") not in tasks:
            errors.append(f"FSAR_REPAIR_TASK_UNKNOWN:{fid}")
        if type(item.get("blocking")) is not bool:
            errors.append(f"FSAR_FINDING_BLOCKING_FLAG_INVALID:{fid}")
        ref = str(item.get("raw_ref") or "").split("#", 1)[0]
        if root is not None and ref and Path(ref).suffix:
            if not (Path(root) / ref).is_file():
                errors.append(f"FSAR_FINDING_RAW_MISSING:{fid}")
    return sorted(set(errors))
