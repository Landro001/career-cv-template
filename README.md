# Career CV Workspace — Gerador Local de Currículos ATS + Automação LinkedIn

Workspace local e **agnóstico de agente/harness** para gerar currículos em LaTeX/PDF otimizados para sistemas ATS (1 página, coluna única, Unicode limpo) e, opcionalmente, automatizar triagem e candidaturas *Easy Apply* no LinkedIn com confirmação de perguntas inéditas via Telegram.

**Sem aplicativo web e sem chaves de API externas de LLM:** o seu próprio agente de IA (Antigravity, Claude Code, Codex, Cursor, OpenCode, Gemini CLI, etc.) lê o `AGENTS.md` e executa os fluxos localmente.

---

## Como o sistema funciona (Visão Geral)

- **Fluxo 0 — Setup e Onboarding Guiado:** o agente verifica seu ambiente (Python, LaTeX, extrator de PDF, MCP, Telegram), cria os arquivos iniciais a partir dos `.example` e guia toda a configuração passo a passo.
- **Fluxo A — Base de Carreira (`perfil_mestre.md`):** extrai texto dos PDFs colocados em `inputs/` (export do LinkedIn, currículos antigos, certificados) e consolida tudo sem apagar nem duplicar informações.
- **Fluxo B — Currículo ATS por Vaga:** analisa uma vaga, seleciona apenas experiências reais do `perfil_mestre.md` (regra estrita anti-alucinação), adapta palavras-chave ATS, preenche `templates/cv_ats.tex`, compila em PDF e ajusta automaticamente até caber em **1 página**.
- **Fluxo C — LinkedIn Easy Apply + Telegram (opcional):** busca vagas *Easy Apply* via MCP `chrome-devtools`, evita duplicadas com `saidas/historico_vagas.json`/`.csv`, gera o CV personalizado, pergunta questões inéditas pelo Telegram (salvando as respostas aprendidas), envia a candidatura e limpa os PDFs temporários no LinkedIn.

---

## Compatibilidade entre Agentes / Harnesses

| Harness / Ferramenta | Como carrega as instruções |
| :--- | :--- |
| **Antigravity, Codex, Cursor, OpenCode, Gemini CLI** | Lê `AGENTS.md` automaticamente na raiz do projeto. |
| **Claude Code** | Lê `CLAUDE.md` na raiz (que já importa `@AGENTS.md` e `AGENTS.local.md`). |
| **Outros clientes/agentes** | Basta pedir na primeira mensagem: *"Leia `AGENTS.md` e siga as instruções."* |

- **Adaptações por máquina (`AGENTS.local.md`):** se você tiver alguma particularidade local (ex.: virtualenv Python, sandbox sem internet para o Telegram ou pasta customizada de upload), copie `AGENTS.local.example.md` para `AGENTS.local.md` (ignorado pelo Git) sem precisar alterar o `AGENTS.md`.
- **Scripts 100% portáteis:** todos os scripts em `scripts/` usam Python 3 padrão (`stdlib`) e funcionam em **Windows, Linux, WSL e macOS**.

---

## Início Rápido — Setup Assistido pelo Agente (Recomendado)

O jeito mais fácil de configurar tudo é deixar o seu próprio agente fazer o diagnóstico e te guiar:

1. Clone este repositório e abra a pasta no seu agente/IDE de IA.
2. Envie exatamente esta primeira mensagem no chat:

```text
Leia o AGENTS.md e execute o Fluxo 0 (Setup Inicial) para verificar meu ambiente e me guiar passo a passo na configuração.
```

O agente vai checar o que já está instalado na sua máquina, criar seus arquivos locais (`perfil_mestre.md`, `parametros_busca.md`, `.env` se desejado) e te dizer exatamente o que falta fazer.

---

## Setup Manual Passo a Passo

Se preferir configurar manualmente antes de abrir o agente:

### Passo 1 — Clonar e criar seus arquivos locais
No **Linux / macOS / WSL**:
```bash
git clone <URL_DO_REPOSITORIO>
cd career-cv-template
cp perfil_mestre.example.md perfil_mestre.md
cp parametros_busca.example.md parametros_busca.md
cp .env.example .env
```

