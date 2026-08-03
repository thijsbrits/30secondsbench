"""Stream an explanation for a secret word."""

import json

from openai import OpenAI

from bench.client import EXTRA_BODY
from bench.prompts import EXPLAIN_SYSTEM


def content_delta(raw: str) -> str | None:
    if not raw.startswith("data: "):
        return None
    payload = raw[6:]
    if payload == "[DONE]":
        return None
    try:
        chunk = json.loads(payload)
    except json.JSONDecodeError:
        return None
    choices = chunk.get("choices") or []
    if not choices:
        return None
    return choices[0].get("delta", {}).get("content") or None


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
    chunks: list[str] = []

    with client.chat.completions.with_streaming_response.create(
        model=model,
        messages=messages,
        stream=True,
        extra_body=EXTRA_BODY,
    ) as response:
        for line in response.iter_lines():
            if not line:
                continue
            text = content_delta(line)
            if not text:
                continue
            chunks.append(text)
            print(text, end="", flush=True)

    if chunks:
        print()
    return chunks
