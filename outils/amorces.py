"""Pistes posées à la main avant le routage : sorties A1 et B1 du TMC2209
et résistances de mesure, croisement D+/D- des prises USB-C. (liaison, largeur, points) ; via au bout."""
import json
import math
from pathlib import Path

import pcbnew

AMORCES = [
    ('MOT_A1', 0.25, [(-2.5, -29.45), (-2.5, -30.6)]), ('MOT_A1', 0.4, [(-2.5, -30.6), (-2.65, -31.6)]),
    ('BRA', 0.25, [(-3.0, -29.45), (-3.0, -30.2)]), ('BRA', 0.25, [(-3.0, -30.2), (-3.75, -30.95)]),
    ('BRA', 0.4, [(-3.75, -30.95), (-4.2, -32.4)]), ('BRA', 0.4, [(-4.2, -32.4), (-4.6, -33.0375)]),
    ('BRB', 0.25, [(-1.0, -29.45), (-1.0, -30.2)]), ('BRB', 0.25, [(-1.0, -30.2), (-0.25, -30.95)]),
    ('BRB', 0.4, [(-0.25, -30.95), (0.3, -32.4)]), ('BRB', 0.4, [(0.3, -32.4), (0.8, -33.0375)]),
    ('MOT_B1', 0.25, [(-1.5, -29.45), (-1.5, -30.6)]), ('MOT_B1', 0.4, [(-1.5, -30.6), (-1.35, -31.6)]),
]
AMORCES += [('DIR', 0.2, [(-4.45, -27.5), (-5.7, -27.6)]), ('STEP', 0.2, [(-4.45, -26.0), (-5.7, -25.9)])]
# pompe de charge du TMC2209, au plus court
for net, pts in [('CPO', [(0.45, -27.0), (1.4, -27.0), (1.9, -27.5), (2.3, -27.525)]),
                 ('CPI', [(0.45, -26.5), (1.6, -26.5), (2.1, -26.0), (2.3, -25.975)]),
                 ('VCP', [(0.45, -26.0), (1.2, -26.0), (1.2, -25.0), (1.8, -24.4), (1.925, -24.4)])]:
    AMORCES += [(net, 0.25, [a, b]) for a, b in zip(pts, pts[1:])]
# B7-A7 (D-) contournent A6 côté connecteur, A6-B6 (D+) contournent A7 côté carte
for y0, dp, dm in [(-6, 'PD_DP', 'PD_DM'), (17, 'PR_DP', 'PR_DM')]:
    for net, x, h, b in [(dm, -41.35, y0 + .75, y0 - .25), (dp, -39.1, y0 + .25, y0 - .75)]:
        AMORCES += [(net, 0.2, [(-40.255, h), (x, h)]), (net, 0.2, [(x, h), (x, b)]),
                    (net, 0.2, [(x, b), (-40.255, b)])]
VIAS = [('MOT_A1', -2.65, -31.6), ('MOT_B1', -1.35, -31.6), ('DIR', -5.7, -27.6), ('STEP', -5.7, -25.9)]


def poser(board):
    pt = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(100 + x), pcbnew.FromMM(100 - y))
    la = {(t.GetNetname(), t.Type(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)
          for t in board.GetTracks()}
    for net, l, pts in AMORCES:
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pt(*pts[0])); t.SetEnd(pt(*pts[1]))
        t.SetWidth(pcbnew.FromMM(l)); t.SetLayer(pcbnew.F_Cu); t.SetNet(board.FindNet(net))
        c = (net, t.Type(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)
        if c not in la:
            t.SetLocked(True); board.Add(t)
    for net, x, y in VIAS:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pt(x, y)); fin = net in ('DIR', 'STEP')
        v.SetWidth(pcbnew.FromMM(0.6 if fin else 0.8)); v.SetDrill(pcbnew.FromMM(0.3 if fin else 0.4))
        v.SetNet(board.FindNet(net))
        p = v.GetPosition()
        if not any(a[0] == net and a[1] == v.Type() and (a[2], a[3]) == (p.x, p.y) for a in la):
            v.SetLocked(True); board.Add(v)


# ------------------------------------------------------------------ plans et vias
SURFACES = [
    ('VIN', [(-19.8, -26.3), (-14.5, -26.3), (-14.5, -29.1), (-5.2, -29.1), (-3.7, -29.2),
             (-3.4, -30.6), (-5.5, -34), (-19.8, -34)]),
    ('VIN', [(-0.6, -29.2), (10.5, -29.2), (10.5, -33), (2.6, -33), (2.6, -31), (-0.2, -31)]),
    ('+5V', [(-24.5, -2.3), (-24.5, -0.9), (-20.6, 0.9), (-20.6, 5.8), (-17.9, 5.8), (-17.9, -2.3)]),
]
# pastilles à fort courant : plusieurs vias
PLUSIEURS = {'C3': 3, 'C4': 2, 'C6': 3, 'C7': 3, 'C8': 2, 'C9': 3, 'C11': 2, 'C20': 2, 'C21': 2,
             'C22': 4, 'C29': 3, 'C30': 3, 'C23': 2, 'D1': 3, 'R16': 4, 'R17': 4, 'U2': 2, 'U3': 2, 'U1': 4}
