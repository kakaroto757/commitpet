"""Arte ASCII do pet, por estágio e humor."""

from __future__ import annotations

from typing import Dict, List

EYES = {
    "feliz": "^.^",
    "neutro": "o.o",
    "triste": ";.;",
    "faminto": "o.O",
    "dormindo": "-.-",
}

EXTRAS = {
    "feliz": " ♥",
    "neutro": "",
    "triste": " .",
    "faminto": " !",
    "dormindo": " z z",
}

# Cada estágio é uma lista de linhas com {eyes} e {extra}.
STAGE_ART: Dict[int, List[str]] = {
    0: [
        "    .---.",
        "   /     \\",
        "  |  . .  |",
        "   \\     /",
        "    `---'",
    ],
    1: [
        "     /\\_/\\",
        "    ( {eyes} ){extra}",
        "     \\___/",
    ],
    2: [
        "     /\\___/\\",
        "    ( {eyes}  ){extra}",
        "     \\_____/",
        "      /   \\",
    ],
    3: [
        "    /\\_____/\\",
        "   ( {eyes}    ){extra}",
        "    \\_______/",
        "     /     \\",
        "    (       )",
    ],
    4: [
        "     _/\\_/\\_",
        "    /       \\",
        "   ( {eyes}     ){extra}",
        "    \\_______/",
        "     /     \\",
        "    *       *",
    ],
}


def render_art(stage: int, mood: str) -> List[str]:
    """Linhas de arte para o estágio e humor atuais."""
    stage = max(0, min(stage, len(STAGE_ART) - 1))
    eyes = EYES.get(mood, EYES["neutro"])
    extra = EXTRAS.get(mood, "")
    lines = STAGE_ART[stage]
    if stage == 0:
        return list(lines)
    return [line.format(eyes=eyes, extra=extra) for line in lines]
