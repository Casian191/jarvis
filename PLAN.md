# JARVIS – Entwicklungsplan (Phase 2)

Stand: 28.11.2026 · Grundlage: Bestandsaufnahme der Kopie in `Desktop\jarvis claude`
(Original-Sicherung `JARVIS_V1_Sicherung_20261010_125148` bleibt unverändert).

## Zielarchitektur

```
            ┌──────────── Root-Server (24/7) ─────────────────────┐
iPhone  ────┤  JARVIS-Zentrale                                     │
(Web-App /  │  · FastAPI + WebSocket (HTTPS über Caddy)            │
 IPA)       │  · MySQL/MariaDB: Gedächtnis, Gespräche, Geräte,     │
Android ────┤    Rechte, Aktionsprotokoll                          │
Laptop  ────┤  · Groq (Chat, Whisper, Vision)                      │
Website ────┤  · Edge-TTS-Stimme · Wetter · Websuche · Aufgaben    │
            └──────────────▲───────────────────────────────────────┘
                           │ Tailscale (verschlüsselt, kein offener Port zu Hause)
              ┌────────────┴────────────┐
              │ Windows-Agent (Heim-PC) │  Programme, Dateien, Git, Tests,
              │ + lokales „Hey JARVIS“  │  Bildschirm – nur freigegebene Ordner,
              └─────────────────────────┘  Bestätigung für riskante Aktionen
```

Grundsätze:
- **Antwort auf dem Gerät, von dem die Frage kommt**: jedes Gerät hält eine WebSocket-Verbindung; der Server schickt Text + Audio an genau diese Verbindung.
- **PC aus ⇒ Rest läuft weiter**: Chat, Gedächtnis, Wetter, Aufgaben laufen auf dem Server. PC-Tools melden „PC offline“, Wake-on-LAN bleibt möglich (über einen Knoten im Heimnetz, z. B. Laptop/Raspberry Pi/Tailscale-Subnet).
- **Bestehender Code bleibt Basis**: Tool-Registry, Bestätigungslogik, `pc_tools`, `desktop_tools`, `devices`, `telemetry`, `speech_output`, `ai_provider`, Dashboard-Design werden weiterverwendet und nur umgehängt.
- **Lokaler Betrieb bleibt möglich**: Datenbank-Schicht unterstützt SQLite (lokal/Test) und MySQL (Server) über dieselbe Schnittstelle.

## Meilensteine

Jeder Meilenstein endet mit: Tests grün, kurze Testanleitung, Sicherung vor größeren Änderungen.

### M0 – Sicherheit & Aufräumen (zuerst, klein)
- [ ] (Du) Neuen Groq-Key erstellen, Google-Passwort ändern falls identisch.
- [ ] `Migration.json` aus dem Projekt entfernen (nach deinem OK), in `.gitignore` aufnehmen.
- [ ] Neuen starken `JARVIS_TOKEN` erzeugen (≥ 32 Zeichen).
- [ ] Standard-KI-Anbieter im Code auf **Groq** stellen; OpenAI nur noch optional.
- [ ] Tests von echter `.env` entkoppeln (die 2 fehlschlagenden Tests reparieren).
- [ ] Doppelordner `Ausgetauschte_Dateien` in ein Archiv verschieben (nicht löschen).
- [ ] Git installieren, Repository anlegen (privat), `.env`/`data/` ausschließen.

### M1 – Neues Fundament: FastAPI, WebSocket, Datenbank
- [x] `web_runtime.py`-Routen 1:1 nach FastAPI übertragen (gleiche URLs ⇒ Dashboard läuft weiter). `web_runtime.py` bleibt für Android/Termux und `public_gateway.py`.
- [x] WebSocket `/ws` pro Gerät: Chat mit Antwort an das fragende Gerät, Ping. (Audio-Antworten und Bestätigungsdialoge über WS folgen in M3; das Dashboard nutzt vorerst weiter HTTP.)
- [x] Datenbank-Schicht (SQLAlchemy): Tabellen `memories`, `messages`, `action_log`, `devices` (für M2), `settings`. SQLite lokal, MySQL über `DATABASE_URL`.
- [x] Migration: `data/memory.json` → Datenbank (automatisch beim Start). Hintergrundaufgaben bleiben vorerst in `data/tasks.json`.
- [x] Globale Chat-Sperre durch Sperre pro Sitzung ersetzt.
- [x] Gesprächsverlauf bleibt nach Neustart erhalten.

