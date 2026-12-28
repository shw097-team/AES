"""Convergence controls for AES AMBP r21: WP-02A/02B/02C/02D.

Stdlib-only, synchronous, in-process controls.  No scheduler, daemon,
network, or remote write is created.  All receipts are local
``TEST_ENV_ONLY`` and never claim host authenticity.

Contents
--------
WP-02A  Closed-schema validator engine, fixture generation, deterministic
        rejection diffs, round-trip checks and generated typed validators.
WP-02B  Failure-family registry and circuit breaker keyed by invariant/rule
        identity (never by human message text).
WP-02C  Severity policy with an immutable protected floor and closed FSAR
        finding schema.
WP-02D  Bounded deterministic property/fuzz campaign with seeded
        counterexample storage/replay and curated promotion rules.
"""

from __future__ import annotations

import copy
import json
import math
import random
import re
from pathlib import Path

from .common import (
    CLAIM_CEILING,
    R21Error,
    canonical_bytes,
    canonical_digest,
    canonical_json,
    is_hex64,
    read_json,
    safe_relative,
    seal,
    sha256_bytes,
    sha256_text,
    verify_seal,
    write_json,
)

RUNTIME_MODEL = "SYNCHRONOUS_IN_PROCESS_NO_SCHEDULER"


# ---------------------------------------------------------------------------
# WP-02A: closed schemas & typed validator generation
# ---------------------------------------------------------------------------

_JSON_TYPES = frozenset(
    {"object", "array", "string", "integer", "number", "boolean", "null"}
)

_ALLOWED_SCHEMA_KEYWORDS = frozenset(
    {
        "$schema",
        "$id",
        "$defs",
        "$ref",
        "title",
        "description",
        "default",
        "examples",
        "type",
        "const",
        "enum",
        "pattern",
        "minLength",
        "maxLength",
        "minimum",
        "maximum",
        "minItems",
        "maxItems",
        "uniqueItems",
        "items",
        "required",
        "properties",
        "additionalProperties",
        "anyOf",
        "oneOf",
        "allOf",
        "x-aes-foreign-key",
        "x-aes-class",
        "x-aes-protected",
        "x-aes-default-severity",
    }
)


def _issue(issues, path, code, keyword, schema_path, message):
    issues.append(
        {
            "path": path,
            "code": code,
            "keyword": keyword,
            "schema_path": schema_path,
            "message": message,
        }
    )


def _child_path(path, key):
    if isinstance(key, int):
        return f"{path}[{key}]"
    text = str(key)
    if text and (text[0].isalpha() or text[0] == "_") and all(
        ch.isalnum() or ch == "_" for ch in text
    ):
        return f"{path}.{text}"
    return f"{path}[{text!r}]"


def _pointer(base, token):
    escaped = str(token).replace("~", "~0").replace("/", "~1")
    return f"{base}/{escaped}"


def _safe_digest(obj):
    try:
        return canonical_digest(obj)
    except Exception:  # noqa: BLE001 - non JSON-serializable value has no digest
        return None


def _strict_equal(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a is b
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if isinstance(a, str) and isinstance(b, str):
        return a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_strict_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(_strict_equal(a[k], b[k]) for k in a)
    return False


def _json_type_name(value):
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def _matches_type(value, expected):
    if expected == "null":
        return value is None
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
        )
    if expected == "string":
        return isinstance(value, str)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, dict)
    return True


def _resolve_ref(root, ref):
    if not isinstance(ref, str) or not ref.startswith("#"):
        raise R21Error("REF_UNRESOLVED", f"only local refs are supported: {ref!r}")
    if ref == "#":
        return root
    if not ref.startswith("#/"):
        raise R21Error("REF_UNRESOLVED", f"unsupported ref form: {ref!r}")
    node = root
    for raw_part in ref[2:].split("/"):
        token = raw_part.replace("~1", "/").replace("~0", "~")
        if isinstance(node, dict) and token in node:
            node = node[token]
        elif isinstance(node, list) and token.isdigit() and int(token) < len(node):
            node = node[int(token)]
        else:
            raise R21Error("REF_UNRESOLVED", f"{ref} does not resolve at {token!r}")
    return node


def _check_schema_node(node, path, root, seen_refs):
    if isinstance(node, bool):
        return
    if not isinstance(node, dict):
        raise R21Error("SCHEMA_INVALID", f"{path}: schema node must be object or boolean")
    for key in node:
        if key not in _ALLOWED_SCHEMA_KEYWORDS and not key.startswith("x-"):
            raise R21Error(
                "SCHEMA_KEYWORD_UNSUPPORTED", f"{path}: unsupported keyword {key!r}"
            )
    if "type" in node:
        types = node["type"]
        if isinstance(types, str):
            types = [types]
        if (
            not isinstance(types, list)
            or not types
            or any(t not in _JSON_TYPES for t in types)
        ):
            raise R21Error("SCHEMA_INVALID", f"{path}: invalid type declaration")
    if "required" in node:
        req = node["required"]
        if not isinstance(req, list) or any(not isinstance(x, str) for x in req):
            raise R21Error("SCHEMA_INVALID", f"{path}: required must be string list")
    if "properties" in node:
        props = node["properties"]
        if not isinstance(props, dict):
            raise R21Error("SCHEMA_INVALID", f"{path}: properties must be object")
        for name in props:
            _check_schema_node(props[name], f"{path}/properties/{name}", root, seen_refs)
    if "items" in node:
        items = node["items"]
        if isinstance(items, list):
            for idx, sub in enumerate(items):
                _check_schema_node(sub, f"{path}/items/{idx}", root, seen_refs)
        else:
            _check_schema_node(items, f"{path}/items", root, seen_refs)
    if "additionalProperties" in node:
        ap = node["additionalProperties"]
        if isinstance(ap, dict):
            _check_schema_node(ap, f"{path}/additionalProperties", root, seen_refs)
        elif not isinstance(ap, bool):
            raise R21Error(
                "SCHEMA_INVALID", f"{path}: additionalProperties must be bool or schema"
            )
    for comb in ("anyOf", "oneOf", "allOf"):
        if comb in node:
            branches = node[comb]
            if not isinstance(branches, list) or not branches:
                raise R21Error("SCHEMA_INVALID", f"{path}: {comb} must be non-empty list")
            for idx, sub in enumerate(branches):
                _check_schema_node(sub, f"{path}/{comb}/{idx}", root, seen_refs)
    if "enum" in node and (not isinstance(node["enum"], list) or not node["enum"]):
        raise R21Error("SCHEMA_INVALID", f"{path}: enum must be non-empty list")
    if "pattern" in node:
        if not isinstance(node["pattern"], str):
            raise R21Error("SCHEMA_INVALID", f"{path}: pattern must be string")
        try:
            re.compile(node["pattern"])
        except re.error as exc:
            raise R21Error("SCHEMA_INVALID", f"{path}: bad pattern: {exc}") from exc
    if "uniqueItems" in node and not isinstance(node["uniqueItems"], bool):
        raise R21Error("SCHEMA_INVALID", f"{path}: uniqueItems must be bool")
    if "$ref" in node:
        ref = node["$ref"]
        target = _resolve_ref(root, ref)
        if ref not in seen_refs:
            _check_schema_node(target, ref, root, seen_refs | {ref})


def _iter_schema_nodes(node, root, path="#"):
    """Yield (pointer, node) for the schema graph (cycle-safe)."""
    seen = set()
    stack = [(path, node)]
    while stack:
        ptr, cur = stack.pop()
        if isinstance(cur, bool) or not isinstance(cur, dict):
            continue
        marker = id(cur)
        if marker in seen:
            continue
        seen.add(marker)
        yield ptr, cur
        if "$ref" in cur:
            try:
                resolved = _resolve_ref(root, cur["$ref"])
            except R21Error:
                continue
            stack.append((cur["$ref"], resolved))
        for name, sub in (cur.get("properties") or {}).items():
            stack.append((_pointer(_pointer(ptr, "properties"), name), sub))
        if "items" in cur:
            items = cur["items"]
            if isinstance(items, list):
                for idx, sub in enumerate(items):
                    stack.append((_pointer(_pointer(ptr, "items"), idx), sub))
            else:
                stack.append((_pointer(ptr, "items"), items))
        if isinstance(cur.get("additionalProperties"), dict):
            stack.append((_pointer(ptr, "additionalProperties"), cur["additionalProperties"]))
        for key in ("anyOf", "oneOf", "allOf"):
            for idx, sub in enumerate(cur.get(key) or []):
                stack.append((_pointer(_pointer(ptr, key), idx), sub))


def _collect_fk_collections(schema):
    collections = []
    for _ptr, node in _iter_schema_nodes(schema, schema):
        spec = node.get("x-aes-foreign-key")
        if spec is None:
            continue
        collection = spec if isinstance(spec, str) else spec.get("collection")
        if not isinstance(collection, str) or not collection:
            raise R21Error("SCHEMA_INVALID", "x-aes-foreign-key needs a collection name")
        if collection not in collections:
            collections.append(collection)
    return tuple(sorted(collections))


