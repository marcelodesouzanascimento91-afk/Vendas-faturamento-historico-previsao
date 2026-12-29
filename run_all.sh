#!/usr/bin/env bash
# Reproduz o projeto inteiro a partir do zero.
set -euo pipefail
cd "$(dirname "$0")"
python3 pipeline/gerar_dados_ficticios.py
python3 pipeline/limpeza.py
python3 pipeline/modelo.py
python3 pipeline/gerar_planilha.py
python3 pipeline/gerar_dashboard.py
echo "Pronto. Abra dashboard/index.html e planilha/*.xlsx."
