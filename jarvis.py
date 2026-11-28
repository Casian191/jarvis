"""JARVIS starten: python jarvis.py. Verwendet die gemeinsame Konfiguration."""
import sys
import os
from pathlib import Path


if __name__ == '__main__':
    # Start from this project's folder, even when launched from a shortcut.
    os.chdir(Path(__file__).resolve().parent)
    if '--help' in sys.argv or '-h' in sys.argv:
        print('python jarvis.py             Startauswahl anzeigen')
        print('python jarvis.py --dashboard Dashboard mit Sprache starten')
        print('python jarvis.py --voice     Am PC ohne Dashboard sprechen')
        print('python jarvis.py --list-audio Audiogeräte anzeigen')
        raise SystemExit(0)
    if '--dashboard' in sys.argv:
        sys.argv.remove('--dashboard')
        sys.argv.append('--open-dashboard')
    elif len(sys.argv) == 1 and os.name == 'nt':
        from start_mode import choose_mode
        mode = choose_mode(Path(__file__).resolve().parent / 'data' / 'startup.json')
        if mode is None:
            raise SystemExit(0)
        sys.argv.append('--voice' if mode == 'voice' else '--open-dashboard')
    import main
    main.start()
