from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
ALL_TOOLS = [
    "goals__create_goal", "goals__update_goal", "functions__update_plan",
    "multi_agent_v1__spawn_agent", "multi_agent_v1__send_input",
    "multi_agent_v1__wait_agent", "multi_agent_v1__close_agent",
]


def cli(*args: str, timeout: float = 90):
    proc = subprocess.run(
        [sys.executable, "-B", str(CLI), *args],
        cwd=str(ROOT), env=ENV, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout, check=False)
    try:
        body = json.loads(proc.stdout)
    except Exception:  # noqa: BLE001
        body = None
    return proc, body


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _scope() -> dict:
    return {
        "scope_id": "v062-norm",
        "allowed_sources": [{"family": "knowledge", "root_id": "fixture"}],
    }


def _bootstrap(tmp_path: Path):
    cap = tmp_path / "caps.json"
    proc, body = cli(
        "host-activation-probe", "--tools-json", json.dumps(ALL_TOOLS),
        "--out", str(cap))
    assert proc.returncode == 0, (proc.stderr, body)
    run = tmp_path / "run"
    proc, body = cli(
        "research-bootstrap", "--question", "請研究這個問題",
        "--scope-json", json.dumps(_scope(), ensure_ascii=False),
        "--capabilities-file", str(cap), "--out", str(run))
    assert proc.returncode == 0, (proc.stderr, body)
    return run


def _receipt(run: Path) -> Path:
    events = []
    subagents = []
    for i in (1, 2):
        aid = f"agent-{i}"
        events.extend([
            {"type": "spawn", "tool": "multi_agent_v1__spawn_agent",
             "agent_id": aid, "call_id": f"call-s{i}"},
            {"type": "wait", "tool": "multi_agent_v1__wait_agent",
             "agent_id": aid, "call_id": f"call-w{i}"},
            {"type": "close", "tool": "multi_agent_v1__close_agent",
             "agent_id": aid, "call_id": f"call-c{i}"},
        ])
        subagents.append({
            "agent_id": aid, "role": "evidence" if i == 1 else "counterevidence",
            "read_only": True, "canonical_writer": False,
            "status": "completed",
        })
    receipt = run / "native-receipt.json"
    receipt.write_text(json.dumps({
        "schema_version": 1,
        "kind": "NativeOrchestrationReceipt",
        "goal": {"tool": "goals__create_goal", "id": "goal-1",
                 "status": "active"},
        "exec_plan": {
            "tool": "functions__update_plan", "ref": "execplan.json",
            "digest": _sha(run / "execplan.json"), "mode": "native_plan",
        },
        "run_binding": {
            "brief_sha256": _sha(run / "brief.json"),
            "goal_card_sha256": _sha(run / "goal-card.json"),
            "execplan_sha256": _sha(run / "execplan.json"),
        },
        "events": events,
        "subagents": subagents,
        "main": {"canonical_writer": True},
        "canonical_parallel_writers": 0,
    }), encoding="utf-8")
    return receipt


def _source(tmp_path: Path) -> Path:
    src = tmp_path / "sources"
    src.mkdir()
    (src / "spec.md").write_text(
        "The authorization server MUST require TLS for token endpoint requests.\n"
        "The authorization server SHOULD document error codes.\n"
        "The client MAY request scope.\n",
        encoding="utf-8")
    return src


def test_v062_normative_strength_accepts_match_and_rejects_upgrade_downgrade(tmp_path):
    src = _source(tmp_path)
    out = tmp_path / "audit.json"
    good = tmp_path / "good.md"
    good.write_text(
        "# answer\n"
        "The authorization server MUST require TLS file:spec.md:1.\n",
        encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(good),
        "--dimension", "answer", "--source-root", str(src),
        "--min-locators", "0", "--min-source-files", "1",
        "--min-source-coverage", "0",
        "--strict-coverage", "--out", str(out))
    assert proc.returncode == 0, (proc.stderr, body)
    audit = json.loads(out.read_text(encoding="utf-8"))
    assert audit["normative_strength"]["checked_lines"] == 1
    assert audit["normative_strength"]["mismatch_count"] == 0

    downgrade = tmp_path / "downgrade.md"
    downgrade.write_text(
        "# answer\n"
        "The authorization server SHOULD require TLS file:spec.md:1.\n",
        encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(downgrade),
        "--dimension", "answer", "--source-root", str(src),
        "--min-locators", "0", "--min-source-files", "1",
        "--min-source-coverage", "0", "--strict-coverage")
    assert proc.returncode != 0
    assert any("NORMATIVE_STRENGTH_MISMATCH" in e and "SHOULD!=MUST" in e
               for e in body["errors"])

    upgrade = tmp_path / "upgrade.md"
    upgrade.write_text(
        "# answer\n"
        "The client MUST request scope file:spec.md:3.\n",
        encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(upgrade),
        "--dimension", "answer", "--source-root", str(src),
        "--min-locators", "0", "--min-source-files", "1",
        "--min-source-coverage", "0", "--strict-coverage")
    assert proc.returncode != 0
    assert any("NORMATIVE_STRENGTH_MISMATCH" in e and "MUST!=MAY" in e
               for e in body["errors"])

    # A modal claim without a cited locator must fail closed rather than being
    # silently skipped.
    unlocated = tmp_path / "unlocated.md"
    unlocated.write_text(
        "# answer\nThe authorization server SHOULD require TLS.\n",
        encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(unlocated),
        "--dimension", "answer", "--source-root", str(src),
        "--min-locators", "0")
    assert proc.returncode != 0
    assert any("NO_VALIDATED_LOCATOR_FOR_MODAL_CLAIM" in e
               for e in body["errors"])

    # Without a source root, a report containing modality must not fail open.
    proc, body = cli(
        "report-audit", "--report", str(unlocated),
        "--dimension", "answer", "--min-locators", "0")
    assert proc.returncode != 0
    assert "NORMATIVE_SOURCE_ROOT_REQUIRED" in body["errors"]


