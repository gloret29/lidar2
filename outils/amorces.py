"""Pistes posées à la main avant le routage : sorties A1 et B1 du TMC2209
et résistances de mesure, croisement D+/D- des prises USB-C. (liaison, largeur, points) ; via au bout."""
import pcbnew

AMORCES = [
    ('MOT_A1', 0.25, [(-2.5, -29.45), (-2.5, -30.6)]), ('MOT_A1', 0.4, [(-2.5, -30.6), (-2.65, -31.6)]),
    ('BRA', 0.25, [(-3.0, -29.45), (-3.0, -30.2)]), ('BRA', 0.25, [(-3.0, -30.2), (-3.75, -30.95)]),
    ('BRA', 0.4, [(-3.75, -30.95), (-4.2, -32.4)]), ('BRA', 0.4, [(-4.2, -32.4), (-4.6, -33.0375)]),
    ('BRB', 0.25, [(-1.0, -29.45), (-1.0, -30.2)]), ('BRB', 0.25, [(-1.0, -30.2), (-0.25, -30.95)]),
    ('BRB', 0.4, [(-0.25, -30.95), (0.3, -32.4)]), ('BRB', 0.4, [(0.3, -32.4), (0.8, -33.0375)]),
    ('MOT_B1', 0.25, [(-1.5, -29.45), (-1.5, -30.6)]), ('MOT_B1', 0.4, [(-1.5, -30.6), (-1.35, -31.6)]),
]
# B7-A7 (D-) contournent A6 côté connecteur, A6-B6 (D+) contournent A7 côté carte
for y0, dp, dm in [(-6, 'PD_DP', 'PD_DM'), (17, 'PR_DP', 'PR_DM')]:
    for net, x, h, b in [(dm, -41.35, y0 + .75, y0 - .25), (dp, -39.1, y0 + .25, y0 - .75)]:
        AMORCES += [(net, 0.2, [(-40.255, h), (x, h)]), (net, 0.2, [(x, h), (x, b)]),
                    (net, 0.2, [(x, b), (-40.255, b)])]
VIAS = [('MOT_A1', -2.65, -31.6), ('MOT_B1', -1.35, -31.6)]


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
        v.SetPosition(pt(x, y)); v.SetWidth(pcbnew.FromMM(0.8)); v.SetDrill(pcbnew.FromMM(0.4))
        v.SetNet(board.FindNet(net))
        p = v.GetPosition()
        if not any(a[0] == net and a[1] == v.Type() and (a[2], a[3]) == (p.x, p.y) for a in la):
            v.SetLocked(True); board.Add(v)
