# Öffentlicher Zugriff

Der direkte HTTPS-Start für die öffentliche IP ist vorbereitet:

```powershell
.\PUBLIC_START.ps1 -Certificate 'C:\Pfad\server.crt' -PrivateKey 'C:\Pfad\server.key'
```

Das Zertifikat muss für die tatsächliche öffentliche IP oder deinen Domainnamen gültig sein und vom Browser akzeptiert werden. Das Programm lauscht dann auf allen lokalen Netzwerkschnittstellen mit HTTPS auf Port 8000. Automatische lokale Anmeldung ist in diesem Modus ausgeschaltet; Zugangscode wird benötigt.

Für direkten öffentlichen Zugriff muss dein Router einen externen TCP-Port, beispielsweise 8000, an TCP 8000 des PCs weiterleiten. Der PC braucht eine feste lokale Adresse und eine passende Windows-Firewall-Freigabe. Die öffentliche Adresse ist dann https://DEINE_OEFFENTLICHE_IP:8000. IPv4-Zugriff über Portweiterleitung funktioniert bei CGNAT/DS-Lite möglicherweise nicht. Öffentliche IP, Zertifikat, Router und Firewall sind noch nicht eingerichtet.

Alternative: Cloudflare Quick Tunnel zu http://127.0.0.1:8000 erstellt eine öffentliche HTTPS-Adresse ohne Router-Portweiterleitung. Dafür muss JARVIS_PUBLIC_ACCESS=true gesetzt sein, bevor JARVIS startet. Dies ist eine Tunnel-Adresse und keine direkte öffentliche IP. Ein Quick-Tunnel-Link ändert sich nach Neustart und eignet sich zum Testen. Noch kein Tunnel wurde eingerichtet oder veröffentlicht.

Die Zugangsdaten zum Groq-Backend bleiben auf dem Server. Keine API-Tokens in öffentliche Links aufnehmen.
