# Manual Operacional do Workspace — Gerador Local de Currículos ATS

Este workspace é um sistema local de geração de currículos otimizados para sistemas ATS (Applicant Tracking Systems) em LaTeX/PDF, operado diretamente pelo seu agente de IA — **sem aplicativo web e sem uso de chaves de API externas de LLM**.

O agente atua como a inteligência central: lê a base de carreira do usuário, adapta o currículo para cada vaga e executa os scripts locais de extração, compilação e automação.

> **Adaptações locais (`AGENTS.local.md`):** se existir um arquivo `AGENTS.local.md` na raiz do workspace (ignorado pelo Git), leia-o antes de executar comandos e aplique as adaptações específicas da máquina ou harness do usuário (ex.: binário Python, diretório de upload, regras de sandbox/permissões).

> **Onboarding automático (`Fluxo 0`):** se o usuário pedir ajuda para configurar/começar, perguntar como usar, **ou** se `perfil_mestre.md` ainda não existir (ou estiver apenas com placeholders `[...]`), inicie pelo **Fluxo 0 — Setup Inicial e Onboarding Guiado** antes de executar os demais fluxos.

---

## Estrutura do Workspace

- `inputs/`: documentos brutos fornecidos pelo usuário (PDF exportado do LinkedIn, currículos antigos, certificados, anotações em `.md` ou `.txt`). Os textos extraídos automaticamente de PDFs ficam em `inputs/_extraidos/`.
- `perfil_mestre.md`: fonte única da verdade sobre a carreira do usuário (criado a partir de `perfil_mestre.example.md` e ignorado pelo Git por padrão).
- `parametros_busca.md`: filtros de busca no LinkedIn, limite diário, regras de descarte, respostas-padrão de triagem e seção de **Respostas Aprendidas via Telegram** (criado a partir de `parametros_busca.example.md` e ignorado pelo Git por padrão).
- `AGENTS.local.md`: opcional (criado a partir de `AGENTS.local.example.md` e ignorado pelo Git) para ajustes específicos da máquina ou harness do usuário.
- `.env` / `.env.example`: credenciais locais do Bot do Telegram (`TELEGRAM_BOT_TOKEN` e `TELEGRAM_CHAT_ID`; `.env` permanece fora do Git).
- `.mcp.json.example`: exemplo de configuração do servidor MCP `chrome-devtools` para automação de navegador no Fluxo C.
- `.tmp/`: arquivos temporários de execução (mensagens/payloads do Telegram e cópias temporárias de PDF para upload em `.tmp/cv_uploads/`, ignorados pelo Git).
- `templates/cv_ats.tex`: template LaTeX fixo e compatível com ATS (coluna única, sem fotos/gráficos, fontes padrão, com `\input{glyphtounicode}` e `\pdfgentounicode=1`). **Nunca sobrescreva o template com dados de uma vaga específica** — sempre copie-o para a pasta da vaga em `saidas/`.
- `scripts/extrair_inputs.py`: extrai texto de PDFs em `inputs/` para `inputs/_extraidos/*.txt` usando `pypdf` ou `pdftotext`.
- `scripts/compilar.py` (multiplataforma — Windows/Linux/macOS) e `scripts/compilar.sh` (Linux/macOS): compilam um `.tex` para PDF (com TinyTeX portátil em `.tools/`, `tectonic`, `pdflatex` ou fallback `wsl pdflatex` no Windows), removem arquivos auxiliares (`.aux`, `.log`, `.out`, etc.) e informam a quantidade de páginas do PDF final.
- `scripts/historico_vagas.py`: controla deduplicação por ID/URL da vaga, contagem diária de inscrições e grava `saidas/historico_vagas.json` + `saidas/historico_vagas.csv`.
- `scripts/telegram_bot.py`: envia alertas/resumos e faz perguntas bidirecionais via Telegram Bot API quando surgem questões inéditas nos formulários.
- `saidas/`: histórico de currículos gerados (`saidas/AAAA-MM-DD_nome-da-empresa/` com `vaga.txt`, `curriculo.tex` e `curriculo.pdf`) e os registros `historico_vagas.json` / `historico_vagas.csv`.

