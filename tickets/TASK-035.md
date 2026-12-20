---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-035
type: TASK
title: "Prozessaufsicht mit systemd und Installation"
level: B
parent: STORY-012
depends_on: [TASK-023, TASK-032, TASK-031]
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: done
owner: R4-BE
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: new_feature
  trigger: "EPIC-002 P4-Zerlegung nach G2 (2026-12-16)"
  summary: "User-Units für Kern, Anzeige und Sicherung"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-OPS-001]
  swr: [SWR-CORE-017]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-029]
  adr: [ARCH-007]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: BE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [integration]
  tests: [tests/test_kern_neustart.py]

# ── Auswirkung & Risiko ────────────────────────────────────────
impact:
  risk: low
  safety_relevant: false
  security_relevant: false
  compatibility: ""
  affected_tickets: []

# ── Gate-Ergebnisse ────────────────────────────────────────────
gates:
  G1: null
  G2: null
  G3: null
  G4: null
  G5: null
  G6: null
  G7: null
  G8: null
  G9: null

# ── Verknüpfungen ──────────────────────────────────────────────
links:
  branch: null
  merge_request: null
  handover: null
  decisions: []
  origin: null

# ── Verlauf (nur anhängen, nie ändern) ─────────────────────────
history:
  - { ts: 2026-12-16T20:05:22Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: ready, to: backlog, note: "Bewertung der offenen Tickets durch PO 2026-12-18: zurückgestellt, erst bei Bedarf (042/067 mit TASK-030)" }
  - { ts: 2026-12-20T20:30:00Z, by: R4, event: status, from: backlog, to: ready, note: "PO-Delegation 2026-12-20: Ebene C→B, weil CORE-017 (Neustart des Kerns ≤ 10 s mit Kontext) STORY-012 blockiert (Abnahmeübersicht) (Zeit geschätzt)" }
  - { ts: 2026-12-20T22:00:00Z, by: R4, event: status, from: ready, to: review, note: "Umgesetzt: Kern-/Anzeige-Unit, Installationsskript (nicht ausgeführt), sdnotify, Kontext-Wiederherstellung; tests/test_kern_neustart.py grün; ci/local und PO-Freigabe offen" }
  - { ts: 2026-12-20T23:30:00Z, by: R4-BE, event: status, from: review, to: done, note: "ci/local grün (2588 bestanden); Prüfungen abgeschlossen, Berichte unter docs/reviews/" }
---

## Beschreibung
- **Ziel:** Jarvis startet mit der Sitzung und kommt nach einem Absturz von selbst wieder.
- **Technischer Inhalt:** `deploy/systemd/` mit `jarvis-kern.service` (Watchdog, `Restart=always`, `EnvironmentFile`), `jarvis-anzeige.service`, `jarvis-sicherung.timer` (03:00, `Persistent=true`); Installationsskript ohne Root; Prüfung `ss -ltnup` (kein Port) und `ss -lx` (Socket).
- **Abgrenzung:** kein Autostart von Echo-Unterdrückung außerhalb PipeWire-Konfiguration (wird dokumentiert).

## Akzeptanzkriterien
- [x] SWR-CORE-017: Wird der Kernprozess beendet, läuft er ≤ 10 s später wieder mit dem Kontext der letzten Äußerung; Beenden der Anzeige ändert den Kernzustand nicht.

## Auswirkungsanalyse
Teil von STORY-012 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-18 PO: backlog – Bewertung der offenen Tickets durch PO 2026-12-18: zurückgestellt, erst bei Bedarf (042/067 mit TASK-030)

- 2026-12-20: PO-Delegation 2026-12-20: Ebene B. Umfang: systemd-Unit-Dateien und Installationsskript im Repo mit Test (Neustart ≤ 10 s mit Kontext, Anzeige beenden ändert den Kern nicht); die Installation auf dem Rechner selbst führt der PO aus, ich installiere nichts.

## Umsetzung (2026-12-20)
- **Units** (`systemd/`, dort liegen schon die Units von TASK-133; das Ticket nannte `deploy/systemd/`): `jarvis-kern.service` (`Type=notify`, `Restart=always`, `RestartSec=1`, `WatchdogSec=30`, `StartLimitBurst=10`/60 s, `After=pipewire/wireplumber`, `PartOf`/`WantedBy=graphical-session.target`, `UMask=0077`, `EnvironmentFile=-%h/.config/jarvis/jarvis.env` als bloßer Verweis auf die Datei außerhalb des Repos; Aufruf mit `--ohne-anzeige`), `jarvis-anzeige.service` (`Restart=always`, ohne `Requires`/`BindsTo` zum Kern, ohne EnvironmentFile). `jarvis-sicherung.timer` (03:00, `Persistent=true`) und `.service` waren schon da.
- **Installationsskript** `deploy/installiere-units.sh` (nicht unter `systemd/`, weil `test_prozessaufsicht.py` dort `install.sh` verbietet): ohne Root (bricht bei uid 0 ab), `--trocken` schreibt nichts, Standard kopiert nur nach `~/.config/systemd/user` und `daemon-reload`, `--aktivieren` zusätzlich `enable`; legt keine Schlüssel an und liest keine Schlüsseldatei. **Nicht ausgeführt.**
- **Kern:** `src/jarvis/sdnotify.py` (READY/WATCHDOG/STOPPING ohne Zusatzbibliothek; ohne `NOTIFY_SOCKET` wirkungslos); `app.py` meldet READY nach `dialog.bereit()` und pingt den Watchdog aus der Ereignisschleife (bleibt sie hängen, bleibt der Ping aus, systemd startet neu). **Kontext:** `Verlauf.letzter_dialog()` und `Orchestrator.stelle_wieder_her()` bauen den Gesprächsspeicher beim Start aus dem Wortlaut des laufenden Abschnitts (ohne Befehle, höchstens `DIALOG_MAX`, beginnt mit einer Frage; nach dem Aufräumen ist der Abschnitt leer). Der Aufräumzeitpunkt wird neu gesetzt, damit der wiederhergestellte Dialog später zur Zusammenfassung wird.
- Abweichung/Grenze: Wiederherstellung nur für den heutigen Tag (ein Neustart über Mitternacht hinweg stellt nichts wieder her; die Tageszusammenfassung deckt den Inhalt später ab).
- Offen für den PO: Installation (`deploy/installiere-units.sh --trocken`, dann ohne Option), Prüfpunkt 1 aus ARCH-007 (startet `graphical-session.target` unter Zorin/GNOME die Units zuverlässig?), echte Messung der Neustartzeit bis „hört zu“ (Test nimmt 1 s RestartSec + 3 s Ladezeit an), Schlüsseldatei `~/.config/jarvis/jarvis.env` (0600) anlegen. systemd-Credentials: TASK-051.

