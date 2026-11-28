# Echte Systemdaten im Dashboard und auf Anfrage

Das Dashboard zeigt Prozessorname, physische Kerne und logische Threads, gemeldeten Takt, RAM gesamt/belegt, freien und gesamten Laufwerkspeicher, Grafikadapter und Betriebssystem. Messwerte beziehen sich auf das unter Systemtelemetrie ausgewählte Gerät. CPU/RAM-Auslastung und Netzwerkdurchsatz bleiben Live-Werte.

JARVIS kann „Welche CPU hat mein PC?“, „Wie viel RAM ist frei?“ oder „Nenne alle Systeminformationen“ über device_info/get_system_info beantworten. Bei einer ausdrücklichen Bitte nach allen Informationen ist eine längere Antwort erlaubt. Aussagen stammen aus den Werkzeugresultaten, nicht aus geratenen Gerätewerten.

Temperaturen werden über vorhandene psutil-Sensoren oder, auf Windows, die WMI-Schnittstellen eines bereits laufenden LibreHardwareMonitor/OpenHardwareMonitor gelesen. Diese Programme wurden nicht installiert. Ohne Sensorzugriff steht „nicht verfügbar“. CPU-Temperatur ist kein Standardwert, den jedes Windows-System von selbst bereitstellt; ACPI-Zonen werden nicht als CPU-Temperatur ausgegeben.

Auf Android ohne psutil bleiben gesperrte Werte leer. Ein PC-Agent sendet die erweiterten Werte mit, wenn er verbunden ist; offline Geräte liefern keine behaupteten Messwerte. Der gemeldete CPU-Takt ist eine Betriebssystemangabe und keine unabhängige Taktmessung.
