# Android-Server steuert Windows-Laptop

Die Laptop-Verbindung ist eingebaut, aber noch nicht mit deinem Android-Gerät verbunden oder getestet. Sie ersetzt die reine Telemetriemeldung: Apps, Fenster, Medien, freigegebene Klicks/Texte, Dateiwerkzeuge, Syntaxprüfung und Herunterfahren laufen am Laptop. Screenshotanalyse verwendet den Groq-Key auf Android. Auf dem Laptop wird keine freie Shell oder beliebiger generierter Code ausgeführt.

## Android

Aktualisierte Projektdateien und .env nach ~/jarvis kopieren. In der Android-.env:

```env
JARVIS_PC_REMOTE=true
```

JARVIS_LAPTOP_TOKEN muss auf beiden Geräten identisch sein. In der PC-.env wurde ein eigener zufälliger Schlüssel vorbereitet, sofern das Feld zuvor leer war. Bei Kopieren derselben .env ist der Schlüssel bereits identisch. Nicht im Chat posten. `python main.py` starten. HTTPS und die Verbindung vom Laptop zum Android müssen vorher funktionieren; siehe HTTPS_TERMUX.md.

## Laptop

Im bestehenden Projektordner die Pakete installieren: `python -m pip install -r requirements.txt`.

In der Laptop-.env die echte Android-Serveradresse und, für unser eigenes HTTPS-Zertifikat, den Pfad zum öffentlichen Vertrauenszertifikat setzen:

```env
JARVIS_SERVER_URL=https://DEINE_ANDROID_IP:8000
JARVIS_SERVER_CA=C:/Users/casia/Desktop/test/JARVIS-Vertrauen.crt
```

Nur das öffentliche CA-Zertifikat vom Android kopieren; keine privaten Zertifikatsschlüssel. Bei öffentlich vertrauenswürdigem HTTPS kann JARVIS_SERVER_CA leer bleiben. Tailscale muss auf dem Laptop verbunden sein, wenn du die Tailscale-IP verwendest. Im gemeinsamen WLAN kann stattdessen eine lokale Android-IP verwendet werden, sofern sie im Zertifikat eingetragen ist.

START_LAPTOP_AGENT.cmd doppelklicken oder `python laptop_agent.py` starten. Auftragsabholung alle zwei Sekunden, Telemetrie ungefähr alle zehn Sekunden. Server zeigt offline, wenn seit 20 Sekunden kein Kontakt besteht. Der Agent hat nur einen festen Satz kontrollierter Tools und validiert Parameter selbst.

Die HTTPS-Website des Android-Servers auf dem Laptop öffnen, dort den normalen JARVIS-Zugangscode eingeben, Sprachgerät PC und Zielgerät PC auswählen. „Öffne Chrome“ läuft nun am Laptop, „Schau auf den Bildschirm“ fragt wie bisher nach Freigabe. Code wird im workspace des Laptops bearbeitet. Die Bestätigung für Klicks, Texte, Screenshot und Shutdown bleibt bestehen.

Der Agent muss unter dem angemeldeten Windows-Benutzer laufen. Er bedient weder den Windows-Sperrbildschirm noch meldet er dich automatisch an. Wenn der Laptop aus ist, ist auch sein Agent offline. Wake-on-LAN bleibt ein Tool auf Android; seine Funktion hängt weiterhin von der PC-Hardware ab.

Aufträge sind nur im RAM, keine Datenbank. Ein Timeout darf nicht automatisch wiederholt werden, weil eine bereits gestartete Aktion noch laufen könnte. Bei Neustart gehen wartende Aufträge verloren. Hintergrund-Recherche behält ihre bestehenden Einschränkungen.
