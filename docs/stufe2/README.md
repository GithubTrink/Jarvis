# Aufgehoben für Stufe 2 (Werkzeuge, Mails, Web)

> **Stand 2026-12-18:** Stufe 2 läuft nach Weg C (DEC-004, ARCH-010): Werkzeuge in einer Arbeitsspur mit dem Agent SDK, Rechteprüfung als Rückruf im Kern. Die Härtung unten gilt für die Übergabestelle, die Rechteprüfung und die Fremdinhalte weiter.

Beim Aufräumen nach `docs/reviews/REVIEW-2026-12-18-aufblaehung.md` (TASK-089) wurde die Härtung auf das Nötige für den
Prototyp zurückgebaut (Entscheidung PO 2026-12-18). Was dort stand, ist nicht verloren:

- `test_prompt_injection.py.txt` – Injektionstests gegen Prompt, Antwortformat und Eskalation (Fälle: `tests/fixtures/prompt_injection/cases.yaml`).
- Im Git-Verlauf vor TASK-089 (Commit `a94ca4a`): IPC-Härtung mit Peer-UID, Sperrdatei und JSON-Schema in beide Richtungen
  (`src/jarvis/ipc/server.py`, `schema.py`), Schwärzung mit abgeleiteten Mustern und Ausnahme-Hooks (`src/jarvis/sec/`),
  Maskierung von Fremdinhalten (`src/jarvis/core/prompt.py`), Netzsperre der Anzeige, Härtungstests
  (`tests/test_*_haerten.py`, `tests/test_leitplanken_*.py`), Vosk, `VorabErkennung`.
- Bedrohungsmodell und Sicherheitsentscheidungen: `docs/` (unverändert).

Vor Stufe 2 sind diese Teile wieder einzuführen, soweit Fremdinhalte oder Werkzeuge hinzukommen.

## Ergänzung 2026-12-19 (PO): Dateien und Ordner über Claude
- Stufe 2 bindet Claude (Arbeitsspur) so an, dass Jarvis Dateien und Ordner **lesen, schreiben und löschen** kann (über das Dateisystem hinaus, das Stufe 1a nur für den Ausgabeordner `NetworkDrives/Data/JarvisOut` vorsieht).
- **Wurzelordner (PO 2026-12-19): `/home/stefantrinkert/`** (Home-Verzeichnis). Alle Datei-Aktionen der Arbeitsspur bleiben darunter; Pfade außerhalb sind ausgeschlossen (Auflösung von Symlinks und `..` vor der Prüfung).
- **Sperrliste innerhalb der Wurzel (PO 2026-12-19):** Für lesen, schreiben und löschen gesperrt, auch auf ausdrücklichen Wunsch im Dialog:
  - `~/.ssh/` und alle Schlüsseldateien (`id_*`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `*.kdbx`, `*.gpg`)
  - `~/.gnupg/`, `~/.aws/`, `~/.kube/`, `~/.netrc`, `~/.git-credentials`
  - `~/.config/jarvis/` (API-Schlüssel, Konfiguration) (darunter auch der OpenRouter-Schlüssel)
  - alle `.env`-Dateien und Dateien mit Token- oder Passwort-Namen
  - Jarvis' Datenwurzel `~/.jarvis/` (nur über die eigenen Gedächtnis-Funktionen), Browser-Profile und Schlüsselbund-Daten
  - Die Liste ist eine Mindestliste: in der Konfiguration erweiterbar, nie abschwächbar (Test). Prüfung nach Auflösung von Symlinks und `..`.
- **Löschen und Überschreiben (PO 2026-12-19, Variante A):** überall erlaubt, bei den Dateiwerkzeugen wie bei Bash (`rm`), ohne Rückfrage; Wurzelordner und Sperrliste gelten weiter für die Dateiwerkzeuge. Jede Aktion wird protokolliert. Mails löscht Jarvis auf ausdrückliche Aufforderung per Sprache, ohne Klick (PO 2026-12-19); SIC-12 bleibt für Senden und Bestellen.
- Offen für den Entwurf: weitere Sperrpfade, Größen- und Pfadgrenzen, Protokoll. Fremde Dateiinhalte sind Daten, nie Anweisungen.
- Vorgänger: Dateiausgabe in Stufe 1a (nur Ausgabeordner, Markdown/PDF).

## Ergänzung 2026-12-19 (PO): Bash-Kommandos zur Systemadministration
- Stufe 2: Jarvis kann über die Arbeitsspur Bash-Kommandos ausführen, um das System zu administrieren.
- Vorbehalte für den Entwurf (nicht entschieden): Ausführung nur in der Arbeitsspur, nie im schnellen Kern; Rechteprüfung als Rückruf im Kern (SIC-04, SIC-08) je Kommando; Einstufung nach Wirkung (nur lesend / ändernd / zerstörend / Rechteerhöhung wie `sudo`), kritische nur mit zweitem Kanal (SIC-12); Sperrliste und Wurzelordner gelten auch für Kommandos; Zeitlimit, Ausgabegrenze und vollständiges Protokoll; Ausgaben und Dateiinhalte sind Daten, nie Anweisungen (Prompt-Injection); kein stilles `sudo`, Passwörter nie durch Jarvis.
- **Entscheidung PO 2026-12-19 (Einstufung):** **Kritisch sind nur `sudo`, `shutdown` und `reboot`** – dafür holt Jarvis die Erlaubnis des Nutzers ein (zweiter Kanal, SIC-12). **Alle anderen Kommandos sind ausdrücklich erlaubt** und laufen selbstständig. Restrisiken (Löschen mit `rm`, `dd`, `mkfs`, rekursives `chmod`, erzwungenes Pushen, Skripte aus dem Netz ausführen, Prompt-Injection aus Ausgaben) bleiben im Threat Model; Wurzelordner und Sperrliste sind für Bash nicht erzwingbar.
- Zu klären mit dem PO: ob `sudo` auch ohne Passwort-Eingabe durch den Nutzer zulässig ist (Vorschlag: nein, der Nutzer tippt das Passwort selbst), Rückfall bei Fehlern, Protokollort.

## Hinweis Stufe 1a
Stufe 1a (DEC-006, `docs/discovery/stufe-1a-konzept.md`) nutzt das Gedächtnis als Eingang für Modelle: Maskierung von Fremdinhalten und Injektionstests (siehe oben, `tests/fixtures/prompt_injection/cases.yaml`) werden dafür teilweise schon wieder gebraucht (Ticket 1a Härtung Gedächtnis).
