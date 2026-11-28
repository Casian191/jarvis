# HTTPS auf dem Android-JARVIS-Server

Vorbereitet ist ein eigener HTTPS-Start mit privater Zertifizierungsstelle. Keine gekaufte Domain nötig. Die Einrichtung muss in Termux auf deinem Android erfolgen; der Agent hat derzeit keinen direkten Zugriff auf dieses Gerät.

1. Tailscale auf Android und iPhone installieren, mit demselben Account verbinden. Android-Tailscale-IP ablesen. Termux darf in Tailscale nicht vom VPN ausgeschlossen sein.
2. Aktualisierte Projektdateien vom PC nach ~/jarvis auf Android übertragen.
3. In Termux:

```sh
cd ~/jarvis
pkg install openssl
python HTTPS_ANDROID.py DEINE_TAILSCALE_IP
```

Optional für Zugriff über die WLAN-IP: `python HTTPS_ANDROID.py DEINE_TAILSCALE_IP --lan-ip DEINE_ANDROID_WLAN_IP`.

Der Helfer erstellt die Zertifikate und stellt .env auf HTTPS um. Nur JARVIS-Vertrauen.crt aus Android-Downloads auf das iPhone übertragen. Die privaten .key-Dateien bleiben in ~/jarvis/certs. Keine Schlüssel oder Passwörter im Chat senden. Die CA erlaubt das Vertrauen in von ihr signierte Zertifikate und sollte nur auf deinen eigenen Geräten installiert werden.

4. Am iPhone die Zertifikatsdatei öffnen und das Profil unter Einstellungen → Allgemein → VPN und Geräteverwaltung installieren. Danach unter Allgemein → Info → Zertifikatsvertrauenseinstellungen das volle Vertrauen für JARVIS Private CA aktivieren. Je nach iOS-Version können Bezeichnungen abweichen.
5. Alten JARVIS-Prozess mit Strg+C beenden. Virtuelle Umgebung aktivieren und neu starten:

```sh
. .venv/bin/activate
python main.py
```

6. Auf dem iPhone bei aktivem Tailscale `https://DEINE_TAILSCALE_IP:8000` öffnen. Zugangscode in den Website-Einstellungen eintragen, dann Sprachgespräch starten und Mikrofon freigeben. Ein bloßes Wegklicken einer Zertifikatswarnung ersetzt das Einrichten des Vertrauens nicht.

Serverzertifikat gilt 90 Tage, CA 365 Tage. Mit demselben Befehl kann das Serverzertifikat erneuert werden; die vorhandene CA bleibt erhalten. Nach Erneuerung JARVIS neu starten. Nach Ablauf der CA müssen die CA und das Vertrauen auf den Clients neu eingerichtet werden.

Der HTTPS-Server lauscht auf allen Netzwerkschnittstellen; die Authentifizierung bleibt aktiv, automatische lokale Anmeldung wird ausgeschaltet. Keine Router-Portfreigabe nötig für Tailscale. Wenn Android unter Tailscale eingehende Verbindungen nicht zustellt, erst Tailscale-Verbindung, Geräteschlaf und App-Ausschlüsse prüfen. Kein Test auf dem Android/iPhone wurde bislang durchgeführt.
