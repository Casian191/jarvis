# Holt den JARVIS-Zugangscode vom Server und legt ihn in die Zwischenablage (wird nicht angezeigt).
param([string]$SshHost = 'root@194.15.36.70')
Write-Output 'Verbinde mit dem Server (Server-Passwort eingeben) ...'
$line = ssh $SshHost "grep '^JARVIS_TOKEN=' /opt/jarvis/.env"
$token = ($line -replace '^JARVIS_TOKEN=', '').Trim()
if (-not $token) { Write-Output 'Kein Zugangscode gefunden.'; exit 1 }
Set-Clipboard -Value $token
Write-Output ''
Write-Output ('Der Zugangscode (' + $token.Length + ' Zeichen) liegt jetzt in der Zwischenablage.')
Write-Output 'Im Dashboard: Einstellungen -> Feld "Oder Zugangscode" anklicken -> Strg+V -> Verbinden.'
