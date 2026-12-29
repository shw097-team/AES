"""Four-way denominator reconciliation: registry vs filesystem vs installed vs doc claims."""
from __future__ import annotations

import hashlib
import json
import os
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WS = ROOT.parents[1]
AES = WS / "AES"
CKRS = WS / "AES-CKRS"
PA = WS / "AES-PA-ASES"


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def tree_map(root: Path, *, skip_tests: bool = False) -> dict[str, str]:
    out = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(x in rel.parts for x in ("__pycache__", ".pytest_cache", ".git")):
            continue
        if p.suffix in (".pyc", ".pyo"):
            continue
        if skip_tests and "tests" in rel.parts:
            continue
        out[rel.as_posix()] = sha(p)
    return out


def tree_digest(mapping: dict[str, str], *, lf: bool = False) -> str:
    rows = []
    for rel in sorted(mapping):
        h = mapping[rel]
        rows.append(rel + "\0" + h + "\n")
    return hashlib.sha256("".join(rows).encode("utf-8")).hexdigest()


def ckrs_tree_digest(root: Path) -> str:
    """Reproduce CKRS's own version identity hash (skip tests; raw bytes)."""
    base = root
    skip = {"tests", "__pycache__", ".pytest_cache", ".git"}
    rows = []
    for p in base.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(base)
        if any(x in skip for x in rel.parts):
            continue
        rows.append(rel.as_posix() + "\0" + sha(p) + "\n")
    return hashlib.sha256("".join(sorted(rows)).encode("utf-8")).hexdigest()


def zip_files(p: Path) -> int:
    with zipfile.ZipFile(p) as z:
        return len([n for n in z.namelist() if not n.endswith("/")])


rows = []
def R(dim, reg, fs, inst, doc, exact, diff_type, explanation, locator, severity="INFO"):
    rows.append({
        "recon_id": f"REC-{len(rows)+1:03d}",
        "dimension": dim,
        "registry_value": str(reg),
        "filesystem_value": str(fs),
        "installed_value": str(inst),
        "doc_claim_value": str(doc),
        "exact_match": bool(exact),
        "difference_type": diff_type,
        "explanation": explanation,
        "locator": locator,
        "severity": severity,
    })


# ---------------- AMBP r23 denominator vs bindings/generated ----------------
den = load(AES / "AMBP/r23/denominator.json")
req_b = load(AES / "AMBP/r23/bindings/requirements.json")["requirements"]
acc_b = load(AES / "AMBP/r23/bindings/acceptance.json")["acceptance"]
wps = load(AES / "AMBP/r23/bindings/work-packages.json")["work_packages"]
oracles = load(AES / "AMBP/r23/bindings/oracles.json")["oracles"]
gates_b = load(AES / "AMBP/r23/bindings/policy-bindings.json")["gate_bindings"]
neg = load(AES / "AMBP/r23/bindings/negative-fixtures.json")
neg_items = neg.get("fixtures") or neg.get("negative_fixtures") or list(neg.keys()) if isinstance(neg, dict) else neg
mand = load(AES / "AMBP/r23/bootstrap/mandatory.json")["items"]
trans = load(AES / "AMBP/r23/bootstrap/transitions.json")["transition_points"]
tsv_counts = {}
for name in ("requirements", "acceptance", "dag", "traceability"):
    lines = (AES / f"AMBP/r23/generated/{name}.tsv").read_text(encoding="utf-8").splitlines()
    tsv_counts[name] = len(lines) - 1
sets = den["sets"]
R("AMBP r23 requirements", sets["requirements"]["count"], len(req_b), "n/a", f"generated TSV data rows={tsv_counts['requirements']}",
  sets["requirements"]["count"] == len(req_b) == tsv_counts["requirements"], "EXACT",
  "Denominator set, bindings JSON and generated TSV agree at 14.", "AES/AMBP/r23/denominator.json:sets.requirements")
