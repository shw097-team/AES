import hashlib
import json
from pathlib import Path

import pytest

from aes.p2 import u1 as U
from aes.r21 import evaluation as ev
from aes.r21.common import R21Error, seal

WORKSPACE = Path(__file__).resolve().parents[2]
CKRS = WORKSPACE / "AES-CKRS"


class _Resp:
    def __init__(self, status=200, body=b"ok", url="https://example.test/ok", headers=None):
        self.status = status
        self._body = body
        self._url = url
        self.headers = headers or {"content-type": "text/plain"}

    def read(self, n=-1):
        return self._body if n < 0 else self._body[:n]

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _public_resolver(host, port):
    return [(2, 1, 6, "", ("93.184.216.34", 443))]


def test_bridge_acknowledged_without_fake_u1_hit(monkeypatch):
    if CKRS.is_dir():
        ch = U.bridge_channel_decision(CKRS)
        assert ch["configured"] is True and ch["bridge_acknowledged"] is True
        assert ch["u1_hit_claimed"] is False
        assert ch["bridge_kind"] == "LOCAL_CKRS_BRIDGE"
    missing = U.bridge_channel_decision(WORKSPACE / "missing-ckrs")
    assert missing["configured"] is False and missing["partial"] is True
    # Wrapping a bridge receipt never mutates the base sealed receipt.
    base = seal({"kind": "AES_R21_CKRS_BRIDGE_RECEIPT", "ok": True,
                 "channel_status": "CONFIGURED", "claim_ceiling": "TEST_ENV_ONLY"})
    base_digest = base["digest"]
    monkeypatch.setattr(ev, "validate_ledger_via_ckrs", lambda *a, **k: base)
    wrapped = U.validate_ledger_bridge("ledger.json")
    assert wrapped["receipt_digest"]
    assert wrapped["base_receipt"]["digest"] == base_digest
    assert wrapped["u1_hit_claimed"] is False


def test_safe_get_only_fetcher_negative_matrix(tmp_path):
    opened = {}

    def opener(req, timeout, pinned_ip):
        opened.update({"method": req.get_method(), "headers": dict(req.headers),
                       "pinned": pinned_ip, "timeout": timeout})
        return _Resp()

    fetcher = U.SafeHttpGetFetcher(
        allowed_hosts=["example.test"], max_bytes=1024, timeout_s=5,
        resolver=_public_resolver, opener=opener)
    store = U.PersistentEvidenceStore(tmp_path / "store")
    ok = fetcher.fetch("https://example.test/ok", store=store, ref_id="u1-1")
    assert ok["ok"] is True and ok["method"] == "GET"
    assert opened["pinned"] == "93.184.216.34"
    assert opened["method"] == "GET"
    assert "Authorization" not in opened["headers"] and "Cookie" not in opened["headers"]
    assert ok["u1_hit_claimed"] is False and ok["credentials_sent"] is False
    assert ok["request_sent"] is True
    assert ok["outgoing_header_names"] == []
    assert ok["operator_fed"] is False
    assert ok["raw_receipt_sha256"]
    assert ok["evidence_ref"]["sha256"] == hashlib.sha256(b"ok").hexdigest()
    assert store.resolve("u1-1")["resolved"] is True
    # Host allowlist exact only.
    assert fetcher.fetch("https://evil.test/ok")["error_code"] == "HOST_NOT_IN_ALLOWLIST"
    # HTTPS only.
    assert fetcher.fetch("http://example.test/ok")["error_code"] == "SCHEME_NOT_ALLOWED_HTTPS_ONLY"
    # URL userinfo and credential headers refused.
    assert fetcher.fetch("https://u:p@example.test/ok")["error_code"] == "URL_CREDENTIALS_FORBIDDEN"
    with pytest.raises(U.U1FetchError) as exc:
        fetcher.fetch("https://example.test/ok", headers={"Authorization": "Bearer x"})
    assert exc.value.code == "CREDENTIAL_HEADERS_FORBIDDEN"
    # Alternate credential-bearing header names and arbitrary non-allowlisted
    # headers are refused before any request is constructed.
    for hname in ("X-Auth-Token", "Api-Key", "Private-Token", "Proxy-Authorization"):
        with pytest.raises(U.U1FetchError) as he:
            fetcher.fetch("https://example.test/ok", headers={hname: "value"})
        assert he.value.code == "CREDENTIAL_HEADERS_FORBIDDEN"
    with pytest.raises(U.U1FetchError) as ue:
        fetcher.fetch("https://example.test/ok", headers={"X-Custom": "value"})
    assert ue.value.code == "UNSAFE_HEADER_FORBIDDEN"
    # URL query credentials are rejected too.
    for qname in ("access_token", "api_key", "X-Amz-Signature", "token"):
        r = fetcher.fetch(f"https://example.test/ok?{qname}=abc")
        assert r["ok"] is False and r["error_code"] == "QUERY_CREDENTIALS_FORBIDDEN"
    # Safe allowlisted headers still work and are reported verbatim.
    safe = fetcher.fetch("https://example.test/ok", headers={"Accept": "text/plain"})
    assert safe["ok"] is True and safe["credentials_sent"] is False
    assert safe["outgoing_header_names"] == ["accept"]
    # SSRF private/loopback/link-local/metadata blocked.
    for ip in ("127.0.0.1", "10.0.0.1", "169.254.169.254", "::1"):
        f = U.SafeHttpGetFetcher(
            allowed_hosts=["example.test"], max_bytes=1024, timeout_s=5,
            resolver=lambda h, p, ip=ip: [(2, 1, 6, "", (ip, 443))],
            opener=opener)
        r = f.fetch("https://example.test/ok")
        assert r["ok"] is False and r["error_code"] == "SSRF_PRIVATE_OR_LOCAL_IP_BLOCKED"
    # Localhost blocked even if allowlisted.
    lh = U.SafeHttpGetFetcher(
        allowed_hosts=["localhost"], resolver=_public_resolver, opener=opener)
    assert lh.fetch("https://localhost/ok")["error_code"] == "SSRF_PRIVATE_OR_LOCAL_HOST"
    # Non-443 ports are rejected before DNS/opener.
    assert fetcher.fetch("https://example.test:8443/ok")["error_code"] == "PORT_NOT_ALLOWED"
    # The production fetcher has no test-only private-network bypass switch.
    with pytest.raises(TypeError):
        U.SafeHttpGetFetcher(
            allowed_hosts=["example.test"], allow_private_networks_for_test=True)  # type: ignore[call-arg]
    # ip.is_global is enforced in addition to explicit private/loopback checks.
    for ip in ("100.64.0.1", "192.0.2.1", "fc00::1", "fe80::1"):
        f = U.SafeHttpGetFetcher(
            allowed_hosts=["example.test"],
            resolver=lambda h, p, ip=ip: [(2, 1, 6, "", (ip, 443))],
            opener=opener)
        r = f.fetch("https://example.test/ok")
        assert r["ok"] is False and r["error_code"] == "SSRF_PRIVATE_OR_LOCAL_IP_BLOCKED"
    # Redirect status blocked and never followed.
    redir = U.SafeHttpGetFetcher(
        allowed_hosts=["example.test"], resolver=_public_resolver,
        opener=lambda req, t, ip: _Resp(status=302, headers={"location": "https://evil.test"}))
    assert redir.fetch("https://example.test/ok")["error_code"] == "REDIRECT_BLOCKED"
    # Size cap and timeout guard.
    big = U.SafeHttpGetFetcher(
        allowed_hosts=["example.test"], max_bytes=4, resolver=_public_resolver,
        opener=lambda req, t, ip: _Resp(body=b"12345"))
    assert big.fetch("https://example.test/ok")["error_code"] == "RESPONSE_TOO_LARGE"
    with pytest.raises(U.U1FetchError) as exc2:
        U.SafeHttpGetFetcher(allowed_hosts=["example.test"], timeout_s=31)
    assert exc2.value.code == "TIMEOUT_INVALID"
    with pytest.raises(U.U1FetchError) as exc3:
        U.SafeHttpGetFetcher(allowed_hosts=["example.test"], max_bytes=256 * 1024 + 1)
    assert exc3.value.code == "MAX_BYTES_INVALID"
    slow = U.SafeHttpGetFetcher(
        allowed_hosts=["example.test"], resolver=_public_resolver, timeout_s=1,
        opener=lambda req, t, ip: (_ for _ in ()).throw(TimeoutError("timed out")))
    assert slow.fetch("https://example.test/ok")["error_code"] == "TIMEOUT"


