"""Guess normalization and correctness checks."""

import re
import unicodedata


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.casefold()
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def is_pass(guess: str) -> bool:
    g = guess.strip()
    return g in {"...", "…"} or re.fullmatch(r"[.…]{2,}", g) is not None


def is_correct(guess: str, word: str) -> bool:
    if is_pass(guess):
        return False
    g = normalize(guess)
    w = normalize(word)
    if not w:
        return False
    if g == w or g.replace(" ", "") == w.replace(" ", ""):
        return True
    return re.search(rf"\b{re.escape(w)}\b", g) is not None