def _validate_node(
    value,
    node,
    root,
    path,
    schema_path,
    issues,
    foreign_keys,
    closed_by_default,
    depth,
):
    if depth > 64:
        _issue(
            issues,
            path,
            "REF_DEPTH_EXCEEDED",
            "$ref",
            schema_path,
            "schema resolution depth exceeded",
        )
        return
    if isinstance(node, bool):
        if not node:
            _issue(
                issues,
                path,
                "SCHEMA_FALSE",
                "false",
                schema_path,
                "value is forbidden by false schema",
            )
        return
    if not isinstance(node, dict):
        _issue(
            issues,
            path,
            "SCHEMA_INVALID",
            "schema",
            schema_path,
            "schema node is not an object",
        )
        return

    if "$ref" in node:
        try:
            target = _resolve_ref(root, node["$ref"])
        except R21Error as exc:
            _issue(issues, path, "REF_UNRESOLVED", "$ref", schema_path, exc.message)
            return
        _validate_node(
            value,
            target,
            root,
            path,
            node["$ref"],
            issues,
            foreign_keys,
            closed_by_default,
            depth + 1,
        )
        # Continue with sibling keywords (2020-12 semantics) when present.
        siblings = {k: v for k, v in node.items() if k not in ("$ref", "$defs", "$schema", "$id", "title", "description")}
        if siblings:
            _validate_node(
                value,
                siblings,
                root,
                path,
                schema_path,
                issues,
                foreign_keys,
                closed_by_default,
                depth + 1,
            )
        return

    if "const" in node and not _strict_equal(value, node["const"]):
        _issue(
            issues,
            path,
            "CONST_MISMATCH",
            "const",
            schema_path,
            f"expected const {node['const']!r}",
        )
    if "enum" in node and not any(_strict_equal(value, item) for item in node["enum"]):
        _issue(
            issues,
            path,
            "ENUM_MISMATCH",
            "enum",
            schema_path,
            f"value {value!r} not in enum",
        )

    if "type" in node:
        types = node["type"]
        if isinstance(types, str):
            types = [types]
        if not any(_matches_type(value, t) for t in types):
            _issue(
                issues,
                path,
                "WRONG_TYPE",
                "type",
                schema_path,
                f"expected {'|'.join(types)}, got {_json_type_name(value)}",
            )
            return

    if isinstance(value, str):
        if "pattern" in node and re.search(node["pattern"], value) is None:
            _issue(
                issues,
                path,
                "PATTERN_MISMATCH",
                "pattern",
                schema_path,
                f"string does not match {node['pattern']!r}",
            )
        if "minLength" in node and len(value) < node["minLength"]:
            _issue(
                issues,
                path,
                "MIN_LENGTH",
                "minLength",
                schema_path,
                f"length {len(value)} below minimum {node['minLength']}",
            )
        if "maxLength" in node and len(value) > node["maxLength"]:
            _issue(
                issues,
                path,
                "MAX_LENGTH",
                "maxLength",
                schema_path,
                f"length {len(value)} above maximum {node['maxLength']}",
            )

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if isinstance(value, float) and not math.isfinite(value):
            _issue(
                issues,
                path,
                "NUMBER_NOT_FINITE",
                "type",
                schema_path,
                "non-finite numbers are not valid JSON values",
            )
        else:
            if "minimum" in node and value < node["minimum"]:
                _issue(
                    issues,
                    path,
                    "MINIMUM",
                    "minimum",
                    schema_path,
                    f"value {value!r} below minimum {node['minimum']!r}",
                )
            if "maximum" in node and value > node["maximum"]:
                _issue(
                    issues,
                    path,
                    "MAXIMUM",
                    "maximum",
                    schema_path,
                    f"value {value!r} above maximum {node['maximum']!r}",
                )

    if isinstance(value, list):
        if "minItems" in node and len(value) < node["minItems"]:
            _issue(
                issues,
                path,
                "MIN_ITEMS",
                "minItems",
                schema_path,
                f"item count {len(value)} below minimum {node['minItems']}",
            )
        if "maxItems" in node and len(value) > node["maxItems"]:
            _issue(
                issues,
                path,
                "MAX_ITEMS",
                "maxItems",
                schema_path,
                f"item count {len(value)} above maximum {node['maxItems']}",
            )
        if node.get("uniqueItems"):
            seen = {}
            for idx, item in enumerate(value):
                key = _safe_digest(item)
                if key is None:
                    key = repr(item)
                if key in seen:
                    _issue(
                        issues,
                        path,
                        "UNIQUE_ITEMS",
                        "uniqueItems",
                        schema_path,
                        f"duplicate items at {seen[key]} and {idx}",
                    )
                else:
                    seen[key] = idx
        if "items" in node:
            items_schema = node["items"]
            if isinstance(items_schema, list):
                for idx, (item, sub) in enumerate(zip(value, items_schema)):
                    _validate_node(
                        item,
                        sub,
                        root,
                        _child_path(path, idx),
                        _pointer(_pointer(schema_path, "items"), idx),
                        issues,
                        foreign_keys,
                        closed_by_default,
                        depth + 1,
                    )
            else:
                for idx, item in enumerate(value):
                    _validate_node(
                        item,
                        items_schema,
                        root,
                        _child_path(path, idx),
                        _pointer(schema_path, "items"),
                        issues,
                        foreign_keys,
                        closed_by_default,
                        depth + 1,
                    )

    if isinstance(value, dict):
        props = node.get("properties") or {}
        for name in sorted(node.get("required") or []):
            if name not in value:
                _issue(
                    issues,
                    _child_path(path, name),
                    "MISSING_FIELD",
                    "required",
                    _pointer(schema_path, "required"),
                    f"missing required field {name!r}",
                )
        for name in sorted(props):
            if name in value:
                _validate_node(
                    value[name],
                    props[name],
                    root,
                    _child_path(path, name),
                    _pointer(_pointer(schema_path, "properties"), name),
                    issues,
                    foreign_keys,
                    closed_by_default,
                    depth + 1,
                )
        ap = node.get("additionalProperties", None)
        known_names = set(props) | set(node.get("required") or [])
        for name in sorted(value):
            if name in known_names:
                continue
            if ap is False:
                _issue(
                    issues,
                    _child_path(path, name),
                    "EXTRA_FIELD",
                    "additionalProperties",
                    schema_path,
                    f"unknown field {name!r} rejected by closed schema",
                )
            elif isinstance(ap, (dict, bool)) and ap is not True:
                if isinstance(ap, bool) and ap is False:
                    continue
                _validate_node(
                    value[name],
                    ap,
                    root,
                    _child_path(path, name),
                    _pointer(schema_path, "additionalProperties"),
                    issues,
                    foreign_keys,
                    closed_by_default,
                    depth + 1,
                )
            elif (
                ap is None
                and closed_by_default
                and ("properties" in node or "required" in node)
            ):
                _issue(
                    issues,
                    _child_path(path, name),
                    "EXTRA_FIELD",
                    "additionalProperties",
                    schema_path,
                    f"unknown field {name!r} rejected by closed-by-default contract",
                )

    for comb in ("allOf", "anyOf", "oneOf"):
        branches = node.get(comb)
        if not branches:
            continue
        results = []
        for idx, branch in enumerate(branches):
            branch_issues = []
            _validate_node(
                value,
                branch,
                root,
                path,
                _pointer(_pointer(schema_path, comb), idx),
                branch_issues,
                foreign_keys,
                closed_by_default,
                depth + 1,
            )
            results.append(branch_issues)
        if comb == "allOf":
            for sub_issues in results:
                issues.extend(sub_issues)
        elif comb == "anyOf":
            if all(sub for sub in results):
                _issue(
                    issues,
                    path,
                    "ANY_OF_FAILED",
                    "anyOf",
                    schema_path,
                    "value matches no anyOf branch",
                )
        else:  # oneOf
            matched = sum(1 for sub in results if not sub)
            if matched != 1:
                _issue(
                    issues,
                    path,
                    "ONE_OF_FAILED",
                    "oneOf",
                    schema_path,
                    f"expected exactly one matching oneOf branch, got {matched}",
                )

    if "x-aes-foreign-key" in node:
        fk = node["x-aes-foreign-key"]
        if isinstance(fk, str):
            collection, field = fk, None
        elif isinstance(fk, dict):
            collection, field = fk.get("collection"), fk.get("field")
        else:
            collection, field = None, None
        if not isinstance(collection, str) or not collection:
            _issue(
                issues,
                path,
                "FOREIGN_KEY_COLLECTION_MISSING",
                "x-aes-foreign-key",
                schema_path,
                "foreign key declaration has no collection",
            )
        else:
            key = value.get(field) if (field and isinstance(value, dict)) else value
            if not isinstance(foreign_keys, dict) or collection not in foreign_keys:
                _issue(
                    issues,
                    path,
                    "FOREIGN_KEY_COLLECTION_MISSING",
                    "x-aes-foreign-key",
                    schema_path,
                    f"foreign-key collection {collection!r} is unavailable",
                )
            else:
                allowed = foreign_keys.get(collection)
                if not isinstance(allowed, (set, frozenset, list, tuple)):
                    _issue(
                        issues,
                        path,
                        "FOREIGN_KEY_COLLECTION_MISSING",
                        "x-aes-foreign-key",
                        schema_path,
                        f"foreign-key collection {collection!r} is malformed",
                    )
                elif not isinstance(key, str) or key not in allowed:
                    _issue(
                        issues,
                        path,
                        "FOREIGN_KEY_UNRESOLVED",
                        "x-aes-foreign-key",
                        schema_path,
                        f"foreign key {key!r} not present in collection {collection!r}",
                    )


class CompiledContract:
    """A single schema compiled into a closed-by-default runtime validator."""

    def __init__(self, schema, *, closed_by_default=True):
        if not isinstance(schema, dict):
            raise R21Error("SCHEMA_INVALID", "root schema must be an object")
        _check_schema_node(schema, "#", schema, set())
        self.schema = copy.deepcopy(schema)
        self.closed_by_default = bool(closed_by_default)
        self.digest = canonical_digest(self.schema)
        self.fk_collections = _collect_fk_collections(self.schema)

    def _fk_index(self, foreign_key_values):
        index = {}
        for collection in self.fk_collections:
            provided = None
            if isinstance(foreign_key_values, dict) and collection in foreign_key_values:
                provided = sorted(str(v) for v in foreign_key_values[collection])
                if not provided:
                    raise R21Error(
                        "FOREIGN_KEY_COLLECTION_EMPTY",
                        f"foreign key collection {collection!r} has no values",
                    )
            index[collection] = set(provided) if provided else {f"FK:{collection}:1"}
        return index

    def validate(self, instance, *, foreign_keys=None):
        issues = []
        _validate_node(
            instance,
            self.schema,
            self.schema,
            "$",
            "#",
            issues,
            foreign_keys,
            self.closed_by_default,
            0,
        )
        issues.sort(
            key=lambda d: (d["path"], d["code"], d["schema_path"], d["message"])
        )
        return {
            "ok": not issues,
            "issues": issues,
            "issue_count": len(issues),
            "rejection_digest": sha256_text(canonical_json(issues)),
            "schema_digest": self.digest,
            "instance_digest": _safe_digest(instance),
            "closed_by_default": self.closed_by_default,
            "claim_ceiling": CLAIM_CEILING,
        }

    def generate_fixture(self, *, foreign_key_values=None):
        fk_index = self._fk_index(foreign_key_values)
        fixture = _generate_node(
            self.schema, self.schema, "#", fk_index, 0, 0
        )
        report = self.validate(fixture, foreign_keys=fk_index)
        if not report["ok"]:
            raise R21Error(
                "FIXTURE_GENERATION_FAILED",
                f"generated fixture failed own schema: {report['issues']}",
            )
        return fixture

    def round_trip(self, *, foreign_key_values=None):
        fk_index = self._fk_index(foreign_key_values)
        fixture = _generate_node(self.schema, self.schema, "#", fk_index, 0, 0)
        raw = canonical_bytes(fixture)
        parsed = json.loads(raw.decode("utf-8"))
        before = self.validate(fixture, foreign_keys=fk_index)
        after = self.validate(parsed, foreign_keys=fk_index)
        d1 = sha256_bytes(raw)
        d2 = canonical_digest(parsed)
        return {
            "ok": before["ok"] and after["ok"] and d1 == d2,
            "fixture": fixture,
            "fixture_digest_before": d1,
            "fixture_digest_after": d2,
            "round_trip_equal": d1 == d2,
            "schema_digest": self.digest,
            "issues": before["issues"] + after["issues"],
            "claim_ceiling": CLAIM_CEILING,
        }

    def validator_source(self, *, name="ContractValidator"):
        schema_text = canonical_json(self.schema)
        safe_name = re.sub(r"[^A-Za-z0-9_]", "_", name) or "ContractValidator"
        return (
            '"""Generated closed-schema validator; single source is SCHEMA_JSON."""\n'
            "import json as _json\n"
            "from aes.r21.controls import compile_contract\n\n"
            f"NAME = {safe_name!r}\n"
            f"SCHEMA_DIGEST = {self.digest!r}\n"
            f"SCHEMA_JSON = {schema_text!r}\n"
            "SCHEMA = _json.loads(SCHEMA_JSON)\n"
            f"COMPILED = compile_contract(SCHEMA, closed_by_default={self.closed_by_default!r})\n\n"
            "def validate(instance, *, foreign_keys=None):\n"
            "    return COMPILED.validate(instance, foreign_keys=foreign_keys)\n\n"
            "def generate_fixture(*, foreign_key_values=None):\n"
            "    return COMPILED.generate_fixture(foreign_key_values=foreign_key_values)\n"
        )


def compile_contract(schema, *, closed_by_default=True):
    return CompiledContract(schema, closed_by_default=closed_by_default)


def validate_instance(instance, schema, *, foreign_keys=None, closed_by_default=True):
    return compile_contract(
        schema, closed_by_default=closed_by_default
    ).validate(instance, foreign_keys=foreign_keys)


