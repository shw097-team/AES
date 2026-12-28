"""Fixtures for r15/r16 contract tests (local TEST_ENV_ONLY)."""
from __future__ import annotations

import hashlib
import json
import subprocess
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
CLAIM_CEILING = "TEST_ENV_ONLY"


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, obj) -> None:
    write(path, json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def runtime_digest(pkg: Path) -> str:
    rows = []
    for p in sorted(pkg.rglob("*.py")):
        rel = p.relative_to(pkg)
        if any(part in ("__pycache__", ".pytest_cache") for part in rel.parts):
            continue
        rows.append(rel.as_posix() + "\0" + sha_bytes(p.read_bytes()) + "\n")
    return sha_bytes("".join(rows).encode("utf-8"))


def _git_init_commit(repo: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.invalid"],
                   cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "TEST"], cwd=repo, check=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "fixture"], cwd=repo, check=True)


def make_release_workspace(tmp_path: Path, *, aes_version: str = "1.1.2",
                           ckrs_version: str = "0.9.0",
                           pa_bc_version: str = "0.6.1",
                           pa_fde_version: str = "0.5.1") -> dict:
    """Create a clean four-component workspace fixture for release-gate tests."""
    # Keep the fixture path short on Windows (the nested plugin paths would
    # otherwise exceed MAX_PATH inside the managed temp directory).
    base = Path("C:/Projects/Agent_Workspace/AES_Workspace/tmp/r16tests")
    ws = base / ("w" + uuid.uuid4().hex[:10])
    aes = ws / "AES"
    pa = ws / "AES-PA-ASES"
    ckrs = ws / "AES-CKRS"
    # AES plugin distribution
    aes_plugin = aes / "plugin-dist/aes"
    write_json(aes_plugin / "plugin.json", {
        "name": "aes", "version": aes_version, "buildRevision": "r20-20261226",
    })
    write(aes_plugin / "runtime/src/aes/__init__.py", f'__version__ = "{aes_version}"\n')
    write(aes_plugin / "runtime/src/aes/orchestration.py", "# fixture\n")
    write(aes_plugin / "runtime/src/aes/cli.py", "# fixture\n")
    for rel in ("__init__.py", "effect_policy.py", "component_registry.py",
                "run_facade.py", "readiness.py", "bootstrap_control.py"):
        write(aes_plugin / f"runtime/src/aes/r23/{rel}", "# fixture r23\n")
    write(aes / "src/aes/__init__.py", f'__version__ = "{aes_version}"\n')
    # PA plugins
    for plugin, version in (("pa-ases-blueprint-compiler", pa_bc_version),
                            ("pa-ases-fde-stack", pa_fde_version)):
        p = pa / "plugin-dist" / plugin
        write_json(p / "plugin.json", {
            "name": plugin, "version": version, "buildRevision": "r20-20261226",
        })
        pkg = p / "src/pa_ases"
        write(pkg / "__init__.py", "# fixture\n")
        for mod in ("v1_common", "oirp_v1", "compiler_v1", "sbb_v1",
                    "fde_v1", "delivery_v1", "assure_v1", "policy_gate",
                    "chain_gates"):
            write(pkg / f"{mod}.py", f"# fixture {mod}\n")
        write_json(p / "runtime.json", {
            "schema_version": 1, "kind": "PA_ASES_PLUGIN_RUNTIME",
            "plugin_version": version, "runtime_digest": runtime_digest(pkg),
        })
    # CKRS plugin
    ck = ckrs / "plugin-dist/ckrs"
    write_json(ck / "plugin.json", {
        "name": "ckrs", "version": ckrs_version, "buildRevision": "r20-20261226",
    })
    rt = ck / "scripts/ckrs_runtime"
    write(rt / "__init__.py", f'__version__ = "{ckrs_version}"\n')
    for f in ("knowledge_v1.py", "knowledge_cli.py", "builtin.py"):
        write(rt / f, f"# fixture {f}\n")
    # AES evidence required by gate (schema-checked, not merely {"ok": true}).
    write_json(aes / "AMBP/r17/evidence/R17-SELF-CHECK.json", {
        "kind": "AES_AMBP_R17_SELF_CHECK", "ok": True,
        "status": "PASS", "errors": [], "error_count": 0,
    })
    write_json(aes / "AMBP/r17/evidence/R17-NEGATIVE-TESTS.json", {
        "kind": "AES_AMBP_R17_NEGATIVE_TESTS", "ok": True,
        "status": "PASS", "mutant_count": 31, "all_rejected": True,
    })
    axes = ("destructive gap, source reverse, integration regression, drift, "
            "requirements coverage, intent fidelity, tool coverage, feasibility, "
            "single owner, native E2E, unattended, internal conflict, blocker linkage, "
            "governance weight, full-scope")
    write(aes / "AMBP/r17/evidence/R17-AUDIT-REPORT.md", f"# audit\n\n{axes}\n")
    # CR registers all closed so closure gate passes (exact historical counts).
    cr_header = ("cr_id\tseverity\tsummary\tlinked_reqs\tclosure_gate\t"
                 "closure_required\towner\tstatus\n")
    write(aes / "AMBP/r17/governance/R17-CHANGE-REQUESTS.tsv",
          cr_header + "".join(
              f"CR-R17-{i:02d}\tP1\tfixture\t1\tG0\tx\tMain\tCLOSED_R19_CONSTRUCTION_TESTED\n"
              for i in range(1, 30)))
    write(aes / "AMBP/r17/governance/R16-CHANGE-REQUESTS.tsv",
          cr_header + "".join(
              f"CR-R16-{i:02d}\tP1\tfixture\t1\tG0\tx\tMain\tCLOSED_R19_CONSTRUCTION_TESTED\n"
              for i in range(1, 27)))
    write_json(aes / "evidence/r16/installed-e2e/summary.json", {
        "kind": "AES_R16_INSTALLED_ONLY_E2E", "ok": True,
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "loaded_path_escape": [],
        "artifacts": [{"name": n, "file": f"{n}.zip", "sha256": "a" * 64}
                      for n in ("aes", "ckrs", "pa-ases-blueprint-compiler", "pa-ases-fde-stack")],
        "commands": [{"label": "aes-version", "exit": 0}],
        "chain_results": [{"label": f"fixture-{i}", "ok": True} for i in range(6)],
        "ckrs_intent_ok": True,
        "pythonpath": None,
        "pythonpath_unset": True,
    })
    for repo in (aes, pa, ckrs):
        _git_init_commit(repo)
    return {"workspace": ws, "aes": aes, "pa": pa, "ckrs": ckrs}
