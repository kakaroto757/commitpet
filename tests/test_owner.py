"""Testes do dono do pet: hash de senha e bloqueio por tentativas."""

import unittest

from commitpet import owner
from commitpet.state import RepoState


class PasswordTests(unittest.TestCase):
    def test_hash_and_verify(self):
        stored = owner.hash_password("segredo")
        self.assertTrue(owner.verify_password("segredo", stored))
        self.assertFalse(owner.verify_password("errada", stored))

    def test_never_stores_plain_text(self):
        stored = owner.hash_password("segredo")
        self.assertNotIn("segredo", stored)
        self.assertTrue(stored.startswith("pbkdf2_sha256$"))

    def test_different_salts_each_time(self):
        self.assertNotEqual(owner.hash_password("x"), owner.hash_password("x"))

    def test_same_salt_same_hash(self):
        salt = b"0" * 16
        self.assertEqual(owner.hash_password("x", salt), owner.hash_password("x", salt))

    def test_missing_or_malformed_secret(self):
        self.assertFalse(owner.verify_password("x", None))
        self.assertFalse(owner.verify_password("x", ""))
        self.assertFalse(owner.verify_password("x", "lixo"))
        self.assertFalse(owner.verify_password("x", "md5$1$aa$bb"))


class LockTests(unittest.TestCase):
    def test_locks_after_three_failures(self):
        state = RepoState()
        now = 1000.0
        owner.register_failure(state, now)
        owner.register_failure(state, now)
        self.assertEqual(owner.lock_remaining(state, now), 0)
        owner.register_failure(state, now)
        self.assertEqual(owner.lock_remaining(state, now), owner.LOCK_SECONDS)
        self.assertEqual(owner.lock_remaining(state, now + 30), 30)
        self.assertEqual(owner.lock_remaining(state, now + 999), 0)

    def test_success_clears_lock(self):
        state = RepoState(failures=2, locked_until=5000.0)
        owner.register_success(state)
        self.assertEqual(state.failures, 0)
        self.assertEqual(state.locked_until, 0.0)


if __name__ == "__main__":
    unittest.main()
