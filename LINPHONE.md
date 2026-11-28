# Kostenlose Internet-Anrufe: Linphone

Offizielle Downloads: https://www.linphone.org/en/download/
Kostenloser privater SIP-Dienst: https://subscribe.linphone.org/login

1. Linphone auf deinem iPhone installieren und ein kostenloses eigenes Linphone-Konto anlegen. Die App braucht Mikrofon- und Benachrichtigungsrechte. Für eingehende Push-Anrufe muss es ein Linphone-Konto sein, nicht ein beliebiger fremder SIP-Anbieter.
2. Linphone auf Windows installieren und ein zweites kostenloses Konto für JARVIS anlegen. Als Anzeigename JARVIS verwenden. Die iPhone-Adresse im Windows-Client als Kontakt speichern; den JARVIS-Kontakt auf iPhone ebenfalls JARVIS nennen.
3. Einen gewöhnlichen Internet-Testanruf zwischen beiden Apps durchführen, bevor die KI-Audioverbindung eingerichtet wird. Das iPhone testweise sperren. Internet auf beiden Seiten und die laufende PC-App sind erforderlich; kein VPN und keine Router-Portfreigabe für diesen Kontodienst.
4. In der PC-.env die eigene iPhone-SIP-Adresse setzen: JARVIS_SIP_TARGET=sip:DEIN_IPHONE_BENUTZERNAME@sip.linphone.org. Keine Kontopasswörter in den Chat oder ins JARVIS-Memory schreiben. Linphone muss auf Windows als Handler für SIP-Links eingerichtet sein.

Das Tool internet_call_owner ist im JARVIS-Projekt vorbereitet. Es startet über den dokumentierten SIP-URI-Handler der Desktop-App einen Anruf zu der fest eingetragenen Adresse. Es bestätigt nur die Übergabe, nicht Klingeln oder Annahme. Anrufe auf normale Telefonnummern werden nicht angeboten. Kein Konto oder eine Rufnummer wurde vom Agenten erstellt, keine App installiert und kein Anruf getätigt.

**Noch offen:** Audio vom Linphone-Gespräch muss an Groq-STT und Conrad angeschlossen werden; das bestehende Mikrofonprogramm ist nicht automatisch eine Telefon-Audiobrücke. Automatische Annahme eingehender JARVIS-Anrufe ist ebenfalls nicht eingerichtet. Der SIP-URI-Handler allein erledigt diese Schritte nicht. Daher ist die Funktion noch kein vollständiger KI-Telefonassistent.

Linphone bietet seinen privaten SIP-Dienst kostenlos, ohne Servicegarantie. Hintergrundeingang mit Linphone-Konten laut offizieller FAQ: https://www.linphone.org/en/faq/
Desktop-Anrufstart per URI: https://wiki.linphone.org/xwiki/wiki/public/view/Linphone/URI%20Handlers%20%28Desktop%20only%29/
