"""Read-only verifier/binder for CKRS v0.5.0 research runs.

This module does not import CKRS and never writes into a CKRS workspace.  It
binds the AES parent goal/plan digests to an actual OutcomeContract/JIT run
whose report audit, ledger summary and delivery manifest are all hash-consistent.
The receipt is structural and remains LOCAL_TEST_ENV_ONLY; it is not host
attestation or research-quality proof.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

from .orchestration import AESError, SHA64, canonical_digest, utcnow


CKRS_VERSION = "0.6.0"
CKRS_PLUGIN_TREE = "6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1"
REQUIRED_DONE_NODES = ("O0", "O1", "O2", "O3", "O4", "O5", "O7", "O8")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_object(path: Path, label: str) -> dict:
    if not path.is_file():
        raise AESError("CKRS_V050_BINDING_INVALID", f"缺少 {label}")
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise AESError("CKRS_V050_BINDING_INVALID", f"{label} JSON 無效：{exc}") from exc
    if not isinstance(obj, dict):
        raise AESError("CKRS_V050_BINDING_INVALID", f"{label} 必須是 JSON object")
    return obj


def _safe_relative(name: object, label: str) -> str:
    if not isinstance(name, str) or not name.strip():
        raise AESError("CKRS_V050_BINDING_INVALID", f"{label} 必須是非空相對路徑")
    text = name.strip()
    if "\\" in text or ":" in text or text.startswith("/") or ".." in text.split("/"):
        raise AESError("CKRS_V050_BINDING_INVALID", f"{label} 不安全：{name!r}")
    if any(part in ("", ".") for part in text.split("/")):
        raise AESError("CKRS_V050_BINDING_INVALID", f"{label} 非正規相對路徑：{name!r}")
    return text


def _safe_child(root: Path, rel: object, label: str) -> Path:
    clean = _safe_relative(rel, label)
    candidate = (root / clean).resolve()
    try:
        candidate.relative_to(root.resolve())
    except (ValueError, OSError) as exc:
        raise AESError("CKRS_V050_BINDING_INVALID", f"{label} 路徑越界：{rel!r}") from exc
    if not candidate.is_file():
        raise AESError("CKRS_V050_BINDING_INVALID", f"{label} 檔案不存在：{clean}")
    return candidate


def _verify_manifest(root: Path, manifest: dict) -> dict:
    if (manifest.get("schema_version") != 1 or manifest.get("kind") != "DeliveryManifest"
            or manifest.get("ok") is not True or manifest.get("root_ref") != "."
            or manifest.get("issues") != []):
        raise AESError("CKRS_V050_BINDING_INVALID", "delivery-manifest 不是 ok DeliveryManifest")
    canonical = _safe_relative(manifest.get("canonical_report"), "manifest.canonical_report")
    files = manifest.get("files")
    if not isinstance(files, list) or not files:
        raise AESError("CKRS_V050_BINDING_INVALID", "manifest.files 必須是非空陣列")
    if manifest.get("file_count") != len(files):
        raise AESError("CKRS_V050_BINDING_INVALID", "manifest.file_count 與 files 數量不符")
    seen: set[str] = set()
    total = 0
    canonical_entry = None
    for idx, entry in enumerate(files):
        if not isinstance(entry, dict):
            raise AESError("CKRS_V050_BINDING_INVALID", f"manifest.files[{idx}] 必須是物件")
        rel = _safe_relative(entry.get("path"), f"manifest.files[{idx}].path")
        if rel in seen:
            raise AESError("CKRS_V050_BINDING_INVALID", f"manifest 路徑重複：{rel}")
        seen.add(rel)
        path = _safe_child(root, rel, f"manifest.files[{idx}]")
        size = path.stat().st_size
        if entry.get("bytes") != size or isinstance(entry.get("bytes"), bool):
            raise AESError("CKRS_V050_BINDING_INVALID", f"manifest bytes 不符：{rel}")
        digest = entry.get("sha256")
        if not isinstance(digest, str) or not SHA64.match(digest) or _sha256_file(path) != digest:
            raise AESError("CKRS_V050_BINDING_INVALID", f"manifest sha256 不符：{rel}")
        total += size
        if rel == canonical:
            canonical_entry = entry
    if manifest.get("total_bytes") != total:
        raise AESError("CKRS_V050_BINDING_INVALID", "manifest.total_bytes 與檔案不符")
    if canonical_entry is None:
        raise AESError("CKRS_V050_BINDING_INVALID", f"manifest 未列 canonical report：{canonical}")
    actual: set[str] = set()
    skip_dirs = {".git", "__pycache__", ".pytest_cache"}
    for current, dirs, names in os.walk(root, followlinks=False):
        cur = Path(current)
        for d in list(dirs):
            dp = cur / d
            if os.path.islink(dp):
                raise AESError("CKRS_V050_BINDING_INVALID", f"manifest inventory 不允許 symlink：{d}")
            if d in skip_dirs:
                dirs.remove(d)
        for name in names:
            fp = cur / name
            if os.path.islink(fp):
                raise AESError("CKRS_V050_BINDING_INVALID", f"manifest inventory 不允許 symlink：{name}")
            rel = fp.relative_to(root).as_posix()
            if rel == "delivery-manifest.json":
                continue
            actual.add(rel)
    unlisted = sorted(actual - seen)
    missing = sorted(seen - actual)
    if unlisted or missing:
        raise AESError("CKRS_V050_BINDING_INVALID",
                       f"manifest inventory 不符：unlisted={unlisted[:5]} missing={missing[:5]}")
    return {"canonical_report": canonical, "canonical_sha256": canonical_entry["sha256"],
            "files_verified": len(files), "total_bytes": total, "unlisted": [],
            "declared_paths": sorted(seen)}


_EVIDENCE_DOC_KINDS = {
    "EvidenceVerificationResult", "EvidenceVerifyReceipt", "BaselineEvidenceResult",
}
_SEMANTIC_PASS = {
    "DECLARED_QUOTE_BOUND", "PASS", "PASSED", "VERIFIED", "ALIGNED",
    "PERFORMED", "TRUE",
}
_INDEPENDENCE_PASS = {
    "TWO_OR_MORE_ORIGINS", "VERIFIED", "PASS", "PASSED", "INDEPENDENT",
}
_CHALLENGE_FAIL = {
    "VACUOUS", "VACUOUS_CHALLENGE", "VACUOUS_QUERY", "FAILED", "FAIL",
    "NOT_PERFORMED", "NOT_RUN", "ERROR", "FALSE", "INVALID",
}


def _claim_failure(rel: str, claim: dict, message: str) -> None:
    cid = claim.get("claim_id", "<missing>")
    raise AESError("CKRS_V050_BINDING_INVALID",
                   f"evidence-result material claim 未通過：{rel} claim={cid} {message}")


def _axis_status(value) -> str | None:
    if isinstance(value, dict):
        raw = value.get("status", value.get("outcome", value.get("state", value.get("result"))))
    else:
        raw = value
    if isinstance(raw, bool):
        return "TRUE" if raw else "FALSE"
    if isinstance(raw, str) and raw.strip():
        return raw.strip().upper().replace("-", "_").replace(" ", "_")
    return None


def _check_material_claim(rel: str, claim: dict) -> None:
    status = claim.get("status", claim.get("disposition"))
    if status is not None:
        if not isinstance(status, str) or status.upper() != "VERIFIED":
            _claim_failure(rel, claim, f"status={status!r} 非 VERIFIED")
    axes = claim.get("axes") if isinstance(claim.get("axes"), dict) else {}
    semantic = (axes.get("semantic_alignment") if "semantic_alignment" in axes
                else claim.get("semantic_alignment"))
    if semantic is None:
        _claim_failure(rel, claim, "缺少 semantic_alignment 證據")
    sem_status = _axis_status(semantic)
    if sem_status not in _SEMANTIC_PASS:
        _claim_failure(rel, claim, f"semantic_alignment={sem_status!r}")
    if isinstance(semantic, dict):
        for key in ("aligned", "performed", "ok", "passed"):
            if key in semantic and semantic.get(key) is not True:
                _claim_failure(rel, claim, f"semantic_alignment.{key}={semantic.get(key)!r}")

    independence = (axes.get("independence") if "independence" in axes
                    else claim.get("independence"))
    if independence is None:
        _claim_failure(rel, claim, "缺少 independence 證據")
    ind_status = _axis_status(independence)
    if ind_status not in _INDEPENDENCE_PASS:
        _claim_failure(rel, claim, f"independence={ind_status!r}")
    if isinstance(independence, dict):
        if independence.get("ok") is False or independence.get("passed") is False:
            _claim_failure(rel, claim, "independence boolean false")
        count = independence.get("independent_support_count",
                                 independence.get("independent_support_origins"))
        if count is not None and (isinstance(count, bool)
                                  or not isinstance(count, int) or count < 2):
            _claim_failure(rel, claim, f"independent_support_count={count!r}")
    count = claim.get("independent_support_count")
    if count is not None and (isinstance(count, bool) or not isinstance(count, int) or count < 2):
        _claim_failure(rel, claim, f"claim.independent_support_count={count!r}")

    challenge = (axes.get("challenge") if "challenge" in axes
                 else claim.get("challenge"))
    if challenge is None:
        _claim_failure(rel, claim, "缺少 challenge 證據")
    if challenge is False:
        _claim_failure(rel, claim, "challenge=false")
    if isinstance(challenge, dict):
        if challenge.get("vacuous") is True or challenge.get("vacuous_reason"):
            _claim_failure(rel, claim, "challenge vacuous")
        ch_status = _axis_status(challenge)
        if ch_status in _CHALLENGE_FAIL:
            _claim_failure(rel, claim, f"challenge={ch_status!r}")
        required = any(challenge.get(k) is True
                       for k in ("triggered", "required", "challenge_required"))
        if required and challenge.get("ran") is not True:
            _claim_failure(rel, claim, "triggered challenge 未執行")
        if challenge.get("ran") is False and ch_status not in (None, "NOT_TRIGGERED"):
            _claim_failure(rel, claim, f"challenge not run but status={ch_status!r}")
    elif isinstance(challenge, str):
        ch_status = _axis_status(challenge)
        if ch_status in _CHALLENGE_FAIL:
            _claim_failure(rel, claim, f"challenge={ch_status!r}")


def _check_evidence_results(root: Path, declared_paths: list[str]) -> None:
    for rel in declared_paths:
        if not rel.lower().endswith(".json"):
            continue
        name = Path(rel).name.casefold()
        path = _safe_child(root, rel, f"declared json {rel}")
        try:
            obj = json.loads(path.read_text(encoding="utf-8-sig"))
        except Exception as exc:  # noqa: BLE001
            if "evidence-result" in name or "evidence_result" in name:
                raise AESError("CKRS_V050_BINDING_INVALID",
                               f"{rel} JSON 無效：{exc}") from exc
            continue
        docs = []
        if isinstance(obj, dict):
            kind = obj.get("kind")
            if (kind in _EVIDENCE_DOC_KINDS
                    or ("evidence-result" in name or "evidence_result" in name)):
                docs.append(obj)
            result = obj.get("result")
            if isinstance(result, dict) and (
                    result.get("kind") in _EVIDENCE_DOC_KINDS
                    or "evidence-result" in name or "evidence_result" in name):
                docs.append(result)
        for doc in docs:
            claims = doc.get("claims")
            if claims is None:
                continue
            if not isinstance(claims, list):
                raise AESError("CKRS_V050_BINDING_INVALID",
                               f"{rel} claims 必須是陣列")
            for claim in claims:
                if not isinstance(claim, dict):
                    raise AESError("CKRS_V050_BINDING_INVALID",
                                   f"{rel} claim 必須是物件")
                if claim.get("material") is True:
                    _check_material_claim(rel, claim)


_MISSING = object()


def _lookup_brief_field(brief: dict, names: tuple[str, ...]):
    containers = [brief]
    for key in ("scope", "plan", "task", "request", "aes_binding", "binding",
                "bindings", "metadata", "meta", "outcome_contract"):
        val = brief.get(key)
        if isinstance(val, dict):
            containers.append(val)
            for sub in ("request", "scope", "plan", "task", "binding"):
                nested = val.get(sub)
                if isinstance(nested, dict):
                    containers.append(nested)
    for name in names:
        for container in containers:
            if name in container:
                return container[name]
    return _MISSING


def _require_expected_digest(value, name: str):
    if value is None:
        return None
    if not isinstance(value, str) or not SHA64.match(value):
        raise AESError("CKRS_V050_BINDING_INVALID", f"{name} 必須是 64 hex")
    return value


def verify_and_bind(run_dir: str | Path, mission_id: str,
                    goal_digest: str, plan_digest: str, *,
                    expected_request_id: str | None = None,
                    expected_brief_digest: str | None = None,
                    expected_scope_id: str | None = None,
                    expected_scope_digest: str | None = None,
                    expected_plan_id: str | None = None,
                    expected_plan_revision: int | None = None,
                    expected_plan_digest: str | None = None,
                    expected_task_id: str | None = None,
                    expected_task_input_digest: str | None = None,
                    expected_task_expected_digest: str | None = None,
                    expected_task_binding_digest: str | None = None,
                    **expected_extra) -> dict:
    """Verify a CKRS v0.5.0 OutcomeContract/JIT run and return a binding receipt."""
    _aliases = {
        "request_id": "expected_request_id",
        "brief_digest": "expected_brief_digest",
        "scope_id": "expected_scope_id",
        "scope_digest": "expected_scope_digest",
        "plan_id": "expected_plan_id",
        "plan_revision": "expected_plan_revision",
        "task_id": "expected_task_id",
        "task_input_digest": "expected_task_input_digest",
        "task_expected_digest": "expected_task_expected_digest",
        "task_binding_digest": "expected_task_binding_digest",
    }
    _nested_aliases = {
        "request": ("request_id",),
        "brief": ("brief_digest",),
        "scope": ("scope_id", "scope_digest"),
        "plan": ("plan_id", "plan_revision", "plan_digest"),
        "task": ("task_id", "task_input_digest", "task_expected_digest",
                 "task_binding_digest"),
    }
    _nested_aliases.update({
        "expected_request": _nested_aliases["request"],
        "expected_brief": _nested_aliases["brief"],
        "expected_scope": _nested_aliases["scope"],
        "expected_plan": _nested_aliases["plan"],
        "expected_task": _nested_aliases["task"],
    })
    locals_map = {
        "expected_request_id": expected_request_id,
        "expected_brief_digest": expected_brief_digest,
        "expected_scope_id": expected_scope_id,
        "expected_scope_digest": expected_scope_digest,
        "expected_plan_id": expected_plan_id,
        "expected_plan_revision": expected_plan_revision,
        "expected_plan_digest": expected_plan_digest,
        "expected_task_id": expected_task_id,
        "expected_task_input_digest": expected_task_input_digest,
        "expected_task_expected_digest": expected_task_expected_digest,
        "expected_task_binding_digest": expected_task_binding_digest,
    }
    for key, value in expected_extra.items():
        if key in _aliases and locals_map[_aliases[key]] is None:
            locals_map[_aliases[key]] = value
            continue
        if key in _nested_aliases and isinstance(value, dict):
            for sub in _nested_aliases[key]:
                target = _aliases.get(sub, sub if sub.startswith("expected_") else "expected_" + sub)
                if locals_map.get(target) is None and sub in value:
                    locals_map[target] = value[sub]
            continue
        raise AESError("CKRS_V050_BINDING_INVALID",
                       f"未知 expected 參數：{key}")
    actual_expectations = {
        "expected_request_id": locals_map["expected_request_id"],
        "expected_brief_digest": locals_map["expected_brief_digest"],
        "expected_scope_id": locals_map["expected_scope_id"],
        "expected_scope_digest": locals_map["expected_scope_digest"],
        "expected_plan_id": locals_map["expected_plan_id"],
        "expected_plan_revision": locals_map["expected_plan_revision"],
        "expected_plan_digest": locals_map["expected_plan_digest"],
        "expected_task_id": locals_map["expected_task_id"],
        "expected_task_input_digest": locals_map["expected_task_input_digest"],
        "expected_task_expected_digest": locals_map["expected_task_expected_digest"],
        "expected_task_binding_digest": locals_map["expected_task_binding_digest"],
    }
    if not isinstance(mission_id, str) or not mission_id.strip():
        raise AESError("CKRS_V050_BINDING_INVALID", "mission_id 必須非空")
    for name, value in (("goal_digest", goal_digest), ("plan_digest", plan_digest)):
        if not isinstance(value, str) or not SHA64.match(value):
            raise AESError("CKRS_V050_BINDING_INVALID", f"{name} 必須是 64 hex")
    for key in ("expected_brief_digest", "expected_scope_digest",
                "expected_plan_digest", "expected_task_input_digest",
                "expected_task_expected_digest", "expected_task_binding_digest"):
        _require_expected_digest(actual_expectations[key], key)
    plan_revision_expect = actual_expectations["expected_plan_revision"]
    if plan_revision_expect is not None:
        if (isinstance(plan_revision_expect, bool)
                or not isinstance(plan_revision_expect, int)
                or plan_revision_expect < 1):
            raise AESError("CKRS_V050_BINDING_INVALID",
                           "expected_plan_revision 必須是正整數")

    root = Path(run_dir).resolve()
    if not root.is_dir():
        raise AESError("CKRS_V050_BINDING_INVALID", "run_dir 不存在")

    # Strictly reject the deprecated v0.6.x shape rather than letting a mixed
    # run claim v0.5 compatibility.
    for legacy_name in ("research-gate.json", "host-activation.json",
                        "host-completion.json", "goal-card.json", "execplan.json"):
        if (root / legacy_name).exists():
            raise AESError("CKRS_V050_BINDING_INVALID",
                           f"偵測到 deprecated v0.6.x artifact：{legacy_name}")

    brief_path = _safe_child(root, "brief.json", "brief.json")
    jit_path = _safe_child(root, "jit-state.json", "jit-state.json")
    audit_path = _safe_child(root, "report-audit.json", "report-audit.json")
    summary_path = _safe_child(root, "query-summary.json", "query-summary.json")
    manifest_path = _safe_child(root, "delivery-manifest.json", "delivery-manifest.json")

    brief = _load_object(brief_path, "brief.json")
    if brief.get("kind") != "ResearchBrief" or not isinstance(brief.get("outcome_contract"), dict):
        raise AESError("CKRS_V050_BINDING_INVALID", "brief.json 不是 v0.5 ResearchBrief/OutcomeContract")
    if brief.get("schema_version") != 1:
        raise AESError("CKRS_V050_BINDING_INVALID", "brief.schema_version 必須是 1")
    if brief.get("status") != "READY_FOR_RESEARCH":
        raise AESError("CKRS_V050_BINDING_INVALID", "brief.status 必須是 v0.5 READY_FOR_RESEARCH")

    brief_sha = _sha256_file(brief_path)
    if actual_expectations["expected_brief_digest"] is not None:
        if actual_expectations["expected_brief_digest"] != brief_sha:
            raise AESError("CKRS_V050_BINDING_INVALID", "brief_digest 與期望值不符")
    if actual_expectations["expected_request_id"] is not None:
        found = _lookup_brief_field(brief, ("request_id",))
        if found is _MISSING or found != actual_expectations["expected_request_id"]:
            raise AESError("CKRS_V050_BINDING_INVALID", "request_id 與期望值不符或未綁定")
    scope = brief.get("scope")
    if scope is None and actual_expectations["expected_scope_id"] is None \
            and actual_expectations["expected_scope_digest"] is None:
        scope = {}
    elif not isinstance(scope, dict):
        raise AESError("CKRS_V050_BINDING_INVALID", "brief.scope 必須是物件")
    scope_digest = canonical_digest(scope)
    if actual_expectations["expected_scope_id"] is not None:
        found = scope.get("scope_id")
        if found is None:
            found = _lookup_brief_field(brief, ("scope_id",))
        if found is _MISSING or found != actual_expectations["expected_scope_id"]:
            raise AESError("CKRS_V050_BINDING_INVALID", "scope_id 與期望值不符或未綁定")
    if actual_expectations["expected_scope_digest"] is not None:
        if actual_expectations["expected_scope_digest"] != scope_digest:
            raise AESError("CKRS_V050_BINDING_INVALID", "scope_digest 與期望值不符")
    if "scope_digest" in brief and brief.get("scope_digest") != scope_digest:
        raise AESError("CKRS_V050_BINDING_INVALID", "brief.scope_digest 與 brief.scope 不符")
    if actual_expectations["expected_plan_digest"] is not None:
        if actual_expectations["expected_plan_digest"] != plan_digest:
            raise AESError("CKRS_V050_BINDING_INVALID", "plan_digest 與期望值不符")
    brief_plan_digest = _lookup_brief_field(brief, ("plan_digest",))
    if brief_plan_digest is not _MISSING and brief_plan_digest != plan_digest:
        raise AESError("CKRS_V050_BINDING_INVALID", "brief.plan_digest 與父 plan_digest 不符")
    if actual_expectations["expected_plan_id"] is not None:
        found = _lookup_brief_field(brief, ("plan_id",))
        if found is _MISSING or found != actual_expectations["expected_plan_id"]:
            raise AESError("CKRS_V050_BINDING_INVALID", "plan_id 與期望值不符或未綁定")
    if plan_revision_expect is not None:
        found = _lookup_brief_field(brief, ("plan_revision", "revision"))
        if found is _MISSING or found != plan_revision_expect:
            raise AESError("CKRS_V050_BINDING_INVALID", "plan_revision 與期望值不符或未綁定")
    if actual_expectations["expected_task_id"] is not None:
        found = _lookup_brief_field(brief, ("task_id",))
        if found is _MISSING or found != actual_expectations["expected_task_id"]:
            raise AESError("CKRS_V050_BINDING_INVALID", "task_id 與期望值不符或未綁定")
    if actual_expectations["expected_task_input_digest"] is not None:
        found = _lookup_brief_field(brief, ("task_input_digest", "input_digest"))
        if found is _MISSING or found != actual_expectations["expected_task_input_digest"]:
            raise AESError("CKRS_V050_BINDING_INVALID", "task_input_digest 與期望值不符或未綁定")
    if actual_expectations["expected_task_expected_digest"] is not None:
        found = _lookup_brief_field(brief, ("task_expected_digest", "expected_digest"))
        if found is _MISSING or found != actual_expectations["expected_task_expected_digest"]:
            raise AESError("CKRS_V050_BINDING_INVALID", "task_expected_digest 與期望值不符或未綁定")
    if actual_expectations["expected_task_binding_digest"] is not None:
        found = _lookup_brief_field(brief, ("task_binding_digest",))
        if found is _MISSING:
            task_doc = _lookup_brief_field(brief, ("task",))
            task_id = _lookup_brief_field(brief, ("task_id",))
            input_digest = _lookup_brief_field(brief, ("task_input_digest", "input_digest"))
            expected_digest = _lookup_brief_field(brief, ("task_expected_digest", "expected_digest"))
            if isinstance(task_doc, dict):
                found = canonical_digest(task_doc)
            elif task_id is not _MISSING and input_digest is not _MISSING and expected_digest is not _MISSING:
                found = canonical_digest({
                    "task_id": task_id,
                    "task_input_digest": input_digest,
                    "task_expected_digest": expected_digest,
                })
        if found is _MISSING or found != actual_expectations["expected_task_binding_digest"]:
            raise AESError("CKRS_V050_BINDING_INVALID",
                           "task_binding_digest 與期望值不符或未綁定")
    jit = _load_object(jit_path, "jit-state.json")
    if jit.get("schema_version") != 1:
        raise AESError("CKRS_V050_BINDING_INVALID", "jit.schema_version 必須是 1")
    if jit.get("kind") != "OutcomeJitDag" or jit.get("status") != "COMPLETE":
        raise AESError("CKRS_V050_BINDING_INVALID", "jit-state 不是 COMPLETE OutcomeJitDag")
    if jit.get("brief_sha256") != brief_sha:
        raise AESError("CKRS_V050_BINDING_INVALID", "jit.brief_sha256 與 brief.json 不符")
    nodes = jit.get("nodes")
    if not isinstance(nodes, dict):
        raise AESError("CKRS_V050_BINDING_INVALID", "jit.nodes 必須是物件")
    for node_id in REQUIRED_DONE_NODES:
        node = nodes.get(node_id)
        if not isinstance(node, dict) or node.get("status") != "DONE":
            raise AESError("CKRS_V050_BINDING_INVALID", f"JIT node {node_id} 尚未 DONE")
    triggered = jit.get("triggered")
    if not isinstance(triggered, bool):
        raise AESError("CKRS_V050_BINDING_INVALID", "jit.triggered 必須是布林")
    o6 = nodes.get("O6")
    if triggered:
        if not isinstance(o6, dict) or o6.get("status") != "DONE":
            raise AESError("CKRS_V050_BINDING_INVALID", "triggered=true 但 O6 尚未 DONE")
    else:
        if not isinstance(o6, dict) or o6.get("status") != "NOT_TRIGGERED":
            raise AESError("CKRS_V050_BINDING_INVALID", "triggered=false 時 O6 必須是 NOT_TRIGGERED")
    for gap_node in ("O1b", "O3b"):
        node = nodes.get(gap_node)
        if node is not None and (not isinstance(node, dict) or node.get("status") != "DONE"):
            raise AESError("CKRS_V050_BINDING_INVALID", f"JIT gap node {gap_node} 未完成")
    if jit.get("required_missing"):
        raise AESError("CKRS_V050_BINDING_INVALID", "jit.required_missing 非空")

    summary = _load_object(summary_path, "query-summary.json")
    if (summary.get("schema_version") != 1 or summary.get("kind") != "QuerySummary"
            or summary.get("ok") is not True
            or summary.get("computed_from_ledgers") is not True
            or summary.get("errors")):
        raise AESError("CKRS_V050_BINDING_INVALID", "query-summary 不是乾淨 ledger 重算結果")

    manifest = _load_object(manifest_path, "delivery-manifest.json")
    mv = _verify_manifest(root, manifest)
    _check_evidence_results(root, mv.get("declared_paths") or [])
    audit = _load_object(audit_path, "report-audit.json")
    if (audit.get("schema_version") != 1 or audit.get("kind") != "ReportAudit"
            or audit.get("ok") is not True
            or audit.get("errors") or audit.get("missing_dimensions")):
        raise AESError("CKRS_V050_BINDING_INVALID", "report-audit 非 ok 或有 errors/missing_dimensions")
    if audit.get("report_ref") != mv["canonical_report"]:
        raise AESError("CKRS_V050_BINDING_INVALID", "report-audit.report_ref 與 manifest canonical_report 不符")
    if audit.get("report_sha256") != mv["canonical_sha256"]:
        raise AESError("CKRS_V050_BINDING_INVALID", "report-audit sha256 與 manifest canonical report 不符")

    return {
        "schema_version": 1,
        "kind": "AES_CKRS_V050_BINDING_RECEIPT",
        "created_at": utcnow(),
        "ok": True,
        "contract_family": "ckrs-v0.5.0",
        "plugin_binding": {
            "id": "ckrs",
            "version": CKRS_VERSION,
            "plugin_tree_sha256": CKRS_PLUGIN_TREE,
            "identity_basis": "AES_PROFILE_AND_V050_CONTRACT_SHAPE_NOT_RUN_ATTESTATION",
        },
        "mission_id": mission_id.strip(),
        "parent": {"goal_digest": goal_digest, "plan_digest": plan_digest},
        "child_ckrs_run": {
            "run_ref": root.name,
            "brief_sha256": brief_sha,
            "jit_state_sha256": _sha256_file(jit_path),
            "report_audit_sha256": _sha256_file(audit_path),
            "query_summary_sha256": _sha256_file(summary_path),
            "delivery_manifest_sha256": _sha256_file(manifest_path),
            "canonical_report": mv["canonical_report"],
            "canonical_report_sha256": mv["canonical_sha256"],
            "files_manifest_verified": mv["files_verified"],
            "jit_status": "COMPLETE",
        },
        "checks": {
            "brief_jit_bound": True,
            "jit_complete": True,
            "triggered_challenge_complete": (
                (triggered is False and o6.get("status") == "NOT_TRIGGERED")
                or (triggered is True and o6.get("status") == "DONE")
            ),
            "query_summary_computed": True,
            "report_audit_ok": True,
            "report_hash_bound": True,
            "manifest_verified": True,
            "run_binding_verified": True,
        },
        "host_authenticity_verified": False,
        "acceptance_scope": "LOCAL_TEST_ENV_ONLY_STRUCTURAL",
        "limitations": [
            "File/hash consistency only; does not prove semantic truth or research quality.",
            "Plugin identity is bound by AES profile and v0.5 contract shape, not a cryptographic run attestation.",
            "Parent digests are caller-declared mission identifiers; AES activation rechecks them against GoalCard/ExecPlan.",
        ],
    }
