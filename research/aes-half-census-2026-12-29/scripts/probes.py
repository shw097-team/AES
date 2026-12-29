"""Deterministic read-only probes for the AES half-set census (R04)."""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WS = ROOT.parents[1]
AES = WS / "AES"
CKRS = WS / "AES-CKRS"
PA = WS / "AES-PA-ASES"
PY = sys.executable
sys.path.insert(0, str(AES / "src"))

os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
os.environ.setdefault("PYTHONUTF8", "1")


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def run(argv, cwd=None, timeout=120, env_extra=None):
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    if env_extra:
        env.update(env_extra)
    try:
        cp = subprocess.run(argv, cwd=str(cwd or WS), env=env, capture_output=True,
                            text=True, encoding="utf-8", errors="replace", timeout=timeout)
        return {"exit": cp.returncode, "stdout": cp.stdout, "stderr": cp.stderr}
    except Exception as exc:  # noqa: BLE001
        return {"exit": -1, "stdout": "", "stderr": f"{type(exc).__name__}: {exc}"}


out: dict = {
    "schema_version": 1,
    "kind": "AES_HALF_CENSUS_PROBES",
    "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "claim_ceiling": "TEST_ENV_ONLY",
    "host_authenticity_verified": False,
}

# ------------------------------------------------ subject digest perturbation
from aes import full_scope  # noqa: E402
digest, count = full_scope._subject_from_root(AES)
out["subject_digest"] = {
    "digest": digest, "file_count": count,
    "expected": "34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1",
    "match": digest == "34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1" and count == 1118,
}
pt = ROOT / "tmp" / "subject-perturb"
if pt.exists():
    shutil.rmtree(pt)
pt.mkdir(parents=True)
(pt / "a.txt").write_text("alpha\n", encoding="utf-8")
d1, n1 = full_scope._subject_from_root(pt)
(pt / "a.txt").write_text("beta\n", encoding="utf-8")
d2, n2 = full_scope._subject_from_root(pt)
out["subject_perturbation"] = {"before": d1, "after": d2, "changed": d1 != d2, "file_count": n1}

# ---------------------------------------------------------------- policy probes
from aes.r21 import policy_engine as pe  # noqa: E402
pp_path = AES / "core/policies/aes-owner-policy-pack.v1.0.json"
pp, pp_digest = pe.load_policy(pp_path)
out["policy_pack"] = {"policy_digest": pp_digest, "policy_version": pp.get("policy_version"),
                      "decision_classes": len(pp["decision_classes"]), "forbid_list": len(pp["forbid_list"])}

EVIDENCE_ALL_TRUE = {k: True for k in pp["facts_model"]["enums"]["evidence_keys"]}


def set_path(d: dict, dotted: str, value):
    parts = dotted.split(".")
    cur = d
    for p in parts[:-1]:
        cur = cur.setdefault(p, {})
    cur[parts[-1]] = value


def cond_value(cond: dict):
    op = cond.get("op")
    if op == "eq":
        return cond.get("value")
    if op == "in":
        v = cond.get("value")
        return v[0] if isinstance(v, list) and v else v
    if op == "truthy":
        return True
    if op == "falsy":
        return False
    return cond.get("value")


def facts_for_match(match: dict, *, choose: str = "all") -> dict:
    facts = pe.make_facts()
    facts["evidence"] = dict(EVIDENCE_ALL_TRUE)
    groups = []
    if "all" in match:
        groups = match["all"]
    elif "any" in match:
        groups = [match["any"][0]] if match["any"] else []
    for cond in groups:
        if isinstance(cond, dict) and "field" in cond:
            set_path(facts, cond["field"], cond_value(cond))
    return facts


def evaluate(facts: dict) -> dict:
    r = pe.evaluate(pp, facts, policy_digest=pp_digest, mission_id="census")
    return {"verdict": r.get("verdict"), "decision_class": r.get("decision_class"),
            "rule_id": r.get("rule_id"), "routing": r.get("routing"),
            "exception_class": r.get("exception_class")}


