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
                             require_hex64, require_str, tx, utcnow,
                             safe_write_json)
from .orchestration import AESError
from .host_adapter import CLAIM_CEILING

CKRS_VERSION = "0.5.2"
CKRS_BASELINE_TREE = "1ba016ff9d32002b1c898bc53298ba5c5cf1c13cc970fa59670689e3b80faccc"
CKRS_CANDIDATE_TREE = "1ba016ff9d32002b1c898bc53298ba5c5cf1c13cc970fa59670689e3b80faccc"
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
        raise AESError("CKRS_IDENTITY_INVALID", "CKRS 不是 v0.5.2 或依賴 PA-ASES")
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
                   ckrs_root: str | Path | None = None, state_path: str | Path | None = None) -> dict:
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


def collect_handoff(state_path: str | Path | None, run_dir: str | Path, *,
                    request_id: str, mission_id: str, goal_digest: str,
                    plan_id: str, plan_revision: int, plan_digest: str,
                    lane_id: str = "research-lane", task_id: str | None = None,
                    task_input_digest: str | None = None,
                    task_expected_digest: str | None = None,
                    evidence_ref: str | None = None) -> dict:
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
    binding = ckrs_v050_bridge.verify_and_bind(root, mission_id, goal_digest, plan_digest)
    child = binding["child_ckrs_run"]
    audit = json.loads((root / "report-audit.json").read_text(encoding="utf-8"))
    brief = json.loads((root / "brief.json").read_text(encoding="utf-8"))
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
        "goal_digest": goal_digest,
        "plan_id": plan_id,
        "plan_revision": plan_revision,
        "plan_digest": plan_digest,
        "lane_id": lane_id,
        "task_id": task_id,
        "task_input_digest": task_input_digest,
        "task_expected_digest": task_expected_digest,
        "run_id": child["run_ref"],
        "plugin_binding": binding["plugin_binding"],
        "scope_digest": canonical_digest(brief.get("scope")),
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
    handoff["handoff_id"] = "res-" + canonical_digest({
        k: handoff[k] for k in ("request_id", "mission_id", "plan_id", "plan_revision",
                                 "plan_digest", "lane_id", "brief_digest", "manifest_digest")
    })[:16]
    handoff["handoff_digest"] = canonical_digest(
        {k: v for k, v in handoff.items() if k != "created_at"})
    if state_path is not None:
        with tx(state_path) as con:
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


def verify_handoff(handoff: dict) -> dict:
    if not isinstance(handoff, dict) or handoff.get("kind") != "CKRSResearchHandoff":
        raise AESError("HANDOFF_INVALID", "需要 CKRSResearchHandoff")
    body = {k: v for k, v in handoff.items() if k not in ("handoff_digest", "created_at")}
    if handoff.get("handoff_digest") != canonical_digest(body):
        raise AESError("HANDOFF_INVALID", "handoff_digest 不符")
    if handoff.get("host_authenticity_verified") is not False:
        raise AESError("HANDOFF_INVALID", "host_authenticity_verified 必須 false")
    if handoff.get("semantic_quality_status") != "NOT_ASSESSED":
        raise AESError("HANDOFF_INVALID", "手動研究 handoff 不得宣稱語義品質 PASS")
    return handoff
