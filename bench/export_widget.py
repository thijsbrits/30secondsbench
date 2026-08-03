"""Bake playthrough results into a self-contained HTML widget for blogs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from bench.catalog import RESULTS_DIR, WIDGET_DIR, build_catalog


def build_html(catalog: dict, css: str, js: str) -> str:
    # Prevent </script> in JSON from breaking the HTML shell.
    payload = json.dumps(catalog, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>30 seconds — playthrough</title>
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link
      href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=Sora:wght@400;600&display=swap"
      rel="stylesheet"
    />
    <style>
{css}
    </style>
  </head>
  <body style="margin:0;padding:1.25rem;background:#f7f7f8;">
    <div id="play"></div>
    <script type="application/json" id="tsp-catalog">{payload}</script>
    <script>
{js}
    </script>
    <script>
      (() => {{
        const catalog = JSON.parse(document.getElementById("tsp-catalog").textContent);
        ThirtySecondsPlay.mountCatalog(document.getElementById("play"), catalog, {{
          autoplay: true,
        }});
      }})();
    </script>
  </body>
</html>
"""


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Export a self-contained playthrough HTML widget from results/"
    )
    p.add_argument(
        "result",
        nargs="?",
        type=Path,
        help="optional single result JSON (default: all files in results/)",
    )
    p.add_argument(
        "-o",
        "--out",
        type=Path,
        default=None,
        help="output HTML path (default: <project>/widget/embed.html)",
    )
    p.add_argument(
        "--results",
        type=Path,
        default=RESULTS_DIR,
        help="results directory when exporting all (default: results/)",
    )
    return p


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    if args.result:
        data = json.loads(args.result.read_text())
        catalog = {
            "runs": [
                {
                    "id": args.result.stem,
                    "word": data.get("word") or args.result.stem,
                    "model": data.get("model") or "",
                    "data": data,
                }
            ]
        }
    else:
        catalog = build_catalog(args.results)
        if not catalog["runs"]:
            raise SystemExit(f"No result JSON files found in {args.results}")

    out = args.out or (WIDGET_DIR / "embed.html")
    css = (WIDGET_DIR / "play.css").read_text()
    js = (WIDGET_DIR / "play.js").read_text()
    html = build_html(catalog, css, js)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html)
    print(f"wrote {out} ({len(catalog['runs'])} run(s))")


if __name__ == "__main__":
    main()
