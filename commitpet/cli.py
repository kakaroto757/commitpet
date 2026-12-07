"""Interface de linha de comando do CommitPet."""

from __future__ import annotations

import argparse
import getpass
import json
import shutil
import sys
import time
from datetime import date, datetime
from pathlib import Path
from typing import List, Optional, Tuple

from . import __version__, achievements as ach, owner, pet, review
from .colors import Paint
from .gitlog import Commit, GitError, find_repo, list_files, read_commits
from .reactions import react
from .render import CardData, render_card, short
from .state import RepoState, load, save


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="commitpet",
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
        "--version", action="version", version="commitpet {}".format(__version__)
    )
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("status", help="mostra a ficha do pet (padrão)")
    sub.add_parser("pet", help="faz carinho no pet (1x por dia)")
    sub.add_parser("diary", help="diário com os últimos commits")
    sub.add_parser("achievements", help="lista as conquistas")
    check = sub.add_parser("review", help="o pet fareja bugs no seu código (sem IA)")
    check.add_argument(
        "path",
        nargs="?",
        default=None,
        help="arquivo ou pasta para revisar (padrão: o repositório inteiro)",
    )
    check.add_argument("--json", action="store_true", help="saída em JSON (para integrações)")
    rename = sub.add_parser("rename", help="dá um novo nome ao pet")
    rename.add_argument("name", help="novo nome (até 24 caracteres)")
    rewrite = sub.add_parser("owner", help="define o dono do pet (nome e senha)")
    rewrite.add_argument(
        "action",
        nargs="?",
        default="show",
        choices=["show", "set", "login", "passwd", "remove"],
        help="show (padrão), set, login, passwd ou remove",
    )
    rewrite.add_argument("name", nargs="?", default=None, help="nome do dono (para o set)")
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
        raise GitError("Git não encontrado. Instale o git para o CommitPet funcionar.")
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
        owner=state.owner,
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


def _ask_password(prompt: str) -> Optional[str]:
    try:
        return getpass.getpass(prompt)
    except (EOFError, KeyboardInterrupt):
        print()
        return None


def _owner_show(state: RepoState, paint: Paint) -> None:
    print()
    if state.owner:
        print(
            "  O {} pertence a {}.".format(
                paint(state.name, bold=True),
                paint(state.owner, "magenta", bold=True),
            )
        )
        print("  Para trocar a senha: commitpet owner passwd")
    else:
        print("  O {} ainda não tem dono.".format(paint(state.name, bold=True)))
        print("  Use: commitpet owner set SEU-NOME")
    print()


def _owner_set(args: argparse.Namespace, state: RepoState, paint: Paint) -> int:
    if state.owner and state.secret:
        current = _ask_password("  senha atual: ")
        if current is None:
            return 1
        if not owner.verify_password(current, state.secret):
            print("  Senha errada - o pet continua com o dono atual.")
            return 1
    name = (args.name or input("  Seu nome: ")).strip()[:24]
    if not name:
        print("  Preciso de um nome. :)")
        return 1
    first = _ask_password("  nova senha: ")
    if first is None:
        return 1
    if len(first) < owner.MIN_PASSWORD:
        print("  Use pelo menos {} caracteres.".format(owner.MIN_PASSWORD))
        return 1
    second = _ask_password("  repita a senha: ")
    if first != second:
        print("  As senhas não batem.")
        return 1
    state.owner = name
    state.secret = owner.hash_password(first)
    owner.register_success(state)
    print(
        "  Pronto! O pet agora é de {} e vai te chamar assim. ♥".format(
            paint(name, "magenta", bold=True)
        )
    )
    return 0


