"""Fenced-block document parser: one Markdown file, one manifest (SRC05:T21).

Supported fences: json, tsv, toml and a deliberately small YAML subset
(flat ``key: value`` pairs and ``- item`` lists). Anything else is recorded as
``skipped`` rather than silently parsed; unsupported YAML fails closed.
"""

from __future__ import annotations

import csv
import io
import json
import re
import tomllib

from .util import PaAsesError, canonical_json, sha256_bytes

FENCE = re.compile(r"^```([A-Za-z0-9_+-]*)\s*\n(.*?)^```\s*$", re.S | re.M)


def _parse_yaml_subset(text: str) -> dict:
    out: dict = {}
    list_key = None
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        stripped = raw.strip()
        if stripped.startswith("- ") and list_key is not None:
            out.setdefault(list_key, []).append(stripped[2:].strip())
            continue
        if ":" not in stripped:
            raise PaAsesError("SCHEMA_UNSUPPORTED", f"不支援的 YAML 行：{stripped}")
        key, _, value = stripped.partition(":")
        key, value = key.strip(), value.strip()
        if not key:
            raise PaAsesError("SCHEMA_UNSUPPORTED", "YAML key 不可為空")
        if value:
            out[key] = value
            list_key = None
        else:
            out[key] = []
            list_key = key
    return out


def parse_markdown(text: str) -> dict:
    blocks = []
    for match in FENCE.finditer(text):
        lang = (match.group(1) or "").lower()
        body = match.group(2)
        try:
            if lang == "json":
                data = json.loads(body)
            elif lang == "tsv":
                data = list(csv.DictReader(io.StringIO(body), delimiter="\t"))
            elif lang == "toml":
                data = tomllib.loads(body)
            elif lang in ("yaml", "yml"):
                data = _parse_yaml_subset(body)
            else:
                blocks.append({"lang": lang or "plain", "skipped": True})
                continue
        except PaAsesError:
            raise
        except Exception as exc:
            raise PaAsesError("SCHEMA_UNSUPPORTED", f"{lang} 區塊無法解析：{exc}")
        blocks.append({"lang": lang,
                       "digest": sha256_bytes(canonical_json(data).encode("utf-8")),
                       "data": data})
    manifest = {
        "schema_version": 1,
        "block_count": len(blocks),
        "parsed": sum(1 for b in blocks if "digest" in b),
        "blocks": [{k: b[k] for k in ("lang", "digest", "skipped") if k in b}
                   for b in blocks],
    }
    manifest["digest"] = sha256_bytes(canonical_json(manifest).encode("utf-8"))
    return {"blocks": blocks, "manifest": manifest}
