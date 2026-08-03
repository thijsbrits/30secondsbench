"""CLI: run words × models grid into results/."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bench.catalog import write_catalog
from bench.client import make_client
from bench.io_util import load_lines
from bench.round import default_out_path, play_round


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Run a words × models benchmark grid")
    p.add_argument(
        "--words",
        type=Path,
        default=Path("words.txt"),
        help="word list file (default: words.txt)",
    )
    p.add_argument(
        "--models",
        type=Path,
        default=Path("models.txt"),
        help="model list file (default: models.txt)",
    )
    p.add_argument(
        "--skip-existing",
        action="store_true",
        help="skip cells that already have a results JSON",
    )
    return p


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    words = load_lines(args.words)
    models = load_lines(args.models)
    if not words:
        sys.exit(f"No words in {args.words}")
    if not models:
        sys.exit(f"No models in {args.models}")

    jobs = [(word, model) for model in models for word in words]
    client = make_client()
    done = 0
    skipped = 0
    failed = 0

    for i, (word, model) in enumerate(jobs, start=1):
        out = default_out_path(word, model)
        print(f"\n=== [{i}/{len(jobs)}] {model} / {word} ===")
        if args.skip_existing and out.exists():
            print(f"skip existing {out}")
            skipped += 1
            continue
        try:
            play_round(client, word, model, out, refresh_catalog=False)
            done += 1
        except Exception as exc:  # noqa: BLE001 - keep the grid moving
            failed += 1
            print(f"FAILED: {exc}", file=sys.stderr)

    catalog_path = write_catalog()
    print(
        f"\nfinished done={done} skipped={skipped} failed={failed} "
        f"total={len(jobs)} catalog={catalog_path}"
    )


if __name__ == "__main__":
    main()
