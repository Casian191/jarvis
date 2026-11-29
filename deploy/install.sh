#!/usr/bin/env bash
# JARVIS – Installation auf dem Root-Server (Ubuntu 22.04+/Debian 12+), als root ausführen:
#   curl -fsSL https://raw.githubusercontent.com/Casian191/jarvis/main/deploy/install.sh -o install.sh && bash install.sh
#
# Richtet ein: MariaDB (MySQL), JARVIS als Dienst unter eigenem Benutzer, HTTPS über Caddy,
# Firewall (nur SSH, 80, 443). Mehrfach ausführbar (aktualisiert dann nur).
# Optional vorher setzen:  JARVIS_DOMAIN=jarvis.meinedomain.de   (sonst <IP>.sslip.io, funktioniert ohne eigene Domain)
set -euo pipefail

REPO="${JARVIS_REPO:-https://github.com/Casian191/jarvis.git}"
DIR=/opt/jarvis
SERVICE_USER=jarvis
PUBLIC_PORT="${JARVIS_PUBLIC_PORT:-8923}"   # öffentlich: http://<IP>:8923
INTERNAL_PORT="${JARVIS_INTERNAL_PORT:-8924}" # nur lokal, hinter nginx

say()  { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
fail() { printf '\n\033[1;31mFehler: %s\033[0m\n' "$*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || fail "Bitte als root ausführen (sudo -i)."
. /etc/os-release
case "${ID:-}" in ubuntu|debian) ;; *) fail "Dieses Skript unterstützt Ubuntu und Debian (gefunden: ${ID:-unbekannt})." ;; esac

say "Systempakete installieren"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3 python3-venv python3-pip git curl ufw openssl mariadb-server \
    debian-keyring debian-archive-keyring apt-transport-https gnupg >/dev/null

PUBLIC_IP="$(curl -fsS --max-time 10 https://api.ipify.org || hostname -I | awk '{print $1}')"
DOMAIN="${JARVIS_DOMAIN:-jarvis.$(echo "$PUBLIC_IP" | tr . -).sslip.io}"   # eigene Adresse, getrennt von anderen Apps

USE_NGINX=0
if command -v nginx >/dev/null || systemctl is-active --quiet nginx 2>/dev/null; then
  USE_NGINX=1   # vorhandenes nginx weiterverwenden, andere Seiten bleiben unverändert
elif ! command -v caddy >/dev/null; then
  say "Caddy (automatisches HTTPS) installieren"
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | gpg --dearmor --yes -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' > /etc/apt/sources.list.d/caddy-stable.list
  apt-get update -qq && apt-get install -y -qq caddy >/dev/null
fi

say "Benutzer und Programmcode"
id "$SERVICE_USER" >/dev/null 2>&1 || useradd --system --create-home --home-dir /var/lib/jarvis --shell /usr/sbin/nologin "$SERVICE_USER"
if [ -d "$DIR/.git" ]; then
  sudo -u "$SERVICE_USER" git -C "$DIR" pull --ff-only
else
  git clone --depth 1 "$REPO" "$DIR"
fi
mkdir -p "$DIR/data" "$DIR/workspace"
chown -R "$SERVICE_USER:$SERVICE_USER" "$DIR"

say "Python-Umgebung"
PY=python3
if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
  # Ubuntu 22.04 hat Python 3.10 – JARVIS braucht 3.11+. uv lädt eine passende Version.
  curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin sh >/dev/null
  sudo -u "$SERVICE_USER" /usr/local/bin/uv python install 3.12 >/dev/null
  PY="$(sudo -u "$SERVICE_USER" /usr/local/bin/uv python find 3.12)"
fi
[ -x "$DIR/.venv/bin/python" ] || sudo -u "$SERVICE_USER" "$PY" -m venv "$DIR/.venv"
sudo -u "$SERVICE_USER" "$DIR/.venv/bin/pip" install -q --upgrade pip
sudo -u "$SERVICE_USER" "$DIR/.venv/bin/pip" install -q -r "$DIR/requirements-server.txt"

say "Datenbank (MariaDB/MySQL)"
systemctl enable --now mariadb >/dev/null
if [ ! -f "$DIR/.env" ]; then
  DBPASS="$(openssl rand -hex 24)"
  TOKEN="$(openssl rand -base64 48 | tr -dc 'A-Za-z0-9' | head -c 48)"
  mysql <<SQL
CREATE DATABASE IF NOT EXISTS jarvis CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'jarvis'@'localhost' IDENTIFIED BY '${DBPASS}';
ALTER USER 'jarvis'@'localhost' IDENTIFIED BY '${DBPASS}';
GRANT ALL PRIVILEGES ON jarvis.* TO 'jarvis'@'localhost';
FLUSH PRIVILEGES;
SQL
  GROQ=""
  if [ -r /dev/tty ]; then
    printf 'Groq-API-Key eingeben (Eingabe bleibt unsichtbar, Enter = später in %s/.env eintragen): ' "$DIR" > /dev/tty
    IFS= read -rs GROQ < /dev/tty || true
    echo > /dev/tty
  fi
  umask 077
  cat > "$DIR/.env" <<ENV
