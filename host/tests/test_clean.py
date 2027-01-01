"""Nettoyage : le bruit part, les surfaces restent."""
import numpy as np
import open3d as o3d

from lidar_host.postprocess import clean_cloud, clean_mesh
from test_register import scan


def test_cloud_drops_noise_keeps_walls():
    vrai = np.asarray(scan(0, 0, 0, 0, 1)[0].points)
    rng = np.random.default_rng(3)
    bruit = rng.uniform(vrai.min(0) + 0.3, vrai.max(0) - 0.3, (300, 3))
    dist = np.array([np.linalg.norm(vrai - b, axis=1).min() for b in bruit])
    bruit = bruit[dist > 0.25]
    c = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(np.vstack([vrai, bruit])))
    reste = {tuple(p) for p in np.asarray(clean_cloud(c).points)}
    assert sum(tuple(p) in reste for p in bruit) / len(bruit) < 0.2
    gardes = np.array([tuple(p) in reste for p in vrai])
    assert gardes.mean() > 0.98
    loin = np.linalg.norm(vrai, axis=1) > np.percentile(np.linalg.norm(vrai, axis=1), 95)
    assert gardes[loin].mean() > 0.95


def test_mesh_drops_fragments_and_stays_in_place():
    m = o3d.geometry.TriangleMesh.create_box(4, 3, 2.5).subdivide_midpoint(6)
    eclat = o3d.geometry.TriangleMesh.create_sphere(0.04).translate((2, 1.5, 1.2))
    objet = o3d.geometry.TriangleMesh.create_sphere(0.15).translate((1, 1, 1))
    net = clean_mesh(m + eclat + objet)
    assert len(net.cluster_connected_triangles()[1]) == 2   # boîte et objet, sans l'éclat
    assert len(net.triangles) < 0.25 * len(m.triangles)
    assert np.allclose(net.get_min_bound(), 0, atol=0.01)
    assert np.allclose(net.get_max_bound(), (4, 3, 2.5), atol=0.01)
