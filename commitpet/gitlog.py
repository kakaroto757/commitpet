"""Leitura de commits de um repositório git usando a CLI do git."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

FIELD = "\x1f"
RECORD = "\x1e"


class GitError(RuntimeError):
    """Erro ao chamar o git ou ao ler o repositório."""


@dataclass(frozen=True)
class Commit:
    """Um commit resumido: hash, data de autoria e assunto."""

    hash: str
    timestamp: int
    subject: str


def _run(repo: Path, *args: str) -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except FileNotFoundError as exc:
        raise GitError(
            "Git não encontrado. Instale o git para o CommitPet funcionar."
        ) from exc
    if result.returncode != 0:
        message = result.stderr.strip() or "erro desconhecido do git"
        raise GitError("Não consegui ler o repositório: {}".format(message))
    return result.stdout


def find_repo(path: Path) -> Optional[Path]:
    """Acha a raiz do repositório que contém ``path`` (ou None)."""
    path = Path(path)
    if not path.exists():
        return None
    try:
        output = _run(path, "rev-parse", "--show-toplevel")
    except GitError:
        return None
    output = output.strip()
    return Path(output) if output else None


def has_commits(repo: Path) -> bool:
    """Diz se o repositório já tem pelo menos um commit."""
    try:
        _run(repo, "rev-parse", "--verify", "HEAD")
    except GitError:
        return False
    return True


def read_commits(repo: Path, limit: int = 500) -> List[Commit]:
    """Lê até ``limit`` commits, do mais novo para o mais antigo."""
    if not has_commits(repo):
        return []
    fmt = "%H{f}%at{f}%s{r}".format(f=FIELD, r=RECORD)
    output = _run(repo, "log", "--max-count={}".format(limit), "--pretty=format:" + fmt)
    commits = []
    for record in output.split(RECORD):
        record = record.strip("\n")
        if not record:
            continue
        parts = record.split(FIELD)
        if len(parts) != 3:
            continue
        sha, timestamp, subject = parts
        try:
            commits.append(Commit(hash=sha, timestamp=int(timestamp), subject=subject))
        except ValueError:
            continue
    return commits


def list_files(repo: Path) -> List[Path]:
    """Arquivos rastreados pelo git (respeita o .gitignore)."""
    output = _run(repo, "ls-files")
    return [repo / line for line in output.splitlines() if line]
