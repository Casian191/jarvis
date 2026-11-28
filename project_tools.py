"""Werkzeuge für Projektarbeit: Überblick, Fehlersuche, Codesuche, Git und Tests.

Grenzen (bewusst):
- Nur in freigegebenen Ordnern (Arbeitsordner + JARVIS_ALLOWED_DIRS), siehe pc_tools.safe_path.
- Keine beliebigen Shellbefehle: nur feste Befehle (git status/diff/log/commit, Testläufe).
- Tests ausführen und Git-Commits brauchen Sir's Bestätigung; git push gibt es nicht.
- Testläufe bekommen keine JARVIS-Geheimnisse (API-Keys, Tokens, Passwörter) in die Umgebung.
"""
import ast
import os
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import pc_tools

SKIP_DIRS = {'.git', 'node_modules', '__pycache__', '.venv', 'venv', 'build', 'dist', '.gradle', 'out', 'target',
             '.idea', '.vscode', 'run', 'logs'}
TEXT_SUFFIXES = {'.py', '.java', '.kt', '.js', '.ts', '.json', '.md', '.txt', '.gradle', '.kts', '.toml', '.yml',
                 '.yaml', '.html', '.css', '.cfg', '.ini', '.properties', '.xml', '.mcmeta', '.lang', '.cs', '.cpp', '.h'}
KEY_FILES = ('README.md', 'build.gradle', 'build.gradle.kts', 'settings.gradle', 'gradle.properties', 'requirements.txt',
             'pyproject.toml', 'setup.py', 'package.json', 'pom.xml', 'fabric.mod.json', 'mods.toml', 'plugin.yml')
SECRET_ENV = re.compile(r'KEY|TOKEN|SECRET|PASSWORD|PASSWORT|JARVIS_|GROQ|OPENAI', re.I)


def project_dir(path):
    folder = pc_tools.safe_path(path or '.')
    if not folder.is_dir():
        raise ValueError('Das ist kein Ordner.')
    return folder


def walk(folder, limit=3000):
    files = []
    for root, dirs, names in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith('.')]
        for name in names:
            if not name.startswith('.'):
                files.append(Path(root) / name)
                if len(files) >= limit:
                    return files, True
    return files, False


def git_executable():
    found = shutil.which('git')
    if found:
        return found
    for candidate in (r'C:\Program Files\Git\cmd\git.exe', str(Path.home() / 'AppData/Local/Programs/Git/cmd/git.exe')):
        if Path(candidate).exists():
            return candidate
    raise ValueError('Git ist auf diesem PC nicht installiert.')


def clean_env():
    env = {k: v for k, v in os.environ.items() if not SECRET_ENV.search(k)}
    env['PYTHONIOENCODING'] = 'utf-8'
    env['GIT_TERMINAL_PROMPT'] = '0'
    return env


def run(command, folder, timeout):
    try:
        result = subprocess.run(command, cwd=folder, shell=False, capture_output=True, text=True, encoding='utf-8',
                                errors='replace', timeout=timeout, env=clean_env())
    except subprocess.TimeoutExpired:
        raise ValueError(f'Zeitlimit von {timeout} Sekunden erreicht.')
    except FileNotFoundError:
        raise ValueError('Programm nicht gefunden: ' + str(command[0]))
    output = (result.stdout + ('\n' + result.stderr if result.stderr else '')).strip()
    return result.returncode, output[-6000:]


def git(folder, *args, timeout=20):
    if not (folder / '.git').exists():
        raise ValueError('Dieser Ordner ist kein Git-Repository.')
    return run([git_executable(), '-c', 'core.quotepath=false', *args], folder, timeout)


# --- Werkzeuge ----------------------------------------------------------
def project_overview(path='.'):
    folder = project_dir(path)
    files, truncated = walk(folder)
    counts = Counter(p.suffix.casefold() or '(ohne)' for p in files)
    present = [name for name in KEY_FILES if (folder / name).exists()]
    kind = []
    if (folder / 'build.gradle').exists() or (folder / 'build.gradle.kts').exists():
        kind.append('Gradle (Java/Kotlin)')
    if any(p.name in ('fabric.mod.json', 'mods.toml', 'plugin.yml') for p in files):
        kind.append('Minecraft-Mod/Plugin')
    if counts.get('.py'):
        kind.append('Python')
    if (folder / 'package.json').exists():
        kind.append('Node.js')
    result = {'folder': str(folder), 'files': len(files), 'truncated': truncated, 'types': dict(counts.most_common(12)),
              'key_files': present, 'project_type': kind or ['unbekannt'],
              'tests_found': any('test' in p.name.casefold() for p in files)}
    if (folder / '.git').exists():
        code, branch = git(folder, 'rev-parse', '--abbrev-ref', 'HEAD')
        result['git_branch'] = branch if code == 0 else 'unbekannt'
    return result