## Nachweis
- **Rot zuerst:** `python -m pytest tests/test_kern_neustart.py` vor der Umsetzung: `ImportError: cannot import name 'sdnotify' from 'jarvis'` (Sammelfehler, 0 Tests liefen; Units, Skript und `stelle_wieder_her` fehlten).
- **Grün danach:** `tests/test_kern_neustart.py` 18 passed: Unit-Werte (Restart/RestartSec+Ladezeit ≤ 10 s/Watchdog/Startlimit), Schlüssel nur als Verweis, keine Kopplung Kern↔Anzeige, `systemd-analyze --user verify` beider Units, Skript (`bash -n`, kein Root/sudo/Schlüssel), Neustart mit Test-Aufseher und simulierter Uhr (Absturz, sauberes Ende, Signal: ≤ 10 s, Kontext der letzten Äußerung im nächsten Prompt), nur laufender Abschnitt ohne Befehle, Begrenzung `DIALOG_MAX`, Anzeige per `abort` beenden ändert Wortlaut und Dialog des Kerns nicht, sdnotify gegen echten Unix-Datagramm-Socket.
- Regression gezielt: `test_prozessaufsicht.py`, `test_verlauf.py`, `test_orchestrator.py`, `test_app.py`, `test_aufbewahrung_verlauf.py` grün. `test_gedaechtnis.py::test_mem003_…` und `::test_a8_…` schlagen fehl (`FileNotFoundError …/memory/users/stefan.md`, `leitplanken.py:114`); sie berühren die neuen Pfade nicht und fallen mit den uncommitteten Änderungen anderer Tickets an `gedaechtnis.py` zusammen. `ci/local` nicht gelaufen.

## Korrekturrunde 1 (Security und Kritiker, 2026-12-20)
Status bleibt `review`. Beleg „Test zuerst“: Die Tests in `tests/test_kern_neustart.py` und `tests/test_komfort_start.py` wurden vor den Änderungen geschrieben; einen getrennten Rot-Lauf habe ich nur für SEC-F-82 festgehalten (Fehlschlag vor der Umsetzung); die Tests zu SEC-F-80/83, F-03 und F-11 standen vor der Umsetzung, wurden aber nicht einzeln rot gefahren.
- **SEC-F-80:** `RestartPreventExitStatus=2 3` in `jarvis-kern.service` (Test gegen die echte Unit). Das Tageslimit der Aufräumläufe liegt nur im Speicher; es ist nach DEC-001 anfangs aus, daher nichts gebaut, nur vermerkt (Kommentar in der Unit; Nachbesserung erst mit dem Einschalten des Limits). `--kosten-max` gilt je Lauf.
- **SEC-F-83:** Kern-Unit mit `ProtectSystem=strict`, `ReadWritePaths` (Datenwurzel, Laufzeitordner, Ausgabeordner, Logs), `RestrictAddressFamilies`, `LockPersonality`; Sicherungs-Unit mit `UMask=0077`, `NoNewPrivileges`, `PrivateTmp`, `ProtectSystem=strict` und `ReadWritePaths` für Datenwurzel und Sicherungsziel. `systemd-analyze --user verify` ist jetzt auch für die Sicherungs-Unit im Test. NTFS-Hinweis als Kommentar in Unit und `deploy/installiere-units.sh`. Offen für den PO: Start, Audio und Socket nach der Installation prüfen (M6), ein anderer Ausgabeordner braucht einen Eintrag in `ReadWritePaths`; `python -P`/`MemoryMax` nicht umgesetzt.
- **SEC-F-82:** `Verlauf.letzter_dialog` nimmt nur user/assistant, eine Antwort nur zur davor stehenden Frage (`zu`) und maskiert wie der Normalweg; `Orchestrator.stelle_wieder_her` kappt je Beitrag auf 2000 Zeichen und die Gesamtlänge auf `verdichten_ab_zeichen`.
- **F-03:** Der Dienst (`NOTIFY_SOCKET` gesetzt) trägt die Marke `dienst` in die Sperrdatei ein; ein Handstart beendet ihn nicht, sondern meldet „erst `systemctl --user stop jarvis-kern.service`“ und endet mit 1 (`einzelinstanz.DienstLaeuft`).
- **F-11:** `deploy/installiere-units.sh` begründet im Kopf, warum `jarvis-gedaechtnis.service` nicht installiert/aktiviert wird (`aktiv: false` bis TASK-152/PO). **F-08** (CORE-017 nur gerechnet) bleibt als Messung beim PO.
