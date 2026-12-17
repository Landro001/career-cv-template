# Adaptações Locais do Ambiente (Exemplo — NÃO versionar `AGENTS.local.md`)

> Copie este arquivo para `AGENTS.local.md` (já listado no `.gitignore`) **apenas** se precisar de regras específicas da sua máquina ou do seu harness de agente (ex.: Antigravity, Claude Code, Codex, Cursor, etc.).

## Exemplos de ajustes locais opcionais

- **Comando Python local:** use `python` no Windows (ou `python3` no Linux/macOS), ou informe um caminho específico de virtualenv (ex.: `.venv/bin/python`) se preferir.
- **Sandbox / Rede externa:** se o seu harness rodar comandos em sandbox sem internet, execute `scripts/telegram_bot.py` fora do sandbox ou libere acesso a `api.telegram.org`.
- **Upload de arquivos no navegador:** se o seu harness exigir uma pasta específica para upload no browser (em vez de `.tmp/cv_uploads`), defina aqui o caminho de `--uploads-dir`.
- **Perfil do Chrome no MCP `chrome-devtools`:** informe o caminho do perfil persistente ou porta de depuração caso utilize um perfil customizado.
