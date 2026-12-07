"""Estado persistente do pet, guardado em JSON em ~/.commitpet."""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Optional

STATE_VERSION = 1
DEFAULT_NAME = "Commitinho"


def state_dir() -> Path:
    """Pasta de estado (sobrescrevível com COMMITPET_HOME, útil em testes)."""
    custom = os.environ.get("COMMITPET_HOME")
    return Path(custom) if custom else Path.home() / ".commitpet"


def state_path() -> Path:
    return state_dir() / "state.json"


@dataclass
class RepoState:
    """Tudo o que o pet lembra de um repositório."""

    name: str = DEFAULT_NAME
    xp: int = 0
    last_commit: Optional[str] = None
    achievements: Dict[str, str] = field(default_factory=dict)
    last_pet: Optional[str] = None
    owner: Optional[str] = None
    secret: Optional[str] = None
    failures: int = 0
    locked_until: float = 0.0


def _as_state(data: dict) -> RepoState:
    achievements = {}
    raw_achievements = data.get("achievements")
    if isinstance(raw_achievements, dict):
        achievements = {str(key): str(value) for key, value in raw_achievements.items()}
    try:
        xp = int(data.get("xp", 0))
    except (TypeError, ValueError):
        xp = 0
    try:
        failures = int(data.get("failures", 0))
    except (TypeError, ValueError):
        failures = 0
    try:
        locked_until = float(data.get("locked_until", 0.0))
    except (TypeError, ValueError):
        locked_until = 0.0
    name = data.get("name")
    owner = data.get("owner")
    secret = data.get("secret")
    return RepoState(
        name=str(name) if name else DEFAULT_NAME,
        xp=max(0, xp),
        last_commit=data.get("last_commit") or None,
        achievements=achievements,
        last_pet=data.get("last_pet") or None,
        owner=str(owner) if owner else None,
        secret=str(secret) if secret else None,
        failures=max(0, failures),
        locked_until=max(0.0, locked_until),
    )


def _as_dict(state: RepoState) -> dict:
    return {
        "name": state.name,
        "xp": state.xp,
        "last_commit": state.last_commit,
        "achievements": dict(state.achievements),
        "last_pet": state.last_pet,
        "owner": state.owner,
        "secret": state.secret,
        "failures": state.failures,
        "locked_until": state.locked_until,
    }


def load() -> Dict[str, RepoState]:
    """Carrega todos os pets por caminho de repositório (nunca quebra)."""
    try:
        raw = json.loads(state_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    repos = raw.get("repos")
    if not isinstance(repos, dict):
        return {}
    result = {}
    for path, data in repos.items():
        if isinstance(data, dict):
            result[str(path)] = _as_state(data)
    return result


def save(repos: Dict[str, RepoState]) -> None:
    """Salva o estado de forma atômica."""
    directory = state_dir()
    directory.mkdir(parents=True, exist_ok=True)
    payload = {
        "version": STATE_VERSION,
        "repos": {path: _as_dict(state) for path, state in repos.items()},
    }
    handle_fd, temp_path = tempfile.mkstemp(dir=str(directory), prefix="state-", suffix=".json")
    try:
        with os.fdopen(handle_fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(temp_path, state_path())
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)
