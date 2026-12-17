#!/usr/bin/env python3
"""
Gerenciador local de histórico de vagas e candidaturas (LinkedIn Easy Apply).

Mantém:
  - saidas/historico_vagas.json (fonte estruturada para o agente)
  - saidas/historico_vagas.csv  (espelho legível para planilhas)

Uso:
  python scripts/historico_vagas.py check --url "https://www.linkedin.com/jobs/view/1234567890/"
  python scripts/historico_vagas.py count-today --limit 10
  python scripts/historico_vagas.py add --id 1234567890 --empresa "Acme" --cargo "Dev Full Stack" \
      --url "https://www.linkedin.com/jobs/view/1234567890/" --status inscrito --aderencia Alta \
      --pasta "saidas/2026-12-12_acme" --notas "Easy Apply concluído"
  python scripts/historico_vagas.py stats
  python scripts/historico_vagas.py list --date 2026-12-12
  python scripts/historico_vagas.py stage-cv --src saidas/2026-12-12_acme/curriculo.pdf \
      --uploads-dir .tmp/cv_uploads --filename CV_Nome_Sobrenome_Acme.pdf
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
SAIDAS_DIR = WORKSPACE_ROOT / "saidas"
JSON_PATH = SAIDAS_DIR / "historico_vagas.json"
CSV_PATH = SAIDAS_DIR / "historico_vagas.csv"

VALID_STATUSES = {
    "inscrito",
    "pronta_envio",
    "descartada_baixa_aderencia",
    "descartada_filtro",
    "pendente_resposta",
    "erro_envio",
}

CSV_FIELDS = [
    "job_id",
    "data",
    "empresa",
    "cargo",
    "status",
    "aderencia",
    "url",
    "pasta_cv",
    "notas",
    "criado_em",
    "atualizado_em",
]


def extract_linkedin_job_id(url: str | None) -> str:
    """Extrai o ID numérico da vaga a partir de URLs comuns do LinkedIn."""
    if not url:
        return ""
    parsed = urlparse(url.strip())
    # Formato /jobs/view/1234567890/ ou /jobs/view/slug-1234567890/
    match = re.search(r"/jobs/view/(?:[^/]*-)?(\d+)", parsed.path)
    if match:
        return match.group(1)
    # Formato ?currentJobId=1234567890
    qs = parse_qs(parsed.query)
    for key in ("currentJobId", "jobId"):
        if key in qs and qs[key]:
            digits = re.sub(r"\D", "", qs[key][0])
            if digits:
                return digits
    return ""


def normalize_url(url: str | None, job_id: str = "") -> str:
    """Normaliza a URL da vaga para formato canônico quando houver job_id."""
    if job_id:
        return f"https://www.linkedin.com/jobs/view/{job_id}/"
    if not url:
        return ""
    parsed = urlparse(url.strip())
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}".rstrip("/")


def load_records(json_path: Path = JSON_PATH) -> list[dict[str, Any]]:
    if not json_path.exists():
        return []
    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return data
    except json.JSONDecodeError as exc:
        print(
            json.dumps({"error": f"Arquivo JSON corrompido em {json_path}: {exc}"}, ensure_ascii=False),
            file=sys.stderr,
        )
        sys.exit(1)
    return []


def save_records(
    records: list[dict[str, Any]],
    json_path: Path = JSON_PATH,
    csv_path: Path = CSV_PATH,
) -> None:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(records, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for rec in records:
            writer.writerow({k: rec.get(k, "") for k in CSV_FIELDS})


def find_record(
    records: list[dict[str, Any]],
    job_id: str,
    url: str,
) -> tuple[int, dict[str, Any]] | tuple[None, None]:
    norm_url = normalize_url(url, job_id)
    for idx, rec in enumerate(records):
        if job_id and rec.get("job_id") == job_id:
            return idx, rec
        if norm_url and normalize_url(rec.get("url", ""), rec.get("job_id", "")) == norm_url:
            return idx, rec
    return None, None


def cmd_check(args: argparse.Namespace) -> int:
    job_id = (args.id or "").strip() or extract_linkedin_job_id(args.url)
    url = (args.url or "").strip()
    if not job_id and not url:
        print(json.dumps({"error": "Informe --id ou --url"}, ensure_ascii=False), file=sys.stderr)
        return 1

    records = load_records(Path(args.db))
    _, rec = find_record(records, job_id, url)
    out = {
        "exists": rec is not None,
        "job_id": job_id,
        "canonical_url": normalize_url(url, job_id),
        "record": rec,
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


def cmd_count_today(args: argparse.Namespace) -> int:
    today = args.date or datetime.now().strftime("%Y-%m-%d")
    records = load_records(Path(args.db))
    day_records = [r for r in records if r.get("data") == today]
    inscritos = sum(1 for r in day_records if r.get("status") == "inscrito")
    prontas = sum(1 for r in day_records if r.get("status") == "pronta_envio")
    limit = args.limit
    out = {
        "date": today,
        "inscrito": inscritos,
        "pronta_envio": prontas,
        "total_processadas": len(day_records),
        "limite_diario": limit,
        "restantes": max(0, limit - inscritos),
        "restantes_preparo": max(0, limit - (inscritos + prontas)),
        "limite_atingido": inscritos >= limit,
        "limite_preparo_atingido": (inscritos + prontas) >= limit,
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    job_id = (args.id or "").strip() or extract_linkedin_job_id(args.url)
    url = normalize_url(args.url, job_id)
    if not job_id and not url:
        print(json.dumps({"error": "Informe --id ou --url válido"}, ensure_ascii=False), file=sys.stderr)
        return 1

    now_iso = datetime.now().isoformat(timespec="seconds")
    today = args.date or datetime.now().strftime("%Y-%m-%d")
    db_path = Path(args.db)
    csv_path = db_path.with_suffix(".csv")
    records = load_records(db_path)

    idx, existing = find_record(records, job_id, url)
    record = {
        "job_id": job_id,
        "data": today,
        "empresa": args.empresa.strip(),
        "cargo": args.cargo.strip(),
        "status": args.status,
        "aderencia": (args.aderencia or "").strip(),
        "url": url,
        "pasta_cv": (args.pasta or "").strip(),
        "notas": (args.notas or "").strip(),
        "criado_em": existing["criado_em"] if existing else now_iso,
        "atualizado_em": now_iso,
    }

    action = "updated" if existing is not None else "created"
    if idx is not None:
        records[idx] = record
    else:
        records.append(record)

    save_records(records, db_path, csv_path)
    print(json.dumps({"action": action, "record": record}, indent=2, ensure_ascii=False))
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    today = args.date or datetime.now().strftime("%Y-%m-%d")
    records = load_records(Path(args.db))
    day_records = [r for r in records if r.get("data") == today]

    def count_by_status(items: list[dict[str, Any]]) -> dict[str, int]:
        counts: dict[str, int] = {s: 0 for s in sorted(VALID_STATUSES)}
        for item in items:
            st = item.get("status", "desconhecido")
            counts[st] = counts.get(st, 0) + 1
        return counts

    out = {
        "date": today,
        "hoje": {
            "total": len(day_records),
            "por_status": count_by_status(day_records),
        },
        "historico_geral": {
            "total": len(records),
            "por_status": count_by_status(records),
        },
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    records = load_records(Path(args.db))
    filtered = records
    if args.date:
        filtered = [r for r in filtered if r.get("data") == args.date]
    if args.status:
        filtered = [r for r in filtered if r.get("status") == args.status]
    print(json.dumps(filtered, indent=2, ensure_ascii=False))
    return 0


def cmd_stage_cv(args: argparse.Namespace) -> int:
    src = Path(args.src).expanduser().resolve()
    if not src.is_file():
        print(json.dumps({"ok": False, "error": f"PDF não encontrado: {src}"}, ensure_ascii=False), file=sys.stderr)
        return 1
    filename = Path(args.filename).name
    if not filename.endswith(".pdf"):
        filename += ".pdf"
    uploads_dir = Path(args.uploads_dir).expanduser().resolve()
    uploads_dir.mkdir(parents=True, exist_ok=True)
    dest = uploads_dir / filename
    shutil.copy2(src, dest)

    out: dict[str, Any] = {"ok": True, "filename": filename, "dest": str(dest)}
    print(json.dumps(out, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Gerencia histórico e deduplicação de vagas do LinkedIn."
    )
    parser.add_argument(
        "--db",
        default=str(JSON_PATH),
        help=f"Caminho para o arquivo JSON do histórico (padrão: {JSON_PATH})",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="Verifica se uma vaga já foi processada")
    p_check.add_argument("--id", default="", help="ID numérico da vaga no LinkedIn")
    p_check.add_argument("--url", default="", help="URL da vaga no LinkedIn")
    p_check.set_defaults(func=cmd_check)

    p_count = sub.add_parser("count-today", help="Conta candidaturas enviadas hoje")
    p_count.add_argument("--limit", type=int, default=10, help="Limite diário (padrão: 10)")
    p_count.add_argument("--date", default="", help="Data YYYY-MM-DD (padrão: hoje)")
    p_count.set_defaults(func=cmd_count_today)

    p_add = sub.add_parser("add", help="Registra ou atualiza uma vaga no histórico")
    p_add.add_argument("--id", default="", help="ID numérico da vaga no LinkedIn")
    p_add.add_argument("--url", default="", help="URL da vaga no LinkedIn")
    p_add.add_argument("--empresa", required=True, help="Nome da empresa")
    p_add.add_argument("--cargo", required=True, help="Título do cargo")
    p_add.add_argument(
        "--status",
        required=True,
        choices=sorted(VALID_STATUSES),
        help="Status final da vaga",
    )
    p_add.add_argument("--aderencia", default="", help="Aderência qualitativa (ex.: Alta, Média-Alta)")
    p_add.add_argument("--pasta", default="", help="Pasta do currículo gerado em saidas/")
    p_add.add_argument("--notas", default="", help="Observações adicionais")
    p_add.add_argument("--date", default="", help="Data YYYY-MM-DD (padrão: hoje)")
    p_add.set_defaults(func=cmd_add)

    p_stats = sub.add_parser("stats", help="Exibe estatísticas do dia e do histórico geral")
    p_stats.add_argument("--date", default="", help="Data YYYY-MM-DD (padrão: hoje)")
    p_stats.set_defaults(func=cmd_stats)

    p_list = sub.add_parser("list", help="Lista vagas registradas com filtros opcionais")
    p_list.add_argument("--date", default="", help="Filtrar por data YYYY-MM-DD")
    p_list.add_argument("--status", default="", choices=[""] + sorted(VALID_STATUSES))
    p_list.set_defaults(func=cmd_list)

    p_stage = sub.add_parser("stage-cv", help="Copia o curriculo.pdf com nome padronizado para upload")
    p_stage.add_argument("--src", required=True, help="Caminho do curriculo.pdf compilado")
    p_stage.add_argument("--uploads-dir", default=".tmp/cv_uploads", help="Diretório temporário de destino (padrão: .tmp/cv_uploads)")
    p_stage.add_argument("--filename", required=True, help="Nome do arquivo PDF para upload (sem subdiretórios)")
    p_stage.set_defaults(func=cmd_stage_cv)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
