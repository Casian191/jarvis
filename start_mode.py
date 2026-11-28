"""Kleine Windows-Startauswahl für Dashboard oder reine Sprache."""
import json
from pathlib import Path


def read_mode(path):
    try:
        value = json.loads(Path(path).read_text(encoding='utf-8')).get('mode')
        return value if value in ('dashboard', 'voice') else 'dashboard'
    except (OSError, ValueError, AttributeError):
        return 'dashboard'


def save_mode(path, mode):
    if mode not in ('dashboard', 'voice'):
        raise ValueError('Ungültiger Startmodus.')
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'mode': mode}), encoding='utf-8')


def choose_mode(path):
    import tkinter as tk
    from tkinter import ttk
    root = tk.Tk()
    root.title('JARVIS starten')
    root.resizable(False, False)
    frame = ttk.Frame(root, padding=24)
    frame.pack(fill='both', expand=True)
    ttk.Label(frame, text='Wie möchtest du mit JARVIS sprechen?', font=('Segoe UI', 13)).pack(anchor='w', pady=(0, 16))
    mode = tk.StringVar(value=read_mode(path))
    ttk.Radiobutton(frame, text='Dashboard: Overlay im Browser mit Mikrofon und Stimme', variable=mode, value='dashboard').pack(anchor='w', pady=6)
    ttk.Radiobutton(frame, text='Ohne Dashboard: direkt über PC-Mikrofon und Lautsprecher', variable=mode, value='voice').pack(anchor='w', pady=6)
    ttk.Label(frame, text='Die letzte Auswahl wird für den nächsten Start gemerkt.').pack(anchor='w', pady=12)
    selected = None

    def launch():
        nonlocal selected
        selected = mode.get()
        save_mode(path, selected)
        root.destroy()

    ttk.Button(frame, text='JARVIS starten', command=launch).pack(anchor='e', pady=8)
    root.mainloop()
    return selected