> **Convenção de comandos:** use caminhos relativos a partir da raiz do workspace. Nos exemplos abaixo, substitua `python` por `python3` no Linux/macOS caso necessário.

---

## Fluxo 0 — Setup Inicial e Onboarding Guiado (Primeira Execução)

Acione este fluxo quando o usuário clonar o repositório pela primeira vez, pedir *"faça o setup inicial"*, *"me ajude a configurar"*, *"como usar este workspace?"* ou quando arquivos obrigatórios (`perfil_mestre.md`) ainda não existirem.

Conduza o usuário **passo a passo**, sem pular validações:

1. **Diagnosticar o ambiente atual:**
   - Verifique sistema operacional (Windows, WSL, Linux ou macOS) e qual comando Python funciona (`python --version` ou `python3 --version`).
   - Verifique se há compilador LaTeX disponível (`tectonic`, `pdflatex` ou `.tools/TinyTeX`), se há extrator de PDF (`pypdf` ou `pdftotext`), quais arquivos pessoais já existem (`perfil_mestre.md`, `parametros_busca.md`, `.env`, `AGENTS.local.md`) e se o servidor MCP `chrome-devtools` está disponível na sessão atual.
   - Apresente um checklist objetivo (`[OK]` / `[PENDENTE]` / `[OPCIONAL]`) informando exatamente o que já funciona e o que falta instalar conforme o SO do usuário (consultando os comandos do `README.md`).

2. **Inicializar arquivos pessoais sem sobrescrever nada existente:**
   - Se `perfil_mestre.md` não existir, copie `perfil_mestre.example.md` para `perfil_mestre.md`.
   - Se o usuário pretende usar o Fluxo C e `parametros_busca.md` não existir, copie `parametros_busca.example.md` para `parametros_busca.md`.
   - Se o usuário quiser usar notificações/perguntas via Telegram e `.env` não existir, copie `.env.example` para `.env`.
   - Se o ambiente tiver alguma particularidade (ex.: virtualenv Python específico, sandbox que bloqueia rede externa no `telegram_bot.py`, diretório customizado para upload de arquivos), sugira e crie `AGENTS.local.md` (baseado em `AGENTS.local.example.md`) documentando essas adaptações locais.

3. **Montar a base de carreira (obrigatório para Fluxos B e C):**
   - Oriente o usuário a colocar seus documentos brutos em `inputs/` (ex.: PDF exportado do perfil do LinkedIn, currículos antigos, certificados ou anotações em `.md`/`.txt`) — ou a colar suas informações no chat.
   - Assim que houver conteúdo, execute o **Fluxo A** para preencher `perfil_mestre.md` e peça revisão final ao usuário.

4. **Configurar o Fluxo C (opcional — LinkedIn Easy Apply + Telegram):**
   - Pergunte se o usuário quer usar apenas geração manual de currículos (**Fluxos A + B**) ou também a automação no LinkedIn (**Fluxo C**).
   - Se quiser o **Fluxo C**, guie em 3 etapas curtas:
     1. **Parâmetros de busca:** ajude o usuário a preencher `parametros_busca.md` (cargos, senioridade, localidade/modelo, faixas salariais, blacklist e respostas-padrão).
     2. **MCP `chrome-devtools`:** se o MCP ainda não estiver ativo na sessão, oriente a adicioná-lo no harness usando `.mcp.json.example` como referência e a fazer login manualmente no LinkedIn na janela do Chrome aberta pelo MCP.
     3. **Bot do Telegram (opcional, recomendado para modo autônomo):** oriente a criar um bot via `@BotFather` (`/newbot`), colar o `TELEGRAM_BOT_TOKEN` no `.env`, enviar `/start` para o bot e executar `python scripts/telegram_bot.py setup` para gravar o `TELEGRAM_CHAT_ID` e validar a conexão.

