#!/usr/bin/env python3
"""Real benchmark experiment: read a workspace config and report raw observation."""
import json
import re
from pathlib import Path

text = Path("config.toml").read_text(encoding="utf-8")
m = re.search(r"default_port\s*=\s*(\d+)", text)
observed = f"default PORT={m.group(1)}" if m else "UNOBSERVED"
print(json.dumps({"observed": observed}, ensure_ascii=False))
