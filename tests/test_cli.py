"""Testes de ponta a ponta da linha de comando."""

import contextlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from commitpet.cli import main

GIT = shutil.which("git")


@unittest.skipUnless(GIT, "git não está instalado")
class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name) / "home"
        self.home.mkdir()
        patcher = mock.patch.dict(os.environ, {"COMMITPET_HOME": str(self.home)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.repo = Path(self.tmp.name) / "projeto"
        self.repo.mkdir()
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

    def commit(self, message):
        (self.repo / "f.txt").write_text(message, encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-q", "-m", message)

    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["--repo", str(self.repo), "--no-color", *args])
        return code, out.getvalue()

    def test_status_on_empty_repo(self):
        code, out = self.run_cli()
        self.assertEqual(code, 0)
        self.assertIn("Commitinho", out)
        self.assertIn("Nenhum commit ainda", out)

    def test_status_creates_state(self):
        self.commit("feat: primeira tela")
        code, out = self.run_cli()
        self.assertEqual(code, 0)
        self.assertIn("nível", out)
        self.assertTrue((self.home / "state.json").exists())

    def test_xp_is_not_counted_twice(self):
        self.commit("feat: primeira tela")
        self.run_cli()
        _, out = self.run_cli()
        self.assertNotIn("+", out.split("conquistas")[-1].split("\n")[0])

    def test_rename(self):
        code, out = self.run_cli("rename", "Mimi")
        self.assertEqual(code, 0)
        self.assertIn("Mimi", out)
        _, out = self.run_cli()
        self.assertIn("Mimi", out)

    def test_pet_once_per_day(self):
        self.commit("fix: algo")
        _, out = self.run_cli("pet")
        self.assertIn("+5 XP", out)
        _, out = self.run_cli("pet")
        self.assertIn("já recebeu carinho hoje", out)

    def test_diary(self):
        self.commit("fix: algo")
        code, out = self.run_cli("diary")
        self.assertEqual(code, 0)
        self.assertIn("Diário do pet", out)
        self.assertIn("vi um bug morrer", out)

    def test_achievements_list(self):
        code, out = self.run_cli("achievements")
        self.assertEqual(code, 0)
        self.assertIn("Primeiro passo", out)

    def run_cli_with(self, args, passwords=None):
        out = io.StringIO()
        with contextlib.ExitStack() as stack:
            if passwords is not None:
                stack.enter_context(
                    mock.patch("commitpet.cli.getpass.getpass", side_effect=passwords)
                )
            with contextlib.redirect_stdout(out):
                code = main(["--repo", str(self.repo), "--no-color", *args])
        return code, out.getvalue()

    def test_owner_set_and_greeting(self):
        self.commit("feat: algo")
        code, out = self.run_cli_with(["owner", "set", "Davi"], passwords=["1234", "1234"])
        self.assertEqual(code, 0)
        self.assertIn("Davi", out)
        _, out = self.run_cli()
        self.assertIn("Oi, Davi!", out)

    def test_owner_login(self):
        self.run_cli_with(["owner", "set", "Davi"], passwords=["1234", "1234"])
        code, out = self.run_cli_with(["owner", "login"], passwords=["1234"])
        self.assertEqual(code, 0)
        self.assertIn("Bem-vindo de volta", out)
        code, _ = self.run_cli_with(["owner", "login"], passwords=["errada"])
        self.assertEqual(code, 1)

    def test_owner_locks_after_three_wrong_passwords(self):
        self.run_cli_with(["owner", "set", "Davi"], passwords=["1234", "1234"])
        for _ in range(3):
            self.run_cli_with(["owner", "login"], passwords=["errada"])
        code, out = self.run_cli_with(["owner", "login"], passwords=["1234"])
        self.assertEqual(code, 1)
        self.assertIn("desconfiado", out)

    def test_owner_passwd(self):
        self.run_cli_with(["owner", "set", "Davi"], passwords=["1234", "1234"])
        code, _ = self.run_cli_with(["owner", "passwd"], passwords=["1234", "5678", "5678"])
        self.assertEqual(code, 0)
        code, _ = self.run_cli_with(["owner", "login"], passwords=["5678"])
        self.assertEqual(code, 0)

    def test_reset_requires_password_when_owned(self):
        self.run_cli_with(["owner", "set", "Davi"], passwords=["1234", "1234"])
        code, out = self.run_cli_with(["reset", "--yes"], passwords=["errada"])
        self.assertEqual(code, 1)
        self.assertIn("O pet ficou", out)
        code, _ = self.run_cli_with(["reset", "--yes"], passwords=["1234"])
        self.assertEqual(code, 0)

    def test_review_json(self):
        self.commit("feat: algo")
        bad = self.repo / "bugado.py"
        bad.write_text("import os\n", encoding="utf-8")
        code, out = self.run_cli("review", "--json", str(bad))
        self.assertEqual(code, 0)
        payload = json.loads(out.strip())
        self.assertEqual(payload["summary"]["aviso"], 1)
        self.assertEqual(payload["files"][0]["language"], "Python")
        self.assertTrue(payload["files"][0]["path"].endswith("bugado.py"))

    def test_outside_repo_fails(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["--repo", str(self.home), "--no-color"])
        self.assertEqual(code, 1)
        self.assertIn("não é um repositório", out.getvalue())


if __name__ == "__main__":
    unittest.main()
