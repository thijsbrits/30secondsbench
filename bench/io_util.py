"""Small file helpers for word/model lists."""

from __future__ import annotations

from pathlib import Path


def load_lines(path: Path) -> list[str]:
    lines: list[str] = []
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        lines.append(line)
    return lines
