"""One-word self-play round: explain, guess, persist."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from openai import OpenAI

from bench.catalog import write_catalog
from bench.explain import stream_explanation
from bench.guess import run_guesses


def now_label() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")


def slug(value: str) -> str:
    return re.sub(r"[^\w.-]+", "_", value).strip("_") or "run"


def default_out_path(word: str, model: str, results_dir: Path = Path("results")) -> Path:
    return results_dir / f"{slug(word)}_{slug(model)}.json"


def play_round(
    client: OpenAI,
    word: str,
    model: str,
    out: Path | None = None,
    *,
    refresh_catalog: bool = True,
) -> dict[str, Any]:
    out = out or default_out_path(word, model)
    started_at = now_label()

    print(f"{started_at} explaining {word!r} with {model}")
    chunks = stream_explanation(client, word, model)
    if not chunks:
        raise RuntimeError(f"No content chunks received from explainer ({model})")

    print(f"guessing with {model}")
    guess_result = run_guesses(client, word, model, chunks)

    result = {
        "word": word,
        "model": model,
        "started_at": started_at,
        **guess_result,
    }

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n")
    if refresh_catalog:
        catalog_path = write_catalog()
        print(f"updated {catalog_path}")

    status = "solved" if result["solved"] else "failed"
    print(
        f"{status} tokens={result['tokens_to_guess']} guesses={result['guesses']} "
        f"silences={result['silences']} steps={result['steps_to_guess']}"
    )
    print(f"wrote {out}")
    return result
