"""Plan d'une pièce : coupe horizontale du nuage, murs, export DXF et PDF."""

from __future__ import annotations

import numpy as np

ECHELLES = (10, 20, 25, 50, 100, 200, 500)


def hauteur_sol(z: np.ndarray) -> float:
    """Couche horizontale la plus dense de la moitié basse."""
    bas, haut = np.percentile(z, [0.5, 99.5])
    z = z[(z >= bas - 0.1) & (z <= (bas + haut) / 2)]
    hist, bords = np.histogram(z, bins=max(1, int(np.ptp(z) / 0.02)))
    k = int(hist.argmax())
    return float(np.median(z[(z >= bords[k] - 0.02) & (z <= bords[k + 1] + 0.02)]))


def _ajuster(p: np.ndarray):
    """Droite des moindres carrés : centre et direction."""
    c = p.mean(axis=0)
    return c, np.linalg.svd(p - c, full_matrices=False)[2][0]


def murs(p: np.ndarray, tol: float = 0.025, mini: float = 0.3, trou: float = 0.3) -> np.ndarray:
    """Segments (N, 2, 2) qui portent les points. Rien n'est prolongé au-delà d'eux."""
    if len(p) < 10:
        return np.empty((0, 2, 2))
    p = np.unique(np.round(p / 0.01).astype(int), axis=0) * 0.01   # même poids de près et de loin
    alea, segs = np.random.default_rng(0), []
    for _ in range(60):
        if len(p) < 10:
            break
        ech = p if len(p) <= 4000 else p[alea.choice(len(p), 4000, replace=False)]
        a = ech[alea.integers(len(ech), size=500)]
        d = ech[alea.integers(len(ech), size=500)] - a
        long = np.linalg.norm(d, axis=1)
        a, d = a[long > 0.15], d[long > 0.15] / long[long > 0.15, None]
        if not len(a):
            break
        ecart = np.abs((ech[None, :, 0] - a[:, None, 0]) * d[:, None, 1] - (ech[None, :, 1] - a[:, None, 1]) * d[:, None, 0])
        k = int((ecart < tol).sum(axis=1).argmax())
        c, u = a[k], d[k]
        for _ in range(3):
            pris = np.abs((p[:, 0] - c[0]) * u[1] - (p[:, 1] - c[1]) * u[0]) < tol
            if pris.sum() < 5:
                break
            c, u = _ajuster(p[pris])
        idx = np.flatnonzero(pris)
        s = (p[idx] - c) @ u
        ordre = np.argsort(s)
        idx, s = idx[ordre], s[ordre]
        garde, vides = False, [idx]
        for g in np.split(np.arange(len(s)), np.flatnonzero(np.diff(s) > trou) + 1):
            if len(g) >= 6 and s[g[-1]] - s[g[0]] >= mini:
                segs.append([c + u * s[g[0]], c + u * s[g[-1]]])
                garde = True
                # Le bruit laisse des points juste à côté du mur : ils en feraient un second.
                t = (p - c) @ u
                d = np.abs((p[:, 0] - c[0]) * u[1] - (p[:, 1] - c[1]) * u[0])
                vides.append(np.flatnonzero((d < 2.4 * tol) & (t > s[g[0]] - tol) & (t < s[g[-1]] + tol)))
        if not garde and len(idx) < 12:
            break
        p = np.delete(p, np.unique(np.concatenate(vides)), axis=0)
    return _coins(np.array(segs).reshape(-1, 2, 2))


def _coins(segs: np.ndarray, portee: float = 0.2) -> np.ndarray:
    """Ferme les angles dont les deux bouts sont déjà presque au contact."""
    for i in range(len(segs)):
        for j in range(i):
            di, dj = segs[i, 1] - segs[i, 0], segs[j, 1] - segs[j, 0]
            det = di[0] * dj[1] - di[1] * dj[0]
            if abs(det) < 0.5 * np.linalg.norm(di) * np.linalg.norm(dj):
                continue
            e = segs[j, 0] - segs[i, 0]
            x = segs[i, 0] + di * (e[0] * dj[1] - e[1] * dj[0]) / det
            a, b = (int(np.linalg.norm(segs[k] - x, axis=1).argmin()) for k in (i, j))
            if max(np.linalg.norm(segs[i, a] - x), np.linalg.norm(segs[j, b] - x)) < portee:
                segs[i, a] = segs[j, b] = x
    return segs


