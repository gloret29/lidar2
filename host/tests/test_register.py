"""Assemblage de scans pris à des endroits et des caps différents."""

import numpy as np
import pytest

o3d = pytest.importorskip("open3d")

from lidar_host.postprocess import align  # noqa: E402
from lidar_host.simulate import build_scene_apartment, sample_scene  # noqa: E402


def scan(x, y, z, yaw_deg, seed):
    """Nuage vu depuis (x, y, z), dans le repère du scanner tourné de yaw."""
    _, solids = build_scene_apartment(5.0, 4.5, 2.6, 1.5)
    origin, theta, pts = np.array([x, y, z]), np.arange(0.0, 360.0, 1.5), []
    for psi in np.arange(0.0, 180.0, 1.5):
        rho, _ = sample_scene(psi, theta, origin=origin, solids=solids)
        t, p = np.radians(theta), np.radians(psi)
        d = np.stack([np.cos(t) * np.cos(p), np.cos(t) * np.sin(p), np.sin(t)], axis=1)
        pts.append((d * rho[:, None])[rho > 0.05])
    pts = np.concatenate(pts)
    pts += np.random.default_rng(seed).normal(0, 0.008, pts.shape)
    a = np.radians(yaw_deg)
    rot = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    cloud = o3d.geometry.PointCloud()
    cloud.points = o3d.utility.Vector3dVector(pts @ rot)
    return cloud, rot, origin


@pytest.mark.parametrize("x,y,z,yaw", [
    (0.1, 0.0, 0.0, 3), (1.0, 0.5, 0.0, 40), (-1.2, 0.4, 0.15, 170), (0.9, -0.8, -0.2, -95),
])
def test_align(x, y, z, yaw):
    ref, _, _ = scan(0, 0, 0, 0, 1)
    src, rot, origin = scan(x, y, z, yaw, 2)
    pose, fitness, _, _ = align(src, ref)
    assert np.linalg.norm(pose[:3, 3] - origin) < 0.03
    assert np.allclose(pose[:3, :3], rot, atol=0.01)
    assert fitness > 0.4
