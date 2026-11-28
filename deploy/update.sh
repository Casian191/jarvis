#!/usr/bin/env bash
# JARVIS auf dem Server aktualisieren (neuester Stand von GitHub). Als root: bash /opt/jarvis/deploy/update.sh
set -euo pipefail
DIR=/opt/jarvis
[ "$(id -u)" -eq 0 ] || { echo "Bitte als root ausführen."; exit 1; }
sudo -u jarvis git -C "$DIR" pull --ff-only
sudo -u jarvis "$DIR/.venv/bin/pip" install -q -r "$DIR/requirements-server.txt"
systemctl restart jarvis
sleep 3
systemctl is-active --quiet jarvis && echo "JARVIS aktualisiert und läuft." || { echo "Start fehlgeschlagen:"; journalctl -u jarvis -n 30 --no-pager; exit 1; }
