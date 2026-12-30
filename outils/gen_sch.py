"""Écrit le schéma KiCad à partir de design.py (une étiquette par broche)."""
import json
import re
import uuid
from pathlib import Path

from design import PARTS

RACINE = Path(__file__).resolve().parent.parent
SYMS = Path('/usr/share/kicad/symbols')
NS = uuid.UUID('6f1a0c52-3b1e-4f57-9a3d-2b8c9d0e1f20')


def uid(*k):
    return str(uuid.uuid5(NS, '/'.join(map(str, k))))


def parse(s):
    st = [[]]
    for t in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', s):
        if t == '(':
            st.append([])
        elif t == ')':
            x = st.pop()
            st[-1].append(x)
        else:
            st[-1].append(t)
    return st[0][0]


def dump(n):
    return n if isinstance(n, str) else '(' + ' '.join(dump(x) for x in n) + ')'


_libs = {}


def lib(name):
    if name not in _libs:
        _libs[name] = {x[1].strip('"'): x for x in parse((SYMS / (name + '.kicad_sym')).read_text())
                       if isinstance(x, list) and x[0] == 'symbol'}
    return _libs[name]


def resolved(libname, name):
    """Symbole complet, héritage aplati."""
    s = lib(libname)[name]
    ext = [x for x in s if isinstance(x, list) and x[0] == 'extends']
    if not ext:
        return s
    parent = ext[0][1].strip('"')
    base = resolved(libname, parent)
    props = {x[1]: x for x in base if isinstance(x, list) and x[0] == 'property'}
    props.update({x[1]: x for x in s if isinstance(x, list) and x[0] == 'property'})
    out = ['symbol', '"%s"' % name]
    for x in base[2:]:
        if isinstance(x, list) and x[0] == 'property':
            continue
        if isinstance(x, list) and x[0] == 'symbol':
            x = ['symbol', x[1].replace(parent, name, 1)] + x[2:]
        out.append(x)
    return out[:2] + list(props.values()) + out[2:]


def pins(sym):
    res = []

    def walk(n):
        for x in n:
            if isinstance(x, list):
                if x[0] == 'pin':
                    d = {y[0]: y for y in x if isinstance(y, list)}
                    res.append((d['number'][1].strip('"'), float(d['at'][1]),
                                float(d['at'][2]), int(float(d['at'][3]))))
                else:
                    walk(x)
    walk(sym)
    return res


def effects(justify=None, hide=False):
    e = '(effects (font (size 1.27 1.27))'
    if justify:
        e += ' (justify %s)' % justify
    if hide:
        e += ' (hide yes)'
    return e + ')'


def prop(name, val, x, y, hide=False):
    return '(property "%s" %s (at %.2f %.2f 0) %s)' % (name, json.dumps(val), x, y, effects(hide=hide))


G = 1.27
ROOT = uid('racine')
used, body, labels = {}, [], {}


def instance(ref, value, libid, x, y, extra, in_bom=True, on_board=True):
    body.append(
        '(symbol (lib_id "%s") (at %.2f %.2f 0) (unit 1) (exclude_from_sim no) (in_bom %s) '
        '(on_board %s) (dnp no) (uuid "%s") %s %s %s (instances (project "lidar" '
        '(path "/%s" (reference "%s") (unit 1)))))'
        % (libid, x, y, 'yes' if in_bom else 'no', 'yes' if on_board else 'no', uid('sym', ref),
           prop('Reference', ref, x, y - 2.54), prop('Value', value, x, y + 2.54),
           ' '.join(extra), ROOT, ref))


def get(libid):
    libname, name = libid.split(':')
    if libid not in used:
        s = resolved(libname, name)
        used[libid] = ['symbol', '"%s"' % libid] + s[2:]
    return used[libid]


def label(net, x, y, ang):
    key = (round(x, 2), round(y, 2))
    if key in labels:
        if labels[key] != net:
            raise SystemExit('deux liaisons au même point : %s / %s' % (labels[key], net))
        return
    labels[key] = net
    lang = {0: 180, 180: 0, 90: 270, 270: 90}[ang]
    body.append('(global_label "%s" (shape passive) (at %.2f %.2f %d) %s (uuid "%s"))'
                % (net, x, y, lang, effects('right' if lang in (180, 270) else 'left'),
                   uid('lab', key)))


