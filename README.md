# 30 seconds bench

Benchmark LLMs on the [30 Seconds](https://en.wikipedia.org/wiki/30_Seconds_(game)) word game via self-play.

One model explains a secret word. The same model guesses from the growing explanation, step by step. Primary score: **tokens of explanation needed before a correct guess** (lower is better).

## Setup

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

Create a `.env` with an OpenAI-compatible endpoint:

```bash
OPENAI_API_KEY=...
OPENAI_BASE_URL=https://api.featherless.ai/v1
```

## Usage

Single round:

```bash
uv run play bamboozle --model zai-org/GLM-5.2
```

Full grid (`words.txt` × `models.txt` → `results/`):

```bash
uv run run-bench
uv run run-bench --skip-existing
```

Scoreboard (solve rate, then median tokens-to-guess):

```bash
uv run scoreboard
```

## Widget

Replay solved runs in the browser:

```bash
uv run sync-widget          # refresh widget/catalog.json from results/
uv run export-widget        # bake widget/embed.html for blogs
```

Open `widget/index.html` locally, or drop `widget/embed.html` into a post.

## Lists

| File | Role |
| --- | --- |
| `words.txt` | secret words (one per line) |
| `models.txt` | OpenAI-compatible model IDs |

The guesser is forced to call a `submit` tool each turn (`pass` or `guess` + word). Logged guesses still use `...` for passes. Guesses are normalized (case, punctuation, diacritics).
