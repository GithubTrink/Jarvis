# ARCH-007 Prozessaufsicht, Neustart und zeitgesteuerte Läufe

- Status: **entschieden** (Gate G2 freigegeben durch PO am 2026-12-16; Security-Review R10 bestätigt mit Auflagen)
- Datum: 2026-12-16
- Ticket: EPIC-002 (P3)
- Grundlage: NFA-05, MEM-12; SWR-CORE-017, SWR-UI-001, SWR-MEM-005, SWR-VOICE-003; konzept §11; ARCH-001 (echo-cancel dauerhaft geladen)

## Kontext
Jarvis wird gestartet (von Hand oder per Autostart bei der Anmeldung) und läuft dauerhaft; nach einem Absturz startet er ≤ 10 s neu und setzt den Dialog fort; fällt die Anzeige aus, läuft der Kern weiter. Es gibt keinen Befehl zum Beenden. Die Sicherung läuft nächtlich; schläft der Laptop, muss sie nachgeholt werden. Die PipeWire-Echo-Unterdrückung muss vor dem Kern bereitstehen.

## Optionen
**A – systemd-User-Units** (`systemctl --user`): je ein Dienst für Kern und Anzeige, Timer für die Sicherung.
**B – Eigener Aufseherprozess in Python** (startet Kern und Anzeige, überwacht sie).
**C – Desktop-Autostart (`~/.config/autostart/*.desktop`)** ohne Neustart-Logik.

## Entscheidungsvorschlag
**A.**

| Unit | Inhalt (Entwurf) |
|---|---|
| `jarvis-kern.service` | `Type=notify`, `Restart=always`, `RestartSec=1`, `WatchdogSec=30` (Kern meldet sich über `NOTIFY_SOCKET`, ohne Zusatzbibliothek), `EnvironmentFile=` auf die `.env` (Entwicklung: Projektstamm; nicht im Repo), `After=pipewire.service wireplumber.service`, `PartOf=graphical-session.target`, `WantedBy=graphical-session.target`; `UMask=0077`; `StartLimitIntervalSec=60`, `StartLimitBurst=10` |
| `jarvis-anzeige.service` | `Restart=always`, `RestartSec=1`, `After=graphical-session.target`, **kein** `Requires=` auf den Kern (unabhängig), Umgebung `DISPLAY` aus der Sitzung (`systemctl --user import-environment DISPLAY XAUTHORITY` bzw. GNOME setzt sie) |
| `jarvis-sicherung.service` + `.timer` | `OnCalendar=*-*-* 03:00`, `Persistent=true` (holt verpassten Lauf nach dem Aufwachen nach), `Nice=10`, `IOSchedulingClass=idle`; Fehler → Protokoll, kein Einfluss auf den Kern |
| echo-cancel | PipeWire-Konfiguration `~/.config/pipewire/pipewire.conf.d/jarvis-echo-cancel.conf` (Modul dauerhaft geladen, benannte Quelle/Senke); Kern prüft beim Start, ob die Quelle existiert, sonst Statusmeldung „Echo-Unterdrückung fehlt“ und **kein** Zuhören (sonst unterbricht Jarvis sich selbst) |

- Absturz = Prozessende mit Fehler oder Signal, Hänger = Watchdog-Ablauf; beides führt zum Neustart. Ein „sauberes Ende“ gibt es im Betrieb nicht (`Restart=always`).
- Zustand für den Neustart kommt aus `zustand.sqlite`/Wortlaut (ARCH-006); die Anzeige verbindet sich neu und erhält `zustand_voll` (ARCH-005).
- Schläft der Rechner, pausieren die Prozesse; nach dem Aufwachen prüft der Kern Tages-/Monatswechsel und Aufbewahrung.
- Die Unit-Dateien liegen im Repo unter `systemd/`; aktivieren (`systemctl --user enable`) macht der Mensch.

