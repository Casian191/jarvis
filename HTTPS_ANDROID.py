"""HTTPS für Termux mit eigener Zertifizierungsstelle, ohne externen Dienst."""
import argparse
import ipaddress
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent


def run(args):
    result = subprocess.run(['openssl', *args], cwd=ROOT, capture_output=True, timeout=30)
    if result.returncode:
        raise RuntimeError('Zertifikaterstellung fehlgeschlagen. OpenSSL-Installation und Dateirechte prüfen.')


def update_env(updates):
    path=ROOT/'.env'
    lines=path.read_text(encoding='utf-8-sig').splitlines() if path.exists() else []
    lines=[line for line in lines if line.split('=',1)[0].strip() not in updates]
    lines.extend(key+'='+value for key,value in updates.items())
    path.write_text('\n'.join(lines)+'\n',encoding='utf-8')


def main():
    parser=argparse.ArgumentParser(description='HTTPS-Zertifikat für Android-JARVIS erstellen')
    parser.add_argument('tailscale_ip',type=ipaddress.ip_address)
    parser.add_argument('--lan-ip',type=ipaddress.ip_address,help='Optional: lokale WLAN-IP des Android-Servers')
    args=parser.parse_args()
    if args.tailscale_ip not in ipaddress.ip_network('100.64.0.0/10'):
        raise SystemExit('Bitte die Tailscale-IPv4-Adresse des Android-Servers angeben.')
    if not shutil.which('openssl'):
        raise SystemExit('In Termux zuerst pkg install openssl ausführen.')
    folder=ROOT/'certs'
    folder.mkdir(exist_ok=True)
    ca_key,ca_cert=folder/'jarvis-ca.key',folder/'jarvis-ca.crt'
    if ca_key.exists()!=ca_cert.exists():
        raise SystemExit('Zertifikatsdateien unvollständig. Vorhandenen CA-Schlüssel nicht überschreiben.')
    if not ca_key.exists():
        run(['req','-x509','-newkey','rsa:2048','-nodes','-sha256','-days','365',
             '-keyout',str(ca_key),'-out',str(ca_cert),'-subj','/CN=JARVIS Private CA',
             '-addext','basicConstraints=critical,CA:TRUE',
             '-addext','keyUsage=critical,keyCertSign,cRLSign'])
    key,request,certificate=folder/'server.key',folder/'server.csr',folder/'server.crt'
    ips=['127.0.0.1',str(args.tailscale_ip)]
    if args.lan_ip:
        ips.append(str(args.lan_ip))
    extensions=folder/'server.ext'
    extensions.write_text('basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:localhost,'+','.join('IP:'+ip for ip in ips)+'\n',encoding='utf-8')
    run(['req','-new','-newkey','rsa:2048','-nodes','-sha256','-keyout',str(key),'-out',str(request),'-subj','/CN=JARVIS'])
    run(['x509','-req','-in',str(request),'-CA',str(ca_cert),'-CAkey',str(ca_key),'-CAcreateserial',
         '-out',str(certificate),'-days','90','-sha256','-extfile',str(extensions)])
    os.chmod(ca_key,0o600)
    os.chmod(key,0o600)
    update_env({'JARVIS_HOST':'0.0.0.0','JARVIS_PUBLIC_ACCESS':'true',
                'JARVIS_SSL_CERT':str(certificate),'JARVIS_SSL_KEY':str(key)})
    # Only the public trust certificate may be transferred to clients.
    downloads=Path.home()/'storage'/'downloads'
    if downloads.is_dir():
        shutil.copyfile(ca_cert,downloads/'JARVIS-Vertrauen.crt')
        print('Öffentliches Vertrauenszertifikat in Android-Downloads: JARVIS-Vertrauen.crt')
    else:
        print('Öffentliches Vertrauenszertifikat:',ca_cert)
    print('Private .key-Dateien verbleiben auf dem Server; nicht weitergeben.')
    print('HTTPS konfiguriert. JARVIS neu starten: python main.py')
    print('Adresse: https://'+str(args.tailscale_ip)+':8000')
    print('Auf dem iPhone erst das Vertrauenszertifikat installieren und volles Vertrauen aktivieren.')


if __name__=='__main__':
    try:
        main()
    except (RuntimeError,OSError,subprocess.TimeoutExpired) as error:
        raise SystemExit(str(error))
