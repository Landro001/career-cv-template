#!/usr/bin/env python3
"""
CLI local para comunicação bidirecional com o usuário via Telegram Bot API.
Usa apenas a biblioteca padrão do Python 3 (sem dependências externas).

Credenciais lidas do arquivo `.env` na raiz do workspace (ou variáveis de ambiente):
  TELEGRAM_BOT_TOKEN=...
  TELEGRAM_CHAT_ID=...

Comandos:
  python scripts/telegram_bot.py setup
  python scripts/telegram_bot.py status
  python scripts/telegram_bot.py notify --message "Resumo do dia..."
  python scripts/telegram_bot.py notify --message-file .tmp/telegram_resumo.txt
  python scripts/telegram_bot.py ask --payload-file .tmp/telegram_ask.json
  python scripts/telegram_bot.py send-doc --file "saidas/.../curriculo.pdf" --caption "CV enviado"

Códigos de saída do comando `ask`:
  0 = usuário respondeu (JSON no stdout: {"status": "answered", "answer": "..."})
  2 = usuário pediu para pular a vaga (JSON no stdout: {"status": "skipped", "answer": ""})
  3 = tempo limite atingido (JSON no stdout: {"status": "timeout", "answer": ""})
  1 = erro de configuração ou rede
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = WORKSPACE_ROOT / ".env"
TELEGRAM_API_BASE = "https://api.telegram.org"
MAX_MESSAGE_LEN = 4000
SKIP_WORDS = {"pular", "/pular", "skip", "/skip", "ignorar", "/ignorar"}


def load_env_file(env_path: Path = ENV_PATH) -> dict[str, str]:
    values: dict[str, str] = {}
    if not env_path.exists():
        return values
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        values[key] = val
    return values


def get_credentials(require_chat_id: bool = True) -> tuple[str, str]:
    file_env = load_env_file()
    token = os.environ.get("TELEGRAM_BOT_TOKEN") or file_env.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID") or file_env.get("TELEGRAM_CHAT_ID", "")

    if not token:
        print(
            json.dumps(
                {
                    "error": "TELEGRAM_BOT_TOKEN não configurado.",
                    "instrucao": "Crie o arquivo .env a partir de .env.example e preencha TELEGRAM_BOT_TOKEN.",
                },
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        sys.exit(1)

    if require_chat_id and not chat_id:
        print(
            json.dumps(
                {
                    "error": "TELEGRAM_CHAT_ID não configurado.",
                    "instrucao": "Envie /start para o seu bot no Telegram e execute: python scripts/telegram_bot.py setup",
                },
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        sys.exit(1)

    return token, chat_id


def update_env_var(key: str, value: str, env_path: Path = ENV_PATH) -> None:
    lines: list[str] = []
    found = False
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith(f"{key}="):
                lines.append(f"{key}={value}")
                found = True
            else:
                lines.append(line)
    if not found:
        lines.append(f"{key}={value}")
    env_path.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8")


def telegram_request(
    token: str,
    method: str,
    payload: dict[str, Any] | None = None,
    http_timeout: int = 35,
) -> dict[str, Any]:
    url = f"{TELEGRAM_API_BASE}/bot{token}/{method}"
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=http_timeout) as resp:
            body = resp.read().decode("utf-8")
            parsed = json.loads(body)
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Erro HTTP {exc.code} na API do Telegram ({method}): {err_body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Erro de rede ao acessar api.telegram.org ({method}): {exc.reason}") from exc

    if not parsed.get("ok"):
        raise RuntimeError(f"API do Telegram retornou erro em {method}: {parsed}")
    return parsed


def send_text_chunks(
    token: str,
    chat_id: str,
    text: str,
    parse_mode: str = "",
) -> list[dict[str, Any]]:
    chunks: list[str] = []
    remaining = text.strip()
    while remaining:
        if len(remaining) <= MAX_MESSAGE_LEN:
            chunks.append(remaining)
            break
        split_at = remaining.rfind("\n", 0, MAX_MESSAGE_LEN)
        if split_at <= 0:
            split_at = MAX_MESSAGE_LEN
        chunks.append(remaining[:split_at].rstrip())
        remaining = remaining[split_at:].lstrip()

    results = []
    for chunk in chunks:
        payload: dict[str, Any] = {
            "chat_id": chat_id,
            "text": chunk,
            "disable_web_page_preview": True,
        }
        if parse_mode:
            payload["parse_mode"] = parse_mode
        res = telegram_request(token, "sendMessage", payload)
        results.append(res.get("result", {}))
    return results


def get_latest_offset(token: str) -> int:
    res = telegram_request(token, "getUpdates", {"timeout": 0, "allowed_updates": ["message"]})
    updates = res.get("result", [])
    if not updates:
        return 0
    return int(updates[-1]["update_id"]) + 1


def cmd_status(_args: argparse.Namespace) -> int:
    token, chat_id = get_credentials(require_chat_id=False)
    try:
        me = telegram_request(token, "getMe").get("result", {})
    except RuntimeError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1

    print(
        json.dumps(
            {
                "ok": True,
                "bot_username": me.get("username", ""),
                "bot_name": me.get("first_name", ""),
                "chat_id_configurado": bool(chat_id),
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


def cmd_setup(args: argparse.Namespace) -> int:
    token, existing_chat_id = get_credentials(require_chat_id=False)
    try:
        me = telegram_request(token, "getMe").get("result", {})
    except RuntimeError as exc:
        print(f"Falha ao validar token: {exc}", file=sys.stderr)
        return 1

    bot_username = me.get("username", "")
    print(f"Bot validado com sucesso: @{bot_username}")

    if existing_chat_id and not args.force:
        print(f"TELEGRAM_CHAT_ID já está configurado no .env ({existing_chat_id}).")
        print("Enviando mensagem de teste...")
        send_text_chunks(
            token,
            existing_chat_id,
            "Conexão validada! Seu assistente de candidaturas LinkedIn está pronto para conversar por aqui.",
        )
        print("Mensagem de teste enviada com sucesso.")
        return 0

    print(f"Envie /start para @{bot_username} no Telegram agora. Aguardando até {args.wait}s...")
    deadline = time.monotonic() + args.wait
    chat_id_found = ""
    sender_name = ""

    while time.monotonic() < deadline:
        remaining = max(1, min(15, int(deadline - time.monotonic())))
        res = telegram_request(
            token,
            "getUpdates",
            {"timeout": remaining, "allowed_updates": ["message"]},
            http_timeout=remaining + 10,
        )
        updates = res.get("result", [])
        if updates:
            last_msg = updates[-1].get("message", {})
            chat = last_msg.get("chat", {})
            if chat.get("id") is not None:
                chat_id_found = str(chat["id"])
                sender_name = chat.get("first_name") or chat.get("username") or "usuário"
                # Confirma consumo dos updates anteriores
                telegram_request(token, "getUpdates", {"offset": int(updates[-1]["update_id"]) + 1, "timeout": 0})
                break

    if not chat_id_found:
        print("Nenhuma mensagem recebida dentro do tempo limite. Envie /start ao bot e rode novamente.", file=sys.stderr)
        return 1

    update_env_var("TELEGRAM_CHAT_ID", chat_id_found)
    print(f"TELEGRAM_CHAT_ID={chat_id_found} salvo em {ENV_PATH} (chat com {sender_name}).")
    send_text_chunks(
        token,
        chat_id_found,
        f"Tudo pronto, {sender_name}! O bot de candidaturas LinkedIn foi conectado com sucesso.",
    )
    return 0


def cmd_notify(args: argparse.Namespace) -> int:
    token, chat_id = get_credentials(require_chat_id=True)
    if args.message_file:
        text = Path(args.message_file).read_text(encoding="utf-8")
    else:
        text = args.message or ""

    if not text.strip():
        print(json.dumps({"error": "Mensagem vazia."}, ensure_ascii=False), file=sys.stderr)
        return 1

    try:
        results = send_text_chunks(token, chat_id, text, parse_mode=args.parse_mode)
    except RuntimeError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1

    print(
        json.dumps(
            {"ok": True, "messages_sent": len(results)},
            ensure_ascii=False,
        )
    )
    return 0


def cmd_ask(args: argparse.Namespace) -> int:
    token, chat_id = get_credentials(require_chat_id=True)

    empresa = args.empresa
    cargo = args.cargo
    url = args.url
    question = args.question
    timeout = args.timeout

    if args.payload_file:
        payload_data = json.loads(Path(args.payload_file).read_text(encoding="utf-8"))
        empresa = str(payload_data.get("empresa", empresa) or "")
        cargo = str(payload_data.get("cargo", cargo) or "")
        url = str(payload_data.get("url", url) or "")
        question = str(payload_data.get("question", question) or "")
        if payload_data.get("timeout") is not None:
            timeout = int(payload_data["timeout"])

    if not question.strip():
        print(
            json.dumps({"status": "error", "error": "Informe --question ou --payload-file com campo 'question'."}, ensure_ascii=False),
            file=sys.stderr,
        )
        return 1

    try:
        offset = get_latest_offset(token)
        header_parts = ["[Intervenção necessária — LinkedIn Easy Apply]"]
        if empresa or cargo:
            vaga_label = " — ".join(p for p in (cargo, empresa) if p)
            header_parts.append(f"Vaga: {vaga_label}")
        if url:
            header_parts.append(f"Link: {url}")

        minutos = max(1, round(timeout / 60))
        prompt_text = (
            "\n".join(header_parts)
            + "\n\nPergunta do formulário:\n"
            + question.strip()
            + f"\n\nResponda diretamente a esta mensagem (tempo limite: ~{minutos} min)."
            + '\nOu responda "pular" para ignorar esta vaga e seguir para a próxima.'
        )
        send_text_chunks(token, chat_id, prompt_text)

        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            poll_wait = max(1, min(25, int(deadline - time.monotonic())))
            res = telegram_request(
                token,
                "getUpdates",
                {
                    "offset": offset,
                    "timeout": poll_wait,
                    "allowed_updates": ["message"],
                },
                http_timeout=poll_wait + 15,
            )
            updates = res.get("result", [])
            for upd in updates:
                offset = int(upd["update_id"]) + 1
                msg = upd.get("message") or {}
                msg_chat_id = str((msg.get("chat") or {}).get("id", ""))
                text = (msg.get("text") or "").strip()
                if msg_chat_id != str(chat_id) or not text:
                    continue

                # Avança offset no servidor para não reler a mensagem depois
                telegram_request(token, "getUpdates", {"offset": offset, "timeout": 0})

                if text.lower() in SKIP_WORDS:
                    send_text_chunks(token, chat_id, "Entendido! Vou pular esta vaga e seguir para a próxima.")
                    print(json.dumps({"status": "skipped", "answer": ""}, ensure_ascii=False))
                    return 2

                send_text_chunks(
                    token,
                    chat_id,
                    "Resposta recebida! Vou preencher o formulário e salvar para futuras candidaturas.",
                )
                print(json.dumps({"status": "answered", "answer": text}, ensure_ascii=False))
                return 0

        send_text_chunks(
            token,
            chat_id,
            "Tempo esgotado sem resposta. Marquei esta vaga como pendente e segui para a próxima.",
        )
        print(json.dumps({"status": "timeout", "answer": ""}, ensure_ascii=False))
        return 3
    except RuntimeError as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


def cmd_send_doc(args: argparse.Namespace) -> int:
    token, chat_id = get_credentials(require_chat_id=True)
    file_path = Path(args.file)
    if not file_path.is_file():
        print(json.dumps({"ok": False, "error": f"Arquivo não encontrado: {file_path}"}, ensure_ascii=False), file=sys.stderr)
        return 1

    boundary = f"----CareerCVTelegram{uuid.uuid4().hex}"
    mime_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    file_bytes = file_path.read_bytes()

    parts: list[bytes] = []
    fields = {"chat_id": str(chat_id)}
    if args.caption:
        fields["caption"] = args.caption[:1024]

    for k, v in fields.items():
        parts.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{k}"\r\n\r\n'
            f"{v}\r\n".encode("utf-8")
        )

    parts.append(
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="document"; filename="{file_path.name}"\r\n'
        f"Content-Type: {mime_type}\r\n\r\n".encode("utf-8")
    )
    parts.append(file_bytes)
    parts.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)

    url = f"{TELEGRAM_API_BASE}/bot{token}/sendDocument"
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            parsed = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.HTTPError, urllib.error.URLError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1

    if not parsed.get("ok"):
        print(json.dumps({"ok": False, "error": parsed}, ensure_ascii=False), file=sys.stderr)
        return 1

    print(json.dumps({"ok": True, "file": file_path.name}, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="CLI de integração com Telegram Bot para alertas e perguntas de triagem."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_status = sub.add_parser("status", help="Valida o token e exibe status da configuração")
    p_status.set_defaults(func=cmd_status)

    p_setup = sub.add_parser("setup", help="Descobre e salva o TELEGRAM_CHAT_ID no .env")
    p_setup.add_argument("--wait", type=int, default=60, help="Segundos aguardando /start (padrão: 60)")
    p_setup.add_argument("--force", action="store_true", help="Sobrescrever TELEGRAM_CHAT_ID existente")
    p_setup.set_defaults(func=cmd_setup)

    p_notify = sub.add_parser("notify", help="Envia uma notificação de texto para o Telegram")
    p_notify.add_argument("--message", default="", help="Texto da mensagem")
    p_notify.add_argument("--message-file", default="", help="Arquivo de texto com a mensagem")
    p_notify.add_argument("--parse-mode", default="", choices=["", "HTML", "Markdown"])
    p_notify.set_defaults(func=cmd_notify)

    p_ask = sub.add_parser("ask", help="Faz uma pergunta via Telegram e aguarda a resposta do usuário")
    p_ask.add_argument("--question", default="", help="Pergunta do formulário Easy Apply")
    p_ask.add_argument("--payload-file", default="", help="Arquivo JSON com empresa, cargo, url, question e timeout")
    p_ask.add_argument("--empresa", default="", help="Nome da empresa da vaga")
    p_ask.add_argument("--cargo", default="", help="Título do cargo")
    p_ask.add_argument("--url", default="", help="URL da vaga no LinkedIn")
    p_ask.add_argument("--timeout", type=int, default=300, help="Tempo limite em segundos (padrão: 300)")
    p_ask.set_defaults(func=cmd_ask)

    p_doc = sub.add_parser("send-doc", help="Envia um arquivo (ex.: curriculo.pdf) pelo Telegram")
    p_doc.add_argument("--file", required=True, help="Caminho do arquivo a enviar")
    p_doc.add_argument("--caption", default="", help="Legenda opcional")
    p_doc.set_defaults(func=cmd_send_doc)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
