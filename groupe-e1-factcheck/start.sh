#!/bin/sh
# Démarre le site hors ligne (cache seul). Arrêt : Ctrl+C.
# Options transmises au serveur, par exemple : ./start.sh --port 8001
set -e
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
    if command -v python3.12 >/dev/null 2>&1; then PY=python3.12; else PY=python3; fi
    "$PY" -m venv .venv
fi
.venv/bin/python -c "import requests" 2>/dev/null || .venv/bin/pip install -r requirements.txt
echo "Site : http://127.0.0.1:8000 par défaut (Ctrl+C pour arrêter)"
PYTHONPATH=src exec .venv/bin/python -m factcheck.server "$@"