### Ergänzung Stufe 1a: zweite Unit `jarvis-gedaechtnis.service` (TASK-133, SIC-18, DEC-008)
Der Gedächtnis-Arbeiter (`python -m jarvis.gk`) ist ein eigener Prozess mit niedrigster Priorität. Datei: `systemd/jarvis-gedaechtnis.service` (Benutzer-Unit; installieren und aktivieren macht der Mensch, siehe `docs/gedaechtnis-dienst.md`).

| Punkt | Festlegung |
|---|---|
| Priorität | `Nice=19`, `CPUSchedulingPolicy=idle`, `IOSchedulingClass=idle`; der Arbeiter setzt dasselbe beim Start selbst (`nice 19`, `SCHED_IDLE`, Fehler nicht fatal, einmal gemeldet) – auch im Betrieb `kern` |
| Rechte | `UMask=0077`, `NoNewPrivileges=yes`, `PrivateTmp=yes`, `ProtectSystem=strict`, `ReadWritePaths=%h/.jarvis`; unter `gk/` nur 0700/0600 |
| Umgebung | nur `JARVIS_HOME`; kein `EnvironmentFile`, keine Schlüsselvariablen; der Arbeiter bricht ab, wenn eine Variable mit Präfix `ANTHROPIC` gesetzt ist |
| Neustart | Unit: `Restart=on-failure`, `RestartSec=30`, höchstens 5 Starts je Stunde. Betrieb `kern`: `ArbeiterAufsicht` im Kern startet nach Absturz mit Pausen 5/30/120 s, höchstens 3 Neustarts je Stunde, danach ein Hinweis und Rückfall auf das bisherige Verfahren |
| Startwege | `start: kern` (Vorgabe): Kindprozess des Kerns. `start: extern`: der Kern startet nichts, die Unit läuft getrennt. Genau einer ist aktiv; die Doppelstart-Sperre liefert TASK-146 |
| Startprüfung | `python -m jarvis.gk --pruefe` und beim normalen Start (nur bei `aktiv: true`): Konfiguration, Datenwurzel 0700, Schlüsseldatei (nur `lstat`: 0600, eigener Benutzer, keine Verknüpfung), Zugangsordner, Plattenplatz. Befund `fehlt`/`unsicher` → freier Zugang startet nicht, ein Hinweis, der Kern arbeitet wie bisher |

## Bedingungen und Folgerungen (unabhängig von der Wahl)
- Neustartzeit messen (Ziel ≤ 10 s bis „hört zu“; Modelle laden ~2–3 s, zu messen).
- Integrationstest SWR-CORE-017 läuft mit einem Test-Aufseher (Prozess beenden, Neustart beobachten), nicht mit dem systemd der Entwicklungsmaschine.

## Prüfpunkte vor der Freigabe

| # | Prüfpunkt | Stand |
|---|---|---|
| 1 | Startet `graphical-session.target` unter Zorin/GNOME (X11) die User-Units zuverlässig nach der Anmeldung? | offen (Umsetzung) |
| 2 | Pfad zur `.env` im Betrieb (Projektstamm vs. `~/.config/jarvis/jarvis.env` mit `0600`) – bis zur KeePassXC-Anbindung | entschieden: `~/.config/jarvis/jarvis.env`, 0600, ext4 (PO 2026-12-16, Review A-5) |

## Alternativen, nicht weiterverfolgt
- B: baut nach, was systemd kann; eigener Aufseher kann selbst abstürzen.
- C: kein Neustart nach Absturz (verletzt NFA-05).

## Konsequenzen
- Abhängigkeit vom systemd-User-Dienst (vorhanden, systemd 255).
- Wiederherstellung und Sicherung sind getrennte Prozesse – ein fehlendes Netzlaufwerk berührt den Dialog nicht (SWR-MEM-005).

## Entscheidung
Tech Lead: ______ · Datum: ______ · Entscheidung: A / B / C / weitere Prüfung