No **Windows (PowerShell)**:
```powershell
git clone <URL_DO_REPOSITORIO>
cd career-cv-template
Copy-Item perfil_mestre.example.md perfil_mestre.md
Copy-Item parametros_busca.example.md parametros_busca.md
Copy-Item .env.example .env
```

### Passo 2 — Instalar pré-requisitos para gerar currículos (Fluxos A e B)

1. **Python 3.10+** (`python --version` no Windows ou `python3 --version` no Linux/macOS).
2. **Compilador LaTeX** (qualquer uma das opções abaixo — `scripts/compilar.py` detecta automaticamente):
   - **Tectonic (mais leve e rápido — recomendado):**
     - macOS: `brew install tectonic`
     - Linux / Windows: baixe o binário em https://github.com/tectonic-typesetting/tectonic/releases *(no Windows, você pode extrair `tectonic.exe` em `%LOCALAPPDATA%\Programs\Tectonic\` ou adicionar ao `PATH`)*.
   - **Alternativa `pdflatex` (TinyTeX, MiKTeX ou TeX Live):**
     - Windows: `winget install MiKTeX.MiKTeX` (ou TinyTeX portátil em `.tools/TinyTeX/`)
     - macOS: `brew install --cask basictex`
     - Linux/WSL (Ubuntu/Debian): `sudo apt install texlive-latex-base texlive-latex-extra texlive-fonts-recommended`
3. **Extrator de PDF (para o Fluxo A ler PDFs em `inputs/`):**
   - Via Python (multiplataforma): `pip install pypdf`
   - **Ou** via Poppler (`pdftotext`): `brew install poppler` (macOS) / `sudo apt install poppler-utils` (Linux/WSL).

### Passo 3 — Configurar o Fluxo C (opcional: LinkedIn Easy Apply + Telegram)

> Se você só quer gerar currículos ATS sob demanda (Fluxos A e B), pode pular este passo!

#### 3.1. Configurar o servidor MCP `chrome-devtools`
O Fluxo C usa o servidor MCP padrão `chrome-devtools-mcp` (requer **Node.js 18+** e **Google Chrome**):
- Use `.mcp.json.example` como referência:
  ```json
  {
    "mcpServers": {
      "chrome-devtools": {
        "command": "npx",
        "args": ["-y", "chrome-devtools-mcp@latest"]
      }
    }
  }
  ```
- **Claude Code:** copie `.mcp.json.example` para `.mcp.json` (já está no `.gitignore`) ou rode `claude mcp add chrome-devtools -- npx -y chrome-devtools-mcp@latest`.
- **Cursor / Antigravity / Codex / outros harnesses MCP:** adicione a entrada `chrome-devtools` nas configurações de MCP do seu cliente usando o comando `npx -y chrome-devtools-mcp@latest`.
- **Login no LinkedIn:** na primeira vez que o MCP abrir o Chrome, faça login manualmente na sua conta do LinkedIn (o perfil do Chrome fica salvo em `~/.cache/chrome-devtools-mcp/chrome-profile`).

#### 3.2. Configurar o Bot do Telegram (opcional, recomendado para modo autônomo)
1. No Telegram, converse com `@BotFather`, envie `/newbot` e copie o token gerado.
2. Abra seu arquivo `.env` e preencha `TELEGRAM_BOT_TOKEN=<seu_token>`.
3. Execute no terminal (envie `/start` para o seu bot no Telegram quando o script pedir):
   ```bash
   python scripts/telegram_bot.py setup
   ```
   *(No Linux/macOS, use `python3 scripts/telegram_bot.py setup`.)*
4. O script salva automaticamente o `TELEGRAM_CHAT_ID` no `.env` e envia uma mensagem de confirmação. Para testar depois: `python scripts/telegram_bot.py status`.

#### 3.3. Preencher `parametros_busca.md`
Edite `parametros_busca.md` com seus cargos-alvo, senioridade, localidade/modelo, faixas salariais (Júnior/Pleno e CLT/PJ/USD), empresas na blacklist e respostas-padrão (substituindo todos os `[PREENCHER]`).