def test_v062_closeout_blocks_normative_mismatch_before_manifest(tmp_path):
    src = _source(tmp_path)
    registry = tmp_path / "registry.json"
    registry.write_text(json.dumps({
        "schema_version": 1,
        "scope_id": "v062-norm",
        "allowed_base": str(tmp_path),
        "roots": [{
            "root_id": "sources", "family": "knowledge",
            "owner": "fixture", "scope": "sources", "enabled": True,
            "authorized": True, "evidence_ref": "test",
            "path": src.name, "kind": "directory",
        }],
    }), encoding="utf-8")
    run = _bootstrap(tmp_path)
    receipt = _receipt(run)
    proc, body = cli(
        "host-receipt-verify", "--phase", "activation",
        "--receipt-file", str(receipt), "--run-dir", str(run),
        "--min-lanes", "2", "--local-test-env-only")
    assert proc.returncode == 0, (proc.stderr, body)
    proc, body = cli(
        "search-batch", "--registry", str(registry),
        "--queries-json", json.dumps(["MUST", "TLS"]),
        "--summary-only", "--run-dir", str(run),
        "--out", str(run / "searches" / "batch-01"))
    assert proc.returncode == 0, (proc.stderr, body)
    report = run / "research-report.md"
    report.write_text(
        "# answer\n"
        "The authorization server SHOULD require TLS file:spec.md:1.\n"
        "## source_locator\nfile:spec.md:1\n"
        "## evidence\nfile:spec.md:1\n"
        "## limitations\nfixture only\n",
        encoding="utf-8")
    proc, body = cli(
        "research-closeout", "--run-dir", str(run),
        "--report", "research-report.md", "--brief-file", "brief.json",
        "--source-root", str(src), "--receipt-file", "native-receipt.json",
        "--local-test-env-only")
    assert proc.returncode != 0
    assert "REPORT_AUDIT_FAILED" in body["errors"]
    assert any("NORMATIVE_STRENGTH_MISMATCH" in e
               for e in body["report_audit"]["errors"])
    gate = json.loads((run / "research-gate.json").read_text(encoding="utf-8"))
    assert gate["status"] == "ACTIVE"
    assert not (run / "host-completion.json").exists()
    assert not (run / "delivery-manifest.json").exists()

    # Even a correctly-worded modal claim must not close out fail-open when the
    # source root is omitted from closeout.
    report.write_text(
        "# answer\nThe authorization server MUST require TLS file:spec.md:1.\n"
        "## source_locator\nfile:spec.md:1\n"
        "## evidence\nfile:spec.md:1\n"
        "## limitations\nfixture only\n",
        encoding="utf-8")
    proc, body = cli(
        "research-closeout", "--run-dir", str(run),
        "--report", "research-report.md", "--brief-file", "brief.json",
        "--receipt-file", "native-receipt.json",
        "--local-test-env-only")
    assert proc.returncode != 0
    assert "REPORT_AUDIT_FAILED" in body["errors"]
    assert "NORMATIVE_SOURCE_ROOT_REQUIRED" in body["report_audit"]["errors"]
    assert json.loads((run / "research-gate.json").read_text(
        encoding="utf-8"))["status"] == "ACTIVE"
    assert not (run / "delivery-manifest.json").exists()
    assert not (run / "host-completion.json").exists()


