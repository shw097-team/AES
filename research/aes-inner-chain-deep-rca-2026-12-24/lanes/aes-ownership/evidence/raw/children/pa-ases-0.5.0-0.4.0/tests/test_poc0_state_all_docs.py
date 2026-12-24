"""R57: state/backup must cover every document, not only the first row.

Dogfooding the installed 0.2.0 build surfaced a real defect: ``snapshot_state``
iterated a cursor and issued a nested query on the same cursor for each row's
tags, so iteration stopped after one document.  Backup/restore compared two
equally truncated snapshots and reported success while ``counts`` showed the
real number.
"""
from pa_ases.poc0 import maint
from pa_ases.poc0.store import Store


def test_snapshot_contains_all_documents(tmp_path):
    db = tmp_path / "s.db"
    store = Store(db)
    for index in range(3):
        store.create_document(content=f"doc-{index}".encode(), file_name=f"{index}.txt",
                              title=f"T{index}")
    state = store.snapshot_state()
    assert len(state["documents"]) == 3
    assert store.counts()["documents_active"] == 3


def test_backup_restore_reports_real_document_count(tmp_path):
    db = tmp_path / "s.db"
    store = Store(db)
    for index in range(3):
        store.create_document(content=f"doc-{index}".encode(), file_name=f"{index}.txt",
                              title=f"T{index}")
    backup = tmp_path / "bk"
    manifest = maint.backup(db, backup)["manifest"]
    assert manifest["counts"]["documents_active"] == 3
    restored = maint.restore_to_new(backup, tmp_path / "restored.db")
    assert restored["documents"] == 3
    assert len(Store(tmp_path / "restored.db").list_documents()) == 3
