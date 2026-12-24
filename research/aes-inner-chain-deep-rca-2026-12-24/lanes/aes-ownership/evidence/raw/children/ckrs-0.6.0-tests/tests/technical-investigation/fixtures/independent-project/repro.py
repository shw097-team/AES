from src.parser import parse_limit

try:
    value = parse_limit("-1")
    print("BUG_REPRODUCED: negative limit accepted", value)
    raise SystemExit(1)
except ValueError:
    print("FIXED: negative limit rejected")
    raise SystemExit(0)
