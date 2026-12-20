#!/usr/bin/env bash
# Installiert die systemd-User-Units von Jarvis (TASK-035, ARCH-007). Ohne Root, nur im eigenen Benutzerkonto.
#
#   deploy/installiere-units.sh --trocken     zeigt nur, was geschähe (schreibt nichts)
#   deploy/installiere-units.sh               kopiert die Units nach ~/.config/systemd/user und lädt systemd neu
#   deploy/installiere-units.sh --aktivieren  zusätzlich: Kern, Anzeige und Sicherungs-Timer aktivieren (enable)
#
# Nicht installiert und nicht aktiviert wird jarvis-gedaechtnis.service (Gedächtnis-Arbeiter, TASK-133): Der Arbeiter
# bleibt aus, solange das Gedächtnis mit "aktiv: false" läuft (bis TASK-152 und die Entscheidung des PO); der Kern
# arbeitet über den Rückfall weiter. Aktivieren erst danach von Hand.
# Hinweis NTFS: Der Arbeitsbaum liegt auf NTFS (alle Dateien 0777, Modulpfad vorn in sys.path). Die Units sind
# gehärtet (ProtectSystem=strict, UMask=0077), schützen den Arbeitsbaum selbst aber nicht; deshalb installiert
# das Skript die Units mit "install -m 0644" ins Benutzerverzeichnis und nicht per Verknüpfung.
# Handstart während der Dienst läuft: erst "systemctl --user stop jarvis-kern.service" (Jarvis bricht sonst ab).
#
# Das Skript legt keine Schlüssel an und liest keine Schlüsseldatei. Die Schlüsseldatei ~/.config/jarvis/jarvis.env
# (Rechte 0600) legt der Mensch selbst an; die Unit verweist nur darauf.
set -euo pipefail

if [ "$(id -u)" -eq 0 ]; then
    echo "Bitte als normaler Benutzer ausführen, nicht als Root." >&2
    exit 1
fi

quelle="$(cd "$(dirname "${BASH_SOURCE[0]}")/../systemd" && pwd)"
ziel="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
units=(jarvis-kern.service jarvis-anzeige.service jarvis-sicherung.service jarvis-sicherung.timer)
trocken=0
aktivieren=0
for arg in "$@"; do
    case "$arg" in
        --trocken) trocken=1 ;;
        --aktivieren) aktivieren=1 ;;
        -h|--help) sed -n '2,18p' "${BASH_SOURCE[0]}"; exit 0 ;;
        *) echo "Unbekannte Option: $arg" >&2; exit 2 ;;
    esac
done

tu() {
    if [ "$trocken" -eq 1 ]; then echo "[trocken] $*"; else "$@"; fi
}

for u in "${units[@]}"; do
    [ -f "$quelle/$u" ] || { echo "Fehlt im Repo: $quelle/$u" >&2; exit 1; }
done

tu mkdir -p "$ziel"
for u in "${units[@]}"; do
    tu install -m 0644 "$quelle/$u" "$ziel/$u"
done
tu systemctl --user daemon-reload

if [ "$aktivieren" -eq 1 ]; then
    tu systemctl --user enable jarvis-kern.service jarvis-anzeige.service jarvis-sicherung.timer
    echo "Aktiviert. Starten mit: systemctl --user start jarvis-kern.service jarvis-anzeige.service"
else
    echo "Units installiert. Aktivieren: $0 --aktivieren"
fi
echo "Prüfen danach: ss -ltnup (kein Port von Jarvis), ss -lx (Socket \$XDG_RUNTIME_DIR/jarvis/anzeige.sock)"
