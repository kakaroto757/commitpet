# Tutorial: colocando o CommitPet no GitHub

O projeto já está pronto: ele é um repositório git com o primeiro commit na branch `main`.
Falta só criar o repositório no GitHub e enviar. Escolha um dos dois caminhos.

> O repositório já existe em `github.com/kakaroto757/commitpet` - se for usá-lo, pule a parte de "criar" e vá direto para conectar/enviar.

---

## Opção A - GitHub Desktop (mais fácil)

O app já está aberto na sua máquina.

1. **Entre na sua conta**: se ainda não estiver logado, clique em *Sign in to GitHub.com*.
2. No menu superior: **File → Add Local Repository...** (Arquivo → Adicionar repositório local).
3. Em *Local path*, escolha a pasta do projeto:
   ```
   /home/davilorenzo/gitpet/commitpet
   ```
   Clique em **Add repository**.
4. O CommitPet aparece na lista à esquerda com o commit `feat: CommitPet 0.1.0...`.
5. Clique no botão **Publish repository** (Publicar repositório) na barra de cima.
   - Nome: `commitpet`
   - Desmarque *Keep this code private* se quiser o repositório público (melhor para ganhar estrelas).
   - Clique em **Publish repository**.
6. Pronto! Seu projeto está no GitHub em `https://github.com/kakaroto757/commitpet`.

Da próxima vez, o fluxo no Desktop é: editar arquivos → escrever a mensagem → **Commit to main** → **Push origin**.

---

## Opção B - Terminal puro

### 1. Crie o repositório no GitHub

No navegador, abra https://github.com/new e preencha:

- **Repository name**: `commitpet`
- **Public**
- **NÃO** marque "Add a README file", nem .gitignore, nem license
  (o projeto já tem tudo isso - marcar causaria conflito no primeiro push)

Clique em **Create repository**.

### 2. Conecte e envie

No terminal, dentro da pasta do projeto:

```bash
cd /home/davilorenzo/gitpet/commitpet

# conecta o projeto ao repositório do GitHub
git remote add origin git@github.com:kakaroto757/commitpet.git

# envia a branch main
git push -u origin main
```

> Usando HTTPS em vez de SSH? Troque a URL por
> `https://github.com/kakaroto757/commitpet.git` - o GitHub vai pedir um token
> pessoal (Settings → Developer settings → Personal access tokens), não a senha.

### 3. Confira

```bash
git remote -v     # mostra o destino
git status        # deve dizer "nothing to commit, working tree clean"
```

Abra `https://github.com/kakaroto757/commitpet` no navegador e o README aparece bonito.

---

## Dia a dia (cola de comandos)

```bash
git status                      # o que mudou?
git add .                       # prepara todas as mudanças
git commit -m "feat: minha mudança"   # salva um commit
git push                        # envia para o GitHub
git pull                        # traz novidades do GitHub
git log --oneline               # histórico resumido
git diff                        # detalhes das mudanças ainda não salvas
```

### Desfazer coisas

```bash
git restore arquivo.py          # descarta mudanças em um arquivo
git reset --soft HEAD~1          # desfaz o último commit (mantém as mudanças)
```

---

## Solução de problemas

| Problema | Solução |
| --- | --- |
| `remote origin already exists` | `git remote set-url origin NOVA_URL` |
| `Permission denied (publickey)` | Configure sua chave SSH: GitHub → Settings → SSH and GPG keys |
| Senha pedida no HTTPS | Use um Personal Access Token como senha |
| `rejected - fetch first` | Alguém (ou você) tem commits novos no GitHub: `git pull --rebase` e depois `git push` |
| Quer usar o GitHub pelo terminal | Instale o `gh`: `sudo apt install gh`, depois `gh auth login` e `gh repo create` |

---

## Depois de publicado

- Rode o jogo no seu projeto: `cd /home/davilorenzo/gitpet/commitpet && python -m commitpet --repo ~/OUTRO-PROJETO`
- Instale o comando global: `pipx install .`
- Marque o repositório com tópicos no GitHub (`python`, `game`, `git`, `cli`, `terminal`) para ser encontrado.
- Quer mais estrelas? Grave um GIF do terminal (ferramentas: `vhs` ou `asciinema`) e coloque no topo do README.
