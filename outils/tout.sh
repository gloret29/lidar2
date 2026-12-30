#!/bin/bash
# Schéma -> carte -> routage -> contrôles
set -eo pipefail
cd "$(dirname "$0")"
python3 gen_sch.py
python3 gen_pcb.py 2>&1 | tail -1
python3 route.py "${1:-40}" ${2:+"$2"} 2>&1 | grep -vE 'assert|AddOutline|^\s+at '
cd ../carte
kicad-cli sch erc --severity-error -o erc.rpt lidar.kicad_sch | grep -i viol || true
kicad-cli pcb drc --severity-all --schematic-parity -o drc.rpt lidar.kicad_pcb 2>&1 | grep -E 'Viol|Trouv'
{ grep -oE '^\[[a-z_]+\]' drc.rpt || true; } | sort | uniq -c
