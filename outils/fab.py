"""Fichiers de commande JLCPCB : gerbers + perçage (zip), nomenclature, placement."""
import csv, json, math, shutil, subprocess, sys, tempfile, zipfile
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
if subprocess.run([sys.executable, str(R / 'outils' / 'masse.py')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
    sys.exit('refus : contrôle de la masse en échec (masse.py)')
if defauts:
    sys.exit('refus : %d erreurs sur la carte (%s)' % (len(defauts), {x['type'] for x in defauts}))

g = Path(tempfile.mkdtemp())
run = lambda *a: subprocess.run(['kicad-cli', 'pcb', 'export', *a], check=True, capture_output=True)
run('gerbers', '-l', 'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts',
    '--subtract-soldermask', '-o', str(g) + '/', str(PCB))
run('drill', '--format', 'excellon', '--excellon-separate-th', '-o', str(g) + '/', str(PCB))
with zipfile.ZipFile(OUT / 'gerbers-lidar-v1.2.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(g.iterdir()):
        z.write(f, f.name)
shutil.rmtree(g)

groupes = {}
for p in PARTS:
    if p['lcsc']:
        groupes.setdefault(p['lcsc'], []).append(p)
with open(OUT / 'BOM-JLCPCB.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
    for code, ps in groupes.items():
        w.writerow([ps[0]['value'], ','.join(p['ref'] for p in ps), ps[0]['fp'].split(':')[1], code])

# Position et angle de la pièce telle que JLCPCB la dessine (empreintes.py)
rot = json.loads((R / 'outils' / 'rotations.json').read_text())
with open(OUT / 'CPL-JLCPCB.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
    for p in PARTS:
        if not p['lcsc']:
            continue
        c = rot.get(p['lcsc'], {'rot': 0, 'dx': 0, 'dy': 0})
        a = math.radians(p['rot'])
        dx, dy = c['dx'], -c['dy']                      # y vers le haut
        x = 100 + p['x'] + dx * math.cos(a) - dy * math.sin(a)
        y = -100 + p['y'] + dx * math.sin(a) + dy * math.cos(a)
        w.writerow([p['ref'], '%.3fmm' % x, '%.3fmm' % y, 'Top', (p['rot'] + c['rot']) % 360])
print('fabrication :', ', '.join(sorted(x.name for x in OUT.iterdir())))
