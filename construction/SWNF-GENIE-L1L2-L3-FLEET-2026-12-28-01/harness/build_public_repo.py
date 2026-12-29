#!/usr/bin/env python3
"""Build the sanitized public SWNF-GENIE export tree and its public manifest."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import public_export_scan as SCAN  # noqa: E402

REPO_NAME = "SWNF-GENIE"
REPO_URL = "https://github.com/shw097-team/SWNF-GENIE"
_DRIVE = "C" + ":"
_PREFIX_REPLACEMENTS = [
    (_DRIVE + r"\Projects\Agent_Workspace\E12 & SUNF-VNMCE_Workspace\SWNF_Workspace", "<E12_SWNF_WORKSPACE>"),
    (_DRIVE + r"\Projects\Agent_Workspace\E12 & SUNF-VNMCE_Workspace", "<E12_WORKSPACE>"),
    (_DRIVE + r"\Projects\Agent_Workspace\AES_Workspace", "<AES_WORKSPACE>"),
    (_DRIVE + r"\Projects\Agent_Workspace", "<AGENT_WORKSPACE>"),
    (_DRIVE + r"\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1221-1159-0_26.1221.1159.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe", "<PYTHON>"),
    (_DRIVE + r"\Windows\System32\WindowsPowerShell\v1.0\powershell.exe", "<SYSTEM_POWERSHELL>"),
    (_DRIVE + r"\Program Files\Git\cmd\git.exe", "<GIT_EXE>"),
    (_DRIVE + r"\Program Files\GitHub CLI\gh.exe", "<GH_EXE>"),
    (_DRIVE + r"\Program Files", "<PROGRAM_FILES>"),
    (_DRIVE + r"\Windows\System32", "<SYSTEM32>"),
    (_DRIVE + r"\Windows", "<SYSTEM_ROOT>"),
    (_DRIVE + r"\Users\user\AppData\Local", "<LOCALAPPDATA>"),
    (_DRIVE + r"\Users\user\AppData\Roaming", "<APPDATA>"),
    (_DRIVE + r"\Users\user\AppData", "<APPDATA>"),
    (_DRIVE + r"\Users\user", "<HOME>"),
]
REDACT_KEY_NAMES = {
    "machineid", "userid", "runtimeid", "terminal_handle", "terminalhandle",
    "tabid", "tab_id", "panekey", "paneskey", "ptyid", "pty_id", "worktreeid",
    "worktree_id", "messagingsocketpath", "processid", "pid", "sessionid",
    "session_id", "claude_session_id",
}
REDACTED = "<REDACTED_LOCAL_RUNTIME_ID>"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def _variants(prefix: str) -> list[str]:
    out = {prefix, prefix.replace("\\", "/"), prefix.replace("\\", "\\\\")}
    return sorted(out, key=len, reverse=True)


class Sanitizer:
    def __init__(self) -> None:
        self.replacements = 0

    def text(self, value: str) -> str:
        out = value
        for prefix, placeholder in _PREFIX_REPLACEMENTS:
            segs = prefix.split("\\")
            pattern = r"[\\/]+".join(re.escape(s) for s in segs)
            new = re.sub(pattern, placeholder, out, flags=re.IGNORECASE)
            if new != out:
                self.replacements += 1
            out = new
        # Generic home segment, in case a different local user directory appears.
        out2 = re.sub(
            r"(?i)\b[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s\"'<>]+",
            "<HOME>",
            out,
        )
        if out2 != out:
            self.replacements += 1
        out = out2
        for name, placeholder in (("Local", "<LOCALAPPDATA>"), ("Roaming", "<APPDATA>")):
            out2 = re.sub(
                r"(?i)(?<![A-Za-z0-9])AppData[\\/]+" + name,
                placeholder,
                out,
            )
            if out2 != out:
                self.replacements += 1
            out = out2
        out2 = re.sub(r"(?i)\b[A-Za-z]:[\\/]+Program Files", "<PROGRAM_FILES>", out)
        if out2 != out:
            self.replacements += 1
        return out2

    def obj(self, value: Any, *, key: str | None = None) -> Any:
        if isinstance(value, dict):
            out: dict[str, Any] = {}
            for k, v in value.items():
                sk = self.text(str(k))
                sv = self.obj(v, key=str(k))
                out[sk] = sv
            return out
        if isinstance(value, list):
            return [self.obj(v, key=key) for v in value]
        if isinstance(value, str):
            s = self.text(value)
            if key and key.lower() in REDACT_KEY_NAMES and s:
                self.replacements += 1
                return REDACTED
            return s
        return value


def exclusion_reason(target_rel: str, name: str) -> str | None:
    parts = target_rel.split("/")
    for seg in parts:
        if seg in {"__pycache__", ".pytest_cache", "node_modules", "runtime", "tmp", "_mocktest", "sessions", ".git"}:
            return f"excluded_segment:{seg}"
        if seg.startswith("claude-config"):
            return "excluded_local_agent_config"
    if "/seal/git-stage/" in f"/{target_rel}" or "/seal/readback-clone/" in f"/{target_rel}":
        return "excluded_local_git_stage"
    if "/evidence/T07/" in f"/{target_rel}" and "/run/subject/" in f"/{target_rel}":
        return "excluded_duplicate_review_subject"
    if name == "orca-session.json" or (name.startswith("orca-terminal-") and name.endswith(".json")):
        return "excluded_orca_local_runtime_state"
    if name.lower().endswith(".log"):
        return "excluded_log"
    for suf in (".pyc", ".pyo", ".db", ".db-wal", ".db-shm", ".sqlite", ".sqlite-wal", ".sqlite-shm",
                ".exe", ".node", ".dll", ".so", ".dylib", ".zip", ".gz", ".tgz", ".zst", ".key", ".pem",
                ".png", ".jpg", ".jpeg", ".ico", ".tar"):
        if name.lower().endswith(suf):
            return f"excluded_suffix:{suf}"
    return None


def iter_source_files() -> tuple[list[tuple[str, str, Path]], dict[str, int]]:
    items: list[tuple[str, str, Path]] = []
    excluded_counts: dict[str, int] = {}
    roots = [
        (C.CONSTRUCTION, f"construction/{C.COMMISSION_ID}"),
        (C.L1L2_DIR, "fleet/l1l2-lite"),
        (C.SEAT3_DIR, "fleet/seat3-opencode"),
    ]
    for root, prefix in roots:
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            dpath = Path(dirpath)
            kept: list[str] = []
            for d in sorted(dirnames):
                dp = dpath / d
                rel = dp.relative_to(root).as_posix()
                target_rel = f"{prefix}/{rel}"
                if dp.is_symlink():
                    excluded_counts["excluded_symlink"] = excluded_counts.get("excluded_symlink", 0) + 1
                    continue
                reason = exclusion_reason(target_rel, d)
                if reason:
                    excluded_counts[reason] = excluded_counts.get(reason, 0) + 1
                    continue
                kept.append(d)
            dirnames[:] = kept
            for fn in sorted(filenames):
                p = dpath / fn
                rel = p.relative_to(root).as_posix()
                target_rel = f"{prefix}/{rel}"
                if p.is_symlink():
                    excluded_counts["excluded_symlink"] = excluded_counts.get("excluded_symlink", 0) + 1
                    continue
                if not p.is_file():
                    continue
                reason = exclusion_reason(target_rel, fn)
                if reason:
                    excluded_counts[reason] = excluded_counts.get(reason, 0) + 1
                    continue
                raw = p.read_bytes()
                if b"\x00" in raw[:4096]:
                    excluded_counts["excluded_binary_nul"] = excluded_counts.get("excluded_binary_nul", 0) + 1
                    continue
                items.append((target_rel, sha256_bytes(raw), p))
    items.sort(key=lambda x: x[0])
    return items, excluded_counts


def sanitize_file(src: Path, dst: Path, target_rel: str) -> tuple[int, bytes]:
    raw = src.read_bytes()
    san = Sanitizer()
    suffix = src.suffix.lower()
    if suffix == ".json":
        try:
            obj = json.loads(raw.decode("utf-8-sig"))
        except Exception as exc:
            raise RuntimeError(f"invalid JSON in source: {target_rel}: {exc}") from exc
        clean = san.obj(obj)
        out = (json.dumps(clean, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    elif suffix == ".jsonl":
        lines: list[str] = []
        for i, line in enumerate(raw.decode("utf-8-sig").splitlines()):
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
                lines.append(json.dumps(san.obj(obj), ensure_ascii=False, separators=(",", ":")))
            except Exception:
                lines.append(san.text(line))
        out = ("\n".join(lines) + ("\n" if lines else "")).encode("utf-8")
    else:
        text = raw.decode("utf-8", errors="replace")
        out = san.text(text).encode("utf-8")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(out)
    return san.replacements, out


README_TEXT = """# SWNF-GENIE

