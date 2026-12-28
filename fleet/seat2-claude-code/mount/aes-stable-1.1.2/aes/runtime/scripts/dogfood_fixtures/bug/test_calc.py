from calc import slugify


def test_slugify_basic():
    assert slugify("Hello World") == "hello-world"


def test_slugify_collapses_whitespace():
    assert slugify("  Hello   World  ") == "hello-world"
