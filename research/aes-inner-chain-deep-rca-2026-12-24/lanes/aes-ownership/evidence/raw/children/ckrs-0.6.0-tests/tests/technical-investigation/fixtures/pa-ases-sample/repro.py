from src.limits import within_budget

if within_budget(3, 3):
    print("FIXED: inclusive boundary accepted")
    raise SystemExit(0)
print("BUG_REPRODUCED: used == limit rejected")
raise SystemExit(1)
