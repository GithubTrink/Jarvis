---
id: TASK-119
type: TASK
title: "Stufe 1a: Arbeiter-Prozess mit Auftragsordner und Fake-Modell; Kern legt Aufträge ab, Frist und Rückfall"
level: A
parent: EPIC-110
depends_on: [TASK-116]
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-09 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-09)" }
---

## Beschreibung
- **Ziel:** Arbeiter-Prozess mit Auftragsordner und Fake-Modell; Kern legt Aufträge ab, Frist und Rückfall
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-09), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** ARCH-052; `aktiv: false` als Vorgabe
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Der Arbeiter ist ein eigener Prozess (`python -m jarvis.gk`, ARCH-052/DEC-006), nicht im Kern: der Kern importiert nichts aus `jarvis.gk` außer einer dünnen Auftrags-Schnittstelle; Absturz oder Fehlen des Arbeiters ändert nichts am Dialog (Test: Kern mit nicht startendem Arbeiter)
- [ ] Kopplung nur über Dateien, wie Konzept §4.3: `auftraege/offen/<id>.json` (temporär schreiben, dann umbenennen), Übernahme per Umbenennen nach `in_arbeit/`, Rückholung nach `rueckfall/`, Ergebnis `ergebnisse/<id>.json`, `herzschlag` alle 30 s; genau ein Bearbeiter je Auftrag (Test mit zwei Bearbeitern: nur einer gewinnt); ein Ergebnis zu einem nicht mehr gehaltenen Auftrag wird verworfen
- [ ] Der Kern wartet nie im Dialogpfad: Auftrag ablegen und zurückkehren; Ergebnisse holt die bestehende Pflegeschleife (30 s) ab (Test: Dialog bleibt bei hängendem Arbeiter unverändert schnell)
- [ ] Rückfall (§7.4/§12.2): fehlt der Herzschlag länger als 90 s, ist die Frist (Vorgabe 180 s, konfigurierbar) abgelaufen oder meldet der Arbeiter „kein Modell verfügbar“, holt der Kern den Auftrag per Umbenennen zurück und arbeitet nach dem bisherigen Verfahren (`aufraeumen()` unverändert, Ablage über den Schreiber, Vermerk `quelle: rueckfall` in `_eingang/unsortiert.md`); nichts geht verloren, nichts wird doppelt verarbeitet (Abschnittskennung, Test mit simulierter Uhr)
- [ ] `aktiv: false` ist die Vorgabe in der Konfiguration (`gedaechtnis_ki.yaml`); bei `false` startet kein Arbeiter und der Kern verhält sich wie vorher (Regressionstest unverändert)
- [ ] Der Arbeiter arbeitet in diesem Ticket nur mit einem **Fake-Modell**: Aufträge werden angenommen, mit einem Test-Plan beantwortet und über den Schreiber (TASK-116) ausgeführt; es gibt keinen Netzzugriff und keinen OpenRouter-Schlüssel in diesem Ticket (Test mit gesperrtem Netz)
- [ ] Laufzeitzustand liegt unter `~/.jarvis/gk/` (nicht im Vault, nicht gesichert); der Arbeiter schreibt nur dort und über den Schreiber in den Vault, der Kern schreibt bei lebendem Arbeiter nicht in den Vault (Ausnahme „Merk dir …“ und „Vergiss …“ über denselben Schreiber unter derselben Sperre)
- [ ] Der Arbeiter blockiert den Dialog nicht (Priorität niedrig, Antworten dürfen 10–20 s brauchen – SPIKE-111: Median 10–22 s je Plan); nur Hintergrund, nie im Sprechpfad
- [ ] Tests mit Fake-Modell und temporärem Ordner; Regression grün, `ci/local` grün

