#!/usr/bin/env bash
# JARVIS auf dem Server aktualisieren (neuester Stand von GitHub). Als root: bash /opt/jarvis/deploy/update.sh
set -euo pipefail
DIR=/opt/jarvis
[ "$(id -u)" -eq 0 ] || { echo "Bitte als root ausführen."; exit 1; }
sudo -u jarvis git -C "$DIR" pull --ff-only
sudo -u jarvis "$DIR/.venv/bin/pip" install -q -r "$DIR/requirements-server.txt"
# Neueste iPhone-App für die Downloadseite holen (öffentliches GitHub-Release)
sudo -u jarvis mkdir -p "$DIR/data/downloads"
sudo -u jarvis curl -fsSL --max-time 120 -o "$DIR/data/downloads/JARVIS-unsigned.ipa.tmp"   https://github.com/Casian191/jarvis/releases/download/ipa-latest/JARVIS-unsigned.ipa   && sudo -u jarvis mv "$DIR/data/downloads/JARVIS-unsigned.ipa.tmp" "$DIR/data/downloads/JARVIS-unsigned.ipa"   || echo "IPA noch nicht verfügbar (GitHub-Bau abwarten)."
systemctl restart jarvis
sleep 3
systemctl is-active --quiet jarvis && echo "JARVIS aktualisiert und läuft." || { echo "Start fehlgeschlagen:"; journalctl -u jarvis -n 30 --no-pager; exit 1; }
