#!/usr/bin/env python3
"""
Compila um arquivo .tex para PDF de forma multiplataforma (Windows, Linux e macOS),
remove arquivos auxiliares e informa a quantidade de páginas do PDF final.

Uso:
  python scripts/compilar.py caminho/para/curriculo.tex
  python3 scripts/compilar.py caminho/para/curriculo.tex
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

AUX_EXTENSIONS = (".aux", ".log", ".out", ".fls", ".fdb_latexmk", ".synctex.gz", ".toc")
WORKSPACE_ROOT = Path(__file__).resolve().parent.parent


def find_local_portable_pdflatex() -> str:
    """Procura uma instalação portátil do TinyTeX dentro do workspace (.tools/TinyTeX)."""
    candidates = [
        WORKSPACE_ROOT / ".tools" / "TinyTeX" / "bin" / "windows" / "pdflatex.exe",
        WORKSPACE_ROOT / ".tools" / "TinyTeX" / "bin" / "win32" / "pdflatex.exe",
        WORKSPACE_ROOT / ".tools" / "TinyTeX" / "bin" / "x86_64-linux" / "pdflatex",
        WORKSPACE_ROOT / ".tools" / "TinyTeX" / "bin" / "universal-darwin" / "pdflatex",
    ]
    for path in candidates:
        if path.is_file():
            return str(path)
    return ""


def find_latex_engine() -> tuple[str, str]:
    """Detecta pdflatex portátil local, tectonic ou pdflatex do sistema."""
    override = os.environ.get("LATEX_ENGINE", "").strip().lower()

    if override in ("", "pdflatex"):
        local_pdflatex = find_local_portable_pdflatex()
        if local_pdflatex:
            return "pdflatex", local_pdflatex

    extra_dirs: list[str] = []
    if os.name == "nt":
        local_app = os.environ.get("LOCALAPPDATA", "")
        user_profile = os.environ.get("USERPROFILE", "")
        program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
        extra_dirs.extend(
            [
                str(Path(local_app) / "Programs" / "Tectonic"),
                str(Path(local_app) / "Programs" / "MiKTeX" / "miktex" / "bin" / "x64"),
                str(Path(program_files) / "MiKTeX" / "miktex" / "bin" / "x64"),
                str(Path(user_profile) / ".cargo" / "bin"),
                str(Path(user_profile) / "scoop" / "shims"),
                str(Path(local_app) / "Microsoft" / "WinGet" / "Links"),
            ]
        )
    else:
        home = str(Path.home())
        extra_dirs.extend(
            [
                "/opt/homebrew/bin",
                "/usr/local/bin",
                "/Library/TeX/texbin",
                f"{home}/.local/bin",
                f"{home}/.cargo/bin",
            ]
        )

    search_path = os.pathsep.join([os.environ.get("PATH", ""), *extra_dirs])

    candidates = [override] if override else ["tectonic", "pdflatex"]
    for eng in candidates:
        if eng not in {"tectonic", "pdflatex"}:
            continue
        found = shutil.which(eng, path=search_path)
        if found:
            return eng, found

    if os.name == "nt" and not override:
        wsl_exe = shutil.which("wsl")
        if wsl_exe:
            chk = subprocess.run(
                [wsl_exe, "sh", "-c", "command -v pdflatex >/dev/null 2>&1"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            if chk.returncode == 0:
                return "wsl-pdflatex", wsl_exe

    return "", ""


def limpar_auxiliares(tex_dir: Path, base_name: str) -> None:
    for ext in AUX_EXTENSIONS:
        aux_file = tex_dir / f"{base_name}{ext}"
        if aux_file.exists():
            try:
                aux_file.unlink()
            except OSError:
                pass


def contar_paginas(pdf_path: Path) -> int | None:
    pdfinfo = shutil.which("pdfinfo")
    if pdfinfo:
        try:
            res = subprocess.run([pdfinfo, str(pdf_path)], capture_output=True, text=True, check=False)
            for line in res.stdout.splitlines():
                if line.startswith("Pages:"):
                    val = line.split(":", 1)[1].strip()
                    if val.isdigit():
                        return int(val)
        except OSError:
            pass

    try:
        import pypdf  # type: ignore

        return len(pypdf.PdfReader(str(pdf_path)).pages)
    except Exception:
        pass

    # Fallback puro em Python lendo objetos /Type /Page no PDF
    try:
        raw = pdf_path.read_bytes()
        matches = re.findall(rb"/Type\s*/Page\b", raw)
        if matches:
            return len(matches)
    except OSError:
        pass

    return None


def main() -> int:
    if len(sys.argv) < 2:
        print(f"Uso: {sys.argv[0]} <caminho-do-arquivo.tex>", file=sys.stderr)
        return 1

    tex_path = Path(sys.argv[1]).expanduser().resolve()
    if not tex_path.is_file():
        print(f"Erro: arquivo não encontrado: {tex_path}", file=sys.stderr)
        return 1
    if tex_path.suffix.lower() != ".tex":
        print(f"Erro: o arquivo informado não possui extensão .tex: {tex_path}", file=sys.stderr)
        return 1

    tex_dir = tex_path.parent
    base_name = tex_path.stem
    pdf_path = tex_dir / f"{base_name}.pdf"

    engine, exe = find_latex_engine()
    if not engine:
        print(
            "Erro: nenhum compilador LaTeX encontrado ('tectonic' ou 'pdflatex').\n\n"
            "No Windows (recomendado, leve e rápido):\n"
            "  Baixe o binário oficial do Tectonic em https://github.com/tectonic-typesetting/tectonic/releases\n"
            "  e extraia tectonic.exe em %LOCALAPPDATA%\\Programs\\Tectonic\\\n"
            "Ou alternativa com MiKTeX:\n"
            "  winget install MiKTeX.MiKTeX\n",
            file=sys.stderr,
        )
        return 2

    print(f"Compilando '{tex_path}' com {engine}...")

    if engine == "tectonic":
        # Tenta primeiro 100% offline usando cache local (mais rápido e funciona dentro do sandbox)
        res = subprocess.run(
            [exe, "--only-cached", "--outdir", str(tex_dir), str(tex_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0:
            # Fallback permitindo baixar pacotes faltantes do bundle
            res = subprocess.run([exe, "--outdir", str(tex_dir), str(tex_path)], check=False)
        if res.returncode != 0:
            limpar_auxiliares(tex_dir, base_name)
            print("Erro: falha na compilação com tectonic.", file=sys.stderr)
            return 1
    elif engine == "wsl-pdflatex":
        # Converte caminho Windows (C:\...) para caminho WSL (/mnt/c/...)
        win_dir_str = str(tex_dir).replace("\\", "/")
        win_tex_str = str(tex_path).replace("\\", "/")
        wsl_dir = subprocess.run(
            [exe, "wslpath", "-a", win_dir_str], capture_output=True, text=True, check=False
        ).stdout.strip()
        wsl_tex = subprocess.run(
            [exe, "wslpath", "-a", win_tex_str], capture_output=True, text=True, check=False
        ).stdout.strip()
        cmd = [
            exe,
            "pdflatex",
            "-interaction=nonstopmode",
            "-halt-on-error",
            f"-output-directory={wsl_dir}",
            wsl_tex,
        ]
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        if res.returncode != 0:
            print("Erro: falha na compilação com pdflatex via WSL.", file=sys.stderr)
            limpar_auxiliares(tex_dir, base_name)
            return 1
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    else:
        cmd = [
            exe,
            "-interaction=nonstopmode",
            "-halt-on-error",
            f"-output-directory={tex_dir}",
            str(tex_path),
        ]
        run_env = os.environ.copy()
        exe_dir = str(Path(exe).parent)
        run_env["PATH"] = exe_dir + os.pathsep + run_env.get("PATH", "")
        res = subprocess.run(cmd, env=run_env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        if res.returncode != 0:
            print("Erro: falha na compilação com pdflatex. Trecho relevante do log:", file=sys.stderr)
            log_file = tex_dir / f"{base_name}.log"
            if log_file.is_file():
                lines = log_file.read_text(encoding="utf-8", errors="replace").splitlines()
                shown = 0
                for idx, line in enumerate(lines):
                    if line.startswith("!") or any(
                        tok in line for tok in ("Emergency stop", "Undefined control sequence", "Fatal error")
                    ):
                        for snippet in lines[idx : idx + 5]:
                            print(snippet, file=sys.stderr)
                            shown += 1
                        if shown >= 40:
                            break
            limpar_auxiliares(tex_dir, base_name)
            return 1
        # Segunda passagem silenciosa para estabilidade de referências/hyperref
        subprocess.run(cmd, env=run_env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)

    limpar_auxiliares(tex_dir, base_name)

    if not pdf_path.is_file():
        print(f"Erro: o PDF esperado não foi gerado em {pdf_path}", file=sys.stderr)
        return 1

    paginas = contar_paginas(pdf_path)
    pag_str = str(paginas) if paginas is not None else "desconhecido"

    print(f"PDF gerado: {pdf_path}")
    print(f"Compilador: {engine}")
    print(f"Páginas: {pag_str}")

    if paginas is not None and paginas > 1:
        print(
            f"AVISO: O currículo tem {paginas} páginas (meta ATS: 1 página). "
            "Reduza ou ajuste o conteúdo e recompile."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
