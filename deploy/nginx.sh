#!/usr/bin/env bash
# JARVIS hinter dem vorhandenen nginx veröffentlichen (als root):
#   http://<IP>                  → JARVIS direkt über die IP
#   https://<IP-mit-Strichen>.sslip.io → dieselbe Seite mit HTTPS (Let's Encrypt), für Downloads, iPhone und Mikrofon
# Andere nginx-Seiten bleiben unverändert. Mehrfach ausführbar.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Bitte als root ausführen."; exit 1; }

PUBLIC_IP="${JARVIS_IP:-$(curl -fsS --max-time 10 https://api.ipify.org || hostname -I | awk '{print $1}')}"
DOMAIN="${JARVIS_DOMAIN:-$(echo "$PUBLIC_IP" | tr . -).sslip.io}"
SITE=/etc/nginx/sites-available/jarvis

command -v nginx >/dev/null || { apt-get update -qq && apt-get install -y -qq nginx >/dev/null; }

# Caddy würde um dieselben Ports streiten – abschalten, wenn nginx genutzt wird.
if systemctl list-unit-files caddy.service >/dev/null 2>&1; then
  systemctl disable --now caddy >/dev/null 2>&1 || true
fi

echo "==> nginx-Seite für ${PUBLIC_IP} und ${DOMAIN}"
cat > "$SITE" <<NGINX
# JARVIS – erzeugt von /opt/jarvis/deploy/nginx.sh
map \$http_upgrade \$jarvis_connection {
    default upgrade;
    ''      close;
}

server {
    listen 80;
    listen [::]:80;
    server_name ${PUBLIC_IP} ${DOMAIN};

    client_max_body_size 10m;
    add_header X-Frame-Options "DENY" always;
    add_header Referrer-Policy "no-referrer" always;
    server_tokens off;

    location /.well-known/acme-challenge/ { root /var/www/html; }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection \$jarvis_connection;
        proxy_read_timeout 360s;
        proxy_send_timeout 360s;
    }
}
NGINX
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
    echo "HTTPS konnte nicht eingerichtet werden. JARVIS ist trotzdem über http://${PUBLIC_IP} erreichbar."
fi
systemctl reload nginx

if command -v ufw >/dev/null && ufw status | grep -q "Status: active"; then
  ufw allow 80/tcp >/dev/null; ufw allow 443/tcp >/dev/null
fi

echo
echo "JARVIS über IP:    http://${PUBLIC_IP}"
echo "JARVIS mit HTTPS:  https://${DOMAIN}   (für Handy, iPhone-App, Mikrofon und Download-Links)"
