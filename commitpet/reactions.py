"""Transforma mensagens de commit no que o pet tem a dizer."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Reaction:
    """Reação do pet: um símbolo e uma frase."""

    symbol: str
    phrase: str


# (palavras-chave, símbolo, frase) - a primeira regra que casar vence.
RULES: Tuple[Tuple[Tuple[str, ...], str, str], ...] = (
    (("fix", "bug", "corrig", "hotfix", "erro"), "✚", "vi um bug morrer"),
    (("feat", "add", "novo", "nova", "implement", "cri"), "★", "ganhei um brinquedo novo"),
    (("refactor", "refator", "clean", "limp"), "≡", "você arrumou a casa"),
    (("test", "teste", "spec"), "✓", "fez um checkup em mim"),
    (("doc", "readme", "coment"), "✎", "ganhei uma historinha nova"),
    (("revert", "rollback", "desfaz"), "↺", "fiquei tonto com a volta no tempo"),
    (("wip", "tmp", "hack", "gambiarra"), "~", "isso aí foi meio dolorido"),
    (("style", "lint", "format", "black", "prettier"), "✦", "me deixou mais bonito"),
    (("perf", "optim", "rapid", "cache"), "»", "fiquei mais rápido"),
    (("chore", "dep", "bump", "update", "version", "requirement"), "▣", "chegou encomenda"),
    (("merge",), "◇", "juntei os pedaços"),
    (("del", "remove", "rm ", "drop"), "−", "algo sumiu do meu quarto"),
    (("init", "first", "começ", "start"), "○", "foi o começo de tudo"),
)

DEFAULT = Reaction("•", "vi você trabalhar um pouquinho")


def react(subject: str) -> Reaction:
    """Escolhe a reação do pet para uma mensagem de commit."""
    text = subject.lower()
    for keywords, symbol, phrase in RULES:
        if any(keyword in text for keyword in keywords):
            return Reaction(symbol, phrase)
    return DEFAULT
