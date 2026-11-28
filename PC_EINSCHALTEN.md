# PC vom Android-Server einschalten

**Aktuelle Einrichtung:** Die tatsächliche MAC-Adresse des WLAN-Adapters ist in der lokalen .env hinterlegt. Sprachbefehle „PC aufwecken“, „Wecke meinen PC auf“ und „Schalte meinen PC ein“ senden direkt das Wecksignal. Für den WLAN-Test den PC in Standby setzen, nicht vollständig herunterfahren. Der Android-Server muss die aktualisierten Dateien und dieselbe .env-Konfiguration verwenden und im gleichen WLAN sein. Test aus Termux: `python wake_pc.py`. Die Funktion ist noch nicht erfolgreich aus Standby auf dieser Hardware getestet.

Wake-on-LAN-Tool ist eingebaut. Auf dem Android-Server in .env JARVIS_PC_MAC auf die MAC-Adresse des PC-LAN-Adapters setzen. JARVIS_WOL_BROADCAST ist standardmäßig 255.255.255.255. Android und PC müssen dasselbe lokale Netzwerk erreichen; WLAN-Isolation kann Broadcasts blockieren.

Auf dem PC Wake-on-LAN im BIOS/UEFI und im Netzwerkadapter aktivieren, soweit unterstützt. Am zuverlässigsten über Ethernet. Der derzeit aktive Adapter dieses PCs ist WLAN; Unterstützung für Aufwecken über WLAN wurde nicht bestätigt. Aufwecken aus Herunterfahren, Ruhezustand oder Standby hängt von Hardware und Stromversorgung ab. Ein ausgeschalteter PC führt JARVIS nicht selbst aus; der Android-Server muss das Wecksignal senden.

Sprachbefehl: „Schalte meinen PC ein“. Das Ergebnis bestätigt nur das abgesendete Paket, nicht den erfolgreichen Start.

Windows-Anmeldung ist nicht automatisiert. Passwort und PIN gehören nicht in .env, Memory oder Chat. Wake-on-LAN benötigt keine Windows-Zugangsdaten. Eine spätere automatische Anmeldung müsste getrennt lokal auf Windows eingerichtet werden; die vorhandene Desktopsteuerung läuft erst nach Anmeldung und steuert den Windows-Sperrbildschirm nicht.

Direkter öffentlicher IPv4-Zugriff bleibt bei der bisher gemeldeten privaten Router-WAN-Adresse ohne Änderung durch den Anbieter oder vorgeschaltete Weiterleitung nicht möglich. Tailscale wäre ein separater privater Zugangsweg. Die Änderung am Wake-on-LAN-Tool richtet weder Routerfreigaben noch HTTPS oder Tailscale ein.
