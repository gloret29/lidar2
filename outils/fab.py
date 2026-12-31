"""Fichiers de commande JLCPCB : gerbers + perçage (zip), nomenclature et placement des petites pièces, liste des pièces à souder."""
import csv, json, math, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
from design import PARTS, SUPPORTS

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
          {'U3', 'J1'}, {'C2', 'U1'}, {'C6', 'U1'}, {'D1', 'J2'}, {'D1', 'U3'}]
def paire(x):
    return {i['description'].split()[-1] for i in x['items']}
print('gabarits :', [sorted(paire(x)) for x in defauts if x['type'] == 'courtyards_overlap'])
defauts = [x for x in defauts if not (x['type'] == 'courtyards_overlap' and paire(x) in VOULUS)]
if defauts:
    sys.exit('refus : %d erreurs sur la carte (%s)' % (len(defauts), {x['type'] for x in defauts}))

g = Path(tempfile.mkdtemp())
run = lambda *a: subprocess.run(['kicad-cli', 'pcb', 'export', *a], check=True, capture_output=True)
run('gerbers', '-l', 'F.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts', '--subtract-soldermask',
    '-o', str(g) + '/', str(PCB))
run('drill', '--format', 'excellon', '--excellon-separate-th', '-o', str(g) + '/', str(PCB))
with zipfile.ZipFile(OUT / 'gerbers-lidar-v2.2.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(g.iterdir()):
        z.write(f, f.name)
shutil.rmtree(g)
groupes = {}
for p in PARTS:
    if p['achat']:
        groupes.setdefault((p['value'], p['achat']), []).append(p['ref'])
with open(OUT / 'composants.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Repères', 'Quantité', 'Valeur', 'Pièce'])
    for (v, a), refs in groupes.items():
        w.writerow([' '.join(refs), 0 if 'J12' in refs else len(refs), v, a])
groupes = {}
for p in PARTS:
    if p['lcsc']:
        groupes.setdefault(p['lcsc'], []).append(p)
with open(OUT / 'BOM-JLCPCB.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
    w.writerow(['Barrette 1x8', ','.join(s[0] for s in SUPPORTS), 'PinSocket_1x08_P2.54mm_Vertical', SUPPORTS[0][1]])
    for code, ps in groupes.items():
        w.writerow([{'C474952': 'Bornier 2P 5.08', 'C41376161': 'Barrette 1x22'}.get(code, ps[0]['value']), ','.join(p['ref'] for p in ps), ps[0]['fp'].split(':')[1], code])
# Position et angle de la pièce telle que JLCPCB la dessine (empreintes.py)
rot = json.loads((R / 'outils' / 'rotations.json').read_text())
with open(OUT / 'CPL-JLCPCB.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
    for p in PARTS:
        if not p['lcsc']:
            continue
        c = dict(rot[p['lcsc']])
        if p['ref'] == 'J1':
            c['dx'] = -3.1          # pastilles écartées de 6,2 mm dans gen_pcb.py
        a = math.radians(p['rot'])
        dx, dy = c['dx'], -c['dy']                      # y vers le haut
        x = 100 + p['x'] + dx * math.cos(a) - dy * math.sin(a)
        y = -100 + p['y'] + dx * math.sin(a) + dy * math.cos(a)
        w.writerow([p['ref'], '%.3fmm' % x, '%.3fmm' % y, 'Top', (p['rot'] + c['rot']) % 360])
    for ref, _, x, y in SUPPORTS:
        w.writerow([ref, '%.3fmm' % (100 + x), '%.3fmm' % (y - 100), 'Top', 0])
print('commande :', sorted(x.name for x in OUT.iterdir()))
