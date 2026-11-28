# JARVIS

> **Neu seit M1 (28.11.2026):** Der Server läuft jetzt mit **FastAPI + Uvicorn**. Gedächtnis, Gesprächsverlauf und Aktionsprotokoll liegen in einer **Datenbank** (`data/jarvis.db`, oder MySQL über `DATABASE_URL`). Ein altes `data/memory.json` wird beim Start automatisch übernommen und in `memory.json.migrated` umbenannt. Neue Schnittstellen: WebSocket `/ws` (erste Nachricht `{"type":"auth","token":"…","device":"iphone"}`, danach `{"type":"chat","text":"…"}`), `GET /api/actions` (Aktionsprotokoll). Gesamtplan: [PLAN.md](PLAN.md). Ein Teil der Beschreibung unten stammt noch aus V1.
>
> **Neu seit M2:** Geräte koppeln per Einmal-Code (Dashboard → Einstellungen → Geräte koppeln), Rollen `owner` / `device` / `readonly` / `agent`, Not-Aus „Stopp JARVIS“ (Sprache, Stopp-Taste oder `POST /api/stop`), freigegebene Ordner über `JARVIS_ALLOWED_DIRS`, neuer **Windows-Agent** `windows_agent.py` (WebSocket `/ws/agent`, ausgehende Verbindung, lokales Protokoll `data/agent_actions.log`). Koppeln: `python windows_agent.py --pair CODE --server https://…`, starten: `START_WINDOWS_AGENT.cmd`. Auf dem Server `JARVIS_PC_REMOTE=true` setzen.
>
> **Neu seit M3:** `voice_client.py` – „Hey JARVIS“ lokal (openWakeWord), Antwort auf demselben Gerät, Folgefragen ohne Wake Word, automatischer Schlafmodus nach `JARVIS_SLEEP_TIMEOUT` Sekunden, „JARVIS, schlafen/Ruhemodus“, Unterbrechen mit „Hey JARVIS“. Einmalig: `python voice_client.py --setup`, dann `python voice_client.py` (oder `--keyboard` für Enter statt Wake Word, `--list-mics` / `--mic` für die Mikrofonwahl).
>
> **Neu seit M4:** Dashboard-Taste **Gedächtnis**: suchen, bearbeiten, löschen, neue Einträge, Export/Import, „Jetzt sichern“. Automatische tägliche Sicherung in `data/backups` (14 Stück). „JARVIS, vergiss das“ löscht die zuletzt gespeicherte Information. API: `GET/POST /api/memory`, `POST /api/memory/delete`, `GET /api/memory/export`, `POST /api/memory/import`, `GET/POST /api/backups`.
>
> **Neu seit M7/M8:** Linphone-Telefon-Agent kann mit dem Root-Server gekoppelt werden (`python linphone_jarvis.py --pair CODE --server https://…`), „Stopp JARVIS“ und „Auflegen“ im Anruf. iPhone: Web-App (Zum Home-Bildschirm) und iOS-App in `ios/`, IPA-Bau über GitHub Actions – siehe [IPHONE.md](IPHONE.md).
>
> **Neu seit M6:** Projektarbeit – „JARVIS, überprüfe mein Minecraft-Projekt auf Fehler“: Überblick, Fehlersuche, Codesuche, Git-Status/Diff/Log, Commit (mit Bestätigung, ohne Hochladen), Tests ausführen (Gradle/npm/pytest/unittest, mit Bestätigung). Nur in Ordnern aus `JARVIS_ALLOWED_DIRS`.

**Aktueller Start:** `python main.py` startet die Sprachwebsite mit Groq und dauerhaft gespeicherten Hintergrundaufgaben. Aktuelle Anleitung: [WEBSITE.md](WEBSITE.md). Für direkte PC-Sprache ohne Browser: `python main.py --voice`, siehe [STARTEN.md](STARTEN.md).

**Erweiterung:** PC-Steuerung, Fire-TV-Anbindung über autorisiertes ADB und manuelle iPhone-14-Kurzbefehle sind jetzt enthalten. Aktuelle Einrichtung und Grenzen stehen in [GERÄTE.md](GERÄTE.md); die ursprünglichen V1-Grenzen weiter unten beziehen sich auf die erste PC-Version.

Startpunkt ist **main.py**. Läuft zunächst auf deinem Windows-PC, ohne Datenbank und ohne lokales KI-Modell. Das langfristige Gedächtnis liegt in `data/memory.json`. Groq erhält die Chatnachrichten und die gespeicherten Fakten für die Planung.

## Start

## Mit JARVIS sprechen

