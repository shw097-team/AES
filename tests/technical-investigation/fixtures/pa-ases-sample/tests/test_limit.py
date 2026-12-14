from src.limits import within_budget


def test_inclusive_limit():
    assert within_budget(3, 3) is True