> Public, sanitized reference export of the Owner-authorized
> `SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01` construction ticket.
>
> **Claim ceiling: `TEST_ENV_ONLY`** · `host_authenticity_verified=false` ·
> `owner_acceptance=ACCEPTED_BY_OWNER_2026-12-29` · Owner accepted closure on
> 2026-12-29 (TEST_ENV_ONLY; not formal qualification or production/public release).

## What this is

This repository is a reference package for the **thin** SWNF GENIE L1/L2 layer and
the L3 fleet basics: L3 fleet formation first (Seat 2 checker plus Seat 3 OpenCode
standby), then a **thin** L2 dispatcher/label layer, then a **thin** L1 single-entry
rule and a deletable coordination-ledger projection. It is **not** a runtime, daemon,
auto-room engine, memory truth, second ledger, or a complete GENIE fleet.

The main evidence is under `construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/`:
`GOAL.md`, `PLAN.md`, `TASKS.tsv`, `TASK-LIST.md`, `HANDOFF.md`, `CLOSEOUT.md`,
`evidence/T00`–`T11`, `seal/`, and residual records. Fleet artifacts are under
`fleet/l1l2-lite/` and `fleet/seat3-opencode/`.

## How to run (portable tests)

Use Python 3.12+ (standard library only) from the repository root:

