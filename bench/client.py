"""OpenAI-compatible client setup from environment."""

from __future__ import annotations

import os
import sys

from dotenv import load_dotenv
from openai import BadRequestError, OpenAI

EXTRA_BODY = {"chat_template_kwargs": {"enable_thinking": False}}

# Some hosts reject chat_template_kwargs (e.g. Mistral tokenizers).
_EXTRA_BODY_UNSUPPORTED: set[str] = set()

# Known-incompatible families — avoid a wasted 400 / opaque stream error.
_EXTRA_BODY_DENY_PREFIXES = (
    "mistralai/",
)


def require_env() -> None:
    load_dotenv()
    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit("Set OPENAI_API_KEY in .env")
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit("Set OPENAI_BASE_URL in .env")


def make_client() -> OpenAI:
    require_env()
    # Own retries in bench.retry; avoid stacking with the SDK's defaults.
    return OpenAI(max_retries=0)


def extra_body_for(model: str) -> dict | None:
    if model in _EXTRA_BODY_UNSUPPORTED:
        return None
    if any(model.startswith(prefix) for prefix in _EXTRA_BODY_DENY_PREFIXES):
        return None
    return EXTRA_BODY


def mark_extra_body_unsupported(model: str) -> None:
    _EXTRA_BODY_UNSUPPORTED.add(model)


def is_chat_template_error(exc: BaseException) -> bool:
    if not isinstance(exc, BadRequestError):
        return False
    return "chat_template" in str(exc).lower()


def create_params(model: str, **kwargs: object) -> dict:
    """Build chat.completions kwargs, attaching extra_body when supported."""
    params: dict = {"model": model, **kwargs}
    extra = extra_body_for(model)
    if extra is not None:
        params["extra_body"] = extra
    return params
