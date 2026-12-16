#!/bin/sh
# SPIKE-003 – Spike-Umgebung einrichten (außerhalb des Repositorys, auf der lokalen SSD).
# Aufruf: sh spikes/SPIKE-003/setup.sh [--vosk-gross]   (Vosk groß: ~1,9 GB, optional)
set -e
HIER=$(cd "$(dirname "$0")" && pwd)
DATEN=${JARVIS_SPIKE_DATEN:-$HOME/.local/share/jarvis-dev/spike-003}
mkdir -p "$DATEN"
if [ ! -x "$DATEN/venv/bin/python" ]; then
  python3 -m venv "$DATEN/venv"
fi
"$DATEN/venv/bin/pip" install -q --upgrade pip
"$DATEN/venv/bin/pip" install -q -r "$HIER/requirements.txt"
cd "$HIER"
"$DATEN/venv/bin/python" vorbereiten.py "$@"
echo "Spike-Umgebung bereit: $DATEN"