class_probe = []
for dc in pp["decision_classes"]:
    facts = facts_for_match(dc.get("match", {}))
    try:
        r1 = evaluate(facts)
        f2 = json.loads(json.dumps(facts))
        f2["action_kind"] = "__PERTURBED_NO_SUCH_ACTION__"
        r2 = evaluate(f2)
        matched = (r1["decision_class"] == dc["class_id"] or r1["rule_id"] == dc["rule_id"])
        class_probe.append({
            "class_id": dc["class_id"], "rule_id": dc["rule_id"],
            "default_verdict": dc["default_verdict"], "facts": facts,
            "result": r1, "matched": matched,
            "perturbed": r2, "perturbation_changed": r1["verdict"] != r2["verdict"] or r1["rule_id"] != r2["rule_id"],
            "ok": matched and r1["verdict"] == dc["default_verdict"] and (r1["verdict"] != r2["verdict"] or r1["rule_id"] != r2["rule_id"]),
        })
    except Exception as exc:  # noqa: BLE001
        class_probe.append({"class_id": dc["class_id"], "error": f"{type(exc).__name__}: {exc}", "ok": False})
out["policy_classes"] = class_probe

forbid_probe = []
for fb in pp["forbid_list"]:
    facts = facts_for_match(fb.get("when", {}))
    try:
        r1 = evaluate(facts)
        f2 = json.loads(json.dumps(facts))
        f2["action_kind"] = "__PERTURBED_NO_SUCH_ACTION__"
        f2["target_scope"] = "TASK_WORKSPACE"
        f2["sole_copy"] = False
        f2["audit_core_bypass"] = False
        f2["egress_class"] = "PUBLIC"
        r2 = evaluate(f2)
        ok = r1["verdict"] == "FORBID" and r1["rule_id"] == fb["rule_id"]
        forbid_probe.append({"rule_id": fb["rule_id"], "facts": facts, "result": r1,
                             "matched": r1["rule_id"] == fb["rule_id"], "perturbed": r2,
                             "perturbation_changed": r1["verdict"] != r2["verdict"] or r1["rule_id"] != r2["rule_id"],
                             "ok": ok})
    except Exception as exc:  # noqa: BLE001
        forbid_probe.append({"rule_id": fb["rule_id"], "error": f"{type(exc).__name__}: {exc}", "ok": False})
out["policy_forbid"] = forbid_probe

# escalation probe
unk = pe.make_facts(action_kind="__NO_SUCH_ACTION__")
out["policy_escalation_unknown"] = evaluate(unk)
out["policy_escalation_unknown"]["expected_rule"] = "R-ESC-POLICY-NOT-COVERED"
# visibility gap probe (CLASS-R-01)
push_evd = {"non_force": True, "not_main_branch": True, "secret_scan_clean": True, "gate_receipt": True}
out["policy_visibility_gap"] = {
    "facts": pe.make_facts(action_kind="GIT_PUSH_BRANCH", target_scope="OWNER_BRANCH", evidence=push_evd),
    "result": evaluate(pe.make_facts(action_kind="GIT_PUSH_BRANCH", target_scope="OWNER_BRANCH", evidence=push_evd)),
    "note": "Policy facts have no repo visibility field; public-repo branch push with required evidence evaluates AUTO (CLASS-R-01 gap).",
}

# --------------------------------------------------------------- transition guards
from aes.r23 import transition_points as tp  # noqa: E402
guards = {}
for name, fn in [
    ("guard_opa_enforce('enforce')", lambda: tp.guard_opa_enforce("enforce")),
    ("guard_cedar_runtime(runtime_install=True)", lambda: tp.guard_cedar_runtime(runtime_install=True)),
    ("guard_aikd_use('decision', {'semantic_pass': False})", lambda: tp.guard_aikd_use("decision", {"semantic_pass": False})),
    ("guard_hermes_policy_write('hermes','policy')", lambda: tp.guard_hermes_policy_write("hermes", "policy")),
]:
    try:
        guards[name] = fn()
    except Exception as exc:  # noqa: BLE001
        guards[name] = {"error": f"{type(exc).__name__}: {exc}"}
try:
    guards["verify_transition_manifest"] = tp.verify_transition_manifest(
        load(AES / "AMBP/governance/FOUR-TRANSITION-POINTS.json"))
except Exception as exc:  # noqa: BLE001
    guards["verify_transition_manifest"] = {"error": f"{type(exc).__name__}: {exc}"}
out["transition_guards"] = guards

# --------------------------------------------------------------- residual chain
ledger_path = AES / "AMBP/governance/RESIDUAL-LEDGER.jsonl"
events = [json.loads(l) for l in ledger_path.read_text(encoding="utf-8").splitlines() if l.strip()]
chain_ok = True
prev = "0" * 64
for i, ev in enumerate(events):
    if ev.get("prev_hash") != prev or ev.get("seq") != i:
        chain_ok = False
    prev = ev.get("line_hash")
