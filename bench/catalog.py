"""Build a widget catalog from result JSON files."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "results"
WIDGET_DIR = ROOT / "widget"
CATALOG_PATH = WIDGET_DIR / "catalog.json"


def load_runs(results_dir: Path = RESULTS_DIR) -> list[dict]:
    runs: list[dict] = []
    if not results_dir.is_dir():
        return runs
    for path in sorted(results_dir.glob("*.json")):
        data = json.loads(path.read_text())
        runs.append(
            {
                "id": path.stem,
                "word": data.get("word") or path.stem,
                "model": data.get("model") or "",
                "data": data,
            }
        )
    return runs


def build_catalog(results_dir: Path = RESULTS_DIR) -> dict:
    return {"runs": load_runs(results_dir)}


def write_catalog(
    results_dir: Path = RESULTS_DIR,
    out: Path = CATALOG_PATH,
) -> Path:
    catalog = build_catalog(results_dir)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(catalog, indent=2) + "\n")
    return out
