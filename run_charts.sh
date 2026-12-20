#!/usr/bin/env bash
# Все графики презентации (PNG + SVG). Шрифт Golos Text берётся из /tmp/fonts, если он есть.
set -e
cd "$(dirname "$0")/../presentation/defense_pack"
for s in make_charts.py make_natural_chart.py make_scatter_scale_act.py make_scheme.py make_maps.py make_five100_chart.py make_dfo_chart.py \
         make_slide13.py make_c14s.py make_slide14.py make_cards14.py make_did_net.py make_slide15.py make_cards15_numbers.py make_slide16.py make_slide17.py; do
  echo "== $s"; python3 "$s"
done
