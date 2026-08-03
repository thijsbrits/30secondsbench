"""Structured guesser reply: pass or guess a word."""

from __future__ import annotations

import json
import re
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError, model_validator

from bench.normalize import is_pass

PASS_DISPLAY = "..."

GUESS_TOOL_NAME = "submit"

GUESS_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": GUESS_TOOL_NAME,
        "description": (
            "Submit your turn: pass if you need more explanation, "
            "or guess a single word."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["pass", "guess"],
                    "description": (
                        "pass = wait for more explanation; "
                        "guess = commit a word"
                    ),
                },
                "word": {
                    "type": "string",
                    "description": "Required when action is guess. One word.",
                },
            },
            "required": ["action"],
        },
    },
}

# Force a tool call, but do not pin the function schema — some hosts
# (Gemma on Featherless) return empty arguments with named tool_choice.
TOOL_CHOICE = "required"

_PASS_WORDS = frozenset({"pass", "skip", "wait", "silence"})
_MAX_PLAIN_GUESS_LEN = 64


class GuesserReply(BaseModel):
    action: Literal["pass", "guess"]
    word: str | None = Field(default=None)

    @model_validator(mode="after")
    def validate_word(self) -> GuesserReply:
        if self.action == "pass":
            self.word = None
            return self
        if not self.word or not self.word.strip():
            raise ValueError("word is required when action is guess")
        self.word = self.word.strip()
        return self

    def display(self) -> str:
        return PASS_DISPLAY if self.action == "pass" else self.word or PASS_DISPLAY


def _extract_json_object(text: str) -> str | None:
    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    return match.group(0) if match else None


def parse_plain_content(content: str) -> GuesserReply | None:
    """Accept bare words / pass tokens when a model ignores tools."""
    text = content.strip()
    if not text or len(text) > _MAX_PLAIN_GUESS_LEN:
        return None

    line = text.splitlines()[0].strip().strip("\"'`")
    if not line:
        return None
    if is_pass(line) or line.casefold() in _PASS_WORDS:
        return GuesserReply(action="pass")

    # One surface form: letters/digits plus hyphen or apostrophe.
    if re.fullmatch(r"[\w](?:[\w'-]{0,62}[\w])?", line, flags=re.UNICODE):
        return GuesserReply(action="guess", word=line)
    return None


def _parse_structured(candidate: str) -> GuesserReply | None:
    if not candidate or not candidate.strip():
        return None
    try:
        return GuesserReply.model_validate_json(candidate)
    except ValidationError:
        pass
    try:
        return GuesserReply.model_validate(json.loads(candidate))
    except (ValidationError, json.JSONDecodeError, TypeError):
        return None


def parse_guesser_message(message: Any) -> GuesserReply:
    """Parse a tool call, then JSON content, then plain-text guess/pass."""
    tool_calls = getattr(message, "tool_calls", None) or []
    for call in tool_calls:
        fn = getattr(call, "function", None)
        if fn is None:
            continue
        name = getattr(fn, "name", None)
        if name and name != GUESS_TOOL_NAME:
            continue
        args = getattr(fn, "arguments", None)
        if args is None or not str(args).strip():
            continue
        parsed = _parse_structured(str(args))
        if parsed is not None:
            return parsed

    content = (getattr(message, "content", None) or "").strip()
    candidates = [content]
    extracted = _extract_json_object(content) if content else None
    if extracted and extracted not in candidates:
        candidates.append(extracted)

    for candidate in candidates:
        parsed = _parse_structured(candidate)
        if parsed is not None:
            return parsed

    plain = parse_plain_content(content)
    if plain is not None:
        return plain

    raise RuntimeError(
        "Guesser did not return a structured pass/guess "
        f"(content={content!r}, tool_calls={tool_calls!r})"
    )
