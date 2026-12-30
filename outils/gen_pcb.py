"""Construit la carte KiCad (placement, contour, plans de masse) depuis le schéma."""
import json
import math
import re
import subprocess
from pathlib import Path

import amorces
import pcbnew

from design import PARTS

RACINE = Path(__file__).resolve().parent.parent
CARTE = RACINE / 'carte'
FPS = '/usr/share/kicad/footprints/'
MM = pcbnew.FromMM


def pt(x, y):
    """Repère carte (centre, y vers le haut) -> repère KiCad."""
    return pcbnew.VECTOR2I(MM(100 + x), MM(100 - y))


def parse(s):
    st = [[]]
    for t in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', s):
        if t == '(':
            st.append([])
        elif t == ')':
            x = st.pop()
            st[-1].append(x)
        else:
            st[-1].append(t.strip('"'))
    return st[0][0]


def sous(n, k):
    return [x for x in n if isinstance(x, list) and x[0] == k]


# ---- liste des liaisons issue du schéma
subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '-o', str(CARTE / 'lidar.net'),
                str(CARTE / 'lidar.kicad_sch')], check=True, capture_output=True)
net = parse((CARTE / 'lidar.net').read_text())
pads_net, comps = {}, {}
for n in sous(sous(net, 'nets')[0], 'net'):
    name = sous(n, 'name')[0][1]
    for node in sous(n, 'node'):
        pads_net[(sous(node, 'ref')[0][1], sous(node, 'pin')[0][1])] = name
for c in sous(sous(net, 'components')[0], 'comp'):
    comps[sous(c, 'ref')[0][1]] = sous(c, 'tstamps')[0][1]

# le schéma doit dire exactement la même chose que design.py
ecarts = [(p['ref'], k, v, pads_net.get((p['ref'], k)))
          for p in PARTS for k, v in p['nets'].items() if pads_net.get((p['ref'], k)) != v]
if ecarts:
    raise SystemExit('écarts schéma / description : %s' % ecarts[:10])

board = pcbnew.BOARD()
board.SetCopperLayerCount(4)
board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
board.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)
nets = {}
for name in sorted(set(pads_net.values())):
    nets[name] = pcbnew.NETINFO_ITEM(board, name)
    board.Add(nets[name])

# ---- composants
for p in PARTS:
    lib, name = p['fp'].split(':', 1)
    fp = pcbnew.FootprintLoad(FPS + lib + '.pretty', name)
    if fp is None:
        raise SystemExit('empreinte introuvable : ' + p['fp'])
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(p['ref'])
    fp.SetValue(p['value'])
    board.Add(fp)
    fp.SetPosition(pt(p['x'], p['y']))
    fp.SetOrientationDegrees(p['rot'])
    fp.SetPath(pcbnew.KIID_PATH('/' + comps[p['ref']]))
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    if not p['lcsc']:
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM)
    for pad in fp.Pads():
        key = (p['ref'], pad.GetNumber())
        if key in pads_net:
            pad.SetNet(nets[pads_net[key]])


# ---- contour
def seg(a, b, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pt(*a))
    s.SetEnd(pt(*b))
    s.SetLayer(layer)
    s.SetWidth(MM(w))
    board.Add(s)


OCT = [(26, 48), (48, 26), (48, -26), (26, -48), (-26, -48), (-48, -26), (-48, 26), (-26, 48)]
for i, a in enumerate(OCT):
    seg(a, OCT[(i + 1) % len(OCT)])
trou = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_CIRCLE)
trou.SetCenter(pt(0, 0))
trou.SetEnd(pt(16, 0))
trou.SetLayer(pcbnew.Edge_Cuts)
trou.SetWidth(MM(0.1))
board.Add(trou)


