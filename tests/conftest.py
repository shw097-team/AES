import pytest


@pytest.fixture(autouse=True)
def _pinned_host_raw_root(tmp_path, monkeypatch):
    """Tests pin the local host-raw root to the test tmp dir.

    Production runs must configure AES_HOST_RAW_ROOT explicitly; caller JSON
    outside that pinned root stays COOPERATIVE_OBSERVATION.
    """
    monkeypatch.setenv("AES_HOST_RAW_ROOT", str(tmp_path))
