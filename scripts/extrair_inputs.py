#!/usr/bin/env python3
"""
Extrai texto de arquivos PDF colocados em inputs/ para arquivos .txt em inputs/_extraidos/.

Suporta pypdf (ou PyPDF2) e o utilitário CLI pdftotext (Poppler), usando
automaticamente o que estiver disponível no ambiente.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional, Tuple


def localizar_pdftotext() -> Optional[str]:
    """Procura pdftotext no PATH e nos caminhos comuns do macOS."""
    caminhos_extras = [
        "/opt/homebrew/bin",
        "/usr/local/bin",
        str(Path.home() / ".local" / "bin"),
    ]
    path_atual = os.environ.get("PATH", "")
    path_completo = os.pathsep.join([*caminhos_extras, path_atual])
    return shutil.which("pdftotext", path=path_completo)


def detectar_extrator() -> Tuple[Optional[str], Optional[str]]:
    """Retorna (modo, detalhe) onde modo é 'pypdf', 'PyPDF2', 'pdftotext' ou None."""
    try:
        import pypdf  # noqa: F401
        return ("pypdf", None)
    except ImportError:
        pass

    pdftotext_bin = localizar_pdftotext()
    if pdftotext_bin:
        return ("pdftotext", pdftotext_bin)

    try:
        import PyPDF2  # noqa: F401
        return ("PyPDF2", None)
    except ImportError:
        pass

    return (None, None)


def extrair_com_pypdf(pdf_path: Path, usar_pypdf2: bool = False) -> Tuple[str, int]:
    if usar_pypdf2:
        import PyPDF2 as pdf_lib  # type: ignore
    else:
        import pypdf as pdf_lib  # type: ignore

    reader = pdf_lib.PdfReader(str(pdf_path))
    paginas = []
    for idx, page in enumerate(reader.pages, start=1):
        texto = (page.extract_text() or "").strip()
        paginas.append(f"--- Página {idx} ---\n{texto}")
    return ("\n\n".join(paginas).strip(), len(reader.pages))


def extrair_com_pdftotext(pdf_path: Path, pdftotext_bin: str) -> Tuple[str, Optional[int]]:
    proc = subprocess.run(
        [pdftotext_bin, "-layout", str(pdf_path), "-"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        erro = proc.stderr.strip() or f"código de saída {proc.returncode}"
        raise RuntimeError(f"Falha no pdftotext: {erro}")

    conteudo = proc.stdout
    paginas = [p.strip() for p in conteudo.split("\f")]
    if paginas and paginas[-1] == "":
        paginas.pop()
    texto_formatado = "\n\n".join(
        f"--- Página {i} ---\n{p}" for i, p in enumerate(paginas, start=1)
    ).strip()
    return (texto_formatado, len(paginas) if paginas else None)


def encontrar_pdfs(inputs_dir: Path, output_dir: Path) -> list[Path]:
    pdfs: list[Path] = []
    for caminho in sorted(inputs_dir.rglob("*")):
        if not caminho.is_file():
            continue
        if caminho.suffix.lower() != ".pdf":
            continue
        # Ignora arquivos ocultos ou dentro de _extraidos/
        try:
            rel = caminho.relative_to(inputs_dir)
        except ValueError:
            continue
        if any(parte.startswith(".") or parte == output_dir.name for parte in rel.parts):
            continue
        pdfs.append(caminho)
    return pdfs


def main() -> int:
    raiz_projeto = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(
        description="Extrai texto dos PDFs em inputs/ para inputs/_extraidos/."
    )
    parser.add_argument(
        "--dir",
        type=Path,
        default=raiz_projeto / "inputs",
        help="Pasta de entrada com os documentos brutos (padrão: ./inputs).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Reextrai todos os PDFs mesmo que o .txt já esteja atualizado.",
    )
    args = parser.parse_args()

    inputs_dir: Path = args.dir.resolve()
    output_dir: Path = inputs_dir / "_extraidos"

    if not inputs_dir.exists():
        print(f"Erro: pasta não encontrada: {inputs_dir}", file=sys.stderr)
        return 1

    pdfs = encontrar_pdfs(inputs_dir, output_dir)
    if not pdfs:
        print(f"Nenhum arquivo PDF encontrado em {inputs_dir}.")
        return 0

    modo, detalhe = detectar_extrator()
    if modo is None:
        print(
            "Erro: nenhum extrator de PDF disponível (nem 'pypdf' nem 'pdftotext').\n"
            "Instale uma das opções abaixo:\n"
            "  - Poppler (recomendado no macOS): brew install poppler\n"
            "  - Biblioteca Python pypdf:        pip3 install pypdf",
            file=sys.stderr,
        )
        return 2

    output_dir.mkdir(parents=True, exist_ok=True)
    extraidos = 0
    ignorados = 0
    erros = 0

    print(f"Extrator ativo: {modo}")
    for pdf_path in pdfs:
        rel = pdf_path.relative_to(inputs_dir)
        destino = (output_dir / rel).with_suffix(".txt")
        destino.parent.mkdir(parents=True, exist_ok=True)

        if (
            not args.force
            and destino.exists()
            and destino.stat().st_mtime >= pdf_path.stat().st_mtime
        ):
            print(f"[OK/atualizado] {rel} -> _extraidos/{rel.with_suffix('.txt')}")
            ignorados += 1
            continue

        try:
            if modo == "pypdf":
                texto, num_paginas = extrair_com_pypdf(pdf_path, usar_pypdf2=False)
            elif modo == "PyPDF2":
                texto, num_paginas = extrair_com_pypdf(pdf_path, usar_pypdf2=True)
            else:
                assert detalhe is not None
                texto, num_paginas = extrair_com_pdftotext(pdf_path, detalhe)

            cabecalho = [
                f"# Origem: {rel}",
                f"# Extrator: {modo}",
                f"# Páginas: {num_paginas if num_paginas is not None else 'desconhecido'}",
                "",
            ]
            destino.write_text("\n".join(cabecalho) + texto + "\n", encoding="utf-8")

            texto_util = texto.replace("--- Página", "").strip()
            if len(texto_util) < 30:
                print(
                    f"[AVISO] {rel}: quase nenhum texto extraído "
                    "(pode ser um PDF escaneado/imagem; considere transcrever em .txt/.md)."
                )
            else:
                print(f"[EXTRAÍDO] {rel} -> _extraidos/{rel.with_suffix('.txt')}")
            extraidos += 1
        except Exception as exc:
            print(f"[ERRO] Falha ao extrair {rel}: {exc}", file=sys.stderr)
            erros += 1

    print(
        f"\nResumo: {extraidos} extraído(s), {ignorados} já atualizado(s), {erros} erro(s)."
    )
    return 1 if erros > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
