"""CLI: aggregate results/ into a model scoreboard."""

from __future__ import annotations

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

from bench.catalog import RESULTS_DIR


def load_results(results_dir: Path) -> list[dict]:
    rows: list[dict] = []
    if not results_dir.is_dir():
        return rows
    for path in sorted(results_dir.glob("*.json")):
        rows.append(json.loads(path.read_text()))
    return rows


def summarize(rows: list[dict], words: set[str] | None = None) -> list[dict]:
    by_model: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        if words is not None and row.get("word") not in words:
            continue
        model = row.get("model") or ""
        if model:
            by_model[model].append(row)

    board: list[dict] = []
    for model, runs in by_model.items():
        solved = [r for r in runs if r.get("solved")]
        tokens = [r["tokens_to_guess"] for r in solved if r.get("tokens_to_guess") is not None]
        board.append(
            {
                "model": model,
                "n": len(runs),
                "solved": len(solved),
                "solve_rate": len(solved) / len(runs) if runs else 0.0,
                "median_tokens": statistics.median(tokens) if tokens else None,
                "mean_tokens": statistics.fmean(tokens) if tokens else None,
            }
        )

    board.sort(
        key=lambda r: (
            -(r["solve_rate"]),
            r["median_tokens"] if r["median_tokens"] is not None else 10**9,
            r["model"],
        )
    )
    return board


def format_board(board: list[dict]) -> str:
    headers = ("model", "n", "solved", "solve%", "median tok", "mean tok")
    lines = [
        f"{headers[0]:<40} {headers[1]:>4} {headers[2]:>6} "
        f"{headers[3]:>7} {headers[4]:>10} {headers[5]:>9}"
    ]
    lines.append("-" * len(lines[0]))
    for row in board:
        median = "-" if row["median_tokens"] is None else f"{row['median_tokens']:.1f}"
        mean = "-" if row["mean_tokens"] is None else f"{row['mean_tokens']:.1f}"
        lines.append(
            f"{row['model']:<40} {row['n']:>4} {row['solved']:>6} "
            f"{row['solve_rate'] * 100:>6.1f}% {median:>10} {mean:>9}"
        )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Print median tokens-to-guess scoreboard")
    p.add_argument(
        "--results",
        type=Path,
        default=RESULTS_DIR,
        help="results directory (default: results/)",
    )
    p.add_argument(
        "--words",
        type=Path,
        default=None,
        help="optional word list to filter which runs count",
    )
    return p


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    words = None
    if args.words is not None:
        from bench.io_util import load_lines

        words = set(load_lines(args.words))
    board = summarize(load_results(args.results), words=words)
    if not board:
        raise SystemExit(f"No result JSON files found in {args.results}")
    print(format_board(board))


if __name__ == "__main__":
    main()
