# Website mit Groq und Hintergrundaufgaben

`python main.py` startet jetzt standardmäßig den Website-Server. Öffne http://127.0.0.1:8000. Die Sprachoberfläche bleibt erhalten. Direkte PC-Sprache ist optional mit `python main.py --voice` verfügbar.

Diese Erweiterung nutzt den vorhandenen schlanken JARVIS-Agenten mit direkter Groq-Anbindung. Es wird kein lokales LLM geladen. Groq übernimmt Planung und Spracherkennung; der Free-Tarif hat Nutzungsgrenzen. `.env` benötigt einen gültigen GROQ_API_KEY.

Sage z. B. „Recherchiere in zehn Minuten aktuelle Neuigkeiten über Raspberry Pi“ oder „Prüfe jede Stunde das Wetter in Berlin“. JARVIS kann daraus eine JSON-gespeicherte Hintergrundaufgabe erstellen. Auf der Website findest du unter Hintergrundaufgaben Status, Ergebnis und eine Schaltfläche zum Entfernen. Mit „Lies mir die Ergebnisse meiner Hintergrundaufgaben vor“ lassen sich Ergebnisse auch anhören.

Die Aufgaben laufen im Serverprozess, auch wenn Browser und Mikrofon geschlossen sind. Server und Internetverbindung müssen aktiv bleiben. Bei ausgeschaltetem Server wird nichts ausgeführt. Nach einem Neustart wird eine fällige Aufgabe einmal nachgeholt; ausgefallene Wiederholungen werden nicht massenhaft abgearbeitet. Aufgaben laufen nacheinander, frühestens nach zehn Sekunden, wiederkehrend mindestens alle fünf Minuten. Maximal 50 Aufgaben; Ergebnisse auf 8000 Zeichen begrenzt. Dateien in data/tasks.json; keine Datenbank.

Unbeaufsichtigte Tools erlauben Webrecherche, Wetter, Memory-Lesen und Dateien-Lesen im JARVIS-Arbeitsordner. Appsteuerung, Dateien-Schreiben, Memory-Änderungen und das Erstellen weiterer Aufgaben werden im Hintergrund technisch gesperrt. Ein Abbruch verhindert weitere Wiederholungen; eine bereits laufende externe API-Anfrage wird dadurch nicht sofort beendet. Keine automatischen Nachrichten oder E-Mails.

Auf einem entfernten Linux-Server wirken PC-Werkzeuge auf den Server, nicht auf deinen Windows-PC. Fire TV benötigt erreichbares ADB und vorherige Freigabe. Das iPhone kann die Website nutzen und manuelle Kurzbefehle öffnen. Fernzugriff und Mikrofon im Browser benötigen HTTPS, siehe GERÄTE.md. Netzwerk und Firewall werden nicht automatisch verändert.

Für einen kleinen Server genügt für die Website zunächst `python -m pip install fastapi uvicorn httpx ddgs`. sounddevice und pyttsx3 werden nur für die optionale direkte PC-Sprachbedienung gebraucht. Stabilität unter 1 GB RAM ist noch nicht auf deinem Server geprüft. Ein automatischer Start beim Systemboot ist noch nicht eingerichtet.
