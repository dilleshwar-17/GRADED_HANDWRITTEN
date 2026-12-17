#!/usr/bin/env python
"""Check how the gateway key is parsed - prints ONLY prefix and length."""

from dotenv import load_dotenv
load_dotenv()

import os
raw = os.environ.get("AI_GATEWAY_API_KEY", "")
print(f"AI_GATEWAY_API_KEY loaded: prefix={raw[:4]!r} length={len(raw)} "
      f"has_whitespace={raw != raw.strip()}")
print(f"OPENAI_API_KEY: {'set' if os.environ.get('OPENAI_API_KEY') else 'not set'}")

# Also inspect the raw .env line structure without printing the value
with open(".env", encoding="utf-8-sig") as f:
    for i, line in enumerate(f, 1):
        name = line.split("=")[0].strip()
        if name:
            value_part = line.split("=", 1)[1] if "=" in line else ""
            print(f".env line {i}: {name} = <{len(value_part.rstrip())} chars, "
                  f"starts with {'space' if value_part[:1] == ' ' else 'no space'}>")
