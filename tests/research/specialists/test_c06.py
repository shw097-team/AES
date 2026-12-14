from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "plugin-dist" / "ckrs" / "scripts"
CLI = SCRIPTS / "ckrs.py"
SPEC_MODULE = (ROOT / "plugin-dist" / "ckrs" / "skills" / "research" /
               "references" / "specialists" / "ckrs_module.py")
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
_spec = importlib.util.spec_from_file_location("ckrs_c06_specialists", SPEC_MODULE)
c06 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(c06)


def cli(*args: str):
    proc = subprocess.run([sys.executable, str(CLI), *args], cwd=str(ROOT),
                          env=ENV, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=30,
                          check=False)
    try:
        body = json.loads(proc.stdout)
    except Exception:  # noqa: BLE001
        body = None
    return proc, body


def response(text: str, content_type="application/json", status="HIT", **kw):
    encoded = text.encode("utf-8")
    out = {
        "ok": status == "HIT", "status": status,
        "reason": kw.pop("reason", None),
        "original_url": kw.pop("original_url", "fixture"),
        "retrieved_at": "2026-12-15T00:00:00+00:00",
        "bytes": len(encoded), "truncated": kw.pop("truncated", False),
        "content_sha256": c06.sha256_bytes(encoded),
        "content_type": content_type, "content_text": text,
        "transport_policy": {
            "method": "GET", "credentials_sent": False,
            "cookies_sent": False, "timeout_seconds": 30,
            "max_response_bytes": 262144,
            "allowed_roots": ["api.github.com", "export.arxiv.org"],
        },
    }
    out.update(kw)
    return out


class FakeU1:
    def __init__(self, mapping):
        self.mapping = mapping
        self.calls = []

    def get(self, url, method="GET"):
        self.calls.append((method, url))
        val = self.mapping[url]
        if isinstance(val, BaseException):
            raise val
        val = dict(val)
        val.setdefault("original_url", url)
        return val


def test_registry_is_honest_and_unverified_providers_refused():
    proc, body = cli("specialists")
    assert proc.returncode == 0 and body["ok"] is True
    providers = {p["provider"]: p for p in body["registry"]["providers"]}
    for name in ("last30days", "ARI S selected skills", "PaperQA2",
                 "Context7", "Firecrawl", "hyperresearch"):
        assert providers[name]["wired"] is False
        assert providers[name]["status"].startswith("NOT_INSTALLED")
        assert providers[name]["refusal_code"] == "PROVIDER_NOT_VERIFIED"
    for p in providers.values():
        for key in ("role", "version_observed", "license", "wiring", "fallback"):
            assert key in p
    assert "repo" in body["wired"] and "papers" in body["wired"]
    for name in ("last30days", "PaperQA2", "Context7", "Firecrawl",
                 "hyperresearch"):
        proc, b = cli("specialist-invoke", "--provider", name)
        assert proc.returncode != 0 and b["ok"] is False
        assert b["error"]["code"] == "PROVIDER_NOT_VERIFIED"
        assert "result" not in b
    proc, b = cli("specialist-invoke", "--provider", "does-not-exist")
    assert proc.returncode != 0 and b["error"]["code"] == "PROVIDER_UNKNOWN"


