# JARVIS-Overlay: echte Daten und Sprachbedienung

Start: `python main.py`, http://127.0.0.1:8000 öffnen. Nach einer Aktualisierung Server neu starten und Strg+F5 drücken. Das HTML basiert auf deiner Vorlage. Keine Zufallsdaten oder simulierten Lastkurven. Sprachbedienung ersetzt das Texteingabefeld.

## Woher die Daten stammen

Server: echte CPU-Auslastung, RAM, Kerne, Netzwerkdurchsatz, Akku (falls vorhanden), Temperatur (falls das Betriebssystem einen Sensor liefert) über psutil. Laufzeit ist die Laufzeit des JARVIS-Prozesses. „Browser online“ beschreibt den Browser-Netzwerkstatus, keinen bewiesenen Internetzugriff des Servers. Antwortzeit und Anfragen zählen diese Browser-Sitzung. Lastkurve zeigt nur erhaltene Messwerte.

PC: Wenn der JARVIS-Server auf Windows läuft und kein eigener PC-Bericht vorhanden ist, zeigt das Overlay dieselben Host-Werte mit dem Hinweis „PC und Server sind dasselbe Gerät“. Ist der Server ein anderer Rechner, muss auf dem Windows-PC pc_reporter.py laufen. Nicht verbundene Geräte werden offline, fehlende Sensorwerte „nicht verfügbar“ dargestellt.

In der Server-.env einen eigenen zufälligen JARVIS_PC_REPORT_TOKEN setzen. Auf dem PC psutil und httpx installieren, dann in PowerShell:

```powershell
$env:JARVIS_REPORT_URL='https://DEIN_SERVER:8000'
$env:JARVIS_PC_REPORT_TOKEN='DEIN_SEPARATER_GERAETETOKEN'
python pc_reporter.py
```

Das HTTPS-Zertifikat muss auf dem PC vertrauenswürdig sein. Ein 15-Sekunden-Bericht sendet nur die ausgewählten Messwerte. Nach 90 Sekunden ohne Bericht zeigt das Overlay offline. PC-Steuerung ist dadurch noch nicht remote angebunden; dies meldet ausschließlich Telemetrie.

## iPhone 14

Safari liefert keine verlässlichen CPU-, RAM- oder Temperaturwerte. Diese Felder bleiben nicht verfügbar. Ein Apple-Kurzbefehl kann den tatsächlichen Akkustand melden:

1. Am Server separaten JARVIS_IPHONE_REPORT_TOKEN in .env setzen und neu starten.
2. In Kurzbefehle „Batteriestatus abrufen“ → Batteriestand verwenden.
3. „Inhalt von URL abrufen“: POST an `https://DEIN_SERVER:8000/api/telemetry/report`.
4. Header Authorization = `Bearer DEIN_IPHONE_GERAETETOKEN`.
5. JSON-Inhalt: device_id = iphone, battery_percent = die Variable mit dem Batteriestand (Zahl, keine Zeichenfolge).

Die Website zeigt die zuletzt übermittelten tatsächlichen Werte, solange der Bericht aktuell ist. Ohne wiederholte Meldung wird das iPhone nach 90 Sekunden offline. Kein heimlicher Zugriff auf das Handy. Einrichtung von HTTPS siehe GERÄTE.md.

## Agent

JARVIS verwendet Groq direkt. Die Sprachbedienung nutzt Edge-TTS mit Conrad.