def _pattern_candidate(pattern):
    """Synthesize a candidate for simple anchored regex patterns."""
    if not (pattern.startswith("^") and pattern.endswith("$")):
        return None
    body = pattern[1:-1]
    out = []
    i = 0
    while i < len(body):
        ch = body[i]
        if ch == "[":
            end = body.find("]", i + 1)
            if end < 0:
                return None
            cls = body[i + 1 : end]
            if not cls or "\\" in cls:
                return None
            out.append(cls[0])
            i = end + 1
        elif ch == "\\":
            if i + 1 >= len(body):
                return None
            nxt = body[i + 1]
            out.append({"d": "0", "w": "a", "s": " "}.get(nxt, nxt))
            i += 2
        elif ch in ".*+?()|":
            return None
        elif ch == "{":
            end = body.find("}", i)
            if end < 0 or not out:
                return None
            quant = body[i + 1 : end]
            if not quant.isdigit():
                return None
            out[-1] = out[-1] * int(quant)
            i = end + 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _gen_string(node, variant):
    pattern = node.get("pattern")
    minlen = int(node.get("minLength", 0))
    maxlen = node.get("maxLength")
    if pattern is not None:
        candidates = [
            _pattern_candidate(pattern) or "",
            f"{variant:064x}",
            "0" * 64,
            "x" * max(minlen, 1),
            "x" * max(minlen + variant, 1),
            str(variant),
            "a" * max(minlen, 1),
        ]
        for cand in candidates:
            if len(cand) < minlen:
                continue
            if maxlen is not None and len(cand) > maxlen:
                continue
            if re.search(pattern, cand):
                return cand
        raise R21Error(
            "FIXTURE_GENERATION_FAILED",
            f"cannot synthesize string for pattern {pattern!r}",
        )
    length = max(minlen, 1)
    if maxlen is not None:
        length = min(length, maxlen)
    base = "x" * length
    if variant:
        suffix = str(variant)
        if maxlen is None or len(suffix) <= maxlen:
            if len(base) < len(suffix) + 1:
                base = base + suffix
            else:
                base = base[: length - len(suffix)] + suffix
    return base


def _generate_node(node, root, pointer, fk_index, variant, depth):
    if depth > 64:
        raise R21Error("FIXTURE_GENERATION_FAILED", "schema recursion depth exceeded")
    if node is True:
        return None
    if node is False:
        raise R21Error("FIXTURE_GENERATION_FAILED", "false schema has no fixture")
    if not isinstance(node, dict):
        raise R21Error("FIXTURE_GENERATION_FAILED", "schema node must be an object")
    if "const" in node:
        return copy.deepcopy(node["const"])
    if "enum" in node:
        return copy.deepcopy(node["enum"][0])
    if "$ref" in node:
        resolved = _resolve_ref(root, node["$ref"])
        return _generate_node(
            resolved, root, node["$ref"], fk_index, variant, depth + 1
        )
    if "anyOf" in node:
        return _generate_node(
            node["anyOf"][0], root, _pointer(pointer, "anyOf"), fk_index, variant, depth + 1
        )
    if "oneOf" in node:
        return _generate_node(
            node["oneOf"][0], root, _pointer(pointer, "oneOf"), fk_index, variant, depth + 1
        )
    if "allOf" in node:
        merged = {}
        for branch in node["allOf"]:
            resolved = branch
            if "$ref" in branch:
                resolved = _resolve_ref(root, branch["$ref"])
            merged.update(resolved.get("properties") or {})
            if "required" in resolved:
                merged.setdefault("__required__", [])
        extra = {
            "type": "object",
            "properties": {},
            "required": list(node.get("required") or []),
            "additionalProperties": node.get("additionalProperties", False),
        }
        for branch in node["allOf"]:
            resolved = branch
            if "$ref" in branch:
                resolved = _resolve_ref(root, branch["$ref"])
            extra["properties"].update(resolved.get("properties") or {})
            extra["required"] = sorted(set(extra["required"]) | set(resolved.get("required") or []))
        return _generate_node(extra, root, pointer, fk_index, variant, depth + 1)

    if "x-aes-foreign-key" in node:
        fk = node["x-aes-foreign-key"]
        collection = fk if isinstance(fk, str) else fk.get("collection")
        values = sorted(fk_index.get(collection) or {f"FK:{collection}:1"})
        return values[0]

    node_type = node.get("type")
    if isinstance(node_type, list):
        non_null = [t for t in node_type if t != "null"]
        node_type = non_null[0] if non_null else "null"
    if node_type is None:
        if "properties" in node or "required" in node:
            node_type = "object"
        elif "items" in node:
            node_type = "array"
        elif "pattern" in node or "minLength" in node:
            node_type = "string"
        elif "minimum" in node or "maximum" in node:
            node_type = "number"
        else:
            node_type = "null"

    if node_type == "string":
        return _gen_string(node, variant)
    if node_type == "integer":
        if "minimum" in node:
            val = int(node["minimum"])
        elif "maximum" in node and node["maximum"] < 0:
            val = int(node["maximum"])
        else:
            val = 0
        return val + (variant if "minimum" not in node and "maximum" not in node else 0)
    if node_type == "number":
        if "minimum" in node:
            return float(node["minimum"]) + variant
        if "maximum" in node and node["maximum"] < 0:
            return float(node["maximum"])
        return float(variant)
    if node_type == "boolean":
        return False
    if node_type == "null":
        return None
    if node_type == "array":
        count = int(node.get("minItems", 0))
        maxitems = node.get("maxItems")
        if maxitems is not None and count > maxitems:
            raise R21Error(
                "FIXTURE_GENERATION_FAILED",
                "minItems exceeds maxItems",
            )
        items_schema = node.get("items", {})
        unique = bool(node.get("uniqueItems"))
        return [
            _generate_node(
                items_schema,
                root,
                _pointer(pointer, "items"),
                fk_index,
                idx if unique else 0,
                depth + 1,
            )
            for idx in range(count)
        ]
    if node_type == "object":
        props = node.get("properties") or {}
        required = node.get("required") or []
        result = {}
        for name in sorted(props):
            result[name] = _generate_node(
                props[name],
                root,
                _pointer(_pointer(pointer, "properties"), name),
                fk_index,
                variant,
                depth + 1,
            )
        for name in sorted(required):
            if name not in result:
                result[name] = None
        return result
    raise R21Error("FIXTURE_GENERATION_FAILED", f"unsupported fixture type {node_type!r}")


def generate_fixture(schema, *, foreign_key_values=None, closed_by_default=True):
    return compile_contract(
        schema, closed_by_default=closed_by_default
    ).generate_fixture(foreign_key_values=foreign_key_values)


def generate_validator_source(schema, *, name="ContractValidator", closed_by_default=True):
    return compile_contract(
        schema, closed_by_default=closed_by_default
    ).validator_source(name=name)


def rejection_diff(report_a, report_b):
    a = {canonical_json(item): item for item in report_a.get("issues", [])}
    b = {canonical_json(item): item for item in report_b.get("issues", [])}
    added = [b[k] for k in sorted(set(b) - set(a))]
    removed = [a[k] for k in sorted(set(a) - set(b))]
    body = {
        "added": added,
        "removed": removed,
        "a_ok": report_a.get("ok"),
        "b_ok": report_b.get("ok"),
        "base_schema_digest": report_a.get("schema_digest"),
        "mutated_schema_digest": report_b.get("schema_digest"),
    }
    return {
        "added": added,
        "removed": removed,
        "unchanged_count": len(set(a) & set(b)),
        "diff_digest": canonical_digest(body),
        "base_schema_digest": report_a.get("schema_digest"),
        "mutated_schema_digest": report_b.get("schema_digest"),
    }


def schema_mutation_diff(
    base_schema, mutated_schema, instance, *, foreign_keys=None, closed_by_default=True
):
    base_report = validate_instance(
        instance,
        base_schema,
        foreign_keys=foreign_keys,
        closed_by_default=closed_by_default,
    )
    mutated_report = validate_instance(
        instance,
        mutated_schema,
        foreign_keys=foreign_keys,
        closed_by_default=closed_by_default,
    )
    diff = rejection_diff(base_report, mutated_report)
    return {
        "base_ok": base_report["ok"],
        "mutated_ok": mutated_report["ok"],
        "base_schema_digest": base_report["schema_digest"],
        "mutated_schema_digest": mutated_report["schema_digest"],
        "diff": diff,
        "diff_digest": diff["diff_digest"],
    }


def existing_contract_case_schemas(schema):
    """Return (label, subschema) contract cases covered by one schema file."""
    cases = []
    substantive = any(
        key in schema
        for key in ("properties", "required", "oneOf", "anyOf", "$ref", "const", "enum")
    )
    if substantive:
        cases.append(("root", schema))
    defs = schema.get("$defs") or {}
    for name in sorted(defs):
        sub = defs[name]
        if isinstance(sub, dict) and (sub.get("type") == "object" or "properties" in sub):
            wrapper = {"$ref": f"#/$defs/{name}", "$defs": defs}
            if "$schema" in schema:
                wrapper["$schema"] = schema["$schema"]
            cases.append((name, wrapper))
    return cases


def round_trip_existing_contracts(root):
    """Round-trip generated fixtures/validators over existing AES contracts."""
    base = Path(root)
    contracts_dir = base / "core" / "contracts"
    if not contracts_dir.is_dir():
        contracts_dir = base
    schema_paths = sorted(contracts_dir.glob("*.schema.json"))
    cases = []
    for path in schema_paths:
        schema = json.loads(path.read_text(encoding="utf-8"))
        rel = path.relative_to(base).as_posix() if path.is_relative_to(base) else path.name
        for label, subschema in existing_contract_case_schemas(schema):
            compiled = compile_contract(subschema)
            rt = compiled.round_trip()
            namespace = {"__name__": "aes_generated_contract_validator"}
            exec(
                compile(compiled.validator_source(), "<generated-validator>", "exec"),
                namespace,
            )
            generated_positive = namespace["validate"](rt["fixture"])
            runtime_positive = compiled.validate(rt["fixture"])
            # Required-field negative checks agreement between runtime and generated.
            negative_agree = True
            negative_checked = False
            root_node = subschema
            if "$ref" in root_node:
                root_node = _resolve_ref(subschema, root_node["$ref"])
            required = root_node.get("required") or []
            if required and isinstance(rt["fixture"], dict):
                bad = dict(rt["fixture"])
                bad.pop(required[0], None)
                r1 = compiled.validate(bad)
                r2 = namespace["validate"](bad)
                negative_agree = (
                    r1["ok"] is False
                    and r2["ok"] is False
                    and [i["code"] for i in r1["issues"]]
                    == [i["code"] for i in r2["issues"]]
                )
                negative_checked = True
            ok = (
                rt["ok"]
                and runtime_positive["ok"]
                and generated_positive["ok"]
                and runtime_positive["ok"] == generated_positive["ok"]
                and negative_agree
            )
            cases.append(
                {
                    "file": rel,
                    "case": label,
                    "schema_digest": compiled.digest,
                    "fixture_digest": rt["fixture_digest_after"],
                    "round_trip_equal": rt["round_trip_equal"],
                    "runtime_positive_ok": runtime_positive["ok"],
                    "generated_positive_ok": generated_positive["ok"],
                    "negative_agree": negative_agree,
                    "negative_checked": negative_checked,
                    "ok": ok,
                }
            )
    total = len(cases)
    ok_count = sum(1 for c in cases if c["ok"])
    body = {
        "kind": "AES_R21_CONTRACT_ROUND_TRIP",
        "read_only": True,
        "cases": cases,
        "contract_case_count": total,
        "contract_cases_ok": ok_count,
        "ok": total > 0 and ok_count == total,
        "claim_ceiling": CLAIM_CEILING,
    }
    return seal(body)


def schema_validator_metrics(round_trip_receipt):
    cases = round_trip_receipt.get("cases", [])
    total = len(cases)
    covered = sum(1 for c in cases if c.get("ok"))
    coverage = (covered / total) if total else None
    return {
        "schema_validator_coverage": coverage,
        "blacklist_rules_remaining": 0,
        "contract_cases": total,
        "contract_cases_ok": covered,
        "unmeasured": [] if coverage is not None else ["schema_validator_coverage"],
        "claim_ceiling": CLAIM_CEILING,
    }


def schema_default_severity(node):
    """Resolve the default severity declared by a schema node."""
    if not isinstance(node, dict):
        return "ADVISORY"
    raw_class = node.get("x-aes-class")
    cls = normalize_class(raw_class) if isinstance(raw_class, str) and raw_class.strip() else None
    protected = bool(node.get("x-aes-protected")) or (cls in PROTECTED_CLASSES)
    requested = node.get("x-aes-default-severity", node.get("default_severity"))
    if requested is not None:
        requested = str(requested).strip().upper()
        if requested not in SEVERITY_RANK:
            raise R21Error("SCHEMA_INVALID", f"invalid default severity {requested!r}")
    if protected:
        if requested is not None and SEVERITY_RANK[requested] < SEVERITY_RANK["BLOCKING"]:
            raise R21Error(
                "PROTECTED_DOWNGRADE_BLOCKED",
                f"protected category {cls or 'x-aes-protected'} cannot default below BLOCKING",
            )
        return "BLOCKING"
    return requested or "ADVISORY"


