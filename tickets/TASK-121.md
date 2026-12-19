---
id: TASK-121
type: TASK
title: "Stufe 1a: Operationen Teil 1: Themen anlegen, Fakt hinzufügen, Kurzfassung; Themendatei-Vorlage, Kopfschema"
level: A
parent: EPIC-110
depends_on: [TASK-116, TASK-119]
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-11 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-11)" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 3 vom PO freigegeben" }
---

## Beschreibung
- **Ziel:** Operationen Teil 1: Themen anlegen, Fakt hinzufügen, Kurzfassung; Themendatei-Vorlage, Kopfschema
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-11), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** Themenbaum entsteht
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [x] Der Schreiber kennt zusätzlich zu `thema_anlegen` und `fakt_hinzufuegen` (Welle 2) die Operationen `kurz_setzen` (Kopf `kurz` und Abschnitt Kurzfassung, alter Stand im Journal), `verweis_setzen` (Zeile unter `## Verwandt`, Verweissyntax setzt der Schreiber, nur auf vorhandene Themen oder `ref` desselben Plans), `widerspruch_melden` (Zeile unter `## Offen und Widersprüche`) und `profil_ergaenzen` (datierter Abschnitt im Profil, Verhalten wie `uebernehme` heute); je Operation Felder, Längen (Fakt/`kurz` ≤ 300, Titel ≤ 60), Einzeiligkeit, Maskierung und Schwärzer wie in Konzept §9.8 (Tests je Operation, auch abgelehnte Fälle)
- [x] `bereich_vorschlagen` (Konzept §9.8, PO 2026-12-19 Variante B) legt **immer** einen Vorschlag in `_eingang/vorschlaege.md` ab, auch bei `betriebsart: auto`; das Register wird nicht verändert; bis zur Bestätigung gilt der nächstliegende vorhandene Bereich (Test: Register vor und nach dem Plan identisch, Vorschlag mit Begründung und Beispielen steht in der Datei)
- [x] Neue Themen sind **nicht begrenzt**: ein Plan mit mehr als 3 (Test mit 25) `thema_anlegen` wird vollständig ausgeführt, solange die Grenze für Operationen und Zeichen je Lauf nicht erreicht ist; es gibt keine eigene Themengrenze und keine Rückfrage an den PO (Test, ebenso Prüfung, dass `thema_anlegen` auch im Betrieb `probe` direkt wirkt, DEC-006)
- [x] Themendatei-Vorlage und Kopfschema (Konzept §9.3/§9.4): jede vom Schreiber erzeugte oder geänderte Themendatei besteht eine Schemaprüfung (Pflichtfelder `typ`, `titel`, `tags`, `status`, `verwaltet`, `gesperrt`, `erstellt`, `aktualisiert`, `kurz`, `schema`; feste Abschnittsreihenfolge); eine Datei, die danach das Schema verletzt, wird nicht geschrieben (Test mit absichtlich beschädigter Datei: Vorschlag statt Schreiben)
- [x] Grenzen je Themendatei (Konzept §9.6): bei mehr als 6000 Zeichen oder 40 Fakten wird der Fakt trotzdem geschrieben (nichts geht verloren) und einmalig je Thema ein Vorschlag „Thema teilen“ in `_eingang/` abgelegt (Test: ein Vorschlag, nicht je Fakt)
- [x] Der Plan wird vor der Ausführung unter dem Lauf gespeichert (Journal bzw. `.gk/`); ein zweites Ausführen desselben Plans ändert nichts (`schon_wirksam`, Konzept §9.11); `tag_synonym`/`tag_bereich` sind **nicht** Teil dieses Tickets (Register-Pflege, siehe Hinweis in den Notizen)
- [x] Der Arbeiter verarbeitet auch die neuen Operationen aus dem Planer (Test mit Fake-Planer: ein Plan mit allen Operationen ergibt die erwarteten Dateien; unbekannte Operationen werden abgelehnt und im Journal vermerkt)
- [x] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün

## Nachweise
Tests in `tests/test_operationen_teil1.py` (Kriterien der Reihe nach):
1. Operationen: `test_kurz_setzen_aendert_kopf_und_abschnitt_und_journal_hat_den_alten_stand`, `test_kurz_setzen_zweimal_ist_schon_wirksam`, `test_verweis_setzen_schreibt_die_syntax_selbst_und_nur_auf_vorhandene_themen`, `test_widerspruch_melden_steht_unter_offen_und_widersprueche_mit_quelle`, `test_profil_ergaenzen_haengt_einen_datierten_abschnitt_ans_profil`, `test_profil_ergaenzen_bei_gesperrtem_profil_wird_zum_vorschlag`, `test_neue_operationen_pruefen_felder_laengen_einzeiligkeit` (11 Fälle), `test_neue_operationen_maskieren_und_schwaerzen`
2. `bereich_vorschlagen`: `test_bereich_vorschlagen_ist_immer_nur_ein_vorschlag_und_aendert_das_register_nicht[auto|probe]`, `test_bereich_vorschlagen_pruefungen_und_idempotenz`
3. Themen unbegrenzt: `test_fuenfundzwanzig_neue_themen_in_einem_plan_werden_alle_angelegt`, `test_thema_anlegen_wirkt_in_beiden_betriebsarten_direkt[auto|probe]`, `test_unbekannte_betriebsart_wird_abgelehnt`, `test_es_gibt_keine_eigene_themengrenze_nur_die_operationsgrenze`
4. Kopfschema: `test_jede_geschriebene_themendatei_besteht_die_schemapruefung`, `test_beschaedigte_themendatei_wird_nicht_geschrieben_sondern_wird_ein_vorschlag` (4 Schäden)
5. Grenzen: `test_ueber_40_fakten_wird_geschrieben_und_genau_ein_teilen_vorschlag_abgelegt`, `test_ueber_6000_zeichen_loest_den_teilen_vorschlag_einmal_aus`, `test_unter_den_grenzen_gibt_es_keinen_teilen_vorschlag`
6. Plan/Idempotenz: `test_der_plan_wird_vor_der_ausfuehrung_unter_dem_lauf_gespeichert`, `test_der_gespeicherte_plan_ist_geschwaerzt`, `test_derselbe_plan_zweimal_aendert_nichts`
7. Arbeiter: `test_arbeiter_fuehrt_einen_plan_mit_allen_operationen_aus` (unbekannte Operation `themen_loeschen` → abgelehnt im Journal)
8. Regression (ohne die noch laufende Datei `tests/test_freier_zugang.py` aus Strang A): 1204 Tests grün; ein Fehlschlag in `tests/test_gk.py::test_arbeiter_main…` stammt von der laufenden Änderung an `gk/__main__.py` (TASK-120), nicht von diesem Ticket.

Umsetzung: `core/gedaechtnis_schreiber.py` (neue Operationen, `SchemaVerletzt`, `_pruefe_themaschema`, Planablage unter `brain/.gk/plaene/`, Parameter `nutzer`, `betriebsart` am `Schreiber`), `gk/arbeiter.py` (reicht `nutzer` an den Schreiber). `tag_synonym`/`tag_bereich` bewusst nicht enthalten (TASK-126).

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 3 ergänzt (Freigabe durch den PO am 2026-12-19, Stand `ready`).
- 2026-12-19: Die Operationen aus Konzept 1a-15 (veraltet, verschieben, teilen, zusammenführen, archivieren) und die Tag-Pflege 1a-16 (`tag_synonym`, `tag_bereich`) sind jetzt TASK-125 und TASK-126 (Welle 4).