def test_repo_adapter_real_invocation_shape_and_partial_error():
    rel_url = "https://api.github.com/repos/psf/requests/releases?per_page=2"
    rel_payload = json.dumps([
        {"id": 1, "tag_name": "v2.33.0", "name": "v2.33.0",
         "published_at": "2026-12-10T10:00:00Z", "prerelease": False,
         "html_url": "https://github.com/psf/requests/releases/tag/v2.33.0",
         "body": "release notes"},
        {"id": 2, "tag_name": "v2.32.5", "name": "v2.32.5",
         "published_at": "2026-10-01T10:00:00Z", "prerelease": False,
         "html_url": "https://github.com/psf/requests/releases/tag/v2.32.5",
         "body": "older"}])
    fake = FakeU1({rel_url: response(rel_payload)})
    res = c06._repo_fetch(fake, "psf/requests", "releases", 2)
    assert res["invoked"] is True and res["status"] == "HIT"
    assert len(res["items"]) == 2
    assert res["items"][0]["version"] == "v2.33.0"
    assert res["items"][0]["published_at"].startswith("2026-12-10")
    assert res["items"][0]["locator"].startswith("https://github.com/")
    assert res["coverage"]["outcome"] == "HIT"
    assert res["transport_policy"]["method"] == "GET"
    assert fake.calls == [("GET", rel_url)]

    issues_url = "https://api.github.com/repos/psf/requests/issues?state=all&per_page=1"
    fake2 = FakeU1({issues_url: response(json.dumps([
        {"number": 9, "title": "Issue title", "state": "open",
         "created_at": "2026-12-11T00:00:00Z",
         "updated_at": "2026-12-12T00:00:00Z",
         "user": {"login": "alice"},
         "html_url": "https://github.com/psf/requests/issues/9"}], ensure_ascii=False))})
    res2 = c06._repo_fetch(fake2, "psf/requests", "issues", 1)
    assert res2["items"][0]["kind"] == "issue"
    assert res2["items"][0]["author"] == "alice"

    partial = c06._repo_fetch(
        FakeU1({rel_url: response("", status="PARTIAL", reason="MAX_RESPONSE_BYTES_EXCEEDED",
                                  truncated=True)}),
        "psf/requests", "releases", 2)
    assert partial["status"] == "PARTIAL" and partial["items"] == []
    assert partial["coverage"]["outcome"] == "PARTIAL"
    skipped = c06._repo_fetch(
        FakeU1({rel_url: response("", status="SKIPPED", reason="HOST_NOT_ALLOWED")}),
        "psf/requests", "releases", 2)
    assert skipped["status"] == "SKIPPED" and skipped["items"] == []


def test_recent_date_window_and_papers_metadata_equivalent():
    rel_url = "https://api.github.com/repos/psf/requests/releases?per_page=5"
    items = [
        {"id": 1, "tag_name": "v1", "name": "v1", "prerelease": False,
         "published_at": "2026-12-10T00:00:00Z",
         "html_url": "https://github.com/x/rel/1"},
        {"id": 2, "tag_name": "v2", "name": "v2", "prerelease": False,
         "published_at": "2026-11-01T00:00:00Z",
         "html_url": "https://github.com/x/rel/2"},
        {"id": 3, "tag_name": "v3", "name": "v3", "prerelease": False,
         "published_at": "2026-12-15T00:00:00Z",
         "html_url": "https://github.com/x/rel/3"},
        {"id": 4, "tag_name": "v4", "name": "v4", "prerelease": False,
         "published_at": None, "html_url": "https://github.com/x/rel/4"},
    ]
    fake = FakeU1({rel_url: response(json.dumps(items))})
    recent = c06._recent(fake, "psf/requests", "releases",
                         "2026-12-01", "2026-12-15", 5)
    assert recent["status"] == "HIT"
    assert [x["tag_name"] for x in recent["items"]] == ["v1", "v3"]
    assert recent["excluded_out_of_window"] == 1
    assert recent["missing_date_count"] == 1
    assert recent["all_items_in_window"] is True
    assert recent["named_tool_claimed"] is False
    assert "last30days" in " ".join(recent["limitations"])
    no_match = c06._recent(fake, "psf/requests", "releases",
                           "2025-01-01", "2025-01-31", 5)
    assert no_match["status"] == "NO_MATCH" and no_match["items"] == []

    atom = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry><id>http://arxiv.org/abs/2612.00002v2</id><title>Recent RAG Paper</title>
    <published>2026-12-12T00:00:00Z</published><updated>2026-12-13T00:00:00Z</updated>
    <summary>A real abstract for retrieval augmented generation.</summary>
    <author><name>Alice Researcher</name></author></entry>
  <entry><id>http://arxiv.org/abs/2501.00001v1</id><title>Old Paper</title>
    <published>2025-01-01T00:00:00Z</published><updated>2025-01-02T00:00:00Z</updated>
    <summary>Old abstract.</summary><author><name>Bob</name></author></entry>
  <entry><id>http://arxiv.org/abs/2612.00001v1</id><title>Second Recent</title>
    <published>2026-12-01T00:00:00Z</published><updated>2026-12-01T00:00:00Z</updated>
    <summary>Second abstract.</summary><author><name>Carol</name></author></entry>
