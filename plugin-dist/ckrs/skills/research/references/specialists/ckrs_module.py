"""C06 U1 GET-only specialist adapters and honest provider registry."""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

from ckrs_runtime.core import (
    CliError, SCHEMA_VERSION, read_file_checked, sha256_bytes, utc_now,
    write_json_atomic,
)


PRODUCT_ROOT = Path(__file__).resolve().parents[6]
SPEC_DIR = Path(__file__).resolve().parent
REGISTRY_PATH = (PRODUCT_ROOT / "config" / "ckrs" / "research" /
                 "specialists" / "registry.json")
POLICY_PATH = (PRODUCT_ROOT / "config" / "ckrs" / "research" /
               "specialists" / "u1-specialists-policy.json")
CONNECTORS = (PRODUCT_ROOT / "plugin-dist" / "ckrs" / "skills" /
              "knowledge-search" / "references" / "connectors" / "ckrs_module.py")
ATOM = "{http://www.w3.org/2005/Atom}"


class JsonParser(argparse.ArgumentParser):
    def error(self, message):
        raise CliError("BAD_ARGUMENTS", message, 2)


def _load_c04():
    spec = importlib.util.spec_from_file_location("ckrs_c06_u1_reuse", CONNECTORS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _client(policy_path: Path | None = None, backend=None):
    del backend
    c04 = _load_c04()
    data, resolved = c04._load_json_file(policy_path or POLICY_PATH)
    return c04.U1Client(c04._validate_u1_policy(data))


def _registry():
    raw, _, _ = read_file_checked(REGISTRY_PATH)
    return json.loads(raw.decode("utf-8-sig"))


def _provider(provider_id: str):
    data = _registry()
    for p in data.get("providers", []):
        if p.get("provider", "").lower() == provider_id.lower():
            return p, data
    return None, data


def _validate_repo(repo: str) -> str:
    parts = repo.split("/")
    if (len(parts) != 2 or any(
            not p or p in (".", "..") or p.startswith(".")
            or not re.fullmatch(r"[A-Za-z0-9_.-]+", p) for p in parts)):
        raise CliError("REPO_INVALID", f"repo 格式不合法：{repo}", 2)
    return repo


def _parse_date(text: str | None) -> date | None:
    if not text:
        return None
    try:
        return date.fromisoformat(str(text)[:10])
    except ValueError:
        return None


def _base_coverage(result: dict, source_id: str, upstream: str) -> dict:
    return {
        "source_id": source_id, "upstream": upstream,
        "outcome": result.get("status"),
        "reason": result.get("reason"),
        "retrieved_at": result.get("retrieved_at"),
        "status_code": result.get("status_code"),
        "bytes": result.get("bytes"),
        "content_sha256": result.get("content_sha256"),
        "transport_policy": result.get("transport_policy"),
        "original_url": result.get("original_url"),
    }


def _fetch_text(client, url: str):
    return client.get(url, method="GET")


def _repo_fetch(client, repo: str, kind: str, limit: int):
    repo = _validate_repo(repo)
    limit = max(1, min(int(limit), 10))
    if kind == "releases":
        url = f"https://api.github.com/repos/{repo}/releases?per_page={limit}"
    elif kind == "issues":
        url = f"https://api.github.com/repos/{repo}/issues?state=all&per_page={limit}"
    elif kind == "pulls":
        url = f"https://api.github.com/repos/{repo}/pulls?state=all&per_page={limit}"
    else:
        raise CliError("KIND_INVALID", f"不支援 kind={kind}", 2)
    raw = _fetch_text(client, url)
    base = {
        "schema_version": SCHEMA_VERSION, "kind": "SpecialistResult",
        "provider": "repo", "adapter": "ckrs_u1_github_rest",
        "repo": repo, "request_kind": kind, "request_url": url,
        "invoked": True, "retrieved_at": raw.get("retrieved_at"),
        "transport_policy": raw.get("transport_policy"),
        "limitations": [
            "Public unauthenticated GET only; private repos/issues are inaccessible",
        ],
    }
    if raw.get("status") != "HIT" or raw.get("truncated"):
        return {**base, "status": "PARTIAL" if raw.get("truncated") else
                (raw.get("status") or "ERROR"),
                "reason": raw.get("reason"),
                "items": [],
                "coverage": _base_coverage(raw, "repo", "api.github.com")}
    try:
        data = json.loads(raw.get("content_text") or "[]")
    except Exception as exc:  # noqa: BLE001
        return {**base, "status": "ERROR", "reason": f"JSON_PARSE_ERROR:{exc}",
                "items": [], "coverage": _base_coverage(raw, "repo",
                                                       "api.github.com")}
    if not isinstance(data, list):
        return {**base, "status": "ERROR", "reason": "JSON_NOT_LIST",
                "items": [], "coverage": _base_coverage(raw, "repo",
                                                       "api.github.com")}
    items = []
    for x in data[:limit]:
        if not isinstance(x, dict):
            continue
        if kind == "releases":
            items.append({
                "kind": "release", "repo": repo,
                "id": x.get("id"), "tag_name": x.get("tag_name"),
                "title": x.get("name") or x.get("tag_name"),
                "version": x.get("tag_name"),
                "published_at": x.get("published_at"),
                "created_at": x.get("created_at"),
                "prerelease": x.get("prerelease"),
                "html_url": x.get("html_url"),
                "locator": x.get("html_url") or x.get("url"),
                "excerpt": str(x.get("body") or "")[:1000],
            })
        else:
            pr = x.get("pull_request")
            items.append({
                "kind": "pr" if pr or kind == "pulls" else "issue",
                "repo": repo, "number": x.get("number"),
                "title": x.get("title"), "state": x.get("state"),
                "created_at": x.get("created_at"),
                "updated_at": x.get("updated_at"),
                "closed_at": x.get("closed_at"),
                "author": (x.get("user") or {}).get("login"),
                "html_url": x.get("html_url"),
                "locator": x.get("html_url") or x.get("url"),
                "excerpt": str(x.get("body") or "")[:1000],
            })
    return {
        **base, "status": "HIT" if items else "NO_MATCH", "items": items,
        "coverage": _base_coverage(raw, "repo", "api.github.com"),
    }


def _recent(client, repo: str, kind: str, since_s: str, until_s: str,
            limit: int):
    try:
        since = date.fromisoformat(since_s)
        until = date.fromisoformat(until_s)
    except ValueError as exc:
        raise CliError("DATE_INVALID", f"日期需 YYYY-MM-DD：{exc}", 2) from exc
    if since > until:
        raise CliError("DATE_RANGE_INVALID", "since > until", 2)
    src = _repo_fetch(client, repo, kind, limit)
    out = {
        "schema_version": SCHEMA_VERSION, "kind": "SpecialistResult",
        "provider": "recent", "adapter": "ckrs_u1_date_window",
        "named_tool_claimed": False, "repo": repo, "request_kind": kind,
        "window": {"since": since.isoformat(), "until": until.isoformat()},
        "invoked": src.get("invoked"), "retrieved_at": src.get("retrieved_at"),
        "transport_policy": src.get("transport_policy"),
        "coverage": {**src.get("coverage", {}), "source_id": "recent"},
        "limitations": [
            "U1 date-window adapter; NOT last30days (not installed/SKIPPED under U1 conflict)",
        ],
    }
    if src.get("status") not in ("HIT", "NO_MATCH"):
        return {**out, "status": src.get("status"), "reason": src.get("reason"),
                "items": []}
    kept, excluded, missing = [], 0, 0
    for item in src.get("items", []):
        raw_date = item.get("published_at") or item.get("created_at")
        d = _parse_date(raw_date)
        if d is None:
            missing += 1
            continue
        if since <= d <= until:
            kept.append({**item, "event_date": d.isoformat()})
        else:
            excluded += 1
    return {
        **out, "status": "HIT" if kept else "NO_MATCH", "items": kept,
        "excluded_out_of_window": excluded, "missing_date_count": missing,
        "all_items_in_window": all(
            since <= date.fromisoformat(x["event_date"]) <= until
            for x in kept),
    }


def _papers(client, query: str, since_s: str | None, until_s: str | None,
            max_results: int):
    max_results = max(1, min(int(max_results), 5))
    q = urllib.parse.quote(query)
    url = (f"https://export.arxiv.org/api/query?search_query=all:{q}"
           f"&start=0&max_results={max_results}"
           "&sortBy=submittedDate&sortOrder=descending")
    raw = _fetch_text(client, url)
    base = {
        "schema_version": SCHEMA_VERSION, "kind": "SpecialistResult",
        "provider": "papers", "adapter": "ckrs_u1_arxiv_atom",
        "named_tool_claimed": False, "query": query, "request_url": url,
        "invoked": True, "retrieved_at": raw.get("retrieved_at"),
        "transport_policy": raw.get("transport_policy"),
        "limitations": [
            "arXiv metadata/abstract equivalent; PaperQA2 full-text QA not installed",
        ],
    }
    if raw.get("status") != "HIT" or raw.get("truncated"):
        return {**base, "status": raw.get("status") or "ERROR",
                "reason": raw.get("reason"), "items": [],
                "coverage": _base_coverage(raw, "papers",
                                           "export.arxiv.org")}
    xml_text = raw.get("content_text") or ""
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", xml_text, re.IGNORECASE):
        return {**base, "status": "ERROR",
                "reason": "XML_DTD_OR_ENTITY_REJECTED", "items": [],
                "coverage": _base_coverage(raw, "papers",
                                           "export.arxiv.org")}
    try:
        root = ET.fromstring(xml_text)
    except Exception as exc:  # noqa: BLE001
        return {**base, "status": "ERROR",
                "reason": f"ATOM_PARSE_ERROR:{exc}", "items": [],
                "coverage": _base_coverage(raw, "papers",
                                           "export.arxiv.org")}
    since = date.fromisoformat(since_s) if since_s else None
    until = date.fromisoformat(until_s) if until_s else None
    if since and until and since > until:
        raise CliError("DATE_RANGE_INVALID", "since > until", 2)
    items, excluded = [], 0
    for entry in root.findall(ATOM + "entry"):
        ident = (entry.findtext(ATOM + "id") or "").strip()
        title = " ".join((entry.findtext(ATOM + "title") or "").split())
        published = (entry.findtext(ATOM + "published") or "").strip()
        updated = (entry.findtext(ATOM + "updated") or "").strip()
        summary = " ".join((entry.findtext(ATOM + "summary") or "").split())
        authors = [a.findtext(ATOM + "name") for a in entry.findall(ATOM + "author")
                   if a.findtext(ATOM + "name")]
        d = _parse_date(published)
        if since or until:
            if d is None:
                excluded += 1
                continue
            if (since and d < since) or (until and d > until):
                excluded += 1
                continue
        mver = re.search(r"v(\d+)$", ident)
        items.append({
            "paper_id": ident.rsplit("/", 1)[-1],
            "title": title, "published_at": published, "updated_at": updated,
            "version": int(mver.group(1)) if mver else None,
            "authors": authors, "abstract": summary[:1500],
            "locator": ident, "html_url": ident,
        })
    return {
        **base, "status": "HIT" if items else "NO_MATCH", "items": items,
        "excluded_out_of_window": excluded,
        "window": {"since": since_s, "until": until_s},
        "all_items_in_window": all(
            (not since or date.fromisoformat(x["published_at"][:10]) >= since)
            and (not until or date.fromisoformat(x["published_at"][:10]) <= until)
            for x in items),
        "coverage": _base_coverage(raw, "papers", "export.arxiv.org"),
    }


def _api_version(client, repo: str, max_releases: int):
    src = _repo_fetch(client, repo, "releases", max_releases)
    out = {
        "schema_version": SCHEMA_VERSION, "kind": "SpecialistResult",
        "provider": "api-version", "adapter": "ckrs_u1_github_releases",
        "named_tool_claimed": False, "repo": repo,
        "invoked": src.get("invoked"), "retrieved_at": src.get("retrieved_at"),
        "transport_policy": src.get("transport_policy"),
        "coverage": {**src.get("coverage", {}), "source_id": "api-version"},
        "limitations": [
            "Context7 hosted docs lookup not installed/U1 conflict; official release version used",
        ],
    }
    if src.get("status") not in ("HIT", "NO_MATCH"):
        return {**out, "status": src.get("status"), "reason": src.get("reason"),
                "versions": [], "latest_version": None}
    versions = []
    for x in src.get("items", []):
        versions.append({
            "version": x.get("tag_name"), "title": x.get("title"),
            "published_at": x.get("published_at"),
            "prerelease": x.get("prerelease"),
            "locator": x.get("html_url"), "url": x.get("html_url"),
        })
    latest = next((v for v in versions if v["prerelease"] is False), None)
    if latest is None and versions:
        latest = versions[0]
    return {
        **out, "status": "HIT" if versions else "NO_MATCH",
        "latest_version": latest["version"] if latest else None,
        "latest_published_at": latest["published_at"] if latest else None,
        "versions": versions,
    }


def cmd_specialists(args: list[str], ctx: dict) -> dict:
    del ctx
    if args:
        raise CliError("BAD_ARGUMENTS", "specialists 不接受參數")
    data = _registry()
    return {
        "ok": True,
        "registry": data,
        "wired": [p["provider"] for p in data["providers"] if p.get("wired")],
        "not_wired": [p["provider"] for p in data["providers"]
                      if not p.get("wired")],
        "unverified_claim_forbidden": True,
    }


def _parse_repo_args(args, prog):
    p = JsonParser(prog=prog, add_help=False)
    p.add_argument("--repo", required=True)
    p.add_argument("--kind", choices=["releases", "issues", "pulls"], default="releases")
    p.add_argument("--limit", type=int, default=3)
    p.add_argument("--out", type=Path)
    return p.parse_args(args)


def _out(path, obj):
    if path:
        path.mkdir(parents=True, exist_ok=True)
        write_json_atomic(path / "specialist-result.json", obj)
    return obj


def cmd_repo(args: list[str], ctx: dict) -> dict:
    del ctx
    ns = _parse_repo_args(args, "ckrs specialist-repo")
    res = _repo_fetch(_client(), ns.repo, ns.kind, ns.limit)
    _out(ns.out, res)
    return {"ok": res.get("status") in ("HIT", "NO_MATCH"), "result": res}


def cmd_recent(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs specialist-recent", add_help=False)
    p.add_argument("--repo", required=True)
    p.add_argument("--kind", choices=["releases", "issues", "pulls"], default="releases")
    p.add_argument("--since", required=True)
    p.add_argument("--until", required=True)
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--out", type=Path)
    ns = p.parse_args(args)
    res = _recent(_client(), ns.repo, ns.kind, ns.since, ns.until, ns.limit)
    _out(ns.out, res)
    return {"ok": res.get("status") in ("HIT", "NO_MATCH"), "result": res}


def cmd_papers(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs specialist-papers", add_help=False)
    p.add_argument("--query", required=True)
    p.add_argument("--since")
    p.add_argument("--until")
    p.add_argument("--max-results", type=int, default=3)
    p.add_argument("--out", type=Path)
    ns = p.parse_args(args)
    res = _papers(_client(), ns.query, ns.since, ns.until, ns.max_results)
    _out(ns.out, res)
    return {"ok": res.get("status") in ("HIT", "NO_MATCH"), "result": res}


def cmd_api_version(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs specialist-api-version", add_help=False)
    p.add_argument("--repo", required=True)
    p.add_argument("--max-releases", type=int, default=3)
    p.add_argument("--out", type=Path)
    ns = p.parse_args(args)
    res = _api_version(_client(), ns.repo, ns.max_releases)
    _out(ns.out, res)
    return {"ok": res.get("status") in ("HIT", "NO_MATCH"), "result": res}


def cmd_deep(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs specialist-deep", add_help=False)
    p.add_argument("--topic", required=True)
    p.add_argument("--repo", required=True)
    p.add_argument("--paper-query", required=True)
    p.add_argument("--api-repo", required=True)
    p.add_argument("--since")
    p.add_argument("--until")
    p.add_argument("--out", type=Path)
    ns = p.parse_args(args)
    client = _client()
    branches = {
        "repo": _repo_fetch(client, ns.repo, "releases", 3),
        "papers": _papers(client, ns.paper_query, ns.since, ns.until, 2),
        "api-version": _api_version(client, ns.api_repo, 3),
    }
    findings = []
    coverage = []
    for name, res in branches.items():
        cov = res.get("coverage") or {}
        coverage.append({"branch": name, **cov})
        if res.get("status") == "HIT":
            for item in (res.get("items") or [])[:2]:
                findings.append({
                    "branch": name, "title": item.get("title"),
                    "date": item.get("published_at") or item.get("created_at"),
                    "locator": item.get("locator") or item.get("html_url"),
                })
            if res.get("versions"):
                for v in res["versions"][:2]:
                    findings.append({
                        "branch": name, "title": v.get("title"),
                        "date": v.get("published_at"),
                        "locator": v.get("locator"),
                        "version": v.get("version"),
                    })
    hits = sum(1 for b in branches.values() if b.get("status") == "HIT")
    status = ("COMPLETE" if hits == len(branches) else
              "LIMITED" if hits > 0 else "BLOCKED")
    res = {
        "schema_version": SCHEMA_VERSION, "kind": "SpecialistDeepResearch",
        "provider": "deep", "adapter": "ckrs_native_c05_c06",
        "named_tool_claimed": False, "topic": ns.topic,
        "invoked": all(b.get("invoked") for b in branches.values()),
        "status": status, "coverage": coverage,
        "findings": findings, "branches": {
            k: {"status": v.get("status"), "request_url": v.get("request_url"),
                "retrieved_at": v.get("retrieved_at")}
            for k, v in branches.items()
        },
        "limitations": [
            "Native bounded deep report; Hyperresearch/last30days/PaperQA2/Context7 are not claimed",
            "Each branch records actual U1 GET-only transport evidence",
        ],
    }
    _out(ns.out, res)
    # LIMITED is a valid honest partial result, never a complete positive PASS.
    return {"ok": status == "COMPLETE", "result": res}, (0 if status == "COMPLETE" else 3)


def cmd_invoke(args: list[str], ctx: dict) -> dict:
    parser2 = argparse.ArgumentParser(add_help=False)
    parser2.add_argument("--provider", required=True)
    ns, rest = parser2.parse_known_args(args)
    prov, _ = _provider(ns.provider)
    if prov is None:
        raise CliError("PROVIDER_UNKNOWN", f"未知 provider：{ns.provider}", 3)
    if not prov.get("wired"):
        raise CliError(prov.get("refusal_code", "PROVIDER_NOT_VERIFIED"),
                       f"未驗 provider 不得標已用：{ns.provider}", 3)
    mapping = {"repo": cmd_repo, "recent": cmd_recent, "papers": cmd_papers,
               "api-version": cmd_api_version, "deep": cmd_deep}
    return mapping[ns.provider](rest, ctx)


def register(api) -> None:
    api.command("specialists", cmd_specialists,
                "專業研究 provider 清冊、已驗 U1 adapter 與未安裝拒絕")
    api.command("specialist-repo", cmd_repo,
                "U1 GitHub public Issue/PR/Release 研究")
    api.command("specialist-recent", cmd_recent,
                "U1 指定日期窗近期研究（非 last30days）")
    api.command("specialist-papers", cmd_papers,
                "U1 arXiv metadata/abstract 論文研究")
    api.command("specialist-api-version", cmd_api_version,
                "U1 官方 Release API 版本查詢")
    api.command("specialist-deep", cmd_deep,
                "原生多來源深研；全分支記錄實際 invocation")
    api.command("specialist-invoke", cmd_invoke,
                "以 verified adapter 呼叫；未驗 provider fail-closed")
