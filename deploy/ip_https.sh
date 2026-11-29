#!/usr/bin/env bash
# HTTPS direkt auf der IP:  https://<IP>:8923  (als root ausführen)
# - Let's Encrypt stellt IP-Zertifikate nur kurzlebig aus (~6 Tage) → tägliche automatische Erneuerung.
# - Eigenes, aktuelles certbot in /opt/certbot-ip und eigener Ordner /etc/letsencrypt-ip:
#   das System-certbot und die Zertifikate anderer Seiten (z. B. tagesplan) bleiben unberührt.
# - Die Prüfung läuft über den vorhandenen Ordner /var/www/html/.well-known/acme-challenge auf Port 80.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Bitte als root ausführen."; exit 1; }

IP="${JARVIS_IP:-$(curl -fsS --max-time 10 https://api.ipify.org)}"
VENV=/opt/certbot-ip
CONF=/etc/letsencrypt-ip
NAME=jarvis-ip

echo "==> Aktuelles certbot (getrennt vom System-certbot)"
[ -x "$VENV/bin/certbot" ] || python3 -m venv "$VENV"
"$VENV/bin/pip" install -q --upgrade pip certbot
"$VENV/bin/certbot" --version
if ! "$VENV/bin/certbot" --help all 2>/dev/null | grep -q -- '--ip-address'; then
  echo "Diese certbot-Version kann noch keine IP-Zertifikate. Nichts verändert."
  exit 1
fi

mkdir -p /var/www/html/.well-known/acme-challenge
echo "==> IP-Zertifikat für ${IP}"
if [ ! -d "$CONF/live/$NAME" ]; then
  # Beim ersten Mal fragt Let's Encrypt nach Zustimmung zu den Nutzungsbedingungen – die gibst du selbst.
  "$VENV/bin/certbot" certonly --webroot -w /var/www/html --ip-address "$IP" --preferred-profile shortlived \
    --cert-name "$NAME" --config-dir "$CONF" --work-dir /var/lib/letsencrypt-ip --logs-dir /var/log/letsencrypt-ip \
    --register-unsafely-without-email </dev/tty
fi
[ -f "$CONF/live/$NAME/fullchain.pem" ] || { echo "Kein Zertifikat erhalten."; exit 1; }

echo "==> Tägliche Erneuerung"
cat > /etc/systemd/system/jarvis-ip-cert.service <<UNIT
[Unit]
Description=JARVIS IP-Zertifikat erneuern
[Service]
Type=oneshot
ExecStart=${VENV}/bin/certbot renew --config-dir ${CONF} --work-dir /var/lib/letsencrypt-ip --logs-dir /var/log/letsencrypt-ip --deploy-hook "systemctl reload nginx"
UNIT
cat > /etc/systemd/system/jarvis-ip-cert.timer <<UNIT
[Unit]
Description=JARVIS IP-Zertifikat zweimal täglich prüfen
[Timer]
OnCalendar=*-*-* 03,15:17:00
RandomizedDelaySec=1800
Persistent=true
[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
systemctl enable --now jarvis-ip-cert.timer >/dev/null

echo "==> nginx auf HTTPS für Port 8923 umstellen"
JARVIS_IP="$IP" bash /opt/jarvis/deploy/nginx.sh
echo
echo "JARVIS mit HTTPS über die IP:  https://${IP}:${JARVIS_PUBLIC_PORT:-8923}"
