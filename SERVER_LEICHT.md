# Leichter Server ohne FastAPI

FastAPI, Pydantic und Uvicorn wurden entfernt. web_runtime.py übernimmt HTTP/HTTPS, Routen und Typ-/Grenzwertprüfung mit der Python-Standardbibliothek. Der Start bleibt `python main.py`. ASGI-Unterstützung dient der internen API-Verbindung und Tests; kein zusätzlicher Webserver erforderlich.

Android benötigt nur httpx und edge-tts sowie deren Abhängigkeiten. psutil ist optional, die Websuche nutzt ohne ddgs einen HTML-Suchdienst. INSTALL_ANDROID.sh setzt Pure-Python-Builds für Audioabhängigkeiten. Die Suchfunktion kann durch den externen Dienst eingeschränkt werden. Die neue Installation wurde nicht direkt auf deinem Android getestet.

JARVIS_ANDROID.zip enthält alle nötigen Projektdateien, aber keine .env, privaten Zertifikate oder gespeicherten Erinnerungen. Beim Entpacken in ~/jarvis bleibt deine vorhandene .env erhalten. Nicht nur main.py übertragen, da web_runtime.py und weitere Module dazugehören.

Am PC:

```powershell
scp -P 8022 "C:\Users\casia\Desktop\test\JARVIS_ANDROID.zip" u0_a229@192.168.0.228:~/
```

In der Android-SSH-Sitzung:

```sh
cd ~/jarvis
pkg install unzip
unzip -o ~/JARVIS_ANDROID.zip -d ~/jarvis
bash INSTALL_ANDROID.sh
python main.py
```

Die früheren Termux-Anweisungen zum FastAPI-/Rust-Build sind damit überholt. Rust wird für diese Paketliste nicht mehr gebraucht. Beim lokalen Testen am PC genügt zusätzlich starlette als Testclient-Paket; es gehört nicht zu den Server-Abhängigkeiten.
