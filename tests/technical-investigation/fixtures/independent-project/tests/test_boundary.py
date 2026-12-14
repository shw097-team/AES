from src.parser import parse_limit


def test_negative_limit_is_rejected():
    try:
        parse_limit("-1")
    except ValueError:
        return
    raise AssertionError("negative limit must raise ValueError")