```powershell
python -B -m unittest -v fleet/l1l2-lite/tests/test_l1l2.py
python -B -m unittest -v construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_checker_common.py
python -B -m unittest -v construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_residual_append_package.py
python -B -m unittest -v construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_t00_readback_consistency.py
python -B -m unittest -v construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_public_export_scanner.py
python -B -m unittest -v construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_seal_manifest_binding.py
python -B -m unittest -v construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_review_subject_zero_byte.py
```

`vendor/.../node_modules` is intentionally absent from this public export. Vendor
toolchains are pinned by `package.json` / `package-lock.json` and the recorded
lockfile hashes; the public clone does not run the OpenCode/Seat 3 effective-config
validator or OMP headless trial because those require separately installed vendor
binaries. For OMP/Seat 3, follow the pinned versions in the corresponding README
and receipts; **trial pass does not mean enabled**.

## Honest status / unenabled or unverified

- `formal_l2_use_enabled=false`: OMP was an isolated wiring trial only; it is not an
  enabled L2 scheduler.
- Seat 3 is **standby only** (`STANDBY_NO_DISPATCH`); its T6 takeover was a
  controlled fault-injection trial, not organic failover.
- The L1/L2 **bodies** (shared memory, auto rooming, presentation UI, authoritative
  ledger) are not built here. L2 only dispatches; completion remains with the AES
  ledger plus Seat 2.
- Checker judgments are `SAME_MODEL_BOUNDED` (fresh context and/or different
  harness, not a different model family).
- P1 was still `HOLD_PARTIAL_CONVERGENCE_DELIVERY` with unresolved external review
  and Gate A conditions at the last evidenced recheck. Global residual append is
  gated; this public export does not claim P1 or AES-body convergence.
- Owner accepted this ticket's TEST_ENV_ONLY closure on 2026-12-29
  (`control/OWNER-ACCEPTANCE-2026-12-29.json`); this repository and its
  constructors do not self-sign any formal qualification, production/public
  release, or additional acceptance.

