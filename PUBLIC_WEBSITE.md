# Öffentliche JARVIS-Sprachwebsite

START_PUBLIC.cmd startet den lokalen Server falls nötig, eine getrennte Zugangsschicht und einen Cloudflare-Quick-Tunnel. Die öffentliche Adresse wird angezeigt und in data/public_url.txt gespeichert. Beim nächsten Tunnelstart ändert sie sich. PC und Tunnel müssen eingeschaltet bleiben. Quick-Tunnel ist für Tests, keine zugesicherte Verfügbarkeit.

Zum Anmelden in den Website-Einstellungen den Wert JARVIS_PUBLIC_TOKEN aus der lokalen .env verwenden. Der bisherige kurze lokale JARVIS_TOKEN wird von außen nicht akzeptiert. Der öffentliche Zugangscode wurde zufällig erzeugt; weder er noch der Groq-Key wird in einen Link geschrieben. Der Tunnel vermittelt den Websiteverkehr über Cloudflare.

Öffentliche API verlangt Authentifizierung. Automatische lokale Anmeldung wird vom öffentlichen Einstieg blockiert. Laptop-Agent-Auftragsabholung und Telemetriemeldungen sind dort nicht freigegeben. Antworten und Stimme sowie Website-Rückrufe funktionieren über den öffentlichen Einstieg; anrufartige Klingelanzeige bleibt eine Funktion der aktiven Website und ersetzt keine iPhone-Systemanrufe.

Auf dem iPhone die öffentliche HTTPS-Adresse in Safari öffnen, Einstellungen → öffentlicher Zugangscode → Verbinden. Mikrofon erlauben und JARVIS anrufen. Einmal Klingelton aktivieren, falls du Rückrufe planst. Bei geschlossenem Browser oder angehaltenem iPhone sind diese Rückrufe nicht zuverlässig.

Beenden: Im gestarteten START_PUBLIC-Fenster Strg+C. Nur von diesem Starter gestartete Hilfsprozesse werden beendet. Ein bereits zuvor laufender JARVIS-Server bleibt lokal aktiv. Die im Chat gestartete Sitzung kann über die Prozesssteuerung beendet werden; START_PUBLIC.cmd erzeugt danach eine neue Adresse.

Cloudflare-Dokumentation: https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/
