# PC, Fire TV und iPhone 14

`main.py` bleibt der Einstieg. Gedächtnis weiterhin als JSON, ohne Datenbank. Nach Änderungen JARVIS neu starten.

## Fire TV einrichten

1. Android SDK Platform Tools von https://developer.android.com/tools/releases/platform-tools herunterladen, entpacken und den Ordner mit adb.exe zum Windows-PATH hinzufügen.
2. Fire TV: Einstellungen → Mein Fire TV → Entwickleroptionen → ADB-Debugging aktivieren. Je nach Version zuerst unter „Über“ den Gerätenamen siebenmal auswählen.
3. PC und Fire TV in dasselbe private Netzwerk bringen. Fire-TV-IP unter „Über → Netzwerk“ ablesen.
4. Im Terminal `adb connect DEINE_TV_IP:5555` ausführen und die Freigabe auf dem Fernseher bestätigen. Dann `adb devices` ausführen.
5. In `.env` ergänzen: `FIRE_TV_SERIAL=DEINE_TV_IP:5555` (exakt die Kennung aus adb devices). JARVIS neu starten.

Im Webchat Fire TV auswählen. Beispiele: „Welche Apps sind auf meinem Fernseher?“, „Öffne YouTube auf Fire TV“, „Pause auf dem Fernseher“, „Drücke Home“. Apps werden anhand ihrer installierten Package-Namen gefunden. Keine Netzwerksuche oder automatische Freigabe. Ein nicht erreichbares oder nicht autorisiertes Gerät wird als offline angezeigt.

Lautstärketasten funktionieren je nach Fire-TV-/TV-/HDMI-Konfiguration unterschiedlich. Einschalten des Fernsehers, HDMI-CEC, Screenshots und freie Bildschirmnavigation sind nicht implementiert. Fernbedienungstasten melden die Übergabe, nicht einen überprüften Bildschirminhalt.

Amazon-Dokumentation: https://developer.amazon.com/docs/fire-tv/connecting-adb-to-device.html

## iPhone 14: Kurzbefehle

Das iPhone wird nicht heimlich vom PC aus bedient. Unterstützt sind Links zu von dir angelegten Kurzbefehlen, die du am iPhone selbst öffnest.

1. In Apples Kurzbefehle-App einen Kurzbefehl namens „YouTube öffnen“ erstellen, Aktion „App öffnen“ → YouTube auswählen.
2. Auf dem PC in `.env` ergänzen: `IPHONE_SHORTCUTS=YouTube öffnen`. Mehrere vorhandene Kurzbefehle durch Kommas trennen. Diese Liste ist eine Freigabe, kein Nachweis, dass die Kurzbefehle auf dem Handy existieren.
3. JARVIS neu starten. iPhone als Ziel auswählen und „Erstelle den Link für meinen Kurzbefehl YouTube öffnen“ sagen.
4. Den erzeugten Link auf dem iPhone öffnen. Am PC startet er keine iPhone-App. Ausführung und Erfolg können vom Backend nicht überprüft werden.

Apple-Dokumentation: https://support.apple.com/en-au/guide/shortcuts/apd624386f42/ios

## Webchat vom iPhone erreichen

Standardmäßig bleibt der Server nur am PC erreichbar. Für Zugriff vom iPhone benötigt der PC HTTPS mit einem auf dem iPhone vertrauenswürdigen Zertifikat für seinen Hostnamen/IP.

In `.env` `JARVIS_HOST=0.0.0.0`, `JARVIS_SSL_CERT=C:/Pfad/server.crt` und `JARVIS_SSL_KEY=C:/Pfad/server.key` setzen. Den festen `JARVIS_TOKEN` mit mindestens 32 zufälligen Zeichen setzen. Nur im privaten Netzwerk TCP-Port 8000 in der Windows-Firewall zulassen. Danach in Safari `https://DEIN_PC_HOSTNAME:8000` öffnen und den Zugangscode eingeben. Keine Router-Portfreigabe nötig. Zertifikat und Firewall müssen zu deinem Netzwerk eingerichtet werden; sie werden nicht automatisch verändert.

PC und Fire TV lassen sich dann aus dem iPhone-Webchat ansprechen. iPhone-Kurzbefehle erscheinen als manuell anzutippende Links. Alternativ kann ein eigener Apple-Kurzbefehl eine authentifizierte POST-Anfrage an `/api/chat` senden: Authorization-Header `Bearer DEIN_JARVIS_TOKEN`, JSON mit `text`, `session`, `input_device: iphone`, `execution_device: pc` oder `fire_tv`, `output_device: iphone`. Antwortfeld `answer` anzeigen oder vorlesen. Niemals den Groq-Key auf dem iPhone verwenden.