# JARVIS auf dem Root-Server – diese Datei enthält Geheimnisse, niemals weitergeben.
GROQ_API_KEY=${GROQ}
GROQ_MODEL=openai/gpt-oss-120b
JARVIS_AI_PROVIDER=groq
JARVIS_TOKEN=${TOKEN}
DATABASE_URL=mysql+pymysql://jarvis:${DBPASS}@127.0.0.1/jarvis
JARVIS_HOST=127.0.0.1
JARVIS_PORT=${INTERNAL_PORT}
JARVIS_PC_REMOTE=true
JARVIS_PHONE_AUTOSTART=false
JARVIS_SLEEP_TIMEOUT=45
ENV
  chown "$SERVICE_USER:$SERVICE_USER" "$DIR/.env"
  chmod 600 "$DIR/.env"
  NEW_TOKEN="$TOKEN"
fi

say "Dienst einrichten (startet automatisch, auch nach Neustart)"
cat > /etc/systemd/system/jarvis.service <<UNIT
[Unit]
Description=JARVIS persönlicher Assistent
After=network-online.target mariadb.service
Wants=network-online.target

[Service]
User=${SERVICE_USER}
Group=${SERVICE_USER}
WorkingDirectory=${DIR}
ExecStart=${DIR}/.venv/bin/python main.py
Restart=always
RestartSec=3
Environment=PYTHONUNBUFFERED=1
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=${DIR}/data ${DIR}/workspace
ProtectKernelTunables=true
ProtectControlGroups=true
RestrictSUIDSGID=true

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable jarvis >/dev/null
systemctl restart jarvis

if [ "$USE_NGINX" = 1 ]; then
  say "Webzugang über nginx (IP + HTTPS-Adresse)"
  JARVIS_IP="$PUBLIC_IP" JARVIS_DOMAIN="$DOMAIN" JARVIS_PUBLIC_PORT="$PUBLIC_PORT" JARVIS_INTERNAL_PORT="$INTERNAL_PORT" bash "$DIR/deploy/nginx.sh"
else
  say "HTTPS für ${DOMAIN}"
  cat > /etc/caddy/Caddyfile <<CADDY
${DOMAIN} {
    encode gzip
    header {
        Strict-Transport-Security "max-age=31536000"
        X-Frame-Options "DENY"
        Referrer-Policy "no-referrer"
        -Server
    }
    reverse_proxy 127.0.0.1:${INTERNAL_PORT}
}
CADDY
  systemctl enable caddy >/dev/null
  systemctl reload caddy 2>/dev/null || systemctl restart caddy
fi

say "Firewall"
SSH_PORT="$( (sshd -T 2>/dev/null || true) | awk '/^port /{print $2; exit}')"
if ufw status 2>/dev/null | grep -q "Status: active"; then
  ufw allow "${SSH_PORT:-22}/tcp" >/dev/null; ufw allow 80/tcp >/dev/null; ufw allow 443/tcp >/dev/null; ufw allow "${PUBLIC_PORT}/tcp" >/dev/null
  echo "Firewall war aktiv – Regeln für SSH, 80, 443 und ${PUBLIC_PORT} ergänzt."
elif [ "${JARVIS_FIREWALL:-0}" = 1 ]; then
  ufw allow "${SSH_PORT:-22}/tcp" >/dev/null; ufw allow 80/tcp >/dev/null; ufw allow 443/tcp >/dev/null; ufw allow "${PUBLIC_PORT}/tcp" >/dev/null
  ufw --force enable >/dev/null
  echo "Firewall eingeschaltet (nur SSH, 80, 443)."
else
  echo "Firewall nicht verändert (andere Dienste auf dem Server sollen nicht ausgesperrt werden)."
  echo "Einschalten bei Bedarf: JARVIS_FIREWALL=1 bash install.sh"
fi

say "Prüfen"
for _ in $(seq 1 20); do
  curl -fsS -o /dev/null http://127.0.0.1:${INTERNAL_PORT}/ && break
  sleep 1
done
if curl -fsS -o /dev/null http://127.0.0.1:${INTERNAL_PORT}/; then
  echo "JARVIS läuft."
else
  echo "JARVIS antwortet noch nicht. Protokoll ansehen: journalctl -u jarvis -n 50"
fi

cat <<DONE

==============================================================
 JARVIS ist installiert.
 JARVIS:        https://${DOMAIN}   (http://${PUBLIC_IP}:${PUBLIC_PORT} leitet weiter)
 iPhone-App:    https://${DOMAIN}/download
 Zugangscode:   ${NEW_TOKEN:-(unverändert, steht in ${DIR}/.env bei JARVIS_TOKEN)}
                → auf dem Handy/PC einmal eingeben, dann Geräte koppeln.
 Groq-Key:      ${DIR}/.env  (danach: systemctl restart jarvis)
 Protokoll:     journalctl -u jarvis -f
 Aktualisieren: bash ${DIR}/deploy/update.sh
==============================================================
DONE
