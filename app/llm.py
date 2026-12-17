"""LLM credential pool with fallback between AI Gateway and direct OpenAI.

Both credentials are supported simultaneously:

1. ``AI_GATEWAY_API_KEY`` - routed through ``AI_GATEWAY_BASE_URL``
   (defaults to the Vercel AI Gateway for ``vck_`` keys).
2. ``OPENAI_API_KEY`` - the classic direct OpenAI endpoint.

Calls try each configured credential in order and return the first success,
together with which credential produced it. Keys are NEVER logged; error
messages are redacted before they are stored or displayed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable, Optional

from openai import OpenAI

from app.config import AI_GATEWAY_API_KEY, AI_GATEWAY_BASE_URL, OPENAI_API_KEY


@dataclass
class Credential:
    """One labelled LLM credential."""

    label: str          # "ai_gateway" | "openai"
    client: OpenAI


def _redact(text: str) -> str:
    """Remove anything that looks like an API key from a message."""
    text = re.sub(r"(sk|vck|pk)[-_][A-Za-z0-9*_\-]{3,}", r"\1-***", text)
    return text


def credentials() -> list[Credential]:
    """All configured credentials, gateway first."""
    creds: list[Credential] = []

    if AI_GATEWAY_API_KEY:
        kwargs: dict[str, Any] = {"api_key": AI_GATEWAY_API_KEY}
        if AI_GATEWAY_BASE_URL:
            kwargs["base_url"] = AI_GATEWAY_BASE_URL
        creds.append(Credential("ai_gateway", OpenAI(**kwargs)))

    if OPENAI_API_KEY and OPENAI_API_KEY != AI_GATEWAY_API_KEY:
        creds.append(Credential("openai", OpenAI(api_key=OPENAI_API_KEY)))

    return creds


def primary() -> Optional[Credential]:
    """First available credential (used for client existence checks)."""
    all_creds = credentials()
    return all_creds[0] if all_creds else None


def configured_labels() -> list[str]:
    """Labels of all configured credentials (for status endpoints)."""
    return [c.label for c in credentials()]


def create_chat_completion(**kwargs: Any) -> tuple[Optional[Any], Optional[str], list[str]]:
    """Try each credential until one succeeds.

    Returns:
        (response, credential_label, errors)
        response is None when every credential failed.
    """
    errors: list[str] = []
    for cred in credentials():
        try:
            response = cred.client.chat.completions.create(**kwargs)
            return response, cred.label, errors
        except Exception as exc:  # auth failure, rate limit, network, ...
            errors.append(f"{cred.label}: {type(exc).__name__}: {_redact(str(exc))[:160]}")
    return None, None, errors
