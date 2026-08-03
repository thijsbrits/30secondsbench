"""Stream an explanation for a secret word."""

from __future__ import annotations

import json

from openai import OpenAI

from bench.client import (
    create_params,
    extra_body_for,
    is_chat_template_error,
    mark_extra_body_unsupported,
)
from bench.prompts import EXPLAIN_SYSTEM
from bench.retry import TransientAPIError, with_retries


def content_delta(raw: str) -> str | None:
    """Return content delta, or raise on SSE error payloads."""
    if not raw.startswith("data: "):
        return None
    payload = raw[6:]
    if payload == "[DONE]":
        return None
    try:
        chunk = json.loads(payload)
    except json.JSONDecodeError:
        return None

    if chunk.get("object") == "error" or "error" in chunk:
        err = chunk.get("error") or {}
        message = err.get("message") if isinstance(err, dict) else str(err)
        message = message or "stream error"
        lower = message.lower()
        if "chat_template" in lower:
            raise RuntimeError(message)
        if "busy" in lower or "try again" in lower:
            raise TransientAPIError(message)
        raise RuntimeError(message)

    choices = chunk.get("choices") or []
    if not choices:
        return None
    return choices[0].get("delta", {}).get("content") or None


def _stream_once(client: OpenAI, model: str, messages: list[dict]) -> list[str]:
    chunks: list[str] = []
    params = create_params(model, messages=messages, stream=True)
    try:
        with client.chat.completions.with_streaming_response.create(**params) as response:
            for line in response.iter_lines():
                if not line:
                    continue
                text = content_delta(line)
                if not text:
                    continue
                chunks.append(text)
                print(text, end="", flush=True)
    except Exception as exc:
        if is_chat_template_error(exc):
            mark_extra_body_unsupported(model)
            raise
        raise

    if chunks:
        print()
    return chunks


def stream_explanation(
    client: OpenAI,
    word: str,
    model: str,
    system: str = EXPLAIN_SYSTEM,
) -> list[str]:
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": word},
    ]

    def attempt() -> list[str]:
        try:
            chunks = _stream_once(client, model, messages)
        except TransientAPIError:
            # "Busy" sometimes masks chat_template rejection — retry bare once.
            if extra_body_for(model) is not None:
                mark_extra_body_unsupported(model)
                chunks = _stream_once(client, model, messages)
                if chunks:
                    return chunks
            raise
        except RuntimeError as exc:
            if "chat_template" in str(exc).lower():
                mark_extra_body_unsupported(model)
                chunks = _stream_once(client, model, messages)
            else:
                raise
        except Exception as exc:
            if is_chat_template_error(exc):
                mark_extra_body_unsupported(model)
                chunks = _stream_once(client, model, messages)
            else:
                raise

        if chunks:
            return chunks

        # Empty stream with extra_body can mean a silent reject — retry bare.
        if extra_body_for(model) is not None:
            mark_extra_body_unsupported(model)
            chunks = _stream_once(client, model, messages)
            if chunks:
                return chunks

        raise TransientAPIError(f"No content chunks received from explainer ({model})")

    return with_retries(attempt, label=f"explain {model}")