def coupe(points: np.ndarray, hauteur: float = 1.2, epaisseur: float = 0.2) -> dict:
    """Coupe à `hauteur` m du sol, tournée pour que les murs soient droits sur la feuille.

    La tranche lue est juste sous la coupe, comme dans la vue 3D. Elle évite le sol et le plafond,
    dont les points noieraient les murs : `hauteur` du résultat est alors celle réellement coupée.
    """
    points = points[np.isfinite(points).all(axis=1)]
    sol = hauteur_sol(points[:, 2])
    z = points[:, 2] - sol
    plafond = -hauteur_sol(-z)
    if plafond > 1.8 and plafond > np.percentile(z, 99.5) - 0.15:
        hauteur = min(hauteur, round(plafond - 0.08, 2))
    p = points[(z <= hauteur) & (z >= max(hauteur - epaisseur, min(0.06, hauteur / 2)))][:, :2]
    if len(p) < 50:
        raise ValueError("presque aucun point à cette hauteur")
    segs = murs(p)
    if len(segs):
        d = segs[:, 1] - segs[:, 0]
        long = np.linalg.norm(d, axis=1)
        # Direction dominante modulo 90° : moyenne des angles quadruplés.
        a = np.angle((long * np.exp(4j * np.arctan2(d[:, 1], d[:, 0]))).sum()) / 4
        r = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        p, segs = p @ r, segs @ r
    if len(p) > 20000:
        p = p[np.random.default_rng(0).choice(len(p), 20000, replace=False)]
    coin = np.percentile(p, 0.5, axis=0) if not len(segs) else segs.reshape(-1, 2).min(axis=0)
    return {"points": p - coin, "murs": segs - coin, "sol": sol, "hauteur": hauteur}


def cote(s: np.ndarray) -> float:
    return float(np.linalg.norm(s[1] - s[0]))