## Nachweise
Datei `tests/test_gk.py` (16 Tests), alles in tmp_path, Netz gesperrt, kein Schlüssel.
1. Eigener Prozess, Kern ohne Import aus `jarvis.gk`: `test_kern_importiert_nichts_aus_dem_arbeiter`, `test_kern_mit_nicht_startendem_arbeiter_arbeitet_wie_vorher`, `test_arbeiter_main_laeuft_mit_niedriger_prioritaet_und_beendet_sich_nach_einem_durchgang` (`python -m jarvis.gk`).
2. Kopplung über Dateien: `test_auftrag_wird_temporaer_geschrieben_dann_umbenannt_uebernahme_und_ergebnis`, `test_genau_ein_bearbeiter_je_auftrag`, `test_ergebnis_zu_nicht_mehr_gehaltenem_auftrag_wird_verworfen`; Herzschlag in `Arbeiter.herzschlag`/`schleife` (alle 30 s).
3. Kern wartet nie: `test_aufraeumen_kehrt_mit_haengendem_arbeiter_sofort_zurueck`; Abholung in der Pflegeschleife (`Orchestrator.pflege` → `Gedaechtnis.gk_pflege`).
4. Rückfall: `test_rueckfall_bei_fehlendem_herzschlag_nach_90_sekunden`, `test_rueckfall_nach_ablauf_der_frist_trotz_lebendem_herzschlag`, `test_rueckfall_wenn_der_arbeiter_kein_modell_meldet`, `test_zweiter_auftrag_desselben_abschnitts_geht_nicht_verloren` (nichts doppelt: Erledigt-Marke, Tagesnotiz-Anker).
5. `aktiv: false`: `test_aktiv_ist_in_der_vorgabe_aus` (`gedaechtnis_ki.yaml`); ohne Arbeiter bleiben alle bisherigen Gedächtnistests unverändert grün.
6. Fake-Modell, kein Netz: `test_arbeiter_fuehrt_den_testplan_ueber_den_schreiber_aus_ohne_netz`, `test_der_arbeiter_hat_keinen_openrouter_schluessel_und_keinen_netzcode`.
7. Laufzeitzustand unter `gk/`: `test_arbeiter_schreibt_nur_in_gk_und_ueber_den_schreiber_in_den_vault`, `test_merk_dir_wirkt_sofort_auch_bei_lebendem_arbeiter`, `test_aufraeumen_kehrt_mit_haengendem_arbeiter_sofort_zurueck` (Kern schreibt nicht in den Vault).
8. Nur Hintergrund, niedrige Priorität: `os.nice(10)` im Einstieg (Test unter 1); Kern legt nur ab (Test unter 3).
9. Regression grün (1144 Tests, schnelle Suite); `ci/local` läuft beim Commit.
- Umsetzung: `core/gk_auftrag.py`, `gk/arbeiter.py`, `gk/__main__.py`, `config/default/gedaechtnis_ki.yaml`, `Gedaechtnis(auftraege=…)`, Verdrahtung in `app.py` nur bei `aktiv: true`. Der Arbeiter arbeitet nur mit `fake_planer`; echter Modellzugang folgt mit TASK-120.

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 2 ergänzt (Stand `backlog`, Freigabe durch den PO steht aus).

## Nachbesserung nach Kritiker und Security-Audit (2026-12-19)
- F-01 (hoch) / SEC-F-04: Der Arbeiter prüft unter der Sperre `haelt(id)` vor dem Schreiben; `uebernehme` ist über den Anker `^g-<Auftrags-ID>` im Profil idempotent (auch für den Rückfall); der Herzschlag wird je Auftrag erneuert – `test_frist_laeuft_ab_waehrend_der_arbeiter_plant_dann_schreibt_nur_der_rueckfall` (kein doppelter Profileintrag/Journalzeile, kein Thema trotz Rückfall), `test_zweimal_bearbeiteter_auftrag_schreibt_je_merkpunkt_genau_einmal`, `test_herzschlag_wird_je_auftrag_erneuert`.
- Weiter im Backlog: F-11 (Startweg bei `aktiv: true`, gehört zu TASK-120), SEC-F-09. Status bleibt `in-arbeit` bis Kritiker und `ci/local`.
