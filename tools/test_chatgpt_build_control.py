#!/usr/bin/env python3
"""Focused policy tests for the ChatGPT build-control command."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chatgpt_build_control import parse_confirmation


class ConfirmationTests(unittest.TestCase):
    def test_accepts_exact_command_and_sha(self):
        sha = "a" * 40
        self.assertEqual(parse_confirmation(f"/padavan-build-all CONFIRM {sha}"), sha)

    def test_rejects_other_commands(self):
        for body in (
            "/padavan-build-all",
            "/padavan-build-all CONFIRM " + "a" * 39,
            "/padavan-build-all CONFIRM " + "A" * 40,
            "please /padavan-build-all CONFIRM " + "a" * 40,
            "/padavan-build-all CONFIRM " + "a" * 40 + "\n/build another",
        ):
            with self.subTest(body=body), self.assertRaises(ValueError):
                parse_confirmation(body)


if __name__ == "__main__":
    unittest.main()