def _owner_login(state: RepoState, paint: Paint, now: float) -> int:
    if not state.owner or not state.secret:
        print("  O pet ainda não tem dono. Use: commitpet owner set SEU-NOME")
        return 1
    password = _ask_password("  senha: ")
    if password is None:
        return 1
    if owner.verify_password(password, state.secret):
        owner.register_success(state)
        print(
            "  Bem-vindo de volta, {}! ♥".format(
                paint(state.owner, "magenta", bold=True)
            )
        )
        return 0
    owner.register_failure(state, now)
    remaining = owner.lock_remaining(state, now)
    if remaining:
        print("  Senha errada. O pet se trancou por {}s (por precaução).".format(remaining))
    else:
        print(
            "  Senha errada. {} tentativa(s) antes do bloqueio.".format(
                owner.MAX_ATTEMPTS - state.failures
            )
        )
    return 1


def _owner_passwd(state: RepoState, paint: Paint, now: float) -> int:
    if not state.secret:
        print("  O pet ainda não tem dono. Use: commitpet owner set SEU-NOME")
        return 1
    current = _ask_password("  senha atual: ")
    if current is None:
        return 1
    if not owner.verify_password(current, state.secret):
        owner.register_failure(state, now)
        remaining = owner.lock_remaining(state, now)
        if remaining:
            print("  Senha errada. Bloqueado por {}s.".format(remaining))
        else:
            print("  Senha errada.")
        return 1
    first = _ask_password("  nova senha: ")
    if first is None:
        return 1
    if len(first) < owner.MIN_PASSWORD:
        print("  Use pelo menos {} caracteres.".format(owner.MIN_PASSWORD))
        return 1
    second = _ask_password("  repita a nova senha: ")
    if first != second:
        print("  As senhas não batem.")
        return 1
    state.secret = owner.hash_password(first)
    owner.register_success(state)
    print("  Senha trocada. Se alguém sabia a antiga, não sabe mais.")
    return 0


def _owner_remove(state: RepoState, paint: Paint, now: float) -> int:
    if not state.secret:
        print("  O pet não tem dono para remover.")
        return 1
    password = _ask_password("  senha atual: ")
    if password is None:
        return 1
    if not owner.verify_password(password, state.secret):
        owner.register_failure(state, now)
        print("  Senha errada. O dono continua o mesmo.")
        return 1
    state.owner = None
    state.secret = None
    owner.register_success(state)
    print("  Pronto: o pet voltou a ser de ninguém.")
    return 0


def _owner(
    args: argparse.Namespace,
    state: RepoState,
    repos: dict,
    key: str,
    paint: Paint,
    now: float,
) -> int:
    action = args.action or "show"
    if action == "show":
        _owner_show(state, paint)
        return 0
    locked = owner.lock_remaining(state, now)
    if locked:
        print("  O pet está desconfiado. Tente de novo em {}s.".format(locked))
        return 1
    if action == "set":
        code = _owner_set(args, state, paint)
    elif action == "login":
        code = _owner_login(state, paint, now)
    elif action == "passwd":
        code = _owner_passwd(state, paint, now)
    else:
        code = _owner_remove(state, paint, now)
    repos[key] = state
    save(repos)
    return code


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


def _reset(
    args: argparse.Namespace,
    repos: dict,
    key: str,
    repo: Path,
    state: RepoState,
    paint: Paint,
) -> int:
    if key not in repos:
        print("  Não há pet salvo para {}.".format(repo))
        return 0
    if state.owner and state.secret:
        password = _ask_password("  senha do dono para apagar: ")
        if password is None or not owner.verify_password(password, state.secret):
            print("  Senha errada. O pet ficou.")
            return 1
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


_SEVERITY_STYLE = {
    "bug": ("✚", "red"),
    "risco": ("▲", "yellow"),
    "aviso": ("•", "cyan"),
}


def _count(number: int, singular: str, plural: str) -> str:
    return "{} {}".format(number, singular if number == 1 else plural)


