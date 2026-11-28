"""Sammelt Sprachabschnitte, bis der Nutzer den Abschluss sagt."""
import re
import time


class SpeechTurns:
    def __init__(self):self.pending={}

    def collect(self,session,text):
        now=time.monotonic()
        self.pending={key:value for key,value in self.pending.items() if now-value[1]<300}
        old=self.pending.get(session,('',now))[0]
        match=re.search(r'\bfertig[.!?,\s]*$',text,re.I)
        fragment=text[:match.start()].strip(' ,.!?') if match else text.strip()
        combined=' '.join(part for part in (old,fragment) if part)
        if len(combined)>8000:raise ValueError('Sprachanfrage zu lang. Neues Gespräch starten.')
        if match:
            self.pending.pop(session,None)
            return combined
        if session not in self.pending and len(self.pending)>=50:raise ValueError('Zu viele wartende Sprachsitzungen.')
        self.pending[session]=(combined,now)
        return None
