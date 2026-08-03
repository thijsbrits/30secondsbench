"""Sync results/ into widget/catalog.json for the playthrough picker."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from bench.catalog import RESULTS_DIR, write_catalog


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Refresh widget catalog from results/")
    p.add_argument(
        "--results",
        type=Path,
        default=RESULTS_DIR,
        help="results directory (default: results/)",
    )
    return p


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    out = write_catalog(args.results)
    runs = len(json.loads(out.read_text())["runs"])
    print(f"wrote {out} ({runs} run{'s' if runs != 1 else ''})")


if __name__ == "__main__":
    main()
