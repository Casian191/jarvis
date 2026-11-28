"""Explizite Schlaf-/Weckbefehle, unabhängig vom LLM. Nur exakte Sätze, damit normale
Fragen wie „Warum gehen Menschen schlafen?“ nichts auslösen."""
import re

WAKE = {'aufwachen jarvis', 'jarvis aufwachen', 'auwachen jarvis', 'hey jarvis', 'hallo jarvis', 'jarvis wach auf',
        'wach auf jarvis'}
SLEEP = {'geh schlafen', 'geh schlafen jarvis', 'jarvis geh schlafen', 'schlafen gehen', 'jarvis schlafen gehen',
         'schlaf jarvis', 'jarvis schlaf', 'gehe schlafen', 'jarvis gehe schlafen', 'geh bitte schlafen',
         'jarvis geh bitte schlafen', 'jarvis schlafen', 'schlafen jarvis', 'ruhemodus', 'jarvis ruhemodus',
         'ruhemodus jarvis', 'jarvis geh in den ruhemodus', 'jarvis ruhemodus an', 'jarvis schlafmodus',
         'schlafmodus', 'jarvis gute nacht', 'gute nacht jarvis'}


STOP = {'stopp jarvis', 'jarvis stopp', 'stop jarvis', 'jarvis stop', 'notstopp', 'jarvis notstopp',
        'not stopp', 'alles stoppen', 'jarvis alles stoppen', 'stopp alles', 'jarvis stopp alles'}


def is_stop(text):
    return normalize(text) in STOP


def normalize(text):
    return ' '.join(re.sub(r'[^\w\s]', ' ', text.casefold()).split())


def command(text):
    value = normalize(text)
    if value in WAKE:
        return 'wake'
    if value in SLEEP:
        return 'sleep'
    return None
