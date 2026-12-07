"""Testes de leitura de commits com um repositório git de verdade."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from commitpet.gitlog import find_repo, read_commits

GIT = shutil.which("git")


@unittest.skipUnless(GIT, "git não está instalado")
class GitLogTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "pet@example.com")
        self.git("config", "user.name", "CommitPet Test")

    def git(self, *args):
        subprocess.run(
            ["git", "-C", str(self.repo), *args],
            check=True,
            capture_output=True,
            text=True,
        )

    def commit(self, message, content):
        (self.repo / "file.txt").write_text(content, encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-q", "-m", message)

    def test_empty_repo_has_no_commits(self):
        self.assertEqual(read_commits(self.repo), [])

    def test_reads_commits_newest_first(self):
        self.commit("first", "1")
        self.commit("second", "2")
        commits = read_commits(self.repo)
        self.assertEqual([c.subject for c in commits], ["second", "first"])
        self.assertTrue(all(c.hash for c in commits))
        self.assertTrue(all(c.timestamp > 0 for c in commits))

    def test_limit(self):
        for i in range(3):
            self.commit("commit {}".format(i), str(i))
        self.assertEqual(len(read_commits(self.repo, limit=2)), 2)

    def test_find_repo_from_subdirectory(self):
        sub = self.repo / "a" / "b"
        sub.mkdir(parents=True)
        self.assertEqual(find_repo(sub), self.repo.resolve())

    def test_find_repo_rejects_non_repo(self):
        with tempfile.TemporaryDirectory() as other:
            self.assertIsNone(find_repo(Path(other)))

    def test_find_repo_rejects_missing_path(self):
        self.assertIsNone(find_repo(self.repo / "não-existe"))


if __name__ == "__main__":
    unittest.main()
