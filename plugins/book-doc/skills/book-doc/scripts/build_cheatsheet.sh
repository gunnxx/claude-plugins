#!/usr/bin/env bash
# Build the three-column cheat sheet PDF from its main.tex.
# Usage: build_cheatsheet.sh <dir/main.tex> [max_pages]
# Copies the three style files of the cheat sheet template beside main.tex and writes main.pdf
# there. Uses a local pdflatex when present, else the texlive/texlive:latest-medium Docker image.
# Fails on any LaTeX error, on an overfull box, and when the PDF has more than max_pages pages
# (default 4).
set -euo pipefail
[ $# -ge 1 ] && [ $# -le 2 ] || { echo "usage: build_cheatsheet.sh <dir/main.tex> [max_pages]" >&2; exit 2; }
tex=$(realpath "$1"); max=${2:-4}
[ -f "$tex" ] || { echo "no such file: $tex" >&2; exit 2; }
here=$(dirname "$(realpath "$0")")
dir=$(dirname "$tex"); name=$(basename "$tex" .tex)
cp "$here"/../assets/latex/cheatsheet/*.sty "$dir/"
cd "$dir"
run="pdflatex -interaction=nonstopmode -halt-on-error $name.tex > build.log"
if command -v pdflatex >/dev/null; then
  sh -c "$run" || { grep -A3 '^!' "$name.log" >&2; exit 1; }
else
  docker run --rm -u "$(id -u):$(id -g)" -v "$PWD":/w -w /w texlive/texlive:latest-medium sh -c "$run" \
    || { grep -A3 '^!' "$name.log" >&2; exit 1; }
fi
if grep -q 'Overfull' build.log; then
  grep -A2 'Overfull' build.log >&2
  echo "overfull boxes: shorten the line, or narrow the table columns" >&2; exit 1
fi
pages=$(grep -a -o 'Output written on .* (\([0-9]*\) page' "$name.log" | grep -o '[0-9]* page' | grep -o '[0-9]*')
rm -f "$name.aux" "$name.out" build.log
if [ "$pages" -gt "$max" ]; then
  echo "the sheet has $pages pages, more than the limit of $max: cut content, do not shrink the font" >&2; exit 1
fi
rm -f "$name.log"
echo "built $dir/$name.pdf ($pages pages, limit $max)"
