# JARVIS auf dem PC mit Anrufoberfläche

Aktuelle Einrichtung läuft wieder lokal auf Windows. START_JARVIS.cmd öffnen und Dashboard wählen. Keine Android-Verbindung oder SSH-Portweiterleitung nötig. Falls noch eine SSH-Portweiterleitung den lokalen Port 8000 belegt, diese in ihrem PowerShell-Fenster mit Strg+C beenden.

„JARVIS anrufen“ startet das Gespräch mit deinem PC-Mikrofon und Conrad. „Auflegen“ beendet das Gespräch. „Klingelton aktivieren“ einmal drücken, damit der Browser später Ton abspielen darf.

Sage beispielsweise „Ruf mich in einer Minute an und erinnere mich an meine Pause“. JARVIS kann schedule_call verwenden. Nach Ablauf erscheint ein Anrufbildschirm namens JARVIS, mit Annehmen und Ablehnen. Beim Annehmen liest er den hinterlegten Hinweis vor und beginnt das Gespräch. Geplante Rückrufe liegen in data/calls.json. Der Server muss laufen. Fällige Anrufe werden in der geöffneten Website bis fünf Minuten nach Fälligkeit angezeigt; jeder bestätigte Anruf wird aus der Liste entfernt. Wiederholt ignorierte Termine können das Limit von 50 gespeicherten Terminen erreichen.

Dies ist eine Anrufoberfläche in der Website. Kein Mobilfunkanruf, kein iPhone-Sperrbildschirm und keine Garantie im geschlossenen oder vom Betriebssystem angehaltenen Browser. Die spätere Handy-/Android-Einrichtung wurde nicht aktiviert.