def _review(
    repo: Path,
    raw_path: Optional[str],
    state: RepoState,
    commits: List[Commit],
    paint: Paint,
    now_ts: float,
    as_json: bool = False,
) -> int:
    """Revisão estática do código - só acontece com o pet bem alimentado."""
    last_ts = commits[0].timestamp if commits else now_ts
    hunger = pet.hunger_percent(last_ts, now_ts) if commits else 100
    if not as_json:
        print()
    if not commits or hunger >= 50:
        if as_json:
            print(
                json.dumps(
                    {
                        "error": "hungry",
                        "hunger": hunger,
                        "message": "O pet está com fome demais para revisar código. Faça um commit primeiro.",
                    },
                    ensure_ascii=False,
                )
            )
            return 0
        print(
            "  {} está com fome demais para farejar código.".format(
                paint(state.name, bold=True)
            )
        )
        print(
            "  Faça alguns commits e tente de novo. "
            + paint("(fome: {}%)".format(hunger), "gray")
        )
        print()
        return 0

    target = Path(raw_path) if raw_path else repo
    if not target.exists():
        if as_json:
            print(
                json.dumps(
                    {"error": "not_found", "message": "Não achei {}.".format(target)},
                    ensure_ascii=False,
                )
            )
            return 1
        print("  Não achei {}.".format(target))
        print()
        return 1

    files = review.collect_files(target) if raw_path else (list_files(repo) or review.collect_files(repo))
    files = files[: review.MAX_FILES]

    if not as_json:
        print("  {} farejando o código...".format(paint(state.name, bold=True)))
        print()

    reports = []
    for path in files:
        report = review.review_file(path)
        if report is not None:
            reports.append(report)

    totals = {"bug": 0, "risco": 0, "aviso": 0}
    for report in reports:
        for finding in report.findings:
            totals[finding.severity] = totals.get(finding.severity, 0) + 1

    if as_json:
        payload = {
            "files": [
                {
                    "path": str(Path(report.path).resolve()),
                    "language": report.language,
                    "findings": [
                        {
                            "line": finding.line,
                            "severity": finding.severity,
                            "message": finding.message,
                        }
                        for finding in report.findings
                    ],
                }
                for report in reports
            ],
            "summary": {
                "files": len(reports),
                "bug": totals["bug"],
                "risco": totals["risco"],
                "aviso": totals["aviso"],
            },
        }
        print(json.dumps(payload, ensure_ascii=False))
        return 0

    if not reports:
        print("  Nenhum arquivo de código reconhecido para revisar.")
        print()
        return 0

    for report in reports:
        try:
            shown = report.path.relative_to(repo)
        except ValueError:
            shown = report.path
        print(
            "  {}  {}".format(
                paint(str(shown), bold=True),
                paint("({})".format(report.language), "gray"),
            )
        )
        if not report.findings:
            print("    " + paint("nenhum problema encontrado", "green"))
        for finding in report.findings:
            symbol, color = _SEVERITY_STYLE.get(finding.severity, ("•", "gray"))
            print(
                "    linha {:>4}  {}  {}".format(
                    finding.line,
                    paint(symbol, color, bold=True),
                    finding.message,
                )
            )
        print()

    summary = "{} · {} · {} · {}".format(
        _count(len(reports), "arquivo revisado", "arquivos revisados"),
        _count(totals["bug"], "bug", "bugs"),
        _count(totals["risco"], "risco", "riscos"),
        _count(totals["aviso"], "aviso", "avisos"),
    )
    print("  " + paint(summary, "gray"))
    if totals["bug"] or totals["risco"]:
        print("  " + paint("Achei coisas suspeitas - dá uma olhada!", "red"))
    else:
        print("  " + paint("Seu código está cheiroso. ♥", "green"))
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
    if command == "owner":
        return _owner(args, state, repos, key, paint, time.time())
    if command == "reset":
        return _reset(args, repos, key, repo, state, paint)
    if command == "watch":
        return _watch(repo, state, repos, paint, args.interval)

    commits = read_commits(repo)
    now_ts = time.time()

    if command == "review":
        _update(state, commits, today, now_ts)
        repos[key] = state
        save(repos)
        return _review(repo, args.path, state, commits, paint, now_ts, as_json=args.json)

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