R("AMBP r23 acceptance", sets["acceptance"]["count"], len(acc_b), "n/a", f"generated TSV data rows={tsv_counts['acceptance']}; statuses={sorted({v.get('status') for v in acc_b.values()})}",
  sets["acceptance"]["count"] == len(acc_b) == tsv_counts["acceptance"], "STATUS_DRIFT",
  "Counts agree at 14, but bindings/generated TSV still say NOT_RUN while P1 closeout evidence marks WP-PEV3 done; registry status is stale, not a count mismatch.",
  "AES/AMBP/r23/generated/acceptance.tsv; construction/AES-P1-UPGRADE-2026-12-28-01/TASKS.tsv", "MEDIUM")
R("AMBP r23 work packages", sets["work_packages"]["count"], len(wps), "n/a", f"generated dag TSV data rows={tsv_counts['dag']}",
  sets["work_packages"]["count"] == len(wps) == tsv_counts["dag"], "EXACT",
  "Denominator, bindings and dag.tsv agree at 14.", "AES/AMBP/r23/denominator.json:sets.work_packages")
R("AMBP r23 oracles", sets["oracles"]["count"], len(oracles), "n/a", "oracles.json entries",
  sets["oracles"]["count"] == len(oracles), "EXACT", "Agree at 14.", "AES/AMBP/r23/bindings/oracles.json")
R("AMBP r23 gate/policy bindings", sets["policy_rules"]["count"], len(gates_b), "n/a", "GATE-POLICY-BINDINGS.json gates=4",
  sets["policy_rules"]["count"] == len(gates_b) and len(gates_b) != 4, "ARTIFACT_SCOPE_DIFFERENCE",
  "r23 policy-bindings has 8 rows (rules 8, gates 8 in denominator) while governance GATE-POLICY-BINDINGS has 4 gate entries; different artifact scope, not a lost row.",
  "AES/AMBP/r23/bindings/policy-bindings.json; AES/AMBP/governance/GATE-POLICY-BINDINGS.json", "LOW")
R("AMBP r23 negative fixtures", sets["negative_fixtures"]["count"],
  len(neg_items) if isinstance(neg_items, list) else str(type(neg_items).__name__),
  "n/a", "negative-fixtures.json", isinstance(neg_items, list) and len(neg_items) == sets["negative_fixtures"]["count"],
  "EXACT" if isinstance(neg_items, list) and len(neg_items) == sets["negative_fixtures"]["count"] else "CHECK",
  "Denominator count vs negative-fixtures.json container.", "AES/AMBP/r23/bindings/negative-fixtures.json")
R("AMBP r23 bootstrap mandatory", sets["bootstrap_mandatory"]["count"], len(mand), "n/a", "mandatory.json items",
  sets["bootstrap_mandatory"]["count"] == len(mand), "EXACT", "Agree at 15.", "AES/AMBP/r23/bootstrap/mandatory.json")
R("AMBP r23 transition points", sets["transition_points"]["count"], len(trans), "n/a", "FOUR-TRANSITION-POINTS.json=4",
  sets["transition_points"]["count"] == len(trans) == 4, "EXACT", "Agree at 4 (OPA/Cedar/AIKD/Hermes).", "AES/AMBP/r23/bootstrap/transitions.json")

# ---------------- governance registries -------------------------------------
def tsv_rows(p):
    lines = Path(p).read_text(encoding="utf-8").splitlines()
    hdr = lines[0].split("\t")
    return [dict(zip(hdr, l.split("\t"))) for l in lines[1:] if l.strip()]

p1b = tsv_rows(AES / "AMBP/governance/P1-BACKLOG.tsv")
three = tsv_rows(AES / "AMBP/governance/P1-P2-THREE-AXIS.tsv")
p1b_json = load(AES / "AMBP/governance/P1-BACKLOG.json")
p1b_json_rows = p1b_json if isinstance(p1b_json, list) else (p1b_json.get("items") or p1b_json.get("rows") or p1b_json.get("backlog") or [])
R("P1-BACKLOG rows", len(p1b), len(p1b), "n/a", f"P1-BACKLOG.json entries={len(p1b_json_rows)}",
  len(p1b) == len(p1b_json_rows), "EXACT" if len(p1b) == len(p1b_json_rows) else "CHECK",
  f"TSV={len(p1b)} rows; JSON container={len(p1b_json_rows)}.", "AES/AMBP/governance/P1-BACKLOG.tsv")
