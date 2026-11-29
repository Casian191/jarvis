# Richtet den JARVIS-Windows-Agent im Autostart ein (startet unsichtbar bei der Anmeldung).
# Entfernen:  .\tools\autostart_agent.ps1 -Remove
param([switch]$Remove)
$startup = [Environment]::GetFolderPath('Startup')
$link = Join-Path $startup 'JARVIS Windows-Agent.lnk'
if ($Remove) {
    if (Test-Path $link) { Remove-Item $link -Confirm:$false; Write-Output 'Autostart entfernt.' } else { Write-Output 'Kein Autostart vorhanden.' }
    return
}
$project = Split-Path -Parent $PSScriptRoot
$pythonw = (Get-Command pythonw -ErrorAction Stop).Source
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($link)
$shortcut.TargetPath = $pythonw
$shortcut.Arguments = '"' + (Join-Path $project 'windows_agent.py') + '"'
$shortcut.WorkingDirectory = $project
$shortcut.WindowStyle = 7
$shortcut.Description = 'JARVIS Windows-Agent (verbindet den PC mit dem JARVIS-Server)'
$shortcut.Save()
Write-Output ('Autostart eingerichtet: ' + $link)
