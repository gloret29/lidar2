"""Fichiers de commande JLCPCB : gerbers + perçage (zip), et liste des composants à souder."""
import csv, json, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
from design import PARTS

R = Path(__file__).resolve().parent.parent
PCB, OUT = R / 'carte' / 'lidar.kicad_pcb', R / 'fabrication'
OUT.mkdir(exist_ok=True)
rapport = Path(tempfile.mkdtemp()) / 'drc.json'
subprocess.run(['kicad-cli', 'pcb', 'drc', '--severity-error', '--schematic-parity', '--format', 'json',
                '-o', str(rapport), str(PCB)], check=True, capture_output=True)
d = json.loads(rapport.read_text())
defauts = d['violations'] + d['unconnected_items'] + d['schematic_parity']
# Chevauchements de gabarits voulus : borniers accolés, deux écartements d'ESP32
# (une seule rangée soudée), convertisseur au ras de la prise, diode au ras du bornier,
# condensateur logé sous le module TMC2209 enfiché.
VOULUS = [{'J5', 'J6'}, {'J6', 'J7'}, {'J7', 'J3'}, {'J3', 'J4'}, {'J4', 'J2'}, {'J11', 'J12'},
          {'U3', 'J1'}, {'C2', 'U1'}, {'D1', 'J2'}, {'D1', 'U3'}]
def paire(x):
    return {i['description'].split()[-1] for i in x['items']}
print('gabarits :', [sorted(paire(x)) for x in defauts if x['type'] == 'courtyards_overlap'])
defauts = [x for x in defauts if not (x['type'] == 'courtyards_overlap' and paire(x) in VOULUS)]
if defauts:
    sys.exit('refus : %d erreurs sur la carte (%s)' % (len(defauts), {x['type'] for x in defauts}))

g = Path(tempfile.mkdtemp())
run = lambda *a: subprocess.run(['kicad-cli', 'pcb', 'export', *a], check=True, capture_output=True)
run('gerbers', '-l', 'F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts', '--subtract-soldermask',
    '-o', str(g) + '/', str(PCB))
run('drill', '--format', 'excellon', '--excellon-separate-th', '-o', str(g) + '/', str(PCB))
with zipfile.ZipFile(OUT / 'gerbers-lidar-v2.0.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(g.iterdir()):
        z.write(f, f.name)
shutil.rmtree(g)
groupes = {}
for p in PARTS:
    if p['achat']:
        groupes.setdefault((p['value'] if p['ref'][0] != 'J' or p['ref'] in ('J1', 'J9') else '', p['achat']), []).append(p['ref'])
with open(OUT / 'composants.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Repères', 'Quantité', 'Valeur', 'Pièce'])
    for (v, a), refs in groupes.items():
        w.writerow([' '.join(refs), 2 if 'J11' in refs else len(refs), v, a + (' (J11 ou J12, pas les deux)' if 'J11' in refs else '')])
print('commande :', sorted(x.name for x in OUT.iterdir()))
