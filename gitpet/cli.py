"""Interface de linha de comando do GitPet."""

from __future__ import annotations

import argparse
import shutil
import sys
import time
from datetime import date, datetime
from pathlib import Path
from typing import List, Optional, Tuple

from . import __version__, achievements as ach, pet
from .colors import Paint
from .gitlog import Commit, GitError, find_repo, read_commits
from .reactions import react
from .render import CardData, render_card, short
from .state import RepoState, load, save


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gitpet",
        description="Um bichinho virtual que vive dos seus commits.",
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=None,
        help="caminho do repositório git (padrão: diretório atual)",
    )
    parser.add_argument("--no-color", action="store_true", help="desliga as cores")
    parser.add_argument(
        "--version", action="version", version="gitpet {}".format(__version__)
    )
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("status", help="mostra a ficha do pet (padrão)")
    sub.add_parser("pet", help="faz carinho no pet (1x por dia)")
    sub.add_parser("diary", help="diário com os últimos commits")
    sub.add_parser("achievements", help="lista as conquistas")
    rename = sub.add_parser("rename", help="dá um novo nome ao pet")
    rename.add_argument("name", help="novo nome (até 24 caracteres)")
    watch = sub.add_parser("watch", help="acompanha o pet em tempo real")
    watch.add_argument(
        "--interval", type=float, default=5.0, help="segundos entre atualizações (padrão: 5)"
    )
    reset = sub.add_parser("reset", help="apaga os dados do pet deste repositório")
    reset.add_argument("--yes", action="store_true", help="não pede confirmação")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    paint = Paint(enabled=False if args.no_color else None)
    try:
        return run(args, paint)
    except GitError as exc:
        print(paint("  x  {}".format(exc), "red"))
        print(
            paint(
                "  Dica: rode dentro de um repositório git ou use --repo CAMINHO.",
                "gray",
            )
        )
        return 1
    except KeyboardInterrupt:
        print()
        return 130
    except BrokenPipeError:
        return 0


def _repo_from_args(args: argparse.Namespace) -> Path:
    path = Path(args.repo) if args.repo else Path.cwd()
    if shutil.which("git") is None:
        raise GitError("Git não encontrado. Instale o git para o GitPet funcionar.")
    if not path.exists():
        raise GitError("O caminho `{}` não existe.".format(path))
    repo = find_repo(path)
    if repo is None:
        raise GitError("`{}` não é um repositório git.".format(path))
    return repo


def _sync(state: RepoState, commits: List[Commit], today: date) -> int:
    """Ganha XP pelos commits que o pet ainda não viu. Devolve o XP ganho."""
    if not commits:
        state.last_commit = None
        return 0
    gained = 0
    if state.last_commit is None:
        streak = pet.current_streak(pet.commit_days(commits), today)
        gained = pet.starter_xp(len(commits), streak)
    else:
        hashes = [commit.hash for commit in commits]
        if state.last_commit in hashes:
            index = hashes.index(state.last_commit)
            for commit in reversed(commits[:index]):
                gained += pet.xp_for_commit(commit.subject)
        else:
            # Histórico reescrito (rebase/force-push): consolo pequeno.
            gained = pet.xp_for_commit(commits[0].subject)
    state.xp += gained
    state.last_commit = commits[0].hash
    return gained


def _update(
    state: RepoState,
    commits: List[Commit],
    today: date,
    now_ts: float,
) -> Tuple[CardData, List[ach.Achievement], int]:
    """Sincroniza XP/conquistas e monta o cartão do pet."""
    gained = _sync(state, commits, today)
    level = pet.level_from_xp(state.xp)
    stage = pet.stage_index(level, has_commits=bool(commits))
    days = pet.commit_days(commits)
    streak = pet.current_streak(days, today)
    today_commits = pet.commits_on(commits, today)

    snapshot = ach.Snapshot(
        total_commits=len(commits),
        commits_today=today_commits,
        streak=streak,
        level=level,
        stage=pet.STAGES[stage],
        has_midnight_commit=any(
            0 <= datetime.fromtimestamp(commit.timestamp).hour < 6 for commit in commits
        ),
        has_weekend_commit=any(
            datetime.fromtimestamp(commit.timestamp).weekday() >= 5 for commit in commits
        ),
    )
    fresh = ach.new_achievements(snapshot, state.achievements, today)

    last_ts = commits[0].timestamp if commits else now_ts
    petted_today = state.last_pet == today.isoformat()
    mood = pet.mood_for(last_ts, now_ts, petted_today) if commits else "neutro"
    _, in_level, needed = pet.progress(state.xp)

    data = CardData(
        name=state.name,
        stage_index=stage,
        level=level,
        xp_in_level=in_level,
        xp_needed=needed,
        mood=mood,
        hunger=pet.hunger_percent(last_ts, now_ts) if commits else 0,
        streak=streak,
        total_commits=len(commits),
        commits_today=today_commits,
        reaction=react(commits[0].subject) if commits else None,
        subject=commits[0].subject if commits else None,
        achievements_unlocked=len(state.achievements),
        achievements_total=len(ach.ACHIEVEMENTS),
        xp_gained=gained,
        next_achievements=[a.title for a in ach.next_achievements(state.achievements)],
    )
    return data, fresh, gained