out["residual_chain"] = {
    "events": len(events), "ids": sorted({e["residual_id"] for e in events}),
    "chain_ok": chain_ok, "head_hash": prev,
    "summary": load(AES / "AMBP/governance/P1-RESIDUAL-LEDGER-SUMMARY.json"),
    "r_p1_02_in_ledger": any(e["residual_id"] == "R-P1-02" for e in events),
    "acceptor_distinct": None,
    "p2_effective_active": (
        load(AES / "evidence/p2/FIVE-CONDITIONS-RECONCILIATION.json")
        .get("residual_summary", {}).get("effective_active_after_owner_amendment")
    ),
}
# Fix acceptor/proposer distinction per residual id (do not compare an
# ACCEPTED event's payload acceptor to its own actor field).
proposers = {}
acceptors = {}
for e in events:
    rid = e.get("residual_id")
    if e.get("event") == "PROPOSED":
        proposers.setdefault(rid, set()).add(e.get("actor"))
    if e.get("event") == "ACCEPTED_UNTIL":
        acceptors.setdefault(rid, set()).add(e.get("payload", {}).get("acceptor_principal"))
out["residual_chain"]["acceptor_distinct"] = all(
    bool(acceptors.get(rid)) and not (proposers.get(rid, set()) & acceptors.get(rid, set()))
    for rid in proposers
)
out["residual_chain"]["proposers"] = {k: sorted(v) for k, v in proposers.items()}
out["residual_chain"]["acceptors"] = {k: sorted(v) for k, v in acceptors.items()}

# --------------------------------------------------------------- doctor LF probe
lfresults = {}
for variant, eol in [("lf", "\n"), ("raw", None)]:
    dst = ROOT / "tmp" / f"ckrs-{variant}"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(CKRS / "plugin-dist/ckrs", dst)
    for p in dst.rglob("*"):
        if not p.is_file():
            continue
        if eol is not None and p.suffix.lower() in {".md", ".json", ".py", ".txt", ".yaml", ".yml", ".ps1", ".toml"}:
            b = p.read_bytes()
            norm = b.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
            if eol == "\r\n":
                norm = norm.replace(b"\n", b"\r\n")
            p.write_bytes(norm)
    ver = run([PY, "-B", str(dst / "scripts/ckrs.py"), "version"], cwd=dst, timeout=30)
    tree = None
    try:
        tree = json.loads(ver["stdout"]).get("plugin_tree_sha256")
    except Exception:  # noqa: BLE001
        pass
    doc = run([PY, "-B", "-m", "aes", "doctor", "--ckrs-root", str(dst)], cwd=AES, timeout=120,
              env_extra={"PYTHONPATH": str(AES / "src")})
    live = None
    ok = None
    try:
        j = json.loads(doc["stdout"])
        ok = j.get("ok")
        live = j.get("checks", {}).get("ckrs_live_binding")
    except Exception:  # noqa: BLE001
        pass
    lfresults[variant] = {"ckrs_version_exit": ver["exit"], "tree_sha256": tree,
                          "doctor_exit": doc["exit"], "doctor_ok": ok, "live_binding": live}
    shutil.rmtree(dst, ignore_errors=True)
out["doctor_lf_probe"] = lfresults

# --------------------------------------------------------------- zip/restore probe
from aes.p2 import installed as inst  # noqa: E402
p2pin = load(AES / "core/p2-delivery-pin.json")
p1pin = load(AES / "core/p1-delivery-pin.json")
p2zip = AES / p2pin["release_zip"]
p1zip = AES / p1pin["release_zip"]
p2map = inst.zip_tree_mapping(p2zip)
p1map = inst.zip_tree_mapping(p1zip)
out["seal_restore"] = {
    "p2_zip_sha_ok": sha(p2zip) == p2pin["zip_sha256"],
    "p2_zip_bytes_ok": p2zip.stat().st_size == p2pin["zip_bytes"],
    "p2_zip_files": len(p2map),
    "p2_zip_tree_ok": inst.tree_digest_files(p2map) == p2pin["plugin_tree_sha256"],
    "p1_zip_sha_ok": sha(p1zip) == p1pin["zip_sha256"],
    "p1_zip_files": len(p1map),
    "p1_zip_tree_ok": inst.tree_digest_files(p1map) == p1pin["plugin_tree_sha256"],
}

