"""Unit tests for guesser reply parsing fallbacks."""

from __future__ import annotations

import unittest
from types import SimpleNamespace

from bench.guesser_reply import parse_guesser_message, parse_plain_content


def _msg(*, content: str | None = None, tool_args: str | None = None):
    tool_calls = []
    if tool_args is not None:
        tool_calls = [
            SimpleNamespace(
                function=SimpleNamespace(name="submit", arguments=tool_args)
            )
        ]
    return SimpleNamespace(content=content, tool_calls=tool_calls)


class GuesserReplyTests(unittest.TestCase):
    def test_tool_call_guess(self) -> None:
        reply = parse_guesser_message(
            _msg(tool_args='{"action":"guess","word":"bamboozle"}')
        )
        self.assertEqual(reply.action, "guess")
        self.assertEqual(reply.display(), "bamboozle")

    def test_empty_tool_args_falls_back_to_plain_text(self) -> None:
        reply = parse_guesser_message(_msg(content="bamboozle", tool_args=""))
        self.assertEqual(reply.action, "guess")
        self.assertEqual(reply.display(), "bamboozle")

    def test_empty_object_tool_args_falls_back_to_plain_text(self) -> None:
        reply = parse_guesser_message(_msg(content="flatscreen", tool_args="{}"))
        self.assertEqual(reply.action, "guess")
        self.assertEqual(reply.display(), "flatscreen")

    def test_plain_pass_word(self) -> None:
        reply = parse_guesser_message(_msg(content="pass", tool_args=None))
        self.assertEqual(reply.action, "pass")
        self.assertEqual(reply.display(), "...")

    def test_plain_ellipsis(self) -> None:
        reply = parse_guesser_message(_msg(content="...", tool_args=None))
        self.assertEqual(reply.action, "pass")

    def test_rejects_garbage(self) -> None:
        with self.assertRaises(RuntimeError):
            parse_guesser_message(_msg(content="A" * 200, tool_args="{}"))

    def test_parse_plain_hyphenated(self) -> None:
        reply = parse_plain_content("flat-screen")
        self.assertIsNotNone(reply)
        assert reply is not None
        self.assertEqual(reply.word, "flat-screen")


if __name__ == "__main__":
    unittest.main()
