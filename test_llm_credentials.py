#!/usr/bin/env python
"""Live check of both LLM credentials - cheapest possible call.

Prints only credential labels and redacted errors, never keys.
"""

from dotenv import load_dotenv
load_dotenv()

from app.llm import credentials, _redact
from app.config import VISION_MODEL, AI_GATEWAY_BASE_URL

creds = credentials()
print(f"Configured credentials: {[c.label for c in creds]}")
print(f"Gateway base URL      : {AI_GATEWAY_BASE_URL or '(default OpenAI endpoint)'}")
print(f"Model                 : {VISION_MODEL}")
print()

for cred in creds:
    print(f"--- trying {cred.label} ---")
    for model in [VISION_MODEL, f"openai/{VISION_MODEL}"]:
        try:
            resp = cred.client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": "Reply with the single word: ok"}],
                max_tokens=5,
                temperature=0.0,
            )
            print(f"  model '{model}': SUCCESS")
            print(f"    reply : {resp.choices[0].message.content!r}")
            usage = getattr(resp, "usage", None)
            if usage:
                print(f"    usage : prompt={usage.prompt_tokens} completion={usage.completion_tokens}")
            break
        except Exception as e:
            print(f"  model '{model}': FAILED - {type(e).__name__}: {_redact(str(e))[:180]}")
    print()