## Sanitization and evidence integrity

This is a **sanitized derived export**, not a byte-identical copy of private local
evidence. Local absolute paths, user/profile/runtime identifiers, credentials,
`node_modules`, DB files, session state, and `seal/` worktrees are excluded.
See `EXPORT-NOTE.md`, `EXCLUDED-MANIFEST.json`, `PUBLIC-MANIFEST.json`,
`PUBLIC-MANIFEST.sha256`, and `PUBLIC-SECRET-SCAN.json`.

Historical SHA-256 values recorded inside receipts/seal files refer to the raw
private artifacts. For the files in this repository, use `PUBLIC-MANIFEST.json`
(`public_sha256`) as the authoritative public byte bindings. No credential or
API key is present; `{env:OPENCODE_API_KEY}` is an environment placeholder.

Repository: `https://github.com/shw097-team/SWNF-GENIE`
"""


EXPORT_NOTE_TEXT = """# Export note — sanitized public derivative

- Source snapshot: `SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01` (private workspace).
- Claim ceiling: `TEST_ENV_ONLY`; `host_authenticity_verified=false`; not PASS/CLOSED.
- Transformation: text/JSON/JSONL path placeholders such as `<HOME>`,
  `<AES_WORKSPACE>`, `<E12_WORKSPACE>`, `<PYTHON>`, `<SYSTEM_POWERSHELL>` and
  `<PROGRAM_FILES>`; key-based redaction of local runtime/session identifiers to
  `<REDACTED_LOCAL_RUNTIME_ID>`.
- Historical receipt/seal digests in copied evidence refer to the raw private
  source bytes. `PUBLIC-MANIFEST.json` records both `raw_sha256` (provenance) and
  `public_sha256` (this export) for derived files.
- Excluded: `node_modules`, runtime caches, databases, local agent profiles
  (`claude-config*`, `sessions`, `.key`/`.pem`), `_mocktest`, seal git worktrees,
  seal archives/logs, and duplicate review subject snapshots.
- Vendor pins retained as `package.json` / `package-lock.json`; binaries are not
  redistributed in this repository.
- No secrets, tokens, API keys, or credential file content are included. A full
  public secret/local-path scan is written to `PUBLIC-SECRET-SCAN.json`.