# --------------------------------------------------------------- installed diff
cache_root = Path.home() / ".codex/plugins/cache/aes-fullstack-v112-20261226"
def dir_map(root: Path) -> dict[str, str]:
    m = {}
    if not root.is_dir():
        return m
    for p in root.rglob("*"):
        if p.is_file() and not any(x in p.parts for x in ("__pycache__", ".pytest_cache", ".git")) and p.suffix not in (".pyc", ".pyo"):
            m[p.relative_to(root).as_posix()] = sha(p)
    return m

def diff_maps(a: dict, b: dict):
    return {
        "count_a": len(a), "count_b": len(b),
        "only_a": sorted(set(a) - set(b))[:40],
        "only_a_count": len(set(a) - set(b)),
        "only_b": sorted(set(b) - set(a))[:40],
        "only_b_count": len(set(b) - set(a)),
        "changed": sorted(k for k in set(a) & set(b) if a[k] != b[k])[:40],
        "changed_count": len([k for k in set(a) & set(b) if a[k] != b[k]]),
    }

out["installed_diff"] = {
    "aes_cache_r23_vs_repo_p2": diff_maps(dir_map(cache_root / "aes/1.1.2"), dir_map(AES / "plugin-dist/aes")),
    "ckrs_cache_r23_vs_repo_p1": diff_maps(dir_map(cache_root / "ckrs/0.9.0"), dir_map(CKRS / "plugin-dist/ckrs")),
    "compiler_cache_vs_repo": diff_maps(dir_map(cache_root / "pa-ases-blueprint-compiler/0.6.1"), dir_map(PA / "plugin-dist/pa-ases-blueprint-compiler")),
    "fde_cache_vs_repo": diff_maps(dir_map(cache_root / "pa-ases-fde-stack/0.5.1"), dir_map(PA / "plugin-dist/pa-ases-fde-stack")),
}