Auf dem PC verbindet sich die Seite automatisch und versucht sofort, den Sprachmodus zu starten. Der Zugangscode muss dort nicht mehr eingegeben werden. Diese automatische lokale Anmeldung gilt nur für localhost; Netzwerkzugriff benötigt weiterhin den Zugangscode. Browser können beim ersten Besuch Mikrofonfreigabe und einen Klick für Sprachausgabe verlangen. In diesem Fall „Sprachgespräch starten“ drücken. Das ist ein aktiver Sprachmodus in der geöffneten Seite, kein systemweiter Wake-Word-Dienst.

Nach dem Start im Webchat den Zugangscode eingeben, dann **Sprachgespräch starten** drücken und Mikrofonzugriff erlauben. JARVIS sagt „Ich bin bereit“, hört zu und sendet eine Äußerung nach ca. 1,4 Sekunden Sprechpause automatisch ab. Er liest die Antwort vor und hört anschließend wieder zu. **Gespräch beenden** schaltet das Mikrofon aus; alternativ während des Zuhörens „Gespräch beenden“ sagen. Über **Stimme testen** lässt sich die Lautsprecherausgabe prüfen.

Audiodaten werden zur Spracherkennung an Groq geschickt, im Backend nicht als Datei gespeichert. Die deutsche Antwort liest die Browser-Sprachausgabe vor. Es ist ein abwechselndes Sprachgespräch: Während der Antwort hört JARVIS nicht zu. Kein Wake Word und kein Mithören bei ausgeschaltetem Sprachmodus. Aufnahmen sind auf 30 Sekunden begrenzt. Umgebungsgeräusche können die Erkennung der Sprechpause beeinflussen.

Bei Problemen Edge oder Chrome verwenden, die Seite neu laden und Mikrofonfreigabe sowie Windows-Mikrofon-/Lautsprechereinstellungen prüfen. Localhost funktioniert am PC; am iPhone ist die in GERÄTE.md beschriebene HTTPS-Verbindung nötig. Wenn die Spracherkennung HTTP 404 liefert, läuft noch die alte Serverversion: JARVIS im Terminal beenden und mit `python main.py` neu starten.

Groq-Spracherkennung: https://console.groq.com/docs/speech-to-text

Im Projektordner:

```powershell
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
python main.py
```

In `.env` deinen Groq-Key eintragen. Danach http://127.0.0.1:8000 öffnen und den im Terminal angezeigten lokalen Zugangscode eingeben. Der Groq-Key bleibt im Python-Backend. Nicht ins Chatfeld schreiben.

Beispiele: „Welche Apps findest du?“, „Öffne Notepad“, „Öffne YouTube im Browser“, „Suche nach Minecraft“, „Merk dir, dass meine Lieblings-App YouTube ist“, „Vergiss alles“.

## Was funktioniert

- Groq plant mehrere Tool-Schritte und bekommt echte Ergebnisse zurück.
- Zentrale erweiterbare Registry mit Parameterprüfung und Aktionslimits.
- PC-App-Erkennung über Windows App Paths und ausgewählte Programme im PATH.
- App-Prozess starten, HTTP/HTTPS-Webseiten und Websuche öffnen, freien Speicher lesen.
- JSON-Gedächtnis suchen, lesen, speichern, aktualisieren und löschen; atomare Dateiablage.
- „Vergiss alles“ löscht auch sämtlichen Gesprächskontext im Server.
- Webchat, Aktionsverlauf und Gedächtnisansicht. Neuer Chat erhält das Gedächtnis.
- Optionale Browser-Spracheingabe und Sprachausgabe. Spracheingabe hängt vom Browser ab und kann dessen externen Sprachdienst verwenden.

## Grenzen der ersten Version

Keine Android-Verbindung, Accessibility, Screenshots, Maussteuerung, Mediensteuerung oder Hintergrundautomationen. Keine vorgetäuschten Gerätefähigkeiten. Nicht alle installierten Apps registrieren sich in App Paths. Browseraufrufe bestätigen nur die Übergabe; Appstarts bestätigen den erzeugten Prozess, nicht den sichtbaren Fensterzustand. Dateien löschen und Nachrichten versenden werden nicht angeboten.

Nur an localhost gebunden. Für Fernzugriff wären HTTPS und ein separates Gerätekonzept nötig. JSON-Datei und `.env` sind lokale private Dateien und sollten über Windows-Dateirechte geschützt werden. Das Gedächtnis ist nicht verschlüsselt. Secrets werden anhand typischer Bezeichnungen zurückgewiesen; diese Erkennung kann nicht beliebige Geheimnisse erkennen.

Neue Tools mit `register(...)` in main.py registrieren. LLM-Ausgaben werden niemals als Shellcode ausgeführt. Input-, Execution- und Output-Gerät sind separate Request-Felder; in V1 akzeptieren alle ausschließlich `pc`.

Tests: `python -m unittest discover -s tests -v`. Live-Groq und tatsächliche PC-Appstarts müssen mit deinem Key und deinem Gerät überprüft werden.

API-Grundlage: https://console.groq.com/docs/tool-use/overview und https://console.groq.com/docs/text-chat
