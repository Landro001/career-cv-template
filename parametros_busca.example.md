# Parâmetros de Busca e Candidatura — LinkedIn (Easy Apply)

> Este arquivo controla o **Fluxo C** do workspace (busca automatizada, geração de currículo ATS e candidatura via LinkedIn _Candidatura Simplificada / Easy Apply_).
> Copie este arquivo para `parametros_busca.md` (ignorado pelo Git) e preencha os campos abaixo. O agente **nunca inventará** respostas fora do que está aqui e no `perfil_mestre.md`.

---

## 1. Filtros de Busca no LinkedIn

- **Plataforma:** LinkedIn Vagas (`linkedin.com/jobs`)
- **Somente Candidatura Simplificada (_Easy Apply_):** Sim (obrigatório)
- **Limite máximo de candidaturas por execução:** 10
- **Período de publicação:** Últimas 24 horas _(fallback: Última semana, caso haja poucas vagas novas no dia)_
- **Cargos / Consultas de busca (em ordem de prioridade):**
  1. `[Cargo prioritário 1 — ex.: Desenvolvedor Full Stack]`
  2. `[Cargo prioritário 2 — ex.: Engenheiro de Software]`
  3. `[Cargo prioritário 3 — ex.: Desenvolvedor Backend]`
- **Senioridade aceita:** `[Ex.: Estágio, Júnior, Pleno]`
- **Localidade e Modelo de Trabalho:**
  - `[Ex.: Brasil — Remoto]`
  - `[Ex.: Sua Cidade, UF — Híbrido ou Presencial]`
- **Idioma das vagas aceitas:** `[Ex.: Português e Inglês]`

---

## 2. Regras de Triagem e Aderência

- **Aderência mínima para gerar CV e se candidatar:** `Média-Alta` ou `Alta`
- **Tecnologias prioritárias (bônus na seleção):** `[Liste suas principais tecnologias]`
- **Palavras-chave / Requisitos para DESCARTAR automaticamente:**
  - `[Ex.: Senioridade explícita Sênior / Staff / Principal ou exigência >= X anos]`
  - `[Ex.: Stacks totalmente desconexas como requisito principal obrigatório]`
  - `[Ex.: Inglês fluente obrigatório, se não for o seu nível atual]`
  - `[Ex.: Vaga presencial fora da sua região]`
- **Empresas bloqueadas (Blacklist — nunca se candidatar):**
  - _(adicione nomes de empresas aqui, uma por linha, ex.: empresa atual)_

---

## 3. Política de Interação via Telegram

- **Notificar resumo ao final de cada execução:** Sim
- **Perguntar via Telegram quando surgir pergunta inédita no Easy Apply:** Sim
- **Tempo máximo de espera por resposta no Telegram:** 300 segundos (5 minutos)
- **Ação em caso de timeout (sem resposta em 5 min):** Registrar a vaga como `pendente_resposta` no histórico, pular para a próxima vaga e listar no resumo final
- **Salvar respostas aprendidas automaticamente neste arquivo:** Sim (na seção 5 abaixo)
- **Ação em caso de sessão expirada ou CAPTCHA/2FA no LinkedIn:** Enviar alerta imediato no Telegram e encerrar a execução sem tentar burlar ou repetir tentativas

---

## 4. Banco de Respostas-Padrão (Formulários Easy Apply)

> Preencha os campos marcados com `[PREENCHER]` antes da primeira execução automática. Enquanto estiverem com `[PREENCHER]`, o agente perguntará (via Telegram ou chat) se alguma vaga exigir essa informação.

### Dados Pessoais e Logística

- **Nome completo:** [PREENCHER]
- **E-mail:** [PREENCHER]
- **Telefone (com DDD):** [PREENCHER]
- **Cidade / Estado:** [PREENCHER]
- **LinkedIn:** [PREENCHER]
- **GitHub / Portfólio:** [PREENCHER]
- **Autorizado legalmente a trabalhar no Brasil?** Sim
- **Precisa de patrocínio de visto (visa sponsorship) no Brasil?** Não
- **Precisa de patrocínio de visto para fora do Brasil?** [PREENCHER]
- **Disponibilidade para início / Aviso prévio:** [PREENCHER]
- **Aceita modelo híbrido na sua cidade?** [PREENCHER]
- **Aceita modelo presencial na sua cidade?** [PREENCHER]
- **Aceita mudança de cidade (relocation)?** [PREENCHER]

### Remuneração

> O agente seleciona a pretensão conforme a **senioridade da vaga (Júnior ou Pleno)** e o **regime de contratação (CLT, PJ ou USD)**. Ajuste conforme seu perfil.

#### Vagas Júnior (Jr)
- **Pretensão salarial Júnior — CLT (R$ bruto mensal):** [PREENCHER]
- **Pretensão salarial Júnior — PJ (R$ mensal):** [PREENCHER]

#### Vagas Pleno (Pl)
- **Pretensão salarial Pleno — CLT (R$ bruto mensal):** [PREENCHER]
- **Pretensão salarial Pleno — PJ (R$ mensal):** [PREENCHER]

#### Vagas Internacionais (USD)
- **Pretensão salarial Júnior — USD (mensal):** [PREENCHER]
- **Pretensão salarial Pleno — USD (mensal):** [PREENCHER]

### Formação e Idiomas

- **Escolaridade atual:** [PREENCHER]
- **Concluiu graduação?** [PREENCHER]
- **Português:** Nativo
- **Inglês:** [PREENCHER]
- **Espanhol:** [PREENCHER]

### Anos de Experiência (baseado fielmente no `perfil_mestre.md`)

- **Experiência total em tecnologia:** [PREENCHER]
- **[Tecnologia 1]:** [PREENCHER]
- **[Tecnologia 2]:** [PREENCHER]
- **[Tecnologia 3]:** [PREENCHER]

---

## 5. Respostas Aprendidas via Telegram

> Sempre que você responder a uma pergunta inédita do LinkedIn pelo Telegram (ou chat), o agente registrará o par Pergunta -> Resposta aqui para reutilizá-lo automaticamente nas próximas execuções.

_(Nenhuma resposta aprendida registrada ainda.)_
