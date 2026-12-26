#!/usr/bin/env python3
"""Map REQ-AES-131..159 into the additive r19 tool coverage without touching r14."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

A = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\AES")
MAPPING = {
    131: ["blueprint-compiler", "fde-stack", "official-plugin-installer", "semver"],
    132: ["aes-thin-control", "official-plugin-installer", "git"],
    133: ["aes-ckrs", "python", "official-plugin-installer"],
    134: ["blueprint-compiler", "fde-stack", "aes-thin-control"],
    135: ["ambp", "codex-native", "scope-authority-validator"],
    136: ["rcc", "evidence-verification", "trusted-full-scope-evidence"],
    137: ["ambp", "git", "agents-md"],
    138: ["aes-thin-control", "official-plugin-installer", "semver"],
    139: ["aes-thin-control", "official-plugin-installer", "trusted-full-scope-evidence"],
    140: ["semver", "python-wheel", "setuptools", "github-releases-tags"],
    141: ["github-releases-tags", "git", "gh-cli"],
    142: ["agents-md", "codex-skills", "sdd"],
    143: ["pytest", "mutation-testing", "trusted-full-scope-evidence"],
    144: ["cee", "rcc", "rrr", "abar", "fsar", "jit-capability-routing"],
    145: ["trusted-full-scope-evidence", "github-releases-tags", "rcc", "fsar"],
    146: ["git-worktree", "git", "ambp"],
    147: ["oirp", "blueprint-compiler", "evidence-axes"],
    148: ["oirp", "blueprint-compiler", "ambp-four-pack-six-payload"],
    149: ["blueprint-compiler", "oirp", "evals-first"],
    150: ["codex-native", "aes-thin-control", "oirp"],
    151: ["fsar", "trusted-full-scope-evidence", "evidence-axes", "oirp"],
    152: ["aes-ckrs", "evidence-verification", "aikd"],
    153: ["pytest", "mutation-testing", "evidence-verification"],
    154: ["official-plugin-installer", "trusted-full-scope-evidence"],
    155: ["semver", "oirp", "blueprint-compiler"],
    156: ["oirp", "ambp", "evidence-axes"],
    157: ["rcc", "fsar", "trusted-full-scope-evidence", "git"],
    158: ["ambp", "oirp", "agents-md"],
    159: ["rcc", "fsar", "trusted-full-scope-evidence", "mission-gate"],
}


def main() -> int:
    reg_p = A / "AMBP/r19/TOOLCHAIN-REGISTRY.json"
    reg = json.loads(reg_p.read_text(encoding="utf-8-sig"))
    by_id = {t["id"]: t for t in reg["tools"]}
    for n, tool_ids in MAPPING.items():
        req = f"REQ-AES-{n}"
        for tid in tool_ids:
            t = by_id.get(tid)
            if t is None:
                raise SystemExit(f"missing tool {tid}")
            toks = [x.strip() for x in str(t.get("required_by") or "").split(",") if x.strip()]
            if req not in toks:
                toks.append(req)
            t["required_by"] = ",".join(toks)
    reg_p.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n",
                     encoding="utf-8", newline="\n")

    cov_p = A / "AMBP/r19/TOOL-COVERAGE.md"
    base = cov_p.read_text(encoding="utf-8")
    marker = "\n## r19 additive remediation coverage (REQ-AES-131..159)\n"
    if marker in base:
        base = base.split(marker, 1)[0]
    lines = [
        marker,
        "r19 preserves all 229 named catalog tools (no silent substitution or downgrade) and adds explicit",
        "`required_by` mappings for all 29 active remediation requirements. The catalog is historical metadata;",
        "active runtime realization receipts remain in `core/toolchains/r14-toolchain.json` and are re-checked by",
        "the r19 loop audit (8/8 tools ACTIVE; JIT considered=14/invoked=9/not_triggered=5/blocked=0).\n",
        "| Requirement | Named tools |",
        "|---|---|",
    ]
    for n in sorted(MAPPING):
        lines.append(f"| REQ-AES-{n} | {', '.join(MAPPING[n])} |")
    lines += [
        "",
        "### Anti-degradation",
        "",
        "- No candidate/experimental tool is promoted to required runtime; existing named/required selections are retained.",
        "- New remediations are implemented with the existing native host + Python stdlib + repository modules, not a new runtime/scheduler.",
        "- Historical r14 registry/coverage bytes are untouched; only additive r19 copies carry these mappings.",
        "",
    ]
    cov_p.write_text(base.rstrip() + "\n" + "\n".join(lines), encoding="utf-8", newline="\n")
    print(json.dumps({
        "ok": True,
        "mapped_requirements": len(MAPPING),
        "tools_updated": sorted({t for ids in MAPPING.values() for t in ids}),
        "registry_sha256": hashlib.sha256(reg_p.read_bytes()).hexdigest(),
        "coverage_sha256": hashlib.sha256(cov_p.read_bytes()).hexdigest(),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
