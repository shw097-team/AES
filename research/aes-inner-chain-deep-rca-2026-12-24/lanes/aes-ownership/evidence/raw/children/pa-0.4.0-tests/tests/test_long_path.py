"""Windows MAX_PATH regression: deep project roots must still import bundles."""

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pa_ases.execution import read_dag
from pa_ases.util import (normalize_text_bytes, read_file_bytes, sha256_bytes,
                          sha256_file, sha256_lf_file, write_file_bytes)


@pytest.mark.skipif(os.name != "nt", reason="Windows MAX_PATH behaviour")
def test_write_read_and_hash_beyond_max_path(tmp_path):
    deep = tmp_path
    for index in range(20):
        deep = deep / f"level-{index:02d}-abcdefghij"
    target = deep / "payload.bin"
    assert len(str(target)) > 260

    data = b"pa-ases-long-path"
    write_file_bytes(target, data)

    assert read_file_bytes(target) == data
    assert sha256_file(target) == sha256_bytes(data)


@pytest.mark.skipif(os.name != "nt", reason="Windows MAX_PATH behaviour")
def test_dag_and_lf_hash_beyond_max_path(tmp_path):
    deep = tmp_path
    for index in range(18):
        deep = deep / f"lvl-{index:02d}-abcdefghij"
    dag = deep / "dag.tsv"
    text = "task_id\tdepends_on\texpected\r\nT01\t\tx\r\n"
    write_file_bytes(dag, text.encode("utf-8"))

    rows = read_dag(dag)
    assert rows[0]["task_id"] == "T01"
    assert sha256_lf_file(dag) == sha256_bytes(normalize_text_bytes(text.encode("utf-8")))