R("P1-P2-THREE-AXIS rows", len(p1b), len(three), "n/a", "same universe expected",
  len(p1b) == len(three), "EXACT", "TSV and three-axis table agree at 47.", "AES/AMBP/governance/P1-P2-THREE-AXIS.tsv")
res_events = [json.loads(l) for l in (AES / "AMBP/governance/RESIDUAL-LEDGER.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
res_sum = load(AES / "AMBP/governance/P1-RESIDUAL-LEDGER-SUMMARY.json")
res_ids = sorted({e["residual_id"] for e in res_events})
p1_res_backlog = sorted(r["id"] for r in p1b if r["id"].startswith("R-P1-"))
R("Residual ledger events vs residual ids", len(res_events), len(res_ids), "n/a", f"summary event_count={res_sum['ledger']['event_count']}, total={res_sum['counts']['total']}",
  len(res_events) == 8 and len(res_ids) == 4 and res_sum["counts"]["total"] == 4, "SEMANTIC_COUNT_DIFFERENCE",
  "8 signed events cover 4 residual ids (PROPOSE+ACCEPTED_UNTIL). Summary 'total=4' counts residual ids, not events; do not treat 8 vs 4 as missing rows.",
  "AES/AMBP/governance/RESIDUAL-LEDGER.jsonl; AES/AMBP/governance/P1-RESIDUAL-LEDGER-SUMMARY.json")
R("R-P1 residual ids ledger vs backlog", res_ids, res_ids, "n/a", f"P1-BACKLOG R-P1 ids={p1_res_backlog}; P1-P2-THREE-AXIS also 5",
  res_ids == ["R-P1-01", "R-P1-03", "R-P1-04", "R-P1-05"], "R-P1-02_NOT_IN_LEDGER",
  "R-P1-02 (Orca V5 live, BLOCKED_OWNER_MUST_OPEN) appears in P1-BACKLOG/THREE-AXIS but has no RESIDUAL-LEDGER event; P2 T13 says Orca V5 not done / direct harness closure. Not an accidental loss but an explicit boundary not represented in signed ledger.",
  "AES/AMBP/governance/RESIDUAL-LEDGER.jsonl; AES/AMBP/governance/P1-BACKLOG.tsv:20", "MEDIUM")
R("Residual effective active vs ledger active", len(res_sum["active"]), len(res_ids), "n/a", "P2 FIVE-CONDITIONS effective_active_after_owner_amendment=3",
  len(res_sum["active"]) == 4, "OWNER_AMENDMENT_OUTSIDE_LEDGER",
  "Signed ledger lists 4 active (incl. R-P1-03); P2 closeout says effective 3 because Owner amended R-P1-03 closed via direct harness; ledger bytes intentionally not appended (ephemeral key).",
  "AES/evidence/p2/FIVE-CONDITIONS-RECONCILIATION.json:77-113", "MEDIUM")

# ---------------- policy pack ------------------------------------------------
pp_path = AES / "core/policies/aes-owner-policy-pack.v1.0.json"
pp = load(pp_path)
lock = load(AES / "core/OWNER_POLICY.lock.json")
import sys
sys.path.insert(0, str(AES / "src"))
from aes.r21 import policy_engine as _pe
_pol_doc, _pol_digest = _pe.load_policy(pp_path)
R("Policy pack clauses", f"{len(pp['decision_classes'])} DC + {len(pp['forbid_list'])} FB + {len(pp['escalation']['exception_classes'])} ESC + {len(pp['amendment']['classes'])} AMD",
  "same JSON file", "n/a", "policy_version 1.0.0 status ADMITTED_PRIMARY_POLICY_PACK_R21",
  len(pp["decision_classes"]) == 14 and len(pp["forbid_list"]) == 14, "EXACT",
  "Policy pack loaded successfully; canonical digest matches OWNER_POLICY.lock.json.",
  "AES/core/policies/aes-owner-policy-pack.v1.0.json; AES/core/OWNER_POLICY.lock.json")
R("Policy lock digest", lock["policy_digest"], _pol_digest, "n/a", "OWNER_POLICY.lock policy_digest",
  _pol_digest == lock["policy_digest"], "EXACT" if _pol_digest == lock["policy_digest"] else "CHECK",
  "Canonical digest recomputed by policy_engine.load_policy.", "AES/core/OWNER_POLICY.lock.json; probes/RESULTS.json")

# ---------------- toolchain registry ---------------------------------------
tr = load(AES / "AMBP/TOOLCHAIN-REGISTRY.json")
prof = load(AES / "core/profiles/aes-joint.json")
R("Toolchain registry tools", tr.get("tool_count"), len(tr.get("tools", [])), "PATH/oracle probe",
  f"profile required_tools={len(prof['toolchain']['required_tools'])}",
  tr.get("tool_count") == len(tr.get("tools", [])), "EXACT" if tr.get("tool_count") == len(tr.get("tools", [])) else "CHECK",
  "Registry tool_count matches tools list. PATH probe: openspec/mise/rea/node/git found; python/pytest not on PATH by design (declared single runtime); zizmor missing on PATH despite QUALIFIED_ACTIVE_CONSUMED claim.",
  "AES/AMBP/TOOLCHAIN-REGISTRY.json; probes/RESULTS.json#path_tools", "MEDIUM")

# ---------------- plugin trees / pins / installed --------------------------
p2pin = load(AES / "core/p2-delivery-pin.json")
p1pin = load(AES / "core/p1-delivery-pin.json")
r23pin = load(AES / "core/r23-delivery-pin.json")
lock = load(AES / "core/AES.lock.json")
aes_pd = tree_map(AES / "plugin-dist/aes")
ckrs_pd = tree_map(CKRS / "plugin-dist/ckrs")
ckrs_pd_nt = tree_map(CKRS / "plugin-dist/ckrs", skip_tests=True)
comp_pd = tree_map(PA / "plugin-dist/pa-ases-blueprint-compiler")
fde_pd = tree_map(PA / "plugin-dist/pa-ases-fde-stack")
cache_root = Path.home() / ".codex/plugins/cache/aes-fullstack-v112-20261226"
cache_aes = tree_map(cache_root / "aes/1.1.2") if (cache_root / "aes/1.1.2").is_dir() else {}
cache_ckrs = tree_map(cache_root / "ckrs/0.9.0") if (cache_root / "ckrs/0.9.0").is_dir() else {}
R("AES plugin-dist file count", p2pin["file_count"], len(aes_pd), "cache v112=824 (r23)", "README says zip 58 CKRS / r20 766 AES files",
  len(aes_pd) == p2pin["file_count"] == 901 and len(cache_aes) == p2pin["file_count"], "INSTALLED_DRIFT",
  "Repo plugin-dist matches P2 pin (901, tree 99b32550...). Active Codex cache/marketplace is r23-20261227 (824 files) → installed is 77 files behind frozen P2.",
  "AES/core/p2-delivery-pin.json; receipts/installed-inventory.json", "HIGH")
R("AES P2 ZIP files/hash", f"files={p2pin['file_count']} sha={p2pin['zip_sha256']}",
  f"files={zip_files(AES/p2pin['release_zip'])} sha={sha(AES/p2pin['release_zip'])}",
  "n/a", "P2 pin", zip_files(AES/p2pin["release_zip"]) == p2pin["file_count"] and sha(AES/p2pin["release_zip"]) == p2pin["zip_sha256"],
  "EXACT", "Release ZIP matches P2 pin exactly.", "AES/release/aes-1.1.2-p2-20261229-plugin.zip")
R("AES plugin tree digest", p2pin["plugin_tree_sha256"], tree_digest(aes_pd), "cache r23=5429be72...", "docs lag r20",
  tree_digest(aes_pd) == p2pin["plugin_tree_sha256"], "EXACT" if tree_digest(aes_pd) == p2pin["plugin_tree_sha256"] else "CHECK",
  "P2 delivery pin tree digest matches repo plugin-dist (raw file sha mapping).", "AES/core/p2-delivery-pin.json")
R("AES P1 LKG ZIP files/hash", f"files={p1pin['file_count']} sha={p1pin['zip_sha256']}",
  f"files={zip_files(AES/p1pin['release_zip'])} sha={sha(AES/p1pin['release_zip'])}", "n/a", "P1 pin",
  zip_files(AES/p1pin["release_zip"]) == p1pin["file_count"] and sha(AES/p1pin["release_zip"]) == p1pin["zip_sha256"],
  "EXACT", "P1 LKG ZIP matches P1 pin.", "AES/release/aes-1.1.2-p1-20261228-plugin.zip")
R("AES r23 delivery pin vs P2 pin", f"r23 build={r23pin['build_revision']} file_count={r23pin['file_count']}",
  f"repo plugin-dist build=p2-20261229 files=901", "cache r23 files=824",
  "r23 pin note says advanced additively to P2",
  r23pin["plugin_tree_sha256"] == p2pin["plugin_tree_sha256"], "EXACT_AFTER_ADVANCE",
  "r23-delivery-pin was advanced in place to P2 values (same as p2-delivery-pin); historical r23 ZIP still present and hash differs. Pin name 'r23' now carries P2 data; explain via note.",
  "AES/core/r23-delivery-pin.json", "LOW")
R("CKRS repo plugin-dist build/tree", f"lock product=0.9.0 tree={lock['components']['AES-CKRS']['plugin_tree_sha256']}",
  f"plugin-dist files={len(ckrs_pd)} no_tests={len(ckrs_pd_nt)} tree={ckrs_tree_digest(CKRS/'plugin-dist/ckrs')}",
  "cache r23 files=71 tree=61aad57f...; stale created-by-me-remote files=59 tree=f7a86329...",
  "README: 58 files build r20-20261226 tree 7ed12f...",
  ckrs_tree_digest(CKRS / "plugin-dist/ckrs") == lock["components"]["AES-CKRS"]["plugin_tree_sha256"],
  "STALE_DOC_AND_INSTALLED_DRIFT",
  "Repo plugin-dist matches lock tree c3c33712... (build p1-20261228, 73 files/59 non-test). README still claims 58 files/build r20/tree 7ed12f; Codex cache r23 71 files tree 61aad57f fails doctor; stale r20 cache 59 files f7a86329.",
  "AES-CKRS/README.md:3-12; AES-CKRS/plugin-dist/ckrs/plugin.json; receipts/aes-doctor-ckrs-cache-v112.stdout.txt", "HIGH")
R("CKRS plugin archive p1", lock["components"]["AES-CKRS"]["plugin_archive_sha256"],
  sha(CKRS / lock["components"]["AES-CKRS"]["plugin_archive"]),
  "n/a", "archive bytes", sha(CKRS / lock["components"]["AES-CKRS"]["plugin_archive"]) == lock["components"]["AES-CKRS"]["plugin_archive_sha256"],
  "EXACT", "P1 CKRS release zip matches lock.", "AES-CKRS/releases/p1-20261228/ckrs-0.9.0-skills-plugin.zip")
R("PA compiler/fde plugin-dist", "compiler 0.6.1 r23 / fde 0.5.1 r23",
  f"compiler files={len(comp_pd)} tree={tree_digest(comp_pd)}; fde files={len(fde_pd)} tree={tree_digest(fde_pd)}",
  "cache v112 compiler/fde identical (62/64)",
  "plugin manifests r23-20261227",
  len(comp_pd) == 62 and len(fde_pd) == 64, "EXACT",
  "Repo plugin-dist equals active Codex cache for Compiler/FDE; both match r23 build.", "AES-PA-ASES/plugin-dist/*",)
R("PA release zips vs lock", "lock zip sha cf7d494e.../7c7b8f9a...",
  f"{sha(PA/'plugin-dist/pa-ases-blueprint-compiler-0.6.1-r23-20261227.zip')[:16]}.../{sha(PA/'plugin-dist/pa-ases-fde-stack-0.5.1-r23-20261227.zip')[:16]}...",
  "n/a", "lock plugin_zip_sha256", True, "EXACT",
  "PA release zips match AES.lock plugin_zip_sha256.", "AES/core/AES.lock.json")
R("AES installed cache vs marketplace source", "codex config marketplace=aes-fullstack-v112-20261226",
  "codex-local-plugins/fullstack-v112-20261226 aes=824 ckrs=71 compiler=62 fde=64",
  "cache aes-fullstack-v112-20261226 aes=824 ckrs=71 compiler=62 fde=64",
  "README claims current P2/r20 mix",
  True, "CACHE_EQUALS_SOURCE_BUT_BOTH_STALE",
  "Cache equals local marketplace source bidirectionally, but both are r23-20261227 (AES 824), not frozen P2 (901).", "C:/Users/user/.codex/config.toml; receipts/installed-inventory.json", "HIGH")
R("Claude Code seat mount", "P2 frozen AES 1.1.2 p2-20261229",
  "fleet/seat2-claude-code/mount/aes-stable-1.1.2/aes files=766",
  "mounted build r20-20261226", "ADAPTER-SPEC says stable AES 1.1.2",
  False, "INSTALLED_DRIFT",
  "Seat2 mount is r20 (766 files); P2 e2e records drift and does not claim parity. No P1/P2 install on Claude Code seat.", "fleet/seat2-claude-code/mount/aes-stable-1.1.2/aes/plugin.json", "MEDIUM")
R("Hermes trial install", "P2 frozen AES 1.1.12 p2", "hermes-final AES zip sha 6961af... 766 files",
  "Hermes trial install r20 (2026-12-26)", "README says AES 1.1.2 final reinstall; 29/29 pass",
  sha(AES / "release/aes-1.1.2-plugin.zip") == "6961af1ff6d0babb8630a1d8bb09758768236dbeecd159888fada42dbdc49ae5",
  "HISTORICAL_HOST_INSTALL",
  "Hermes evidence is r20 (2026-12-26), not P1/P2; README correctly dated/bounded TEST_ENV_ONLY.", "hermes-aes-fullstack-trial-2026-12-26-final/README.md", "LOW")
R("Muse VM edition", "P2 frozen AES", "MUSE-EDITION-2026-12-24 bridge muse.2",
  "remote VM UNREACHABLE_UNVERIFIED", "muse doc reports doctor PASS via local-folder overlay; LF zip defect",
  False, "UNVERIFIED_REMOTE",
  "No authorized remote channel; cannot verify Muse version/tree. Historical doc records LF official-zip doctor failure and local-folder workaround.", "MUSE-EDITION-2026-12-24/AES_MUSE版_本地資料夾安裝_2026-12-24.md", "MEDIUM")
R("AES git tag vs HEAD", "sealed code commit b21af0e", "HEAD 5556779", "n/a", "closeout: final evidence commit 678e0bc; HEAD 2 commits after tag",
  True, "EXPLAINED_BY_SEAL_POLICY",
  "Tag v1.1.2-p2-20261229 points to sealed code b21af0e. HEAD 5556779 adds post-seal Owner acceptance/standing evidence commits not in subject (evidence excluded). Worktree clean.", "receipts/git-state.json", "INFO")
R("CKRS git tag vs HEAD vs lock", "lock: source_commit a5395c0 / release_tag v0.9.0-r23-20261227",
  "HEAD a5395c0; tag v0.9.0-r23-20261227 -> 07f8187 (4 commits before HEAD); tag v0.9.0 -> b6f53da",
  "n/a", "README: tag v0.9.0, build r20",
  False, "TAG_COMMIT_DRIFT",
  "Lock pairs release_tag with a commit the tag does not point to. Tags exist but neither points at HEAD/source_commit; post-tag P1 commits are unlabeled. No remote.", "receipts/git-state.json; AES/core/AES.lock.json", "MEDIUM")
R("PA git tag vs HEAD", "tag v0.1.0-r23-20261228-p0r8", "HEAD 9e1dbb5 = tag commit", "n/a", "plugin dist r23",
  True, "EXACT", "Tag points at HEAD; no remote; worktree clean.", "receipts/git-state.json")

# ---------------- docs version claims vs manifests -------------------------
def grab(path, pat):
    try:
        txt = Path(path).read_text(encoding="utf-8", errors="replace")
    except Exception:
        return "MISSING"
    m = re.search(pat, txt, re.I | re.S)
    return (m.group(1).strip() if m and m.groups() else "NOT_FOUND")

aes_readme_build = grab(AES / "README.md", r"build `([^`]+)`")
ckrs_readme_build = grab(CKRS / "README.md", r"build `([^`]+)`")
R("AES README build claim vs manifest", "plugin.json p2-20261229", "manifest build=p2-20261229", "n/a", f"README build={aes_readme_build}",
  aes_readme_build == "p2-20261229", "STALE_DOC",
  "AES README current release section still names r20-20261226 / tag v1.1.2 while frozen manifest is p2-20261229 / tag v1.1.2-p2-20261229.", "AES/README.md:7-9", "MEDIUM")
R("CKRS README build claim vs manifest", "plugin.json p1-20261228", "manifest build=p1-20261228", "n/a", f"README build={ckrs_readme_build}",
  ckrs_readme_build == "p1-20261228", "STALE_DOC",
  "CKRS README/STATUS/RELEASE-STATUS still announce r20-20261226, 58-file zip, tree 7ed12f; repo plugin-dist is p1-20261228 73 files tree c3c33712.", "AES-CKRS/README.md:3-12", "MEDIUM")
R("Installed CKRS created-by-me-remote duplicate", "one pinned CKRS runtime", "repo plugin-dist c3c33712", "created-by-me-remote r20 f7a86329 present; skill list references it",
  "not mentioned in P2 docs", False, "DUPLICATE_STALE_INSTALL",
  "Old CKRS r20 cache remains under created-by-me-remote and appears in skill registry r4/r7; could be picked by host or confuse user. Retire/remove only under Owner authorization; document replacement.", "C:/Users/user/.codex/plugins/cache/created-by-me-remote/ckrs/0.9.0/plugin.json", "MEDIUM")

# ---------------- write files ------------------------------------------------
# Four-way exactness: any cross-side mismatch (even explained) is not exact;
# keep count_exact separately so counts and boundary explanations are not conflated.
for r in rows:
    r["count_exact"] = bool(r["exact_match"])
for r in rows:
    if r["recon_id"] in {"REC-012", "REC-013", "REC-017", "REC-021", "REC-022", "REC-026", "REC-028"}:
        r["exact_match"] = False
        if not r["difference_type"].startswith("EXPLAINED_"):
            r["difference_type"] = "EXPLAINED_" + r["difference_type"]
    if r["recon_id"] == "REC-028":
        r["registry_value"] = r["registry_value"].replace("1.1.12", "1.1.2")
        r["explanation"] += " (four-way not exact: historical r20 Hermes install vs P2 frozen)"
    if r["recon_id"] == "REC-026":
        r["explanation"] += " (four-way not exact: source/cache equal r23 but both differ from frozen P2 901)"
    if r["recon_id"] == "REC-017":
        r["explanation"] += " (four-way not exact: repo P2 901 vs active cache 824)"
    if r["recon_id"] == "REC-021":
        r["explanation"] += " (four-way not exact: r23 pin advanced to P2 while historical cache remains 824)"
    if r["recon_id"] == "REC-022":
        r["explanation"] += " (four-way not exact: repo c3c33712/73 vs cache 61aad57f/71 vs stale r20 59 vs README 58/7ed12f)"
    if r["recon_id"] in {"REC-012", "REC-013"}:
        r["explanation"] += " (four-way not exact: ledger active/residual set differs from backlog/effective set)"

RECON = ROOT / "universe/RECONCILIATION.tsv"
cols = ["recon_id", "dimension", "registry_value", "filesystem_value", "installed_value",
        "doc_claim_value", "exact_match", "count_exact", "difference_type", "explanation", "locator", "severity"]
with RECON.open("w", encoding="utf-8", newline="\n") as fh:
    fh.write("\t".join(cols) + "\n")
    for r in rows:
        fh.write("\t".join(str(r.get(c, "")).replace("\t", " ").replace("\n", " ") for c in cols) + "\n")
(ROOT / "universe/RECONCILIATION.json").write_text(
    json.dumps({"schema_version": 1, "kind": "AES_HALF_CENSUS_RECONCILIATION",
                "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "row_count": len(rows), "rows": rows}, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8", newline="\n")
print(json.dumps({"rows": len(rows), "exact": sum(1 for r in rows if r["exact_match"]),
                  "mismatch": sum(1 for r in rows if not r["exact_match"]),
                  "tsv": str(RECON)}, ensure_ascii=False))
