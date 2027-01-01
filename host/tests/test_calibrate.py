"""Retrouver un montage décalé à partir d'une pièce meublée, et nettoyer."""

import numpy as np
import pytest

o3d = pytest.importorskip("open3d")

from lidar_host.calibrate import estimer  # noqa: E402
from lidar_host.postprocess import clean_cloud, ghost_points  # noqa: E402
from lidar_host.simulate import build_scene_apartment  # noqa: E402
from lidar_host.transform import Calibration  # noqa: E402


def mesures(tx, ty, dth, graine=3, bruit=0.008, n=200_000):
    """Scan d'une pièce meublée par un LiDAR décalé (m) et tourné (degrés), à la densité d'un vrai."""
    _, solides = build_scene_apartment(5.0, 4.5, 2.6, 1.5)
    k = np.arange(n)
    psi, theta = k * 180.0 / n, (k * 0.72) % 360
    a, t = np.radians(psi), np.radians(theta + dth)
    o = np.stack([0.3 + np.cos(a) * tx - np.sin(a) * ty, np.sin(a) * tx + np.cos(a) * ty, 0 * a], 1)
    d = np.stack([np.cos(t) * np.cos(a), np.cos(t) * np.sin(a), np.sin(t)], 1)
    d = np.where(np.abs(d) < 1e-9, 1e-9, d)
    rho = np.full(n, np.inf)
    for s in solides:
        u, v = (np.array(s.box_min) - o) / d, (np.array(s.box_max) - o) / d
        entre, sort = np.minimum(u, v).max(axis=1), np.maximum(u, v).min(axis=1)
        rho = np.where((entre <= sort) & (entre > 1e-4), np.minimum(rho, entre), rho)
    v = rho < 12
    rho = rho + np.random.default_rng(graine).normal(0, bruit, n)
    return {"rho": rho[v], "theta": theta[v], "psi": psi[v]}


@pytest.mark.parametrize("tx,ty,dth", [(0, 0, 0), (5, -3, 0.8), (-8, 4, -1.5)])
def test_estimer(tx, ty, dth):
    r = estimer(mesures(tx / 1000, ty / 1000, dth), Calibration())
    print(r)
    for nom, vrai in (("tx", tx), ("ty", ty), ("theta", dth)):
        assert abs(r[nom] - vrai) <= r["incert_" + nom] * 1.5 + 0.11
    assert r["incert_tx"] < 5 and r["incert_ty"] < 8 and r["incert_theta"] < 0.15
    assert r["apres_mm"] <= r["avant_mm"] + 0.1


def test_fantomes():
    th = np.arange(0, 60, 0.72)
    mur = 3 / np.cos(np.radians(th - 20))
    rho = mur.copy()
    rho[30:45] = 1.5 / np.cos(np.radians(th[30:45] - 20))
    rho += np.random.default_rng(0).normal(0, 0.008, len(rho))
    rho[30], rho[44] = 2.1, 2.4                # faisceau à cheval sur le bord
    f = ghost_points(rho, th, np.zeros_like(th))
    assert set(np.flatnonzero(f)) == {30, 44}
    sol = 1.2 / np.sin(np.radians(np.arange(6, 80, 0.72)))[::-1]   # sol rasant : rien à retirer
    assert not ghost_points(sol, np.arange(len(sol)) * 0.72, np.zeros(len(sol))).any()


def test_niveaux():
    a = np.random.default_rng(1)
    mur = np.c_[a.random((20000, 2)) * 3, a.normal(0, 0.006, 20000)]
    bruit = a.random((200, 3)) * [3, 3, 2] + [0, 0, 0.3]
    c = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(np.r_[mur, bruit]))
    reste = []
    for n in ("leger", "normal", "fort"):
        z = np.asarray(clean_cloud(c, niveau=n).points)[:, 2]
        assert (z < 0.1).sum() > 0.97 * len(mur)
        reste.append((z > 0.25).sum())
    assert reste[0] >= reste[1] >= reste[2] and reste[1] < 20
