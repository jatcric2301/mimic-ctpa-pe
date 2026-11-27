#!/usr/bin/env bash
# Usage: ./run_all.sh path/to/registry.numbers
set -euo pipefail
REG="${1:?path to registry file}"
python scripts/01_code_reports.py "$REG"
python scripts/02_analysis_rv.py
python scripts/03_analysis_cac.py
python scripts/08_figures_cac.py
echo "Aggregate tables are in outputs/. Patient-level files are in private/ (never commit)."
