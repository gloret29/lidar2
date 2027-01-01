"""Test d'envoi : la pièce fictive du firmware, relue avec la géométrie de la station."""

import os
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from lidar_host.transform import Calibration, polar_to_cartesian


def test_virtual_room(tmp_path):
    cxx = os.environ.get("CXX") or shutil.which("g++") or shutil.which("clang++")
    if not cxx:
        pytest.skip("aucun compilateur C++")
    exe = tmp_path / "scene"
    subprocess.run([*cxx.split(), "-std=c++17", "-O1", "-o", str(exe),
                    str(Path(__file__).with_name("scene_test.cpp"))], check=True)
    views = []
    for pos in "12":
        raw = subprocess.run([str(exe), pos], check=True, capture_output=True).stdout
        rho, theta, psi = np.frombuffer(raw, "<i4").reshape(-1, 3).T
        assert len(rho) == 90_000
        views.append(polar_to_cartesian(rho / 1000, theta / 100, psi / 1000, Calibration()))

    # Ramenées dans le repère de la pièce, les deux vues décrivent la même pièce.
    a = np.radians(35)
    turn = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    room = [views[0] + (1.4, 1.9, 1.2), views[1] @ turn.T + (4.7, 2.4, 1.2)]
    corner = ((3.99, 3.39, -0.01), (6.01, 5.01, 2.51))
    for p in room:
        assert np.allclose(p.min(0), (0, 0, 0), atol=0.01)
        assert np.allclose(p.max(0), (6, 5, 2.5), atol=0.01)
        table = (abs(p[:, 2] - 0.75) < 0.01) & (p[:, 0] > 1.9) & (p[:, 0] < 3.3) & (p[:, 1] > 2.9) & (p[:, 1] < 3.7)
        assert table.sum() > 100
        # Rien derrière le mur de l'angle du L.
        inside = np.all((p > np.add(corner[0], 0.03)) & (p < np.subtract(corner[1], 0.03)), axis=1)
        assert not inside.any()
