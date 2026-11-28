# Mit JARVIS auf Meta Quest 3S sprechen

## Apps direkt auf der Quest öffnen

### Ohne dauerhaftes USB-Kabel

WLAN-Verbindung ist unterstützt. PC und Quest müssen im selben privaten Netzwerk sein; Wireless ADB muss auf der Quest freigegeben sein. Verbindung: `python QUEST_WLAN.py QUEST_IP:VERBINDUNGSPORT`. Der Helfer prüft die Verbindung und speichert QUEST_SERIAL in .env. Wenn die Quest ein Wireless-Debugging-Menü mit Pairing-Code anbietet: `python QUEST_WLAN.py QUEST_IP:VERBINDUNGSPORT --pair QUEST_IP:PAIRINGPORT`. Die Ports sind verschieden und aus der Quest abzulesen; nicht raten. Pairing-Code wird verdeckt abgefragt und nicht gespeichert. Android Platform Tools müssen im PATH sein.

Metas offiziell dokumentierter WLAN-Weg aktiviert ADB zunächst per USB (`adb -s USB_KENNUNG tcpip 5555`), danach kann das Kabel entfernt werden. Ob ein vollständig kabelloses Erst-Pairing möglich ist, hängt von den auf deiner Quest verfügbaren Entwickler-Einstellungen ab. Der Helfer aktiviert keine versteckten Einstellungen und umgeht keine Freigaben. Nach einem Neustart kann erneute Freigabe nötig sein.

Offizielle WLAN-Anleitung: https://developers.meta.com/vr/documentation/native/android/ts-adb/

Die Appstart-Tools sind integriert. Vor Verwendung Meta-Entwicklermodus aktivieren, Android Platform Tools auf dem PC installieren und Quest mit einem USB-Datenkabel verbinden. In der Brille die USB-Debugging-Freigabe bestätigen. `adb devices` auf dem PC zeigt die autorisierte Kennung; diese in der JARVIS-.env bei `QUEST_SERIAL=` eintragen und JARVIS neu starten. Keine automatische Gerätefreigabe oder Installation.

Im Dashboard als Aktionsziel „Meta Quest 3S“ auswählen oder sagen „Öffne Beat Saber auf der Quest“. JARVIS sucht installierte Package-Namen und startet eine vorhandene Launcher-Aktivität. Nicht alle System-Apps besitzen einen öffentlich startbaren Launcher. Er bestätigt nur den vom Android Activity Manager gemeldeten Start, nicht die dargestellte VR-Szene. Entwicklermodus/USB-Verbindung werden nicht automatisch eingerichtet.

Wenn eine VR-App den Browser in den Hintergrund versetzt, kann das Sprachgespräch unterbrochen werden. Für Sprachsteuerung während eines VR-Spiels kannst du am PC den Modus ohne Dashboard und dessen Mikrofon verwenden. Eine ständig hörende Quest-Hintergrund-App ist nicht enthalten.

Offizielle Einrichtung: https://developers.meta.com/vr/documentation/native/android/mobile-device-setup/

Die vorhandene Sprachwebsite unterstützt Quest als Ein-/Ausgabegerät. Keine Quest-App nötig: Meta-Browser öffnen, HTTPS-Adresse deines JARVIS-PCs besuchen, in Einstellungen anmelden und „Mit JARVIS sprechen“ auswählen. Mikrofonfreigabe erlauben. Das Gerät wird automatisch erkannt; alternativ „Sprachgerät → Meta Quest 3S“ wählen. Als Ziel für Aktionen „PC“ lassen.

Du sprichst über das Headset-Mikrofon. Groq erkennt deine Worte und plant die PC-Aktionen. Conrad-Audio kommt über die Lautsprecher oder Kopfhörer der Quest. Der PC muss JARVIS ausführen und erreichbar sein. Während der Antwort hört JARVIS nicht zu. Nur solange die Website aktiv ist; keine systemweite Spracheingabe in anderen VR-Spielen.

Für das Mikrofon ist HTTPS mit einem vertrauenswürdigen Zertifikat nötig. http://127.0.0.1:8000 auf der Quest meint die Quest selbst und nicht deinen PC. HTTP über die lokale PC-IP ist für das Mikrofon nicht ausreichend. Einrichtung in PUBLIC_ACCESS.md. Im selben WLAN ist keine öffentliche IP nötig; eine erreichbare lokale HTTPS-Adresse genügt. HTTPS und Zertifikat sind derzeit noch nicht eingerichtet.

Die Einbindung wurde softwareseitig ergänzt, aber noch nicht auf deinem Headset getestet. Wenn der Browser Mikrofonaufnahme nicht unterstützt oder verweigert, zeigt JARVIS eine entsprechende Meldung. Mikrofon-Stummschaltung der Quest und Website-Berechtigungen prüfen.
