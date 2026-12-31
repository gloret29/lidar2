"""Construit la carte KiCad (placement, contour, plans de masse) depuis le schéma."""
import json
import math
import re
import subprocess
from pathlib import Path

import pcbnew

from design import ENCOCHE, H, L, PARTS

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
board.SetCopperLayerCount(2)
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
    if p['ref'] == 'U3':        # K7805 YLPTEC : boîtier 11,6 x 7,6 mm, déporté à l'opposé du RECOM
        for g in list(fp.GraphicalItems()):
            fp.Delete(g)
        for couche, m, w in ((pcbnew.F_Fab, 0, .1), (pcbnew.F_SilkS, .1, .12), (pcbnew.F_CrtYd, .25, .05)):
            r = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_RECT)
            r.SetStart(pcbnew.VECTOR2I(MM(2.54 - 5.8 - m), MM(-5.6 - m)))
            r.SetEnd(pcbnew.VECTOR2I(MM(2.54 + 5.8 + m), MM(2.0 + m)))
            r.SetLayer(couche)
            r.SetWidth(MM(w))
            fp.Add(r)
    board.Add(fp)
    fp.SetPosition(pt(p['x'], p['y']))
    fp.SetOrientationDegrees(p['rot'])
    fp.SetPath(pcbnew.KIID_PATH('/' + comps[p['ref']]))
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    if not (p['achat'] or p['lcsc']):
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM)
    for pad in fp.Pads():
        n = pad.GetNumber()
        if p['ref'] == 'U1':                        # barrettes femelles : 0,8 mm est trop juste
            pad.SetDrillSize(pcbnew.VECTOR2I(MM(1.0), MM(1.0)))
        elif p['ref'] in ('J2', 'J3', 'J4', 'J5', 'J6', 'J7'):      # KF128 : 1,6 mm demandé
            pad.SetDrillSize(pcbnew.VECTOR2I(MM(1.6), MM(1.6)))
        elif p['ref'] == 'J1':                      # cotes du DC005-T20
            pad.SetShape(pcbnew.PAD_SHAPE_OVAL)
            couche = n == '3'
            pad.SetSize(pcbnew.VECTOR2I(MM(4.6), MM(2.2)) if couche else pcbnew.VECTOR2I(MM(2.2), MM(4.6)))
            pad.SetDrillSize(pcbnew.VECTOR2I(MM(3.7), MM(1.0)) if couche else pcbnew.VECTOR2I(MM(1.0), MM(3.7)))
            pad.SetFPRelativePosition(pcbnew.VECTOR2I(MM({'1': 0, '2': -6.2, '3': -3.25}[n]), MM(4.7 if couche else 0)))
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


EX, EY = ENCOCHE
CONTOUR = [(-L / 2, -H / 2), (EX, -H / 2), (EX, EY), (L / 2, EY), (L / 2, H / 2), (-L / 2, H / 2)]
for i, a in enumerate(CONTOUR):
    seg(a, CONTOUR[(i + 1) % len(CONTOUR)])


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


for rang, noms in enumerate([('5V', 'GND'), ('PWM', 'TX'), ('S', 'G'), ('A-', 'A+'), ('B+', 'B-'), ('+12V', 'GND')]):
    for k, n in enumerate(noms):
        texte(n, -31.28 + 10.16 * rang + 5.08 * k, 20.4, 0.9)
texte('LIDAR', -29.5, 18.3, 1.1)
texte('BUTEE', -14.8, 18.3, 0.9)
texte('MPU6050', -29, 10, 1.3)
texte('VCC', -37.9, 6.2, 0.8)
texte('INT', -20.1, 6.2, 0.8)
texte('TMC2209', 10.5, 11.8, 1.2)
texte('EN', -0.9, 7.0, 0.9)
texte('DIR', 16.9, 7.0, 0.9)
texte('VM', -4.2, 17.0, 0.9)
texte('MOTEUR', 10.5, 9.4, 0.9)
texte('ESP32-S3', 20, -10, 1.3, 90)
texte('< USB', -38.6, -7, 1.0, 90)
texte('3V3', 20.2, -3.8, 1.0)
texte('5V', -33.5, -1.5, 0.8)
texte('5V 1A', 28.5, -0.6, 0.8)
texte('+12V', 38.5, 2.4, 0.8)
texte('G', 36.2, -2.54, 0.9)
texte('G', 36.2, -5.08, 0.9)
texte('5V', 36.0, -7.62, 0.9)
texte('+ AU CENTRE', 37.2, 13.2, 0.8)
texte('Scanner 3D LiDAR', -3, -22.6, 1.3)
texte('carte v2.3', -22, -22.6, 1.0)
for p in PARTS:
    if p['lcsc']:                       # repère imprimé à côté de chaque petite pièce
        dx, dy = {'C1': (0, 4.8), 'D1': (0, -2.4), 'D2': (0, -4.2), 'C2': (2.7, 0), 'C6': (3.3, 0),
                  'C7': (0, -1.8), 'C5': (3.6, 0), 'C8': (3.6, 0), 'C3': (0, -1.6), 'C4': (0, -1.6)}.get(p['ref'], (0, -2.3))
        texte(p['ref'], p['x'] + dx, p['y'] + dy, 0.8, ep=0.13)

# ---- marge de routage : ni piste ni via à moins de 0,4 mm des bords
def interdit(points, nom):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetZoneName(nom)
    z.SetLayerSet(pcbnew.LSET.AllCuMask(2))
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


for i, (ax, ay) in enumerate(CONTOUR):
    bx, by = CONTOUR[(i + 1) % len(CONTOUR)]
    n = math.hypot(bx - ax, by - ay)
    nx, ny = (by - ay) / n * .5, -(bx - ax) / n * .5
    interdit([(ax, ay), (bx, by), (bx - nx, by - ny), (ax - nx, ay - ny)], 'marge bord %d' % i)
# aucun cuivre sous l'antenne de l'ESP32
interdit([(20, -27), (31.5, -27), (31.5, -6), (20, -6)], 'antenne')
board.Zones()[-1].SetDoNotAllowCopperPour(True)

pcbnew.SaveBoard(str(CARTE / 'lidar.kicad_pcb'), board)


# ---- règles de conception et classes de liaisons (compatibles JLCPCB 2 couches)
def classe(nom, piste, via, percage, prio):
    return {'name': nom, 'clearance': 0.2, 'track_width': piste, 'via_diameter': via,
            'via_drill': percage, 'priority': prio, 'pcb_color': 'rgba(0, 0, 0, 0.000)',
            'schematic_color': 'rgba(0, 0, 0, 0.000)', 'line_style': 0, 'wire_width': 6,
            'bus_width': 12, 'diff_pair_gap': 0.2, 'diff_pair_width': 0.2,
            'microvia_diameter': 0.3, 'microvia_drill': 0.1, 'diff_pair_via_gap': 0.25}


PUISSANCE = ['VIN_RAW', 'VM', '+5V', 'ESP5V', 'GND']
MOTEURS = ['MOT_A1', 'MOT_A2', 'MOT_B1', 'MOT_B2']
pro = json.loads((CARTE / 'lidar.kicad_pro').read_text())
pro['net_settings'] = {
    'classes': [classe('Default', 0.3, 0.8, 0.4, 2147483647),
                classe('Puissance', 1.0, 1.0, 0.4, 0),
                classe('Moteur', 0.8, 1.0, 0.4, 1)],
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
