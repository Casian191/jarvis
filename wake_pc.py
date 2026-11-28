"""Wake-on-LAN aus dem lokalen Netzwerk, z. B. vom Android-Server."""
import ipaddress
import os
import re
import socket


def wake_pc():
    mac = os.environ.get('JARVIS_PC_MAC','').replace(':','').replace('-','')
    if not re.fullmatch(r'[0-9a-fA-F]{12}',mac):
        raise ValueError('JARVIS_PC_MAC mit der MAC-Adresse des aufweckfähigen PC-Netzwerkadapters konfigurieren.')
    address = os.environ.get('JARVIS_WOL_BROADCAST','255.255.255.255')
    try:
        ipaddress.IPv4Address(address)
    except ValueError:
        raise ValueError('Ungültige Wake-on-LAN-Zieladresse.')
    packet=b'\xff'*6+bytes.fromhex(mac)*16
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET,socket.SO_BROADCAST,1)
        sock.settimeout(3)
        sock.sendto(packet,(address,9))
    return {'status':'wake_packet_sent','verification':'Wecksignal gesendet. Dass der PC eingeschaltet wurde, ist noch nicht überprüft.'}


if __name__ == '__main__':
    from main import load_env
    load_env()
    try:
        wake_pc()
        print('Wecksignal gesendet. Bitte prüfen, ob der PC tatsächlich aufgewacht ist.')
    except (ValueError, OSError) as error:
        raise SystemExit(str(error))
