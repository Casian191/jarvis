# Sprechen mit oder ohne Dashboard

`python jarvis.py` oder Doppelklick auf START_JARVIS.cmd öffnet eine kleine Auswahl:

- Dashboard: öffnet das Overlay im Browser. Dort Mikrofon freigeben und sprechen. Antwort kommt über Browser-Sprachausgabe.
- Ohne Dashboard: hört direkt über das PC-Mikrofon zu und antwortet über die lokale Windows-Stimme. Kein Texteingabemodus.

Die Auswahl wird in data/startup.json gespeichert und beim nächsten Start vorgewählt. Beide Varianten verwenden dieselbe .env und dasselbe JSON-Gedächtnis. Ein gültiger Groq-Key ist nötig. JARVIS verwendet Groq direkt; beide Sprachmodi verwenden Edge-TTS mit Conrad.

Direkt starten: `python jarvis.py --dashboard` oder `python jarvis.py --voice`. Geräte prüfen: `python jarvis.py --list-audio`.

Nur eine Dashboard-Serverinstanz gleichzeitig auf Port 8000 starten. Falls bereits ein alter Server läuft, diesen im zugehörigen Terminal mit Strg+C beenden und danach die Startdatei öffnen. Im reinen PC-Sprachmodus läuft die Website und ihr Hintergrund-Scheduler nicht zusätzlich.
