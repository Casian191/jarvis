"""Verbinde bereits freigegebenes Wireless ADB; optional Pairing per Code."""
import argparse
import getpass
import ipaddress
import re
from pathlib import Path
import devices


def endpoint(value):
    host, separator, port = value.rpartition(':')
    if not separator or not port.isdecimal() or not 1 <= int(port) <= 65535:
        raise argparse.ArgumentTypeError('Lokale IP und Port erforderlich, z. B. 192.168.0.50:5555')
    try:
        address = ipaddress.IPv4Address(host)
    except ValueError:
        raise argparse.ArgumentTypeError('Ungültige IPv4-Adresse.')
    if not address.is_private or address.is_loopback or address.is_unspecified:
        raise argparse.ArgumentTypeError('Die Quest muss über ihre lokale WLAN-Adresse verbunden werden.')
    return str(address)+':'+str(int(port))


def main():
    parser=argparse.ArgumentParser(description='Quest ohne dauerhaftes USB-Kabel verbinden')
    parser.add_argument('address',type=endpoint,help='Quest-IP:Verbindungsport')
    parser.add_argument('--pair',type=endpoint,help='Optional: IP:Pairing-Port aus Wireless-Debugging')
    args=parser.parse_args()
    if args.pair:
        code=getpass.getpass('Pairing-Code aus der Quest (wird nicht gespeichert): ')
        if not re.fullmatch(r'\d{6}',code):
            raise SystemExit('Pairing-Code muss sechs Ziffern enthalten.')
        output=devices.adb(['pair',args.pair,code])
        if 'successfully paired' not in output.lower():
            raise SystemExit('Pairing nicht bestätigt. Code und Pairing-Port prüfen.')
    devices.adb(['connect',args.address])
    if devices.adb(['-s',args.address,'get-state']).strip()!='device':
        raise SystemExit('Quest-Verbindung wurde nicht bestätigt.')
    path=Path(__file__).resolve().parent/'.env'
    lines=path.read_text(encoding='utf-8-sig').splitlines() if path.exists() else []
    lines=[line for line in lines if not line.strip().startswith('QUEST_SERIAL=')]
    lines.append('QUEST_SERIAL='+args.address)
    path.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('Quest über WLAN verbunden und konfiguriert. JARVIS neu starten.')


if __name__=='__main__':
    try:
        main()
    except ValueError as error:
        raise SystemExit(str(error))
