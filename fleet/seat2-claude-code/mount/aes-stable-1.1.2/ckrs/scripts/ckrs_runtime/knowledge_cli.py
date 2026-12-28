"""Product CLI entrypoints for the canonical CKRS knowledge_v1 runtime.

Production consumers:
* ``knowledge-v1`` — direct RAW/STRUCTURE/ACL/EvidenceSpan/retrieval path
  (optionally backed by the append-only persistent store journal);
* ``knowledge`` — subcommands query / inspect / validate-ledger / validate-aikd
  / evidence-span;
* top-level ``validate-ledger`` and ``evidence-span`` aliases.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from . import __version__ as runtime_version
from . import knowledge_v1 as kv
from .core import CliError, read_file_checked, sha256_bytes, write_json_atomic


KNOWLEDGE_V1_PATH = Path(kv.__file__).resolve()
CLAIM_CEILING = "TEST_ENV_ONLY"
VERIFICATION_SCOPE = "STRUCTURAL_DECLARED_QUOTE_BOUND_NOT_SEMANTIC_TRUTH"


class JsonParser(argparse.ArgumentParser):
    def error(self, message):
        raise CliError("BAD_ARGUMENTS", message, 2)


def _runtime_sha() -> str:
    return sha256_bytes(KNOWLEDGE_V1_PATH.read_bytes())


def _envelope(ok: bool, **fields: Any) -> dict:
    body = {
        "ok": bool(ok),
        "schema_version": 1,
        "runtime_module_version": str(runtime_version),
        "runtime_module_sha256": _runtime_sha(),
        "semantic_pass": False,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "verification_scope": VERIFICATION_SCOPE,
    }
    body.update(fields)
    return body


def _open_store(store_dir: str | None, store_id: str = "ckrs-cli"):
    try:
        return kv.KnowledgeStore(store_id, store_dir=store_dir), None
    except kv.KnowledgeStoreError as exc:
        return None, exc


def _read_json_checked(path: str, code: str) -> tuple[Any, Path]:
    data, resolved, _truncated = read_file_checked(path)
    try:
        value = json.loads(data.decode("utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise CliError(code, f"{resolved} 不是有效 JSON：{exc}", 2) from exc
    return value, Path(resolved)


def _load_corpus(corpus_path: str, *, store_dir: str | None = None,
                 store_id: str | None = None):
    corpus, _resolved = _read_json_checked(corpus_path, "INVALID_CORPUS_JSON")
    if not isinstance(corpus, dict) or not isinstance(corpus.get("records"), list):
        raise CliError("INVALID_CORPUS_SHAPE",
                       "corpus 必須為 {store_id?, records[]}", 2)
    sid = store_id or str(corpus.get("store_id") or "ckrs-cli")
    store, err = _open_store(store_dir, sid)
    if err is not None:
        raise CliError(err.code, err.message, 2)
    assert store is not None
    load_receipts: list[dict] = []
    for idx, rec in enumerate(corpus["records"]):
        if not isinstance(rec, dict):
            raise CliError("INVALID_CORPUS_RECORD", f"records[{idx}] 不是物件", 2)
        source_id = rec.get("source_id")
        content = rec.get("content")
        if content is None:
            content = rec.get("text", "")
        raw_r = store.add_raw(
            source_id, content,
            locator=rec.get("locator") or "",
            version=rec.get("version") or "",
            acl=rec.get("acl"),
            consumer=rec.get("consumer") or "",
            retrieval_route=(rec.get("retrieval_route")
                             or "LOCAL_IN_PROCESS_LEXICAL"),
            source_kind=rec.get("source_kind") or "raw",
        )
        load_receipts.append({
            "operation": "add_raw", "source_id": source_id,
            "decision": raw_r.get("decision"),
            "error_code": raw_r.get("error_code"),
            "status": raw_r.get("status"),
        })
        if raw_r.get("decision") != "ALLOW":
            return store, load_receipts, False
        spans = rec.get("structure_spans")
        if spans is None:
            spans = rec.get("spans")
        if spans:
            st_r = store.add_structure(source_id, spans)
            load_receipts.append({
                "operation": "add_structure", "source_id": source_id,
                "decision": st_r.get("decision"),
                "error_code": st_r.get("error_code"),
            })
            if st_r.get("decision") != "ALLOW":
                return store, load_receipts, False
        semantic_views = rec.get("semantic_views") or rec.get("semantics") or []
        if not isinstance(semantic_views, list):
            raise CliError("INVALID_CORPUS_RECORD",
                           f"records[{idx}].semantic_views 必須為陣列", 2)
        for sv in semantic_views:
            if not isinstance(sv, dict):
                raise CliError("INVALID_CORPUS_RECORD",
                               f"records[{idx}].semantic_views 內元素必須為物件", 2)
            sem_r = store.add_semantic(
                source_id,
                content=sv.get("content") or "",
                evidence_spans=sv.get("evidence_spans"),
                consumer=sv.get("consumer") or rec.get("consumer") or "",
                derived_kind=(sv.get("derived_kind")
                              or sv.get("kind") or "summary"),
                acl=sv.get("acl"),
            )
            load_receipts.append({
                "operation": "add_semantic", "source_id": source_id,
                "decision": sem_r.get("decision"),
                "error_code": sem_r.get("error_code"),
            })
            if sem_r.get("decision") != "ALLOW":
                return store, load_receipts, False
    return store, load_receipts, True


def cmd_knowledge_v1(args: list[str], ctx: dict) -> tuple[dict, int]:
    del ctx
    parser = JsonParser(prog="ckrs knowledge-v1", add_help=False)
    parser.add_argument("--raw", required=True)
    parser.add_argument("--source-id", required=True)
    parser.add_argument("--locator", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--acl", action="append", required=True)
    parser.add_argument("--consumer", required=True)
    parser.add_argument("--span-start", type=int)
    parser.add_argument("--span-end", type=int)
    parser.add_argument("--query")
    parser.add_argument("--principal")
    parser.add_argument("--group", action="append", default=[])
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--store-dir")
    parser.add_argument("--out")
    ns = parser.parse_args(args)

    data, resolved, truncated = read_file_checked(ns.raw)
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CliError("INVALID_RAW_ENCODING",
                       f"{resolved} 不是 UTF-8：{exc}", 2) from exc

    store, err = _open_store(ns.store_dir, "ckrs-cli")
    if err is not None:
        raise CliError(err.code, err.message, 2)
    assert store is not None
    raw_receipt = store.add_raw(
        ns.source_id, text, locator=ns.locator, version=ns.version,
        acl=ns.acl, consumer=ns.consumer,
        retrieval_route="LOCAL_IN_PROCESS_LEXICAL",
    )
    receipt: dict = {
        "ok": raw_receipt.get("decision") == "ALLOW",
        "kind": "KnowledgeV1CLIReceipt",
        "schema_version": 1,
        "runtime_module_version": str(runtime_version),
        "runtime_module_sha256": _runtime_sha(),
        "source": {
            "resolved": str(resolved),
            "truncated": truncated,
            "consumer": ns.consumer,
        },
        "raw": raw_receipt,
        "append_only": store.append_only,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "semantic_pass": False,
        "verification_scope": VERIFICATION_SCOPE,
    }
    if ns.span_start is not None or ns.span_end is not None:
        if ns.span_start is None or ns.span_end is None:
            raise CliError("BAD_ARGUMENTS", "--span-start/--span-end 必須成對", 2)
        try:
            span = kv.span_from_lines(
                text, ns.span_start, ns.span_end,
                locator=f"{ns.locator}:{ns.span_start}-{ns.span_end}",
            )
        except ValueError as exc:
            raise CliError("SPAN_RANGE_INVALID", str(exc), 2) from exc
        receipt["structure"] = store.add_structure(ns.source_id, [span])
        receipt["ok"] = (
            receipt["ok"]
            and receipt["structure"].get("decision") == "ALLOW")
    if ns.query:
        if not ns.principal:
            raise CliError("BAD_ARGUMENTS", "--query 需要 --principal", 2)
        receipt["retrieval"] = store.retrieve(
            ns.query, principal=ns.principal, groups=ns.group,
            top_k=ns.top_k,
        )
        receipt["ok"] = (
            receipt["ok"]
            and receipt["retrieval"].get("decision") == "ALLOW")
    receipt["journal"] = (store.journal_info()
                          if store.append_only else None)
    if ns.out:
        write_json_atomic(ns.out, receipt)
        receipt["out"] = ns.out
    return receipt, (0 if receipt["ok"] else 1)


# ---------------------------------------------------------------- knowledge
def _cmd_knowledge_query(args: list[str]) -> tuple[dict, int]:
    parser = JsonParser(prog="ckrs knowledge query", add_help=False)
    parser.add_argument("--corpus")
    parser.add_argument("--store-dir")
    parser.add_argument("--store-id")
    parser.add_argument("--query", required=True)
    parser.add_argument("--principal", required=True)
    parser.add_argument("--groups", action="append", default=[])
    parser.add_argument("--group", action="append", default=[])
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--include-derived", action="store_true")
    parser.add_argument("--out")
    ns = parser.parse_args(args)
    if not ns.corpus and not ns.store_dir:
        raise CliError("BAD_ARGUMENTS", "query 需要 --corpus 或 --store-dir", 2)
    load_receipts: list[dict] = []
    loaded_ok = True
    if ns.corpus:
        store, load_receipts, loaded_ok = _load_corpus(
            ns.corpus, store_dir=ns.store_dir, store_id=ns.store_id)
    else:
        store, err = _open_store(ns.store_dir, ns.store_id or "ckrs-cli")
        if err is not None:
            raise CliError(err.code, err.message, 2)
        assert store is not None
    groups = list(ns.groups) + list(ns.group)
    retrieval = store.retrieve(
        ns.query, principal=ns.principal, groups=groups,
        top_k=ns.top_k, include_derived=ns.include_derived,
    )
    ok = (loaded_ok and retrieval.get("decision") == "ALLOW"
          and retrieval.get("semantic_pass") is False)
    body = _envelope(
        ok, kind="KnowledgeCLIReceipt", command="knowledge query",
        receipt=retrieval, results=retrieval.get("results", []),
        load_receipts=load_receipts,
        journal=(store.journal_info() if store.append_only else None),
    )
    if ns.out:
        write_json_atomic(ns.out, body)
    return body, (0 if ok else 1)


def _cmd_knowledge_inspect(args: list[str]) -> tuple[dict, int]:
    parser = JsonParser(prog="ckrs knowledge inspect", add_help=False)
    parser.add_argument("--corpus")
    parser.add_argument("--store-dir")
    parser.add_argument("--store-id")
    parser.add_argument("--source-id")
    parser.add_argument("--out")
    ns = parser.parse_args(args)
    if not ns.corpus and not ns.store_dir:
        raise CliError("BAD_ARGUMENTS", "inspect 需要 --corpus 或 --store-dir", 2)
    load_receipts: list[dict] = []
    loaded_ok = True
    if ns.corpus:
        store, load_receipts, loaded_ok = _load_corpus(
            ns.corpus, store_dir=ns.store_dir, store_id=ns.store_id)
    else:
        store, err = _open_store(ns.store_dir, ns.store_id or "ckrs-cli")
        if err is not None:
            raise CliError(err.code, err.message, 2)
        assert store is not None
    if ns.source_id:
        receipt = store.inspect_record(ns.source_id)
    else:
        receipt = store.list_records()
    ok = (loaded_ok and receipt.get("decision") == "ALLOW"
          and receipt.get("semantic_pass") is False)
    body = _envelope(
        ok, kind="KnowledgeCLIReceipt", command="knowledge inspect",
        receipt=receipt, load_receipts=load_receipts,
        journal=(store.journal_info() if store.append_only else None),
    )
    if ns.out:
        write_json_atomic(ns.out, body)
    return body, (0 if ok else 1)


def _dispatch_validate_ledger(artifact: Any, *, raw_root: str | None,
                              expected_count: int = 242) -> dict:
    if isinstance(artifact, list):
        return kv.validate_semantic_ledger(
            artifact, expected_count=expected_count)
    if isinstance(artifact, dict):
        has_intent_shape = any(
            key in artifact for key in
            ("anchors", "atoms", "projections", "evidence_spans", "spans",
             "quote_spans", "intent_spans"))
        kind_text = str(artifact.get("kind") or "").lower()
        if has_intent_shape or "intent" in kind_text:
            return kv.validate_intent_ledger(artifact, raw_root=raw_root)
        return kv.validate_semantic_ledger(
            artifact, expected_count=expected_count)
    return kv.validate_intent_ledger(artifact, raw_root=raw_root)


def _cmd_validate_ledger(args: list[str]) -> tuple[dict, int]:
    parser = JsonParser(prog="ckrs knowledge validate-ledger", add_help=False)
    parser.add_argument("--artifact")
    parser.add_argument("--ledger")
    parser.add_argument("--raw-root")
    parser.add_argument("--expected-count", type=int, default=242)
    parser.add_argument("--out")
    ns = parser.parse_args(args)
    target = ns.artifact or ns.ledger
    if not target:
        raise CliError("BAD_ARGUMENTS", "validate-ledger 需要 --artifact 或 --ledger", 2)
    artifact, _resolved = _read_json_checked(target, "INVALID_LEDGER_JSON")
    receipt = _dispatch_validate_ledger(
        artifact, raw_root=ns.raw_root, expected_count=ns.expected_count)
    ok = (receipt.get("decision") == "ALLOW"
          and receipt.get("semantic_pass") is False
          and receipt.get("host_authenticity_verified") is False)
    body = _envelope(
        ok, kind="KnowledgeCLIReceipt", command="knowledge validate-ledger",
        receipt=receipt, decision=receipt.get("decision"),
        errors=receipt.get("errors", []),
        semantic_review=receipt.get("semantic_review"),
    )
    if ns.out:
        write_json_atomic(ns.out, body)
    return body, (0 if ok else 1)


def _cmd_validate_aikd(args: list[str]) -> tuple[dict, int]:
    parser = JsonParser(prog="ckrs knowledge validate-aikd", add_help=False)
    parser.add_argument("--artifact", required=True)
    parser.add_argument("--expected-req", type=int, default=45)
    parser.add_argument("--expected-drifts", type=int, default=32)
    parser.add_argument("--expected-members", type=int, default=114)
    parser.add_argument("--out")
    ns = parser.parse_args(args)
    artifact, _resolved = _read_json_checked(ns.artifact, "INVALID_AIKD_JSON")
    receipt = kv.validate_aikd_obligations(
        artifact, expected_req=ns.expected_req,
        expected_drifts=ns.expected_drifts,
        expected_members=ns.expected_members,
    )
    ok = (receipt.get("decision") == "ALLOW"
          and receipt.get("semantic_pass") is False)
    body = _envelope(
        ok, kind="KnowledgeCLIReceipt", command="knowledge validate-aikd",
        receipt=receipt, decision=receipt.get("decision"),
        errors=receipt.get("errors", []),
    )
    if ns.out:
        write_json_atomic(ns.out, body)
    return body, (0 if ok else 1)


def _cmd_evidence_span(args: list[str]) -> tuple[dict, int]:
    parser = JsonParser(prog="ckrs knowledge evidence-span", add_help=False)
    parser.add_argument("--ledger")
    parser.add_argument("--artifact")
    parser.add_argument("--raw-root")
    parser.add_argument("--raw-file")
    parser.add_argument("--raw")
    parser.add_argument("--quote")
    parser.add_argument("--sha256")
    parser.add_argument("--locator")
    parser.add_argument("--start-line", type=int)
    parser.add_argument("--end-line", type=int)
    parser.add_argument("--out")
    ns = parser.parse_args(args)
    target = ns.ledger or ns.artifact
    if target:
        artifact, _resolved = _read_json_checked(target, "INVALID_LEDGER_JSON")
        if isinstance(artifact, list):
            artifact = {"spans": artifact}
        receipt = kv.validate_intent_ledger(artifact, raw_root=ns.raw_root)
    else:
        raw_file = ns.raw_file or ns.raw
        if not raw_file or not ns.quote:
            raise CliError(
                "BAD_ARGUMENTS",
                "evidence-span 需要 --ledger/--artifact 或 --raw-file + --quote", 2)
        data, resolved, _truncated = read_file_checked(raw_file)
        span: dict[str, Any] = {"quote": ns.quote}
        if ns.sha256:
            span["sha256"] = ns.sha256
        if ns.locator:
            span["locator"] = ns.locator
        if ns.start_line is not None:
            span["start_line"] = ns.start_line
        if ns.end_line is not None:
            span["end_line"] = ns.end_line
        span.setdefault("path", str(Path(resolved).name))
        receipt = kv.verify_evidence_span(data, span, label="evidence-span")
    ok = (receipt.get("decision") == "ALLOW"
          and receipt.get("semantic_pass") is False
          and receipt.get("host_authenticity_verified") is False)
    body = _envelope(
        ok, kind="KnowledgeCLIReceipt", command="knowledge evidence-span",
        receipt=receipt, decision=receipt.get("decision"),
        errors=receipt.get("errors", []),
        semantic_review=receipt.get("semantic_review"),
    )
    if ns.out:
        write_json_atomic(ns.out, body)
    return body, (0 if ok else 1)


def cmd_knowledge(args: list[str], ctx: dict) -> tuple[dict, int]:
    del ctx
    if not args:
        raise CliError(
            "BAD_ARGUMENTS",
            "knowledge 需要子命令：query|inspect|validate-ledger|validate-aikd|evidence-span", 2)
    sub = args[0]
    rest = args[1:]
    if sub == "query":
        return _cmd_knowledge_query(rest)
    if sub == "inspect":
        return _cmd_knowledge_inspect(rest)
    if sub == "validate-ledger":
        return _cmd_validate_ledger(rest)
    if sub == "validate-aikd":
        return _cmd_validate_aikd(rest)
    if sub == "evidence-span":
        return _cmd_evidence_span(rest)
    raise CliError("UNKNOWN_COMMAND", f"未知 knowledge 子命令：{sub}", 2)


def cmd_validate_ledger(args: list[str], ctx: dict) -> tuple[dict, int]:
    del ctx
    return _cmd_validate_ledger(args)


def cmd_evidence_span(args: list[str], ctx: dict) -> tuple[dict, int]:
    del ctx
    return _cmd_evidence_span(args)


def register(api) -> None:
    api.command(
        "knowledge-v1", cmd_knowledge_v1,
        "canonical KnowledgeStore RAW/STRUCTURE/ACL/EvidenceSpan/retrieval 實跑入口",
    )
    api.command(
        "knowledge", cmd_knowledge,
        "canonical knowledge_v1 production CLI：query/inspect/validate-ledger/validate-aikd/evidence-span",
    )
    api.command(
        "validate-ledger", cmd_validate_ledger,
        "validate semantic ledger 或 PA intent ledger JSON contract（raw-byte quote/span/sha）",
    )
    api.command(
        "evidence-span", cmd_evidence_span,
        "verify EvidenceSpan-compatible quote/locator/span/sha against raw bytes or ledger",
    )
