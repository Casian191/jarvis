#!/data/data/com.termux/files/usr/bin/bash
set -e
cd "$(dirname "$0")"
# Pure-Python builds for audio dependencies; no Rust required by this list.
export AIOHTTP_NO_EXTENSIONS=1
export MULTIDICT_NO_EXTENSIONS=1
export YARL_NO_EXTENSIONS=1
export FROZENLIST_NO_EXTENSIONS=1
python -m pip install -r requirements-android.txt
echo "Installation fertig. Start: python main.py"