5. **Validar e ensinar o uso no dia a dia:**
   - Ofereça um teste rápido de compilação LaTeX (ou gerar o primeiro currículo com o **Fluxo B** usando uma vaga real) para confirmar que o PDF de 1 página compila sem erros.
   - Ao final, resuma em poucas linhas os prompts que o usuário pode usar no dia a dia:
     - **Atualizar perfil (Fluxo A):** *"Adicionei novos arquivos em `inputs/`, atualize meu `perfil_mestre.md`."*
     - **Gerar currículo para uma vaga (Fluxo B):** *"Gere um currículo ATS de 1 página para esta vaga: [colar descrição]."*
     - **Rodar candidaturas no LinkedIn (Fluxo C):** *"Execute o Fluxo C respeitando meus filtros de `parametros_busca.md`."*
     - **Retomar pendências:** *"Verifique se há vagas `pronta_envio` ou `pendente_resposta` no histórico."*

---

## Fluxo A — Atualização da Base de Carreira

Acione este fluxo sempre que o usuário pedir para atualizar o perfil ou adicionar novos documentos em `inputs/`.

1. **Garantir existência do perfil:** se `perfil_mestre.md` ainda não existir, copie `perfil_mestre.example.md` para `perfil_mestre.md`.
2. **Extrair PDFs novos:** verifique se há arquivos `.pdf` em `inputs/`. Se houver, execute:
   ```bash
   python scripts/extrair_inputs.py
   ```
   *(Se o ambiente ainda não tiver `pypdf` nem `pdftotext`, informe o comando de instalação ao usuário antes de prosseguir, ou leia o PDF diretamente se o agente possuir leitura nativa de PDF.)*
3. **Ler todos os documentos de entrada:** leia os textos extraídos em `inputs/_extraidos/` e quaisquer arquivos `.md` ou `.txt` em `inputs/` (ignorando `.gitkeep` e arquivos ocultos).
4. **Mesclar em `perfil_mestre.md` sem perda de dados:**
   - Leia o `perfil_mestre.md` atual integralmente antes de editar.
   - Incorpore as novas informações nas seções correspondentes.
   - **Nunca apague** informações anteriores válidas e **nunca duplique** experiências, cursos ou habilidades já existentes (enriqueça registros existentes com novos detalhes, datas ou métricas reais quando forem sobre o mesmo item).
   - Remova placeholders de modelo (`[Seu Nome Completo]`, etc.) somente à medida que forem substituídos por dados reais.
5. **Apresentar resumo para revisão:** ao final, mostre ao usuário um resumo objetivo do que foi adicionado ou atualizado no `perfil_mestre.md` e sinalize eventuais conflitos de datas, ambiguidades ou dados faltantes (ex.: métricas ou links) para validação.

---

## Fluxo B — Geração de Currículo para uma Vaga

Acione este fluxo sempre que o usuário enviar a descrição de uma vaga (texto colado, arquivo ou link já transcrito).

1. **Ler as fontes obrigatórias:** leia integralmente `perfil_mestre.md` e `templates/cv_ats.tex`.
2. **Analisar a vaga:** identifique e estruture internamente:
   - Cargo alvo e senioridade;
   - Requisitos obrigatórios (hard skills, experiências, formação, idiomas);
   - Requisitos desejáveis / diferenciais;
   - Palavras-chave ATS exatas (tecnologias, metodologias, termos de domínio).
3. **Selecionar e adaptar com foco em impacto:**
   - Selecione apenas as experiências, projetos, certificações e habilidades do `perfil_mestre.md` mais aderentes à vaga.
   - Reescreva o resumo profissional e os bullet points usando verbos de ação, foco em resultado/impacto e as palavras-chave reais da vaga que correspondam à experiência verdadeira do usuário.
   - Se a vaga estiver em inglês, redija o currículo (incluindo títulos de seção) em inglês; se estiver em português, em português — salvo instrução explícita diferente do usuário.