### Passo 4 — (Opcional) Adaptações locais em `AGENTS.local.md`
Se o seu ambiente exigir alguma instrução específica (por exemplo, rodar `telegram_bot.py` fora de sandbox de rede ou usar um Python de virtualenv), copie `AGENTS.local.example.md` para `AGENTS.local.md` e descreva a regra lá. O agente lerá esse arquivo automaticamente.

---

## Como Utilizar no Dia a Dia (Exemplos de Prompts)

### 1. Montar ou atualizar sua base de carreira (Fluxo A)
Coloque seus documentos em `inputs/` (PDF exportado do LinkedIn, currículos antigos, certificados, anotações `.md`/`.txt`) e peça no chat:
```text
Adicionei meus documentos em inputs/. Execute o Fluxo A para extrair os PDFs e atualizar meu perfil_mestre.md.
```

### 2. Gerar um currículo ATS de 1 página para uma vaga específica (Fluxo B)
Cole a descrição completa da vaga no chat e peça:
```text
Execute o Fluxo B e gere um currículo ATS de 1 página para esta vaga:

[cole aqui a descrição da vaga]
```
O agente vai criar `saidas/AAAA-MM-DD_empresa/` com `vaga.txt`, `curriculo.tex` e `curriculo.pdf` (1 página garantida), além de te devolver a análise de aderência e eventuais lacunas encontradas.

### 3. Buscar e se candidatar no LinkedIn (Fluxo C)
Com o MCP `chrome-devtools` autenticado no LinkedIn e `parametros_busca.md` preenchido, peça:
```text
Execute o Fluxo C respeitando os filtros e o limite diário do meu parametros_busca.md.
```
- Sempre que aparecer uma pergunta inédita no formulário *Easy Apply*, o bot envia a pergunta no seu Telegram (ou no chat, se estiver sem Telegram), aguarda sua resposta e grava automaticamente na seção `## 5. Respostas Aprendidas via Telegram` de `parametros_busca.md`.
- Para pular uma vaga específica pelo Telegram, basta responder `pular`.
- Se quiser retomar vagas que ficaram pendentes (ex.: por timeout), peça:
  ```text
  Verifique se há vagas pronta_envio ou pendente_resposta no histórico e envie agora.
  ```
- **Agendamento diário (opcional):** se o seu harness suportar automações/cron (ex.: `/schedule` ou `/automation`), você pode agendar o prompt do Fluxo C nos dias úteis no horário que preferir.

### 4. Consultar estatísticas e histórico de candidaturas
Abra `saidas/historico_vagas.csv` em qualquer planilha ou rode:
```bash
python scripts/historico_vagas.py stats
python scripts/historico_vagas.py count-today --limit 10
```

---

## Solução de Problemas Comuns

- **`Erro: nenhum compilador LaTeX encontrado`:** instale `tectonic` ou `pdflatex` (Passo 2) ou coloque uma cópia portátil do TinyTeX em `.tools/TinyTeX/`. Você também pode forçar o motor com a variável `LATEX_ENGINE=tectonic` ou `LATEX_ENGINE=pdflatex`.
- **`Erro: nenhum extrator de PDF disponível`:** instale `pip install pypdf` ou `poppler` (`pdftotext`), ou peça ao agente para ler o PDF diretamente se ele tiver leitura nativa.
- **LinkedIn pediu login, 2FA ou CAPTCHA no Fluxo C:** por segurança, o agente interrompe a rodada imediatamente e avisa você. Faça login manualmente no Chrome aberto pelo MCP e rode novamente.
- **Telegram bloqueado por sandbox do harness:** documente em `AGENTS.local.md` que `scripts/telegram_bot.py` precisa de permissão de rede externa (`api.telegram.org`).

---

## Privacidade e Segurança

Por padrão, o `.gitignore` deste template **bloqueia do Git**:
- `perfil_mestre.md` e `parametros_busca.md`
- `inputs/*` e `saidas/*` (mantendo apenas `.gitkeep`)
- `.env`, `.mcp.json`, `AGENTS.local.md`, `.tmp/` e `.tools/`

Assim, seus dados pessoais, currículos, CPF/respostas de triagem e tokens **nunca são commitados por acidente**. Se quiser versionar seus próprios currículos como backup pessoal, crie um repositório **privado** e ajuste o `.gitignore` conscientemente.
