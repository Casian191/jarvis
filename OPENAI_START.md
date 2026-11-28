# Vorerst OpenAI statt Groq

**Dashboard-Auswahl:** Unter Verbindungen kann zwischen OpenAI und Groq gewählt und mit „Übernehmen“ gespeichert werden. Die Wahl liegt ohne Schlüssel in data/ai_choice.json und gilt auch für neue Telefonanfragen. Ein bereits laufender Auftrag behält seinen Anbieter. Die Auswahl setzt voraus, dass der zugehörige API-Key in .env hinterlegt ist; Schlüssel werden nicht in der Website angezeigt. Ist eine gespeicherte Wahl vorhanden, hat sie Vorrang vor JARVIS_AI_PROVIDER in .env.

**Aktuelles Chat-/Programmiermodell:** gpt-5.4 mit mittlerem Reasoning-Aufwand. Spracherkennung und die günstigere Bildschirmprüfung bleiben separat konfiguriert. Der Nutzer wird respektvoll mit Sie/Ihnen/Ihr und Sir angesprochen. GPT-5.4 kann höhere API-Kosten und mehr Antwortzeit als das bisherige Mini-Modell verursachen. Verfügbarkeit im eigenen API-Konto ist noch nicht live geprüft. Modell-Dokumentation: https://developers.openai.com/api/docs/models/gpt-5.4

In .env OPENAI_API_KEY mit deinem echten OpenAI-API-Schlüssel füllen. Nicht im Chat posten. Die lokale .env hat für diesen Schlüssel Vorrang vor einer alten Windows-Umgebungsvariable. JARVIS_AI_PROVIDER ist auf openai gesetzt. Chat/Tools und Bildschirmprüfung verwenden gpt-4.1-mini, Spracherkennung gpt-4o-mini-transcribe. Conrad bleibt Edge-TTS. Groq bleibt optional über JARVIS_AI_PROVIDER=groq nutzbar; kein automatischer Wechsel bei Fehlern.

Dashboard und Telefonagent nach Änderung neu starten. OpenAI-API-Schlüssel löst keine Linphone-Anmeldeprobleme und ersetzt keine SIP-Zugangsdaten. Auch fehlende Telefonaufnahme wird durch Anbieterwechsel nicht automatisch repariert.

Die OpenAI-API kann nutzungsabhängige Kosten verursachen. Ein ChatGPT-Abonnement ersetzt keine API-Abrechnung. Ohne hinterlegten Schlüssel wurde nur mit simulierten Antworten getestet; kein Live-Aufruf und keine bestätigte Kontoverfügbarkeit.

Offizielle Modell-Dokumentation: https://developers.openai.com/api/docs/models/gpt-4.1-mini
Spracherkennung: https://developers.openai.com/api/docs/guides/speech-to-text