def dxf(plan: dict) -> bytes:
    """DXF R12, le format que tous les logiciels lisent. Unité : le millimètre."""
    o = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "9", "$INSUNITS", "70", "4", "0", "ENDSEC",
         "0", "SECTION", "2", "TABLES", "0", "TABLE", "2", "LAYER", "70", "3"]
    for nom, coul in (("MURS", 7), ("POINTS", 8), ("COTES", 1)):
        o += ["0", "LAYER", "2", nom, "70", "0", "62", str(coul), "6", "CONTINUOUS"]
    o += ["0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    mm = lambda v: f"{v * 1000:.1f}"
    for a, b in plan["murs"]:
        o += ["0", "LINE", "8", "MURS", "10", mm(a[0]), "20", mm(a[1]), "30", "0.0", "11", mm(b[0]), "21", mm(b[1]), "31", "0.0"]
    for s in plan["murs"]:
        m, d = s.mean(axis=0), s[1] - s[0]
        ang = (np.degrees(np.arctan2(d[1], d[0])) + 90.01) % 180 - 90.01
        o += ["0", "TEXT", "8", "COTES", "10", mm(m[0]), "20", mm(m[1]), "30", "0.0", "40", "80.0",
              "1", f"{cote(s) * 1000:.0f}", "50", f"{ang:.1f}"]
    for x, y in plan["points"]:
        o += ["0", "POINT", "8", "POINTS", "10", mm(x), "20", mm(y), "30", "0.0"]
    return ("\r\n".join(o + ["0", "ENDSEC", "0", "EOF"]) + "\r\n").encode("ascii")


def pdf(plan: dict, titre: str) -> tuple[bytes, int]:
    """Une page A4 à l'échelle. Renvoie le PDF et le dénominateur de l'échelle."""
    tout = np.concatenate([np.percentile(plan["points"], [0.2, 99.8], axis=0), plan["murs"].reshape(-1, 2)])
    lo, t = tout.min(axis=0), np.ptp(tout, axis=0)
    w, h = (297, 210) if t[0] >= t[1] else (210, 297)
    dispo = np.array([w - 30, h - 45])
    ech = next((e for e in ECHELLES if (t * 1000 / e <= dispo).all()), ECHELLES[-1])
    k = 72 / 25.4
    org = (np.array([15, 30]) + (dispo - t * 1000 / ech) / 2)
    pos = lambda q: (org + (np.asarray(q) - lo) * 1000 / ech) * k

    def texte(x, y, s, taille=8, ang=0.0):
        c, n = np.cos(ang), np.sin(ang)
        s = s.encode("cp1252", "replace").replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
        return f"BT /F1 {taille} Tf {c:.4f} {n:.4f} {-n:.4f} {c:.4f} {x:.2f} {y:.2f} Tm (".encode() + s + b") Tj ET\n"

    o = [b"0.62 g\n"]
    o += [f"{x - .35:.2f} {y - .35:.2f} .7 .7 re\n".encode() for x, y in pos(plan["points"])
          if 0 < x < w * k and 0 < y < h * k] + [b"f 0 g 0 G 1.4 w 1 J\n"]
    for a, b in pos(plan["murs"]):
        o.append(f"{a[0]:.2f} {a[1]:.2f} m {b[0]:.2f} {b[1]:.2f} l S\n".encode())
    o.append(b"0.70 0.25 0.02 rg\n")
    for s in plan["murs"]:
        if cote(s) * 1000 / ech < 9:          # trop court pour porter sa cote
            continue
        a, b = pos(s)
        if (b - a)[0] < -1e-6 or (abs((b - a)[0]) < 1e-6 and (b - a)[1] < 0):
            a, b = b, a
        u = (b - a) / np.linalg.norm(b - a)
        m = (a + b) / 2 - u * 9 + np.array([-u[1], u[0]]) * 3
        o.append(texte(*m, f"{cote(s):.2f}".replace(".", ","), 8, float(np.arctan2(u[1], u[0]))))
    barre = 1.0 if 1000 / ech >= 15 else 5.0
    x0, x1 = 15 * k, (15 + barre * 1000 / ech) * k
    o += [b"0 g .8 w\n", f"{x0:.2f} {15 * k:.2f} m {x1:.2f} {15 * k:.2f} l S\n".encode()]
    o += [f"{x:.2f} {14 * k:.2f} m {x:.2f} {16 * k:.2f} l S\n".encode() for x in (x0, x1)]
    o.append(texte(x1 + 5, 14 * k, f"{barre:.0f} m", 8))
    haut = f"{plan['hauteur']:.2f}".replace(".", ",")
    o.append(texte(15 * k, 20 * k, f"{titre}   échelle 1:{ech}   coupe à {haut} m du sol   cotes en mètres", 9))
    o.append(texte(15 * k, 8 * k, "Imprimer à 100 %, sans ajustement à la page. Contrôler la barre d'échelle à la règle.", 7))
    flux = b"".join(o)
    objets = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
              f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w * k:.2f} {h * k:.2f}] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>".encode(),
              f"<< /Length {len(flux)} >>\nstream\n".encode() + flux + b"endstream",
              b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"]
    out, pos_obj = b"%PDF-1.4\n", []
    for i, c in enumerate(objets, 1):
        pos_obj.append(len(out))
        out += f"{i} 0 obj\n".encode() + c + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objets) + 1}\n0000000000 65535 f \n".encode() + b"".join(f"{p:010d} 00000 n \n".encode() for p in pos_obj)
    return out + f"trailer << /Size {len(objets) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode(), ech
