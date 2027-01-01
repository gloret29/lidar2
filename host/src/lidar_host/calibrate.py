"""Calibration du montage à partir d'un scan : des murs plats doivent le rester.

Un LiDAR décalé de l'axe (tx, ty) ou un peu tourné (theta) courbe les murs et
décale les deux moitiés du nuage. On cherche les trois valeurs qui rendent plans
les murs, le sol et le plafond, sans connaître leurs dimensions.

tz et psi_offset n'apparaissent pas : ils déplacent ou tournent tout le nuage
sans le déformer, aucun scan isolé ne peut donc les révéler.
"""

from __future__ import annotations

import numpy as np

from lidar_host.transform import Calibration, polar_to_cartesian


def charger_brut(chemin) -> dict:
    """Mesures d'un scan, dans l'ordre des points de son nuage."""
    with np.load(chemin) as z:
        return {"rho": z["rho_mm"] / 1000.0, "theta": z["theta_cdeg"] / 100.0, "psi": z["psi_mdeg"] / 1000.0,
                "gravite": z["gravite"] if z["gravite"].size == 3 else None}


def _points(b, x):
    """x = tx (m), ty (m), theta (rad)."""
    c = Calibration(lever_arm_mm=(x[0] * 1e3, x[1] * 1e3, 0.0), theta_offset_deg=float(np.degrees(x[2])))
    return polar_to_cartesian(b["rho"], b["theta"], b["psi"], c)


def _derivees(b, x):
    t, p = np.radians(b["theta"]) + x[2], np.radians(b["psi"])
    z = np.zeros_like(p)
    return np.stack([np.stack([np.cos(p), np.sin(p), z], 1), np.stack([-np.sin(p), np.cos(p), z], 1),
                     b["rho"][:, None] * np.stack([-np.sin(t) * np.cos(p), -np.sin(t) * np.sin(p), np.cos(t)], 1)], 1)


def _plans(pts, tol, maxi=10, part=0.02):
    """Grands plans du nuage : indices des points et normale de chacun."""
    import open3d as o3d

    reste, out = np.arange(len(pts)), []
    o3d.utility.random.seed(0)
    while len(out) < maxi and len(reste) > part * len(pts):
        c = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(pts[reste]))
        eq, pris = c.segment_plane(tol, 3, 600)
        if len(pris) < part * len(pts):
            break
        n = np.asarray(eq[:3]) / np.linalg.norm(eq[:3])
        out.append((reste[pris], n, -eq[3] / np.linalg.norm(eq[:3])))
        reste = np.delete(reste, pris)
    tout = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(pts))
    tout.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=0.25, max_nn=40))
    local = np.asarray(tout.normals)
    # Près d'un angle, les points de l'autre surface tirent le plan d'un seul côté.
    propres = []
    for k, (i, n, _) in enumerate(out):
        loin = np.abs(local[i] @ n) > 0.9        # écarte aussi les côtés des meubles
        for j, (_, m, e) in enumerate(out):
            if j != k and abs(n @ m) < 0.9:
                loin &= np.abs(pts[i] @ m - e) > 0.1
        if loin.sum() > part / 2 * len(pts):
            propres.append((i[loin], n))
    return propres


