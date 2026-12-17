# Career CV Workspace — Gerador Local de Currículos ATS + Automação LinkedIn

Template local e **agnóstico de agente/harness** para gerar currículos em LaTeX/PDF otimizados para sistemas ATS (1 página, coluna única, Unicode limpo) e, opcionalmente, automatizar triagem e candidaturas *Easy Apply* no LinkedIn com confirmação de perguntas inéditas via Telegram.

**Sem aplicativo web e sem chaves de API externas de LLM:** o seu próprio agente de IA (Antigravity, Claude Code, Codex, Cursor, OpenCode, Gemini CLI, etc.) lê o `AGENTS.md` e opera os scripts locais.

---

## O que este workspace faz

- **Fluxo A — Base de Carreira:** extrai texto dos PDFs colocados em `inputs/` (currículos antigos, export do LinkedIn, certificados) e consolida tudo em `perfil_mestre.md` sem perder nem duplicar dados.
- **Fluxo B — Currículo ATS por Vaga:** analisa a descrição de uma vaga, seleciona apenas experiências reais do `perfil_mestre.md`, adapta palavras-chave ATS, preenche `templates/cv_ats.tex`, compila em PDF e ajusta automaticamente para caber em **1 página**.
- **Fluxo C — Busca e Candidatura no LinkedIn (opcional):** via MCP `chrome-devtools` + bot local do Telegram, busca vagas *Easy Apply*, deduplica no histórico (`saidas/historico_vagas.json` e `.csv`), gera o CV sob medida, pergunta questões inéditas pelo Telegram (aprendendo a resposta para próximas vagas), envia a candidatura e limpa os PDFs temporários no LinkedIn.

---

## Compatibilidade entre Agentes / Harnesses

- **`AGENTS.md`**: padrão lido nativamente por Antigravity, Codex, Cursor, OpenCode, Gemini CLI e outros harnesses modernos.
- **`CLAUDE.md`**: já incluso na raiz apontando para `@AGENTS.md`, garantindo compatibilidade direta com **Claude Code**.
- **`AGENTS.local.md` (opcional, ignorado pelo Git):** se sua máquina ou harness exigir ajustes locais (ex.: caminho de virtualenv Python, pasta de upload ou regras de sandbox), copie `AGENTS.local.example.md` para `AGENTS.local.md` sem precisar alterar o `AGENTS.md` versionado.
- **Scripts 100% portáteis:** todos os scripts em `scripts/` usam Python 3 padrão (`stdlib`) e funcionam em **Windows, Linux, WSL e macOS**.

---

## Pré-requisitos

### Para Fluxos A e B (geração de currículos ATS)
1. **Python 3.10+** (`python` no Windows ou `python3` no Linux/macOS).
2. **Compilador LaTeX** (qualquer uma das opções abaixo — detectado automaticamente por `scripts/compilar.py`):
   - **Tectonic** (leve e recomendado):
     - macOS: `brew install tectonic`
     - Linux/Windows: binário oficial em https://github.com/tectonic-typesetting/tectonic/releases
   - **TinyTeX / TeX Live / MiKTeX (`pdflatex`)**: instalado no sistema ou portátil dentro de `.tools/TinyTeX/`.
3. **Extrator de PDF** (apenas para o Fluxo A, caso queira rodar `scripts/extrair_inputs.py`):
   - `pip install pypdf` **ou** `pdftotext` (Poppler: `brew install poppler` / `apt install poppler-utils`).

### Adicionais para Fluxo C (opcional — LinkedIn + Telegram)
4. **Servidor MCP `chrome-devtools`:** configure no seu harness usando `.mcp.json.example` como referência (`npx -y chrome-devtools-mcp@latest`, requer Node.js e Google Chrome) e faça login normalmente no LinkedIn na janela/perfil do Chrome usado pelo MCP.
5. **Bot do Telegram (opcional, recomendado para modo autônomo):**
   - Crie um bot com `@BotFather` (`/newbot`) e copie o token;
   - Copie `.env.example` para `.env`, preencha `TELEGRAM_BOT_TOKEN` e rode:
     ```bash
     python scripts/telegram_bot.py setup
     ```
     (envie `/start` ao seu bot quando solicitado para salvar `TELEGRAM_CHAT_ID` automaticamente).

---

## Como começar (Quickstart)

1. **Clone o repositório** e crie seus arquivos pessoais a partir dos modelos:
   ```bash
   cp perfil_mestre.example.md perfil_mestre.md
   cp parametros_busca.example.md parametros_busca.md
   cp .env.example .env
   ```
   *(No Windows PowerShell, use `Copy-Item` no lugar de `cp`.)*
2. **Adicione seus documentos brutos em `inputs/`** (ex.: PDF exportado do LinkedIn, currículos antigos, certificados).
3. **Abra esta pasta no seu agente de IA** e peça:
   - *"Execute o Fluxo A para extrair meus PDFs de `inputs/` e montar meu `perfil_mestre.md`."*
   - Depois de revisar `perfil_mestre.md`, cole uma vaga no chat e peça: *"Gere um currículo ATS para esta vaga (Fluxo B)."*
   - Quando quiser usar o Fluxo C, preencha `parametros_busca.md`, configure o MCP `chrome-devtools` (e `.env` do Telegram) e peça para executar o Fluxo C.

---

## Privacidade e Segurança

Por padrão, o `.gitignore` deste template **bloqueia do Git**:
- `perfil_mestre.md` e `parametros_busca.md`
- `inputs/*` e `saidas/*` (mantendo apenas `.gitkeep`)
- `.env`, `.mcp.json`, `AGENTS.local.md`, `.tmp/` e `.tools/`

Assim, mesmo que você faça push de melhorias nos scripts ou no template, **seus dados pessoais, currículos e tokens não vazam para o repositório remoto**. Se quiser versionar seus próprios currículos como backup pessoal, crie um repositório **privado** e ajuste o `.gitignore` conscientemente.
