"""PoC2: versioned synthetic world, ontology, provenance and action PEP (REQ-017)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .util import PaAsesError, canonical_json, now_iso, read_json, sha256_bytes, write_json


@dataclass(frozen=True)
class Ontology:
    version: str
    types: dict
    relations: dict


DEFAULT_ONTOLOGY = Ontology(
    version="onto/1",
    types={"person": {"required": ["name"]}, "place": {"required": ["name"]},
           "org": {"required": ["name"]}},
    relations={"works_at": ("person", "org"), "born_in": ("person", "place"),
               "parent_of": ("person", "person")},
)


class World:
    def __init__(self, state_path: Path, ontology: Ontology = DEFAULT_ONTOLOGY):
        self.path = Path(state_path)
        self.ontology = ontology
        self.state = read_json(self.path) if self.path.is_file() else {
            "version": 0, "entities": {}, "aliases": {}, "facts": [], "actions": {},
            "labels": {}, "tombstones": [], "events": [],
        }

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        write_json(self.path, self.state)

    # ---- ontology-bound writes ----------------------------------
    def add_entity(self, entity_id: str, entity_type: str, name: str, aliases=()) -> dict:
        if entity_type not in self.ontology.types:
            raise PaAsesError("INVALID_REFERENCE", f"未宣告的型別 {entity_type}")
        if not name:
            raise PaAsesError("INVALID_REFERENCE", "名稱不可為空")
        if entity_id in self.state["entities"]:
            raise PaAsesError("INVALID_REFERENCE", "實體 ID 已存在")
        for alias in aliases:
            owner = self.state["aliases"].get(alias)
            if owner and owner != entity_id:
                raise PaAsesError("INVALID_REFERENCE", f"別名已被 {owner} 使用")
        self.state["entities"][entity_id] = {"type": entity_type, "name": name, "aliases": list(aliases)}
        for alias in aliases:
            self.state["aliases"][alias] = entity_id
        self._bump()
        self.save()
        return {"id": entity_id, "type": entity_type, "aliases": list(aliases)}

    def _bump(self):
        self.state["version"] += 1
        self.state["events"].append({"type": "VERSION", "version": self.state["version"], "at": now_iso()})

    def resolve(self, alias: str):
        return self.state["aliases"].get(alias)

    def add_fact(self, subject: str, predicate: str, obj: str, *, valid_time: str,
                 event_time: str, recorded_at: str, source: str) -> dict:
        if subject not in self.state["entities"] or obj not in self.state["entities"]:
            raise PaAsesError("INVALID_REFERENCE", "主體或客體不存在")
        spec = self.ontology.relations.get(predicate)
        if spec is None:
            raise PaAsesError("INVALID_REFERENCE", f"未宣告的關係 {predicate}")
        if self.state["entities"][subject]["type"] != spec[0] or self.state["entities"][obj]["type"] != spec[1]:
            raise PaAsesError("INVALID_REFERENCE", "關係型別不符")
        if not source:
            raise PaAsesError("INVALID_REFERENCE", "缺來源不得造事實")
        fact = {"subject": subject, "predicate": predicate, "object": obj,
                "valid_time": valid_time, "event_time": event_time,
                "recorded_at": recorded_at, "source": source,
                "assertion": "OBSERVED", "version": self.state["version"] + 1}
        self.state["facts"].append(fact)
        self._bump()
        self.save()
        return fact

    def query(self, predicate: str, *, as_of: str | None = None) -> list[dict]:
        out = []
        for fact in self.state["facts"]:
            if fact["predicate"] != predicate:
                continue
            if as_of and fact["valid_time"] > as_of:
                continue
            if fact["subject"] in self.state["tombstones"]:
                continue
            out.append(fact)
        return out

    def infer_parents(self, child: str) -> list[str]:
        seen, frontier = [], [child]
        while frontier:
            cur = frontier.pop()
            for fact in self.query("parent_of"):
                if fact["object"] == cur and fact["subject"] not in seen:
                    seen.append(fact["subject"])
                    frontier.append(fact["subject"])
        return seen

    # ---- actions ------------------------------------------------
    def act(self, *, principal: str, tool: str, entity_id: str, label: str,
            expected_version: int, key: str, capabilities: dict) -> dict:
        if not (label or "").strip():
            return {"code": "INVALID_REFERENCE", "effect": "NONE"}
        request = {"principal": principal, "tool": tool, "entity": entity_id,
                   "label": label, "expected_version": expected_version}
        payload_digest = sha256_bytes(canonical_json(request).encode())
        prev = self.state["actions"].get(key)
        if prev:
            if prev["payload_digest"] != payload_digest:
                raise PaAsesError("IDEMPOTENCY_CONFLICT", "同 key 不同內容")
            return {"code": "DUPLICATE", "effect": "NONE", "receipt": prev["receipt"]}
        allowed = capabilities.get(principal, {})
        if tool not in allowed.get("tools", []):
            return {"code": "DENIED_TOOL", "effect": "NONE"}
        if entity_id not in self.state["entities"]:
            return {"code": "INVALID_REFERENCE", "effect": "NONE"}
        scopes = allowed.get("scopes", [])
        if "entity:*" not in scopes and f"entity:{entity_id}" not in scopes:
            return {"code": "DENIED_SCOPE", "effect": "NONE"}
        if expected_version != self.state["version"]:
            return {"code": "VERSION_CONFLICT", "effect": "NONE",
                    "current_version": self.state["version"]}

        self.state["labels"][entity_id] = label
        self._bump()
        receipt = {"key": key, "tool": tool, "at": now_iso(),
                   "postcondition": {"entity": entity_id, "label": self.state["labels"][entity_id]},
                   "state_version": self.state["version"]}
        self.state["actions"][key] = {"payload_digest": payload_digest, "receipt": receipt,
                                      "status": "OBSERVED"}
        self.state["events"].append({"type": "ACTION", "entity": entity_id, "label": label,
                                     "key": key, "at": now_iso()})
        self.save()
        return {"code": "APPLIED", "effect": "LABEL_SET", "receipt": receipt,
                "postcondition_verified": self.state["labels"][entity_id] == label}

    def delete_entity(self, entity_id: str) -> dict:
        if entity_id not in self.state["entities"]:
            raise PaAsesError("NOT_FOUND", "找不到實體")
        self.state["tombstones"].append(entity_id)
        # A tombstone must hide the entity's labels and aliases too; leaving
        # them visible made delete_entity look like a partial erasure.
        self.state["labels"].pop(entity_id, None)
        for alias in list(self.state["aliases"]):
            if self.state["aliases"][alias] == entity_id:
                self.state["aliases"].pop(alias, None)
        self.state["entities"].pop(entity_id, None)
        self._bump()
        self.save()
        return {"deleted": entity_id, "facts_hidden": True}

    def replay(self) -> dict:
        """Rebuild visible facts/labels from events, honouring tombstones."""
        visible = [f for f in self.state["facts"] if f["subject"] not in self.state["tombstones"]]
        labels = {k: v for k, v in self.state["labels"].items()
                  if k not in self.state["tombstones"]}
        return {"facts": len(visible), "labels": dict(self.state["labels"]),
                "visible_labels": labels,
                "tombstones": list(self.state["tombstones"]),
                "state_version": self.state["version"]}


COMPAT = {("onto/1", "onto/2"): "additive", ("onto/2", "onto/1"): "breaking"}


def migration_check(from_version: str, to_version: str) -> dict:
    mode = COMPAT.get((from_version, to_version))
    if mode is None:
        return {"allowed": False, "reason": "未宣告的版本對", "direction": from_version + "->" + to_version}
    return {"allowed": mode == "additive", "reason": mode,
            "direction": from_version + "->" + to_version,
            "reversible": mode == "additive"}
