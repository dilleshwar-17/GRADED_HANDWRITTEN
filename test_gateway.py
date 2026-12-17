#!/usr/bin/env python
"""Minimal AI Gateway connectivity check.

Makes the cheapest possible request (5 output tokens, short prompt).
The API key is NEVER printed.
"""

from dotenv import load_dotenv
load_dotenv()

from app.config import AI_GATEWAY_BASE_URL, VISION_MODEL
print(f"Gateway base URL: {AI_GATEWAY_BASE_URL or '(default OpenAI endpoint)'}")
print(f"Configured model : {VISION_MODEL}")

from engines.vision_ai import VisionAIEngine
engine = VisionAIEngine()
print(f"Client created   : {engine.client is not None}")

if engine.client is None:
    raise SystemExit("No API key configured")

candidates = [VISION_MODEL]
if "/" not in VISION_MODEL:
    candidates.append(f"openai/{VISION_MODEL}")

for model in candidates:
    try:
        resp = engine.client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "Reply with the single word: ok"}],
            max_tokens=5,
            temperature=0.0,
        )
        print(f"Model '{model}': SUCCESS")
        print(f"  reply  : {resp.choices[0].message.content!r}")
        print(f"  usage  : {getattr(resp, 'usage', None)}")
        break
    except Exception as e:
        msg = str(e)
        # never echo anything that could contain the key
        print(f"Model '{model}': FAILED - {type(e).__name__}: {msg[:200]}")
