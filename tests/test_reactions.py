"""Testes das reações do pet às mensagens de commit."""

import unittest

from commitpet.reactions import DEFAULT, react


class ReactionTests(unittest.TestCase):
    def test_fix(self):
        self.assertEqual(react("fix: login").symbol, "✚")

    def test_case_insensitive(self):
        self.assertEqual(react("FIX: login").symbol, "✚")

    def test_portuguese_keyword(self):
        self.assertEqual(react("corrige typo no README").symbol, "✚")

    def test_feature(self):
        self.assertEqual(react("feat: nova tela").symbol, "★")

    def test_merge(self):
        self.assertEqual(react("Merge branch 'main'").symbol, "◇")

    def test_unknown_falls_back(self):
        self.assertEqual(react("xyz"), DEFAULT)

    def test_phrase_is_friendly(self):
        self.assertTrue(react("docs: readme").phrase)


if __name__ == "__main__":
    unittest.main()
