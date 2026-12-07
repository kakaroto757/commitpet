"""Regras do bichinho: níveis, estágios, humor, fome e streak."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Iterable, Tuple

STAGES = ("ovo", "filhote", "jovem", "adulto", "lendário")
# O ovo só existe enquanto o repositório não tem commits; depois disso o
# estágio depende do nível.
STAGE_MIN_LEVEL = (1, 1, 4, 6, 9)

STAGE_TITLES = (
    "um ovo misterioso",
    "filhote curioso",
    "jovem aventureiro",
    "veterano do código",
    "lenda do repositório",
)

MOODS = ("feliz", "neutro", "triste", "faminto", "dormindo")

MOOD_LABELS = {
    "feliz": "feliz",
    "neutro": "de boa",
    "triste": "carente",
    "faminto": "faminto",
    "dormindo": "dormindo",
}

# Quanto mais baixo, pior o humor.
MOOD_RANK = {"faminto": 0, "triste": 1, "neutro": 2, "feliz": 3, "dormindo": 4}

KEYWORD_BONUS = ("fix", "bug", "feat", "add", "test", "corrig")


def xp_for_level(level: int) -> int:
    """XP total necessário para chegar a ``level`` (nível 1 = 0)."""
    if level <= 1:
        return 0
    return 50 * (level - 1) * level


def level_from_xp(xp: int) -> int:
    """Descobre o nível atual a partir do XP."""
    level = 1
    while xp_for_level(level + 1) <= max(0, xp):
        level += 1
    return level


def progress(xp: int) -> Tuple[int, int, int]:
    """Retorna (nível, XP dentro do nível, XP necessário para o próximo)."""
    level = level_from_xp(xp)
    base = xp_for_level(level)
    target = xp_for_level(level + 1) - base
    return level, max(0, xp) - base, target


def stage_index(level: int, has_commits: bool = True) -> int:
    """Índice do estágio de evolução para o nível dado."""
    if not has_commits:
        return 0
    index = 1
    for i, minimum in enumerate(STAGE_MIN_LEVEL):
        if level >= minimum:
            index = max(index, i)
    return index


def stage_for_level(level: int, has_commits: bool = True) -> str:
    return STAGES[stage_index(level, has_commits)]


def xp_for_commit(subject: str) -> int:
    """XP ganho por um commit (mensagens 'úteis' valem mais)."""
    xp = 10
    text = subject.lower()
    if any(keyword in text for keyword in KEYWORD_BONUS):
        xp += 5
    return xp


def starter_xp(total_commits: int, streak: int) -> int:
    """XP inicial para quem chega com um repositório já cheio de história."""
    return min(total_commits, 50) * 5 + min(streak, 10) * 5


def mood_for(last_commit_ts: float, now_ts: float, petted_today: bool = False) -> str:
    """Humor do pet baseado na última atividade e na hora do dia."""
    hour = datetime.fromtimestamp(now_ts).hour
    if hour >= 23 or hour < 6:
        mood = "dormindo"
    else:
        days = max(0.0, (now_ts - last_commit_ts) / 86400.0)
        if days < 1:
            mood = "feliz"
        elif days < 3:
            mood = "neutro"
        elif days < 7:
            mood = "triste"
        else:
            mood = "faminto"
    if petted_today and mood != "dormindo":
        mood = {"faminto": "triste", "triste": "neutro", "neutro": "feliz", "feliz": "feliz"}[mood]
    return mood


def hunger_percent(last_commit_ts: float, now_ts: float) -> int:
    """Fome de 0 a 100: chega a 100 depois de 7 dias sem commit."""
    days = max(0.0, (now_ts - last_commit_ts) / 86400.0)
    return min(100, int(days / 7.0 * 100))


def commit_days(commits: Iterable) -> list:
    """Dias (date) em que houve commit."""
    return [datetime.fromtimestamp(commit.timestamp).date() for commit in commits]


def current_streak(days: Iterable[date], today: date) -> int:
    """Dias consecutivos com commit, contando de trás para frente."""
    unique = set(days)
    if not unique:
        return 0
    latest = max(unique)
    if (today - latest).days > 1:
        return 0
    streak = 0
    cursor = latest
    while cursor in unique:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def commits_on(commits: Iterable, day: date) -> int:
    """Quantos commits aconteceram em um dia."""
    return sum(1 for commit in commits if datetime.fromtimestamp(commit.timestamp).date() == day)
