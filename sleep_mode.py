"""Explizite Schlaf-/Weckbefehle, unabhängig vom LLM."""
import re


def command(text):
    value = re.sub(r'[^\w\s]', ' ', text.casefold())
    value = ' '.join(value.split())
    if value in ('aufwachen jarvis','jarvis aufwachen','auwachen jarvis'):
        return 'wake'
    if value in ('geh schlafen','geh schlafen jarvis','jarvis geh schlafen',
                 'schlafen gehen','jarvis schlafen gehen','schlaf jarvis','jarvis schlaf',
                 'gehe schlafen','jarvis gehe schlafen','geh bitte schlafen','jarvis geh bitte schlafen'):
        return 'sleep'
    return None
