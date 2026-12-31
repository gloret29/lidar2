"""Contrôle des STL dans leur sens d'impression : fermeture, volume, surplombs."""
import sys
from pathlib import Path
import numpy as np, trimesh

TOURNE = {'tour': ([1, 0, 0], 180), 'butee': ([1, 0, 0], 90)}
d = Path(sys.argv[1])
total = 0
for f in sorted(d.glob('*.stl')):
    m = trimesh.load(f)
    if f.stem in TOURNE:
        axe, a = TOURNE[f.stem]
        m.apply_transform(trimesh.transformations.rotation_matrix(np.radians(a), axe))
    m.apply_translation([0, 0, -m.bounds[0][2]])
    n, z = m.face_normals[:, 2], m.triangles_center[:, 2]
    pose = m.area_faces[(n < -.99) & (z < .05)].sum()
    raide = (n < -np.cos(np.radians(40))) & (z > .3)          # à moins de 40 degrés de l'horizontale
    print('%-17s fermé=%s corps=%d taille=%s volume=%.0f cm3 appui=%.0f mm2 surplombs=%.0f mm2' % (
        f.stem, m.is_watertight and m.is_winding_consistent, m.body_count, np.round(m.extents, 1),
        m.volume / 1000, pose, m.area_faces[raide].sum()))
    zs = {}
    for a, h in zip(m.area_faces[raide], z[raide]):
        zs[round(h)] = zs.get(round(h), 0) + a
    print('   surplombs par hauteur (mm: mm2) :', {k: round(v) for k, v in sorted(zs.items()) if v > 15})
