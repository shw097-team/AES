"""PoC0 private document store (REQ-026).

Standard-library only: sqlite3 for storage, http.server for the private UI
and JSON API. All writes go through Store; the browser never touches the
database directly.
"""

MAX_DOCUMENT_BYTES = 1_048_576
EXPORT_VERSION = "poc0-export/v1"
