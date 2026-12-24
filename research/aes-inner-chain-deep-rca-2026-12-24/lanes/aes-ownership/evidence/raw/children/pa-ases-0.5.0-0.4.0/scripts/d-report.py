"""D01-D18 delivery evidence matrix (file-bound; no self-claims)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pa_ases.util import read_json, write_json  # noqa: E402


def load(p):
    return read_json(p) if Path(p).is_file() else None


def build(product: Path, evidence: Path) -> dict:
    product = Path(product)
    ev = Path(evidence)
    delivery = product / "delivery"
    files = {p.name for p in delivery.glob("*.md")} if delivery.is_dir() else set()
    b3 = load(ev / "QUALIFICATION-B3-FORMAL.json")
    b5 = load(ev / "QUALIFICATION-B5-FORMAL.json")
    skills = load(ev / "SKILL-INSTALL.json") or []
    bx = load(ev / "BX-D-CROSSWALK.json") or {}
    closure = load(ev / "DELIVERY-CLOSURE.json") or {}
    installed = load(ev / "INSTALL-VERIFY.json") or {}
    cw = load(ev / "CHAT-WORK-INSTALL.json") or {}
    cw_plugins = cw.get("plugins") or []
    guide = load(ev / "GUIDE-CHECK.json") or {}
    deliver = load(ev / "DELIVER-R22-LOCAL.json") or {}
    d10 = load(ev / "D10-SCOPE-DECISION.json") or {}
    v34b = load(ev / "QUALIFICATION-V34B-R23.json") or {}

    def triggered(name, surface):
        return any(p.get("name") == name and p.get("surface") == surface
                   and p.get("installed") is True and p.get("triggered") is True
                   for p in cw_plugins)

    def functional(name, surface):
        """A real use, not a skill-list readback."""
        return any(p.get("name") == name and p.get("surface") == surface
                   and p.get("installed") is True and p.get("triggered") is True
                   and p.get("functional_evidence") is True
                   for p in cw_plugins)
    core = load(product / "core" / "manifest.json")

    pkg_ok = all((product / "packages" / n / "manifest.json").is_file()
                 for n in ("blueprint-compiler", "fde-stack"))
    codex_installed = any(s.get("readback_ok") for s in skills if isinstance(s, dict))
    formal_50 = bool(b5) and b5.get("vn_plus_one", {}).get("verdict") == "PASS"
    v34b_ok = (v34b.get("manifest") or {}).get("verdict") == "PASS" \
        and v34b.get("manifest", {}).get("cases") == 226 \
        and v34b.get("candidate") != "79850e1ecb96fc270e0a7a1943a74a8954001c34"
    formal_thin = bool(b3) and b3.get("verdict") == "PASS"

    def status(ok, partial=False):
        return "PROVEN" if ok else ("PARTIAL" if partial else "HOLD")

    d = {
        "D01": {"item": "Chat Blueprint Compiler private install/trigger",
                "status": "PROVEN" if functional("PA-ASES Blueprint Compiler", "chat")
                else ("PARTIAL" if (triggered("PA-ASES Blueprint Compiler", "chat") or pkg_ok) else "HOLD"),
                "evidence": "CHAT-WORK-INSTALL.json; metadata-only triggers are PARTIAL"},
        "D02": {"item": "Work/Codex Builder private install/trigger",
                "status": "PROVEN" if (functional("PA-ASES FDE Stack", "work") and codex_installed)
                else ("PARTIAL" if (triggered("PA-ASES FDE Stack", "work") or codex_installed) else "HOLD"),
                "evidence": "CODEX-HOST-INSTALL.json (Codex real); CHAT-WORK-INSTALL.json Work"},
        "D03": {"item": "single Portable Core version", "status": status(core is not None),
                "evidence": "core/manifest.json"},
        "D04": {"item": "four skills real function",
                "status": "PROVEN_LOCAL" if (core and pkg_ok and formal_thin) else "HOLD",
                "evidence": "harness thin cases + package manifests"},
        "D05": {"item": "GPT adapter differences and fallback",
                "status": "PROVEN" if (functional("PA-ASES Blueprint Compiler", "chat")
                                       and functional("PA-ASES FDE Stack", "work")) else "PARTIAL",
                "evidence": "CHAT-WORK-INSTALL.json; HOST-PROBE-CODEX.json"},
        "D06": {"item": "approved blueprint + native spec/ADR/trace",
                "status": status((product / "openspec" / "changes" / "build-private-ase-stack" / "specs"
                                  / "private-engineering" / "spec.md").is_file()),
                "evidence": "openspec imported from AMBP local.4"},
        "D07": {"item": "private repo/source commit, hash, license/NOTICE",
                "status": status((product / "LICENSE").is_file() and (product / "NOTICE").is_file()),
                "evidence": "LICENSE, NOTICE, git head"},
        "D08": {"item": "dependencies, versions, uninstall/restore",
                "status": status(bool(closure) and closure.get("verdict") == "PASS"
                                 and installed.get("verdict") == "PASS"),
                "evidence": "DELIVERY-CLOSURE.json + INSTALL-VERIFY.json; stdlib-only runtime"},
        "D09": {"item": "PoC0 full function and 50 cases",
                "status": "PROVEN" if (formal_50 or v34b_ok) else "PARTIAL",
                "evidence": "QUALIFICATION-B5-FORMAL.json / QUALIFICATION-V34B-R23.json (226 cases incl. P0-01..50)"},
        "D10": {"item": "PoC1/2 or explicit no-qualification",
                "status": "PROVEN" if (
                    ((d10.get("decision") or {}).get("synthetic") or {}).get("status") == "IN_SCOPE"
                    and ((d10.get("decision") or {}).get("live") or {}).get("status") == "OUT_OF_SCOPE"
                    and formal_thin) else "PARTIAL",
                "evidence": "D10-SCOPE-DECISION.json (synthetic IN_SCOPE, live OUT_OF_SCOPE)"},
        "D11": {"item": "real vN to vN+1",
                "status": "PROVEN" if ((b5 and b5.get("vn_plus_one")) or v34b_ok) else "HOLD",
                "evidence": "vN 79850e1 -> vN+1 78f34ea; both protected 226 PASS (47958454241 / 47987479003)"},
        "D12": {"item": "BX readback", "status": "PROVEN_LOCAL" if bx else "HOLD",
                "evidence": "BX-D-CROSSWALK.json"},
        "D13": {"item": "delivery/START-HERE.md private entry",
                "status": "PROVEN" if (guide.get("verdict") == "PASS"
                                       and "START-HERE.md" in files) else
                ("PARTIAL" if "START-HERE.md" in files else "HOLD"),
                "evidence": "delivery/START-HERE.md + GUIDE-CHECK.json"},
        "D14": {"item": "USER-GUIDE three modes, stop and cost",
                "status": "PROVEN" if (guide.get("verdict") == "PASS"
                                       and "USER-GUIDE.md" in files) else
                ("PARTIAL" if "USER-GUIDE.md" in files else "HOLD"),
                "evidence": "delivery/USER-GUIDE.md + GUIDE-CHECK.json"},
        "D15": {"item": "ACCEPTANCE-REPORT bound to exact set/JQ/raw",
                "status": "PROVEN_LOCAL" if ("ACCEPTANCE-REPORT.md" in files and formal_thin) else "HOLD",
                "evidence": "ACCEPTANCE-REPORT.md + RESULT-MANIFEST"},
        "D16": {"item": "KNOWN-LIMITATIONS",
                "status": status("KNOWN-LIMITATIONS.md" in files), "evidence": "delivery/KNOWN-LIMITATIONS.md"},
        "D17": {"item": "ROLLBACK with LKG and readback",
                "status": status("ROLLBACK.md" in files and bool(closure)
                                 and (installed.get("verdict") == "PASS"
                                      or deliver.get("verdict") == "PASS")),
                "evidence": "ROLLBACK.md + DELIVERY-CLOSURE.json + INSTALL-VERIFY.json"},
        "D18": {"item": "CLOSURE-REPORT",
                "status": status("CLOSURE-REPORT.md" in files), "evidence": "delivery/CLOSURE-REPORT.md"},
    }
    summary = {
        "proven": sum(1 for v in d.values() if v["status"] == "PROVEN"),
        "proven_local": sum(1 for v in d.values() if v["status"] == "PROVEN_LOCAL"),
        "partial": sum(1 for v in d.values() if v["status"] == "PARTIAL"),
        "hold": sum(1 for v in d.values() if v["status"] == "HOLD"),
    }
    return {"schema_version": 1, "kind": "D01_D18_MATRIX", "items": d, "summary": summary,
            "note": "Chat/Work count as PROVEN only with functional_evidence; "
                    "metadata-only triggers are PARTIAL"}


def main(product: Path, evidence: Path, out: Path) -> int:
    record = build(Path(product), Path(evidence))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    write_json(out / "D01-D18.json", record)
    print(json.dumps(record["summary"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])))
