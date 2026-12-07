"""Cores ANSI com respeito a NO_COLOR e terminais sem suporte."""

from __future__ import annotations

import os
import sys
from typing import Optional

RESET = "\033[0m"

FOREGROUND = {
    "black": 30,
    "red": 31,
    "green": 32,
    "yellow": 33,
    "blue": 34,
    "magenta": 35,
    "cyan": 36,
    "white": 37,
    "gray": 90,
}


def supports_color() -> bool:
    """Diz se a saída atual aceita cores ANSI."""
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    if os.environ.get("TERM") == "dumb":
        return False
    return bool(getattr(sys.stdout, "isatty", lambda: False)())


class Paint:
    """Pinta texto com cores ANSI (ou devolve o texto puro)."""

    def __init__(self, enabled: Optional[bool] = None) -> None:
        self.enabled = supports_color() if enabled is None else enabled

    def __call__(
        self,
        text: str,
        color: Optional[str] = None,
        bold: bool = False,
        dim: bool = False,
    ) -> str:
        if not self.enabled:
            return text
        codes = []
        if bold:
            codes.append("1")
        if dim:
            codes.append("2")
        if color in FOREGROUND:
            codes.append(str(FOREGROUND[color]))
        if not codes:
            return text
        return "\033[{}m{}{}".format(";".join(codes), text, RESET)
