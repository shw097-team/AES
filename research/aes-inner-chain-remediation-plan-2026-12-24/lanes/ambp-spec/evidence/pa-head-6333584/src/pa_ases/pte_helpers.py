"""Small helpers shared by case runners (context object and a seeded mutant)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .poc0.store import Store


@dataclass
class Ctx:
    case_id: str
    workdir: Path
    sources: dict = field(default_factory=dict)
    product_root: Path | None = None

    def __post_init__(self):
        self.workdir = Path(self.workdir)
        self.workdir.mkdir(parents=True, exist_ok=True)


class MutantStore(Store):
    """Seeded defect used for the negative calibration: reads truncate content."""

    def get_document(self, doc_id: int, *, include_deleted: bool = False) -> dict:
        doc = super().get_document(doc_id, include_deleted=include_deleted)
        doc["content"] = doc["content"][:1]
        return doc


def mutant_store(db_path: Path) -> MutantStore:
    return MutantStore(db_path, store_id="mutant")
