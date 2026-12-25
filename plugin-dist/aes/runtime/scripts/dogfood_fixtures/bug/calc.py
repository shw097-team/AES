"""Small buggy fixture used by the R2-P8 dogfood bug scenario."""


def slugify(text):
    """Return a lowercase, hyphen-separated slug."""
    return text.lower().replace(" ", "_")
