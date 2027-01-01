"""Renvoi des paquets perdus, avec la logique C++ du firmware si un compilateur est là."""

import os
import shutil
import socket
import struct
import subprocess
import threading
import time
from pathlib import Path

import numpy as np
import pytest

from lidar_host import FLAG_SCAN_END, PACKET_MAGIC
from lidar_host.receiver import CloudAccumulator, listen
from lidar_host.reliable import GIVE_UP_S, Reassembler
from lidar_host.transform import Calibration


def packet(seq, scan_id=5, end=False):
    flags = scan_id << 8 | (FLAG_SCAN_END if end else 0)
    return struct.pack("<IHHIHHQii", PACKET_MAGIC, 2, flags, seq, 0, 50, 0, 0, 0)


def test_order_restored_and_duplicates_ignored():
    r, out = Reassembler(), []
    for seq in (0, 1, 4, 3, 1, 4):
        out += r.feed(packet(seq), 0.0)
    assert out == [packet(0), packet(1)]
    _, request = r.tick(1.0)
    assert struct.unpack("<IHHIIII", request) == (0x5152444C, 5, 2, 4, 1, 2, 1)
    out += r.feed(packet(2), 1.0)
    assert out == [packet(i) for i in range(5)]
    assert r.recovered == 1


def test_missing_start_is_requested():
    r = Reassembler()
    assert r.feed(packet(3), 0.0) == []
    _, request = r.tick(1.0)
    assert struct.unpack_from("<II", request, 16) == (0, 3)


def test_lost_end_is_requested():
    r = Reassembler()
    r.feed(packet(0), 0.0)
    assert r.tick(0.5) == ([], None)
    _, request = r.tick(1.5)
    assert struct.unpack_from("<II", request, 8) == (1, 0)
    assert r.feed(packet(1, end=True), 1.6) == [packet(1, end=True)]
    assert r.done and r.tick(9.0) == ([], None)


def test_gives_up_only_when_link_is_alive():
    r = Reassembler()
    r.feed(packet(0), 0.0)
    r.feed(packet(2), 0.0)
    out, _ = r.tick(GIVE_UP_S + 2)          # silence total : on patiente
    assert out == []
    r.feed(packet(3), GIVE_UP_S + 2)
    out, _ = r.tick(GIVE_UP_S + 2)
    assert out == [packet(2), packet(3)]


def test_old_firmware_passes_through():
    r = Reassembler()
    assert r.feed(packet(8, scan_id=0), 0.0) == [packet(8, scan_id=0)]
    assert r.tick(99.0) == ([], None)


def test_new_scan_releases_previous():
    r = Reassembler()
    r.feed(packet(0), 0.0)
    r.feed(packet(2), 0.0)
    assert r.feed(packet(0, scan_id=6), 0.0) == [packet(2), packet(0, scan_id=6)]


CXX = os.environ.get("CXX", "").split() or [shutil.which("g++") or shutil.which("clang++")]


@pytest.fixture(scope="module")
def scanner(tmp_path_factory):
    if not CXX[0]:
        pytest.skip("pas de compilateur C++")
    exe = tmp_path_factory.mktemp("cpp") / "scanner_test"
    src = Path(__file__).with_name("scanner_test.cpp")
    subprocess.run([*CXX, "-std=c++17", "-O1", "-Wall", "-o", str(exe), str(src)], check=True)
    return exe


@pytest.mark.parametrize("loss,cut,capacity,dropped", [
    (0, (0, 0), 7600, 0),
    (20, (0, 0), 7600, 0),            # un paquet sur cinq perdu, renvois compris
    (0, (500, 1500), 7600, 0),        # coupure totale d'un tiers du scan
    (5, (2000, 3001), 7600, 0),       # coupure jusqu'à la fin, paquet de fin compris
    (0, (0, 1000), 7600, 0),          # début du scan perdu
    (0, (500, 1500), 300, 700),       # réserve trop petite : perte annoncée, pas de blocage
])
def test_against_firmware_logic(scanner, loss, cut, capacity, dropped):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("", 0))
        port = s.getsockname()[1]
    acc, stop = CloudAccumulator(Calibration()), threading.Event()
    thread = threading.Thread(target=listen, args=(acc, port, stop))
    thread.start()
    time.sleep(0.2)
    proc = subprocess.Popen([str(scanner), str(port), "3000", str(loss), str(cut[0]), str(cut[1]),
                             str(capacity), "1"], stdout=subprocess.DEVNULL)
    limit = time.time() + 25
    try:
        while not acc.finished and time.time() < limit:
            time.sleep(0.05)
        live = acc.finished
    finally:
        proc.kill()
        proc.wait()
        stop.set()
        thread.join()
    assert live, "fin de scan non reçue à temps"
    assert acc.points_lost == 3
    assert acc.calib.g_scan is not None
    if dropped == 0:
        assert acc.dropped == 0
        assert len(acc) == 3000 * 120
    else:
        # Le scanner simulé émet 30 fois plus vite qu'en vrai : la réserve tourne
        # encore pendant l'échange, d'où la marge d'une réserve (300).
        assert dropped <= acc.dropped <= dropped + capacity
        assert len(acc) == (3000 - acc.dropped) * 120
    assert np.isfinite(acc.snapshot()).all()