"""


def build_public_repo(
    stage: Path,
    *,
    token_file: str | None = None,
    actual_github_token: str | None = None,
) -> dict[str, Any]:
    stage = stage.resolve()
    # Safety: only remove a prior staging directory inside this ticket's own tmp/.
    required_parent = (C.CONSTRUCTION / "tmp").resolve()
    if not str(stage).lower().startswith(str(required_parent).lower() + os.sep):
        raise SystemExit(f"unsafe public staging path: {stage}")
    if stage.exists():
        shutil.rmtree(stage, onexc=lambda f, p, _e: (os.chmod(p, 0o700), f(p)))
    stage.mkdir(parents=True, exist_ok=True)

    items, excluded_counts = iter_source_files()
    manifest_entries: list[dict[str, Any]] = []
    total_replacements = 0
    for target_rel, raw_sha, src in items:
        dst = stage / target_rel
        replacements, out = sanitize_file(src, dst, target_rel)
        total_replacements += replacements
        manifest_entries.append({
            "path": target_rel,
            "bytes": len(out),
            "public_sha256": sha256_bytes(out),
            "raw_sha256": raw_sha,
            "derived": raw_sha != sha256_bytes(out),
            "replacements": replacements,
            "source": "sanitized_export",
        })

    generated = {
        "README.md": README_TEXT,
        "EXPORT-NOTE.md": EXPORT_NOTE_TEXT,
        ".gitattributes": "* -text\n",
        ".gitignore": "__pycache__/\n*.pyc\n.pytest_cache/\ntmp/\n*.db*\n*.key\n*.pem\n",
        "EXCLUDED-MANIFEST.json": json.dumps({
            "schema": "SWNF_PUBLIC_EXCLUDED_MANIFEST_V1",
            "created_at_utc": utc_now(),
            "excluded_counts_by_reason": dict(sorted(excluded_counts.items())),
            "rules": [
                "exclude node_modules, __pycache__, .pytest_cache, runtime, tmp, _mocktest, sessions",
                "exclude claude-config* and local runtime profile/session state",
                "exclude seal/git-stage, seal/readback-clone, seal archives and logs",
                "exclude duplicate evidence/T07/**/run/subject snapshots",
                "exclude binary, DB/WAL, key/PEM, archive, and image files",
            ],
            "secret_values_logged": False,
            "claim_ceiling": "TEST_ENV_ONLY",
            "host_authenticity_verified": False,
        }, ensure_ascii=False, indent=2) + "\n",
    }
    for rel, text in generated.items():
        out = text.encode("utf-8")
        dst = stage / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(out)
        manifest_entries.append({
            "path": rel,
            "bytes": len(out),
            "public_sha256": sha256_bytes(out),
            "raw_sha256": None,
            "derived": True,
            "replacements": 0,
            "source": "generated",
        })
    manifest_entries.sort(key=lambda e: e["path"])

    scan = SCAN.scan_tree(
        stage,
        actual_github_token=actual_github_token,
        actual_opencode_key=os.environ.get("OPENCODE_API_KEY"),
    )
    (stage / "PUBLIC-SECRET-SCAN.json").write_text(
        json.dumps(scan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    if not scan["ok"]:
        return {
            "ok": False,
            "stage": str(stage),
            "secret_scan": scan,
            "message": "SECRET_SCAN_FAILED; do not push this staging tree.",
        }
    scan_bytes = (stage / "PUBLIC-SECRET-SCAN.json").read_bytes()
    manifest_entries.append({
        "path": "PUBLIC-SECRET-SCAN.json",
        "bytes": len(scan_bytes),
        "public_sha256": sha256_bytes(scan_bytes),
        "raw_sha256": None,
        "derived": True,
        "replacements": 0,
        "source": "generated_after_scan_of_content",
    })
    manifest_entries.sort(key=lambda e: e["path"])
    manifest = {
        "schema": "SWNF_PUBLIC_REPO_MANIFEST_V1",
        "repo": f"shw097-team/{REPO_NAME}",
        "repo_url": REPO_URL,
        "created_at_utc": utc_now(),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "note": "Public manifest covers sanitized export files; historical receipt/seal raw hashes are provenance only.",
        "file_count": len(manifest_entries),
        "total_public_bytes": sum(e["bytes"] for e in manifest_entries),
        "sanitization_replacements": total_replacements,
        "excluded_counts_by_reason": dict(sorted(excluded_counts.items())),
        "files": manifest_entries,
    }
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    (stage / "PUBLIC-MANIFEST.json").write_bytes(manifest_bytes)
    pin = sha256_bytes(manifest_bytes) + "\n"
    (stage / "PUBLIC-MANIFEST.sha256").write_text(pin, encoding="ascii")
    return {
        "ok": True,
        "stage": str(stage),
        "manifest_sha256": sha256_bytes(manifest_bytes),
        "file_count": len(manifest_entries),
        "sanitization_replacements": total_replacements,
        "secret_scan": {
            "ok": scan["ok"],
            "files_scanned": scan["files_scanned"],
            "hits": len(scan["hits"]),
            "exclusion_hits": len(scan["exclusion_hits"]),
        },
        "excluded_counts_by_reason": dict(sorted(excluded_counts.items())),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default=None)
    ap.add_argument("--token-file", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    stage = Path(args.stage).resolve() if args.stage else (C.CONSTRUCTION / "tmp" / "public-repo")
    gh_token = None
    if args.token_file:
        lines = [ln.strip() for ln in Path(args.token_file).read_text(encoding="utf-8-sig").splitlines() if ln.strip()]
        gh_token = lines[0] if len(lines) == 1 else None
    result = build_public_repo(stage, token_file=args.token_file, actual_github_token=gh_token)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
