"""Compare chaque empreinte KiCad à celle de la pièce LCSC (bibliothèque EasyEDA/JLCPCB).

Donne la rotation et le décalage à appliquer au fichier de placement, et
l'écart restant : une valeur élevée signale une empreinte incompatible.
"""
import json, math, sys, urllib.request
from pathlib import Path
import pcbnew
from design import PARTS

SORTIE = Path(__file__).resolve().parent / 'rotations.json'
vus, res = {}, {}
for p in PARTS:
    if p['lcsc']:
        vus.setdefault(p['lcsc'], p)
for code, p in vus.items():
    req = urllib.request.Request('https://easyeda.com/api/products/%s/components?version=6.4.19.5' % code,
                                 headers={'User-Agent': 'generic-client'})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=30))['result']
        ds = r['packageDetail']['dataStr']
    except Exception as e:
        print('%-10s %-24s pas d’empreinte (%s)' % (code, p['value'], type(e).__name__)); continue
    ox, oy = float(ds['head']['x']), float(ds['head']['y'])
    ee = {}
    for s in ds['shape']:
        f = s.split('~')
        if f[0] == 'PAD':
            ee.setdefault(f[8], []).append(((float(f[2]) - ox) * .254, (float(f[3]) - oy) * .254))
    # fournisseur qui numérote l'anode 1 : KiCad met toujours la cathode en 1
    noms = {}
    for s in r['dataStr']['shape']:
        if s.startswith('P~'):
            g = s.split('^^')
            noms[g[4].split('~')[4]] = g[3].split('~')[4]
    if p['ref'][0] == 'D':
        if sorted(noms.values()) != ['A', 'K']:
            print('%-10s %-24s POLARITÉ INCONNUE  <<<' % (code, p['value']))
        elif noms['1'] == 'A':
            ee['1'], ee['2'] = ee['2'], ee['1']
            print('%-10s %-24s anode en 1 chez le fournisseur : broches échangées' % (code, p['value']))
    lib, n = p['fp'].split(':', 1)
    fp = pcbnew.FootprintLoad('/usr/share/kicad/footprints/' + lib + '.pretty', n)
    ki = {}
    for q in fp.Pads():
        ki.setdefault(q.GetNumber(), []).append((pcbnew.ToMM(q.GetPosition().x), pcbnew.ToMM(q.GetPosition().y)))
    # connecteur traversant : les broches coïncident dans les deux sens, seul le
    # boîtier dit lequel est le bon (détrompeur, entrée des fils)
    if p['ref'][0] == 'J' and sorted(ki) == sorted(ee) == [str(i + 1) for i in range(len(ki))]:
        fab = [g.GetBoundingBox() for g in fp.GraphicalItems()
               if g.GetLayer() == pcbnew.F_Fab and g.GetClass() == 'PCB_SHAPE']
        cote_ki = pcbnew.ToMM(min(g.GetTop() for g in fab) + max(g.GetBottom() for g in fab)) / 2 - ki['1'][0][1]
        ys = []
        for t in ds['shape']:
            f = t.split('~')
            if f[0] == 'TRACK' and f[2] == '3':
                ys += [(float(v) - oy) * .254 for v in f[4].replace(',', ' ').split()[1::2]]
        dern = str(len(ki))
        sens = 1 if ee[dern][0][0] > ee['1'][0][0] else -1       # rangée tournée de 180° ou non
        cote_ee = sens * ((min(ys) + max(ys)) / 2 - ee['1'][0][1])
        if abs(cote_ee) < .15:
            print('%-10s %-24s boîtier presque symétrique : vérifier le côté des fils à la main' % (code, p['value']))
        elif cote_ee * cote_ki < 0:
            ee = {k: ee[str(len(ki) + 1 - int(k))] for k in ee}
            print('%-10s %-24s boîtier à l’envers par rapport aux broches : tourné de 180°' % (code, p['value']))
    com = [k for k in ki if k and len(ki[k]) == 1 and len(ee.get(k, [])) == 1]
    best = None
    for a in (0, 90, 180, 270):
        c, s = round(math.cos(math.radians(a))), round(math.sin(math.radians(a)))
        # rotation antihoraire à l'écran (y vers le bas)
        pts = [((ee[k][0][0] * c + ee[k][0][1] * s, -ee[k][0][0] * s + ee[k][0][1] * c), ki[k][0]) for k in com]
        if not pts: break
        dx = sum(b[0] - e[0] for e, b in pts) / len(pts); dy = sum(b[1] - e[1] for e, b in pts) / len(pts)
        err = max(math.hypot(b[0] - e[0] - dx, b[1] - e[1] - dy) for e, b in pts)
        if best is None or err < best[1] - 1e-3: best = (a, err, dx, dy)
    if best is None:
        print('%-10s %-24s broches non comparables ki=%s ee=%s' % (code, p['value'], sorted(ki)[:8], sorted(ee)[:8])); continue
    res[code] = {'rot': best[0], 'dx': round(best[2], 3), 'dy': round(best[3], 3), 'err': round(best[1], 3)}
    print('%-10s %-24s rot %3d  décalage %6.2f %6.2f  écart max %.2f mm  (%d/%d broches) %s' % (
        code, p['value'], best[0], best[2], best[3], best[1], len(com), len(ki), '  <<<' if best[1] > .3 else ''))
if len(res) < len(vus):
    raise SystemExit('comparaison incomplète : rotations.json inchangé')
SORTIE.write_text(json.dumps(res, indent=1))
