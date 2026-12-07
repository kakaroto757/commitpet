[README.md](https://github.com/user-attachments/files/35992289/README.md)
<div align="center">

# 🐾 commitPet

**A terminal virtual pet that grows with your git commits.**

[![Python](https://img.shields.io/badge/python-3.8%2B-blue)](#)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Zero dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)](#)
[![Tests](https://img.shields.io/badge/tests-74%20passing-brightgreen)](#)

</div>

GitPet lives inside your repository: it hatches with your first commit, grows with every new one, gets hungry when you go quiet for days, sleeps late at night and unlocks achievements along the way. Pure Python, zero dependencies.

```
     /\_/\
    ( ^.^ ) ♥
     \___/

  Gitinho  ·  nível 1  ·  filhote curioso
  XP  ████████░░░░░░░░░░░░  40/100

  humor  feliz              fome  ░░░░░░░░░░  0%
  streak  ♥ 1 dia           commits  7  (7 hoje)

  ✚ vi um bug morrer  · fix: corrige bug no login
  conquistas  1/10      +40 XP
  próximas: Punhado de commits, Centurião
```

> The pet currently speaks Portuguese (it's a Brazilian pet 🇧🇷). Adding other languages is a great first contribution.

## Installation

```bash
git clone https://github.com/SEU-USUARIO/gitpet.git
cd gitpet
python -m gitpet            # já funciona, sem instalar nada
```

Or install the `gitpet` command (from the cloned folder):

```bash
pipx install .             # com pipx
# ou
pip install .
```

Once it's on PyPI this will be just `pipx install gitpet`.

Requirements: Python 3.8+ and `git` on your `PATH`.

## Usage

Run it inside any git repository:

```bash
gitpet                     # ficha do pet (status)
gitpet pet                 # carinho: +5 XP, 1x por dia
gitpet diary               # diário do pet com os últimos commits
gitpet achievements        # lista as conquistas
gitpet rename Mimi         # dá um novo nome ao pet
gitpet watch               # acompanha o pet em tempo real
gitpet reset               # apaga o pet deste repositório
```

Global options:

```bash
gitpet --repo ~/projects/api   # usa outro repositório
gitpet --no-color             # sem cores (NO_COLOR também funciona)
gitpet --version
```

## How it works

Every run reads your `git log` and updates your pet:

| O que acontece | Efeito no pet |
| --- | --- |
| Novo commit | +10 XP (+5 se a mensagem tiver `fix`, `bug`, `feat`, `add` ou `test`) |
| Primeira visita a um repositório | XP de herança pelo histórico já existente |
| Dias sem commitar | Fome sobe e o humor piora |
| Commits em dias seguidos | Streak 🔥 |
| Commit de madrugada | O pet dorme de 23h às 6h (e ganha a conquista Coruja) |

**Levels:** each level needs `50 · (n-1) · n` total XP (level 2 at 100, level 3 at 300, level 4 at 600...).

**Stages:**

| Nível | Estágio |
| --- | --- |
| sem commits | 🥚 ovo |
| 1+ | filhote |
| 4+ | jovem |
| 6+ | adulto |
| 9+ | lendário |

**Achievements:** Primeiro passo, Punhado de commits, Centurião, Maratonista, Constância, Imparável, Coruja, Fim de semana, Nível 5 and Lenda.

Your pet is stored per repository in `~/.gitpet/state.json` (override the folder with `GITPET_HOME`). Everything is local - nothing is sent anywhere.

## Project layout

```
gitpet/
├── gitpet/
│   ├── art.py            # arte ASCII de cada estágio e humor
│   ├── achievements.py   # regras das conquistas
│   ├── cli.py            # comandos do terminal
│   ├── colors.py         # cores ANSI (com NO_COLOR)
│   ├── gitlog.py         # leitura dos commits via git
│   ├── pet.py            # níveis, humor, fome, streak
│   ├── reactions.py      # reações às mensagens de commit
│   ├── render.py         # o cartão do pet
│   └── state.py          # estado em JSON em ~/.gitpet
├── tests/                # unittest, sem dependências
├── .github/workflows/    # CI rodando em Python 3.8 até 3.13
├── pyproject.toml
└── README.md
```

## Development

No dependencies at all - the test suite uses the standard library:

```bash
python -m unittest discover -s tests -v
```

## Contributing

Ideas that would make GitPet even better:

- new reactions for commit messages (or a `--lang en` translation)
- new achievements, ASCII stages and moods
- terminal animations (ASCII frames)
- exporting your pet as an SVG for your GitHub profile README
- a "shared pet" that follows you across repositories

Open an issue or send a PR. Seja gentil - o pet está vendo. 🐾

## License

[MIT](LICENSE)

---

## 🇧🇷 Português

**Um bichinho virtual de terminal que cresce com os seus commits.**

O GitPet vive dentro do seu repositório: ele choca no primeiro commit, evolui a cada commit novo, sente fome se você passar dias sem commitar, dorme de madrugada e desbloqueia conquistas. Python puro, zero dependências.

```bash
git clone https://github.com/SEU-USUARIO/gitpet.git
cd gitpet
python -m gitpet --repo ~/meu-projeto
```

Comandos: `gitpet` (ficha), `pet` (carinho 1x por dia), `diary`, `achievements`, `rename NOME`, `watch`, `reset`.

Rodar os testes:

```bash
python -m unittest discover -s tests -v
```