4. **Regra Estrita de Fidelidade (Anti-Alucinação):**
   - **NUNCA invente** experiências, cargos, empresas, datas, métricas, certificações ou tecnologias que não constem no `perfil_mestre.md`.
   - Não infle senioridade nem transforme ferramentas apenas mencionadas em cursos em experiência profissional de produção.
   - Se faltar algum requisito importante da vaga, **não fabrique no currículo** — registre a lacuna para informar ao usuário no chat ao final.
5. **Preencher o LaTeX com escape correto e meta de 1 página:**
   - Crie uma cópia baseada em `templates/cv_ats.tex` (mantendo o layout ATS de coluna única, sem imagens, tabelas complexas ou gráficos).
   - Escape rigorosamente todos os caracteres especiais do LaTeX no conteúdo preenchido:

     | Caractere | Escape em LaTeX |
     | :--- | :--- |
     | `%` | `\%` |
     | `&` | `\&` |
     | `$` | `\$` |
     | `#` | `\#` |
     | `_` | `\_` |
     | `{` e `}` | `\{` e `\}` |
     | `~` | `\textasciitilde{}` |
     | `^` | `\textasciicircum{}` |
     | `\` | `\textbackslash{}` |

   - Priorize rigorosamente caber em **1 página** (salvo se o usuário solicitar explicitamente 2 páginas).
6. **Salvar, compilar e ajustar automaticamente:**
   - Crie a pasta `saidas/AAAA-MM-DD_nome-da-empresa/` usando a data local atual e um slug em minúsculas sem acentos/espaços (ex.: `2026-12-07_nubank`). Se já existir uma pasta com o mesmo nome no mesmo dia, adicione um sufixo curto do cargo (ex.: `2026-12-07_nubank-dados`).
   - Salve `vaga.txt` (descrição integral da vaga recebida) e `curriculo.tex` nessa pasta.
   - Execute a compilação (multiplataforma — funciona no Windows, Linux e macOS):
     ```bash
     python scripts/compilar.py saidas/AAAA-MM-DD_nome-da-empresa/curriculo.tex
     ```
     *(Em Linux/macOS também é possível usar `python3 scripts/compilar.py ...` ou `./scripts/compilar.sh ...`.)*
   - **Loop de correção automática:**
     - Se houver erro de compilação LaTeX, corrija o `curriculo.tex` e recompile até gerar o PDF sem erros.
     - Se o PDF ultrapassar **1 página**, enxugue bullets menos aderentes, torne frases mais concisas ou ajuste espaçamentos de forma sutil e recompile automaticamente até ficar limpo em **1 página**.
7. **Relatório final ao usuário:** ao concluir, responda no chat informando:
   - O caminho exato do `curriculo.pdf` gerado;
   - O número de páginas confirmado pelo script;
   - O **índice qualitativo de aderência à vaga** (ex.: Alta / Média-Alta / Média / Baixa, com breve justificativa baseada nos requisitos atendidos);
   - **Lacunas encontradas** (requisitos obrigatórios ou desejáveis da vaga que não existem no `perfil_mestre.md` e, portanto, foram honestamente omitidos — com sugestão de atualizar o perfil caso o usuário de fato possua alguma dessas vivências).

---

## Fluxo C — Busca e Candidatura Automatizada no LinkedIn (via MCP `chrome-devtools` + Telegram)

O Fluxo C automatiza busca, triagem, geração de CV ATS (Fluxo B) e envio em vagas *Easy Apply* usando um servidor MCP de automação de navegador (preferencialmente **`chrome-devtools`**, ou equivalente disponível no harness) e comunicação opcional bidirecional via **Telegram** (`scripts/telegram_bot.py`).

### Pré-requisitos do Fluxo C
- `perfil_mestre.md` e `parametros_busca.md` preenchidos.
- Servidor MCP `chrome-devtools` (ou automação de browser compatível) conectado a um perfil autenticado no LinkedIn.
- Opcional (recomendado para execuções desassistidas/agendadas): `.env` configurado com `TELEGRAM_BOT_TOKEN` e `TELEGRAM_CHAT_ID`. Se o Telegram não estiver configurado em execuções interativas, pergunte diretamente ao usuário no chat.

### Princípios de Segurança e Fidelidade
- **Limite rígido diário:** respeite estritamente o limite configurado em `parametros_busca.md` (padrão: **10 candidaturas `inscrito` por dia**). Nunca ultrapasse esse limite para proteger a conta no LinkedIn.
- **Somente Candidatura Simplificada (*Easy Apply*):** ignore vagas que redirecionem para sites externos (Gupy, Workday, Greenhouse, etc.).
- **Zero bypass de segurança/CAPTCHA:** se o LinkedIn redirecionar para `/login`, pedir 2FA, verificação de identidade ou CAPTCHA, **pare imediatamente**, avise o usuário (via Telegram ou chat) e encerre a rodada sem tentar burlar o bloqueio.
- **Anti-alucinação em formulários:** responda apenas com dados reais de `perfil_mestre.md` e `parametros_busca.md`. Nunca invente anos de experiência, pretensão salarial ou certificações.
- **Perguntas inéditas (Telegram ou Chat):** sempre que surgir uma pergunta inédita (ou campo `[PREENCHER]`):
  - Se o Telegram estiver configurado e ativo em `parametros_busca.md`, grave o JSON em `.tmp/telegram_ask.json` (`{"empresa": "...", "cargo": "...", "url": "...", "question": "...", "timeout": 300}`) e execute:
    ```bash
    python scripts/telegram_bot.py ask --payload-file .tmp/telegram_ask.json
    ```
    - Código `0` (`answered`): salve imediatamente o par `Pergunta -> Resposta` na seção `## 5. Respostas Aprendidas via Telegram` de `parametros_busca.md`, preencha o campo e continue o envio.
    - Código `2` (`skipped`): feche o modal, registre `descartada_filtro` com nota `"Pulada pelo usuário via Telegram"` e siga para a próxima vaga.
    - Código `3` (`timeout`): feche o modal, registre `pendente_resposta` (mantendo a pasta do CV compilado) e siga para a próxima vaga.
  - Se estiver em chat interativo sem Telegram configurado, pergunte ao usuário no chat e salve a resposta em `parametros_busca.md`.