def noconnect(x, y):
    key = (round(x, 2), round(y, 2))
    if key not in labels:
        labels[key] = None
        body.append('(no_connect (at %.2f %.2f) (uuid "%s"))' % (x, y, uid('nc', key)))


BLOCS = [('alim', 'Entrée USB-C Power Delivery et protections'),
         ('reg', 'Régulateurs 5 V et 3,3 V'),
         ('prog', 'USB de programmation'),
         ('mcu', 'Microcontrôleur ESP32-S3'),
         ('imu', 'Centrale inertielle'),
         ('moteur', 'Pilote moteur TMC2209'),
         ('lidar', 'LiDAR STL-19P'),
         ('butee', 'Fin de course'),
         ('meca', 'Fixations')]


def sheet():
    # disposition en colonnes, chaque bloc sous son titre
    cx, cy, colw = 30 * G, 30 * G, 0
    H, W = 560.0, 0
    for bloc, titre in BLOCS:
        parts = [p for p in PARTS if p['bloc'] == bloc]
        boxes = []
        for p in parts:
            pn = pins(get(p['sym']))
            xs = [a[1] for a in pn] or [0]
            ys = [a[2] for a in pn] or [0]
            half_w = max(abs(v) for v in xs) + 22 * G
            half_h = max(abs(v) for v in ys) + 10 * G
            boxes.append((p, pn, half_w, half_h))
        if cy + 80 > H:
            cx, cy, colw = cx + colw + 10 * G, 30 * G, 0
        body.append('(text %s (exclude_from_sim no) (at %.2f %.2f 0) (effects (font (size 3 3) bold) '
                    '(justify left)) (uuid "%s"))' % (json.dumps(titre), cx, cy, uid('t', bloc)))
        cy += 8 * G
        for p, pn, hw, hh in boxes:
            if cy + 2 * hh > H:
                cx, cy, colw = cx + colw + 10 * G, 30 * G, 0
            x = round((cx + hw) / G) * G
            y = round((cy + hh) / G) * G
            cy = y + hh
            colw = max(colw, 2 * hw)
            W = max(W, cx + colw)
            fields = [prop('Footprint', p['fp'], x, y, True), prop('Datasheet', '', x, y, True),
                      prop('Description', '', x, y, True)]
            if p['lcsc']:
                fields.append(prop('LCSC', p['lcsc'], x, y, True))
            instance(p['ref'], p['value'], p['sym'], x, y, fields, in_bom=bool(p['lcsc']))
            numbers = {a[0] for a in pn}
            unknown = set(p['nets']) - numbers
            if unknown:
                raise SystemExit('%s : broches inconnues %s' % (p['ref'], unknown))
            # les broches reliées d'abord : des broches superposées partagent un point
            for num, px, py, ang in sorted(pn, key=lambda a: a[0] not in p['nets']):
                sx, sy = x + px, y - py
                if num in p['nets']:
                    label(p['nets'][num], sx, sy, ang)
                else:
                    noconnect(sx, sy)
        cy += 6 * G

    # drapeaux d'alimentation pour le contrôle électrique
    get('power:PWR_FLAG')
    x, y = round((W + 30) / G) * G, 40 * G
    for i, net in enumerate(['GND', 'VBUS_PD', 'VIN', 'SYS5', 'VBUS_PROG'], 1):
        ref = '#FLG%02d' % i
        instance(ref, 'PWR_FLAG', 'power:PWR_FLAG', x, y,
                 [prop('Footprint', '', x, y, True)], in_bom=False, on_board=False)
        label(net, x, y, 90)
        y += 16 * G
    return max(W + 80, 420), H + 40


width, height = sheet()
out = ('(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "%s") '
       '(paper "User" %.0f %.0f) (title_block (title "Scanner 3D LiDAR - carte principale") (rev "1.0")) '
       '(lib_symbols %s) %s (sheet_instances (path "/" (page "1"))))\n'
       % (ROOT, width, height, ' '.join(dump(s) for s in used.values()), '\n'.join(body)))
(RACINE / 'carte').mkdir(exist_ok=True)
(RACINE / 'carte' / 'lidar.kicad_sch').write_text(out)
print('schéma écrit : %d composants, %d liaisons' % (len(PARTS), len({v for v in labels.values() if v})))
