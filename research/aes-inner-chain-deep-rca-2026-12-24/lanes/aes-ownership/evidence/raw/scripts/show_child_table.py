#!/usr/bin/env python3
import json
import sys

d = json.load(open(sys.argv[1], encoding="utf-8-sig"))
for k, v in d.items():
    print(
        f"{k:30} loc={v['loc']:4} lines={v['total_lines']:4} "
        f"fn_top={v['functions_module_level']:2} fn_total={v['functions_total']:2} "
        f"cls={v['classes']} sha={v['sha256'][:10]}"
    )
