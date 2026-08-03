"""OpenAI-compatible client setup from environment."""

import os
import sys

from dotenv import load_dotenv
from openai import OpenAI

EXTRA_BODY = {"chat_template_kwargs": {"enable_thinking": False}}


def require_env() -> None:
    load_dotenv()
    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit("Set OPENAI_API_KEY in .env")
    if not os.environ.get("OPENAI_BASE_URL"):
        sys.exit("Set OPENAI_BASE_URL in .env")


def make_client() -> OpenAI:
    require_env()
    return OpenAI()