### M2 – Geräte, Rechte, Windows-Agent
- [x] Geräte-Registrierung mit eigenem Token pro Gerät (Einmal-Code, 10 Min., einmal gültig, Fehlversuchs-Sperre; Tokens nur als Hash gespeichert).
- [x] Rollen: `owner` (alles), `device` (Chat, Sprache), `readonly` (nur ansehen), `agent` (nur Agent-Verbindung).
- [x] Windows-Agent `windows_agent.py`: WebSocket statt Polling, verbindet sich ausgehend (HTTPS oder Tailscale). `laptop_agent.py` bleibt kompatibel.
- [x] Freigegebene Ordner über `JARVIS_ALLOWED_DIRS`; Schlüssel-/Datenbankdateien und versteckte Dateien gesperrt.
- [x] Jede Aktion ins `action_log` (Server) und `data/agent_actions.log` (PC).
- [x] **„Stopp JARVIS“**: bricht Planungen, offene Bestätigungen, Agent-Aufträge und einen von JARVIS geplanten Shutdown ab. Eine bereits laufende Einzelaktion am PC (z. B. Text einfügen) läuft noch zu Ende.

### M3 – Sprache: „Hey JARVIS“, Schlafmodus, Unterbrechen
- [x] Lokales Wake Word mit **openWakeWord** („hey_jarvis“) im neuen `voice_client.py` (PC, Laptop). Kein Audio verlässt das Gerät vor dem Wake Word.
- [x] Ablauf: Wake Word → Bestätigungston → Aufnahme → Groq-Whisper → Antwort → Sprachausgabe auf demselben Gerät.
- [x] Schlafmodus: `JARVIS_SLEEP_TIMEOUT` (Standard 45 s), „JARVIS, schlafen“, „JARVIS, Ruhemodus“, „Gute Nacht JARVIS“.
- [x] Unterbrechen: „Hey JARVIS“ während der Antwort stoppt die Wiedergabe.
- [x] Browser/Handy: Sprachmodus bei geöffneter Seite; im Ruhemodus wird das Mikrofon abgeschaltet (kein Audio mehr an den Server).
- [ ] Live-Test mit echtem Mikrofon (braucht neuen Groq-Key).

### M4 – Gedächtnis-Verwaltung
- [x] Dashboard-Seite „Gedächtnis“: Liste, Suche, Bearbeiten, Löschen, Kategorien, neue Einträge.
- [x] „JARVIS, vergiss das“ löscht den zuletzt in diesem Gespräch gespeicherten Eintrag (sonst fragt JARVIS nach).
- [x] Tägliches Backup als JSON (SQLite und MySQL) plus SQLite-Dateikopie, 14 Stück; Export/Import (Import lehnt Geheimnisse ab).

### M5 – Root-Server einrichten
- [x] Installationsskript `deploy/install.sh`: Python, MariaDB/MySQL, Caddy (automatisches HTTPS über sslip.io oder eigene Domain), systemd-Dienst unter eigenem Benutzer. Anleitung: [SERVER.md](SERVER.md).
- [x] Firewall: nur SSH/80/443; Datenbank nur lokal.
- [ ] Ausführen auf 194.15.36.70 (du per SSH, oder ich nach Schlüssel-Einrichtung).
- [ ] Anmeldung an der Website mit Passwort + Gerätekopplung; Rate-Limits (bestehender `public_gateway` als Vorlage).