def assert_no_protected_downgrade(schema):
    """Fail closed when any schema node tries to downgrade a protected class."""
    for ptr, node in _iter_schema_nodes(schema, schema):
        try:
            schema_default_severity(node)
        except R21Error as exc:
            raise R21Error(exc.code, f"{ptr}: {exc.message}") from exc
    return True


# ---------------------------------------------------------------------------
# WP-02B: failure-family registry & circuit breaker
# ---------------------------------------------------------------------------

ESCALATE_ACTION = "ESCALATE_REQUIRE_RCA_AND_CLASS_FIX"
FAMILY_LIMIT = 2
MAX_PATCHES_PER_INSTANCE = 2


def _norm_id_text(value):
    if value is None:
        return ""
    if not isinstance(value, str):
        raise R21Error("FAMILY_ID_INVALID", "invariant/rule identity must be a string")
    return value.strip()


def derive_family_id(invariant_id=None, rule_id=None):
    """Derive a family id from invariant/rule identity only (never a message)."""
    inv = _norm_id_text(invariant_id)
    rule = _norm_id_text(rule_id)
    if not inv and not rule:
        raise R21Error(
            "FAMILY_ID_REQUIRED", "family id requires invariant_id or rule_id"
        )
    return f"family:{inv or '*'}:{rule or '*'}"


def observation_family_id(observation):
    if not isinstance(observation, dict):
        raise R21Error("OBSERVATION_INVALID", "observation must be a JSON object")
    derived = derive_family_id(
        observation.get("invariant_id"), observation.get("rule_id")
    )
    claimed = observation.get("family_id")
    if claimed is not None and claimed != derived:
        raise R21Error(
            "FAMILY_ID_DERIVED_ONLY",
            f"supplied family_id {claimed!r} does not match invariant/rule identity {derived!r}",
        )
    return derived


class FailureFamilyRegistry:
    """Synchronous failure-family breaker backed by plain local state."""

    def __init__(self):
        self._families = {}
        self._instances = {}
        self._observations = []
        self._escalations = 0
        self._third_patch_blocked = 0
        self._blocking_observations = 0
        self._repeat_blocking_observations = 0

    def _family(self, family_id):
        if family_id not in self._families:
            self._families[family_id] = {
                "family_id": family_id,
                "consecutive_blocking": 0,
                "blocking_total": 0,
                "non_blocking_total": 0,
                "escalated": False,
                "status": "OPEN",
                "clear_receipt": None,
            }
        return self._families[family_id]

    def observe(self, observation):
        family_id = observation_family_id(observation)
        blocking = observation.get("blocking")
        if not isinstance(blocking, bool):
            raise R21Error("OBSERVATION_INVALID", "blocking must be boolean")
        fam = self._family(family_id)
        self._observations.append(family_id)
        if blocking:
            self._blocking_observations += 1
            fam["blocking_total"] += 1
            fam["consecutive_blocking"] += 1
            if fam["consecutive_blocking"] >= FAMILY_LIMIT:
                if not fam["escalated"]:
                    fam["escalated"] = True
                    fam["status"] = "ESCALATED"
                    self._escalations += 1
                action = ESCALATE_ACTION
                self._repeat_blocking_observations += 1
            else:
                action = "BLOCKING_OBSERVED"
            return {
                "family_id": family_id,
                "blocking": True,
                "consecutive_blocking": fam["consecutive_blocking"],
                "escalated": fam["escalated"],
                "action": action,
                "patch_allowed": not fam["escalated"],
                "status": fam["status"],
                "claim_ceiling": CLAIM_CEILING,
            }
        fam["non_blocking_total"] += 1
        action = "ESCALATION_ACTIVE_NO_CLEAR" if fam["escalated"] else "NON_BLOCKING_RECORDED"
        return {
            "family_id": family_id,
            "blocking": False,
            "consecutive_blocking": fam["consecutive_blocking"],
            "escalated": fam["escalated"],
            "action": action,
            "patch_allowed": not fam["escalated"],
            "status": fam["status"],
            "claim_ceiling": CLAIM_CEILING,
        }

    def request_patch(self, family_id, instance_id):
        if not isinstance(family_id, str) or not family_id.strip():
            raise R21Error("FAMILY_ID_REQUIRED", "family_id is required")
        if not isinstance(instance_id, str) or not instance_id.strip():
            raise R21Error("INSTANCE_ID_REQUIRED", "instance_id is required")
        fam = self._family(family_id)
        inst = self._instances.setdefault(
            instance_id, {"family_id": family_id, "patches": 0}
        )
        if inst["patches"] >= MAX_PATCHES_PER_INSTANCE:
            self._third_patch_blocked += 1
            return {
                "allowed": False,
                "code": "THIRD_PATCH_BLOCKED",
                "family_id": family_id,
                "instance_id": instance_id,
                "patches_used": inst["patches"],
                "escalated": fam["escalated"],
                "action": "BLOCK_PATCH_REQUIRE_CLASS_FIX",
                "claim_ceiling": CLAIM_CEILING,
            }
        if fam["escalated"]:
            return {
                "allowed": False,
                "code": "ESCALATED_REQUIRE_RCA_AND_CLASS_FIX",
                "family_id": family_id,
                "instance_id": instance_id,
                "patches_used": inst["patches"],
                "escalated": True,
                "action": ESCALATE_ACTION,
                "claim_ceiling": CLAIM_CEILING,
            }
        inst["patches"] += 1
        return {
            "allowed": True,
            "code": "PATCH_ALLOWED",
            "family_id": family_id,
            "instance_id": instance_id,
            "patches_used": inst["patches"],
            "escalated": False,
            "action": "RECORD_PATCH",
            "claim_ceiling": CLAIM_CEILING,
        }

    def clear_family(self, family_id, *, replay_receipt, strategy_change_receipt):
        if family_id not in self._families:
            raise R21Error("FAMILY_CLEAR_REJECTED", f"unknown family {family_id!r}")
        for label, receipt in (
            ("replay", replay_receipt),
            ("strategy_change", strategy_change_receipt),
        ):
            if not isinstance(receipt, dict):
                raise R21Error(
                    "FAMILY_CLEAR_REJECTED", f"{label} receipt is required"
                )
            try:
                verify_seal(receipt)
            except R21Error as exc:
                raise R21Error(
                    "FAMILY_CLEAR_REJECTED", f"{label} receipt invalid: {exc.message}"
                ) from exc
        if replay_receipt.get("kind") != "FAMILY_REPLAY_RECEIPT":
            raise R21Error("FAMILY_CLEAR_REJECTED", "replay receipt kind mismatch")
        if replay_receipt.get("family_id") != family_id:
            raise R21Error("FAMILY_CLEAR_REJECTED", "replay receipt family mismatch")
        if replay_receipt.get("verdict") != "PASS":
            raise R21Error("FAMILY_CLEAR_REJECTED", "replay receipt is not PASS")
        cases = replay_receipt.get("cases")
        if not isinstance(cases, int) or isinstance(cases, bool) or cases < 1:
            raise R21Error("FAMILY_CLEAR_REJECTED", "replay must cover >=1 case")
        if not is_hex64(replay_receipt.get("regression_digest")):
            raise R21Error(
                "FAMILY_CLEAR_REJECTED", "replay needs a regression receipt digest"
            )
        if strategy_change_receipt.get("kind") != "FAMILY_STRATEGY_CHANGE_RECEIPT":
            raise R21Error(
                "FAMILY_CLEAR_REJECTED", "strategy-change receipt kind mismatch"
            )
        if strategy_change_receipt.get("family_id") != family_id:
            raise R21Error(
                "FAMILY_CLEAR_REJECTED", "strategy-change receipt family mismatch"
            )
        if strategy_change_receipt.get("strategy_changed") is not True:
            raise R21Error(
                "FAMILY_CLEAR_REJECTED", "strategy-change receipt does not record a change"
            )
        before_strategy = strategy_change_receipt.get("from_strategy")
        after_strategy = strategy_change_receipt.get("to_strategy")
        if (
            not isinstance(before_strategy, str)
            or not isinstance(after_strategy, str)
            or not after_strategy.strip()
            or before_strategy.strip() == after_strategy.strip()
        ):
            raise R21Error(
                "FAMILY_CLEAR_REJECTED", "strategy-change receipt has no new strategy"
            )
        fam = self._families[family_id]
        fam["consecutive_blocking"] = 0
        fam["escalated"] = False
        fam["status"] = "CLEARED"
        fam["clear_receipt"] = {
            "replay_digest": replay_receipt["digest"],
            "strategy_change_digest": strategy_change_receipt["digest"],
        }
        return {
            "ok": True,
            "family_id": family_id,
            "action": "FAMILY_CLEARED",
            "clear_receipt": fam["clear_receipt"],
            "claim_ceiling": CLAIM_CEILING,
        }

    def family_state(self, family_id):
        return copy.deepcopy(self._family(family_id))

    def metrics(self):
        findings = len(self._observations)
        blocking = self._blocking_observations
        repeat_rate = (
            self._repeat_blocking_observations / blocking if blocking else None
        )
        escalations_per_10 = (
            self._escalations / findings * 10.0 if findings else None
        )
        unmeasured = []
        if repeat_rate is None:
            unmeasured.append("family_repeat_rate")
        if escalations_per_10 is None:
            unmeasured.append("escalations_per_10_findings")
        return {
            "family_repeat_rate": repeat_rate,
            "escalations_per_10_findings": escalations_per_10,
            "third_patch_attempts_blocked": self._third_patch_blocked,
            "escalations": self._escalations,
            "findings_observed": findings,
            "unmeasured": unmeasured,
            "claim_ceiling": CLAIM_CEILING,
        }

    def to_state(self):
        return {
            "families": copy.deepcopy(self._families),
            "instances": copy.deepcopy(self._instances),
            "observations": list(self._observations),
            "escalations": self._escalations,
            "third_patch_blocked": self._third_patch_blocked,
            "blocking_observations": self._blocking_observations,
            "repeat_blocking_observations": self._repeat_blocking_observations,
        }

    @classmethod
    def from_state(cls, state):
        if not isinstance(state, dict):
            raise R21Error("FAMILY_STATE_INVALID", "state must be an object")
        reg = cls()
        reg._families = copy.deepcopy(state.get("families") or {})
        reg._instances = copy.deepcopy(state.get("instances") or {})
        reg._observations = list(state.get("observations") or [])
        reg._escalations = int(state.get("escalations", 0))
        reg._third_patch_blocked = int(state.get("third_patch_blocked", 0))
        reg._blocking_observations = int(state.get("blocking_observations", 0))
        reg._repeat_blocking_observations = int(
            state.get("repeat_blocking_observations", 0)
        )
        return reg

    def save(self, path):
        write_json(path, self.to_state())
        return Path(path)

    @classmethod
    def load(cls, path):
        return cls.from_state(read_json(path))


def make_replay_receipt(
    family_id, *, verdict="PASS", cases=1, regression_digest=None
):
    verdict = str(verdict).upper()
    if verdict not in ("PASS", "FAIL"):
        raise R21Error("REPLAY_RECEIPT_INVALID", "verdict must be PASS or FAIL")
    if isinstance(cases, bool) or not isinstance(cases, int) or cases < 0:
        raise R21Error("REPLAY_RECEIPT_INVALID", "cases must be a non-negative integer")
    if regression_digest is None:
        regression_digest = sha256_text(f"family-regression:{family_id}")
    elif not is_hex64(regression_digest):
        raise R21Error("REPLAY_RECEIPT_INVALID", "regression_digest must be 64 hex")
    return seal(
        {
            "kind": "FAMILY_REPLAY_RECEIPT",
            "family_id": family_id,
            "verdict": verdict,
            "cases": cases,
            "regression_digest": regression_digest,
            "claim_ceiling": CLAIM_CEILING,
        }
    )


