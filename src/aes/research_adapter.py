"""CKRS v0.5.0 research request/collect/handoff adapter (R2-P6)."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from . import ckrs_v050_bridge
from .control_ledger import (bump_revision, canonical_digest, is_hex64,
                             read_connection, require_hex64, require_str, tx,
                             utcnow, safe_write_json)
from .orchestration import AESError
from .host_adapter import CLAIM_CEILING

CKRS_VERSION = "0.9.0"
CKRS_BASELINE_TREE = "7ed12f868107d82673d44a333c0cb4d9a499a3e1efd0271f8bdeaf365e2236aa"
CKRS_CANDIDATE_TREE = "7ed12f868107d82673d44a333c0cb4d9a499a3e1efd0271f8bdeaf365e2236aa"
LEGACY_NAMES = (
    "research-gate.json", "goal-card.json", "execplan.json",
    "host-activation.json", "host-activation-probe.json", "host-completion.json",
    "closeout-receipt.json", "tool-budget.json", "host-receipt-activation.json",
    "host-receipt-completion.json",
)


def default_ckrs_root() -> Path:
    env = os.environ.get("AES_CKRS_ROOT")
    if env:
        return Path(env)
    p = Path(__file__).resolve().parents[3] / "AES-CKRS" / "plugin-dist" / "ckrs"
    return p


def ckrs_identity(ckrs_root: str | Path | None = None, *,
                  allow_candidate_tree: bool = True) -> dict:
    root = Path(ckrs_root) if ckrs_root else default_ckrs_root()
    script = root / "scripts" / "ckrs.py"
    if not script.is_file():
        raise AESError("CKRS_UNAVAILABLE", f"找不到 CKRS CLI：{script}")
    p = subprocess.run([sys.executable, "-B", str(script), "version"],
                       cwd=str(root), capture_output=True, text=True, timeout=30,
                       encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise AESError("CKRS_UNAVAILABLE", f"CKRS version exit {p.returncode}")
    try:
        data = json.loads(p.stdout)
    except Exception as exc:  # noqa: BLE001
        raise AESError("CKRS_IDENTITY_INVALID", f"CKRS version JSON 無效：{exc}") from exc
    if (data.get("name") != "ckrs" or data.get("version") != CKRS_VERSION
            or data.get("runtime_dependency_on_pa_ases") is not False):
        raise AESError("CKRS_IDENTITY_INVALID", "CKRS 不是 v0.9.0 或依賴 PA-ASES")
    tree = data.get("plugin_tree_sha256")
    if not is_hex64(tree):
        raise AESError("CKRS_IDENTITY_INVALID", "plugin_tree_sha256 無效")
    candidate = tree != CKRS_BASELINE_TREE
    if candidate and (not allow_candidate_tree or tree != CKRS_CANDIDATE_TREE):
        raise AESError("CKRS_IDENTITY_INVALID",
                       "plugin tree 既非 baseline pin 也非已滾動的 candidate tree")
    return {
        "id": "ckrs",
        "version": CKRS_VERSION,
        "plugin_tree_sha256": tree,
        "runtime_dependency_on_pa_ases": False,
        "identity_basis": "AES_PROFILE_AND_V050_CONTRACT_SHAPE_NOT_RUN_ATTESTATION",
        "candidate_plugin_tree": candidate,
    }


def _file_sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def create_request(out_dir: str | Path, question: str, scope_json: str | Path | dict | None = None,
                   *, mission_id: str | None = None, request_id: str | None = None,
                   ckrs_root: str | Path | None = None, state_path: str | Path | None = None,
                   intent_ledger: dict | None = None,
                   intent_projection_id: str | None = None,
                   intent_derived_from: dict | None = None,
                   intent_binding_required: bool = False) -> dict:
    question = require_str(question, "RESEARCH_REQUEST_INVALID", "question")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    root = Path(ckrs_root) if ckrs_root else default_ckrs_root()
    script = root / "scripts" / "ckrs.py"
    identity = ckrs_identity(root)
    if isinstance(scope_json, (str, Path)):
        scope_text = Path(scope_json).read_text(encoding="utf-8") if Path(scope_json).is_file() else str(scope_json)
    elif isinstance(scope_json, dict):
        scope_text = json.dumps(scope_json, ensure_ascii=False)
    else:
        scope_text = ""
    if not scope_text.strip():
        raise AESError("RESEARCH_REQUEST_INVALID", "scope_json 必須提供已授權 scope")
    if not (out / "brief.json").is_file():
        p = subprocess.run(
            [sys.executable, "-B", str(script), "brief", "--question", question,
             "--scope-json", scope_text, "--out", str(out / "brief.json")],
            cwd=str(root), capture_output=True, text=True, timeout=60,
            encoding="utf-8", errors="replace")
        if p.returncode != 0:
            raise AESError("CKRS_REQUEST_FAILED", f"CKRS brief exit {p.returncode}: {p.stderr[-300:]}")
    if not (out / "jit-state.json").is_file():
        p = subprocess.run(
            [sys.executable, "-B", str(script), "jit-init", "--brief-file", str(out / "brief.json"),
             "--out", str(out)],
            cwd=str(root), capture_output=True, text=True, timeout=60,
            encoding="utf-8", errors="replace")
        if p.returncode != 0:
            raise AESError("CKRS_REQUEST_FAILED", f"CKRS jit-init exit {p.returncode}: {p.stderr[-300:]}")
    brief_path = out / "brief.json"
    try:
        brief = json.loads(brief_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise AESError("RESEARCH_REQUEST_INVALID", f"brief.json 無效：{exc}") from exc
    if brief.get("kind") != "ResearchBrief" or brief.get("status") != "READY_FOR_RESEARCH":
        raise AESError("RESEARCH_REQUEST_INVALID", "brief 不是 READY_FOR_RESEARCH ResearchBrief")
    brief_digest = _file_sha(brief_path)
    request_id = request_id or ("req-" + canonical_digest({
        "mission_id": mission_id, "question": question, "brief_digest": brief_digest,
    })[:16])
    body = {
        "schema_version": 1,
        "kind": "CKRSResearchRequest",
        "request_id": request_id,
        "mission_id": mission_id,
        "question": question,
        "scope_id": (brief.get("scope") or {}).get("scope_id"),
        "brief_digest": brief_digest,
        "policy_binding": identity,
    }
    if intent_ledger is not None or intent_binding_required or \
            intent_projection_id or intent_derived_from:
        if intent_ledger is None:
            raise AESError("INTENT_LEDGER_MISSING",
                           "intent-bound ResearchRequest 需要 PA intent ledger")
        from .intent_binding_v1 import validate_intent_ledger
        validation = validate_intent_ledger(intent_ledger)
        body["intent_ledger_digest"] = validation["ledger_digest"]
        if intent_projection_id is not None:
            body["intent_projection_id"] = intent_projection_id
        if intent_derived_from is not None:
            body["derived_from"] = intent_derived_from
        from .intent_binding_v1 import validate_research_request_intent
        binding = validate_research_request_intent(body, intent_ledger, strict=True)
        body["intent_binding_digest"] = binding["binding_digest"]
    body["request_digest"] = canonical_digest(body)
    body["created_at"] = utcnow()
    if state_path is not None:
        with tx(state_path) as con:
            existing = con.execute("SELECT request_json FROM research_requests WHERE request_id=?",
                                   (request_id,)).fetchone()
            if existing is not None:
                old = json.loads(existing["request_json"])
                if old.get("request_digest") == body["request_digest"]:
                    return old
                raise AESError("RESEARCH_REQUEST_CONFLICT", "request_id 已有不同 digest")
            con.execute(
                "INSERT INTO research_requests(request_id,mission_id,scope_id,question,"
                "request_digest,request_json,created_at) VALUES(?,?,?,?,?,?,?)",
                (request_id, mission_id, body.get("scope_id"), question,
                 body["request_digest"], json.dumps(body, ensure_ascii=False, sort_keys=True),
                 body["created_at"]),
            )
            bump_revision(con)
    safe_write_json(out / "request.json", body)
    return {**body, "ok": True, "brief_path": str(brief_path)}


def _legacy_artifacts(run_dir: Path) -> list[str]:
    found = []
    for p in run_dir.rglob("*"):
        if not p.is_file():
            continue
        name = p.name
        if name in LEGACY_NAMES or name.startswith("host-receipt-") or name.startswith("host-activation"):
            found.append(p.relative_to(run_dir).as_posix())
    return sorted(found)


def _open_state(state_path: str | Path | None):
    if state_path is None:
        raise AESError("HANDOFF_INVALID", "collect/verify 需要 state_path（SQLite control ledger）")
    p = Path(state_path)
    try:
        if p.is_symlink() or not p.is_file():
            raise AESError("HANDOFF_INVALID", f"state_path 不存在或不是一般檔案：{p}")
        return p, read_connection(p)
    except AESError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise AESError("HANDOFF_INVALID", f"state_path 無法讀取：{exc}") from exc


def _binding_query(con, *, request_id: str, mission_id: str, brief_digest: str,
                   scope_id: str, scope_digest: str, plan_id: str,
                   plan_revision: int, plan_digest: str, goal_digest: str,
                   task_id: str, task_input_digest: str,
                   task_expected_digest: str, lane_id: str) -> dict:
    """Re-query the AES control ledger and bind request/scope/plan/task."""
    request_row = con.execute(
        "SELECT * FROM research_requests WHERE request_id=?", (request_id,)
    ).fetchone()
    if request_row is None:
        raise AESError("RESEARCH_REQUEST_NOT_FOUND",
                       f"research request 從未 issued：{request_id}")
    if request_row["mission_id"] != mission_id:
        raise AESError("RESEARCH_REQUEST_MISMATCH",
                       "research_requests.mission_id 不符")
    try:
        request_doc = json.loads(request_row["request_json"])
    except Exception as exc:  # noqa: BLE001
        raise AESError("RESEARCH_REQUEST_MISMATCH",
                       f"research_requests.request_json 無效：{exc}") from exc
    if (not isinstance(request_doc, dict)
            or request_doc.get("kind") != "CKRSResearchRequest"
            or request_doc.get("schema_version") != 1
            or request_doc.get("request_id") != request_id
            or request_doc.get("mission_id") != mission_id):
        raise AESError("RESEARCH_REQUEST_MISMATCH", "request identity/mission 不符")
    request_json_digest = request_doc.get("request_digest")
    if (not is_hex64(request_json_digest)
            or request_row["request_digest"] != request_json_digest):
        raise AESError("RESEARCH_REQUEST_MISMATCH", "request_digest 不符")
    request_body = {k: v for k, v in request_doc.items()
                    if k not in ("request_digest", "created_at")}
    if canonical_digest(request_body) != request_json_digest:
        raise AESError("RESEARCH_REQUEST_MISMATCH", "request_json digest tamper")
    if request_doc.get("brief_digest") != brief_digest:
        raise AESError("RESEARCH_REQUEST_MISMATCH",
                       "research request 的 brief_digest 與 run brief 不符")
    if (request_row["scope_id"] != scope_id
            or request_doc.get("scope_id") != scope_id):
        raise AESError("RESEARCH_REQUEST_MISMATCH",
                       "research request 的 scope_id 與 run scope 不符")

    plan_row = con.execute("SELECT * FROM plans WHERE plan_id=?", (plan_id,)).fetchone()
    if plan_row is None:
        raise AESError("PLAN_NOT_FOUND", f"plan 不存在：{plan_id}")
    if plan_row["mission_id"] != mission_id:
        raise AESError("PLAN_REVISION_MISMATCH", "plans.mission_id 不符")
    rev_row = con.execute(
        "SELECT * FROM plan_revisions WHERE plan_id=? AND revision=?",
        (plan_id, plan_revision),
    ).fetchone()
    if rev_row is None:
        raise AESError("PLAN_REVISION_NOT_FOUND",
                       f"plan revision 不存在：{plan_id}@{plan_revision}")
    if (rev_row["mission_id"] != mission_id
            or rev_row["plan_id"] != plan_id
            or rev_row["revision"] != plan_revision
            or rev_row["digest"] != plan_digest):
        raise AESError("PLAN_REVISION_MISMATCH", "plan revision row 不符")
    try:
        revision_doc = json.loads(rev_row["plan_json"])
    except Exception as exc:  # noqa: BLE001
        raise AESError("PLAN_REVISION_MISMATCH",
                       f"plan_json 無效：{exc}") from exc
    if isinstance(revision_doc, dict):
        if "kind" in revision_doc and revision_doc.get("kind") != "PLAN_REVISION":
            raise AESError("PLAN_REVISION_MISMATCH", "plan revision kind 不符")
        if "plan_id" in revision_doc and revision_doc.get("plan_id") != plan_id:
            raise AESError("PLAN_REVISION_MISMATCH", "plan revision plan_id 不符")
        if "revision" in revision_doc and revision_doc.get("revision") != plan_revision:
            raise AESError("PLAN_REVISION_MISMATCH", "plan revision revision 不符")
        if "mission_id" in revision_doc and revision_doc.get("mission_id") != mission_id:
            raise AESError("PLAN_REVISION_MISMATCH", "plan revision mission_id 不符")
        if "digest" in revision_doc and revision_doc.get("digest") != plan_digest:
            raise AESError("PLAN_REVISION_MISMATCH", "plan revision digest 欄位不符")
        if revision_doc.get("kind") == "PLAN_REVISION" and "digest" in revision_doc:
            recomputed_rev = canonical_digest({
                k: v for k, v in revision_doc.items()
                if k not in ("digest", "status", "superseded_at")
            })
            if recomputed_rev != plan_digest:
                raise AESError("PLAN_REVISION_MISMATCH", "plan revision digest tamper")
        tasks = revision_doc.get("tasks")
    elif isinstance(revision_doc, list):
        tasks = revision_doc
    else:
        raise AESError("PLAN_REVISION_MISMATCH", "plan_json 形狀不符")
    if not isinstance(tasks, list) or not tasks:
        raise AESError("TASK_BINDING_NOT_FOUND", "plan revision 沒有 task 清單")
    matches = [t for t in tasks if isinstance(t, dict) and t.get("task_id") == task_id]
    if not matches:
        raise AESError("TASK_BINDING_NOT_FOUND",
                       f"plan revision 找不到 task_id：{task_id}")
    if len(matches) != 1:
        raise AESError("TASK_BINDING_MISMATCH", f"task_id 重複：{task_id}")
    task_spec = matches[0]
    if task_spec.get("input_digest") != task_input_digest:
        raise AESError("TASK_BINDING_MISMATCH",
                       f"task {task_id} input_digest 不符")
    expected = task_spec.get("expected")
    if not isinstance(expected, str) or not expected.strip():
        raise AESError("TASK_BINDING_MISMATCH", f"task {task_id} expected 無效")
    expected_candidates = {
        canonical_digest(expected),
        hashlib.sha256(expected.encode("utf-8")).hexdigest(),
    }
    if is_hex64(task_spec.get("expected_digest")):
        expected_candidates.add(task_spec["expected_digest"])
    if task_expected_digest not in expected_candidates:
        raise AESError("TASK_BINDING_MISMATCH",
                       f"task {task_id} expected digest 不符")
    task_spec_digest = canonical_digest(task_spec)

    request_binding = {
        "request_id": request_id,
        "mission_id": mission_id,
        "brief_digest": brief_digest,
        "scope_id": scope_id,
        "scope_digest": scope_digest,
        "request_digest": request_json_digest,
    }
    scope_binding = {"scope_id": scope_id, "scope_digest": scope_digest}
    plan_binding = {
        "mission_id": mission_id,
        "plan_id": plan_id,
        "plan_revision": plan_revision,
        "plan_digest": plan_digest,
        "goal_digest": goal_digest,
    }
    task_binding = {
        "mission_id": mission_id,
        "plan_id": plan_id,
        "plan_revision": plan_revision,
        "plan_digest": plan_digest,
        "task_id": task_id,
        "task_input_digest": task_input_digest,
        "task_expected_digest": task_expected_digest,
        "task_spec_digest": task_spec_digest,
        "lane_id": lane_id,
    }
    request_binding_digest = canonical_digest(request_binding)
    scope_binding_digest = canonical_digest(scope_binding)
    plan_binding_digest = canonical_digest(plan_binding)
    task_binding_digest = canonical_digest(task_binding)
    binding_digest = canonical_digest({
        "request": request_binding_digest,
        "scope": scope_binding_digest,
        "plan": plan_binding_digest,
        "task": task_binding_digest,
    })
    return {
        "request_doc": request_doc,
        "request_digest": request_json_digest,
        "scope_id": scope_id,
        "scope_digest": scope_digest,
        "task_spec_digest": task_spec_digest,
        "request_binding_digest": request_binding_digest,
        "scope_binding_digest": scope_binding_digest,
        "plan_binding_digest": plan_binding_digest,
        "task_binding_digest": task_binding_digest,
        "binding_digest": binding_digest,
    }


def collect_handoff(state_path: str | Path | None, run_dir: str | Path, *,
                    request_id: str, mission_id: str, goal_digest: str,
                    plan_id: str, plan_revision: int, plan_digest: str,
                    lane_id: str = "research-lane", task_id: str | None = None,
                    task_input_digest: str | None = None,
                    task_expected_digest: str | None = None,
                    evidence_ref: str | None = None,
                    intent_ledger: dict | None = None,
                    intent_projection_id: str | None = None,
                    freeze_markers: list[str] | None = None,
                    decision_pending: list[str] | None = None,
                    intent_binding_required: bool = False) -> dict:
    request_id = require_str(request_id, "HANDOFF_INVALID", "request_id")
    mission_id = require_str(mission_id, "HANDOFF_INVALID", "mission_id")
    require_hex64(goal_digest, "HANDOFF_INVALID", "goal_digest")
    require_str(plan_id, "HANDOFF_INVALID", "plan_id")
    if isinstance(plan_revision, bool) or not isinstance(plan_revision, int) or plan_revision < 1:
        raise AESError("HANDOFF_INVALID", "plan_revision 必須是正整數")
    require_hex64(plan_digest, "HANDOFF_INVALID", "plan_digest")
    root = Path(run_dir).resolve()
    if not root.is_dir():
        raise AESError("HANDOFF_INVALID", "run_dir 不存在")
    legacy = _legacy_artifacts(root)
    if legacy:
        raise AESError("CKRS_LEGACY_0_6_REJECTED",
                       f"偵測到 legacy 0.6.x artifacts：{legacy[:5]}")
    lane_id = require_str(lane_id, "HANDOFF_INVALID", "lane_id")
    task_id = require_str(task_id, "HANDOFF_INVALID", "task_id")
    require_hex64(task_input_digest, "HANDOFF_INVALID", "task_input_digest")
    require_hex64(task_expected_digest, "HANDOFF_INVALID", "task_expected_digest")
    binding = ckrs_v050_bridge.verify_and_bind(root, mission_id, goal_digest, plan_digest)
    child = binding["child_ckrs_run"]
    audit = json.loads((root / "report-audit.json").read_text(encoding="utf-8"))
    brief = json.loads((root / "brief.json").read_text(encoding="utf-8"))
    if not isinstance(brief.get("scope"), dict):
        raise AESError("HANDOFF_INVALID", "run brief 缺少 scope")
    scope_id = brief["scope"].get("scope_id")
    if not isinstance(scope_id, str) or not scope_id.strip():
        raise AESError("HANDOFF_INVALID", "run brief scope_id 必須非空")
    scope_id = scope_id.strip()
    scope_digest = canonical_digest(brief["scope"])
    state_file, con = _open_state(state_path)
    try:
        db_bindings = _binding_query(
            con, request_id=request_id, mission_id=mission_id,
            brief_digest=child["brief_sha256"], scope_id=scope_id,
            scope_digest=scope_digest, plan_id=plan_id,
            plan_revision=plan_revision, plan_digest=plan_digest,
            goal_digest=goal_digest, task_id=task_id,
            task_input_digest=task_input_digest,
            task_expected_digest=task_expected_digest, lane_id=lane_id,
        )
    finally:
        con.close()
    warnings = list(audit.get("warnings") or [])
    if evidence_ref is not None:
        ev = Path(evidence_ref).as_posix()
        if ev.startswith("/") or ".." in Path(ev).parts or ev.startswith("file:"):
            raise AESError("HANDOFF_INVALID", "evidence_ref 必須是 run 內相對 POSIX 路徑")
        evp = root / ev
        if not evp.is_file():
            raise AESError("HANDOFF_INVALID", "evidence_ref 不存在於 run dir")
        ev_digest = _file_sha(evp)
    else:
        ev_digest = None
    handoff = {
        "schema_version": 1,
        "kind": "CKRSResearchHandoff",
        "ok": True,
        "contract_family": "ckrs-v0.5.0",
        "status": "LOCAL_TEST_ENV_ONLY_STRUCTURAL",
        "request_id": request_id,
        "mission_id": mission_id,
        "request_digest": db_bindings["request_digest"],
        "scope_id": scope_id,
        "goal_digest": goal_digest,
        "plan_id": plan_id,
        "plan_revision": plan_revision,
        "plan_digest": plan_digest,
        "lane_id": lane_id,
        "task_id": task_id,
        "task_input_digest": task_input_digest,
        "task_expected_digest": task_expected_digest,
        "task_spec_digest": db_bindings["task_spec_digest"],
        "request_binding_digest": db_bindings["request_binding_digest"],
        "scope_binding_digest": db_bindings["scope_binding_digest"],
        "plan_binding_digest": db_bindings["plan_binding_digest"],
        "task_binding_digest": db_bindings["task_binding_digest"],
        "binding_digest": db_bindings["binding_digest"],
        "run_id": child["run_ref"],
        "plugin_binding": binding["plugin_binding"],
        "scope_digest": scope_digest,
        "outcome_contract_digest": canonical_digest(brief.get("outcome_contract")),
        "brief_digest": child["brief_sha256"],
        "jit_digest": child["jit_state_sha256"],
        "jit_status": child["jit_status"],
        "query_summary_digest": child["query_summary_sha256"],
        "report_audit_digest": child["report_audit_sha256"],
        "manifest_digest": child["delivery_manifest_sha256"],
        "canonical_report": child["canonical_report"],
        "canonical_report_digest": child["canonical_report_sha256"],
        "evidence_ref": evidence_ref,
        "evidence_digest": ev_digest,
        "warnings": warnings,
        "limitations": list(binding.get("limitations") or []) + list(audit.get("limitations") or []),
        "semantic_quality_status": "NOT_ASSESSED",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "created_at": utcnow(),
    }
    if intent_ledger is not None or intent_binding_required:
        if intent_ledger is None:
            raise AESError("INTENT_LEDGER_MISSING",
                           "intent-bound handoff 需要 PA intent ledger")
        from .intent_handoff_v1 import create_handoff_capsule, attach_capsule_to_handoff
        capsule = create_handoff_capsule(
            intent_ledger, projection_id=intent_projection_id,
            freeze_markers=freeze_markers, decision_pending=decision_pending,
        )
        handoff = attach_capsule_to_handoff(handoff, capsule)
    else:
        handoff["intent_fidelity"] = "UNVERIFIED_LEGACY"
    handoff["handoff_id"] = "res-" + canonical_digest({
        k: handoff[k] for k in ("request_id", "mission_id", "plan_id", "plan_revision",
                                 "plan_digest", "lane_id", "brief_digest", "manifest_digest")
    })[:16]
    handoff["handoff_digest"] = canonical_digest(
        {k: v for k, v in handoff.items() if k != "created_at"})
    with tx(state_file) as con:
        prior = con.execute(
            "SELECT * FROM research_handoffs WHERE request_id=?", (request_id,)).fetchone()
        if prior is not None:
            if prior["handoff_digest"] == handoff["handoff_digest"]:
                return {"ok": True, "handoff": json.loads(prior["handoff_json"]), "reused": True}
            raise AESError("HANDOFF_CONFLICT", "request_id 已有不同 handoff digest")
        con.execute(
            "INSERT INTO research_handoffs(handoff_id,request_id,mission_id,plan_id,"
            "plan_revision,lane_id,handoff_digest,handoff_json,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
            (handoff["handoff_id"], request_id, mission_id, plan_id, plan_revision,
             lane_id, handoff["handoff_digest"],
             json.dumps(handoff, ensure_ascii=False, sort_keys=True), handoff["created_at"]),
        )
        bump_revision(con)
    return {"ok": True, "handoff": handoff, "reused": False}


def verify_handoff(handoff: dict, *, state_path: str | Path | None = None,
                   run_dir: str | Path | None = None,
                   intent_ledger: dict | None = None,
                   intent_binding_required: bool = False) -> dict:
    if not isinstance(handoff, dict) or handoff.get("kind") != "CKRSResearchHandoff":
        raise AESError("HANDOFF_INVALID", "需要 CKRSResearchHandoff")
    if handoff.get("schema_version") != 1 or handoff.get("ok") is not True:
        raise AESError("HANDOFF_INVALID", "handoff schema_version/ok 不符")
    if handoff.get("contract_family") != "ckrs-v0.5.0":
        raise AESError("HANDOFF_INVALID", "handoff contract_family 不符")
    require_str(handoff.get("request_id"), "HANDOFF_INVALID", "request_id")
    require_str(handoff.get("mission_id"), "HANDOFF_INVALID", "mission_id")
    require_str(handoff.get("plan_id"), "HANDOFF_INVALID", "plan_id")
    if (isinstance(handoff.get("plan_revision"), bool)
            or not isinstance(handoff.get("plan_revision"), int)
            or handoff.get("plan_revision") < 1):
        raise AESError("HANDOFF_INVALID", "plan_revision 必須是正整數")
    require_str(handoff.get("lane_id"), "HANDOFF_INVALID", "lane_id")
    require_str(handoff.get("scope_id"), "HANDOFF_INVALID", "scope_id")
    require_str(handoff.get("task_id"), "HANDOFF_INVALID", "task_id")
    for key in ("goal_digest", "plan_digest", "brief_digest", "scope_digest",
                "request_digest", "task_input_digest", "task_expected_digest",
                "task_spec_digest", "request_binding_digest",
                "scope_binding_digest", "plan_binding_digest",
                "task_binding_digest", "binding_digest",
                "jit_digest", "query_summary_digest", "report_audit_digest",
                "manifest_digest", "canonical_report_digest"):
        require_hex64(handoff.get(key), "HANDOFF_INVALID", key)
    body = {k: v for k, v in handoff.items() if k not in ("handoff_digest", "created_at")}
    if handoff.get("handoff_digest") != canonical_digest(body):
        raise AESError("HANDOFF_INVALID", "handoff_digest 不符")
    expected_handoff_id = "res-" + canonical_digest({
        k: handoff[k] for k in ("request_id", "mission_id", "plan_id", "plan_revision",
                                 "plan_digest", "lane_id", "brief_digest", "manifest_digest")
    })[:16]
    if handoff.get("handoff_id") != expected_handoff_id:
        raise AESError("HANDOFF_INVALID", "handoff_id 不符")
    expected_scope_bind = canonical_digest({
        "scope_id": handoff["scope_id"], "scope_digest": handoff["scope_digest"],
    })
    if handoff["scope_binding_digest"] != expected_scope_bind:
        raise AESError("HANDOFF_INVALID", "scope_binding_digest 不符")
    expected_request_bind = canonical_digest({
        "request_id": handoff["request_id"],
        "mission_id": handoff["mission_id"],
        "brief_digest": handoff["brief_digest"],
        "scope_id": handoff["scope_id"],
        "scope_digest": handoff["scope_digest"],
        "request_digest": handoff["request_digest"],
    })
    if handoff["request_binding_digest"] != expected_request_bind:
        raise AESError("HANDOFF_INVALID", "request_binding_digest 不符")
    expected_plan_bind = canonical_digest({
        "mission_id": handoff["mission_id"],
        "plan_id": handoff["plan_id"],
        "plan_revision": handoff["plan_revision"],
        "plan_digest": handoff["plan_digest"],
        "goal_digest": handoff["goal_digest"],
    })
    if handoff["plan_binding_digest"] != expected_plan_bind:
        raise AESError("HANDOFF_INVALID", "plan_binding_digest 不符")
    expected_task_bind = canonical_digest({
        "mission_id": handoff["mission_id"],
        "plan_id": handoff["plan_id"],
        "plan_revision": handoff["plan_revision"],
        "plan_digest": handoff["plan_digest"],
        "task_id": handoff["task_id"],
        "task_input_digest": handoff["task_input_digest"],
        "task_expected_digest": handoff["task_expected_digest"],
        "task_spec_digest": handoff["task_spec_digest"],
        "lane_id": handoff["lane_id"],
    })
    if handoff["task_binding_digest"] != expected_task_bind:
        raise AESError("HANDOFF_INVALID", "task_binding_digest 不符")
    expected_binding = canonical_digest({
        "request": handoff["request_binding_digest"],
        "scope": handoff["scope_binding_digest"],
        "plan": handoff["plan_binding_digest"],
        "task": handoff["task_binding_digest"],
    })
    if handoff["binding_digest"] != expected_binding:
        raise AESError("HANDOFF_INVALID", "binding_digest 不符")
    if handoff.get("host_authenticity_verified") is not False:
        raise AESError("HANDOFF_INVALID", "host_authenticity_verified 必須 false")
    if handoff.get("semantic_quality_status") != "NOT_ASSESSED":
        raise AESError("HANDOFF_INVALID", "手動研究 handoff 不得宣稱語義品質 PASS")
    if handoff.get("jit_status") != "COMPLETE":
        raise AESError("HANDOFF_INVALID", "jit_status 必須 COMPLETE")
    if handoff.get("handoff_intent_capsule") is not None or intent_binding_required:
        from .intent_handoff_v1 import validate_handoff_intent
        validate_handoff_intent(handoff, ledger=intent_ledger, strict=True)
    elif handoff.get("intent_fidelity") not in (None, "UNVERIFIED_LEGACY"):
        raise AESError("HANDOFF_INVALID", "legacy handoff 不得標稱 bound/verified")
    if state_path is not None:
        state_file, con = _open_state(state_path)
        try:
            row = con.execute(
                "SELECT * FROM research_handoffs WHERE handoff_id=?",
                (handoff["handoff_id"],),
            ).fetchone()
            if row is None:
                raise AESError("HANDOFF_INVALID", "handoff 未持久化於 state DB")
            if (row["handoff_digest"] != handoff["handoff_digest"]
                    or row["request_id"] != handoff["request_id"]
                    or row["mission_id"] != handoff["mission_id"]
                    or row["plan_id"] != handoff["plan_id"]
                    or row["plan_revision"] != handoff["plan_revision"]):
                raise AESError("HANDOFF_INVALID", "DB 持久化 handoff identity 不符")
            stored = json.loads(row["handoff_json"])
            if (stored.get("handoff_digest") != handoff["handoff_digest"]
                    or canonical_digest({k: v for k, v in stored.items()
                                         if k not in ("created_at", "handoff_digest")})
                    != handoff["handoff_digest"]):
                raise AESError("HANDOFF_INVALID", "DB handoff_json tamper")
            db_bindings = _binding_query(
                con, request_id=handoff["request_id"],
                mission_id=handoff["mission_id"],
                brief_digest=handoff["brief_digest"],
                scope_id=handoff["scope_id"],
                scope_digest=handoff["scope_digest"],
                plan_id=handoff["plan_id"],
                plan_revision=handoff["plan_revision"],
                plan_digest=handoff["plan_digest"],
                goal_digest=handoff["goal_digest"],
                task_id=handoff["task_id"],
                task_input_digest=handoff["task_input_digest"],
                task_expected_digest=handoff["task_expected_digest"],
                lane_id=handoff["lane_id"],
            )
        finally:
            con.close()
        for key in ("request_digest", "task_spec_digest",
                    "request_binding_digest", "scope_binding_digest",
                    "plan_binding_digest", "task_binding_digest",
                    "binding_digest"):
            if db_bindings[key] != handoff[key]:
                raise AESError("HANDOFF_INVALID", f"{key} 與 DB 重查不符")
    if run_dir is not None:
        binding = ckrs_v050_bridge.verify_and_bind(
            run_dir, handoff["mission_id"], handoff["goal_digest"],
            handoff["plan_digest"], expected_brief_digest=handoff["brief_digest"],
            expected_scope_id=handoff["scope_id"],
            expected_scope_digest=handoff["scope_digest"],
        )
        child = binding["child_ckrs_run"]
        comparisons = {
            "run_id": (handoff.get("run_id"), child["run_ref"]),
            "brief_digest": (handoff["brief_digest"], child["brief_sha256"]),
            "jit_digest": (handoff["jit_digest"], child["jit_state_sha256"]),
            "query_summary_digest": (handoff["query_summary_digest"],
                                     child["query_summary_sha256"]),
            "report_audit_digest": (handoff["report_audit_digest"],
                                    child["report_audit_sha256"]),
            "manifest_digest": (handoff["manifest_digest"],
                                child["delivery_manifest_sha256"]),
            "canonical_report_digest": (handoff["canonical_report_digest"],
                                        child["canonical_report_sha256"]),
            "canonical_report": (handoff.get("canonical_report"),
                                 child["canonical_report"]),
        }
        for key, (actual, expected) in comparisons.items():
            if actual != expected:
                raise AESError("HANDOFF_INVALID", f"{key} 與 run_dir 不符")
    return handoff
