# Server aktualisieren, neuen JARVIS-Zugangscode erzeugen und in die Zwischenablage legen (wird nicht angezeigt).
# Gekoppelte Geräte (PC-Agent, Handy) behalten ihren eigenen Zugang.
param([string]$SshHost = 'root@194.15.36.70')
$remote = 'bash /opt/jarvis/deploy/update.sh >/dev/null 2>&1; T=$(openssl rand -base64 64 | tr -dc A-Za-z0-9 | head -c 48); sed -i "s/^JARVIS_TOKEN=.*/JARVIS_TOKEN=$T/" /opt/jarvis/.env && systemctl restart jarvis && echo "$T"'
Write-Output 'Aktualisiere den Server und erzeuge einen neuen Zugangscode (Server-Passwort eingeben) ...'
$token = (ssh $SshHost $remote | Select-Object -Last 1).Trim()
if ($token.Length -ne 48) { Write-Output 'Fehlgeschlagen – der alte Zugangscode gilt weiter.'; exit 1 }
Set-Clipboard -Value $token
Write-Output ''
Write-Output 'Server aktualisiert. Der NEUE Zugangscode liegt in der Zwischenablage (der alte gilt nicht mehr).'
Write-Output 'Im Dashboard: Einstellungen -> Feld "Oder Zugangscode" -> Strg+V -> Verbinden.'