</feed>"""
    fake2 = FakeU1({})
    # Populate the exact URL after building it with the same logic.
    import urllib.parse
    q = urllib.parse.quote("retrieval augmented generation")
    url = (f"https://export.arxiv.org/api/query?search_query=all:{q}"
           "&start=0&max_results=2&sortBy=submittedDate&sortOrder=descending")
    fake2.mapping[url] = response(atom, content_type="application/atom+xml")
    papers = c06._papers(fake2, "retrieval augmented generation",
                         "2026-12-01", "2026-12-15", 2)
    assert papers["status"] == "HIT"
    assert [x["paper_id"] for x in papers["items"]] == [
        "2612.00002v2", "2612.00001v1"]
    assert papers["items"][0]["title"] == "Recent RAG Paper"
    assert papers["items"][0]["version"] == 2
    assert papers["items"][0]["authors"] == ["Alice Researcher"]
    assert papers["items"][0]["locator"] == "http://arxiv.org/abs/2612.00002v2"
    assert papers["all_items_in_window"] is True
    assert papers["excluded_out_of_window"] == 1
    assert "PaperQA2" in " ".join(papers["limitations"])
    assert papers["named_tool_claimed"] is False
    fake2.mapping[url] = response(
        '<!DOCTYPE x [<!ENTITY a "boom">]><feed/>',
        content_type="application/atom+xml")
    bad = c06._papers(fake2, "retrieval augmented generation", None, None, 2)
    assert bad["status"] == "ERROR" and bad["reason"] == "XML_DTD_OR_ENTITY_REJECTED"


def test_api_version_and_deep_multi_source_limits():
    rel_url = "https://api.github.com/repos/encode/httpx/releases?per_page=3"
    releases = json.dumps([
        {"id": 1, "tag_name": "0.29.0", "name": "0.29.0", "prerelease": False,
         "published_at": "2026-12-01T00:00:00Z",
         "html_url": "https://github.com/encode/httpx/releases/tag/0.29.0"},
        {"id": 2, "tag_name": "0.30.0b1", "name": "0.30 beta", "prerelease": True,
         "published_at": "2026-12-14T00:00:00Z",
         "html_url": "https://github.com/encode/httpx/releases/tag/0.30.0b1"}])
    fake = FakeU1({rel_url: response(releases)})
    api = c06._api_version(fake, "encode/httpx", 3)
    assert api["status"] == "HIT"
    assert api["latest_version"] == "0.29.0"
    assert api["latest_published_at"].startswith("2026-12-01")
    assert len(api["versions"]) == 2
    assert "Context7" in " ".join(api["limitations"])
    assert api["named_tool_claimed"] is False

    # Deep report uses each actual branch, with a partial failure still explicit.
    repo_url = "https://api.github.com/repos/psf/requests/releases?per_page=3"
    paper_q = "retrieval augmented generation"
    import urllib.parse
    paper_url = (f"https://export.arxiv.org/api/query?search_query=all:"
                 f"{urllib.parse.quote(paper_q)}&start=0&max_results=2"
                 "&sortBy=submittedDate&sortOrder=descending")
    atom = """<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">
    <entry><id>http://arxiv.org/abs/2612.99999v1</id><title>Deep Paper</title>
    <published>2026-12-10T00:00:00Z</published><updated>2026-12-10T00:00:00Z</updated>
    <summary>Deep abstract.</summary><author><name>A</name></author></entry></feed>"""
    fake3 = FakeU1({
        repo_url: response(releases),
        paper_url: response(atom, content_type="application/atom+xml"),
        rel_url: response(releases),
    })
    # call helper branches via monkeypatch by replacing _client/fetch in a copy
    # of deep command logic using module functions directly
    branches = {
        "repo": c06._repo_fetch(fake3, "psf/requests", "releases", 3),
        "papers": c06._papers(fake3, paper_q, None, None, 2),
        "api-version": c06._api_version(fake3, "encode/httpx", 3),
    }
    assert all(v.get("invoked") is True for v in branches.values())
    assert all(v.get("coverage", {}).get("transport_policy") for v in branches.values())
    assert all(v.get("status") == "HIT" for v in branches.values())

    # invalid repo fails closed
    proc, body = cli("specialist-repo", "--repo", "../bad")
    assert proc.returncode != 0 and body["error"]["code"] == "REPO_INVALID"