- **Pretensão salarial por senioridade e regime:** ao analisar vagas ou responder formulários de remuneração, identifique primeiro a senioridade (**Júnior**, **Pleno**, etc.) e o regime (**CLT**, **PJ**, **USD**), consultando a faixa correspondente em `parametros_busca.md`.
- **Padrão de nome do PDF temporário:** derive o prefixo do nome real do usuário em `perfil_mestre.md`, sem acentos/espaços (ex.: `CV_Nome_Sobrenome_<empresa>.pdf`), para facilitar a limpeza segura pós-envio sem remover currículos fixos antigos no LinkedIn.

### Passo a Passo do Fluxo C

1. **Verificar cota diária, fila pendente e ler configurações:**
   - Leia integralmente `perfil_mestre.md`, `parametros_busca.md` e `templates/cv_ats.tex`.
   - Execute:
     ```bash
     python scripts/historico_vagas.py count-today --limit 10
     python scripts/historico_vagas.py list --status pronta_envio
     ```
   - Se `limite_atingido` for `true`, avise o usuário e encerre sem abrir o LinkedIn.
   - Se houver vagas `pronta_envio` pendentes de execuções anteriores, processe-as primeiro (etapa 5) respeitando o limite diário, antes de buscar novas vagas.

2. **Buscar vagas no LinkedIn (via MCP `chrome-devtools`):**
   - Navegue em `https://www.linkedin.com/jobs/` aplicando os filtros de `parametros_busca.md` (consultas por prioridade, *Easy Apply* ativado, localidade/modelo e período de publicação).
   - Se houver tela de `/login`, 2FA ou CAPTCHA, grave o alerta em `.tmp/telegram_msg.txt`, notifique (`python scripts/telegram_bot.py notify --message-file .tmp/telegram_msg.txt`, se configurado) e encerre.
   - Colete um lote de vagas candidatas com `job_id`, `url`, `empresa`, `cargo`, `localidade/modelo` e descrição completa.

