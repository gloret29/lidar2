"""Post-traitement : filtrage, recalage multi-positions, maillage."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import open3d as o3d


def clean(
    cloud: o3d.geometry.PointCloud,
    voxel: float = 0.0,
    nb_neighbors: int = 20,
    std_ratio: float = 2.0,
) -> o3d.geometry.PointCloud:
    if voxel > 0:
        cloud = cloud.voxel_down_sample(voxel)
    cloud, _ = cloud.remove_statistical_outlier(nb_neighbors, std_ratio)
    return cloud


def _wall_points(cloud: o3d.geometry.PointCloud) -> np.ndarray:
    """Points des surfaces verticales, vus de dessus."""
    nz = np.abs(np.asarray(cloud.normals)[:, 2])
    return np.asarray(cloud.points)[nz < 0.3][:, :2]


def _floor_z(cloud: o3d.geometry.PointCloud) -> float:
    """Hauteur du sol : couche horizontale la plus dense de la moitié basse."""
    z = np.asarray(cloud.points)[np.abs(np.asarray(cloud.normals)[:, 2]) > 0.9][:, 2]
    if len(z) < 50:
        return float(np.percentile(np.asarray(cloud.points)[:, 2], 2))
    z = z[z <= (z.min() + z.max()) / 2]
    hist, edges = np.histogram(z, bins=max(1, int(np.ptp(z) / 0.05)))
    k = int(hist.argmax())
    return float(edges[k] + edges[k + 1]) / 2


def _coarse_poses(src, tgt, cell: float = 0.1, step_deg: float = 3.0, keep: int = 12):
    """Poses de départ plausibles, sans aucune hypothèse sur le déplacement.

    Les nuages sont de niveau (gravité mesurée) : il ne reste qu'un cap et une
    translation. Pour chaque cap, la corrélation des murs vus de dessus donne
    la meilleure translation.
    """
    a, b = _wall_points(src), _wall_points(tgt)
    if len(a) < 50 or len(b) < 50:
        return [np.eye(4)]
    ra = float(np.linalg.norm(a, axis=1).max())
    lo = b.min(axis=0) - cell
    shape = np.ceil((np.ptp(b, axis=0) + 2 * ra) / cell).astype(int) + 4
    n = [int(2 ** np.ceil(np.log2(v))) for v in shape]

    def grid(p, origin):
        g = np.zeros(n)
        ij = ((p - origin) / cell).astype(int)
        g[ij[:, 0], ij[:, 1]] = 1.0  # présence seule : la densité dépend de la distance
        # Étale d'une case, pour tolérer l'arrondi et le pas de cap.
        return g + 0.5 * sum(np.roll(g, d, ax) for ax in (0, 1) for d in (-1, 1))

    fb = np.fft.rfft2(grid(b, lo))
    dz = _floor_z(tgt) - _floor_z(src)
    found = []
    for deg in np.arange(0.0, 360.0, step_deg):
        t = np.radians(deg)
        rot = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
        corr = np.fft.irfft2(fb * np.conj(np.fft.rfft2(grid(a @ rot.T, -ra - cell))), s=n)
        for _ in range(2):
            i, j = np.unravel_index(int(corr.argmax()), corr.shape)
            shift = np.array([i - n[0] if i > n[0] // 2 else i,
                              j - n[1] if j > n[1] // 2 else j]) * cell
            pose = np.eye(4)
            pose[:2, :2] = rot
            pose[:2, 3] = shift + lo + ra + cell
            pose[2, 3] = dz
            found.append((float(corr[i, j]), deg, pose))
            corr[np.ix_(np.arange(i - 5, i + 6) % n[0], np.arange(j - 5, j + 6) % n[1])] = 0
    found.sort(key=lambda f: -f[0])

    kept: list[tuple[float, np.ndarray]] = []
    for _, deg, pose in found:
        if all(abs((deg - d + 180) % 360 - 180) > 2 * step_deg
               or np.linalg.norm(pose[:2, 3] - q[:2, 3]) > 0.5 for d, q in kept):
            kept.append((deg, pose))
        if len(kept) == keep:
            break
    return [np.eye(4)] + [pose for _, pose in kept]


def _same_pose(a: np.ndarray, b: np.ndarray) -> bool:
    cos = (np.trace(a[:3, :3].T @ b[:3, :3]) - 1) / 2
    return bool(np.linalg.norm(a[:3, 3] - b[:3, 3]) < 0.15 and cos > 0.999)


def align(src, tgt, voxel: float = 0.05):
    """Meilleure pose de `src` dans `tgt` : (pose, recouvrement, écart, ambigu)."""
    reg = o3d.pipelines.registration
    plane = reg.TransformationEstimationPointToPlane()
    src_d, tgt_d = src.voxel_down_sample(voxel), tgt.voxel_down_sample(voxel)
    for c in (src_d, tgt_d):
        c.estimate_normals(
            o3d.geometry.KDTreeSearchParamHybrid(radius=voxel * 3, max_nn=30)
        )

    tried = []
    for pose in _coarse_poses(src_d, tgt_d):
        for dist in (voxel * 8, voxel * 3, voxel * 1.5):
            pose = reg.registration_icp(src_d, tgt_d, dist, pose, plane).transformation
        # Dans les deux sens : un scan partiel se glisse sinon n'importe où.
        fwd = reg.evaluate_registration(src_d, tgt_d, voxel * 1.2, pose)
        back = reg.evaluate_registration(tgt_d, src_d, voxel * 1.2, np.linalg.inv(pose))
        tried.append((fwd.fitness + 0.5 * back.fitness, pose, fwd))
    tried.sort(key=lambda r: -r[0])
    score, pose, best = tried[0]
    other = next((s for s, p, _ in tried[1:] if not _same_pose(p, pose)), 0.0)
    return pose, best.fitness, best.inlier_rmse, other > 0.93 * score


def register(clouds: list[o3d.geometry.PointCloud], voxel: float = 0.05):
    """Place chaque position dans le repère de la première, puis les réunit."""
    merged = clouds[0]
    for i, src in enumerate(clouds[1:], start=2):
        pose, fitness, rmse, ambiguous = align(src, merged, voxel)
        yaw = np.degrees(np.arctan2(pose[1, 0], pose[0, 0]))
        print(f"  position {i}: recouvrement {fitness:.0%}, écart {rmse * 100:.1f} cm, "
              f"déplacement {np.linalg.norm(pose[:3, 3]):.2f} m, cap {yaw:.0f}°")
        if fitness < 0.4:
            print(f"  ATTENTION : recalage douteux pour la position {i}. "
                  f"Recouvrement probablement insuffisant.")
        elif ambiguous:
            print(f"  ATTENTION : recalage douteux pour la position {i}. "
                  f"Une autre orientation convient presque aussi bien.")
        merged = merged + o3d.geometry.PointCloud(src).transform(pose)
    return merged


def poisson_mesh(cloud: o3d.geometry.PointCloud, depth: int = 8):
    cloud.estimate_normals(
        o3d.geometry.KDTreeSearchParamHybrid(radius=0.1, max_nn=30)
    )
    cloud.orient_normals_consistent_tangent_plane(30)
    mesh, densities = o3d.pipelines.surface_reconstruction_poisson(cloud, depth=depth) \
        if hasattr(o3d.pipelines, "surface_reconstruction_poisson") else \
        o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(cloud, depth=depth)
    # Élague les zones reconstruites à partir de trop peu de points.
    keep = np.asarray(densities) > np.quantile(np.asarray(densities), 0.02)
    mesh.remove_vertices_by_mask(~keep)
    return mesh


def smooth_mesh(
    mesh: o3d.geometry.TriangleMesh,
    method: str = "taubin",
    iterations: int = 10,
) -> o3d.geometry.TriangleMesh:
    """Lisse la surface. Taubin préserve mieux le volume que Laplacian."""
    method = method.lower()
    if method in ("none", "off", ""):
        return mesh
    if method == "taubin":
        return mesh.filter_smooth_taubin(number_of_iterations=iterations)
    if method == "laplacian":
        return mesh.filter_smooth_laplacian(number_of_iterations=iterations)
    if method == "simple":
        return mesh.filter_smooth_simple(number_of_iterations=iterations)
    raise ValueError(f"méthode de lissage inconnue : {method}")


def main_register() -> None:
    ap = argparse.ArgumentParser(description="Recalage de plusieurs scans")
    ap.add_argument("inputs", nargs="+", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--voxel", type=float, default=0.05)
    args = ap.parse_args()

    clouds = [o3d.io.read_point_cloud(str(p)) for p in args.inputs]
    print(f"[register] {len(clouds)} positions")
    merged = register(clouds, args.voxel)
    o3d.io.write_point_cloud(str(args.output), merged)
    print(f"[register] {len(merged.points):,} points -> {args.output}")


def main_mesh() -> None:
    ap = argparse.ArgumentParser(description="Reconstruction de surface")
    ap.add_argument("input", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--depth", type=int, default=8)
    ap.add_argument("--voxel", type=float, default=0.01)
    ap.add_argument(
        "--smooth",
        choices=("none", "taubin", "laplacian", "simple"),
        default="taubin",
        help="lissage post-Poisson (taubin recommandé)",
    )
    ap.add_argument(
        "--smooth-iter",
        type=int,
        default=10,
        help="nombre d'itérations de lissage",
    )
    args = ap.parse_args()

    path = Path(args.input)
    if path.suffix.lower() == ".ply":
        # Relisser un maillage déjà produit.
        mesh = o3d.io.read_triangle_mesh(str(path))
        if len(mesh.triangles) == 0:
            raise SystemExit(f"[mesh] aucun triangle dans {path}")
    else:
        cloud = clean(o3d.io.read_point_cloud(str(path)), voxel=args.voxel)
        mesh = poisson_mesh(cloud, args.depth)

    if args.smooth != "none":
        print(f"[mesh] lissage {args.smooth} × {args.smooth_iter}")
        mesh = smooth_mesh(mesh, args.smooth, args.smooth_iter)
        mesh.compute_vertex_normals()

    o3d.io.write_triangle_mesh(str(args.output), mesh)
    print(f"[mesh] {len(mesh.triangles):,} triangles -> {args.output}")


if __name__ == "__main__":
    main_mesh()
