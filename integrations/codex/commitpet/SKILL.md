---
name: commitpet
description: Deterministic (no-AI) static code review with CommitPet, plus the user's terminal pet status. Use when the user asks for a no-AI review or a second opinion on code, wants a quick bug check before committing, or asks about their CommitPet. Do not use it as a replacement for your own code analysis.
---

# CommitPet

CommitPet is a zero-dependency Python CLI with two jobs:

1. **Static review** - deterministic checks (Python AST, regex, bracket structure) for Python, JS/TS, C-like languages, shell, JSON/TOML/YAML/SQL/Markdown. No AI, no network.
2. **A virtual pet** - fed by git commits, with mood, hunger, XP, stages and achievements.

The review is a fast, independent second opinion. Treat its findings as hints and verify them yourself.

## Running a review

Use the installed command when available:

    commitpet --repo <repo> --no-color review <file-or-dir>

`--repo` and `--no-color` are global flags: they go BEFORE the subcommand.

If `commitpet` is not installed:
- If the CommitPet checkout exists locally: `PYTHONPATH=<checkout> python3 -m commitpet ...`
- Otherwise ask the user first, then: `pipx install git+https://github.com/kakaroto757/commitpet.git`

## Reading the output

- `✚ bug` - likely a real bug (syntax error, duplicate key, mutable default...). Fix or verify now.
- `▲ risco` - security or destructive risk (eval, rm -rf with unquoted variable, DELETE without WHERE...).
- `• aviso` - smell or footgun (unused import, `== None`...). Mention it; do not force a fix.
- Unbalanced brackets and unresolved merge conflict markers are always worth acting on.
- Checks are heuristics: confirm each finding in the code before changing anything.

## Rules

- The pet only reviews when it is "well fed" (a commit in the last ~3 days). If it refuses, relay that and suggest a commit - never commit on your own.
- Never rewrite code just because of an `aviso`; explain and let the user decide.
- Report concisely: group by severity, cite `file:line`, and offer to fix the `bug`s.
- An empty report does not prove the code is correct - say so honestly.
- Optional fun: `commitpet --repo <repo>` shows the pet card; don't let it distract from the task.