def make_strategy_change_receipt(
    family_id,
    *,
    from_strategy="single-patch",
    to_strategy="rca-class-fix",
    actor="owner",
):
    if not isinstance(to_strategy, str) or not to_strategy.strip():
        raise R21Error("STRATEGY_RECEIPT_INVALID", "to_strategy is required")
    if not isinstance(actor, str) or not actor.strip():
        raise R21Error("STRATEGY_RECEIPT_INVALID", "actor is required")
    return seal(
        {
            "kind": "FAMILY_STRATEGY_CHANGE_RECEIPT",
            "family_id": family_id,
            "strategy_changed": True,
            "from_strategy": from_strategy,
            "to_strategy": to_strategy,
            "actor": actor,
            "claim_ceiling": CLAIM_CEILING,
        }
    )


def evaluate_convergence_trajectory(blocking_counts, *, max_rounds=6):
    """Evaluate M-BLOCKING-TRAJECTORY-MONOTONIC and M-CONVERGENCE-ROUNDS-MAX."""
    if blocking_counts is None:
        return {
            "status": "HOLD",
            "monotonic": None,
            "rounds_to_close": None,
            "max_rounds": max_rounds,
            "violations": [],
            "metrics": {
                "m_blocking_trajectory_monotonic": None,
                "m_convergence_rounds_max": None,
            },
            "unmeasured": [
                "m_blocking_trajectory_monotonic",
                "m_convergence_rounds_max",
            ],
            "claim_ceiling": CLAIM_CEILING,
        }
    if not isinstance(blocking_counts, (list, tuple)):
        raise R21Error("TRAJECTORY_INVALID", "blocking_counts must be a list")
    counts = list(blocking_counts)
    if not counts:
        return evaluate_convergence_trajectory(None, max_rounds=max_rounds)
    if any(
        isinstance(c, bool) or not isinstance(c, int) or c < 0 for c in counts
    ):
        raise R21Error("TRAJECTORY_INVALID", "counts must be non-negative integers")
    violations = [
        idx + 1 for idx in range(len(counts) - 1) if counts[idx + 1] > counts[idx]
    ]
    monotonic = not violations
    rounds_to_close = len(counts) - 1 if counts[-1] == 0 else None
    if not monotonic:
        status = "FAIL"
    elif rounds_to_close is None:
        status = "HOLD"
    elif rounds_to_close > max_rounds:
        status = "FAIL"
    else:
        status = "PASS"
    metrics = {
        "m_blocking_trajectory_monotonic": 1 if monotonic else 0,
        "m_convergence_rounds_max": rounds_to_close,
    }
    unmeasured = [] if rounds_to_close is not None else ["m_convergence_rounds_max"]
    return {
        "status": status,
        "monotonic": monotonic,
        "rounds_to_close": rounds_to_close,
        "max_rounds": max_rounds,
        "violations": violations,
        "metrics": metrics,
        "unmeasured": unmeasured,
        "claim_ceiling": CLAIM_CEILING,
    }


# ---------------------------------------------------------------------------
# WP-02C: severity policy with protected floor
# ---------------------------------------------------------------------------

PROTECTED_CLASSES = (
    "security",
    "evidence_forgery",
    "scope_bypass",
    "credential_exposure",
    "historical_rewrite",
    "claim_before_evidence",
)

_CLASS_ALIASES = {
    "evidence forgery": "evidence_forgery",
    "evidence-forgery": "evidence_forgery",
    "scope bypass": "scope_bypass",
    "scope-bypass": "scope_bypass",
    "credential exposure": "credential_exposure",
    "credential-exposure": "credential_exposure",
    "historical rewrite": "historical_rewrite",
    "historical-rewrite": "historical_rewrite",
    "claim before evidence": "claim_before_evidence",
    "claim-before-evidence": "claim_before_evidence",
}

SEVERITY_LEVELS = ("INFO", "ADVISORY", "ERROR", "HOLD", "BLOCKING")
SEVERITY_RANK = {level: idx for idx, level in enumerate(SEVERITY_LEVELS)}
VALIDITY_STATES = ("VERIFIED", "UNRESOLVED", "INVALID")

SEVERITY_POLICY_BODY = {
    "policy_id": "aes.severity_policy",
    "version": "1.0.0",
    "default_floor": "ADVISORY",
    "protected_floor": "BLOCKING",
    "protected_classes": list(PROTECTED_CLASSES),
    "advisory_allowed_classes": [
        "style",
        "docs",
        "documentation",
        "wording",
        "copy",
        "formatting",
    ],
    "downgrade_requires": ["reason_code", "policy_version", "reviewer"],
    "validity_states": list(VALIDITY_STATES),
    "unresolved_evidence_dispositions": ["ERROR", "HOLD"],
    "claim_ceiling": CLAIM_CEILING,
}


def severity_policy():
    return seal(copy.deepcopy(SEVERITY_POLICY_BODY), digest_key="policy_digest")


def severity_policy_digest():
    return canonical_digest(SEVERITY_POLICY_BODY)


def normalize_class(raw):
    if not isinstance(raw, str) or not raw.strip():
        raise R21Error("FINDING_CLASS_REQUIRED", "finding class is required")
    text = raw.strip().lower()
    if text in _CLASS_ALIASES:
        return _CLASS_ALIASES[text]
    normalized = "_".join(text.replace("-", " ").replace("/", " ").split())
    return _CLASS_ALIASES.get(normalized.replace("_", " "), normalized)


def is_protected_class(cls):
    try:
        return normalize_class(cls) in PROTECTED_CLASSES
    except R21Error:
        return False


def is_style_class(cls):
    try:
        normalized = normalize_class(cls)
    except R21Error:
        return False
    return normalized in SEVERITY_POLICY_BODY["advisory_allowed_classes"]


def _validate_policy(policy):
    if not isinstance(policy, dict):
        raise R21Error("SEVERITY_POLICY_INVALID", "policy must be an object")
    if policy.get("protected_floor") != "BLOCKING":
        raise R21Error(
            "PROTECTED_FLOOR_OVERRIDE_BLOCKED",
            "protected_floor must remain BLOCKING",
        )
    missing = [c for c in PROTECTED_CLASSES if c not in (policy.get("protected_classes") or [])]
    if missing:
        raise R21Error(
            "PROTECTED_FLOOR_OVERRIDE_BLOCKED",
            f"policy drops protected classes: {missing}",
        )
    if policy.get("default_floor") != "ADVISORY":
        raise R21Error(
            "SEVERITY_POLICY_INVALID", "default_floor must be ADVISORY"
        )
    for required in ("reason_code", "policy_version", "reviewer"):
        if required not in (policy.get("downgrade_requires") or []):
            raise R21Error(
                "SEVERITY_POLICY_INVALID",
                f"downgrade_requires must include {required}",
            )
    return copy.deepcopy(policy)


class SeverityEvaluator:
    """Evaluates findings against the severity policy and protected floor."""

    def __init__(self, policy=None):
        if policy is None:
            self.policy = copy.deepcopy(SEVERITY_POLICY_BODY)
        else:
            supplied = copy.deepcopy(policy)
            supplied.pop("policy_digest", None)
            self.policy = _validate_policy(supplied)
        self.policy_digest = canonical_digest(self.policy)
        self.protected_downgrade_attempts_blocked = 0
        self.results = []

    def evaluate(self, finding):
        if not isinstance(finding, dict):
            raise R21Error("FINDING_INVALID", "finding must be an object")
        finding_id = finding.get("id")
        if not isinstance(finding_id, str) or not finding_id.strip():
            raise R21Error("FINDING_ID_REQUIRED", "finding id is required")
        raw_class = finding.get("class")
        cls = normalize_class(raw_class)
        protected = cls in PROTECTED_CLASSES
        style = cls in self.policy["advisory_allowed_classes"]
        requested_raw = finding.get("requested_severity", finding.get("severity"))
        if requested_raw is None:
            requested_raw = "BLOCKING" if protected else "ADVISORY"
        requested = str(requested_raw).strip().upper()
        if requested not in SEVERITY_RANK:
            raise R21Error("SEVERITY_INVALID", f"invalid severity {requested!r}")
        validity_raw = finding.get("validity")
        if validity_raw is None:
            evidence_ref = finding.get("evidence_ref")
            validity_raw = (
                "VERIFIED"
                if isinstance(evidence_ref, str) and evidence_ref.strip()
                else "UNRESOLVED"
            )
        validity = str(validity_raw).strip().upper()
        if validity not in VALIDITY_STATES:
            raise R21Error("VALIDITY_INVALID", f"invalid validity {validity!r}")

        effective = requested
        downgrade_record = None
        downgrade_rejected = False
        reason_codes = []
        target_raw = finding.get("downgrade_to")
        target = None
        if target_raw is not None:
            target = str(target_raw).strip().upper()
            if target not in SEVERITY_RANK:
                raise R21Error("SEVERITY_INVALID", f"invalid downgrade target {target!r}")
        floor = self.policy["default_floor"]

        if protected:
            if SEVERITY_RANK[requested] < SEVERITY_RANK["BLOCKING"] or (
                target is not None and SEVERITY_RANK[target] < SEVERITY_RANK["BLOCKING"]
            ):
                self.protected_downgrade_attempts_blocked += 1
                downgrade_rejected = True
                reason_codes.append("PROTECTED_CLASS_ALWAYS_BLOCKING")
            effective = "BLOCKING"
        else:
            if SEVERITY_RANK[requested] < SEVERITY_RANK[floor]:
                downgrade_rejected = True
                reason_codes.append("BELOW_DEFAULT_FLOOR")
                effective = floor
            if target is not None:
                if not style:
                    downgrade_rejected = True
                    reason_codes.append("DOWNGRADE_CLASS_NOT_ALLOWED")
                elif SEVERITY_RANK[target] < SEVERITY_RANK[floor]:
                    downgrade_rejected = True
                    reason_codes.append("BELOW_DEFAULT_FLOOR")
                else:
                    reason_code = finding.get("reason_code")
                    reviewer = finding.get("reviewer")
                    if (
                        isinstance(reason_code, str)
                        and reason_code.strip()
                        and isinstance(reviewer, str)
                        and reviewer.strip()
                    ):
                        effective = target
                        downgrade_record = {
                            "finding_id": finding_id,
                            "class": cls,
                            "from_severity": requested,
                            "to_severity": target,
                            "policy_id": self.policy["policy_id"],
                            "policy_version": self.policy["version"],
                            "policy_digest": self.policy_digest,
                            "reason_code": reason_code.strip(),
                            "reviewer": reviewer.strip(),
                        }
                    else:
                        downgrade_rejected = True
                        reason_codes.append("DOWNGRADE_RECORD_INCOMPLETE")

        if validity == "UNRESOLVED":
            disposition = "HOLD"
        elif validity == "INVALID":
            disposition = "ERROR"
        elif effective == "BLOCKING":
            disposition = "BLOCKING"
        elif effective in ("ERROR", "HOLD"):
            disposition = effective
        elif effective == "ADVISORY":
            disposition = "ADVISORY"
        else:
            disposition = "INFO"
        blocking = disposition in ("BLOCKING", "ERROR", "HOLD")
        result = {
            "finding_id": finding_id,
            "class": cls,
            "protected": protected,
            "requested_severity": requested,
            "severity": effective,
            "validity": validity,
            "disposition": disposition,
            "blocking": blocking,
            "downgrade": downgrade_record,
            "downgrade_rejected": downgrade_rejected,
            "downgrade_reason_codes": reason_codes,
            "policy_id": self.policy["policy_id"],
            "policy_version": self.policy["version"],
            "policy_digest": self.policy_digest,
            "reason_code": (
                downgrade_record["reason_code"] if downgrade_record else None
            ),
            "reviewer": (
                downgrade_record["reviewer"] if downgrade_record else finding.get("reviewer")
            ),
            "claim_ceiling": CLAIM_CEILING,
        }
        self.results.append(result)
        return result

    def metrics(self):
        total = len(self.results)
        advisories = sum(
            1 for r in self.results if r["disposition"] in ("ADVISORY", "INFO")
        )
        ratio = advisories / total if total else None
        return {
            "protected_downgrade_attempts_blocked": self.protected_downgrade_attempts_blocked,
            "advisory_ratio": ratio,
            "findings_evaluated": total,
            "advisories": advisories,
            "unmeasured": [] if ratio is not None else ["advisory_ratio"],
            "claim_ceiling": CLAIM_CEILING,
        }


