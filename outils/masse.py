"""Contrôle de la masse et du découplage, que le DRC ne regarde pas.

Échoue si une pastille de masse/3,3 V est loin d'un via, si un condensateur est
loin de sa broche, ou si un plan intérieur est morcelé.
"""
import math, sys
from pathlib import Path
import pcbnew

b = pcbnew.LoadBoard(str(Path(__file__).resolve().parent.parent / 'carte' / 'lidar.kicad_pcb'))
T, defauts = pcbnew.ToMM, []


def ecart(p, x, y):
    """Distance bord de pastille -> point."""
    bb = p.GetBoundingBox()
    return T(math.hypot(max(bb.GetLeft() - x, 0, x - bb.GetRight()), max(bb.GetTop() - y, 0, y - bb.GetBottom())))


vias = [(t.GetNetname(), t.GetPosition().x, t.GetPosition().y) for t in b.GetTracks()
        if t.Type() == pcbnew.PCB_VIA_T]
perces = [(p.GetNetname(), p.GetPosition().x, p.GetPosition().y) for f in b.GetFootprints() for p in f.Pads()
          if p.GetDrillSize().x > 0]
print('vias', len(vias), '| masse', sum(v[0] == 'GND' for v in vias), '| 3,3 V', sum(v[0] == '+3V3' for v in vias))
pire = []
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname() in ('GND', '+3V3') and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
            m = min(ecart(p, x, y) for n, x, y in vias + perces if n == p.GetNetname())
            pire.append((round(m, 1), f.GetReference(), p.GetNumber(), p.GetNetname()))
            if m > 2.5:
                defauts.append('via loin : %s' % (pire[-1],))
pire.sort(reverse=True)
print('via de plan le plus éloigné :', pire[:4])

# condensateur, puce, liaison, distance maxi (mm, centre à centre)
for c, u, n, maxi in [('C4', 'U2', 'VIN', 2.5), ('C3', 'U2', 'VIN', 4), ('C5', 'U2', 'BST', 3), ('C8', 'U3', 'SYS5', 3),
                      ('C9', 'U3', '+3V3', 3), ('C12', 'U5', '+3V3', 2.5), ('C11', 'U5', '+3V3', 3.5),
                      ('C14', 'U6', '+3V3', 3.5), ('C15', 'U6', '+3V3', 3), ('C16', 'U7', 'CPI', 3), ('C17', 'U7', 'VCP', 3),
                      ('C18', 'U7', '5VOUT', 3), ('C19', 'U7', '+3V3', 3), ('C20', 'U7', 'VIN', 3), ('C21', 'U7', 'VIN', 3),
                      ('C22', 'U7', 'VIN', 10), ('C29', 'U7', 'VIN', 8), ('C30', 'U7', 'VIN', 8), ('C1', 'U1', 'VBUS_PD', 3), ('C26', 'U7', 'TMC_VREF', 3.5)]:
    P = lambda r: [p.GetPosition() for p in b.FindFootprintByReference(r).Pads() if p.GetNetname() == n]
    m = min(T(math.hypot(p.x - q.x, p.y - q.y)) for p in P(c) for q in P(u))
    print('  %-3s -> %s %-8s %.1f mm (maxi %s)' % (c, u, n, m, maxi))
    if m > maxi:
        defauts.append('%s à %.1f mm de %s' % (c, m, u))

for z in b.Zones():
    if not z.GetIsRuleArea() and z.GetLayer() in (pcbnew.In1_Cu, pcbnew.In2_Cu):
        s = z.GetFilledPolysList(z.GetLayer())
        a = sorted((s.Outline(i).Area() / 1e12 for i in range(s.OutlineCount())), reverse=True)
        print('plan intérieur', z.GetNetname(), 'morceaux', len(a), [round(v) for v in a[:3]], 'mm2')
        if len(a) != 1:
            defauts.append('plan %s morcelé' % z.GetNetname())
long_ = {}
for t in b.GetTracks():
    if t.Type() != pcbnew.PCB_VIA_T:
        long_[b.GetLayerName(t.GetLayer())] = long_.get(b.GetLayerName(t.GetLayer()), 0) + T(t.GetLength())
print('pistes par couche (mm) :', {k: round(v) for k, v in long_.items()})
print('MASSE :', 'conforme' if not defauts else defauts)
sys.exit(bool(defauts))
