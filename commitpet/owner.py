"""Dono do pet: nome e senha (guardada com hash, nunca em texto puro).

Aviso honesto: isto é proteção de brinquedo. Quem tiver acesso ao arquivo
~/.commitpet/state.json pode editar ou apagar tudo. Serve para o pet saber
de quem ele é e para evitar acidentes - não é segurança de verdade.
"""

from __future__ import annotations

import hashlib
import hmac
import os
from typing import Optional

from .state import RepoState

ITERATIONS = 200_000
MAX_ATTEMPTS = 3
LOCK_SECONDS = 60
MIN_PASSWORD = 4


def hash_password(password: str, salt: Optional[bytes] = None) -> str:
    """Gera o hash da senha com sal aleatório (PBKDF2, só stdlib)."""
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return "pbkdf2_sha256${}${}${}".format(ITERATIONS, salt.hex(), digest.hex())


def verify_password(password: str, stored: Optional[str]) -> bool:
    """Confere a senha contra o hash guardado (comparação em tempo constante)."""
    if not stored:
        return False
    try:
        algorithm, iterations, salt_hex, digest_hex = stored.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations),
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest.hex(), digest_hex)


def lock_remaining(state: RepoState, now: float) -> int:
    """Segundos restantes de bloqueio (0 = liberado)."""
    if not state.locked_until:
        return 0
    return max(0, int(round(state.locked_until - now)))


def register_failure(state: RepoState, now: float) -> None:
    """Conta uma senha errada; na terceira, tranca por um minuto."""
    state.failures += 1
    if state.failures >= MAX_ATTEMPTS:
        state.locked_until = now + LOCK_SECONDS
        state.failures = 0


def register_success(state: RepoState) -> None:
    """Senha certa: zera as tentativas e o bloqueio."""
    state.failures = 0
    state.locked_until = 0.0
