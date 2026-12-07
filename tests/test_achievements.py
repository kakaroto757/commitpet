"""Testes das conquistas."""

import unittest
from datetime import date

from commitpet import achievements as ach


def snapshot(**overrides):
    base = dict(
        total_commits=1,
        commits_today=0,
        streak=0,
        level=1,
        stage="filhote",
        has_midnight_commit=False,
        has_weekend_commit=False,
    )
    base.update(overrides)
    return ach.Snapshot(**base)


class AchievementTests(unittest.TestCase):
    def test_first_commit(self):
        unlocked = {}
        fresh = ach.new_achievements(snapshot(total_commits=1), unlocked, date(2024, 5, 10))
        self.assertEqual([a.id for a in fresh], ["primeiro"])
        self.assertEqual(unlocked, {"primeiro": "2024-05-10"})

    def test_does_not_unlock_twice(self):
        unlocked = {"primeiro": "2024-05-10"}
        fresh = ach.new_achievements(snapshot(total_commits=1), unlocked, date(2024, 5, 10))
        self.assertEqual(fresh, [])

    def test_unlocks_many_at_once(self):
        unlocked = {}
        fresh = ach.new_achievements(
            snapshot(total_commits=100, streak=7, level=5),
            unlocked,
            date(2024, 5, 10),
        )
        ids = {a.id for a in fresh}
        self.assertTrue({"primeiro", "dez", "cem", "constancia", "imparavel", "nivel5"} <= ids)

    def test_marathon(self):
        fresh = ach.new_achievements(
            snapshot(commits_today=10), {}, date(2024, 5, 10)
        )
        self.assertIn("maratona", [a.id for a in fresh])

    def test_night_owl_and_weekend(self):
        fresh = ach.new_achievements(
            snapshot(has_midnight_commit=True, has_weekend_commit=True),
            {},
            date(2024, 5, 10),
        )
        ids = {a.id for a in fresh}
        self.assertIn("coruja", ids)
        self.assertIn("fimdesemana", ids)

    def test_legendary(self):
        fresh = ach.new_achievements(snapshot(stage="lendário"), {}, date(2024, 5, 10))
        self.assertIn("lenda", [a.id for a in fresh])

    def test_next_suggestions(self):
        unlocked = {"primeiro": "2024-05-10"}
        nxt = ach.next_achievements(unlocked, limit=2)
        self.assertEqual([a.id for a in nxt], ["dez", "cem"])


if __name__ == "__main__":
    unittest.main()
