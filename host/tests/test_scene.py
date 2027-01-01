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
    raw = subprocess.run([str(exe)], check=True, capture_output=True).stdout
    rho, theta, psi = np.frombuffer(raw, "<i4").reshape(-1, 3).T
    p = polar_to_cartesian(rho / 1000, theta / 100, psi / 1000, Calibration())
    assert len(p) == 90_000
    assert np.allclose(p.min(0), (-2, -1.5, -1.2), atol=0.01)
    assert np.allclose(p.max(0), (3, 2.5, 1.3), atol=0.01)
    wall = np.min(np.abs(np.hstack([p - (-2, -1.5, -1.2), p - (3, 2.5, 1.3)])), axis=1) < 0.01
    box = np.all((p > (1.19, 0.59, -1.21)) & (p < (1.81, 1.41, -0.39)), axis=1)
    assert np.all(wall | box) and box.sum() > 500
