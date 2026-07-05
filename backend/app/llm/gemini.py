"""Gemini LLM client (google-genai SDK) with graceful degradation.

If no API key is configured or the SDK is unavailable, calls return a
deterministic fallback so the CV pipeline keeps operating — the platform
degrades to rule-based analysis instead of crashing.
"""

import asyncio
import json
import logging
from typing import Any

from app.core.config import settings

logger = logging.getLogger(__name__)

_client = None
_client_checked = False


def _get_client():
    global _client, _client_checked
    if _client_checked:
        return _client
    _client_checked = True
    if not settings.GEMINI_API_KEY or settings.GEMINI_API_KEY.startswith("YOUR_"):
        logger.warning("GEMINI_API_KEY not configured — LLM reasoning disabled, using rule-based fallback")
        return None
    try:
        from google import genai

        _client = genai.Client(api_key=settings.GEMINI_API_KEY)
    except ImportError:
        logger.warning("google-genai SDK not installed — LLM reasoning disabled")
        _client = None
    return _client


def is_available() -> bool:
    return _get_client() is not None


def _extract_json(text: str) -> dict[str, Any]:
    """Parse JSON from LLM output, tolerating markdown fences."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end != -1:
        text = text[start : end + 1]
    return json.loads(text)


async def generate_json(
    prompt: str,
    image_jpeg: bytes | None = None,
    retries: int = 2,
) -> dict[str, Any] | None:
    """Ask Gemini for a JSON object. Returns None when the LLM is unavailable."""
    client = _get_client()
    if client is None:
        return None

    from google.genai import types

    contents: list[Any] = [prompt]
    if image_jpeg:
        contents.append(types.Part.from_bytes(data=image_jpeg, mime_type="image/jpeg"))

    for attempt in range(retries + 1):
        try:
            response = await client.aio.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=contents,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.3,
                ),
            )
            return _extract_json(response.text or "{}")
        except Exception as exc:  # noqa: BLE001 — any API failure falls back
            logger.warning("Gemini call failed (attempt %d/%d): %s", attempt + 1, retries + 1, exc)
            if attempt < retries:
                await asyncio.sleep(1.5 * (attempt + 1))
    return None


async def generate_text(prompt: str, image_jpeg: bytes | None = None) -> str | None:
    """Free-form text generation. Returns None when the LLM is unavailable."""
    client = _get_client()
    if client is None:
        return None
    from google.genai import types

    contents: list[Any] = [prompt]
    if image_jpeg:
        contents.append(types.Part.from_bytes(data=image_jpeg, mime_type="image/jpeg"))
    try:
        response = await client.aio.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=contents,
            config=types.GenerateContentConfig(temperature=0.4),
        )
        return response.text
    except Exception as exc:  # noqa: BLE001
        logger.warning("Gemini text call failed: %s", exc)
        return None