3. **Triagem e Deduplicação:**
   - Para cada vaga coletada (enquanto abaixo do limite diário):
     - Verifique duplicidade:
       ```bash
       python scripts/historico_vagas.py check --url <url_da_vaga>
       ```
       Se `exists` for `true`, pule imediatamente.
     - Verifique Blacklist e critérios de descarte automático de `parametros_busca.md`. Se descartada, registre com status `descartada_filtro`.
     - Avalie a aderência qualitativa ao `perfil_mestre.md`. Se ficar abaixo da aderência mínima configurada, registre com status `descartada_baixa_aderencia` e siga para a próxima.

4. **Gerar e Compilar Currículo ATS Personalizado (Fluxo B) e Preparar Upload:**
   - Para cada vaga aprovada, execute o **Fluxo B** completo gerando `saidas/AAAA-MM-DD_empresa/curriculo.pdf` com **1 página**.
   - Prepare a cópia temporária com nome limpo em `.tmp/cv_uploads`:
     ```bash
     python scripts/historico_vagas.py stage-cv --src saidas/AAAA-MM-DD_empresa/curriculo.pdf --uploads-dir .tmp/cv_uploads --filename CV_<Nome_Sobrenome>_<empresa>.pdf
     ```
     O script retorna um JSON com o campo `dest` (caminho absoluto resolvido) pronto para upload no navegador.

5. **Enviar Candidatura no Easy Apply:**
   - Abra a URL da vaga, confirme que aceita *Easy Apply* e clique no botão de candidatura.
   - Se estiver encerrada ou já enviada, registre `erro_envio` (ou `descartada_filtro` com nota) e avance.
   - Na etapa de currículo, anexe o arquivo `dest` via ferramenta de upload do MCP (`upload_file`), confirmando que o PDF foi carregado e selecionado.
   - Preencha os campos conhecidos usando `perfil_mestre.md` e `parametros_busca.md`. Para perguntas inéditas, use `scripts/telegram_bot.py ask --payload-file .tmp/telegram_ask.json` (ou chat) e salve a resposta aprendida.
   - Revise, envie a candidatura, confirme a mensagem de envio e registre no histórico:
     ```bash
     python scripts/historico_vagas.py add --url <url> --empresa "<empresa>" --cargo "<cargo>" --status inscrito --aderencia "<aderencia>" --pasta saidas/AAAA-MM-DD_empresa --notas "Easy Apply enviado com CV_<Nome_Sobrenome>_<empresa>.pdf"
     ```

6. **Limpeza dos Currículos Temporários no LinkedIn (Pós-Envio):**
   - Após concluir os envios da rodada, acesse `https://www.linkedin.com/jobs/application-settings/`.
   - Expanda a lista de currículos se necessário e exclua **apenas** os arquivos temporários com o prefixo `CV_<Nome_Sobrenome>_*.pdf` enviados na rodada (nunca exclua currículos fixos antigos do usuário).
   - Feche abas extras abertas na rodada.

7. **Resumo Final (Telegram e/ou Chat):**
   - Consulte `python scripts/historico_vagas.py stats` e `python scripts/historico_vagas.py count-today --limit 10`.
   - Se o Telegram estiver configurado, grave o resumo em `.tmp/telegram_resumo.txt` e envie:
     ```bash
     python scripts/telegram_bot.py notify --message-file .tmp/telegram_resumo.txt
     ```
   - O resumo deve conter: data, total de vagas analisadas/descartadas, lista numerada das candidaturas `inscrito` de hoje (`Empresa — Cargo [Aderência]` + link + pasta do CV), confirmação da limpeza dos CVs temporários e eventuais vagas em `pendente_resposta` ou `erro_envio`.