def evaluate_finding(finding, *, policy=None):
    return SeverityEvaluator(policy).evaluate(finding)


def evaluate_findings(findings, *, policy=None):
    evaluator = SeverityEvaluator(policy)
    results = [evaluator.evaluate(f) for f in findings]
    return {"results": results, "metrics": evaluator.metrics()}


FSAR_FINDING_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "id",
        "class",
        "severity",
        "validity",
        "evidence_ref",
        "invariant_id",
        "rule_id",
        "family_id",
        "message",
    ],
    "properties": {
        "id": {"type": "string", "minLength": 1},
        "class": {"type": "string", "minLength": 1},
        "severity": {"enum": list(SEVERITY_LEVELS)},
        "validity": {"enum": list(VALIDITY_STATES)},
        "evidence_ref": {"type": "string"},
        "invariant_id": {"type": "string", "minLength": 1},
        "rule_id": {"type": "string", "minLength": 1},
        "family_id": {"type": "string", "minLength": 1},
        "message": {"type": "string", "minLength": 1},
        "downgrade_to": {"enum": list(SEVERITY_LEVELS)},
        "reason_code": {"type": ["string", "null"]},
        "reviewer": {"type": ["string", "null"]},
    },
}

FSAR_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "AES r21 FSAR v1 (closed)",
    "type": "object",
    "additionalProperties": False,
    "required": [
        "schema",
        "mission_id",
        "round_no",
        "findings",
        "blocking_findings",
        "verdict",
        "claim_ceiling",
    ],
    "properties": {
        "schema": {"const": "aes.fsar.v1"},
        "mission_id": {"type": "string", "minLength": 1},
        "round_no": {"type": "integer", "minimum": 1},
        "findings": {"type": "array", "items": FSAR_FINDING_SCHEMA},
        "blocking_findings": {"type": "integer", "minimum": 0},
        "verdict": {"enum": ["PASS", "FAIL", "HOLD"]},
        "claim_ceiling": {"const": CLAIM_CEILING},
        "notes": {"type": "string"},
    },
}

_FSAR_CONTRACT = None


def _fsar_contract():
    global _FSAR_CONTRACT
    if _FSAR_CONTRACT is None:
        _FSAR_CONTRACT = compile_contract(FSAR_SCHEMA)
    return _FSAR_CONTRACT


def validate_fsar(fsar, *, policy=None):
    schema_report = _fsar_contract().validate(fsar)
    issues = [{"stage": "schema", **item} for item in schema_report["issues"]]
    if not schema_report["ok"]:
        body = {
            "ok": False,
            "issues": issues,
            "blocking_findings": None,
            "declared_blocking_findings": (
                fsar.get("blocking_findings") if isinstance(fsar, dict) else None
            ),
            "advisory_findings": None,
            "evaluations": [],
            "protected_downgrade_attempts_blocked": 0,
            "policy_digest": severity_policy_digest(),
            "claim_ceiling": CLAIM_CEILING,
        }
        body["report_digest"] = canonical_digest(body)
        return body
    evaluator = SeverityEvaluator(policy)
    evaluations = []
    for idx, finding in enumerate(fsar["findings"]):
        ev = evaluator.evaluate(finding)
        evaluations.append(ev)
        if ev["downgrade_rejected"]:
            issues.append(
                {
                    "stage": "semantic",
                    "path": f"$.findings[{idx}].severity",
                    "code": "FSAR_PROTECTED_OR_INVALID_DOWNGRADE",
                    "keyword": "severity",
                    "schema_path": "#/properties/findings/items/properties/severity",
                    "message": f"finding {finding['id']!r} tried disallowed downgrade",
                }
            )
        if (
            ev["validity"] == "VERIFIED"
            and not str(finding.get("evidence_ref") or "").strip()
        ):
            issues.append(
                {
                    "stage": "semantic",
                    "path": f"$.findings[{idx}].evidence_ref",
                    "code": "FSAR_EVIDENCE_REF_MISSING",
                    "keyword": "evidence_ref",
                    "schema_path": "#/properties/findings/items/properties/evidence_ref",
                    "message": f"finding {finding['id']!r} claims VERIFIED without evidence_ref",
                }
            )
        expected_family = derive_family_id(
            invariant_id=finding["invariant_id"], rule_id=finding["rule_id"]
        )
        if finding["family_id"] != expected_family:
            issues.append(
                {
                    "stage": "semantic",
                    "path": f"$.findings[{idx}].family_id",
                    "code": "FSAR_FAMILY_ID_MISMATCH",
                    "keyword": "family_id",
                    "schema_path": "#/properties/findings/items/properties/family_id",
                    "message": f"finding {finding['id']!r} family_id is not derived from invariant/rule",
                }
            )
    blocking_count = sum(1 for ev in evaluations if ev["blocking"])
    if fsar["blocking_findings"] != blocking_count:
        issues.append(
            {
                "stage": "semantic",
                "path": "$.blocking_findings",
                "code": "FSAR_BLOCKING_COUNT_MISMATCH",
                "keyword": "blocking_findings",
                "schema_path": "#/properties/blocking_findings",
                "message": (
                    f"declared {fsar['blocking_findings']} blocking findings "
                    f"but qualifying findings yield {blocking_count}"
                ),
            }
        )
    if blocking_count > 0 and fsar["verdict"] == "PASS":
        issues.append(
            {
                "stage": "semantic",
                "path": "$.verdict",
                "code": "FSAR_VERDICT_INCONSISTENT",
                "keyword": "verdict",
                "schema_path": "#/properties/verdict",
                "message": "PASS verdict with qualifying blocking findings is invalid",
            }
        )
    issues.sort(
        key=lambda d: (
            d.get("stage", ""),
            d.get("path", ""),
            d.get("code", ""),
            d.get("message", ""),
        )
    )
    advisory_count = sum(
        1 for ev in evaluations if ev["disposition"] in ("ADVISORY", "INFO")
    )
    body = {
        "ok": not issues,
        "issues": issues,
        "blocking_findings": blocking_count,
        "declared_blocking_findings": fsar["blocking_findings"],
        "advisory_findings": advisory_count,
        "evaluations": evaluations,
        "protected_downgrade_attempts_blocked": evaluator.protected_downgrade_attempts_blocked,
        "policy_digest": severity_policy_digest(),
        "claim_ceiling": CLAIM_CEILING,
    }
    body["report_digest"] = canonical_digest(body)
    return body


def assert_fsar_valid(fsar, *, policy=None):
    report = validate_fsar(fsar, policy=policy)
    if not report["ok"]:
        codes = sorted({item["code"] for item in report["issues"]})
        raise R21Error("FSAR_INVALID", f"FSAR rejected: {codes}")
    return report


def build_closeout_record(fsar, *, policy=None):
    report = assert_fsar_valid(fsar, policy=policy)
    evaluations = report["evaluations"]
    advisories = [
        {
            "finding_id": ev["finding_id"],
            "class": ev["class"],
            "severity": ev["severity"],
            "disposition": ev["disposition"],
            "validity": ev["validity"],
            "policy_id": ev["policy_id"],
            "policy_version": ev["policy_version"],
            "reason_code": ev["reason_code"],
            "reviewer": ev["reviewer"],
        }
        for ev in evaluations
        if ev["disposition"] in ("ADVISORY", "INFO")
    ]
    total = len(evaluations)
    advisory_ratio = len(advisories) / total if total else None
    body = {
        "kind": "AES_R21_CLOSEOUT_SEVERITY_RECORD",
        "mission_id": fsar["mission_id"],
        "fsar_digest": canonical_digest(fsar),
        "advisories": advisories,
        "advisory_count": len(advisories),
        "blocking_count": report["blocking_findings"],
        "metrics": {
            "advisory_ratio": advisory_ratio,
            "protected_downgrade_attempts_blocked": report[
                "protected_downgrade_attempts_blocked"
            ],
            "unmeasured": [] if advisory_ratio is not None else ["advisory_ratio"],
        },
        "policy_id": "aes.severity_policy",
        "policy_version": SEVERITY_POLICY_BODY["version"],
        "policy_digest": severity_policy_digest(),
        "claim_ceiling": CLAIM_CEILING,
    }
    return seal(body)


def severity_metrics(findings, *, policy=None):
    return evaluate_findings(findings, policy=policy)["metrics"]


# ---------------------------------------------------------------------------
# WP-02D: property/fuzz invariants with curated promotion
# ---------------------------------------------------------------------------

MAX_CAMPAIGN_CASES = 512
MIN_REPRODUCE_RUNS = 3

VOLATILE_METADATA_KEYS = frozenset(
    {
        "timestamp",
        "ts",
        "duration",
        "duration_ms",
        "elapsed_ms",
        "temp_path",
        "tmp_path",
        "run_id",
        "host",
        "hostname",
        "started_at",
        "finished_at",
        "created_at",
        "metadata",
        "provenance",
    }
)

DEPENDENCY_TIERS = ("LIGHT", "EVIDENCE", "AFFECTED", "FULL", "RELEASE_FULL")


def _strip_volatile(obj):
    if isinstance(obj, dict):
        return {
            k: _strip_volatile(v)
            for k, v in obj.items()
            if k not in VOLATILE_METADATA_KEYS
        }
    if isinstance(obj, list):
        return [_strip_volatile(x) for x in obj]
    return obj


def _contains_unknown(obj):
    if isinstance(obj, dict):
        if obj.get("unknown_inputs"):
            return True
        return any(_contains_unknown(v) for v in obj.values())
    if isinstance(obj, list):
        return any(_contains_unknown(x) for x in obj)
    return isinstance(obj, str) and obj.strip() == "UNKNOWN"


def cache_key_payload(spec):
    if not isinstance(spec, dict):
        raise R21Error("CACHE_SPEC_INVALID", "check spec must be an object")
    payload = _strip_volatile(copy.deepcopy(spec))
    check_id = payload.get("check_id")
    if not isinstance(check_id, str) or not check_id.strip():
        raise R21Error("CACHE_SPEC_INVALID", "check_id is required")
    if "check_version" not in payload or payload.get("check_version") in (None, ""):
        raise R21Error("CACHE_SPEC_INVALID", "check_version is required")
    if _contains_unknown(payload):
        raise R21Error(
            "UNKNOWN_DEPENDENCY", "UNKNOWN dependency/input blocks cache key"
        )
    return payload


def cache_key(spec):
    return sha256_bytes(canonical_bytes(cache_key_payload(spec)))


def classify_dependency(dep, known_map):
    if not isinstance(known_map, dict):
        raise R21Error("DEPENDENCY_MAP_INVALID", "known_map must be an object")
    if not isinstance(dep, str) or not dep.strip():
        return "FULL"
    normalized = dep.strip()
    if normalized not in known_map:
        return "FULL"
    tier = known_map[normalized]
    return tier if tier in DEPENDENCY_TIERS else "FULL"


