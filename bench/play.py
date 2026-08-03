"""CLI: one-word self-play benchmark round."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bench.client import make_client
from bench.round import default_out_path, play_round


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Play one 30-seconds self-play round")
    p.add_argument("word", help="secret word to explain and guess")
    p.add_argument("--model", required=True, help="model used for explainer and guesser")
    p.add_argument(
        "-o",
        "--out",
        type=Path,
        default=None,
        help="result JSON path (default: results/{word}_{model}.json)",
    )
    return p


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    out = args.out or default_out_path(args.word, args.model)
    try:
        play_round(make_client(), args.word, args.model, out)
    except RuntimeError as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
