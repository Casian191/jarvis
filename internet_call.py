"""Startet Linphone-Anruf an genau den lokal eingerichteten Empfänger."""
import os
import re


def call_owner():
    if os.name!='nt':
        raise ValueError('Linphone-Anrufstart ist zunächst für Windows vorbereitet.')
    target=os.environ.get('JARVIS_SIP_TARGET','').strip()
    if not re.fullmatch(r'sip:[a-zA-Z0-9_.+\-]+@sip\.linphone\.org',target):
        raise ValueError('JARVIS_SIP_TARGET auf deine eigene Linphone-Adresse setzen, z. B. sip:deinname@sip.linphone.org.')
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT,r'sip\shell\open\command') as key:
            command=winreg.QueryValue(key,None)
    except OSError:
        raise ValueError('Linphone auf Windows installieren und als SIP-App zuordnen.')
    if 'linphone' not in command.casefold():
        raise ValueError('Die registrierte SIP-App ist nicht Linphone. Standard-App für SIP prüfen.')
    os.startfile(target)
    return {'status':'call_request_dispatched','verification':'Anrufauftrag an Linphone übergeben. Klingeln, Annahme und KI-Audio sind noch nicht bestätigt.'}
