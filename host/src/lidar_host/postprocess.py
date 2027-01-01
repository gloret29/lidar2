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


def ghost_points(rho: np.ndarray, theta_deg: np.ndarray, psi_deg: np.ndarray) -> np.ndarray:
    """Points fantômes au bord des objets (masque).

    Quand le faisceau mord à la fois sur un objet et sur le mur derrière, le LiDAR
    donne une distance intermédiaire. Un tel point tombe entre ses deux voisins
    et ne prolonge ni la surface d'avant, ni celle d'après. Sur un plan, 1/rho
    varie presque linéairement d'un rayon à l'autre : c'est le test utilisé.
    """
    out = np.zeros(len(rho), dtype=bool)
    if len(rho) < 5:
        return out
    pas = (np.diff(theta_deg) + 180) % 360 - 180
    lie = (np.abs(pas) < 3 * np.median(np.abs(pas))) & (np.abs(np.diff(psi_deg)) < 1.0)
    suite = lie[:-3] & lie[1:-2] & lie[2:-1] & lie[3:]
    inv = 1.0 / np.maximum(rho, 1e-3)
    a2, a1, r, b1, b2 = (rho[i:len(rho) - 4 + i] for i in range(5))
    i2, i1, _, j1, j2 = (inv[i:len(rho) - 4 + i] for i in range(5))
    entre = ((a1 - r) * (r - b1) > 0) & (np.minimum(np.abs(a1 - r), np.abs(r - b1)) > 0.05)
    tol = np.maximum(0.06, 0.02 * r)
    hors = lambda v: np.abs(np.where(v > 1e-3, 1 / np.maximum(v, 1e-3), 1e3) - r) > tol
    out[2:-2] = suite & entre & hors(2 * i1 - i2) & hors(2 * j1 - j2)
    return out


# Nettoyage : rapport toléré avec les voisins, plafond en multiple de l'écart médian.
NIVEAUX = {"leger": (5.0, 12.0, 0.2), "normal": (3.0, 7.0, 0.12), "fort": (2.0, 4.0, 0.07)}


def clean_cloud(cloud: o3d.geometry.PointCloud, k: int = 12, niveau: str = "normal"):
    """Retire les points isolés.

    Un point part s'il est bien plus isolé que ses voisins, ou si ses voisins sont
    trop loin dans l'absolu (bruit dispersé, dont chaque point est le voisin d'un
    autre). Le plafond suit la densité du nuage pour garder les murs lointains.
    """
    ratio, fois, mini = NIVEAUX[niveau]
    if len(cloud.points) <= k:
        return cloud
    pts = o3d.core.Tensor(np.asarray(cloud.points, dtype=np.float32))
    nns = o3d.core.nns.NearestNeighborSearch(pts)
    nns.knn_index()
    idx, d2 = nns.knn_search(pts, k + 1)
    d = np.sqrt(d2.numpy()[:, 1:]).mean(axis=1)
    around = np.median(d[idx.numpy()[:, 1:]], axis=1)
    cap = max(fois * np.median(d), mini)
    return cloud.select_by_index(np.flatnonzero((d <= ratio * np.maximum(around, 0.005)) & (d <= cap)))


def clean_mesh(mesh: o3d.geometry.TriangleMesh, min_area: float = 0.05, tol: float = 0.005):
    """Retire les morceaux isolés de moins de `min_area` m², puis allège les surfaces.

    L'allègement garde 99 % des sommets d'origine à moins de `tol` m du résultat.
    Les trous ne sont pas bouchés : ce serait inventer des surfaces.
    """
    mesh = o3d.geometry.TriangleMesh(mesh)
    mesh.remove_duplicated_vertices()
    mesh.remove_duplicated_triangles()
    mesh.remove_degenerate_triangles()
    groupe, _, aires = mesh.cluster_connected_triangles()
    groupe, aires = np.asarray(groupe), np.asarray(aires)
    if len(aires):
        garde = aires >= min_area
        garde[np.argmax(aires)] = True
        mesh.remove_triangles_by_mask(~garde[groupe])
    mesh.remove_unreferenced_vertices()
    ref = o3d.core.Tensor(np.asarray(mesh.vertices, dtype=np.float32))
    for part in (0.1, 0.2, 0.35, 0.5, 0.7):
        m = mesh.simplify_quadric_decimation(int(len(mesh.triangles) * part))
        if not len(m.triangles):
            continue
        scene = o3d.t.geometry.RaycastingScene()
        scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(m))
        if np.percentile(scene.compute_distance(ref).numpy(), 99) <= tol:
            mesh = m
            break
    mesh.remove_degenerate_triangles()
    mesh.remove_unreferenced_vertices()
    mesh.compute_vertex_normals()
    return mesh


def main_clean() -> None:
    ap = argparse.ArgumentParser(description="Nettoie un nuage (.pcd) ou un maillage (.ply)")
    ap.add_argument("input", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--niveau", choices=tuple(NIVEAUX), default="normal")
    args = ap.parse_args()
    if args.input.suffix == ".pcd":
        src = o3d.io.read_point_cloud(str(args.input))
        brut = args.input.with_suffix(".npz")
        net = src
        if brut.exists():
            from lidar_host.calibrate import charger_brut
            b = charger_brut(brut)
            if len(b["rho"]) == len(src.points):
                net = src.select_by_index(np.flatnonzero(~ghost_points(b["rho"], b["theta"], b["psi"])))
        out = clean_cloud(net, niveau=args.niveau)
        a, b, quoi = len(src.points), len(out.points), "points"
        ok = b and o3d.io.write_point_cloud(str(args.output), out)
    else:
        src = o3d.io.read_triangle_mesh(str(args.input))
        out = clean_mesh(src)
        a, b, quoi = len(src.triangles), len(out.triangles), "faces"
        ok = b and o3d.io.write_triangle_mesh(str(args.output), out)
    if not ok:
        raise SystemExit("[clean] fichier vide ou illisible")
    print(f"[clean] {a} {quoi} -> {b}")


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