def project_find_errors(path='.'):
    """Findet Python-Syntaxfehler ohne Code auszuführen. Für Java/Kotlin: run_tests (Gradle-Build) verwenden."""
    folder = project_dir(path)
    files, truncated = walk(folder)
    problems, checked = [], 0
    for file in files:
        if file.suffix != '.py' or file.stat().st_size > 300_000:
            continue
        checked += 1
        try:
            ast.parse(file.read_text(encoding='utf-8', errors='replace'), filename=str(file))
        except SyntaxError as error:
            problems.append({'file': str(file.relative_to(folder)), 'line': error.lineno, 'error': error.msg})
        if len(problems) >= 50:
            break
    java = sum(1 for f in files if f.suffix in ('.java', '.kt'))
    return {'python_files_checked': checked, 'syntax_errors': problems, 'truncated': truncated,
            'note': ('Java/Kotlin-Dateien (' + str(java) + ') werden nur beim Build geprüft – dafür run_tests verwenden.') if java else
                    'Nur Syntax geprüft; Laufzeitfehler zeigen erst Tests.'}


def search_code(path, text):
    folder = project_dir(path)
    if not 2 <= len(text) <= 200:
        raise ValueError('Suchtext muss 2 bis 200 Zeichen haben.')
    needle = text.casefold()
    hits = []
    for file in walk(folder)[0]:
        if file.suffix.casefold() not in TEXT_SUFFIXES or file.stat().st_size > 500_000:
            continue
        try:
            for number, line in enumerate(file.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
                if needle in line.casefold():
                    hits.append({'file': str(file.relative_to(folder)), 'line': number, 'text': line.strip()[:200]})
                    if len(hits) >= 50:
                        return {'hits': hits, 'truncated': True}
        except OSError:
            continue
    return {'hits': hits, 'truncated': False}


def git_status(path='.'):
    folder = project_dir(path)
    code, output = git(folder, 'status', '--short', '--branch')
    if code:
        raise ValueError('git status fehlgeschlagen: ' + output[:300])
    return {'status': output or 'Keine Änderungen.'}


def git_diff(path='.', file=''):
    folder = project_dir(path)
    args = ['diff', '--stat', '--patch', '--no-color']
    if file:
        target = pc_tools.safe_path(str(folder / file)) if not Path(file).is_absolute() else pc_tools.safe_path(file)
        args += ['--', str(target)]
    code, output = git(folder, *args)
    if code:
        raise ValueError('git diff fehlgeschlagen: ' + output[:300])
    return {'diff': output[:8000] or 'Keine Änderungen.'}


def git_log(path='.', count='10'):
    folder = project_dir(path)
    try:
        number = max(1, min(int(count), 50))
    except ValueError:
        raise ValueError('Anzahl muss eine Zahl sein.')
    code, output = git(folder, 'log', f'-{number}', '--format=%h %ad %s', '--date=short')
    if code:
        raise ValueError('git log fehlgeschlagen: ' + output[:300])
    return {'log': output}


def git_commit(path, message):
    """Alle Änderungen im Projekt als Speicherpunkt sichern (nur nach Bestätigung). Kein push."""
    folder = project_dir(path)
    message = message.strip()
    if not 3 <= len(message) <= 200:
        raise ValueError('Commit-Nachricht muss 3 bis 200 Zeichen haben.')
    code, output = git(folder, 'add', '-A')
    if code:
        raise ValueError('git add fehlgeschlagen: ' + output[:300])
    code, output = git(folder, '-c', 'user.name=JARVIS', '-c', 'user.email=jarvis@localhost', 'commit', '-m', message)
    if code:
        if 'nothing to commit' in output or 'nichts zu committen' in output:
            return {'status': 'nothing_to_commit'}
        raise ValueError('git commit fehlgeschlagen: ' + output[:300])
    return {'status': 'committed', 'summary': output[:500], 'note': 'Nur lokal gespeichert, nicht hochgeladen.'}


def test_command(folder):
    if (folder / 'gradlew.bat').exists() and os.name == 'nt':
        return [str(folder / 'gradlew.bat'), 'test', '--console=plain'], 'Gradle'
    if (folder / 'gradlew').exists() and os.name != 'nt':
        return [str(folder / 'gradlew'), 'test', '--console=plain'], 'Gradle'
    if (folder / 'package.json').exists() and shutil.which('npm'):
        return [shutil.which('npm'), 'test', '--silent'], 'npm'
    python = shutil.which('python') or shutil.which('python3')
    if not python:
        raise ValueError('Python nicht gefunden.')
    try:
        import pytest  # noqa: F401
        uses_pytest = any(folder.rglob('test_*.py')) or (folder / 'pytest.ini').exists()
    except ImportError:
        uses_pytest = False
    if uses_pytest:
        return [python, '-m', 'pytest', '-q', '--no-header'], 'pytest'
    start = 'tests' if (folder / 'tests').is_dir() else '.'
    return [python, '-m', 'unittest', 'discover', '-s', start], 'unittest'


def run_tests(path='.'):
    """Führt die Tests des Projekts aus (Gradle, npm, pytest oder unittest). Braucht Bestätigung."""
    folder = project_dir(path)
    command, kind = test_command(folder)
    code, output = run(command, folder, timeout=300)
    return {'runner': kind, 'passed': code == 0, 'exit_code': code, 'output_tail': output,
            'note': 'Tests ausgeführt.' if code == 0 else 'Tests fehlgeschlagen – Ausgabe prüfen.'}
