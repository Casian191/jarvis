# JARVIS auf dem iPhone

Es gibt zwei Wege. **Weg A funktioniert sofort**, Weg B ist eine echte App (IPA).
Beide brauchen einen JARVIS-Server mit **HTTPS**, z. B. den Root-Server (M5). iOS erlaubt das Mikrofon nur über HTTPS.

## Weg A – Web-App (ohne Apple-Konto, ohne Signatur)

1. Auf dem iPhone in **Safari** die Adresse des JARVIS-Servers öffnen.
2. Teilen-Symbol → **„Zum Home-Bildschirm“**. Jetzt gibt es ein JARVIS-Symbol wie bei einer App.
3. JARVIS öffnen → Einstellungen → **Geräte koppeln** → unten den Code eingeben, den du am PC-Dashboard erzeugt hast
   (Typ „iPhone“, Rechte „Benutzen“). Das iPhone bleibt danach angemeldet.
4. „Sprachmodus starten“ drücken und Mikrofon erlauben.

## Weg B – iPhone-App als IPA (über GitHub)

Die App zeigt die JARVIS-Oberfläche deines Servers, gibt das Mikrofon nur für deinen Server frei und bringt
den Siri-Befehl **„Hey Siri, JARVIS fragen“** mit (öffnet JARVIS direkt im Sprachmodus).

### IPA bauen
1. Projekt in ein **privates** GitHub-Repository hochladen (`.env`, Daten und Backups werden durch `.gitignore` nicht hochgeladen).
2. Auf GitHub: **Actions** → „iOS-App (IPA)“ → **Run workflow**. Der Bau läuft auf einem Mac von GitHub (ca. 5–10 Minuten).
3. Im fertigen Lauf unter **Artifacts** die Datei **JARVIS-ipa** herunterladen und entpacken → `JARVIS-unsigned.ipa`.

### IPA aufs iPhone bringen
Apple verlangt eine Signatur. Möglichkeiten:

| Weg | Kosten | Haltbarkeit |
|---|---|---|
| **Sideloadly** (Windows) oder **AltStore** mit kostenloser Apple-ID | kostenlos | App läuft **7 Tage**, dann neu installieren |
| Apple-Developer-Konto | 99 € / Jahr | 1 Jahr, auch TestFlight möglich |

Mit Sideloadly: iPhone per Kabel anschließen, `JARVIS-unsigned.ipa` hineinziehen, Apple-ID eingeben (das machst du selbst),
dann am iPhone unter *Einstellungen → Allgemein → VPN & Geräteverwaltung* dem Entwickler vertrauen.
Bei iOS 16+ zusätzlich *Einstellungen → Datenschutz & Sicherheit → Entwicklermodus* einschalten.

### Erster Start
Server-Adresse eingeben (`https://…`) → in JARVIS unter Einstellungen → Geräte koppeln den Code eintragen.
Das Zahnrad oben rechts ändert die Server-Adresse.

## Grenzen von iOS (ehrlich)
- Kein dauerhaftes „Hey JARVIS“ im Hintergrund – das erlaubt Apple keiner App. Ersatz: **„Hey Siri, JARVIS fragen“**.
- Die App kann andere Apps oder iPhone-Einstellungen nicht fernsteuern; dafür gibt es die iPhone-**Kurzbefehle** (`IPHONE_SHORTCUTS`).
- Den Bau der IPA kann man nur auf einem Mac bzw. über GitHub Actions ausführen, nicht unter Windows.
