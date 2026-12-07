# Skills do CommitPet para agentes de código

As três pastas contêm o **mesmo `SKILL.md`** (o padrão aberto de skills usado pelo
Claude Code, OpenCode e Codex). O que muda é onde instalar:

```bash
# Claude Code (global) - ou .claude/skills/ dentro do projeto
cp -r claude-code/commitpet ~/.claude/skills/

# OpenCode (global) - ou .opencode/skills/ dentro do projeto
cp -r opencode/commitpet ~/.config/opencode/skills/

# Codex (global) - ou .agents/skills/ dentro do projeto
cp -r codex/commitpet ~/.codex/skills/
```

> Curiosidade: o OpenCode também lê automaticamente `~/.claude/skills` e
> `~/.agents/skills` - então uma instalação só pode servir para os três.

Depois de instalar, peça em linguagem natural, por exemplo:

- "roda uma revisão do CommitPet neste arquivo"
- "faz um check sem IA antes de eu commitar"
- "como está meu bichinho do CommitPet?"

O skill orienta o agente a rodar `commitpet review` (ou `python -m commitpet` a
partir de um checkout local) e a interpretar os achados: `✚ bug`, `▲ risco` e
`• aviso`. Ele também avisa que a revisão só acontece com o pet bem alimentado
(commit recente) - o agente nunca deve commitar sozinho.
