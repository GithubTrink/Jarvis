---
id: TASK-133
type: TASK
title: "Stufe 1a: Prozessaufsicht: Unit `jarvis-gedaechtnis`, Priorität, Dateirechte, getrennte Schlüssel, Startprüfung"
level: C
parent: EPIC-110
depends_on: [TASK-119, TASK-120, TASK-141, TASK-146]
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-23 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-23)" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 4 / Härtung vom PO freigegeben ('ist so freigegeben')" }
  - { ts: 2026-12-19T00:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "gestartet" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Umsetzung fertig, Gerätetest durch PO offen" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: note, note: "Review F-01 (hoch) behoben: Prüfpunkt Konfiguration wertet Konfigurationswarnungen aus (unsicher), KonfigFehler ergibt fehlt/Exit 1 ohne Traceback; ARCH-007 Pfad systemd/ (F-07)" }
  - { ts: 2026-12-20T03:10:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker (Nachtest F-01) und Security-Audit bestanden; Gerätetest bleibt beim PO; Folgeticket TASK-151 (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Prozessaufsicht: Unit `jarvis-gedaechtnis`, Priorität, Dateirechte, getrennte Schlüssel, Startprüfung
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-23), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** SIC-18
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [x] Unit-Datei `systemd/jarvis-gedaechtnis.service` im Repo (Benutzer-Unit, Vorbild `jarvis-sicherung.service`): `ExecStart` mit `.venv/bin/python -m jarvis.gk`, `Restart=on-failure` mit `RestartSec`, `Nice=19`, `CPUSchedulingPolicy=idle`, `IOSchedulingClass=idle`, `UMask=0077`, `NoNewPrivileges=yes`, `PrivateTmp=yes`, `ProtectSystem=strict` mit `ReadWritePaths` nur für die Datenwurzel; `Environment` nur `JARVIS_HOME`; **keine** Schlüsselvariablen und kein Verweis auf die Anthropic-Schlüsseldatei (Test: Datei wird geparst, Pflichtschlüssel vorhanden, verbotene Namen fehlen; `systemd-analyze verify` nur, wenn das Programm vorhanden ist, sonst übersprungen). **Installieren und Aktivieren (`systemctl --user …`) macht nur der Mensch**; eine Anleitung steht in `docs/` (kein Installationsskript, das ohne Rückfrage aktiviert)
- [x] Konfiguration `gedaechtnis_ki.start: kern | extern` (Vorgabe `kern` = heutiges Verhalten, Kindprozess des Kerns bei `aktiv: true`); bei `extern` startet der Kern **keinen** Arbeiter und verlässt sich auf Unit, Herzschlag und Rückfall; ungültige Werte werden vom Schema abgelehnt (Tests mit Fake-Popen: `kern` 1 Start, `extern` 0 Starts, `aktiv: false` 0 Starts in beiden Fällen)
- [x] Kindprozess-Aufsicht (Betrieb `kern`): Beendet sich der Kern, wird der Arbeiter mit SIGTERM beendet (Frist, danach SIGKILL); stürzt der Arbeiter ab, startet der Kern ihn höchstens 3-mal je Stunde mit wachsender Pause neu, danach Hinweis an die Anzeige und Rückfall auf das bisherige Verfahren (Tests mit Fake-Prozess und Fake-Uhr; das Verhalten des Dialogs bleibt bei Ausfall unverändert)
- [x] Priorität im Arbeiter selbst (gilt in beiden Betriebsarten): `os.nice(19)` statt heutigem `10` und, soweit das System es erlaubt, `SCHED_IDLE`; Fehler dabei sind nicht fatal und werden einmal protokolliert; der Arbeiter setzt zu Beginn `umask(0o077)` (Tests mit ersetzten Systemaufrufen)
- [x] Dateirechte (Überschneidung mit TASK-141: Datenwurzel 0700, Dateien unter `brain/.gk` 0600 gehören dorthin, hier **nur** die Teile des Arbeiters): `~/.jarvis/gk/` wird mit 0700, Dateien darin mit 0600 angelegt, auch bei gesetzter `umask 022` (Test); die Abhängigkeit zu TASK-141 ist in `depends_on` eingetragen
- [x] Getrennte Schlüssel nach SIC-18, doppelt abgesichert: (a) Regressionstest, dass die Umgebung des Kindprozesses (`starte_arbeiter`) weder `ANTHROPIC*` noch einen anderen Schlüssel enthält und der Kern den OpenRouter-Schlüssel nie liest; (b) der Arbeiter bricht beim Start mit Exit-Code ≠ 0 und Meldung **ohne Wert** ab, wenn in seiner Umgebung eine Variable mit Präfix `ANTHROPIC` steht (Schutz gegen eine falsch eingerichtete Unit) (Tests)
- [x] Startprüfung `python -m jarvis.gk --pruefe` (kein Netzaufruf, keine Schlüsselwerte lesen oder ausgeben): prüft Konfiguration, Datenwurzel (vorhanden, Rechte 0700), Schlüsseldatei am konfigurierten Pfad (vorhanden, Rechte 0600, Eigentümer = aktueller Benutzer, kein Symlink – nur per `stat`), Zugangsordner schreibbar, freie Plattenplatzgrenze; je Punkt `ok`/`fehlt`/`unsicher`, Exit-Code 0/1; beim normalen Start läuft dieselbe Prüfung, bei `fehlt`/`unsicher` startet der freie Zugang nicht, der Kern arbeitet wie bisher und die Anzeige erhält **einmal** einen Hinweis (Tests mit temporärem Konfigurationsordner und selbst angelegten Attrappen-Dateien, Rechte 0644 → `unsicher`)
- [x] Zwei Instanzen: Startet die Unit, während der Kindprozess läuft (oder umgekehrt), bricht die zweite Instanz sauber ab – der Instanzschutz selbst (Sperrdatei) wird in TASK-146 (SEC-F-19) gebaut; dieses Ticket hängt davon ab und ergänzt nur den Test mit beiden Startwegen
- [x] `docs/adr/ARCH-007-prozessaufsicht.md` ist um die zweite Unit ergänzt (Priorität, Rechte, Neustart, Startwege `kern`/`extern`); Anforderung SIC-18 ist in `docs/requirements.md` mit Prüfung und Nachweis verknüpft; Threat Model und Rechtematrix folgen in TASK-137
- [ ] Gerätetest (PO, nach Umsetzung): Unit von Hand installieren (`systemctl --user link`/`enable`), `start: extern` setzen, Neustart des Rechners bzw. der Sitzung, `systemctl --user status jarvis-gedaechtnis` und `python -m jarvis.gk --pruefe` prüfen; Ergebnis im Ticket vermerken
- [x] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Abgrenzung: Der Startweg als Kindprozess bei `aktiv: true`, die minimale Umgebung und die Rechteprüfung der Schlüsseldatei bestehen seit TASK-120 (`core/gk_start.py`, `gk/schluessel.py`); dieses Ticket ergänzt Unit, Betriebsart, Neustartregel, Priorität und Startprüfung. TASK-142 (letztes Kriterium „Startweg festgelegt“) ist damit zu klären: Startweg = diese Betriebsarten.
- 2026-12-19: Akzeptanzkriterien Welle 4 ergänzt (Stand `backlog`, Freigabe durch den PO am 2026-12-19, Stand `ready`).
- PO-Entscheidung 2026-12-19 (DEC-008): Vorgabe `start: kern`; `extern` optional, Installation der Unit durch den PO.
- 2026-12-20: Umsetzung abgeschlossen, Status review. PO-Freigaben: (a) ungültiger `start`-Wert ergibt Warnung und Standard `kern` (wie `betriebsart`), nicht Abbruch; (b) `systemd-analyze verify` läuft im Test mit dem echten HOME; (c) Kommentar in der Unit ohne den Begriff „Anthropic“ (Test verbietet ihn).
- Zwei Instanzen: `tests/test_prozessaufsicht.py::test_zweite_instanz_bricht_sauber_ab_egal_ob_kern_oder_unit_zuerst_lief` (Einzellauf und Dauerbetrieb gegen `gk/sperre.py` aus TASK-146).

## Nachweise
- Nacharbeit Review F-01 (2026-12-20): Tests zuerst, rot (2 failed: `test_pruefung_ungueltige_nutzerdatei_ist_nicht_ok_und_nennt_keinen_wert` mit TypeError auf `warnungen`, `test_pruefe_aufruf_mit_kaputtem_standard_meldet_fehlt_und_exit_1_ohne_traceback` mit ungefangenem `KonfigFehler`), danach grün. Dazu `test_pruefe_aufruf_mit_ungueltiger_nutzerdatei_gibt_exit_1`. `gk/pruefung.py` (`_konfiguration`, `konfig_fehler_punkt`, Parameter `warnungen`), `gk/__main__.py` fängt `KonfigFehler`. Die Meldung nennt nur Datei und Schlüssel, nie Grund, Wert oder Pfad. F-02 (Sperre vor Schlüssellesen) bewusst nicht umgesetzt, bleibt als Hinweis offen. ARCH-007 Pfad auf `systemd/` korrigiert (F-07).
- Tests: `tests/test_prozessaufsicht.py` (40 grün), Unit-Prüfung mit `systemd-analyze --user verify` grün; Anleitung `docs/gedaechtnis-dienst.md`; ARCH-007 und SIC-18 in `docs/requirements.md` verknüpft.
- Gesamtsuite `-m "not langsam and not zeit"`: grün (ein Durchlauf zeigte 4 vorübergehende Fehler in `test_operationen_teil1`/`test_planer_haertung` während paralleler Änderungen an TASK-144; Wiederholung grün).
- `test_app_startet_den_arbeiter_…`: kein Fehler; der erste App-Test eines Laufs braucht auf dem Netzlaufwerk ca. 23 s (Kaltstart), das 60-s-Zeitlimit wurde nur unter Last erreicht.
- Offen: Gerätetest durch den PO (Unit installieren, `start: extern`, Neustart, `systemctl --user status`, `--pruefe`).
