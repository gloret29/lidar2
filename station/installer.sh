#!/bin/bash
# Installe ou met à jour la station lidar2 sur Debian 13, en root.
# Sans risque à relancer : les scans et la calibration ne sont jamais touchés.
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "À lancer en root."; exit 1; }
ICI=$(cd "$(dirname "$0")/.." && pwd)
PROG=/opt/lidar2 DATA=/var/lib/lidar2
DEPOT=${LIDAR_DEPOT:-https://github.com/gloret29/lidar2.git}
THREE=https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js
THREE_SHA=9274bbcec8d96168626c732b5d31c775aa8cfb7eaa0599bec0c175908a2c1ce2
export DEBIAN_FRONTEND=noninteractive LC_ALL=C.UTF-8

echo "1/5 Paquets"
apt-get update -qq
apt-get install -y -qq --no-install-recommends python3-venv git curl ca-certificates \
    libusb-1.0-0 libgl1 libegl1 libgomp1 libx11-6 >/dev/null

echo "2/5 Compte et dossiers"
id lidar >/dev/null 2>&1 || useradd -r -d "$DATA" -s /usr/sbin/nologin lidar
install -d "$PROG" "$PROG/web"
install -d -o lidar -g lidar "$DATA" "$DATA/scans" "$DATA/firmware" "$DATA/platformio"

echo "3/5 Programme (le premier passage télécharge environ 500 Mo)"
rm -rf "$PROG/host.nouveau"
cp -r "$ICI/host" "$PROG/host.nouveau"
rm -rf "$PROG/host"
mv "$PROG/host.nouveau" "$PROG/host"
install -m 644 "$ICI/station/station.py" "$PROG/"
install -m 644 "$ICI/station/web/index.html" "$PROG/web/"
if ! echo "$THREE_SHA  $PROG/web/three.min.js" | sha256sum -c --status 2>/dev/null; then
    curl -fsSL -o "$PROG/web/three.tmp" "$THREE"
    echo "$THREE_SHA  $PROG/web/three.tmp" | sha256sum -c --status || { echo "three.js : contenu inattendu"; exit 1; }
    mv "$PROG/web/three.tmp" "$PROG/web/three.min.js"
    chmod 644 "$PROG/web/three.min.js"
fi
[ -x "$PROG/venv/bin/pip" ] || python3 -m venv "$PROG/venv"
"$PROG/venv/bin/pip" install -q -e "$PROG/host"
"$PROG/venv/bin/python" -c "import open3d"
[ -f "$DATA/calibration.json" ] || install -o lidar -g lidar -m 644 "$ICI/host/calibration.json" "$DATA/"

echo "4/5 Compilation du firmware"
[ -x "$PROG/pio/bin/pip" ] || python3 -m venv "$PROG/pio"
"$PROG/pio/bin/pip" install -q platformio
[ -d "$DATA/depot" ] || setpriv --reuid=lidar --regid=lidar --init-groups env HOME="$DATA" git clone -q "$DEPOT" "$DATA/depot"

echo "5/5 Service"
install -m 644 "$ICI/station/lidar2.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable -q lidar2
systemctl restart lidar2
PORT=$(systemctl show lidar2 -p Environment | grep -oP 'LIDAR_HTTP=\K[0-9]+' || echo 80)
for _ in $(seq 20); do curl -fs -o /dev/null http://127.0.0.1:$PORT/api/etat && { echo "Prêt : http://$(hostname -I | cut -d' ' -f1):$PORT"; exit 0; }; sleep 1; done
echo "Le service ne répond pas : journalctl -u lidar2"; exit 1