FICHIER = Path(__file__).resolve().parent / 'vias.json'
VIA, PERCAGE, ISO = 0.6, 0.3, 0.16


def zone(board, couche, net, pts, nom, priorite=0, plein=False):
    z = pcbnew.ZONE(board)
    z.SetLayer(couche)
    z.SetNet(board.FindNet(net))
    z.SetZoneName(nom)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(pcbnew.VECTOR2I(pcbnew.FromMM(100 + x), pcbnew.FromMM(100 - y)))
    z.SetLocalClearance(pcbnew.FromMM(0.2))
    z.SetMinThickness(pcbnew.FromMM(0.2))
    z.SetThermalReliefGap(pcbnew.FromMM(0.25))
    z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.4))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if plein else pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetAssignedPriority(priorite)
    board.Add(z)


def dist(px, py, ax, ay, bx, by):
    l2 = (bx - ax) ** 2 + (by - ay) ** 2
    t = max(0, min(1, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / l2)) if l2 else 0
    return math.hypot(px - ax - t * (bx - ax), py - ay - t * (by - ay))


class Place:
    """Obstacles de cuivre de la carte, en mm, pour tester via et bout de piste."""

    def __init__(self, board):
        mm = pcbnew.ToMM
        self.pads, self.pistes, self.trous = [], [], []
        for f in board.GetFootprints():
            for p in f.Pads():
                b = p.GetBoundingBox()
                self.pads.append((mm(b.GetLeft()) - 100, 100 - mm(b.GetBottom()), mm(b.GetRight()) - 100,
                                  100 - mm(b.GetTop()), p.GetNetname(), p.GetDrillSize().x > 0,
                                  p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH))
        for t in board.GetTracks():
            a, b = t.GetStart(), t.GetEnd()
            v = t.Type() == pcbnew.PCB_VIA_T
            w = VIA if v and mm(t.GetDrill()) <= PERCAGE else 0.8 if v else mm(t.GetWidth())
            self.pistes.append((mm(a.x) - 100, 100 - mm(a.y), mm(b.x) - 100, 100 - mm(b.y), w,
                                t.GetNetname(), None if v else t.GetLayer()))
            if v:
                self.trous.append((mm(a.x) - 100, 100 - mm(a.y)))

    def via_ok(self, x, y, net):
        if math.hypot(x, y) < 16.9 or max(abs(x), abs(y)) > 47.2 or abs(x) + abs(y) > 72.8:
            return False
        if abs(x) < 25 and y > 41.6:                       # antenne
            return False
        r = VIA / 2
        for x0, y0, x1, y1, n, perce, npth in self.pads:
            d = math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1))
            if d < r + (0.05 if n == net and not perce else 0.25):   # jamais dans une pastille à souder
                return False
        for ax, ay, bx, by, w, n, _ in self.pistes:
            if n != net and dist(x, y, ax, ay, bx, by) < r + w / 2 + ISO:
                return False
        if any(math.hypot(x - a, y - b) < 0.65 for a, b in self.trous):
            return False
        return all(math.hypot(x - sx * 33.5, y - sy * 33.5) > 4 for sx in (-1, 1) for sy in (-1, 1))

    def piste_ok(self, a, b, w, net, couche=pcbnew.F_Cu):
        n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.05))
        pts = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]
        for x0, y0, x1, y1, m, _, _ in self.pads:
            if m != net and any(math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)) < w / 2 + ISO
                                for x, y in pts):
                return False
        return not any(m != net and c in (None, couche)
                       and any(dist(x, y, ax, ay, bx, by) < w / 2 + v / 2 + ISO for x, y in pts)
                       for ax, ay, bx, by, v, m, c in self.pistes)


def ajoute(board, net, a=None, b=None, w=0.3, via=None):
    pt = lambda p: pcbnew.VECTOR2I(pcbnew.FromMM(100 + p[0]), pcbnew.FromMM(100 - p[1]))
    if via:
        t = pcbnew.PCB_VIA(board)
        t.SetPosition(pt(via)); t.SetWidth(pcbnew.FromMM(VIA)); t.SetDrill(pcbnew.FromMM(PERCAGE))
    else:
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pt(a)); t.SetEnd(pt(b)); t.SetWidth(pcbnew.FromMM(w)); t.SetLayer(pcbnew.F_Cu)
    t.SetNet(board.FindNet(net))
    t.SetLocked(True)
    board.Add(t)


