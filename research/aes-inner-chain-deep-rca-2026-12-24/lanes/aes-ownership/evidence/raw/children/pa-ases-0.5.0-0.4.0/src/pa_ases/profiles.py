"""Method routing (SRC06:T-ROUTE): unknown profiles are never downgraded."""

from __future__ import annotations

from .util import PaAsesError

ROUTES = {
    "research-only": {"level": "lite", "install_sdd_cli": False, "construct": False},
    "micro": {"level": "lite", "install_sdd_cli": True, "construct": True},
    "standard": {"level": "standard", "install_sdd_cli": True, "construct": True},
    "complex": {"level": "assured", "install_sdd_cli": True, "construct": True},
    "ai-native": {"level": "assured", "install_sdd_cli": True, "construct": True,
                  "extra": ["product-ai-edd"]},
    "quant": {"level": "assured", "install_sdd_cli": True, "construct": True,
              "extra": ["quant-gate"]},
    "semantic": {"level": "assured", "install_sdd_cli": True, "construct": True,
                 "extra": ["semantic-gate"]},
}


def select_profile(name: str) -> dict:
    key = (name or "").strip().lower()
    if key not in ROUTES:
        raise PaAsesError("SCHEMA_UNSUPPORTED", f"未定義的 profile：{name}")
    route = dict(ROUTES[key])
    route["profile"] = key
    return route


LEVELS = ("lite", "standard", "assured")

# Documentation grows with risk (SRC05:T13).  A small tool never has to carry the
# ontology/ADR/evidence set that an assured slice needs.
LEVEL_DOCS = {
    "lite": ["README.md", "RUNBOOK.md", "BACKUP-RESTORE.md"],
    "standard": ["REQUIREMENTS.md", "TRACE.md", "ACCEPTANCE.md"],
    "assured": ["ONTOLOGY.md", "ADR.md", "EVIDENCE.md"],
}


def documents_for(name: str) -> dict:
    """Risk-scaled document set for a profile; each level adds the previous ones."""
    route = select_profile(name)
    level = route["level"]
    documents = []
    for tier in LEVELS[: LEVELS.index(level) + 1]:
        documents.extend(LEVEL_DOCS[tier])
    return {"profile": route["profile"], "level": level, "documents": documents,
            "note": "小工具不強制 ontology；風險越高，文件只增不減"}
