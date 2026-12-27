"""Owner-approved relocation map for historical ``source/`` attachments.

On 2026-12-27 the Owner formally moved the historical source bundles under
``source/歷史原始意圖／原意／討論／方案／報告／藍圖`` and the AI tutorial
volumes under ``source/資料庫/AI教程_1208``.  Historical manifests keep their
original logical paths; live audit code resolves those logical paths through
this map so byte/SHA verification continues against the relocated files.
"""
from __future__ import annotations

from pathlib import Path

SOURCE_ARCHIVE_PREFIX = "source/歷史原始意圖／原意／討論／方案／報告／藍圖"

# Ordered longest/most-specific prefixes first.
SOURCE_RELOCATION_MAP: tuple[tuple[str, str], ...] = (
    (
        "source/AES v1.0.0 全棧全域面微重構升級/",
        f"{SOURCE_ARCHIVE_PREFIX}/AES v1.0.0 全棧全域面微重構升級/",
    ),
    (
        "source/AI教程_1208/",
        "source/資料庫/AI教程_1208/",
    ),
    (
        "source/方案／藍圖/",
        f"{SOURCE_ARCHIVE_PREFIX}/方案／藍圖/",
    ),
    (
        "source/原意／討論／報告/",
        f"{SOURCE_ARCHIVE_PREFIX}/原意／討論／報告/",
    ),
    (
        "source/AES_Owner政策包_研究與規劃_CKRS鑑定_2026-12-26.md",
        f"{SOURCE_ARCHIVE_PREFIX}/AES_Owner政策包_研究與規劃_CKRS鑑定_2026-12-26.md",
    ),
)


def relocated_source_ref(ref: str) -> str | None:
    """Return the formal relocated path for a legacy ``source/`` path, if any."""
    text = str(ref or "").replace("\\", "/").strip()
    for old, new in SOURCE_RELOCATION_MAP:
        if text == old or text.startswith(old):
            return new + text[len(old):]
    return None


def resolve_source_path(workspace_root: str | Path, ref: str) -> Path | None:
    """Resolve a source reference against its direct or Owner-relocated path."""
    root = Path(workspace_root)
    text = str(ref or "").replace("\\", "/").strip()
    if not text:
        return None
    direct = root / text
    if direct.is_file():
        return direct
    relocated = relocated_source_ref(text)
    if relocated is not None:
        candidate = root / relocated
        if candidate.is_file():
            return candidate
    return None