# ---- sérigraphie
def texte(s, x, y, taille=1.0, angle=0, ep=0.15):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(pt(x, y))
    t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(MM(taille), MM(taille)))
    t.SetTextThickness(MM(ep))
    t.SetTextAngle(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
    board.Add(t)


def broches(ref, labels, dx, dy, taille=0.9):
    fp = board.FindFootprintByReference(ref)
    for pad in fp.Pads():
        i = int(pad.GetNumber()) - 1
        x = pcbnew.ToMM(pad.GetPosition().x) - 100
        y = 100 - pcbnew.ToMM(pad.GetPosition().y)
        texte(labels[i], x + dx, y + dy, taille)


MOTEUR = ['A+', 'A-', 'B+', 'B-']
broches('J3', MOTEUR, 0, 4.7)
broches('J4', MOTEUR, 0, 3.9)
broches('J5', ['TX', 'PWM', 'GND', '5V'], -5.0, 0)
broches('J7', ['S', 'G', '3V'], -5.0, 0)
texte('MOTEUR', -15, -36.4, 1.2)
texte('LIDAR', 43, 10.6, 1.0)
texte('ZH 1=TX', 30, -5.6, 0.9)
texte('FIN COURSE', 40, -25.6, 0.9)
texte('ALIM 15V', -41, -13.6, 1.0)
texte('PROG', -41.5, 26, 1.0)
texte('12V=fermer', -30.5, -14.4, 0.8)
texte('RESET', 18, 37.8, 0.9)
texte('BOOT', 18, 22.4, 0.9)
texte('PD OK', -40, 8.2, 0.8)
texte('ETAT', 18.2, 6, 0.8)
texte('3V3', 18.8, 3, 0.8)
texte('GND 3V3 TX RX 38 39', 34.6, 20.6, 0.8, 90)
texte('Scanner 3D LiDAR', 0, 19.2, 1.3)
texte('carte v1.1', -19.5, -13.5, 0.9)

# ---- marge de routage : ni piste ni via à moins de 0,4 mm des bords
def interdit(points, nom):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetZoneName(nom)
    z.SetLayerSet(pcbnew.LSET.AllCuMask(4))
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    z.SetDoNotAllowCopperPour(False)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in points:
        ol.Append(pt(x, y))
    board.Add(z)


interdit([(16.4 * math.cos(k * math.pi / 24), 16.4 * math.sin(k * math.pi / 24))
          for k in range(48)], 'marge trou')
for i, (ax, ay) in enumerate(OCT):
    bx, by = OCT[(i + 1) % 8]
    n = math.hypot((ax + bx) / 2, (ay + by) / 2)
    nx, ny = (ax + bx) / 2 / n, (ay + by) / 2 / n
    interdit([(ax, ay), (bx, by), (bx - .4 * nx, by - .4 * ny), (ax - .4 * nx, ay - .4 * ny)],
             'marge bord %d' % i)

# petites pastilles de masse raccordées en plein (refusion en four)
for ref in ('U1', 'U2', 'U6', 'U7', 'J1', 'J2'):
    for pad in board.FindFootprintByReference(ref).Pads():
        if pad.GetNetname() == 'GND' and pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
            pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)

# ---- antenne de l'ESP32 : aucune couche de cuivre, plans intérieurs compris
for src in board.FindFootprintByReference('U5').Zones():
    o = src.Outline().Outline(0)
    interdit([(pcbnew.ToMM(o.CPoint(i).x) - 100, 100 - pcbnew.ToMM(o.CPoint(i).y))
              for i in range(o.PointCount())], 'antenne')
    board.Zones()[-1].SetDoNotAllowCopperPour(True)

# ---- plans intérieurs pleins : masse (In1), 3,3 V (In2)
for couche, n in [(pcbnew.In1_Cu, 'GND'), (pcbnew.In2_Cu, '+3V3')]:
    amorces.zone(board, couche, n, [(-49, -49), (49, -49), (49, 49), (-49, 49)], 'plan ' + n)

amorces.poser(board)
amorces.vias_plans(board)
pcbnew.SaveBoard(str(CARTE / 'lidar.kicad_pcb'), board)


# ---- règles de conception et classes de liaisons (compatibles JLCPCB 2 couches)
def classe(nom, piste, via, percage, prio):
    return {'name': nom, 'clearance': 0.15, 'track_width': piste, 'via_diameter': via,
            'via_drill': percage, 'priority': prio, 'pcb_color': 'rgba(0, 0, 0, 0.000)',
            'schematic_color': 'rgba(0, 0, 0, 0.000)', 'line_style': 0, 'wire_width': 6,
            'bus_width': 12, 'diff_pair_gap': 0.2, 'diff_pair_width': 0.2,
            'microvia_diameter': 0.3, 'microvia_drill': 0.1, 'diff_pair_via_gap': 0.25}


PUISSANCE = ['VBUS_PD', 'VIN_RAW', 'VIN', 'SW', '+5V', 'SYS5', 'VBUS_PROG']
MOTEURS = ['MOT_A1', 'MOT_A2', 'MOT_B1', 'MOT_B2', 'BRA', 'BRB']
pro = json.loads((CARTE / 'lidar.kicad_pro').read_text())
pro['net_settings'] = {
    'classes': [classe('Default', 0.2, 0.6, 0.3, 2147483647),
                classe('Puissance', 0.5, 0.8, 0.4, 0),
                classe('Moteur', 0.4, 0.8, 0.4, 1)],
    'meta': {'version': 4},
    'netclass_patterns': [{'netclass': 'Puissance', 'pattern': n} for n in PUISSANCE]
    + [{'netclass': 'Moteur', 'pattern': n} for n in MOTEURS],
}
regles = pro.setdefault('board', {}).setdefault('design_settings', {}).setdefault('rules', {})
regles.update({'min_clearance': 0.127, 'min_track_width': 0.15, 'min_via_diameter': 0.45,
               'min_through_hole_diameter': 0.2, 'min_copper_edge_clearance': 0.3,
               'min_via_annular_width': 0.13, 'min_hole_to_hole': 0.25,
               'min_hole_clearance': 0.2, 'min_resolved_spokes': 1})
(CARTE / 'lidar.kicad_pro').write_text(json.dumps(pro, indent=2))
print('carte écrite : %d composants, %d liaisons' % (len(PARTS), len(nets)))
