#!/usr/bin/env bash
# ==============================================================================
# Compila um arquivo .tex para PDF, limpa arquivos auxiliares e informa páginas.
# Uso: ./scripts/compilar.sh caminho/para/curriculo.tex
# ==============================================================================
set -euo pipefail

# Garante inclusão de caminhos comuns no macOS (Homebrew, MacTeX/BasicTeX, local)
export PATH="/opt/homebrew/bin:/usr/local/bin:/Library/TeX/texbin:$HOME/.local/bin:$HOME/.cargo/bin:$PATH"

if [[ $# -lt 1 ]]; then
  echo "Uso: $0 <caminho-do-arquivo.tex>" >&2
  exit 1
fi

TEX_INPUT="$1"

if [[ ! -f "$TEX_INPUT" ]]; then
  echo "Erro: arquivo não encontrado: $TEX_INPUT" >&2
  exit 1
fi

if [[ "$TEX_INPUT" != *.tex ]]; then
  echo "Erro: o arquivo informado não possui extensão .tex: $TEX_INPUT" >&2
  exit 1
fi

# Resolve caminho absoluto
TEX_DIR="$(cd "$(dirname "$TEX_INPUT")" && pwd)"
TEX_FILE="$(basename "$TEX_INPUT")"
BASE_NAME="${TEX_FILE%.tex}"
TEX_ABS="$TEX_DIR/$TEX_FILE"
PDF_ABS="$TEX_DIR/$BASE_NAME.pdf"

# Detecta compilador LaTeX (permite override via LATEX_ENGINE=tectonic|pdflatex)
ENGINE="${LATEX_ENGINE:-}"
if [[ -z "$ENGINE" ]]; then
  if command -v tectonic >/dev/null 2>&1; then
    ENGINE="tectonic"
  elif command -v pdflatex >/dev/null 2>&1; then
    ENGINE="pdflatex"
  fi
fi

if [[ -z "$ENGINE" ]]; then
  cat >&2 <<'EOF'
Erro: nenhum compilador LaTeX encontrado ('tectonic' ou 'pdflatex').

Instalação mais leve recomendada no macOS (via Homebrew):
  brew install tectonic

Alternativa tradicional com pdflatex (BasicTeX ~100 MB, muito menor que o MacTeX completo):
  brew install --cask basictex
EOF
  exit 2
fi

limpar_auxiliares() {
  rm -f \
    "$TEX_DIR/$BASE_NAME.aux" \
    "$TEX_DIR/$BASE_NAME.log" \
    "$TEX_DIR/$BASE_NAME.out" \
    "$TEX_DIR/$BASE_NAME.fls" \
    "$TEX_DIR/$BASE_NAME.fdb_latexmk" \
    "$TEX_DIR/$BASE_NAME.synctex.gz" \
    "$TEX_DIR/$BASE_NAME.toc"
}

echo "Compilando '$TEX_ABS' com $ENGINE..."

if [[ "$ENGINE" == "tectonic" ]]; then
  if ! tectonic --outdir "$TEX_DIR" "$TEX_ABS"; then
    limpar_auxiliares
    echo "Erro: falha na compilação com tectonic." >&2
    exit 1
  fi
elif [[ "$ENGINE" == "pdflatex" ]]; then
  if ! pdflatex -interaction=nonstopmode -halt-on-error -output-directory="$TEX_DIR" "$TEX_ABS" >/dev/null 2>&1; then
    echo "Erro: falha na compilação com pdflatex. Trecho relevante do log:" >&2
    if [[ -f "$TEX_DIR/$BASE_NAME.log" ]]; then
      grep -A 4 -E '^!|Emergency stop|Undefined control sequence|Fatal error' "$TEX_DIR/$BASE_NAME.log" | head -n 40 >&2 || true
    fi
    limpar_auxiliares
    exit 1
  fi
  # Segunda passagem silenciosa para garantir estabilidade de referências/hyperref
  pdflatex -interaction=nonstopmode -halt-on-error -output-directory="$TEX_DIR" "$TEX_ABS" >/dev/null 2>&1 || true
else
  echo "Erro: compilador não suportado em LATEX_ENGINE: $ENGINE (use 'tectonic' ou 'pdflatex')." >&2
  exit 1
fi

limpar_auxiliares

if [[ ! -f "$PDF_ABS" ]]; then
  echo "Erro: o PDF esperado não foi gerado em $PDF_ABS" >&2
  exit 1
fi

# Conta páginas do PDF final usando o melhor utilitário disponível
contar_paginas() {
  local pdf="$1"
  local n=""

  if command -v pdfinfo >/dev/null 2>&1; then
    n="$(pdfinfo "$pdf" 2>/dev/null | awk '/^Pages:/ {print $2}')"
    if [[ "$n" =~ ^[0-9]+$ ]]; then
      echo "$n"
      return 0
    fi
  fi

  if [[ "$(uname -s)" == "Darwin" ]] && command -v osascript >/dev/null 2>&1; then
    n="$(osascript -l JavaScript -e '
      ObjC.import("PDFKit");
      function run(argv) {
        var url = $.NSURL.fileURLWithPath(argv[0]);
        var doc = $.PDFDocument.alloc.initWithURL(url);
        return doc ? String(doc.pageCount) : "";
      }
    ' "$pdf" 2>/dev/null || true)"
    if [[ "$n" =~ ^[0-9]+$ ]]; then
      echo "$n"
      return 0
    fi
  fi

  if command -v python3 >/dev/null 2>&1; then
    n="$(python3 -c '
import sys
try:
    import pypdf
    print(len(pypdf.PdfReader(sys.argv[1]).pages))
except Exception:
    pass
' "$pdf" 2>/dev/null || true)"
    if [[ "$n" =~ ^[0-9]+$ ]]; then
      echo "$n"
      return 0
    fi
  fi

  if command -v mdls >/dev/null 2>&1; then
    n="$(mdls -raw -name kMDItemNumberOfPages "$pdf" 2>/dev/null || true)"
    if [[ "$n" =~ ^[0-9]+$ ]]; then
      echo "$n"
      return 0
    fi
  fi

  echo "desconhecido"
}

PAGINAS="$(contar_paginas "$PDF_ABS")"

echo "PDF gerado: $PDF_ABS"
echo "Compilador: $ENGINE"
echo "Páginas: $PAGINAS"

if [[ "$PAGINAS" =~ ^[0-9]+$ ]] && (( PAGINAS > 1 )); then
  echo "AVISO: O currículo tem $PAGINAS páginas (meta ATS: 1 página). Reduza ou ajuste o conteúdo e recompile."
fi
