#!/usr/bin/env bash
# JARVIS hinter dem vorhandenen nginx veröffentlichen (als root):
#   http://<IP>:8923             → JARVIS-Hauptseite über die IP (eigener Port)
#   https://<IP-mit-Strichen>.sslip.io → dieselbe Seite mit HTTPS (Let's Encrypt), für Downloads, iPhone und Mikrofon
# Andere nginx-Seiten bleiben unverändert. Mehrfach ausführbar.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Bitte als root ausführen."; exit 1; }

PUBLIC_PORT="${JARVIS_PUBLIC_PORT:-8923}"
INTERNAL_PORT="${JARVIS_INTERNAL_PORT:-8924}"
PUBLIC_IP="${JARVIS_IP:-$(curl -fsS --max-time 10 https://api.ipify.org || hostname -I | awk '{print $1}')}"
DOMAIN="${JARVIS_DOMAIN:-jarvis.$(echo "$PUBLIC_IP" | tr . -).sslip.io}"   # eigene Adresse, getrennt von anderen Apps
SITE=/etc/nginx/sites-available/jarvis

command -v nginx >/dev/null || { apt-get update -qq && apt-get install -y -qq nginx >/dev/null; }

# Caddy würde um dieselben Ports streiten – abschalten, wenn nginx genutzt wird.
if systemctl list-unit-files caddy.service >/dev/null 2>&1; then
  systemctl disable --now caddy >/dev/null 2>&1 || true
fi

echo "==> nginx: Port ${PUBLIC_PORT} und ${DOMAIN}"
cat > "$SITE" <<NGINX
# JARVIS – erzeugt von /opt/jarvis/deploy/nginx.sh. Andere Seiten (z. B. tagesplan) bleiben unberührt.
map \$http_upgrade \$jarvis_connection {
    default upgrade;
    ''      close;
}

# http://${PUBLIC_IP}:${PUBLIC_PORT} → sicher weiterleiten auf https://${DOMAIN}
# (für eine nackte IP gibt es kein vertrauenswürdiges Zertifikat, Browser zeigen sonst „Nicht sicher“)
server {
    listen ${PUBLIC_PORT};
    listen [::]:${PUBLIC_PORT};
    server_name _;
    return 301 https://${DOMAIN}\$request_uri;
}

# HTTPS-Adresse für Download-Links und iPhone: ${DOMAIN}
server {
    listen 80;
    listen [::]:80;
    server_name ${DOMAIN};
    location /.well-known/acme-challenge/ { root /var/www/html; }
    include /etc/nginx/jarvis-proxy.conf;
}
NGINX
cat > /etc/nginx/jarvis-proxy.conf <<PROXY
client_max_body_size 10m;
add_header X-Frame-Options "DENY" always;
add_header Referrer-Policy "no-referrer" always;
server_tokens off;
location / {
    proxy_pass http://127.0.0.1:${INTERNAL_PORT};
    proxy_http_version 1.1;
    proxy_set_header Host \$host;
    proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto \$scheme;
    proxy_set_header Upgrade \$http_upgrade;
    proxy_set_header Connection \$jarvis_connection;
    proxy_read_timeout 360s;
    proxy_send_timeout 360s;
}
PROXY
ln -sf "$SITE" /etc/nginx/sites-enabled/jarvis
nginx -t
systemctl reload nginx

echo "==> HTTPS-Zertifikat für ${DOMAIN}"
if ! command -v certbot >/dev/null; then
  apt-get install -y -qq certbot python3-certbot-nginx >/dev/null
fi
if [ -d "/etc/letsencrypt/live/${DOMAIN}" ]; then
  certbot install --nginx --cert-name "$DOMAIN" -d "$DOMAIN" --non-interactive >/dev/null || true
  echo "Zertifikat war schon vorhanden."
else
  # Interaktiv: Let's Encrypt fragt nach Zustimmung zu den Nutzungsbedingungen – die gibst du selbst.
  certbot --nginx -d "$DOMAIN" --register-unsafely-without-email </dev/tty || \
    echo "HTTPS konnte nicht eingerichtet werden. JARVIS ist trotzdem über http://${PUBLIC_IP}:${PUBLIC_PORT} erreichbar."
fi
systemctl reload nginx

if command -v ufw >/dev/null && ufw status | grep -q "Status: active"; then
  ufw allow 80/tcp >/dev/null; ufw allow 443/tcp >/dev/null; ufw allow "${PUBLIC_PORT}/tcp" >/dev/null
fi

echo
echo "JARVIS:            https://${DOMAIN}   (http://${PUBLIC_IP}:${PUBLIC_PORT} leitet dorthin weiter)"
echo "iPhone-App:        https://${DOMAIN}/download   (HTTPS, auch für Mikrofon am Handy)"
