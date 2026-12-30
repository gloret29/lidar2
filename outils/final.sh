#!/bin/bash
# tout refaire puis exporter ; s'arrête au premier routage complet
cd "$(dirname "$0")"
for passes in 30 45 20; do
    ./tout.sh $passes
    if ! grep -q '^\[unconnected' ../carte/drc.rpt; then break; fi
    grep -A5 '^\[unconnected' ../carte/drc.rpt | head -12
done
grep -A4 -E '^\[(track|clear|hole|short|court|via)' ../carte/drc.rpt | head -30
python3 masse.py 2>&1 | grep -v assert
python3 fab.py 2>&1 | grep -v assert
