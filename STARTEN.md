# Überarbeiteter JARVIS – direkt sprechen

`python main.py` startet jetzt den Sprachassistenten direkt auf Windows: kein Browser, kein Textchat. Die alte Weboberfläche bleibt optional über `python main.py --web` verfügbar.

## Einrichtung

```powershell
python -m pip install -r requirements.txt
notepad .env
python main.py
```

In `.env` einen gültigen `GROQ_API_KEY` und `GROQ_MODEL=openai/gpt-oss-20b` eintragen. Beim letzten Verbindungstest war der konfigurierte API-Key ungültig. Der Start prüft jetzt den Key und die Modellverfügbarkeit, bevor JARVIS „bereit“ sagt. Keine separate groq_key.txt und keine Schlüsselabfrage per Mikrofon.

Das Windows-Standardmikrofon und die installierte Windows-Stimme werden verwendet. Deutsche Stimme in Windows installieren, falls keine vorhanden ist. Es werden keine Piper-Binaries oder großen Sprachmodelle automatisch heruntergeladen. Optional `JARVIS_VOICE` in .env auf einen Teil des Namens einer installierten Stimme setzen.

Nach der Begrüßung sprechen und ca. 1,4 Sekunden pausieren. JARVIS verarbeitet die Äußerung über Groq, antwortet mit der lokalen Stimme und hört anschließend wieder zu. Während der Antwort ist das Mikrofon geschlossen. „Gespräch beenden“ oder Strg+C beendet den Assistenten. „Neues Gespräch“ setzt den Gesprächskontext zurück; JSON-Gedächtnis bleibt erhalten. „Vergiss alles“ löscht Gedächtnis und Kontext.

## Mikrofon und Wake-Filter

- `python main.py --list-audio`: Audiogeräte anzeigen.
- `python main.py --mic 2`: Gerät mit ID 2 auswählen; ID durch deine tatsächliche ersetzen.
- `python main.py --wake`: nur Äußerungen beantworten, die das Wort „Jarvis“ enthalten. Das ist ein Filter nach der Cloud-Transkription, kein lokales stromsparendes Wake Word. Auch Äußerungen ohne „Jarvis“ werden in diesem Modus an Groq geschickt.
- `python main.py --device fire_tv`: Fire TV als Standardziel. Einrichtung in GERÄTE.md.

Spracherkennung sendet WAV-Audio an Groq; kein Audio wird als Datei gespeichert. Lokale Sprachausgabe benötigt keinen externen Sprachdienst. Bei leiser oder lauter Umgebung `JARVIS_MIC_THRESHOLD=350` in .env anpassen (niedriger empfindlicher). Windows muss Desktop-Apps den Mikrofonzugriff erlauben. Lange Äußerungen werden auf 30 Sekunden begrenzt. Keine gleichzeitige Unterbrechung der gesprochenen Antwort.

## PC, Programmieren und Internet

PC-Appstarts, Browseraufrufe, JSON-Gedächtnis, Fire-TV-Fernbedienung und manuelle iPhone-Kurzbefehle verwenden dieselbe Tool-Registry wie die Webversion. Webrecherche und Wetter laufen im Hintergrund. Wetter verlangt eine Stadt, statt unbemerkt die IP-Adresse an einen Standortdienst zu senden.

JARVIS kann Text- und Codedateien im Unterordner `workspace` erzeugen und lesen. Vorhandene Dateien werden nicht überschrieben. Keine freien Shell-Befehle oder Ausführung beliebigen generierten Python-Codes. Damit ist die Vorlage bewusst auf kontrollierte Tools umgestellt; ein vollständiger autonomer Code-Ausführungsagent ist diese Version nicht. Keine versteckte Import-Abhängigkeit zu jarvis_v3.py und kein --auto-Modus, der Schutzprüfungen abschaltet.

Testen: `python -m unittest discover -s tests -v`. Mikrofon und tatsächliche Sprachausgabe müssen auf deinem PC überprüft werden; automatische Tests prüfen die Logik und simulierte API-Antworten.
