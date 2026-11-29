# Koppelt diesen PC als Windows-Agent direkt über den Server (ohne Kopplungscode).
# Der Zugang wird auf dem Server erzeugt und nur in data\agent.json gespeichert – nicht angezeigt.
param(
    [string]$Server = 'https://jarvis.194-15-36-70.sslip.io',
    [string]$SshHost = 'root@194.15.36.70',
    [string]$Name = 'Heim-PC'
)
$project = Split-Path -Parent $PSScriptRoot
$remote = "sudo -u jarvis git -C /opt/jarvis pull -q >/dev/null 2>&1; cd /opt/jarvis && sudo -u jarvis .venv/bin/python tools/add_device.py --name '$Name' --kind pc_agent --server '$Server'"
Write-Output 'Verbinde mit dem Server (Server-Passwort eingeben) ...'
$json = ssh $SshHost $remote
try { $data = $json | ConvertFrom-Json } catch { Write-Output 'Kopplung fehlgeschlagen: keine gültige Antwort vom Server.'; exit 1 }
if (-not $data.token -or -not $data.device_id) { Write-Output 'Kopplung fehlgeschlagen.'; exit 1 }
New-Item -ItemType Directory -Force (Join-Path $project 'data') | Out-Null
[IO.File]::WriteAllText((Join-Path $project 'data\agent.json'), ($data | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
Write-Output ("Gekoppelt als '" + $Name + "' (Geräte-ID " + $data.device_id + '). Zugang in data\agent.json gespeichert.')
