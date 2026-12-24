#!/usr/bin/env python3
"""Build session-corpus.json and sessions.jsonl from pass1/pass2 scan output.

The scan passes are non-deliverable scratch. After this script succeeds they
can be removed; outputs contain only redacted excerpts and safe metadata.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

LANE = Path(__file__).resolve().parents[1]
PASS1 = LANE / "_pass1.json"
PASS2 = LANE / "_pass2_evidence.json"
CORPUS_OUT = LANE / "session-corpus.json"
JSONL_OUT = LANE / "sessions.jsonl"

INCLUDED_ROOTS = {
    "01a28c81-e809-7531-a9d3-bd2b83eebafb",
    "01a28f3c-b296-7fc0-81c7-b1490fbc36ab",
    "01a29639-b74f-7f61-9e0a-f711056090cc",
    "01a2976a-c390-7e72-a339-7ba82b9a1a15",
    "01a298aa-a80b-7122-84a7-a2fddecfd1ce",
    "01a29b21-28d8-7030-a305-b80b25378887",
    "01a2a1a2-fad0-70e1-8007-55049b5f0ceb",
    "01a2a2e1-62d1-7c02-ae47-708916e2a236",
    "01a2a32c-7ec7-7b12-bf4e-cabef32b5485",
    "01a2a379-81fe-78e3-a254-c21002732e9f",
}
ROOT_LABELS = {
    "01a28c81": "AES_0.2：AES v0.1/v0.2 AMBP r2 編制與升格",
    "01a28f3c": "AES v0.3–v0.5：全域整合研究、AMBP r5/r6、內鏈候選升級",
    "01a29639": "AES 0.6.0：AMBP r7 與三藍圖全域施工",
    "01a2976a": "AES 0.7.0：R2-P8 全棧修補、內鏈 0.6.0/0.4.0/0.2.0",
    "01a298aa": "AES 0.8.0/0.9.0：AMBP r9/r10、全棧閉環",
    "01a29b21": "AES 0.10.0/0.11.0：AMBP r11/r12、FSAR 與發布",
    "01a2a1a2": "AES v1.0.0 微重構 R0 研究（研究包，非 runtime 升級）",
    "01a2a2e1": "AES v1.0.0 AMBP r13 整合升級（AMBP 包）",
    "01a2a32c": "AES v1.0.0 AMBP r14 定案（AMBP 包）",
    "01a2a379": "AES v1.0.0/r14 施工、發布嘗試、內鏈版本／ownership RCA",
}
PA_ASES_ONLY_CHILDREN = "01a28c88"

SECRET_PATTERNS = [
    (re.compile(r"(?i)\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]{20,}\b"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"(?i)\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"(?i)\b(?:sk|pk)-[A-Za-z0-9_-]{16,}\b"), "[REDACTED_KEY]"),
    (re.compile(r"(?i)(?:token|password|passwd|secret|authorization)\s*[:=]\s*[^\s,;\"']+"), "[REDACTED_CREDENTIAL]"),
    (re.compile(r"(?i)Bearer\s+[A-Za-z0-9._~+/=-]{12,}"), "Bearer [REDACTED]"),
    (re.compile(r"(?i)x-access-[A-Za-z0-9_-]{8,}"), "x-access-[REDACTED]"),
]


def redact(s: str) -> str:
    out = s or ""
    for rx, repl in SECRET_PATTERNS:
        out = rx.sub(repl, out)
    return out


def clip(s: str, n: int) -> str:
    s = re.sub(r"\s+", " ", redact(str(s or ""))).strip()
    return s[:n] + ("…" if len(s) > n else "")


def posix_path(path: str) -> str:
    return str(path).replace("\\", "/")


def locator(file: str, ordinal) -> str:
    return f"{posix_path(file)}#ordinal={ordinal}"


def detect_repos(text: str) -> list[str]:
    t = (text or "").replace("\\", "/")
    repos = []
    if re.search(r"(?i)AES_Workspace/AES-PA-ASES", t):
        repos.append("AES-PA-ASES")
    if re.search(r"(?i)AES_Workspace/AES-CKRS", t):
        repos.append("AES-CKRS")
    if re.search(r"(?i)AES_Workspace/AES(?:/|\b|$)", t) and "AES-PA-ASES" not in t and "AES-CKRS" not in t:
        repos.append("AES")
    if re.search(r"(?i)CKRS_Workspace", t):
        repos.append("CKRS_Workspace(upstream)")
    if re.search(r"(?i)PA-ASES_Workspace", t):
        repos.append("PA-ASES_Workspace(upstream)")
    if re.search(r"(?i)PA-ASES_ES_Workspace", t):
        repos.append("PA-ASES_ES_Workspace")
    if not repos:
        # Fall back to bare relative path mentions in commands.
        if re.search(r"(?i)(?:^|[\s'\"])AES-PA-ASES(?:[\\/]|$)", t):
            repos.append("AES-PA-ASES")
        if re.search(r"(?i)(?:^|[\s'\"])AES-CKRS(?:[\\/]|$)", t):
            repos.append("AES-CKRS")
        if re.search(r"(?i)(?:^|[\s'\"])(?:\.\\|\./|\.\.\\)?AES(?:[\\/]|$)", t):
            repos.append("AES")
    return list(dict.fromkeys(repos))


def package_mentions(sid: str, session: dict, evidence: dict) -> list[str]:
    parts = [m.get("text", "") for m in evidence.get("messages", [])]
    for t in evidence.get("tool_evidence", []):
        parts.append(t.get("command", ""))
        out = t.get("output") or {}
        parts.extend(out.get("matched_lines", []))
    text = "\n".join(parts)
    found = set()

    def add(prefix: str, version: str):
        version = version.strip("`'\" .")
        if re.fullmatch(r"\d+\.\d+\.\d+", version):
            parts = [int(x) for x in version.split(".")]
            if version == "9.9.9" or parts[2] > 99:
                return
            found.add(f"{prefix}@{version}")

    for m in re.finditer(r"(?i)\b(?:AES-)?CKRS\b[^\n]{0,35}?\b(v?\d+\.\d+\.\d+)\b", text):
        add("CKRS", m.group(1))
    for m in re.finditer(r"(?i)ckrs-local[\\/]+ckrs[\\/]+(\d+\.\d+\.\d+)", text):
        add("CKRS", m.group(1))
    for m in re.finditer(
        r"(?i)(?:Blueprint[ _-]?Compiler|blueprint-compiler|pa-ases-blueprint-compiler)\b[^\n]{0,35}?\b(v?\d+\.\d+\.\d+)\b",
        text,
    ):
        add("Blueprint-Compiler", m.group(1))
    for m in re.finditer(
        r"(?i)(?:FDE[ _-]?Stack|pa-ases-fde-stack)\b[^\n]{0,35}?\b(v?\d+\.\d+\.\d+)\b",
        text,
    ):
        add("FDE-Stack", m.group(1))
    for m in re.finditer(
        r"(?i)\bAES\b(?: 全棧| full[ -]?stack| product| plugin)?[^\n]{0,28}?\b(v\d+\.\d+\.\d+)\b",
        text,
    ):
        add("AES", m.group(1))
    for m in re.finditer(r"(?i)aes-local[\\/]+aes[\\/]+(\d+\.\d+\.\d+)", text):
        add("AES", m.group(1))
    for m in re.finditer(r"(20\d{2}\.\d{2}\.\d{2}-r\d+)", text):
        found.add(f"AMBP@{m.group(1)}")
    for m in re.finditer(r"(?i)AMBP\s*(?:revision|版本)?\s*[`'\" ]*([0-9]+(?:\.[0-9]+){1,3}(?:-r\d+)?)", text):
        v = m.group(1)
        if "-r" in v or len(v.split(".")) >= 3:
            found.add(f"AMBP@{v}")
    # Drop accidental date-like values masquerading as versions.
    cleaned = sorted(x for x in found if not x.startswith(("AES@20", "CKRS@20", "AMBP@0")))
    return cleaned[:45]


def amdb_actions(sid: str, s: dict, evidence: dict) -> list[str]:
    parts = [m.get("text", "") for m in evidence.get("messages", [])]
    for t in evidence.get("tool_evidence", []):
        parts.append(t.get("command", ""))
        out = t.get("output") or {}
        parts.extend(out.get("matched_lines", []))
    for pt in evidence.get("patch_targets", []):
        parts.append(pt.get("target", ""))
    low = "\n".join(parts).lower()
    acts = set()
    if "ambp" in low or "blueprint" in low or "r14" in low:
        acts.add("compile_ambp")
    if re.search(r"修補|修訂|revise|升級|upgrade|改造|微重構|microrefactor|r\d{1,2}\b|patch", low):
        acts.add("revise_ambp")
    if re.search(r"review|審查|稽核|audit|fsar|abar|red.?team|反證|counterevidence|fresh.context", low):
        acts.add("review_ambp")
    if re.search(r"定案|升格|promot|owner.{0,8}授權|authorized_for_construction|main_primary|r14", low):
        acts.add("finalize_ambp")
    if re.search(r"施工|implement|runtime|src/aes|pytest|git\s+commit|git\s+push|construct", low):
        acts.add("construct_runtime")
    if re.search(r"rca|root.?cause|根因|ownership|所有權", low):
        acts.add("rca")
    if re.search(r"ckrs|compiler|fde", low) and re.search(r"升級|upgrade|版本|version|plugin[.-]?dist|plugin\.json|內鏈", low):
        acts.add("inner_chain_scope")
    child_touched = any(
        re.search(r"(?i)AES-CKRS|AES-PA-ASES", pt.get("target", "")) for pt in evidence.get("patch_targets", [])
    )
    for t in evidence.get("tool_evidence", []):
        c = t.get("command", "")
        if re.search(r"(?i)AES-CKRS|AES-PA-ASES", c) and re.search(r"(?i)git\s+(?:add|commit|push|tag)|build-plugins|write_text|write_bytes", c):
            child_touched = True
    if child_touched:
        acts.add("inner_chain_touch")
    if "research" in low and not ({"construct_runtime", "inner_chain_touch"} & acts):
        acts.add("research_input")
    if not acts:
        acts.add("research_input")
    # Stable, compact order.
    order = [
        "compile_ambp", "revise_ambp", "review_ambp", "finalize_ambp",
        "construct_runtime", "inner_chain_scope", "inner_chain_touch", "rca", "research_input",
    ]
    return [x for x in order if x in acts]


def build_roles(s: dict, evidence: dict) -> list[str]:
    roles = []
    mc = s.get("msg_count") or {}
    if mc.get("user", 0) or any(m.get("role") == "user" for m in evidence.get("messages", [])):
        roles.append("user")
    if mc.get("assistant", 0) or any(m.get("role") == "assistant" for m in evidence.get("messages", [])):
        roles.append("assistant")
    if s.get("tool_calls", 0):
        roles.append("tool")
    return roles or ["user", "assistant"]


def inferred_repo_actions(sid: str, s: dict, evidence: dict) -> list[str]:
    actions = []
    seen = set()

    def add(x: str):
        if x and x not in seen:
            seen.add(x)
            actions.append(x)

    # Curated locator summaries for the most probative root-session events.
    manual = {
        "01a28f3c-b296-7fc0-81c7-b1490fbc36ab": [
            "AES-CKRS:candidate_commit_667b672@o7250",
            "AES-PA-ASES:candidate_commit_10135b6@o9429",
            "AES:series_refs_pushed@o8758",
            "AES:main_and_v0.5.0_tag_pushed@o9376",
        ],
        "01a29639-b74f-7f61-9e0a-f711056090cc": [
            "AES:git_commit_r7@o1720",
            "AES-CKRS:commit_3203256_tag_v0.5.1@o3951",
            "AES-PA-ASES:commit_5b8d819_tags_0.3.5_0.1.1@o3951",
            "AES-CKRS/AES-PA-ASES:git_push@o3974",
            "github_releases:4_releases@o3984",
            "plugin_cli:official_add_remove@o4074/4195",
        ],
        "01a2976a-c390-7e72-a339-7ba82b9a1a15": [
            "AES:commit_164fe21@o4377",
            "AES-CKRS:commit_1323841@o4377",
            "AES-PA-ASES:commit_cca5fbe@o4377",
            "git_push:all_three_repos@o4399",
            "github_releases:AES_CKRS_PA@o4414",
            "plugin_cli:official_remove_add_list@o4622/4630/4659",
        ],
        "01a298aa-a80b-7122-84a7-a2fddecfd1ce": [
            "AES:commits_tags_v0.8.0_v0.9.0_and_push@o867/912/1673/1680/1845/2052",
            "plugin_cli:official_aes_0.9.0_add@o1985",
        ],
        "01a29b21-28d8-7030-a305-b80b25378887": [
            "AES:commits_tags_v0.10.0_v0.11.0@o2308/2767/13913",
            "AES:release_v0.11.0_readback@o13951/13974/14038",
            "AES-PA-ASES:uncommitted_compiler_py_patch@o6790",
        ],
        "01a2a1a2-fad0-70e1-8007-55049b5f0ceb": [
            "AES:research_branch_pushes@o803/1269/1678",
            "AES-PA-ASES:observed_dirty_compiler_py@o1335",
        ],
        "01a2a32c-7ec7-7b12-bf4e-cabef32b5485": [
            "AES:research_branch_r14_push_dc8cc4d_b22b65f@message1756",
        ],
        "01a2a379-81fe-78e3-a254-c21002732e9f": [
            "AES-CKRS/AES-PA-ASES:draft_version_bump_0.7.0_0.5.0_0.4.0@o327",
            "AES-CKRS:allow_0.7.0_handoff@o1105",
            "AES:commit_f0258ad_and_push_branch@o4071/4109",
            "AES-CKRS/AES-PA-ASES:1.0.0_string_trial_then_revert@o4487/4558",
            "AES-CKRS:post_RCA_knowledge_v1_copy_in_progress@o5683",
            "AES-PA-ASES:post_RCA_build_plugins_0.5.0_0.4.0@o5854/5861",
            "AES:post_RCA_facade_adapter_in_progress@o5718",
            "no_commit_push_tag_release_of_v1_child_upgrade_observed_by_cutoff",
        ],
    }.get(sid, [])
    for x in manual:
        add(x)

    # Patch edits are direct evidence in the selected session.
    for pt in evidence.get("patch_targets", []):
        repos = detect_repos(pt.get("target", ""))
        for repo in repos[:1]:
            if repo in ("AES", "AES-CKRS", "AES-PA-ASES"):
                add(f"edit:{repo}@o{pt.get('ordinal')}")
    for t in evidence.get("tool_evidence", []):
        cmd = t.get("command", "")
        out = t.get("output") or {}
        combined = f"{t.get('workdir') or ''} {cmd}"
        repos = detect_repos(combined)
        repo = repos[0] if repos else "workspace"
        o = t.get("ordinal")
        matched = " | ".join(out.get("matched_lines", []))
        if re.search(r"(?i)git\s+(?:add|commit)\b", cmd):
            add(f"git_commit:{repo}@o{o}")
        if re.search(r"(?i)git\s+push\b|push_all\.py|push_r\d*\.py|\bpush\s+(?:main|v\d)", cmd) and (
            "To https://" in matched or re.search(r"(?i)push_exit=0|exit=0|->\s", matched)
        ):
            add(f"git_push:{repo}@o{o}")
        if re.search(r"(?i)git\s+tag\b", cmd):
            add(f"git_tag:{repo}@o{o}")
        if re.search(r"(?i)publish_releases|gh\s+release|releases\[|ensure_release", cmd):
            add(f"github_release:{repo}@o{o}")
        if re.search(r"(?i)pytest|verify-manifest|manifest-verify|full.scope|e2e_mission|doctor\b", cmd):
            if re.search(r"(?i)(passed|failed|FULL_SCOPE_ACCEPTED|ACCEPT|errors.*\[\])", matched):
                add(f"test_or_check:{repo}@o{o}")
        if re.search(r"(?i)build-plugins\.py|Compress-Archive|ZipFile\([^\n]*['\"]w|build_release|plugin-dist", cmd):
            if re.search(r"(?i)build|zip|package|Create|plugin\.json", cmd):
                add(f"package:{repo}@o{o}")
        if re.search(r"(?i)codex\s+plugin|plugin\s+(?:add|remove|install)|& codex @args|codex plugin list", cmd):
            add(f"plugin_cli:{repo}@o{o}")
    if not actions:
        if re.search(r"唯讀|read-only|review|audit|審查", " ".join(m.get("text", "") for m in evidence.get("messages", [])[:2])[:3000], re.I):
            add("read_only_review_or_research")
        else:
            add("research_or_analysis_only")
    return actions[:24]


def select_key_turns(sid: str, s: dict, evidence: dict, manual_raw_turns: dict) -> list[dict]:
    turns = []
    seen = set()

    def add_turn(timestamp, role, file, ordinal, excerpt):
        key = (file, ordinal, role)
        if key in seen:
            return
        if ordinal is None or not file:
            return
        seen.add(key)
        turns.append({
            "ordinal": ordinal,
            "timestamp": timestamp,
            "role": role,
            "locator": locator(file, ordinal),
            "excerpt": clip(excerpt, 460),
        })

    messages = evidence.get("messages", [])
    def substantive_user(m):
        t = m.get("text", "").strip()
        if not t:
            return False
        if t.startswith(("<environment_context>", "<subagent_notification>", "<codex_internal_context>", "<turn_aborted>")):
            return False
        return True

    user_msgs = [m for m in messages if m.get("role") == "user" and substantive_user(m)]
    asst_msgs = [m for m in messages if m.get("role") == "assistant" and len(m.get("text", "")) >= 60]
    if user_msgs:
        add_turn(user_msgs[0]["timestamp"], "user", user_msgs[0]["file"], user_msgs[0]["ordinal"], user_msgs[0]["text"])
        picks = []
        if len(user_msgs) > 1:
            picks.append(user_msgs[-1])
        for m in user_msgs[1:-1]:
            if re.search(r"(?i)ambp|全棧|內鏈|ckrs|compiler|fde|1\.0\.0|RCA|push|plugin|發布|升格|授權", m.get("text", "")):
                picks.append(m)
        for m in picks[-4:]:
            add_turn(m["timestamp"], "user", m["file"], m["ordinal"], m["text"])
    for m in asst_msgs[-3:]:
        add_turn(m["timestamp"], "assistant", m["file"], m["ordinal"], m["text"])
    if len(turns) < 2:
        for m in messages:
            if m.get("role") in ("user", "assistant") and m.get("text", "").strip():
                add_turn(m.get("timestamp"), m.get("role"), m.get("file"), m.get("ordinal"), m.get("text"))
                if len(turns) >= 3:
                    break

    # Tool turns from pass2 evidence, ranked by probative value.
    def tool_priority(t):
        c = (t.get("command") or "").lower()
        out = t.get("output") or {}
        ml = " ".join(out.get("matched_lines", []))
        score = 0
        if re.search(r"git\s+(?:add|commit|push|tag|merge)", c):
            score += 10
        if "plugin" in c or "marketplace" in c:
            score += 8
        if re.search(r"build-plugins|release|compress-archive|\.zip", c):
            score += 6
        if re.search(r"pytest|full.scope|fsar|verify-manifest", c):
            score += 5
        if re.search(r"(?i)passed|failed|accept|reject|full_scope_accepted", ml):
            score += 3
        return score

    root = s["thread_source"] == "user"
    tool_turns = sorted(
        evidence.get("tool_evidence", []),
        key=lambda t: (tool_priority(t), t.get("timestamp") or "", t.get("ordinal") or 0),
        reverse=True,
    )
    picked = 0
    for t in tool_turns:
        if tool_priority(t) < 5:
            continue
        out = t.get("output") or {}
        ml = " ; ".join(out.get("matched_lines", [])[:4])
        excerpt = f"cmd: {t.get('command', '')} => {ml or ('exit=' + str(out.get('exit_code')))}"
        add_turn(t.get("timestamp"), "tool", t.get("file"), t.get("ordinal"), excerpt)
        picked += 1
        if picked >= (4 if root else 3):
            break

    # Patch turns if no direct tool turn was captured.
    if picked == 0:
        for pt in evidence.get("patch_targets", [])[:2]:
            add_turn(pt.get("timestamp"), "tool", pt.get("file"), pt.get("ordinal"), f"apply_patch {pt.get('kind')}: {pt.get('target')}")

    # Curated raw locators (e.g. commands invoked via PowerShell argument arrays).
    for ts, role, file, ordinal, excerpt in manual_raw_turns.get(sid, []):
        add_turn(ts, role, file, ordinal, excerpt)

    turns.sort(key=lambda x: (x.get("timestamp") or "", x.get("ordinal") or 0))
    # Keep curated/manual tail turns if the generic cap would otherwise cut them:
    manual_keys = {(x[2], x[3]) for x in manual_raw_turns.get(sid, [])}
    cap = 18 if root else 10
    if len(turns) > cap:
        forced = [t for t in turns if (Path(t["locator"].split("#")[0].replace("/", "\\")).name, t["ordinal"]) in manual_keys]
        regular = [t for t in turns if t not in forced]
        keep = regular[-(cap - min(len(forced), cap)):]
        turns = sorted(forced[:cap] + keep, key=lambda x: (x.get("timestamp") or "", x.get("ordinal") or 0))
    return turns


def load_manual_turns(p1_sessions: dict, all_sessions: dict):
    """Read only a small fixed list of raw ordinals for high-value evidence."""
    wanted = {
        "01a28f3c-b296-7fc0-81c7-b1490fbc36ab": [7247, 8758, 9376, 9436, 9441],
        "01a29639-b74f-7f61-9e0a-f711056090cc": [3951, 3974, 3984, 4074, 4195],
        "01a2976a-c390-7e72-a339-7ba82b9a1a15": [4377, 4384, 4399, 4414, 4622, 4630, 4638, 4659],
        "01a2a1a2-fad0-70e1-8007-55049b5f0ceb": [803, 1269, 1678, 1335],
        "01a2a379-81fe-78e3-a254-c21002732e9f": [327, 1105, 4071, 4109, 4487, 4558, 5683, 5718, 5854, 5861, 5896, 5910, 5924],
    }
    out = defaultdict(list)
    for sid, ords in wanted.items():
        s = all_sessions.get(sid)
        if not s:
            continue
        wanted_set = set(ords)
        call_records = {}  # call_id -> record dict
        pending_messages = []
        for f in s["files"]:
            p = Path(f["file"])
            with p.open(encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    try:
                        o = json.loads(line)
                    except Exception:
                        continue
                    ordv = o.get("ordinal")
                    pay = o.get("payload") or {}
                    if ordv in wanted_set:
                        ts = o.get("timestamp")
                        typ = o.get("type")
                        if typ == "response_item" and pay.get("type") in ("function_call", "custom_tool_call"):
                            raw = pay.get("arguments") or pay.get("input") or ""
                            try:
                                d = json.loads(raw)
                                cmd = d.get("cmd") or d.get("chars") or raw if isinstance(d, dict) else raw
                            except Exception:
                                cmd = raw
                            rec = {
                                "timestamp": ts, "file": str(p), "ordinal": ordv,
                                "excerpt": f"cmd: {cmd}", "call_id": pay.get("call_id"),
                            }
                            out[sid].append(rec)
                            if pay.get("call_id"):
                                call_records[pay["call_id"]] = rec
                        elif typ == "response_item" and pay.get("type") in ("function_call_output", "custom_tool_call_output"):
                            xout = pay.get("output") or ""
                            if not isinstance(xout, str):
                                xout = str(xout)
                            lines = [ln.strip() for ln in xout.splitlines() if re.search(
                                r"(?i)(To https|new branch|new tag|->|commit|changed|passed|failed|release|installed|enabled|version|10135b6|667b672|1323841|cca5fbe|164fe21|f0258ad|328e0e7|0\.5\.0|0\.4\.0|0\.7\.0|PUSH |EXIT=|M |updated|reverted|error|FileNotFound)",
                                ln)]
                            if lines:
                                out[sid].append({
                                    "timestamp": ts, "file": str(p), "ordinal": ordv,
                                    "excerpt": " ; ".join(lines[:10]), "call_id": None,
                                })
                        elif typ == "response_item" and pay.get("type") == "message":
                            txt = " ".join(c.get("text", "") for c in pay.get("content", []) if isinstance(c, dict))
                            pending_messages.append({
                                "timestamp": ts, "role": pay.get("role", "assistant"),
                                "file": str(p), "ordinal": ordv, "text": txt,
                            })
                    # Attach output to a wanted call record (same ordinal as the call).
                    if (
                        o.get("type") == "response_item"
                        and pay.get("type") in ("function_call_output", "custom_tool_call_output")
                        and pay.get("call_id") in call_records
                    ):
                        xout = pay.get("output") or ""
                        if not isinstance(xout, str):
                            xout = str(xout)
                        lines = [ln.strip() for ln in xout.splitlines() if re.search(
                            r"(?i)(To https|new branch|new tag|->|commit|changed|passed|failed|release|installed|enabled|version|10135b6|667b672|1323841|cca5fbe|164fe21|f0258ad|328e0e7|PUSH |EXIT=|M |updated|error|FileNotFound)",
                            ln)]
                        if lines:
                            call_records[pay["call_id"]]["excerpt"] += " => " + " ; ".join(lines[:10])
        by_ord = {rec["ordinal"]: rec for rec in out[sid] if rec.get("call_id") is not False}
        # Convert to final 5-tuples; drop duplicate ordinals.
        tuples = []
        seen_ord = set()
        for rec in out[sid]:
            o = rec["ordinal"]
            if o in seen_ord:
                continue
            seen_ord.add(o)
            tuples.append((rec["timestamp"], "tool", rec["file"], o, rec["excerpt"]))
        for pm in pending_messages:
            if pm["ordinal"] in seen_ord:
                continue
            seen_ord.add(pm["ordinal"])
            tuples.append((pm["timestamp"], pm["role"], pm["file"], pm["ordinal"], pm["text"]))
        out[sid] = tuples
    return out


def reason_for(s: dict):
    rid = s.get("metadata_session_id") or ""
    sid = s.get("session_id") or ""
    src = s.get("thread_source") or ""
    cwd = s.get("cwd") or ""
    short = rid[:8]
    if rid in INCLUDED_ROOTS:
        if src == "guardian_review":
            return "guardian_review_automated", "自動 tool-authorization／Guardian review，非 AMBP 編制、修訂或審查決策本身", True
        if src == "subagent" and sid.startswith(PA_ASES_ONLY_CHILDREN):
            return "pre_aes_pa_ases_research_only", "同一根工作流中較早的 PA-ASES 上游升級研究子代理；無 AES 或 AES AMBP 對象，予以排除", True
    if short == "01a2a598":
        return "current_rca_boundary", "本次 AES、AES-CKRS LOOP RCA 工作 session 及其 lanes；依 T03 指示不列為 AMBP 編制 session", True
    if short == "01a2946f":
        return "cnpgp_dogfood_only", "AES×CNPGP dogfood 執行（只寫 CNPGP 與 AES_Workspace/cnpgp-dogfood，不改 AES/AMBP）", True
    if short in {"01a29773", "01a29794"[:8], "01a297f4", "01a298ba", "01a29d33"}:
        return "cnpgp_only", "純 CNPGP AMBP／版本會話；使用 AES 全棧工具鏈但工作對象為 CNPGP，非 AES AMBP", True
    if short in {"01a29e90", "01a2a029", "01a2a17b", "01a2a2e3", "01a2a36f"}:
        return "apgge_only", "純 APGGE 研究／施工／審查會話；非 AES AMBP（即使引用 AES 全棧）", True
    if short == "01a2a376":
        return "e12_sunf_research_only", "E12-CRE／SUNF-VNMCE 整合研究會話；使用 AES/CKRS 為工具或資料來源，非 AES AMBP 編制", True
    if short == "01a2a271":
        return "gpt_parallel_install_research", "新舊 GPT 並行安裝研究；只涉及使用 AES-CKRS，不是 AES 全棧 AMBP 編制／修訂", True
    if src == "guardian_review":
        return "guardian_review_automated_non_aes", "非 AES 範圍或自動 Guardian tool-authorization 審查", False
    if "AES_Workspace" in cwd:
        return "aes_workspace_non_ambp", "cwd 在 AES_Workspace 但其隸屬會話為 CNPGP/APGGE/其他非 AES AMBP 工作", True
    return "outside_scope_cwd_topic", "非 AES_Workspace 且無實質 AES 全棧 AMBP 編制、修訂、審查、升級、施工或內鏈納入證據", False


def compact_included(s: dict) -> dict:
    keep = [
        "session_id", "metadata_session_id", "title", "title_source", "cwd", "cwd_set",
        "runtime_workspace_roots", "created_at", "updated_at", "meta_timestamp",
        "source", "thread_source", "originator", "cli_version", "model_provider",
        "parent_thread_id", "forked_from_id", "agent_nickname", "agent_role",
        "index", "sqlite_rollout_path", "sqlite_created_at", "sqlite_updated_at",
        "files", "roles", "msg_count", "tool_calls", "tool_names", "kw",
    ]
    out = {k: s.get(k) for k in keep}
    out["snapshot_cutoff_utc"] = s.get("snapshot_cutoff_utc")
    return out


def main():
    p1 = json.loads(PASS1.read_text(encoding="utf-8"))
    p2 = json.loads(PASS2.read_text(encoding="utf-8"))
    sessions = p1["sessions"]
    cutoff = p1.get("snapshot_cutoff_utc")

    included = []
    excluded = []
    for sid, s in sessions.items():
        rid = s.get("metadata_session_id")
        if rid in INCLUDED_ROOTS and s.get("thread_source") != "guardian_review" and not (
            s.get("thread_source") == "subagent" and sid.startswith(PA_ASES_ONLY_CHILDREN)
        ):
            included.append(sid)
        else:
            code, reason, boundary = reason_for(s)
            kw = s.get("kw") or {}
            excluded.append({
                "session_id": sid,
                "metadata_session_id": rid,
                "root_group": (rid or "")[:8],
                "title": clip(s.get("title") or "", 150),
                "cwd": s.get("cwd"),
                "thread_source": s.get("thread_source"),
                "created_at": s.get("created_at"),
                "updated_at": s.get("updated_at"),
                "reason_code": code,
                "reason": reason,
                "boundary": bool(boundary),
                "signals": {k: kw.get(k, 0) for k in (
                    "ambp", "aes_ambp", "aes_fullstack", "inner_chain",
                    "ckrs", "compiler", "fde", "cnpgp", "apgge", "hermes",
                )},
            })
    included.sort(key=lambda sid: (sessions[sid].get("created_at") or "", sid))
    excluded.sort(key=lambda x: (x.get("created_at") or "", x["session_id"]))

    # Manual raw turns are read only for a fixed, small list of probative locators.
    manual_turns = load_manual_turns(sessions, sessions)

    jsonl_rows = []
    for sid in included:
        s = sessions[sid]
        e = p2.get(sid) or {}
        rid = s.get("metadata_session_id") or ""
        label = ROOT_LABELS.get(rid[:8], rid[:8])
        src = s.get("thread_source")
        note_bits = [f"phase={label}", f"role={src}"]
        if src == "subagent":
            note_bits.append("子代理；通常 canonical_writer=false，寫域與結論以 parent/root session 為準")
        if sid == "01a2a379-81fe-78e3-a254-c21002732e9f":
            note_bits.append("擷取截止 2026-12-24T01:33Z 時 session 仍活躍；01:26 後已開始將 ownership 修正寫入 child repos，但截止前未見 child commit/push/tag/release；01:31 部分 v1 測試因缺 AI 教程來源失敗，後續狀態 UNVERIFIED")
        if rid == "01a2a32c-7ec7-7b12-bf4e-cabef32b5485":
            note_bits.append("r14 是 AMBP 套件升格；不等於 runtime 或內鏈插件已發布")
        if sid == "01a28f3c-b296-7fc0-81c7-b1490fbc36ab":
            note_bits.append("v0.5 有 child candidate commits 並推到 AES repo 的 aes-series refs；未合上游、未建 child tag/Release")
        if sid == "01a2976a-c390-7e72-a339-7ba82b9a1a15":
            note_bits.append("本 session 實際完成 CKRS 0.6.0、Compiler 0.4.0、FDE 0.2.0 的 nested child commits/tags/push/Releases")
        if sid == "01a29639-b74f-7f61-9e0a-f711056090cc":
            note_bits.append("本 session 實際完成 CKRS 0.5.1、Compiler 0.3.5、FDE 0.1.1 的 nested child commits/tags/push/Releases")
        if sid == "01a29b21-28d8-7030-a305-b80b25378887":
            note_bits.append("只升 AES 0.10/0.11；child 仍 0.6.0/0.4.0/0.2.0；另留一筆未提交的 AES-PA-ASES compiler.py 修改")
        if sid == "01a2a1a2-fad0-70e1-8007-55049b5f0ceb":
            note_bits.append("R0 研究包與研究分支推送；不是 v1 runtime 或 child  release")
        if e.get("error"):
            note_bits.append("pass2 error=" + str(e["error"]))
        row = {
            "session_id": sid,
            "title": s.get("title") or s.get("session_id"),
            "created_at": s.get("created_at"),
            "updated_at": s.get("updated_at"),
            "cwd": s.get("cwd"),
            "roles": build_roles(s, e),
            "amdb_actions": amdb_actions(sid, s, e),
            "package_mentions": package_mentions(sid, s, e),
            "key_turns": select_key_turns(sid, s, e, manual_turns),
            "inferred_repo_actions": inferred_repo_actions(sid, s, e),
            "notes": "; ".join(note_bits),
        }
        jsonl_rows.append(row)

    root_counts = Counter(sessions[sid]["metadata_session_id"][:8] for sid in included)
    excluded_counts = Counter(x["reason_code"] for x in excluded)
    corpus = {
        "schema": "aes-ckrs-loop-rca/codex-session-corpus/v1",
        "task": "T03",
        "snapshot_cutoff_utc": cutoff,
        "generated_at_local": "2026-12-24T09:33:00+08:00",
        "sources": {
            "session_index": r"C:\Users\user\.codex\session_index.jsonl",
            "sessions_root": r"C:\Users\user\.codex\sessions",
            "state_sqlite_read_only": r"C:\Users\user\.codex\state_5.sqlite",
            "index_line_count": p1.get("index_entry_count"),
            "sqlite_thread_rows": p1.get("sqlite_thread_count"),
        },
        "scan_totals": {
            "physical_jsonl_files": p1["file_count"],
            "unique_logical_threads": p1["unique_session_count"],
            "multi_file_threads": len(p1.get("multi_file_threads", {})),
            "extra_segment_files": p1["file_count"] - p1["unique_session_count"],
            "parse_error_files": 0,
            "included_sessions": len(included),
            "excluded_sessions": len(excluded),
            "included_breakdown": {
                "user_root_sessions": sum(1 for sid in included if sessions[sid]["thread_source"] == "user"),
                "subagent_sessions": sum(1 for sid in included if sessions[sid]["thread_source"] == "subagent"),
                "guardian_review_sessions": 0,
                "cwd_aes_workspace": sum(1 for sid in included if sessions[sid]["cwd"] == r"C:\Projects\Agent_Workspace\AES_Workspace"),
                "non_aes_cwd_explicit_aes_project": sum(1 for sid in included if sessions[sid]["cwd"] != r"C:\Projects\Agent_Workspace\AES_Workspace"),
                "by_root_group": dict(sorted(root_counts.items())),
            },
            "excluded_by_reason": dict(sorted(excluded_counts.items())),
            "excluded_boundary_flagged": sum(1 for x in excluded if x["boundary"]),
        },
        "identity_and_merge_rules": {
            "session_id": "使用目前 thread 的唯一 metadata.id（與單一 rollout 檔名 UUID 一致；state_5.sqlite threads.id）；子代理檔案常見 metadata.session_id 等於 root parent，重複且不唯一，故保存在 metadata_session_id。",
            "root_group": "以 metadata_session_id（root thread id）分組；子代理／guardian 依其 root parent 歸屬。",
            "pagination_segments": "11 個 thread 各有 2–5 個 rollout segment 檔；以同 metadata.id 合併為一列邏輯 session，並保留所有檔案路徑與 ordinal 範圍，避免重複計數；共 783 檔 = 763 邏輯 sessions + 20 額外 segment 檔。",
            "current_rca_boundary": "01a2a598-8c8b-7962-a368-3ea4ab0cd0a3（稽核 AES 全棧升級範圍）及其 4 個研究 lanes＋guardian，共 6 個邏輯 sessions，列 excluded；不計入 AMBP 編制。",
            "moving_session": "01a2a379-81fe-78e3-a254-c21002732e9f 在掃描期間仍活躍；本包統一截斷於 snapshot_cutoff_utc，之後事件不在本包。",
        },
        "inclusion_criteria": [
            "cwd 位於 C:\\Projects\\Agent_Workspace\\AES_Workspace（或明確 Codex AES 專案／AES 系列私有 child 工作流，例如 PA-ASES_Workspace 下的 AES_0.2）。",
            "訊息或工具實質涉及 AES 全棧 AMBP 的編制、定案、修訂、審查、升級、施工、驗收、發布或內鏈套件納入 AES AMBP。",
            "納入同一 AMBP 工作根的 user/main session 與實質研究、實作、審查、反證、驗收子代理；保留 supporting research lanes（如來源抽取、外部研究、AI 教程抽取）因其直接產出被用於 AMBP 版本決策。",
            "排除純 CNPGP、APGGE、Hermes、E12/SUNF、無關 cwd 會話；排除自動 Guardian review；排除同一根中較早且只研究 PA-ASES 上游的人員；排除 current RCA session。",
            "大量資料以 Python 掃描全部 JSONL user/assistant/tool command/output 關鍵訊號；不以 title 單獨判定，所有 excluded 均列理由。",
        ],
        "excluded_boundary_summary": {
            "current_rca_boundary": [x["session_id"] for x in excluded if x["reason_code"] == "current_rca_boundary"],
            "cnpgp_dogfood_only": [x["session_id"] for x in excluded if x["reason_code"] == "cnpgp_dogfood_only"],
            "pre_aes_pa_ases_research_only": [x["session_id"] for x in excluded if x["reason_code"] == "pre_aes_pa_ases_research_only"],
            "e12_sunf_research_only": [x["session_id"] for x in excluded if x["reason_code"] == "e12_sunf_research_only"],
            "gpt_parallel_install_research": [x["session_id"] for x in excluded if x["reason_code"] == "gpt_parallel_install_research"],
            "guardian_review_boundary_count": sum(1 for x in excluded if x["reason_code"].startswith("guardian_review")),
        },
        "included_session_metadata": [compact_included(sessions[sid]) for sid in included],
        "excluded_sessions": excluded,
        "non_deliverable_scratch": [
            "_pass1.json（全量 pass1 scratch，體積大；最終應刪除或移出交付）",
            "_pass2_evidence.json（候選 session 工具證據 scratch，體積大；最終應刪除或移出交付）",
        ],
    }
    CORPUS_OUT.write_text(json.dumps(corpus, ensure_ascii=False, indent=2), encoding="utf-8")
    with JSONL_OUT.open("w", encoding="utf-8", newline="\n") as fh:
        for row in jsonl_rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print("wrote", CORPUS_OUT, CORPUS_OUT.stat().st_size)
    print("wrote", JSONL_OUT, JSONL_OUT.stat().st_size, "rows", len(jsonl_rows))


if __name__ == "__main__":
    main()
