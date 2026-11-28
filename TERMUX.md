# JARVIS unter Termux

Den Projektordner test vom PC nach Android unter Download/test übertragen, inklusive .env. Nicht versehentlich nur .env.example übertragen. Den Ordner anschließend nach ~/jarvis kopieren; dort läuft Python im privaten Termux-Dateisystem.

```sh
termux-setup-storage
pkg update
pkg install python python-pip clang rust make pkg-config libffi openssl
mkdir -p ~/jarvis
cp -r ~/storage/downloads/test/. ~/jarvis/
cd ~/jarvis
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-android.txt
python main.py
```

Bei termux-setup-storage den Android-Speicherzugriff erlauben. Die Paketinstallation kann Bibliotheken kompilieren, insbesondere pydantic-core/lxml; das benötigt freien Speicher und vorübergehend zusätzlichen RAM. Bei einem Fehler dessen Ausgabe prüfen, bevor weitere Installationsversuche erfolgen. Nicht die Windows-requirements.txt installieren und nicht --voice nutzen. Eine sehr alte Android-/Termux-Version kann inkompatibel sein.

Startet der Server, im Browser desselben Android-Geräts http://127.0.0.1:8000 öffnen und in Einstellungen den JARVIS-Zugangscode aus .env eingeben. Daten und Aufgaben werden lokal in ~/jarvis/data gespeichert. Der Server ist zunächst nur lokal erreichbar; Zugriff vom iPhone/PC ist erst nach HTTPS-/VPN-Einrichtung möglich.

Betrieb abbrechen: Strg+C. Android kann Termux im Hintergrund beenden; die Akkuoptimierung für Termux prüfen. Ein dauerhaft eingeschalteter Server benötigt Strom. termux-wake-lock kann mit installiertem Termux:API helfen, verhindert aber nicht jede Prozessbeendigung durch Android.

Wake-on-LAN kann vom Android-Server im gleichen WLAN senden. Native Windows-Programme und Windows-Desktopsteuerung laufen dort nicht. Diese brauchen einen separaten PC-Agenten, der noch nicht als Remote-Verbindung eingerichtet ist.

RAM-Verbrauch auf Android wurde noch nicht gemessen. Nach dem Start in einer zweiten Termux-Sitzung `top` verwenden und bei Python die RES/RSS-Spalte beachten. Kompilieren während Installation und Groq-Audioanfragen können Spitzen verursachen. 1 GB RAM ist keine bestätigte stabile Konfiguration.
