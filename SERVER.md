# JARVIS auf dem Root-Server

Ziel: JARVIS läuft rund um die Uhr auf dem Root-Server (194.15.36.70). Dein PC, das Handy und das iPhone
verbinden sich dorthin. Der PC wird über den Windows-Agent gesteuert, wenn er eingeschaltet ist.

## 1. Installation (einmalig, ca. 5 Minuten)

Im Windows-Terminal am PC:

```powershell
ssh root@194.15.36.70
```

Dein Server-Passwort gibst du dabei selbst ein. Danach, **auf dem Server**:

```bash
curl -fsSL https://raw.githubusercontent.com/Casian191/jarvis/main/deploy/install.sh -o install.sh && bash install.sh
```

Das Skript fragt nach deinem **Groq-API-Key** (unsichtbare Eingabe; Enter = später) und zeigt am Ende:
- die **Adresse** (z. B. `https://jarvis.194-15-36-70.sslip.io` – HTTPS funktioniert ohne eigene Domain),
- den **Zugangscode** – gut aufheben.

Danach unbedingt das Server-Passwort ändern (das alte stand im Chat):

```bash
passwd
```

## 2. PC als Agent verbinden

1. Server-Adresse im Browser öffnen → Zugangscode eingeben.
2. Einstellungen → **Geräte koppeln** → Typ **Windows-PC (Agent)** → Code erzeugen.
3. Am PC im Ordner `jarvis claude`:
   ```powershell
   python windows_agent.py --pair CODE --server https://jarvis.194-15-36-70.sslip.io
   ```
4. Starten: Doppelklick auf `START_WINDOWS_AGENT.cmd` (oder `python windows_agent.py`).
5. In der `.env` **am PC** die Projektordner freigeben: `JARVIS_ALLOWED_DIRS=C:\Pfad\zum\Projekt`

## 3. Sprache am PC/Laptop mit „Hey JARVIS“

Code erzeugen (Typ **Laptop**, Rechte **Benutzen**), dann:

```powershell
python voice_client.py --pair CODE --server https://jarvis.194-15-36-70.sslip.io
python voice_client.py
```

## 4. Telefon über Linphone

Code erzeugen (Typ **iPhone**, Rechte **Benutzen**), dann am PC:

```powershell
python linphone_jarvis.py --pair CODE --server https://jarvis.194-15-36-70.sslip.io
python linphone_jarvis.py --ask-password
```

## 5. Handy und iPhone

Adresse im Browser öffnen → „Zum Home-Bildschirm“ → Einstellungen → Geräte koppeln → Code eingeben.
iPhone-App (IPA): siehe [IPHONE.md](IPHONE.md).

## Wartung

| Aufgabe | Befehl (auf dem Server) |
|---|---|
| Status | `systemctl status jarvis` |
| Protokoll live | `journalctl -u jarvis -f` |
| Neu starten (z. B. nach `.env`-Änderung) | `systemctl restart jarvis` |
| Aktualisieren | `bash /opt/jarvis/deploy/update.sh` |
| Groq-Key ändern | `nano /opt/jarvis/.env` → danach neu starten |

Sicherungen: täglich automatisch in `/opt/jarvis/data/backups`.

## Optional: Zugang für Claude per SSH-Schlüssel

Wenn ich (Claude) Updates selbst einspielen soll – am PC:

```powershell
ssh-keygen -t ed25519 -f "$env:USERPROFILE\.ssh\jarvis_root" -C "jarvis-root"
Get-Content "$env:USERPROFILE\.ssh\jarvis_root.pub" | ssh root@194.15.36.70 "mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"
```

## Was der Server tut – und was nicht
- Läuft unter eigenem Benutzer `jarvis`, nur über HTTPS erreichbar; Firewall lässt nur SSH, 80 und 443 durch.
- Datenbank (MariaDB/MySQL) ist nur lokal auf dem Server erreichbar.
- Der Server steuert **keine** Programme selbst – PC-Aktionen gehen nur an den gekoppelten Windows-Agent.
- Ist der PC aus, laufen Chat, Gedächtnis, Wetter, Websuche und Aufgaben weiter; PC-Befehle melden „PC offline“.