def _show(data: CardData, fresh: List[ach.Achievement], paint: Paint) -> None:
    print()
    print(render_card(data, paint))
    if fresh:
        print()
        print("  " + paint("★ Novas conquistas", "green", bold=True))
        for achievement in fresh:
            print("    {} {}".format(achievement.symbol, achievement.title))
    print()


def _print_achievements(state: RepoState, paint: Paint) -> None:
    print()
    print("  " + paint("Conquistas de {}".format(state.name), bold=True))
    print()
    for achievement in ach.ACHIEVEMENTS:
        if achievement.id in state.achievements:
            mark = paint("[x]", "green", bold=True)
            when = paint("  ({})".format(state.achievements[achievement.id]), "gray")
        else:
            mark = paint("[ ]", "gray")
            when = ""
        print(
            "  {} {}  {}  {}{}".format(
                mark,
                achievement.symbol,
                achievement.title.ljust(18),
                paint(achievement.description, "gray"),
                when,
            )
        )
    print()


def _print_diary(commits: List[Commit], paint: Paint) -> None:
    print()
    print("  " + paint("Diário do pet", bold=True))
    print()
    if not commits:
        print("  O diário está em branco: nenhum commit ainda.")
        print()
        return
    for commit in commits[:7]:
        when = datetime.fromtimestamp(commit.timestamp).strftime("%d/%m")
        reaction = react(commit.subject)
        print(
            "  {} {} {}  {}".format(
                paint(when, "gray"),
                paint(reaction.symbol, "magenta"),
                reaction.phrase,
                paint("· " + short(commit.subject, 40), "gray"),
            )
        )
    print()


def _rename(args: argparse.Namespace, state: RepoState, repos: dict, key: str, paint: Paint) -> int:
    name = " ".join(args.name.split())[:24]
    if not name:
        print("  Escolha um nome de verdade. :)")
        return 1
    state.name = name
    repos[key] = state
    save(repos)
    print("  O pet agora se chama {}.".format(paint(name, "magenta", bold=True)))
    return 0


def _reset(args: argparse.Namespace, repos: dict, key: str, repo: Path, paint: Paint) -> int:
    if key not in repos:
        print("  Não há pet salvo para {}.".format(repo))
        return 0
    if not args.yes:
        answer = input("  Apagar o pet de {}? [s/N] ".format(repo))
        if answer.strip().lower() not in ("s", "sim", "y", "yes"):
            print("  Nada foi apagado.")
            return 0
    del repos[key]
    save(repos)
    print("  Pet apagado. Um novo ovo aparecerá no próximo commit.")
    return 0


def _watch(
    repo: Path,
    state: RepoState,
    repos: dict,
    paint: Paint,
    interval: float,
) -> int:
    interval = interval if interval and interval > 0 else 5.0
    key = str(repo)
    try:
        while True:
            commits = read_commits(repo)
            data, fresh, _ = _update(state, commits, date.today(), time.time())
            repos[key] = state
            save(repos)
            sys.stdout.write("\033[2J\033[H")
            sys.stdout.write(render_card(data, paint) + "\n")
            for achievement in fresh:
                sys.stdout.write("  ★ Nova conquista: {}\n".format(achievement.title))
            sys.stdout.write(
                paint("\n  Ctrl+C para sair · atualiza a cada {}s\n".format(interval), "gray")
            )
            sys.stdout.flush()
            time.sleep(interval)
    except KeyboardInterrupt:
        print()
        return 0


def run(args: argparse.Namespace, paint: Paint) -> int:
    repo = _repo_from_args(args)
    key = str(repo)
    repos = load()
    state = repos.get(key, RepoState())
    today = date.today()
    command = args.command or "status"

    if command == "rename":
        return _rename(args, state, repos, key, paint)
    if command == "reset":
        return _reset(args, repos, key, repo, paint)
    if command == "watch":
        return _watch(repo, state, repos, paint, args.interval)

    commits = read_commits(repo)
    now_ts = time.time()

    if command == "achievements":
        _update(state, commits, today, now_ts)
        repos[key] = state
        save(repos)
        _print_achievements(state, paint)
        return 0

    if command == "diary":
        _update(state, commits, today, now_ts)
        repos[key] = state
        save(repos)
        _print_diary(commits, paint)
        return 0

    if command == "pet":
        today_iso = today.isoformat()
        already = state.last_pet == today_iso
        if already:
            print(
                "  {} já recebeu carinho hoje. Ele agradece, mas quer commits!".format(
                    paint(state.name, bold=True)
                )
            )
        else:
            state.last_pet = today_iso
            state.xp += 5
            print(
                "  Você fez carinho em {}. {} +5 XP".format(
                    paint(state.name, bold=True), paint("♥", "magenta")
                )
            )
        data, fresh, _ = _update(state, commits, today, now_ts)
        repos[key] = state
        save(repos)
        _show(data, fresh, paint)
        return 0

    data, fresh, _ = _update(state, commits, today, now_ts)
    repos[key] = state
    save(repos)
    _show(data, fresh, paint)
    return 0
