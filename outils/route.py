"""Routage automatique (FreeRouting) puis remplissage des plans de masse."""
import os, signal, subprocess, sys, tempfile
from pathlib import Path
import pcbnew

OUTILS = Path(__file__).resolve().parent
PCB = str(OUTILS.parent / 'carte' / 'lidar.kicad_pcb')
JAR = str(OUTILS.parent.parent / 'outils' / 'freerouting' / 'freerouting-1.9.0.jar')
d = Path(tempfile.mkdtemp(prefix='route.', dir=os.environ.get('TMPDIR')))
print('dossier :', d, flush=True)
b = pcbnew.LoadBoard(PCB)
if not pcbnew.ExportSpecctraDSN(b, str(d / 'lidar.dsn')):
    sys.exit('export DSN impossible')
if len(sys.argv) > 2:          # reprendre un routage déjà fait
    d = Path(sys.argv[2])
else:
    # Optimisation coupée (-mt 0) : elle boucle parfois sans fin. Essais bornés à 5 min.
    for essai, passes in enumerate([sys.argv[1] if len(sys.argv) > 1 else '60', '40', '25', '15']):
        with open(d / 'log.txt', 'w') as log:
            p = subprocess.Popen(['xvfb-run', '-a', 'java', '-jar', JAR, '-da', '-de', str(d / 'lidar.dsn'),
                                  '-do', str(d / 'lidar.ses'), '-mt', '0', '-mp', passes],
                                 cwd=d, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                p.wait(timeout=300)
            except subprocess.TimeoutExpired:
                print('essai %d (%s passes) bloqué, arrêté' % (essai + 1, passes), flush=True)
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()
        if (d / 'lidar.ses').exists():
            break
if not (d / 'lidar.ses').exists():
    print((d / 'log.txt').read_text()[-2000:])
    sys.exit('pas de résultat de routage')
if not pcbnew.ImportSpecctraSES(b, str(d / 'lidar.ses')):
    sys.exit('import SES impossible')
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(b.FindNet('GND'))
    z.SetZoneName('masse')
    z.Outline().NewOutline()
    for x, y in [(-42, -31), (42, -31), (42, 31), (-42, 31)]:
        z.Outline().Append(pcbnew.VECTOR2I(pcbnew.FromMM(100 + x), pcbnew.FromMM(100 - y)))
    z.SetLocalClearance(pcbnew.FromMM(0.3))
    z.SetMinThickness(pcbnew.FromMM(0.25))
    z.SetThermalReliefGap(pcbnew.FromMM(0.4))
    z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.8))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    b.Add(z)
b.BuildConnectivity()
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(PCB, b)
print('pistes et vias :', len(b.GetTracks()))
