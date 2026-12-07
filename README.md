<div align="center">

# 🐾 CommitPet

**A terminal virtual pet that grows with your git commits.**

[![Python](https://img.shields.io/badge/python-3.8%2B-blue)](#)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Zero dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)](#)
[![Tests](https://img.shields.io/badge/tests-130%20passing-brightgreen)](#)

</div>

CommitPet lives inside your repository: it hatches with your first commit, grows with every new one, gets hungry when you go quiet for days, sleeps late at night and unlocks achievements along the way. Pure Python, zero dependencies.

```
     /\_/\
    ( ^.^ ) ♥
     \___/

  Commitinho  ·  nível 1  ·  filhote curioso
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
git clone https://github.com/kakaroto757/commitpet.git
cd commitpet
python -m commitpet            # já funciona, sem instalar nada
```

Or install the `commitpet` command (from the cloned folder):

```bash
pipx install .             # com pipx
# ou
pip install .
```

Once it's on PyPI this will be just `pipx install commitpet`.

Requirements: Python 3.8+ and `git` on your `PATH`.

## Usage

Run it inside any git repository:

```bash
commitpet                     # ficha do pet (status)
commitpet pet                 # carinho: +5 XP, 1x por dia
commitpet diary               # diário do pet com os últimos commits
commitpet achievements        # lista as conquistas
commitpet review              # o pet fareja bugs no seu código (sem IA)
commitpet review app.py       # revisa um arquivo ou pasta específica
commitpet owner               # mostra o dono do pet
commitpet owner set SEU-NOME  # adota o pet (define nome e senha)
commitpet owner login         # entra com a senha
commitpet owner passwd        # troca a senha
commitpet rename Mimi         # dá um novo nome ao pet
commitpet watch               # acompanha o pet em tempo real
commitpet reset               # apaga o pet deste repositório
```

Global options:

```bash
commitpet --repo ~/projects/api   # usa outro repositório
commitpet --no-color             # sem cores (NO_COLOR também funciona)
commitpet --version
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

Your pet is stored per repository in `~/.commitpet/state.json` (override the folder with `COMMITPET_HOME`). Everything is local - nothing is sent anywhere.

## Code review (no AI)

When the pet is well fed (a commit in the last ~3 days), it sniffs your code for bugs:

```bash
commitpet review            # o repositório inteiro
commitpet review caminho/   # uma pasta
commitpet review app.py     # um arquivo
```

All checks are deterministic static analysis - no AI, no network, no dependencies:

- **Python:** syntax errors, mutable default arguments, bare/silent `except`, `== None`, `is` with literals, duplicated dict keys, unused imports, unreachable code, `open()` without `with`, `eval`/`exec`, `shell=True`...
- **JavaScript / TypeScript:** `==`/`!=`, `var`, assignment inside `if`, empty `catch`, unbalanced brackets, `eval`, leftover `debugger`.
- **C / C++ / Java / C# / Go / Rust / PHP:** unsafe functions (`gets`, `strcpy`, `sprintf`...), assignment inside conditions, empty `catch`, `.unwrap()` in Rust, `panic()` in Go, unbalanced brackets.
- **Shell:** unquoted `rm -rf $VAR`, `eval`.
- **JSON:** invalid syntax and duplicate keys. **TOML:** invalid syntax. **YAML:** tabs in indentation. **SQL:** `UPDATE`/`DELETE` without `WHERE`, `SELECT *`. **Markdown:** unclosed code fences.

If the pet is too hungry it refuses - feed it with commits first. 🍖

Machine-readable output: `commitpet review --json` prints a JSON payload (`files` with `path`, `language`, `findings`, plus a `summary`) - that's what the editor integrations use.

## VS Code extension

`editors/vscode/` is a zero-dependency, no-build VS Code extension: it runs the no-AI review on the current file or the whole repo, shows findings as editor diagnostics (Problems panel), and keeps a pet status bar.

Install the packaged file `editors/vscode/commitpet-vscode-0.2.0.vsix` via **Extensions → ... → Install from VSIX...**, or try it in dev mode:

```bash
code --extensionDevelopmentPath=editors/vscode
```

## Agent skills (Claude Code, OpenCode, Codex)

CommitPet ships as an agent skill: your coding agent can run the no-AI review for you (and show your pet). The same `SKILL.md` works across tools - only the install folder changes:

```bash
# Claude Code
cp -r integrations/claude-code/commitpet ~/.claude/skills/

# OpenCode
cp -r integrations/opencode/commitpet ~/.config/opencode/skills/

# Codex
cp -r integrations/codex/commitpet ~/.codex/skills/
```

Then just ask your agent: *"run a CommitPet review on this file"*. Details in [integrations/README.md](integrations/README.md).

## Owner (dono do pet)

The pet can belong to someone, and then it greets you by name:

```bash
commitpet owner set Davi   # adota o pet (pede uma senha, digitada escondida)
commitpet owner login      # valida a senha
commitpet owner passwd     # troca a senha (precisa da atual)
commitpet owner remove     # o pet volta a ser de ninguém (precisa da senha)
```

The password is stored as a salted **PBKDF2 hash** - never in plain text - and three wrong attempts lock it for a minute. As with a real account, whoever knows the password can change it (and that includes adopting the pet). Destructive commands like `reset` ask for the password when the pet has an owner.

> Honest warning: this is toy protection. Anyone with access to `~/.commitpet/state.json` can edit or delete the pet's data - a local password cannot protect a file from whoever owns the machine.

## Project layout

```
commitpet/
├── commitpet/
│   ├── art.py            # arte ASCII de cada estágio e humor
│   ├── achievements.py   # regras das conquistas
│   ├── cli.py            # comandos do terminal
│   ├── colors.py         # cores ANSI (com NO_COLOR)
│   ├── gitlog.py         # leitura dos commits via git
│   ├── pet.py            # níveis, humor, fome, streak
│   ├── reactions.py      # reações às mensagens de commit
│   ├── render.py         # o cartão do pet
│   ├── review.py         # análise estática de código (sem IA)
│   └── state.py          # estado em JSON em ~/.commitpet
├── tests/                # unittest, sem dependências
├── integrations/        # skills para Claude Code, OpenCode e Codex
├── editors/vscode/      # extensão do VS Code (JS puro, sem build)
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

Ideas that would make CommitPet even better:

- new reactions for commit messages (or a `--lang en` translation)
- new achievements, ASCII stages and moods
- more static checks and languages for `review`
- terminal animations (ASCII frames)
- exporting your pet as an SVG for your GitHub profile README
- a "shared pet" that follows you across repositories

Open an issue or send a PR. Seja gentil - o pet está vendo. 🐾

## License

[MIT](LICENSE)

---

## 🇧🇷 Português

**Um bichinho virtual de terminal que cresce com os seus commits.**

O CommitPet vive dentro do seu repositório: ele choca no primeiro commit, evolui a cada commit novo, sente fome se você passar dias sem commitar, dorme de madrugada e desbloqueia conquistas. Python puro, zero dependências.

```bash
git clone https://github.com/kakaroto757/commitpet.git
cd commitpet
python -m commitpet --repo ~/meu-projeto
```

Comandos: `commitpet` (ficha), `pet` (carinho 1x por dia), `diary`, `achievements`, `review` (revisão de código sem IA, com o pet bem alimentado), `owner` (dono do pet, com nome e senha), `rename NOME`, `watch`, `reset`.

Também vira **skill de agente** para Claude Code, OpenCode e Codex: copie a pasta de `integrations/` para o diretório de skills da sua ferramenta e peça "roda uma revisão do CommitPet neste arquivo".

E tem **extensão de VS Code** em `editors/vscode/` (JavaScript puro, sem build): instale o `commitpet-vscode-0.1.0.vsix` e ganhe diagnósticos no editor + barra de status do pet.

Rodar os testes:

```bash
python -m unittest discover -s tests -v
```
