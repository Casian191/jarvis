# PC-Steuerung und Programmieren

**Neu:** JARVIS nennt dich Sir. „Schau auf meinen Bildschirm“ löst eine Bestätigungsfrage aus. Erst nach „ja“ wird ein aktueller Screenshot an Groq zur Analyse geschickt; die Beschreibung wird vorgelesen. Keine Aufnahme wird auf Platte gespeichert und keine dauerhafte Bildschirmbeobachtung gestartet. Das zusätzliche Vision-Modell ist über GROQ_VISION_MODEL einstellbar (Standard qwen/qwen3.8-27b). Der Modellzugriff und die Groq-Limits müssen verfügbar sein. Startmenü-Verknüpfungen werden jetzt bei der Appsuche berücksichtigt.

Start über jarvis.py; Dashboard oder direkte PC-Sprache auswählen. Conrad spricht weiterhin über Edge-TTS. Neu ist ein ruhiger, souveräner Stil mit gelegentlichem „Sir“ und sparsamem trockenem Humor.

Sprachbeispiele:

- „Welche Fenster sind geöffnet?“
- „Aktiviere das Fenster mit meinem Editor.“
- „Minimiere dieses Fenster.“
- „Pause die Musik.“ oder „Mach etwas leiser.“
- „Schreibe Hallo in das aktive Fenster.“ → JARVIS fragt nach; erst „ja“ führt die Eingabe aus. „Nein“ bricht ab.
- „Erstelle ein Python-Programm, das eine Einkaufsliste verwaltet, und prüfe seine Syntax.“
- „Lies hello.py und korrigiere den Syntaxfehler.“

Desktopaktionen wirken auf den Windows-PC, auf dem JARVIS läuft. Fenster und Medien können ohne zusätzliches Nachfragen gesteuert werden. Klicks und Texteingaben benötigen eine Bestätigung innerhalb von 90 Sekunden. Texteingabe sendet keine Eingabetaste und stellt den ursprünglichen Clipboard-Text wieder her. Bildschirmkoordinaten müssen bekannt sein; JARVIS kann den Bildschirminhalt derzeit nicht sehen. Maus in eine Bildschirmecke bewegen löst die PyAutoGUI-Notabschaltung aus.

Code wird in workspace erstellt. edit_file ersetzt einen eindeutig passenden Textabschnitt und speichert die alte Datei unter workspace/backups. check_python meldet Syntaxfehler mit Zeile und Spalte. Keine Ausführung beliebigen KI-Codes, keine freien Shellbefehle, keine Installation von Programmen per Tool. Syntaxprüfung ist kein Funktions- oder Sicherheitstest. Code und freigegebene Texte können zur Bearbeitung an Groq übertragen werden.

Diese Werkzeuge sind im unbeaufsichtigten Hintergrundmodus gesperrt. Der vorhandene Research-Scheduler behält seine Lese-/Recherchebeschränkung.
