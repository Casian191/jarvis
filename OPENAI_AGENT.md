# JARVIS OpenAI-Agent

Auf Windows nutzt die Auswahl OpenAI im Dashboard jetzt das offizielle OpenAI Agents SDK.
Start: START_JARVIS.cmd. Nach Änderungen JARVIS neu starten.
Das SDK ist in requirements.txt enthalten und auf diesem PC installiert.

Der Agent plant mit dem konfigurierten OPENAI_MODEL (aktuell gpt-5.4).
JARVIS führt angeforderte Funktionen über seinen bestehenden Dispatcher aus.
Bestehende Bestätigungen, Gerätetrennung, Sprachmodus, Linphone und JSON-Gedächtnis bleiben aktiv.
Tracing ist ausgeschaltet. Kein gehosteter Sandbox-Dienst wird angelegt.
Die Funktionen werden über einen lokalen MCP-Server (jarvis_mcp.py, stdio) entdeckt
und als Aktionsanforderungen übermittelt. Der Agent stoppt nach einer Anforderung.
Der bestehende JARVIS-Dispatcher führt sie aus und liefert das echte Ergebnis
im nächsten Planungsschritt. MCP selbst behauptet keine erfolgte Ausführung.
Der Server benötigt weder öffentlichen Port noch eigene Schlüssel und startet
automatisch pro Planungsschritt. Hintergrundaufgaben bekommen nur Lesewerkzeuge.
Es werden alle bereits im JARVIS-Code registrierten Funktionen angeboten;
externe Konten oder weitere MCP-Server sind dadurch nicht automatisch verbunden.
Die Anmeldung mit ChatGPT Plus ist weiterhin nicht implementiert.
JARVIS_OPENAI_AGENT_ID in .env verweist jetzt auf den gespeicherten Website-Agenten.
Name, Instructions und Modell werden per Agents API geladen (60 Sekunden Cache).
Der API-Key muss Zugriff auf das Projekt dieses Agenten haben. Fehler beim Laden
werden angezeigt, es gibt keinen stillen Wechsel auf einen anderen Agenten.
Diese Anbindung verwendet die gespeicherte Definition im lokalen Agents SDK.
Sie startet keine OpenAI-hosted Session; auf der Website eingerichtete Hosted-Tools
und externe MCP-Verbindungen werden nicht automatisch in das lokale SDK übernommen.
Maximal acht Planungsschritte pro Anfrage, keine automatischen API-Wiederholungen im SDK.

OpenAI benötigt verfügbares API-Guthaben. Guthaben wird hier nicht gekauft.
Guthabenfehler werden im Dashboard angezeigt. Groq bleibt separat auswählbar.
Mit JARVIS_OPENAI_AGENT=false in .env lässt sich die bisherige OpenAI-Anbindung verwenden.
Auf Android bleibt die schlanke bisherige Anbindung ohne SDK-Abhängigkeiten erhalten.

Preisbeispiel GPT-5.4: 10.000 Eingabetokens und 2.000 Ausgabetokens ergeben
0,055 USD für Textverarbeitung bei 2,50 USD / 1 Mio. Eingabetokens und
15 USD / 1 Mio. Ausgabetokens. Reasoning-Ausgabe zählt ebenfalls als Ausgabe.
Spracherkennung und zusätzliche Modellschritte sind nicht in diesem Beispiel enthalten.
Aktuelle Preise: https://developers.openai.com/api/docs/models/gpt-5.4