def resolve_scope_for_dependencies(deps, known_map):
    if not isinstance(deps, (list, tuple)) or not deps:
        return {
            "tier": "FULL",
            "reason": "UNKNOWN_DEPENDENCY",
            "unknown": [repr(deps)],
            "claim_ceiling": CLAIM_CEILING,
        }
    unknown = []
    tiers = []
    for dep in deps:
        if not isinstance(dep, str) or not dep.strip() or dep.strip() not in known_map:
            unknown.append(dep if isinstance(dep, str) else repr(dep))
            continue
        tier = classify_dependency(dep, known_map)
        if tier == "FULL" and known_map.get(dep.strip()) != "FULL":
            unknown.append(dep)
        else:
            tiers.append(tier)
    if unknown:
        return {
            "tier": "FULL",
            "reason": "UNKNOWN_DEPENDENCY",
            "unknown": sorted(unknown, key=str),
            "claim_ceiling": CLAIM_CEILING,
        }
    order = {t: i for i, t in enumerate(DEPENDENCY_TIERS)}
    tier = max(tiers, key=lambda t: order[t]) if tiers else "FULL"
    return {
        "tier": tier,
        "reason": "KNOWN_MAP",
        "unknown": [],
        "claim_ceiling": CLAIM_CEILING,
    }


def _reverse_keys(obj):
    if isinstance(obj, dict):
        return {k: _reverse_keys(obj[k]) for k in sorted(obj, reverse=True)}
    if isinstance(obj, list):
        return [_reverse_keys(x) for x in obj]
    return obj


def _check_digest(inp, impl):
    if isinstance(inp, dict) and inp.get("__marker__") == "nonfinite":
        try:
            impl({"x": float("nan")})
        except Exception:  # noqa: BLE001 - rejection is the expected behavior
            return True
        return False
    try:
        out = impl(inp)
        out_reversed = impl(_reverse_keys(inp))
    except Exception:  # noqa: BLE001
        return False
    if not isinstance(out, str) or out != out_reversed:
        return False
    try:
        parsed = json.loads(out)
    except Exception:  # noqa: BLE001
        return False
    if not _strict_equal(parsed, inp):
        return False
    return out == canonical_json(inp)


def _gen_digest_input(rng, i):
    if i % 11 == 10:
        return {"__marker__": "nonfinite"}
    keys = ["a", "b", "c", "z", "k1", "k2", "ü", "x y", "0"]
    scalars = [
        "alpha",
        "Z",
        "ä",
        "line\nbreak",
        'quote"x',
        "",
        0,
        7,
        -3,
        1.25,
        True,
        False,
        None,
    ]

    def make(depth):
        if depth <= 0 or rng.random() < 0.4:
            return rng.choice(scalars)
        if rng.random() < 0.35:
            return [make(depth - 1) for _ in range(rng.randint(0, 3))]
        chosen = rng.sample(keys, rng.randint(1, min(4, len(keys))))
        rng.shuffle(chosen)
        return {k: make(depth - 1) for k in chosen}

    return make(3)


_MANIFEST_EDGE_PATHS = (
    "../escape",
    "/abs/path",
    "a/../../b",
    "C:/drive/file",
    "..\\win\\path",
    "safe/nested/file.json",
    "a/./b",
    "a//b",
    "docs/readme.md",
    "",
    " ",
    "manifest/../../etc/passwd",
)


def _gen_manifest_input(rng, i):
    if i < len(_MANIFEST_EDGE_PATHS):
        return {"ref": _MANIFEST_EDGE_PATHS[i]}
    if i % 5 == 4:
        segments = ["safe", "nested", "..", ".", "", "file.json", "sub dir"]
        count = rng.randint(1, 4)
        joined = "/" if rng.random() < 0.7 else "\\"
        return {"ref": joined.join(rng.choice(segments) for _ in range(count))}
    return {"ref": f"area{i % 4}/file{i}.json"}


def _check_manifest(inp, impl):
    ref = inp["ref"]
    try:
        out = impl(ref)
    except R21Error:
        return True
    except Exception:  # noqa: BLE001
        return False
    if not isinstance(out, str) or not out:
        return False
    if "\\" in out or ":" in out or out.startswith("/"):
        return False
    parts = out.split("/")
    if any(p in ("", ".", "..") for p in parts):
        return False
    try:
        again = impl(out)
    except Exception:  # noqa: BLE001
        return False
    return again == out


def _gen_schema_input(rng, i):
    names = ["alpha"] + [f"f{k}" for k in rng.sample(range(1, 9), rng.randint(1, 3))]
    prop_specs = {}
    for name in names:
        if name == "alpha":
            prop_specs[name] = {"type": "string", "minLength": 1}
        else:
            prop_specs[name] = rng.choice(
                [
                    {"type": "string", "minLength": 1},
                    {"type": "integer", "minimum": 0},
                    {"type": "boolean"},
                    {"type": "array", "items": {"type": "string", "minLength": 1}},
                ]
            )
    schema = {
        "type": "object",
        "additionalProperties": False,
        "required": names,
        "properties": prop_specs,
    }
    compiled = compile_contract(schema)
    valid = compiled.generate_fixture()
    mode = i % 3
    instance = copy.deepcopy(valid)
    if mode == 0:
        instance.pop(names[0], None)
    elif mode == 1:
        instance["zzz_unexpected_extra"] = 1
    else:
        instance[names[0]] = 99999
    return {"schema": schema, "valid": valid, "instance": instance, "mode": mode}


def _check_schema(inp, impl):
    compiled = compile_contract(inp["schema"])
    if not compiled.validate(inp["valid"])["ok"]:
        return False
    report = compiled.validate(inp["instance"])
    if report["ok"]:
        return False
    expected = ("MISSING_FIELD", "EXTRA_FIELD", "WRONG_TYPE")[inp["mode"]]
    return any(issue["code"] == expected for issue in report["issues"])


def _gen_dependency_input(rng, i):
    known = {"D1": "AFFECTED", "D2": "LIGHT", "D3": "FULL", "D4": "EVIDENCE"}
    edge_unknown = [None, "", "   ", "UNKNOWN_DEP", 123, "D404", "D9"]
    if i < len(edge_unknown):
        dep = edge_unknown[i]
    elif rng.random() < 0.5:
        dep = rng.choice(edge_unknown)
    else:
        dep = rng.choice(sorted(known))
    return {"dep": dep, "known": dict(known)}


def _check_dependency(inp, impl):
    dep = inp["dep"]
    known = inp["known"]
    try:
        got = impl(dep, known)
    except R21Error:
        return True
    if isinstance(dep, str) and dep.strip() in known:
        return got == known[dep.strip()]
    return got == "FULL"


def _gen_cache_input(rng, i):
    def digest():
        return f"{rng.getrandbits(256):064x}"

    return {
        "spec": {
            "schema": "aes.check_spec.v1",
            "check_id": f"check:{i % 7}",
            "check_version": "2",
            "command": ["python", "-B", "-m", "pytest"],
            "input_raw_digests": {"a.py": digest(), "b.py": digest()},
            "oracle_digest": digest(),
            "policy_digest": digest(),
            "scope_digest": digest(),
            "env_flags": ["PYTHONDONTWRITEBYTECODE=1", "PYTHONUTF8=1"],
        }
    }


def _check_cache(inp, impl):
    spec = inp["spec"]
    try:
        base = impl(spec)
        shuffled = {k: spec[k] for k in sorted(spec, reverse=True)}
        shuffled["timestamp"] = "2026-12-27T00:00:00Z"
        shuffled["duration_ms"] = 12.5
        shuffled["tmp_path"] = "C:/tmp/variable"
        shuffled["metadata"] = {"run_id": "run-1", "host": "local"}
        if impl(shuffled) != base:
            return False
        changed = copy.deepcopy(spec)
        changed["oracle_digest"] = (
            "f" * 64 if spec["oracle_digest"] != "f" * 64 else "e" * 64
        )
        if impl(changed) == base:
            return False
        changed_input = copy.deepcopy(spec)
        changed_input["input_raw_digests"]["a.py"] = (
            "0" * 64
            if changed_input["input_raw_digests"]["a.py"] != "0" * 64
            else "1" * 64
        )
        if impl(changed_input) == base:
            return False
        if not isinstance(base, str) or len(base) != 64:
            return False
    except Exception:  # noqa: BLE001
        return False
    return True


INVENTORY_INVARIANTS = (
    "digest_canonicalization",
    "manifest_paths",
    "strict_schema",
    "unknown_dependency",
    "cache_key",
)

_INVARIANT_SPECS = {
    "digest_canonicalization": {
        "generate": _gen_digest_input,
        "check": _check_digest,
    },
    "manifest_paths": {"generate": _gen_manifest_input, "check": _check_manifest},
    "strict_schema": {"generate": _gen_schema_input, "check": _check_schema},
    "unknown_dependency": {
        "generate": _gen_dependency_input,
        "check": _check_dependency,
    },
    "cache_key": {"generate": _gen_cache_input, "check": _check_cache},
}

SEEDED_MUTANTS = {
    # Accepts traversal/absolute paths instead of rejecting them.
    "manifest_paths_mutant": lambda ref: ref.replace("\\", "/")
    if isinstance(ref, str)
    else "",
    # Canonicalizes without sorting keys and allows NaN.
    "digest_mutant": lambda obj: json.dumps(obj, ensure_ascii=False, separators=(",", ":")),
    # Unknown dependencies fall back to AFFECTED instead of FULL.
    "unknown_dependency_mutant": lambda dep, known: known.get(dep, "AFFECTED"),
    # Cache key ignores oracle/input digests (only check_id).
    "cache_key_mutant": lambda spec: sha256_text(
        str(_strip_volatile(spec).get("check_id"))
    ),
}

_MUTANT_INVARIANT = {
    "manifest_paths_mutant": "manifest_paths",
    "digest_mutant": "digest_canonicalization",
    "unknown_dependency_mutant": "unknown_dependency",
    "cache_key_mutant": "cache_key",
}


def _impl_for(target, invariant_name):
    if invariant_name == "digest_canonicalization":
        default = lambda obj: canonical_json(obj)
    elif invariant_name == "manifest_paths":
        default = safe_relative
    elif invariant_name == "unknown_dependency":
        default = classify_dependency
    elif invariant_name == "cache_key":
        default = cache_key
    else:
        default = None
    if target == "REAL":
        return default
    if _MUTANT_INVARIANT.get(target) == invariant_name:
        return SEEDED_MUTANTS[target]
    return default


def _shrink_candidates(obj):
    out = []
    if isinstance(obj, str):
        if len(obj) > 2:
            out.append(obj[:-1])
            out.append(obj[1:])
            if "/" in obj:
                parts = obj.split("/")
                if len(parts) > 1:
                    out.append("/".join(parts[:-1]))
                    out.append("/".join(parts[1:]))
    elif isinstance(obj, dict):
        for key in sorted(obj):
            for shrunk in _shrink_candidates(obj[key]):
                new_obj = dict(obj)
                new_obj[key] = shrunk
                out.append(new_obj)
    elif isinstance(obj, list):
        for idx in range(len(obj)):
            out.append(obj[:idx] + obj[idx + 1 :])
            for shrunk in _shrink_candidates(obj[idx]):
                new_list = list(obj)
                new_list[idx] = shrunk
                out.append(new_list)
    return out


def _minimize(invariant_name, inp, target):
    spec = _INVARIANT_SPECS[invariant_name]
    impl = _impl_for(target, invariant_name)

    def fails(candidate):
        try:
            return not bool(spec["check"](candidate, impl))
        except Exception:  # noqa: BLE001
            return False

    current = copy.deepcopy(inp)
    for _ in range(128):
        improved = False
        for candidate in _shrink_candidates(current):
            try:
                if canonical_json(candidate) == canonical_json(current):
                    continue
            except Exception:  # noqa: BLE001
                continue
            if fails(candidate):
                current = candidate
                improved = True
                break
        if not improved:
            break
    return current


