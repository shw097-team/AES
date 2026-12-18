from __future__ import annotations

import argparse
import hashlib
import json
import re
import statistics
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"<V2_ROOT>")
OLD_ROOT = ROOT.parent / "research-capability-formal-2026.12.17"
CORPUS = ROOT / "corpus"
SEVERITY = {"correct": 3, "overstated": 2, "unsupported": 1, "incorrect": 0}
INV_SEVERITY = {3: "correct", 2: "overstated", 1: "unsupported", 0: "incorrect"}
DEV_TASKS = ["S1-02", "S1-08", "S2-03", "S2-07", "S3-02", "S3-10", "S4-03", "S4-07"]


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def write(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def median3(vals: list[int]) -> int:
    return int(statistics.median(vals))


def aggregate_judges(bid: str, answer_count: int) -> tuple[dict, dict]:
    judges = {j: load(ROOT / "judging" / "results" / f"{bid}-{j}.json") for j in ("J1", "J2", "J3")}
    for j, doc in judges.items():
        if doc.get("batch_id") != bid or doc.get("judge") != j:
            raise SystemExit(f"judge header mismatch {bid}/{j}")
        if len(doc.get("answers") or {}) != answer_count:
            raise SystemExit(f"judge answer count mismatch {bid}/{j}: {len(doc.get('answers') or {})}")
    labels = set(judges["J1"]["answers"])
    for j in ("J2", "J3"):
        if set(judges[j]["answers"]) != labels:
            raise SystemExit(f"label set mismatch {bid}/{j}")
    agg = {}
    audit = {}
    for lab in sorted(labels):
        r1, r2, r3 = (judges[j]["answers"][lab] for j in ("J1", "J2", "J3"))
        tids = {r1.get("task_id"), r2.get("task_id"), r3.get("task_id")}
        if len(tids) != 1:
            raise SystemExit(f"task_id mismatch {bid}/{lab}")
        pids = set(r1["points"])
        for r in (r2, r3):
            if set(r["points"]) != pids:
                raise SystemExit(f"point set mismatch {bid}/{lab}")
        pts = {}
        raw_pts = {}
        for pid in sorted(pids):
            qs = [r["points"][pid] for r in (r1, r2, r3)]
            verdicts = [str(q["verdict"]) for q in qs]
            if any(v not in SEVERITY for v in verdicts):
                raise SystemExit(f"bad verdict {bid}/{lab}/{pid}: {verdicts}")
            cnt = Counter(verdicts)
            top, n = cnt.most_common(1)[0]
            if n >= 2:
                v = top
            else:
                sev = median3([SEVERITY[x] for x in verdicts])
                v = INV_SEVERITY[sev]
            hit = sum(1 for q in qs if bool(q.get("hit"))) >= 2
            depth = median3([int(q.get("depth", 0)) for q in qs])
            locs = [str(q.get("support_locator") or "").strip() for q in qs if q.get("support_locator")]
            loc = locs[0] if locs else ""
            pts[pid] = {
                "verdict": v, "hit": hit, "depth": depth, "support_locator": loc,
                "reasons": [q.get("reason", "") for q in qs],
                "raw_verdicts": verdicts,
                "raw_hits": [bool(q.get("hit")) for q in qs],
                "raw_depths": [int(q.get("depth", 0)) for q in qs],
            }
            raw_pts[pid] = qs
        ce_vals = [int(r.get("critical_errors", 0) or 0) for r in (r1, r2, r3)]
        us_vals = [float((r.get("usability") or {}).get("score", 0)) for r in (r1, r2, r3)]
        agg[lab] = {
            "task_id": r1["task_id"],
            "points": pts,
            "critical_errors": median3(ce_vals),
            "usability_score": float(statistics.median(us_vals)),
            "raw_critical_errors": ce_vals,
            "raw_usability": us_vals,
        }
        audit[lab] = {"task_id": r1["task_id"], "judges": {j: judges[j]["answers"][lab] for j in ("J1", "J2", "J3")}}
    return agg, audit


def load_baseline_telemetry() -> dict:
    p = OLD_ROOT / "iterations" / "attempt7" / "protocol" / "per-task-host-telemetry.json"
    if not p.is_file():
        raise SystemExit(f"missing baseline telemetry: {p}")
    return load(p)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("baseline", "dev", "formal"), required=True)
    ap.add_argument("--out", required=True)
    ns = ap.parse_args()
    suite = load(ROOT / "protocol" / "suite.json")
    tasks = {t["task_id"]: t for t in suite["tasks"]}
    corpus_hashes = {p.name: sha(p) for p in sorted(CORPUS.glob("*.md"))}
    arm_defs = {
        "native": {
            "arm_id": "NATIVE-48", "role": "native",
            "version": "Codex native file tools (fresh-context batch, 2026-12-17)",
            "toolchain": ["native-codex"], "budget_mode": "standard",
        },
        "current": {
            "arm_id": "CURRENT-022", "role": "current",
            "version": "CKRS v0.2.2 + QMD 2.9.0",
            "toolchain": ["ckrs@4199fbfa08798239558e86c3fbb408e0edd76b64", "qmd-2.9.0"],
            "budget_mode": "standard",
        },
    }
    if ns.mode in ("dev", "formal"):
        cf = load(ROOT / "candidate-freeze.json")
        arm_defs["upgrade"] = {
            "arm_id": "UPGRADE-030", "role": "upgrade",
            "version": cf["upgrade_version"],
            "toolchain": [f"ckrs@{cf['product_commit']}", "qmd-2.9.0", "ckrs-research-eval@0.1.0"],
            "budget_mode": "high", "opt_in": True,
            "extension_authorization": (
                "Owner approved formal evaluation v2 and controlled high allowance up to 3x native cost "
                "for broader, deeper, more correct and usable research (2026-12-18)."
            ),
        }

    # Load bundle maps and aggregate judge results.
    maps = [load(ROOT / "judging" / "bundle-map-baseline.json")]
    if ns.mode == "dev":
        maps.append(load(ROOT / "judging" / "bundle-map-dev.json"))
    elif ns.mode == "formal":
        maps.append(load(ROOT / "judging" / "bundle-map-formal.json"))
    agg_by_key = {}
    audit_by_bid = {}
    for mp in maps:
        for b in mp["bundles"]:
            bid = b["bundle_id"]
            agg, audit = aggregate_judges(bid, len(b["labels"]))
            audit_by_bid[bid] = {"bundle_id": bid, "arm": b["arm"], "repeat": b["repeat"], "labels": b["labels"], "audit": audit}
            for lab, tid in b["labels"].items():
                if lab not in agg or agg[lab]["task_id"] != tid:
                    raise SystemExit(f"label/task mismatch {bid}/{lab}")
                agg_by_key[(b["arm"], int(b["repeat"]), tid)] = agg[lab]

    if ns.mode == "dev":
        task_ids = DEV_TASKS
        arms = ["native", "current", "upgrade"]
        repeats_by_arm = {"native": [1], "current": [1], "upgrade": [1]}
    elif ns.mode == "baseline":
        task_ids = list(tasks)
        arms = ["native", "current"]
        repeats_by_arm = {"native": [1, 2], "current": [1, 2]}
    else:
        task_ids = list(tasks)
        arms = ["native", "current", "upgrade"]
        repeats_by_arm = {"native": [1, 2], "current": [1, 2], "upgrade": [1, 2]}

    # Telemetry.
    base_tel = load_baseline_telemetry()
    up_tel_path = ROOT / "protocol" / f"telemetry-upgrade-{ns.mode}.json"
    up_tel = load(up_tel_path) if ns.mode in ("dev", "formal") and up_tel_path.is_file() else {}

    def telemetry(arm: str, rep: int, tid: str) -> dict:
        if arm in ("native", "current"):
            stratum = tasks[tid]["stratum"]
            rec = base_tel.get(f"{arm}|r{rep}|{stratum}", {}).get(tid)
            if not rec:
                raise SystemExit(f"missing baseline telemetry {arm} r{rep} {tid}")
            return {
                "wall_seconds": rec["wall_seconds"], "tokens": rec["tokens"],
                "usd": rec.get("usd", 0.0), "searches": rec.get("searches", 0),
                "opens": rec.get("opens", 0),
            }
        key = f"repeat-{rep}"
        rec = (up_tel.get(key) or {}).get(tid)
        if not rec:
            raise SystemExit(f"missing upgrade telemetry {arm} r{rep} {tid}")
        return {
            "wall_seconds": rec["wall_seconds"], "tokens": rec["tokens"],
            "usd": rec.get("usd", 0.0), "searches": rec.get("searches", 0),
            "opens": rec.get("opens", 0),
        }

    task_objs = []
    for tid in task_ids:
        t = tasks[tid]
        task_objs.append({
            "task_id": tid, "stratum": t["stratum"], "weight": 1, "repeats": 2,
            "gold_points": [
                {"id": p["point_id"], "weight": float(p.get("weight", 1)), "material": True}
                for p in t["required_points"]
            ],
        })
    runs = []
    errors = []
    for arm in arms:
        aid = arm_defs[arm]["arm_id"]
        for rep in repeats_by_arm[arm]:
            for tid in task_ids:
                key = (arm, rep, tid)
                ag = agg_by_key.get(key)
                if not ag:
                    errors.append(f"missing aggregate {key}")
                    continue
                t = tasks[tid]
                pids = [p["point_id"] for p in t["required_points"]]
                if set(ag["points"]) != set(pids):
                    errors.append(f"point coverage mismatch {key}")
                    continue
                claims = []
                coverage = []
                for p in t["required_points"]:
                    pid = p["point_id"]
                    q = ag["points"][pid]
                    loc = str(q.get("support_locator") or "").strip()
                    snap = ""
                    m = re.search(r"(rfc\d+\.md)\s*[:#]?\s*L?(\d+)(?:\s*[-–]\s*L?(\d+))?", loc, re.I)
                    if m and m.group(1).lower() in corpus_hashes:
                        snap = corpus_hashes[m.group(1).lower()]
                    claims.append({
                        "claim_id": f"{aid}-{tid}-r{rep}-{pid}",
                        "point_id": pid, "material": True,
                        "verdict": q["verdict"], "locator": loc,
                        "source_snapshot_sha256": snap,
                    })
                    coverage.append({"gold_id": pid, "hit": bool(q["hit"]), "depth": int(q["depth"])})
                cost = telemetry(arm, rep, tid)
                runs.append({
                    "run_id": f"{aid}-{tid}-r{rep}", "task_id": tid,
                    "arm_id": aid, "repeat": rep, "status": "completed",
                    "claims": claims, "coverage": coverage,
                    "usability": {"score": round(float(ag["usability_score"]), 3), "max": 5,
                                  "checks": ["completeness", "clarity", "citation_usability"]},
                    "cost": cost,
                    "evidence": {"critical_errors": int(ag["critical_errors"]), "self_reported": False},
                })
    if errors:
        raise SystemExit("bundle errors: " + json.dumps(errors[:10], ensure_ascii=False))

    # Save aggregation audit alongside bundle files.
    audit_dir = ROOT / "judging" / "aggregated"
    audit_dir.mkdir(parents=True, exist_ok=True)
    for bid, a in audit_by_bid.items():
        write(audit_dir / f"{bid}-aggregate.json", a)

    def answer_path(arm: str, rep: int, tid: str) -> Path:
        if ns.mode == "dev" and arm == "upgrade":
            return ROOT / "dev" / "answers" / "upgrade" / f"repeat-{rep}" / f"{tid}.json"
        return ROOT / "answers" / arm / f"repeat-{rep}" / f"{tid}.json"

    raw_paths = sorted(CORPUS.glob("*.md"))
    for arm in arms:
        for rep in repeats_by_arm[arm]:
            for tid in task_ids:
                raw_paths.append(answer_path(arm, rep, tid))
    raw_refs = []
    for i, p in enumerate(raw_paths):
        raw_refs.append({"id": f"R{i:04d}", "path": p.relative_to(ROOT).as_posix(), "sha256": sha(p)})
    arms_out = [arm_defs[a] for a in arms]
    bundle = {
        "schema_version": 1, "kind": "CKRSResearchEvalBundle",
        "mission_id": suite["mission_id"],
        "provenance": {
            "mode": "formal",
            "captured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "raw_refs": raw_refs,
            "telemetry_basis": "Host-native subagent rollouts token_count with per-task answer-file boundary; 3-judge median/majority consensus",
        },
        "tasks": task_objs, "arms": arms_out, "runs": runs,
    }
    out = Path(ns.out)
    write(out, bundle)
    print(json.dumps({"out": str(out), "tasks": len(task_objs), "runs": len(runs), "raw_refs": len(raw_refs)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
