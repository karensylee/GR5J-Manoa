#!/usr/bin/env bash
# Build from the repository root after code/04_run_all.sh: derived data, numbers, figures (notebook),
# bibliography, PDF and the project page.
set -euo pipefail
cd "$(dirname "$0")/.."
Rscript code/08_dem_export.R
Rscript code/08_baseflow.R
Rscript code/08_multistart_exchange.R
python3 code/08_numbers.py
python3 -m jupyter nbconvert --to notebook --execute --inplace notebooks/figures.ipynb
python3 code/08_refs.py ${CHECK_DOI:+--check}

cd paper_v2
rm -f main.aux main.bbl main.blg main.log main.out main.toc main.pdf
pdflatex -interaction=nonstopmode -halt-on-error main.tex > /dev/null
bibtex main > /dev/null || { cat main.blg; exit 1; }
pdflatex -interaction=nonstopmode -halt-on-error main.tex > /dev/null
for i in 1 2 3; do
  pdflatex -interaction=nonstopmode -halt-on-error main.tex > /dev/null
  grep -a -q "Rerun to get" main.log || break
done

warn=$(grep -a -c -E "LaTeX Warning|Package .* Warning" main.log || true)
undef=$(grep -a -c -E "undefined|multiply defined" main.log || true)
boxes=$(grep -a -c -E "^Overfull" main.log || true)
bibw=$(grep -a -c "^Warning--" main.blg || true)
pages=$(grep -a -o "Output written on main.pdf ([0-9]* pages" main.log | grep -o "[0-9]* pages" || true)
cd ..
python3 code/09_build_page.py
echo "warnings=$warn undefined_or_multiply_defined=$undef overfull=$boxes bibtex_warnings=$bibw $pages"