# --------------------------------------------------------------- AST reachability
src_root = AES / "src"
mods: dict[str, Path] = {}
for p in (src_root / "aes").rglob("*.py"):
    rel = p.relative_to(src_root).with_suffix("")
    parts = list(rel.parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    mods[".".join(parts)] = p

def resolve_import(cur_mod: str, node) -> list[str]:
    res = []
    if isinstance(node, ast.Import):
        for a in node.names:
            if a.name in mods or a.name.startswith("aes."):
                res.append(a.name)
    elif isinstance(node, ast.ImportFrom):
        if node.level:
            # Package containing the current module (for a package __init__, the
            # module itself is the package; for a plain module, drop its name).
            pkg_parts = cur_mod.split(".")
            if not (mods.get(cur_mod) and mods[cur_mod].name == "__init__.py"):
                pkg_parts = pkg_parts[:-1]
            keep = max(1, len(pkg_parts) - (node.level - 1))
            base_parts = pkg_parts[:keep]
            if node.module:
                base_parts = base_parts + node.module.split(".")
            base = ".".join(base_parts)
        else:
            base = node.module or ""
        if base in mods:
            res.append(base)
        for a in node.names:
            cand = base + "." + a.name
            if cand in mods:
                res.append(cand)
    return res

edges: dict[str, set[str]] = {m: set() for m in mods}
parse_errors = []
for m, p in mods.items():
    try:
        tree = ast.parse(p.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        parse_errors.append({"module": m, "error": str(exc)})
        continue
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for t in resolve_import(m, node):
                if t in mods and t != m:
                    edges[m].add(t)

entry_mods = ["aes.cli", "aes.__main__"]
parent = {e: None for e in entry_mods if e in mods}
queue = list(parent)
while queue:
    cur = queue.pop(0)
    for nxt in sorted(edges.get(cur, [])):
        if nxt not in parent:
            parent[nxt] = cur
            queue.append(nxt)

def path_to(mod):
    if mod not in parent:
        return None
    chain = [mod]
    while parent[chain[-1]] is not None:
        chain.append(parent[chain[-1]])
    return list(reversed(chain))

top_level = sorted(m for m in mods if "." not in m.replace("aes.", "", 1))
unreachable = sorted(m for m in mods if m not in parent)
out["reachability"] = {
    "entry_modules": entry_mods, "module_count": len(mods),
    "reachable_count": len(parent), "unreachable_count": len(unreachable),
    "unreachable_modules": unreachable,
    "unreachable_top_level": [m for m in unreachable if m.split(".")[-1] in {Path(p).stem for p in (src_root / "aes").glob("*.py")}],
    "paths": {m: path_to(m) for m in sorted(parent)},
    "parse_errors": parse_errors,
    "blind_spots": ["dynamic importlib/__import__", "external host injection", "entry_points/plugin loader", "data-driven dispatch"],
}

# --------------------------------------------------------------- hash checks
oa = load(AES / "evidence/p2/OWNER-ACCEPTANCE-2026-12-29.json")
hash_checks = []
for k, rel in oa.get("references", {}).items():
    if k.endswith("_ref"):
        key = k.replace("_ref", "_sha256")
        if key in oa.get("references", {}):
            cands = [AES / rel, WS / rel]
            found = next((c for c in cands if c.is_file()), None)
            hash_checks.append({"ref": k, "path": rel, "exists": bool(found),
                                "expected": oa["references"][key],
                                "actual": sha(found) if found else None,
                                "match": bool(found) and sha(found) == oa["references"][key]})
out["owner_acceptance_hash_checks"] = hash_checks

# --------------------------------------------------------------- EDL
edl20 = load(AES / "evidence/r20/dogfood/edl-r20-report.json")
edl14 = load(AES / "evidence/r14/dogfood/edl-r14-report.json")
ver = json.loads(run([PY, "-B", "-m", "aes", "version"], cwd=AES,
                     env_extra={"PYTHONPATH": str(AES / "src")})["stdout"] or "{}")
r10_txt = (AES / "scripts/edl_r10_report.py").read_text(encoding="utf-8")
out["edl"] = {
    "current_version": ver.get("version"), "current_ambp_revision": ver.get("ambp_revision"),
    "r20_report": {"status": edl20.get("status"), "version": edl20.get("version"),
                   "ambp_revision": edl20.get("ambp_revision"), "tier": edl20.get("tier"),
                   "subject": edl20.get("subject"), "same_oracle": edl20.get("same_oracle"),
                   "matches_current": edl20.get("version") == ver.get("version") and edl20.get("ambp_revision") == ver.get("ambp_revision")},
    "r14_report_stale": edl14.get("version") != ver.get("version") or edl14.get("ambp_revision") != ver.get("ambp_revision"),
    "r10_hardcodes_same_oracle_true": '"same_oracle": True' in r10_txt,
}

# --------------------------------------------------------------- model chain
mc = load(AES / "evidence/p2/MODEL-CHAIN-DECISION.json")
tpkg = load(AES / "evidence/p2/TUNED-PACKAGE.json")
tir = load(AES / "evidence/p2/TUNED-INDEPENDENT-REVIEW.json")
ppin = load(AES / "evidence/p2/PROVIDER-PIN.json")
src_ref = WS / ppin.get("source_ref", "")
out["model_chain"] = {
    "decision_status": mc.get("status"), "owner_acceptance": mc.get("owner_acceptance"),
    "active_routing_changed": mc.get("active_routing_changed"), "authority_changed": mc.get("authority_changed"),
    "tuned_package_status": tpkg.get("status"), "tuned_active_routing_changed": tpkg.get("active_routing_changed"),
    "tuned_independent_review_field": tpkg.get("independent_review"),
    "independent_review_receipt_exists": (AES / "evidence/p2/TUNED-INDEPENDENT-REVIEW.json").is_file(),
    "review_status": tir.get("status") or tir.get("verdict"),
    "provider_pin_source_exists": src_ref.is_file(),
    "provider_pin_source_sha_match": src_ref.is_file() and sha(src_ref) == ppin.get("source_sha256"),
}

# --------------------------------------------------------------- fleet boundary
packet = load(WS / "fleet/l1l2-lite/residual-append/PACKET.json")
ledger_txt = (AES / "AMBP/governance/RESIDUAL-LEDGER.jsonl").read_text(encoding="utf-8")
backlog_txt = (AES / "AMBP/governance/P1-BACKLOG.tsv").read_text(encoding="utf-8")
out["fleet_boundary"] = {
    "packet_records": [{"id": r["residual_id"], "level": r["level"], "admissible": r["global_ledger_admissible"],
                        "in_aes_ledger": r["residual_id"] in ledger_txt,
                        "in_aes_backlog": r["residual_id"] in backlog_txt}
                       for r in packet["records"]],
    "note": packet.get("note"),
}

# --------------------------------------------------------------- toolchain path
req_tools = prof_tools = load(AES / "core/profiles/aes-joint.json")["toolchain"]["required_tools"]
out["path_tools"] = {t: (shutil.which(t) or "MISSING") for t in req_tools}
out["path_tools"]["declared_python_executable_exists"] = Path(load(AES / "core/runtime-requirements.json")["single_runtime"]["python_executable"]).is_file()

# --------------------------------------------------------------- pytest collect/log reconcile
def collect(argv, cwd):
    r = run(argv, cwd=cwd, timeout=180)
    m = re.search(r"(\d+)\s+tests?\s+collected", r["stdout"] + r["stderr"])
    errs = re.search(r"(\d+)\s+errors?", r["stdout"] + r["stderr"])
    return {"exit": r["exit"], "collected": int(m.group(1)) if m else None,
            "errors": int(errs.group(1)) if errs else 0, "tail": (r["stdout"] + r["stderr"])[-600:]}

out["collect"] = {
    "aes": collect([PY, "-B", "-m", "pytest", "--collect-only", "-p", "no:cacheprovider", "v1/tests", "tests"], AES),
    "ckrs": collect([PY, "-B", "-m", "pytest", "--collect-only", "-p", "no:cacheprovider",
                     "--ignore=tests/technical-investigation/fixtures", "tests", "plugin-dist/ckrs/tests"], CKRS),
    "pa": collect([PY, "-B", "-m", "pytest", "--collect-only", "-p", "no:cacheprovider", "tests"], PA),
}
sealed_log = (AES / "evidence/p2/PYTEST-FULL.log").read_text(encoding="utf-8", errors="replace")
m = re.search(r"(\d+)\s+passed(?:,\s*(\d+)\s+failed)?(?:,\s*(\d+)\s+skipped)?", sealed_log)
out["sealed_pytest"] = {
    "log_sha256": hashlib.sha256((AES / "evidence/p2/PYTEST-FULL.log").read_bytes()).hexdigest(),
    "passed": int(m.group(1)) if m else None,
    "failed": int(m.group(2) or 0) if m else None,
    "skipped": int(m.group(3) or 0) if m else None,
    "total": (int(m.group(1)) + int(m.group(2) or 0) + int(m.group(3) or 0)) if m else None,
    "tail": sealed_log[-400:],
}
out["collect_reconcile"] = {
    "aes_collected_equals_sealed_total": (out["collect"]["aes"]["collected"] == out["sealed_pytest"]["total"]),
    "aes_collected": out["collect"]["aes"]["collected"], "sealed_total": out["sealed_pytest"]["total"],
}

# --------------------------------------------------------------- write
(ROOT / "probes").mkdir(exist_ok=True)
(ROOT / "probes/RESULTS.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")

summary = {
    "subject_match": out["subject_digest"]["match"],
    "policy_classes_ok": sum(1 for x in out["policy_classes"] if x.get("ok")),
    "policy_classes_total": len(out["policy_classes"]),
    "policy_forbid_ok": sum(1 for x in out["policy_forbid"] if x.get("ok")),
    "policy_forbid_total": len(out["policy_forbid"]),
    "visibility_gap_verdict": out["policy_visibility_gap"]["result"]["verdict"],
    "doctor_lf": {k: {"doctor_ok": v["doctor_ok"], "tree": v["tree_sha256"], "variant": (v.get("live_binding") or {}).get("tree_variant")} for k, v in out["doctor_lf_probe"].items()},
    "restore": out["seal_restore"],
    "installed_aes_diff": out["installed_diff"]["aes_cache_r23_vs_repo_p2"],
    "reachability": {"modules": out["reachability"]["module_count"], "reachable": out["reachability"]["reachable_count"],
                     "unreachable_top": out["reachability"]["unreachable_top_level"]},
    "collect": {k: v["collected"] for k, v in out["collect"].items()},
    "sealed_pytest": out["sealed_pytest"],
    "collect_reconcile": out["collect_reconcile"],
    "edl": out["edl"],
    "model_chain": out["model_chain"],
    "fleet_in_aes_ledger": [x["id"] for x in out["fleet_boundary"]["packet_records"] if x["in_aes_ledger"]],
}
(ROOT / "probes/SUMMARY.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                          encoding="utf-8", newline="\n")
print(json.dumps(summary, ensure_ascii=False, indent=2)[:6000])
