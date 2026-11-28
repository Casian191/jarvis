"""Wird bei `unittest discover` zuerst geladen (alphabetisch) und sorgt dafür,
dass Tests niemals die echte Datenbank in data/ verwenden."""
import atexit
import os
import shutil
import tempfile
from pathlib import Path

_folder = tempfile.mkdtemp(prefix='jarvis-tests-')
atexit.register(shutil.rmtree, _folder, True)
os.environ['DATABASE_URL'] = 'sqlite:///' + (Path(_folder) / 'test.db').as_posix()
