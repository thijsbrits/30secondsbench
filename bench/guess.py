"""Guess the secret word from cumulative explanation prefixes."""

from typing import Any

from openai import OpenAI

from bench.client import EXTRA_BODY
from bench.normalize import is_correct, is_pass
from bench.prompts import GUESS_SYSTEM
from bench.tokens import count_tokens


def set_clue(messages: list[dict], clue: str) -> None:
    if messages[-1]["role"] == "user":
        messages[-1]["content"] = clue
    else:
        messages.append({"role": "user", "content": clue})


def run_guesses(
    client: OpenAI,
    word: str,
    model: str,
    chunks: list[str],
    system: str = GUESS_SYSTEM,
) -> dict[str, Any]:
    messages = [{"role": "system", "content": system}]
    accumulated = ""
    guesses_log: list[dict[str, Any]] = []
    guesses = 0
    silences = 0
    solved = False
    tokens_to_guess: int | None = None
    chars_to_guess: int | None = None
    steps_to_guess: int | None = None

    for i, text in enumerate(chunks, start=1):
        accumulated += text
        set_clue(messages, accumulated)
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            extra_body=EXTRA_BODY,
        )
        guess = response.choices[0].message.content or ""
        kept = not is_pass(guess)
        if kept:
            messages.append({"role": "assistant", "content": guess})
            guesses += 1
        else:
            silences += 1
        correct = is_correct(guess, word)
        row = {
            "step": i,
            "prefix": accumulated,
            "guess": guess,
            "kept": kept,
            "correct": correct,
            "tokens": count_tokens(accumulated),
        }
        guesses_log.append(row)
        print(f"[{i}/{len(chunks)}]")
        print(f"  in:  {accumulated}")
        print(f"  out: {guess}" + ("" if kept else " (pass)"))
        if correct:
            solved = True
            tokens_to_guess = row["tokens"]
            chars_to_guess = len(accumulated)
            steps_to_guess = i
            print(f"guessed at step {i}")
            break

    return {
        "solved": solved,
        "tokens_to_guess": tokens_to_guess,
        "chars_to_guess": chars_to_guess,
        "steps_to_guess": steps_to_guess,
        "guesses": guesses,
        "silences": silences,
        "explanation": accumulated,
        "guesses_log": guesses_log,
    }