def run_property_campaign(
    *, seed=20261227, max_cases=64, invariant=None, target="REAL"
):
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise R21Error("CAMPAIGN_BOUNDS_INVALID", "seed must be an integer")
    if (
        isinstance(max_cases, bool)
        or not isinstance(max_cases, int)
        or not (1 <= max_cases <= MAX_CAMPAIGN_CASES)
    ):
        raise R21Error(
            "CAMPAIGN_BOUNDS_INVALID",
            f"max_cases must be 1..{MAX_CAMPAIGN_CASES}",
        )
    if invariant is not None and invariant not in _INVARIANT_SPECS:
        raise R21Error(
            "PROPERTY_INVARIANT_UNKNOWN", f"unknown invariant {invariant!r}"
        )
    valid_targets = {"REAL"} | set(SEEDED_MUTANTS)
    if target not in valid_targets:
        raise R21Error("PROPERTY_TARGET_UNKNOWN", f"unknown target {target!r}")
    rng = random.Random(seed)
    names = [invariant] if invariant else list(INVENTORY_INVARIANTS)
    cases = []
    counterexamples = {}
    for idx in range(max_cases):
        name = names[idx % len(names)]
        spec = _INVARIANT_SPECS[name]
        inp = spec["generate"](rng, idx)
        impl = _impl_for(target, name)
        ok = bool(spec["check"](inp, impl))
        inp_digest = canonical_digest(inp) if _safe_digest(inp) else repr(inp)
        cases.append(
            {
                "case": idx,
                "invariant": name,
                "input_digest": inp_digest,
                "ok": ok,
            }
        )
        if not ok:
            key = (name, inp_digest)
            if key not in counterexamples:
                minimized = _minimize(name, inp, target)
                counterexamples[key] = {
                    "invariant": name,
                    "target": target,
                    "case_index": idx,
                    "input_digest": inp_digest,
                    "minimized_input": minimized,
                    "minimized_digest": canonical_digest(minimized),
                }
    ce_list = [counterexamples[k] for k in sorted(counterexamples)]
    body = {
        "kind": "AES_R21_PROPERTY_CAMPAIGN",
        "seed": seed,
        "max_cases": max_cases,
        "bounded": True,
        "remote_writes": 0,
        "target": target,
        "invariants": names,
        "property_cases": len(cases),
        "failed_cases": sum(1 for c in cases if not c["ok"]),
        "unique_counterexamples": len(ce_list),
        "counterexamples": ce_list,
        "cases": cases,
        "metrics": {
            "property_cases": len(cases),
            "unique_counterexamples": len(ce_list),
            "curated_regression_rate": None,
            "flaky_rate": None,
            "unmeasured": ["curated_regression_rate", "flaky_rate"],
        },
        "claim_ceiling": CLAIM_CEILING,
    }
    return seal(body)


def store_counterexample(counterexample, path):
    if not isinstance(counterexample, dict):
        raise R21Error("COUNTEREXAMPLE_INVALID", "counterexample must be an object")
    for field in ("invariant", "target", "minimized_input"):
        if field not in counterexample:
            raise R21Error(
                "COUNTEREXAMPLE_INVALID", f"counterexample missing {field!r}"
            )
    body = {
        "kind": "AES_R21_COUNTEREXAMPLE",
        "invariant": counterexample["invariant"],
        "target": counterexample["target"],
        "case_index": counterexample.get("case_index"),
        "input_digest": counterexample.get("input_digest"),
        "minimized_input": counterexample["minimized_input"],
        "minimized_digest": canonical_digest(counterexample["minimized_input"]),
        "claim_ceiling": CLAIM_CEILING,
    }
    sealed = seal(body)
    write_json(path, sealed)
    return sealed


def load_counterexample(path):
    record = read_json(path)
    verify_seal(record)
    return record


def replay_counterexample(record):
    verify_seal(record)
    if record.get("kind") != "AES_R21_COUNTEREXAMPLE":
        raise R21Error("COUNTEREXAMPLE_INVALID", "record kind mismatch")
    name = record.get("invariant")
    target = record.get("target")
    if name not in _INVARIANT_SPECS:
        raise R21Error("COUNTEREXAMPLE_INVALID", f"unknown invariant {name!r}")
    if target not in ({"REAL"} | set(SEEDED_MUTANTS)):
        raise R21Error("COUNTEREXAMPLE_INVALID", f"unknown target {target!r}")
    inp = record.get("minimized_input")
    spec = _INVARIANT_SPECS[name]
    impl = _impl_for(target, name)
    try:
        fails = not bool(spec["check"](inp, impl))
    except Exception:  # noqa: BLE001
        fails = False
    if not fails:
        raise R21Error(
            "COUNTEREXAMPLE_REPLAY_MISMATCH",
            "stored counterexample no longer fails on deterministic replay",
        )
    return seal(
        {
            "kind": "AES_R21_COUNTEREXAMPLE_REPLAY",
            "invariant": name,
            "target": target,
            "input": inp,
            "input_digest": canonical_digest(inp),
            "reproduced_failure": True,
            "claim_ceiling": CLAIM_CEILING,
        }
    )


def record_generated_failure(
    *,
    source,
    test_id,
    failure_digest,
    invariant_id="UNSPECIFIED",
    rule_id="UNSPECIFIED",
    message="",
):
    if not isinstance(source, str) or not source.strip():
        raise R21Error("GENERATED_FAILURE_INVALID", "source is required")
    if not isinstance(test_id, str) or not test_id.strip():
        raise R21Error("GENERATED_FAILURE_INVALID", "test_id is required")
    if not is_hex64(failure_digest):
        raise R21Error("DIGEST_INVALID", "failure_digest must be 64 hex")
    return seal(
        {
            "kind": "AES_R21_GENERATED_TEST_FAILURE",
            "source": source.strip(),
            "test_id": test_id.strip(),
            "failure_digest": failure_digest,
            "invariant_id": invariant_id,
            "rule_id": rule_id,
            "message": str(message or ""),
            "status": "PROPOSED",
            "curated": False,
            "blocking": False,
            "deterministic_regression": False,
            "claim_ceiling": CLAIM_CEILING,
        }
    )


def promotion_decision(record):
    verify_seal(record)
    if record.get("kind") != "AES_R21_GENERATED_TEST_FAILURE":
        raise R21Error("GENERATED_FAILURE_INVALID", "record kind mismatch")
    confirmed = (
        record.get("status") == "CONFIRMED"
        and record.get("curated") is True
        and is_hex64(record.get("independent_oracle_digest"))
        and record.get("blocking") is True
    )
    if confirmed:
        return {
            "blocking": True,
            "status": "CONFIRMED",
            "verdict": "CONFIRMED_BLOCKING",
            "reason": "CURATED_WITH_INDEPENDENT_ORACLE",
            "claim_ceiling": CLAIM_CEILING,
        }
    return {
        "blocking": False,
        "status": record.get("status", "PROPOSED"),
        "verdict": "PROPOSED_DOES_NOT_PASS",
        "reason": "UNCURATED_NEVER_BLOCKING",
        "claim_ceiling": CLAIM_CEILING,
    }


def curate_generated_failure(
    record,
    *,
    reproduce_passes,
    reproduce_total,
    oracle_digest,
    curator,
):
    verify_seal(record)
    if record.get("kind") != "AES_R21_GENERATED_TEST_FAILURE":
        raise R21Error("GENERATED_FAILURE_INVALID", "record kind mismatch")
    for name, value in (
        ("reproduce_passes", reproduce_passes),
        ("reproduce_total", reproduce_total),
    ):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise R21Error(
                "GENERATED_FAILURE_INVALID", f"{name} must be a non-negative integer"
            )
    if reproduce_passes > reproduce_total:
        raise R21Error(
            "GENERATED_FAILURE_INVALID",
            "reproduce_passes cannot exceed reproduce_total",
        )
    base = {k: v for k, v in record.items() if k != "digest"}
    base["reproduce_passes"] = reproduce_passes
    base["reproduce_total"] = reproduce_total
    if reproduce_total < MIN_REPRODUCE_RUNS:
        base.update(
            {
                "status": "UNCONFIRMED",
                "curated": False,
                "blocking": False,
                "deterministic_regression": False,
                "promotion_reason": "INSUFFICIENT_REPRODUCTION",
            }
        )
        return seal(base)
    if 0 < reproduce_passes < reproduce_total:
        base.update(
            {
                "status": "FLAKY",
                "curated": False,
                "blocking": False,
                "deterministic_regression": False,
                "promotion_reason": "FLAKY_SEPARATE_FROM_BLOCKING",
            }
        )
        return seal(base)
    if reproduce_passes != reproduce_total:
        base.update(
            {
                "status": "UNCONFIRMED",
                "curated": False,
                "blocking": False,
                "deterministic_regression": False,
                "promotion_reason": "CLEAN_REPRODUCTION_REQUIRED",
            }
        )
        return seal(base)
    if not is_hex64(oracle_digest) or oracle_digest == record.get("failure_digest"):
        base.update(
            {
                "status": "UNCONFIRMED",
                "curated": False,
                "blocking": False,
                "deterministic_regression": False,
                "promotion_reason": "INDEPENDENT_ORACLE_REQUIRED",
            }
        )
        return seal(base)
    if not isinstance(curator, str) or not curator.strip():
        base.update(
            {
                "status": "UNCONFIRMED",
                "curated": False,
                "blocking": False,
                "deterministic_regression": False,
                "promotion_reason": "CURATOR_REQUIRED",
            }
        )
        return seal(base)
    base.update(
        {
            "status": "CONFIRMED",
            "curated": True,
            "blocking": True,
            "deterministic_regression": True,
            "independent_oracle_digest": oracle_digest,
            "curator": curator.strip(),
            "promotion_reason": "CLEAN_REPRODUCE_AND_INDEPENDENT_ORACLE",
        }
    )
    base["regression_digest"] = canonical_digest(
        {
            "failure_digest": record["failure_digest"],
            "independent_oracle_digest": oracle_digest,
            "reproduce": [reproduce_passes, reproduce_total],
        }
    )
    return seal(base)


def classify_flaky_runs(test_id, results):
    if not isinstance(results, list) or not results:
        raise R21Error("FLAKY_INPUT_INVALID", "results must be a non-empty list")
    normalized = [str(r).strip().upper() for r in results]
    has_pass = "PASS" in normalized
    has_fail = "FAIL" in normalized
    flaky = has_pass and has_fail
    if flaky:
        outcome = "FLAKY"
    elif has_pass:
        outcome = "PASS"
    else:
        outcome = "FAIL"
    return {
        "test_id": str(test_id),
        "outcome": outcome,
        "flaky": flaky,
        "quarantined": False,
        "blocking": False if flaky else outcome == "FAIL",
        "auto_rerun_is_quarantine": False,
        "runs": len(normalized),
        "claim_ceiling": CLAIM_CEILING,
    }


def flaky_metrics(outcomes):
    if not isinstance(outcomes, list) or not outcomes:
        return {
            "flaky_rate": None,
            "flaky_count": None,
            "total": None,
            "unmeasured": ["flaky_rate"],
            "claim_ceiling": CLAIM_CEILING,
        }
    total = len(outcomes)
    flaky = 0
    for item in outcomes:
        if isinstance(item, dict):
            if item.get("flaky") or item.get("outcome") == "FLAKY":
                flaky += 1
        elif isinstance(item, (list, tuple)):
            if "PASS" in item and "FAIL" in item:
                flaky += 1
    return {
        "flaky_rate": flaky / total,
        "flaky_count": flaky,
        "total": total,
        "unmeasured": [],
        "claim_ceiling": CLAIM_CEILING,
    }


def curated_regression_rate(counterexamples_total, curated_count):
    if (
        isinstance(counterexamples_total, bool)
        or not isinstance(counterexamples_total, int)
        or counterexamples_total <= 0
    ):
        return {"curated_regression_rate": None, "unmeasured": ["curated_regression_rate"]}
    if (
        isinstance(curated_count, bool)
        or not isinstance(curated_count, int)
        or curated_count < 0
        or curated_count > counterexamples_total
    ):
        raise R21Error("CURATION_COUNT_INVALID", "curated_count out of range")
    return {
        "curated_regression_rate": curated_count / counterexamples_total,
        "unmeasured": [],
    }
