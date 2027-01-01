"""Plan d'une pièce en L tournée de 20°, avec un meuble."""

import numpy as np

from lidar_host.plan import cote, coupe, dxf, pdf

COINS = np.array([[0, 0], [6, 0], [6, 3], [3.5, 3], [3.5, 5], [0, 5]], dtype=float)


def piece():
    a = np.random.default_rng(0)
    out = []
    for p, q in zip(COINS, np.roll(COINS, -1, axis=0)):
        n = int(np.linalg.norm(q - p) * 2500)
        out.append(np.c_[p + (q - p) * a.random((n, 1)), a.random(n) * 2.5])
    for z in (0, 2.5):
        s = a.random((30000, 2)) * [6, 5]
        out.append(np.c_[s[(s[:, 0] < 3.5) | (s[:, 1] < 3)], np.full(((s[:, 0] < 3.5) | (s[:, 1] < 3)).sum(), z)])
    p = np.concatenate(out) + a.normal(0, 0.006, (sum(map(len, out)), 3))
    c, s = np.cos(np.radians(20)), np.sin(np.radians(20))
    return p @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) + [2, -1, -1.3]


def test_cotes():
    pl = coupe(piece(), 1.2)
    assert abs(pl["sol"] + 1.3) < 0.02
    assert np.allclose(sorted(map(cote, pl["murs"])), [2, 2.5, 3, 3.5, 5, 6], atol=0.02)
    d = np.abs(pl["murs"][:, 1] - pl["murs"][:, 0])
    assert d.min(axis=1).max() < 0.03          # murs droits sur la feuille


def test_coupe_pres_du_plafond_et_du_sol():
    for h, lue in ((2.45, 2.42), (4, 2.42), (2.2, 2.2), (0.15, 0.15)):
        pl = coupe(piece(), h)
        assert abs(pl["hauteur"] - lue) < 0.03
        assert np.allclose(sorted(map(cote, pl["murs"])), [2, 2.5, 3, 3.5, 5, 6], atol=0.04)


def test_fichiers():
    pl = coupe(piece(), 1.2)
    t = dxf(pl).decode().split("\r\n")
    assert t.count("LINE") == 6 and t[-2] == "EOF" and len(t) % 2 == 1
    doc, ech = pdf(pl, "Salon (essai) à l'étage")
    assert ech == 50 and doc.startswith(b"%PDF") and doc.count(b" l S\n") == 9
    assert int(doc.split(b"startxref\n")[1].split()[0]) == doc.index(b"xref\n0 6")


def test_mur_bruite_non_double():
    a = np.random.default_rng(2)
    mur = np.c_[a.random(4000) * 4, a.normal(0, 0.015, 4000)]
    from lidar_host.plan import murs
    assert len(murs(mur)) == 1
