from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

WS = Path(r"<WORKSPACE>")
ROOT = WS / "work" / "research-capability-formal-v2-2026.12.18"
TARGET = ROOT / "target-v2"
SRC = TARGET / "sources"
EVAL_CLI = (
    WS / "CKRS_RESEARCH_EVAL_2026.12.17" / "product" / "CKRS-research-eval"
    / "research-eval-plugin" / "plugin-dist" / "ckrs-research-eval"
    / "skills" / "ckrs-research-eval" / "scripts" / "research_eval.py"
)


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def write(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    SRC.mkdir(parents=True, exist_ok=True)
    suite = load(ROOT / "protocol" / "suite.json")
    freeze = load(ROOT / "FREEZE.json")
    base_eval_path = ROOT / "judging" / "baseline-evaluation-v2.json"
    attempt_score = load(base_eval_path)
    arms = attempt_score.get("arms") or {}
    native = arms.get("NATIVE-48")
    current = arms.get("CURRENT-022")
    if not native or not current or native.get("role") != "native" or current.get("role") != "current":
        raise SystemExit("v2 baseline arms missing in baseline evaluation")
    baseline_arms = {
        "schema_version": 1,
        "kind": "CKRSResearchFormalBaselineArms",
        "mission_id": suite["mission_id"],
        "suite_digest": suite["suite_digest"],
        "evidence_class": "FORMAL_PRE_UPGRADE_BASELINE_ARMS",
        "note": (
            "Native and current answers re-judged under the frozen v2 3-judge median/majority "
            "protocol before any v2 upgrade candidate run. Upgrade arm metrics excluded."
        ),
        "arms": {
            "NATIVE-48": {
                "role": "native", "version": native.get("version"),
                "toolchain": native.get("toolchain"), "metrics": native.get("metrics"),
                "mean_cost": native.get("mean_cost"),
                "completed_runs": native.get("completed_runs"),
                "observed_min_repeats": native.get("observed_min_repeats"),
            },
            "CURRENT-022": {
                "role": "current", "version": current.get("version"),
                "toolchain": current.get("toolchain"), "metrics": current.get("metrics"),
                "mean_cost": current.get("mean_cost"),
                "completed_runs": current.get("completed_runs"),
                "observed_min_repeats": current.get("observed_min_repeats"),
            },
        },
    }
    write(SRC / "baseline-arms.json", baseline_arms)
    shutil.copyfile(ROOT / "protocol" / "suite.json", SRC / "suite.json")
    protocol_note = {
        "schema_version": 1,
        "kind": "CKRSResearchFormalEvalMethod",
        "suite_digest": suite["suite_digest"],
        "task_count": 48,
        "strata": ["S1", "S2", "S3", "S4"],
        "repeats": 2,
        "arms": ["native", "current", "upgrade"],
        "judging": (
            "V2 common protocol: three fresh blind judges per 48-answer bundle, labels shuffled "
            "with pre-registered seed 2026121818, same rubric and calibrated verdict definitions; "
            "aggregation: hit=majority, depth=median, verdict=majority/median-severity, "
            "usability=median, critical_errors=median. All three arms re-judged under this protocol."
        ),
        "judge_protocol_digest": freeze["freeze_digest"],
        "objective_citation": (
            "All v2 answer files validated: JSON schema/task_id, file basename, line bounds, "
            "whitespace-normalized verbatim quote in range; 0 errors."
        ),
        "telemetry": (
            "Host-native subagent rollouts: token_count cumulative usage and per-task answer-file "
            "boundary (answer mtime + rollout sha256 + token before/after boundary) within each "
            "12-task stratum batch; no self-reported cost."
        ),
        "cost_policy": {
            "v2_primary": "mean_ratio <= 2.5 and p90_ratio <= 3.0",
            "max_policy": (
                "max ratio is diagnostic; if max > 3.0 only for <=2 traceable task x repeat "
                "boundaries and mean/p90 pass, v2 decision wrapper may classify "
                "UPGRADE_EFFECTIVE_UNDER_V2_OUTLIER_POLICY while also reporting the official "
                "research_eval.py compare verdict and digest; otherwise cost fails."
            ),
        },
        "threshold_calibration": (
            "V2 target is built from native/current baseline answers re-judged under the frozen "
            "3-judge protocol before any v2 upgrade candidate result. Quality thresholds unchanged: "
            "min_gain=0.01 on breadth/depth/overall_coverage/usability; correctness margin -0.02; "
            "traceability >=0.90; critical_errors=0; 48 tasks/4 strata/2 repeats/3 arms; "
            "high allowance mean<=2.5x and p90<=3.0x with registered max outlier policy."
        ),
    }
    write(SRC / "eval-method.json", protocol_note)
    sources = []
    for sid, name, role in (
        ("SUITE", "suite.json", "frozen_suite"),
        ("BASELINE-ARMS", "baseline-arms.json", "pre_upgrade_native_current_metrics"),
        ("EVAL-METHOD", "eval-method.json", "evaluation_method_and_calibration"),
    ):
        p = SRC / name
        sources.append({
            "id": sid, "path": f"sources/{name}", "sha256": sha(p),
            "bytes": p.stat().st_size, "benchmark": "CKRSResearchCapability48", "role": role,
        })
    metrics = ("correctness", "traceability", "breadth", "depth", "overall_coverage", "usability")
    observations = []
    for aid, role_label in (("NATIVE-48", "native"), ("CURRENT-022", "current")):
        m = baseline_arms["arms"][aid]["metrics"]
        for metric in metrics:
            observations.append({
                "arm_id": aid, "source_id": "BASELINE-ARMS", "metric": metric,
                "value": float(m[metric]), "max": 1.0,
                "note": f"{role_label} 48-task x 2-repeat aggregate, v2 3-judge median/majority consensus",
            })
    cost_observations = []
    for aid in ("NATIVE-48", "CURRENT-022"):
        c = baseline_arms["arms"][aid]["mean_cost"]
        cost_observations.append({
            "arm_id": aid, "source_id": "BASELINE-ARMS", "metric": "tokens",
            "value": float(c["tokens"]), "unit": "tokens",
            "ratio_to_native": 1.0 if aid == "NATIVE-48" else None,
            "note": "Host rollout token increment allocated per task within stratum batch; traceable boundaries.",
        })
        cost_observations.append({
            "arm_id": aid, "source_id": "BASELINE-ARMS", "metric": "wall_seconds",
            "value": float(c["wall_seconds"]), "unit": "s",
            "ratio_to_native": 1.0 if aid == "NATIVE-48" else None,
            "note": "Host rollout answer mtime segment.",
        })
    inp = {
        "schema_version": 1,
        "kind": "CKRSResearchEvalBaselineInput",
        "mission_id": suite["mission_id"],
        "captured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "evidence_level": "FORMAL",
        "task_suite": {
            "id": "CKRS-RESEARCH-CAPABILITY-48-2026.12.17",
            "task_count": 48, "benchmarks": ["CKRSResearchCapability48"],
            "repeats": {"formal": 2}, "strata": ["S1", "S2", "S3", "S4"],
            "description": "Frozen 48-task suite; v2 common 3-judge protocol; 3 arms; 2 repeats; dev split pre-registered separately.",
        },
        "sources": sources,
        "arms": [
            {"arm_id": "NATIVE-48", "role": "native", "version": native["version"],
             "toolchain": native["toolchain"], "budget_mode": "standard"},
            {"arm_id": "CURRENT-022", "role": "current", "version": current["version"],
             "toolchain": current["toolchain"], "budget_mode": "standard"},
        ],
        "observations": observations,
        "cost_observations": cost_observations,
        "thresholds": {
            "min_tasks": 48, "min_repeats": 2,
            "required_strata": ["S1", "S2", "S3", "S4"],
            "required_arms": ["native", "current", "upgrade"],
            "required_improvements": ["breadth", "depth", "overall_coverage", "usability"],
            "min_gain": {"breadth": 0.01, "depth": 0.01, "overall_coverage": 0.01, "usability": 0.01},
            "max_cost_ratio": 3.0, "min_traceability": 0.90,
            "correctness_noninferiority_margin": -0.02, "critical_errors_zero": True,
        },
        "track_policy": {
            "standard_efficiency": {"enabled": True, "default": True, "max_cost_ratio": 1.0},
            "high_allowance": {
                "enabled": True, "requires_opt_in": True,
                "soft_ratio": 2.0, "target_ratio": 2.5, "hard_ratio": 3.0,
                "ratio_rule": "mean<=2.5 and p90<=3.0; max>3.0 only via pre-registered v2 outlier policy (<=2 traceable tasks, decision wrapper reports official verdict too)",
            },
            "cross_track_claim_forbidden": True,
        },
        "known_strengths": [
            "Native/current baseline answers are high quality on 48-task suite; v2 re-judges them under a common 3-judge calibrated protocol.",
            "All v2 answers are citation-validated before judging; host telemetry is traceable per task.",
        ],
        "known_deficits": [
            "Previous 2-judge panels had hit-rate spread 0.938-0.991; v2 uses 3-judge median/majority to reduce outlier influence.",
            "Baseline answer generation was from the existing 12-task batch harness; v2 unifies judging and cost policy, not baseline regeneration.",
        ],
        "limitations": [
            "LLM judging remains stochastic; raw three-judge scores are retained for audit.",
            "Dev split is a pre-registered subset of the same 48 tasks, used only for candidate convergence before the one formal run.",
            "V2 cost outlier policy allows <=2 traceable >3x tasks only when mean<=2.5 and p90<=3.0; official compare output is still reported.",
        ],
    }
    write(TARGET / "baseline-input.json", inp)
    env = {
        **os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1",
        "PYTHONPATH": str(WS / "work" / "ckrs-upgrade-r5-impl-2026.12.17" / "hidden"),
    }
    proc = subprocess.run(
        [sys.executable, "-B", str(EVAL_CLI), "baseline", "--input", str(TARGET / "baseline-input.json"),
         "--out", str(TARGET / "frozen")],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, check=False,
    )
    print(proc.stdout)
    if proc.returncode != 0:
        print(proc.stderr)
        return proc.returncode
    verify = subprocess.run(
        [sys.executable, "-B", str(EVAL_CLI), "verify", "--path", str(TARGET / "frozen" / "upgrade_target.json")],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, check=False,
    )
    print(verify.stdout)
    if verify.returncode != 0:
        print(verify.stderr)
        return verify.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
