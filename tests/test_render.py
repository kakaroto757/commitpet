"""Testes do cartão do pet no terminal."""

import unittest

from commitpet.colors import Paint
from commitpet.reactions import Reaction
from commitpet.render import CardData, _bar, render_card, short


def card(**overrides):
    base = dict(
        name="Commitinho",
        stage_index=1,
        level=2,
        xp_in_level=40,
        xp_needed=200,
        mood="feliz",
        hunger=10,
        streak=2,
        total_commits=12,
        commits_today=1,
        reaction=Reaction("✚", "vi um bug morrer"),
        subject="fix: login",
        achievements_unlocked=2,
        achievements_total=10,
        xp_gained=15,
        next_achievements=["Maratonista"],
    )
    base.update(overrides)
    return CardData(**base)


class BarTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(_bar(0, 100, 10), "░" * 10)

    def test_full(self):
        self.assertEqual(_bar(100, 100, 10), "█" * 10)

    def test_half(self):
        self.assertEqual(_bar(50, 100, 10), "█" * 5 + "░" * 5)

    def test_clamps(self):
        self.assertEqual(_bar(150, 100, 10), "█" * 10)
        self.assertEqual(_bar(-5, 100, 10), "░" * 10)

    def test_zero_total(self):
        self.assertEqual(_bar(10, 0, 4), "░░░░")


class ShortTests(unittest.TestCase):
    def test_keeps_short_text(self):
        self.assertEqual(short("fix: login", 20), "fix: login")

    def test_truncates_with_ellipsis(self):
        result = short("uma mensagem de commit bem longa demais", 10)
        self.assertEqual(len(result), 10)
        self.assertTrue(result.endswith("…"))

    def test_collapses_whitespace(self):
        self.assertEqual(short("a  b\n c", 20), "a b c")


class CardTests(unittest.TestCase):
    def setUp(self):
        self.paint = Paint(enabled=False)

    def test_contains_the_pet_and_stats(self):
        text = render_card(card(), self.paint)
        self.assertIn("Commitinho", text)
        self.assertIn("nível 2", text)
        self.assertIn("40/200", text)
        self.assertIn("commits  12  (1 hoje)", text)
        self.assertIn("vi um bug morrer", text)
        self.assertIn("+15 XP", text)

    def test_no_commits_message(self):
        text = render_card(card(reaction=None, subject=None), self.paint)
        self.assertIn("Nenhum commit ainda", text)

    def test_owner_greeting(self):
        text = render_card(card(owner="Davi"), self.paint)
        self.assertIn("Oi, Davi!", text)

    def test_greeting_changes_with_mood(self):
        text = render_card(card(owner="Davi", mood="faminto"), self.paint)
        self.assertIn("fome de commits", text)

    def test_colors_do_not_break_when_enabled(self):
        text = render_card(card(), Paint(enabled=True))
        self.assertIn("\033[", text)


if __name__ == "__main__":
    unittest.main()