### M6 – Autonomes Arbeiten an Projekten
- [x] `project_tools.py`: `project_overview`, `project_find_errors` (Python-Syntax), `search_code`, `git_status/diff/log`, `git_commit` (Bestätigung, kein push), `run_tests` (Gradle/npm/pytest/unittest, Bestätigung, 5 Min., ohne Geheimnisse in der Umgebung). Sicherung vor Änderungen über `edit_file`.
- [x] JARVIS plant mehrstufig (Überblick → Fehler → Lesen → Erklären → Ändern → Testen → Bericht); Tests und Commits warten auf Bestätigung. Funktioniert lokal und über den Windows-Agent.
- [ ] Live-Test mit einem echten Projekt (braucht neuen Groq-Key und `JARVIS_ALLOWED_DIRS`).

### M7 – Telefonie
- [x] `linphone_jarvis.py` läuft auf dem PC und kann jetzt mit dem Root-Server gekoppelt werden (`--pair CODE --server …`); lokal funktioniert er weiter wie bisher.
- [x] Im Anruf: „Stopp JARVIS“ (Not-Aus), „Auflegen“, „JARVIS, Ruhemodus“. Telefonstatus wird an den Server gemeldet (`/api/phone/status`).
- [x] „Ruf mich über Linphone an“ (`internet_call_owner`) läuft auf dem Server über den Windows-Agent.
- [ ] Server-Variante ohne PC: SIP-Konto direkt auf dem Root-Server (Linux-fähige SIP-Bibliothek) – später.
- [ ] Live-Anruf testen (braucht neuen Groq-Key).
- [ ] Echte Telefonnummer nur über einen SIP-Anbieter möglich (meist wenige € pro Monat) – optional.

### M8 – iPhone
- [x] Website als **Web-App** auf dem Homescreen (Manifest, Icons, Service Worker ohne Zwischenspeicher, iPhone-Meta-Tags, Kopplung bleibt gespeichert).
- [x] iOS-App in `ios/` (SwiftUI + WebView, Mikrofon nur für den eigenen Server, Siri „JARVIS fragen“, `jarvis://`), Workflow `.github/workflows/ios.yml` baut die **IPA**. Anleitung: [IPHONE.md](IPHONE.md).
- [ ] Erster echter Bau auf GitHub (braucht privates Repository) und Test auf dem iPhone 14.
- [ ] Signatur: kostenlose Apple-ID (App läuft 7 Tage, dann neu installieren, z. B. mit Sideloadly/AltStore) oder Apple-Entwicklerkonto (99 €/Jahr).
- Grenze: iOS erlaubt kein dauerhaftes Mithören – „Hey JARVIS“ auf dem iPhone nur über Siri-Kurzbefehl.

### M9 – Smart Home & weitere Geräte
- [ ] Smart Plugs über lokale API (je nach Marke, z. B. Shelly/Tasmota) oder Home Assistant.
- [ ] Fire TV / Quest (vorhanden) an den neuen Agent anbinden.
- [ ] Optional Raspberry Pi als Heimnetz-Knoten (Wake-on-LAN, Sprachknoten).

### M10 – Dokumentation (laufend)
- [ ] README.md, requirements.txt, .env.example, ARCHITEKTUR.md, INSTALLATION.md, START.md, DATEIEN.md aktualisieren.

## Reihenfolge & Aufwand (grob)

| Schritt | Ergebnis für dich |
|---|---|
| M0 | JARVIS funktioniert wieder lokal, sicher, in Git |
| M1 + M2 | Zentrale mit Datenbank, PC per Agent steuerbar |
| M5 | JARVIS läuft auf dem Root-Server, PC verbunden |
| M3 | „Hey JARVIS“ am PC/Laptop |
| M4 | Gedächtnis voll verwaltbar |
| M8 | JARVIS auf dem iPhone |
| M6, M7, M9 | Projekte, Telefon, Smart Home |

## Offene Fragen
1. Root-Server: Betriebssystem (z. B. Ubuntu 24.04)? Anbieter? Eigene Domain?
2. Welche Smart Plugs hast du (Marke/Modell)?
3. iPhone: kostenlose Apple-ID (7-Tage-Neuinstallation) oder Entwicklerkonto?
4. Welche Ordner auf dem PC darf JARVIS bearbeiten (z. B. Minecraft-Projekt)?
