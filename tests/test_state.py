"""Testes do estado persistente do pet."""

import os
import tempfile
import unittest
from unittest import mock

from commitpet import state


class StateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        patcher = mock.patch.dict(os.environ, {"COMMITPET_HOME": self.tmp.name})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_missing_file_is_empty(self):
        self.assertEqual(state.load(), {})

    def test_corrupt_file_is_empty(self):
        state.state_path().write_text("{not json", encoding="utf-8")
        self.assertEqual(state.load(), {})

    def test_unexpected_json_is_empty(self):
        state.state_path().write_text('["nada a ver"]', encoding="utf-8")
        self.assertEqual(state.load(), {})

    def test_roundtrip(self):
        repos = {
            "/tmp/repo": state.RepoState(
                name="Mimi",
                xp=42,
                last_commit="abc123",
                achievements={"dez": "2024-05-10"},
                last_pet="2024-05-10",
            )
        }
        state.save(repos)
        self.assertEqual(state.load(), repos)

    def test_save_leaves_no_temp_files(self):
        state.save({"/tmp/repo": state.RepoState()})
        leftovers = [name for name in os.listdir(self.tmp.name) if name != "state.json"]
        self.assertEqual(leftovers, [])

    def test_bad_entries_are_ignored(self):
        state.state_path().write_text(
            '{"repos": {"/tmp/repo": {"xp": "muito", "name": null}}}', encoding="utf-8"
        )
        loaded = state.load()
        self.assertEqual(loaded["/tmp/repo"].xp, 0)
        self.assertEqual(loaded["/tmp/repo"].name, state.DEFAULT_NAME)


if __name__ == "__main__":
    unittest.main()
