"""Monta o cartão do pet para exibir no terminal."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from . import art, pet
from .colors import Paint
from .reactions import Reaction

MOOD_COLORS = {
    "feliz": "yellow",
    "neutro": "cyan",
    "triste": "blue",
    "faminto": "red",
    "dormindo": "gray",
}

LEFT_WIDTH = 26


@dataclass
class CardData:
    """Tudo o que o cartão precisa saber para se desenhar."""

    name: str
    stage_index: int
    level: int
    xp_in_level: int
    xp_needed: int
    mood: str
    hunger: int
    streak: int
    total_commits: int
    commits_today: int
    reaction: Optional[Reaction]
    subject: Optional[str]
    achievements_unlocked: int
    achievements_total: int
    xp_gained: int = 0
    next_achievements: List[str] = field(default_factory=list)
    owner: Optional[str] = None


def _bar(value: int, total: int, width: int = 20) -> str:
    if total <= 0:
        return "░" * width
    ratio = max(0.0, min(1.0, value / total))
    filled = int(round(ratio * width))
    return "█" * filled + "░" * (width - filled)


def _hunger_color(hunger: int) -> str:
    if hunger >= 70:
        return "red"
    if hunger >= 40:
        return "yellow"
    return "green"


def _plural(count: int, singular: str, plural: str) -> str:
    return "{} {}".format(count, singular if count == 1 else plural)


def short(text: str, limit: int) -> str:
    """Encurta um texto em uma linha só."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def _greeting(owner: str, mood: str) -> str:
    messages = {
        "feliz": "Oi, {}! Que bom te ver. ♥",
        "neutro": "Oi, {}.",
        "triste": "{}, senti sua falta...",
        "faminto": "{}, estou com fome de commits!",
        "dormindo": "z z z ... (volto depois, {})",
    }
    return messages.get(mood, "Oi, {}.").format(owner)


def render_card(data: CardData, paint: Paint) -> str:
    """Desenha a ficha completa do pet."""
    mood_color = MOOD_COLORS.get(data.mood, "cyan")
    lines: List[str] = []

    if data.owner:
        lines.append("  " + paint(_greeting(data.owner, data.mood), "magenta"))
        lines.append("")

    for line in art.render_art(data.stage_index, data.mood):
        lines.append(paint(line, mood_color, dim=data.mood == "dormindo"))
    lines.append("")

    lines.append(
        "  {}  ·  {}  ·  {}".format(
            paint(data.name, bold=True),
            paint("nível {}".format(data.level), "magenta"),
            paint(pet.STAGE_TITLES[data.stage_index], "gray"),
        )
    )
    xp_bar = _bar(data.xp_in_level, data.xp_needed, 20)
    lines.append(
        "  XP  {}  {}/{}".format(paint(xp_bar, "yellow"), data.xp_in_level, data.xp_needed)
    )
    lines.append("")

    left = "humor  {}".format(pet.MOOD_LABELS.get(data.mood, data.mood))
    right = "fome  {}  {}%".format(_bar(data.hunger, 100, 10), data.hunger)
    lines.append(
        "  "
        + paint(left.ljust(LEFT_WIDTH), mood_color)
        + paint(right, _hunger_color(data.hunger))
    )

    left = "streak  ♥ {}".format(_plural(data.streak, "dia", "dias"))
    right = "commits  {}  ({} hoje)".format(data.total_commits, data.commits_today)
    lines.append("  " + paint(left.ljust(LEFT_WIDTH), "yellow") + paint(right, "cyan"))
    lines.append("")

    if data.reaction is not None and data.subject:
        lines.append(
            "  {} {}  {}".format(
                paint(data.reaction.symbol, "magenta", bold=True),
                data.reaction.phrase,
                paint("· " + short(data.subject, 34), "gray"),
            )
        )
    else:
        lines.append(
            "  " + paint("Nenhum commit ainda. Faça o primeiro e o ovo choca!", "gray")
        )

    footer = "conquistas  {}/{}".format(data.achievements_unlocked, data.achievements_total)
    if data.xp_gained > 0:
        footer += "      " + paint("+{} XP".format(data.xp_gained), "green", bold=True)
    lines.append("  " + footer)

    if data.next_achievements:
        lines.append(
            "  " + paint("próximas: " + ", ".join(data.next_achievements), "gray")
        )

    return "\n".join(lines)
