"""Conquistas desbloqueadas pelo que acontece no repositório."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Callable, Dict, List, Tuple


@dataclass(frozen=True)
class Snapshot:
    """Retrato do repositório no momento da checagem."""

    total_commits: int
    commits_today: int
    streak: int
    level: int
    stage: str
    has_midnight_commit: bool
    has_weekend_commit: bool


@dataclass(frozen=True)
class Achievement:
    id: str
    symbol: str
    title: str
    description: str
    unlocked: Callable[[Snapshot], bool]


ACHIEVEMENTS: Tuple[Achievement, ...] = (
    Achievement(
        "primeiro",
        "○",
        "Primeiro passo",
        "O primeiro commit do repositório",
        lambda s: s.total_commits >= 1,
    ),
    Achievement(
        "dez",
        "◆",
        "Punhado de commits",
        "10 commits no repositório",
        lambda s: s.total_commits >= 10,
    ),
    Achievement(
        "cem",
        "★",
        "Centurião",
        "100 commits no repositório",
        lambda s: s.total_commits >= 100,
    ),
    Achievement(
        "maratona",
        "⚡",
        "Maratonista",
        "10 commits num único dia",
        lambda s: s.commits_today >= 10,
    ),
    Achievement(
        "constancia",
        "♥",
        "Constância",
        "3 dias seguidos com commit",
        lambda s: s.streak >= 3,
    ),
    Achievement(
        "imparavel",
        "➤",
        "Imparável",
        "7 dias seguidos com commit",
        lambda s: s.streak >= 7,
    ),
    Achievement(
        "coruja",
        "☾",
        "Coruja",
        "Um commit de madrugada (0h-6h)",
        lambda s: s.has_midnight_commit,
    ),
    Achievement(
        "fimdesemana",
        "☀",
        "Fim de semana",
        "Um commit no sábado ou domingo",
        lambda s: s.has_weekend_commit,
    ),
    Achievement(
        "nivel5",
        "✦",
        "Nível 5",
        "Chegar ao nível 5",
        lambda s: s.level >= 5,
    ),
    Achievement(
        "lenda",
        "♛",
        "Lenda",
        "Evoluir para o estágio lendário",
        lambda s: s.stage == "lendário",
    ),
)


def by_id(achievement_id: str) -> Achievement:
    for achievement in ACHIEVEMENTS:
        if achievement.id == achievement_id:
            return achievement
    raise KeyError(achievement_id)


def new_achievements(
    snapshot: Snapshot,
    unlocked: Dict[str, str],
    today: date,
) -> List[Achievement]:
    """Conquistas que acabaram de ser desbloqueadas (e ainda não estavam)."""
    fresh = []
    for achievement in ACHIEVEMENTS:
        if achievement.id in unlocked:
            continue
        if achievement.unlocked(snapshot):
            unlocked[achievement.id] = today.isoformat()
            fresh.append(achievement)
    return fresh


def next_achievements(unlocked: Dict[str, str], limit: int = 2) -> List[Achievement]:
    """Sugestões de conquistas que ainda faltam."""
    missing = [achievement for achievement in ACHIEVEMENTS if achievement.id not in unlocked]
    return missing[:limit]