def _resoudre(b, x, plans, libre=True, tours=8):
    """Gauss-Newton robuste sur les plans et, si `libre`, sur les trois valeurs."""
    x = x.copy()
    ids = np.concatenate([i for i, _ in plans])
    num = np.concatenate([np.full(len(i), k) for k, (i, _) in enumerate(plans)])
    sous = {k: v[ids] for k, v in b.items() if isinstance(v, np.ndarray) and len(v) == len(b["rho"])}
    N = np.array([n for _, n in plans])
    pts = _points(sous, x)
    D = np.array([np.median(pts[num == k] @ n) for k, n in enumerate(N)])
    m = 3 if libre else 0
    for _ in range(tours):
        pts = _points(sous, x)
        r = np.einsum("ij,ij->i", pts, N[num]) - D[num]
        sig = max(1.4826 * np.median(np.abs(r)), 1e-4)
        u = r / (4.685 * sig)
        w = np.where(np.abs(u) < 1, (1 - u ** 2) ** 2, 0.0)
        A = np.zeros((len(r), m + 3 * len(N)))
        if libre:
            A[:, :3] = np.einsum("ijk,ik->ij", _derivees(sous, x), N[num])
        bases = [np.linalg.svd(n[None])[2][1:] for n in N]
        for k in range(len(N)):
            q = num == k
            A[q, m + 3 * k:m + 3 * k + 2] = pts[q] @ bases[k].T
            A[q, m + 3 * k + 2] = -1
        H = A.T @ (A * w[:, None])
        pas = -np.linalg.solve(H + 1e-9 * np.trace(H) / len(H) * np.eye(len(H)), A.T @ (w * r))
        if libre:
            x += pas[:3]
        for k in range(len(N)):
            n = N[k] + pas[m + 3 * k:m + 3 * k + 2] @ bases[k]
            D[k] = (D[k] + pas[m + 3 * k + 2]) / np.linalg.norm(n)
            N[k] = n / np.linalg.norm(n)
    incert = sig * np.sqrt(np.diag(np.linalg.inv(H + 1e-12 * np.eye(len(H))))[:3]) if libre else None
    return x, sig, N, incert


def estimer(b: dict, calib: Calibration, maxi: int = 150000) -> dict:
    """Valeurs proposées, épaisseur des murs avant et après. ValueError si le scan ne suffit pas."""
    if len(b["rho"]) < 5000:
        raise ValueError("pas assez de mesures")
    g = np.random.default_rng(0).permutation(len(b["rho"]))[:maxi]
    b = {k: b[k][g] for k in ("rho", "theta", "psi")}
    x0 = np.array([calib.lever_arm_mm[0] / 1e3, calib.lever_arm_mm[1] / 1e3, np.radians(calib.theta_offset_deg)])
    x = x0.copy()
    for tol in (0.06, 0.04, 0.03, 0.03):
        plans = _plans(_points(b, x), tol)
        if len(plans) < 3:
            raise ValueError("pas assez de grandes surfaces planes : choisissez une pièce aux murs dégagés")
        x, apres, N, inc = _resoudre(b, x, plans)
    # Incertitude : au moins celle du bruit, et celle qu'on voit en retirant chaque surface.
    if len(plans) > 3:
        part = [(i[::4], n) for i, n in plans]
        sans = np.array([_resoudre(b, x, part[:k] + part[k + 1:], tours=4)[0] for k in range(len(part))])
        m = len(sans)
        inc = np.maximum(inc, np.sqrt((m - 1) / m * ((sans - np.median(sans, axis=0)) ** 2).sum(axis=0)))
    avant = _resoudre(b, x0, plans, libre=False)[1]
    verticaux = N[np.abs(N[:, 2]) < 0.3][:, :2]
    if len(verticaux) < 2 or max(abs(u[0] * v[1] - u[1] * v[0]) for u in verticaux for v in verticaux) < 0.5:
        raise ValueError("il faut deux murs dégagés qui ne soient pas parallèles")
    if abs(x[0]) > 0.03 or abs(x[1]) > 0.03 or abs(np.degrees(x[2])) > 5 or max(inc[0], inc[1]) > 0.004 or np.degrees(inc[2]) > 0.1:
        raise ValueError("résultat incohérent : refaites un scan dans une pièce aux murs dégagés")
    mm = lambda v: round(float(v) * 1e3, 1) + 0.0   # + 0.0 : jamais « -0,0 »
    return {"tx": mm(x[0]), "ty": mm(x[1]), "theta": round(float(np.degrees(x[2])), 2) + 0.0,
            "incert_tx": mm(2 * inc[0]), "incert_ty": mm(2 * inc[1]), "incert_theta": round(float(np.degrees(2 * inc[2])), 2),
            "avant_mm": mm(avant), "apres_mm": mm(apres), "plans": len(plans)}
