# CommitPet para VS Code

Extensão para **programadores raiz**: o [CommitPet](https://github.com/kakaroto757/commitpet) no seu editor, sem frescura.

- **Sem build, sem bundler, sem dependências** - JavaScript puro rodando direto.
- **Sem telemetria** - nada sai da sua máquina.
- **Revisão sem IA** - análise estática determinística (AST do Python, regex e estrutura).

## O que ela faz

| Comando | O que acontece |
| --- | --- |
| **CommitPet: Mostrar o gato 🐾** | Abre o painel com o gato em pixel art, o balão "miau miau miau" e a lista de bugs - clique em **ir** para pular até a linha ou **corrigir** nos casos seguros |
| **CommitPet: Revisar arquivo atual (sem IA)** | Roda `commitpet review --json` no arquivo aberto e mostra os achados como sublinhados no editor + painel Problems |
| **CommitPet: Revisar repositório (sem IA)** | Revisa todos os arquivos rastreados pelo git |
| **CommitPet: Mostrar o pet** | Mostra a ficha do bichinho (nível, humor, fome, streak) no canal de saída |
| **CommitPet: Abrir terminal do pet** | Abre `commitpet watch` num terminal - o bicho atualiza em tempo real |
| **CommitPet: Fazer carinho** | `commitpet pet` (+5 XP, 1x por dia) |

A barra de status mostra o resultado da última revisão: `$(bug) CommitPet: 3`, `$(warning) CommitPet: 1` ou `$(check) CommitPet`.

## Requisitos

O CLI do CommitPet precisa estar disponível:

```bash
pipx install git+https://github.com/kakaroto757/commitpet.git
# ou, a partir de um checkout:
pipx install .
```

Se você usa outro comando (ex.: `python3 -m commitpet`), configure em **Settings → CommitPet → Executable**.

## Instalação

**Opção 1 - pelo arquivo .vsix:**

1. Baixe `commitpet-vscode-0.2.0.vsix` desta pasta.
2. No VS Code: **Extensions (Ctrl+Shift+X)** → menu `...` → **Install from VSIX...** → escolha o arquivo.
   Ou no terminal: `code --install-extension commitpet-vscode-0.2.0.vsix`

**Opção 2 - modo desenvolvimento:**

```bash
cd editors/vscode
code --extensionDevelopmentPath=$PWD
```

## Aviso

A revisão é heurística: confira cada achado antes de mudar o código. Ela só roda quando o pet está bem alimentado (commit recente) - se ele recusar, commite algo primeiro.