def test_persistent_store_metrics_and_receipt_ledger(tmp_path):
    root = tmp_path / "evidence"
    s1 = U.PersistentEvidenceStore(root)
    body = b"same-body-bytes" * 10
    a = s1.store_new(body, ref_id="a", operator_fed=False)
    b = s1.store_new(body, ref_id="b", operator_fed=True)
    assert a["dropped_duplicate"] is False and b["dropped_duplicate"] is True
    # Re-open persisted store: dedupe and ref resolution survive process boundary.
    s2 = U.PersistentEvidenceStore(root)
    assert s2.resolve("a")["resolved"] is True and s2.resolve("b")["resolved"] is True
    c = s2.store_new(body, ref_id="c", operator_fed=False)
    assert c["dropped_duplicate"] is True
    metrics = s2.metrics()
    for k in ("evidence_file_count", "evidence_duplication_ratio",
              "operator_fed_ratio", "refs_unresolved"):
        assert k in metrics
    # Directory metrics with explicit duplication definition and operator ratio.
    d = tmp_path / "dir"
    d.mkdir()
    (d / "one.txt").write_bytes(b"x" * 100)
    (d / "two.txt").write_bytes(b"x" * 100)
    (d / "operator-fed-manifest.json").write_text(
        json.dumps({"files": {"one.txt": True, "two.txt": False}}), encoding="utf-8")
    dm = U.measure_evidence_directory(d)
    assert dm["file_count"] == 2
    assert dm["duplicate_extra_bytes"] == 100
    assert dm["duplication_ratio"] == round(100 / 200, 6)
    assert dm["operator_fed_ratio"] == round(1 / 2, 6)
    # Hash-chained receipt ledger detects tamper.
    ledger = U.U1ReceiptLedger(tmp_path / "receipts.jsonl")
    r1 = {"ok": True, "url": "https://example.test/a", "body_sha256": "1" * 64}
    r2 = {"ok": True, "url": "https://example.test/b", "body_sha256": "2" * 64}
    ledger.append(r1)
    ledger.append(r2)
    assert ledger.verify_chain()["ok"] is True
    lines = ledger.path.read_text(encoding="utf-8").splitlines()
    row = json.loads(lines[0])
    row["receipt"]["url"] = "https://tampered.test"
    lines[0] = json.dumps(row)
    ledger.path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert ledger.verify_chain()["ok"] is False