def vias_plans(board):
    """Un via (ou plusieurs) au ras de chaque pastille CMS de masse et de 3,3 V."""
    pl, poses, rates = Place(board), [], []
    mm = pcbnew.ToMM

    def pose(net, **k):
        ajoute(board, net, **k)
        poses.append({'net': net, **k})
        if 'via' in k:
            x, y = k['via']
            pl.trous.append((x, y)); pl.pistes.append((x, y, x, y, VIA, net, None))
        else:
            pl.pistes.append((*k['a'], *k['b'], k['w'], net, pcbnew.F_Cu))

    liste = []
    for f in board.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() in ('GND', '+3V3') and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                liste.append((f.GetReference(), p))
    # broches de masse du TMC2209 : droit vers la pastille centrale, qui a ses vias
    c = board.FindFootprintByReference('U7').GetPosition()
    cx, cy = mm(c.x) - 100, 100 - mm(c.y)
    for ref, p in list(liste):
        if ref == 'U7':
            liste.remove((ref, p))
            if p.GetNetname() == 'GND' and p.GetNumber() != '29':
                x, y = mm(p.GetPosition().x) - 100, 100 - mm(p.GetPosition().y)
                fin = (cx + (1.6 if x > cx else -1.6), y) if abs(x - cx) > 2.2 else \
                      (x, cy + (1.6 if y > cy else -1.6))
                pose('GND', a=(x, y), b=fin, w=0.25)
            elif p.GetNetname() == '+3V3':
                liste.append((ref, p))
    # capteur d'inclinaison : broches trop serrées pour la recherche automatique
    liste = [t for t in liste if t[0] != 'U6']
    pose('GND', a=(20.84, 14.75), b=(20.84, 13.75), w=0.25)
    pose('GND', a=(22.0, 13.09), b=(22.5, 13.09), w=0.25)
    for net, a, v in [('GND', (20.84, 14.25), (19.7, 14.25)), ('GND', (22.25, 13.09), (22.3, 12.0)),
                      ('+3V3', (21.5, 13.09), (21.4, 12.0)), ('+3V3', (23.16, 13.25), (24.2, 13.1)),
                      ('+3V3', (22.5, 14.91), (22.7, 16.1))]:
        pose(net, a=a, b=v, w=0.25)
        pose(net, via=v)
    tous = pl.pads
    liste.sort(key=lambda t: (min(mm(t[1].GetBoundingBox().GetWidth()), mm(t[1].GetBoundingBox().GetHeight())), t[0]))
    for ref, p in liste:
        net, b = p.GetNetname(), p.GetBoundingBox()
        x, y = mm(p.GetPosition().x) - 100, 100 - mm(p.GetPosition().y)
        lw, lh = mm(b.GetWidth()), mm(b.GetHeight())
        if ref == 'U5' and p.GetNumber() == '41':
            continue                                       # vias dans l'empreinte
        if ref == 'U1' and p.GetNumber() == '11':          # pastille thermique : vias dedans
            for sx in (-.5, .5):
                for sy in (-.8, .8):
                    pose(net, via=(x + sx, y + sy))
            continue
        w, voulu = min(0.5, round(min(lw, lh), 2)), PLUSIEURS.get(ref, 1)
        essais = sorted((math.hypot(max(abs(i * .1) - lw / 2, 0), max(abs(j * .1) - lh / 2, 0))
                         + 0.02 * math.hypot(i * .1, j * .1), i * .1, j * .1)
                        for i in range(-40, 41) for j in range(-40, 41))
        pl.pads = [q for q in tous if q[0] < x + 9 and q[2] > x - 9 and q[1] < y + 9 and q[3] > y - 9]
        n = 0
        for _, i, j in essais:
            v = (round(x + i, 3), round(y + j, 3))
            # départ : point de la pastille le plus proche du via
            a = (round(x + max(-lw / 2 + w / 2, min(lw / 2 - w / 2, i)), 3),
                 round(y + max(-lh / 2 + w / 2, min(lh / 2 - w / 2, j)), 3))
            if pl.via_ok(*v, net) and pl.piste_ok(a, v, w, net):
                pose(net, a=a, b=v, w=w)
                pose(net, via=v)
                n += 1
                if n == voulu:
                    break
        if n < voulu:
            rates.append((ref, p.GetNumber(), net, n, voulu))
    pl.pads = tous
    FICHIER.write_text(json.dumps(poses))
    print('vias de plans :', sum('via' in q for q in poses), '| incomplets :', rates)


def reposer_vias(board):
    """Masse et 3,3 V passent par les plans : on ne garde que nos propres vias."""
    for t in [t for t in board.GetTracks() if t.GetNetname() in ('GND', '+3V3')]:
        board.Delete(t)
    for q in json.loads(FICHIER.read_text()):
        q = dict(q)
        ajoute(board, q.pop('net'), **q)


def couture(board, pas=4.0):
    """Quadrille la carte de vias de masse partout où la place existe."""
    pl, n = Place(board), 0
    k = int(48 / pas)
    for i in range(-k, k + 1):
        for j in range(-k, k + 1):
            for dx, dy in [(0, 0), (.8, 0), (-.8, 0), (0, .8), (0, -.8)]:
                x, y = i * pas + dx, j * pas + dy
                if pl.via_ok(x, y, 'GND') and not any(math.hypot(x - a, y - b) < 2 for a, b in pl.trous):
                    ajoute(board, 'GND', via=(x, y))
                    pl.trous.append((x, y))
                    n += 1
                    break
    print('vias de couture :', n)