def test_v062_normative_aliases_contrastive_and_strict_citation_edges(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "alias.md").write_text(
        "The client SHALL request scope.\n"
        "The server MUST require TLS.\n"
        "The client MAY request scope.\n"
        "The authorization server SHOULD document errors.\n",
        encoding="utf-8")
    out = tmp_path / "alias-audit.json"

    # SHALL and REQUIRED are canonical MUST-level aliases, not mismatches.
    aliases = tmp_path / "aliases.md"
    aliases.write_text(
        "# answer\n"
        "The client MUST request scope file:alias.md:1.\n"
        "The client REQUIRED request scope file:alias.md:1.\n",
        encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(aliases),
        "--dimension", "answer", "--source-root", str(src),
        "--min-locators", "0", "--min-source-files", "1",
        "--min-source-coverage", "0", "--strict-coverage", "--out", str(out))
    assert proc.returncode == 0, (proc.stderr, body)
    assert json.loads(out.read_text(encoding="utf-8"))[
        "normative_strength"]["mismatch_count"] == 0

    # A contrastive explanation ("MUST, not SHOULD") is not a second claim.
    contrast = tmp_path / "contrast.md"
    contrast.write_text(
        "# answer\n"
        "The server MUST, not SHOULD, require TLS file:alias.md:2.\n",
        encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(contrast),
        "--dimension", "answer", "--source-root", str(src),
        "--min-locators", "0", "--min-source-files", "1",
        "--min-source-coverage", "0", "--strict-coverage")
    assert proc.returncode == 0, (proc.stderr, body)

    # Ambiguous basenames cannot silently skip a modal claim.
    amb = tmp_path / "amb"
    (amb / "a").mkdir(parents=True)
    (amb / "b").mkdir(parents=True)
    (amb / "a" / "dup.md").write_text("The server MUST require TLS.\n", encoding="utf-8")
    (amb / "b" / "dup.md").write_text("The server MUST require TLS.\n", encoding="utf-8")
    ambiguous = tmp_path / "ambiguous.md"
    ambiguous.write_text(
        "# answer\nThe server MUST require TLS dup.md:1.\n",
        encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(ambiguous),
        "--dimension", "answer", "--source-root", str(amb),
        "--min-locators", "0", "--min-source-files", "1",
        "--min-source-coverage", "0", "--strict-coverage")
    assert proc.returncode != 0
    assert any("UNRESOLVED_FILE_LOCATOR" in e for e in body["errors"])
    assert any("UNRESOLVED_LOCATOR_FOR_MODAL_CLAIM" in e
               for e in body["errors"])

    # More than 500 locator occurrences must not truncate the validation index.
    big = tmp_path / "big-src"
    big.mkdir()
    (big / "big.md").write_text(
        "\n".join(f"Line {i} MUST apply." for i in range(1, 511)) + "\n",
        encoding="utf-8")
    report = tmp_path / "big-report.md"
    locators = " ".join(["file:big.md:1"] * 505)
    report.write_text(
        "# answer\n" + locators + "\n"
        "The client SHOULD request file:big.md:510.\n",
        encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(report),
        "--dimension", "answer", "--source-root", str(big),
        "--min-locators", "0", "--min-source-files", "1",
        "--min-source-coverage", "0")
    assert proc.returncode != 0
    assert any("SHOULD!=MUST" in e for e in body["errors"])


def test_v062_normative_not_recommended_and_article_contrastive(tmp_path):
    src = tmp_path / "src2"
    src.mkdir()
    (src / "modal.md").write_text(
        "The client MUST NOT use implicit flow.\n"
        "Using implicit flow is NOT RECOMMENDED.\n",
        encoding="utf-8")
    mismatch = tmp_path / "not-recommended-downgrade.md"
    mismatch.write_text(
        "# answer\n"
        "Implicit flow is NOT RECOMMENDED file:modal.md:1.\n",
        encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(mismatch),
        "--dimension", "answer", "--source-root", str(src),
        "--min-locators", "0", "--min-source-files", "1",
        "--min-source-coverage", "0", "--strict-coverage")
    assert proc.returncode != 0
    assert any("NOT RECOMMENDED!=MUST NOT" in e for e in body["errors"])

    exact = tmp_path / "not-recommended-exact.md"
    exact.write_text(
        "# answer\n"
        "Using implicit flow is NOT RECOMMENDED file:modal.md:2.\n",
        encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(exact),
        "--dimension", "answer", "--source-root", str(src),
        "--min-locators", "0", "--min-source-files", "1",
        "--min-source-coverage", "0", "--strict-coverage")
    assert proc.returncode == 0, (proc.stderr, body)

    # "not a MUST" is contrastive prose, not a MUST assertion.
    contrast = tmp_path / "not-a-must.md"
    contrast.write_text(
        "# answer\n"
        "This is not a MUST requirement file:modal.md:2.\n",
        encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(contrast),
        "--dimension", "answer", "--source-root", str(src),
        "--min-locators", "0", "--min-source-files", "1",
        "--min-source-coverage", "0", "--strict-coverage")
    assert proc.returncode == 0, (proc.stderr, body)
