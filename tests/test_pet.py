"""Testes das regras do pet: níveis, estágios, humor, fome e streak."""

import unittest
from datetime import date, datetime, timedelta

from commitpet import pet


class LevelTests(unittest.TestCase):
    def test_starts_at_level_one(self):
        self.assertEqual(pet.level_from_xp(0), 1)
        self.assertEqual(pet.level_from_xp(99), 1)

    def test_level_thresholds(self):
        self.assertEqual(pet.level_from_xp(100), 2)
        self.assertEqual(pet.level_from_xp(299), 2)
        self.assertEqual(pet.level_from_xp(300), 3)

    def test_negative_xp_is_level_one(self):
        self.assertEqual(pet.level_from_xp(-50), 1)

    def test_progress(self):
        level, inside, needed = pet.progress(150)
        self.assertEqual(level, 2)
        self.assertEqual(inside, 50)
        self.assertEqual(needed, 200)

    def test_progress_at_zero(self):
        level, inside, needed = pet.progress(0)
        self.assertEqual((level, inside, needed), (1, 0, 100))


class StageTests(unittest.TestCase):
    def test_egg_only_without_commits(self):
        self.assertEqual(pet.stage_for_level(1, has_commits=False), "ovo")
        self.assertEqual(pet.stage_for_level(1), "filhote")

    def test_evolution(self):
        self.assertEqual(pet.stage_for_level(4), "jovem")
        self.assertEqual(pet.stage_for_level(6), "adulto")
        self.assertEqual(pet.stage_for_level(9), "lendário")

    def test_legendary_is_the_last_stage(self):
        self.assertEqual(pet.stage_for_level(99), "lendário")


class StreakTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(pet.current_streak([], date(2024, 5, 10)), 0)

    def test_consecutive_days(self):
        today = date(2024, 5, 10)
        days = [today, today - timedelta(days=1), today - timedelta(days=2)]
        self.assertEqual(pet.current_streak(days, today), 3)

    def test_yesterday_still_counts(self):
        today = date(2024, 5, 10)
        days = [today - timedelta(days=1), today - timedelta(days=2)]
        self.assertEqual(pet.current_streak(days, today), 2)

    def test_old_streak_expires(self):
        today = date(2024, 5, 10)
        self.assertEqual(pet.current_streak([today - timedelta(days=5)], today), 0)

    def test_gap_breaks_streak(self):
        today = date(2024, 5, 10)
        days = [today, today - timedelta(days=2), today - timedelta(days=3)]
        self.assertEqual(pet.current_streak(days, today), 1)


class MoodTests(unittest.TestCase):
    def setUp(self):
        self.noon = datetime(2024, 5, 10, 12, 0, 0).timestamp()

    def test_happy_after_recent_commit(self):
        self.assertEqual(pet.mood_for(self.noon - 3600, self.noon), "feliz")

    def test_neutral_after_two_days(self):
        self.assertEqual(pet.mood_for(self.noon - 2 * 86400, self.noon), "neutro")

    def test_sad_after_four_days(self):
        self.assertEqual(pet.mood_for(self.noon - 4 * 86400, self.noon), "triste")

    def test_hungry_after_a_week(self):
        self.assertEqual(pet.mood_for(self.noon - 8 * 86400, self.noon), "faminto")

    def test_sleeps_at_night(self):
        night = datetime(2024, 5, 10, 23, 30).timestamp()
        self.assertEqual(pet.mood_for(night, night), "dormindo")

    def test_petting_improves_mood(self):
        sad = self.noon - 4 * 86400
        self.assertEqual(pet.mood_for(sad, self.noon, petted_today=True), "neutro")

    def test_petting_does_not_wake_the_pet(self):
        night = datetime(2024, 5, 10, 23, 30).timestamp()
        self.assertEqual(pet.mood_for(night, night, petted_today=True), "dormindo")


class HungerTests(unittest.TestCase):
    def test_full_belly(self):
        self.assertEqual(pet.hunger_percent(1000, 1000), 0)

    def test_hunger_grows(self):
        self.assertEqual(pet.hunger_percent(1000, 1000 + 7 * 86400), 100)

    def test_is_capped(self):
        self.assertEqual(pet.hunger_percent(0, 10**10), 100)

    def test_never_negative(self):
        self.assertEqual(pet.hunger_percent(2000, 1000), 0)


class XpTests(unittest.TestCase):
    def test_plain_commit(self):
        self.assertEqual(pet.xp_for_commit("style: formatar"), 10)

    def test_helpful_commit_is_worth_more(self):
        self.assertEqual(pet.xp_for_commit("fix: login"), 15)

    def test_starter_xp(self):
        self.assertEqual(pet.starter_xp(1, 0), 5)

    def test_starter_xp_is_capped(self):
        self.assertEqual(pet.starter_xp(50, 10), 300)
        self.assertEqual(pet.starter_xp(500, 100), 300)


class CommitDayTests(unittest.TestCase):
    def test_commit_days_and_counts(self):
        class FakeCommit:
            def __init__(self, timestamp):
                self.timestamp = timestamp

        day = datetime(2024, 5, 10, 9, 0)
        commits = [FakeCommit(day.timestamp()), FakeCommit(day.timestamp() + 3600)]
        self.assertEqual(pet.commit_days(commits), [day.date(), day.date()])
        self.assertEqual(pet.commits_on(commits, day.date()), 2)
        self.assertEqual(pet.commits_on(commits, date(2024, 5, 9)), 0)


if __name__ == "__main__":
    unittest.main()
