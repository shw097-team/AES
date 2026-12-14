def parse_limit(raw, max_limit=100):
    """Parse a request limit for the independent sample service."""
    value = int(raw)
    if value > max_limit:
        return max_limit
    return value
