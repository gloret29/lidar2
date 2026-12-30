"""Routage automatique (FreeRouting) puis remplissage des plans de masse."""
import os, signal, subprocess, sys, tempfile
from pathlib import Path
import amorces
import pcbnew

OUTILS = Path(__file__).resolve().parent
PCB = str(OUTILS.parent / 'carte' / 'lidar.kicad_pcb')
JAR = str(OUTILS / 'freerouting' / 'freerouting-1.9.0.jar')
d = Path(tempfile.mkdtemp(prefix='route.', dir=os.environ.get('TMPDIR')))
print('dossier :', d, flush=True)
b = pcbnew.LoadBoard(PCB)
if not pcbnew.ExportSpecctraDSN(b, str(d / 'lidar.dsn')):
    sys.exit('export DSN impossible')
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
amorces.poser(b)
# Plans de masse ajoutés après coup : la masse est déjà reliée par des pistes.
MM = pcbnew.FromMM
gnd = b.FindNet('GND')
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(gnd)
    z.SetZoneName('masse')
    ol = z.Outline()
    ol.NewOutline()
    for x, y in [(51, 51), (149, 51), (149, 149), (51, 149)]:
        ol.Append(pcbnew.VECTOR2I(MM(x), MM(y)))
    z.SetLocalClearance(MM(0.2))
    z.SetMinThickness(MM(0.2))
    z.SetThermalReliefGap(MM(0.25))
    z.SetThermalReliefSpokeWidth(MM(0.4))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    b.Add(z)
b.BuildConnectivity()
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(PCB, b)
print('pistes et vias :', len(b.GetTracks()))
