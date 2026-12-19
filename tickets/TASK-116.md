---
id: TASK-116
type: TASK
title: "Stufe 1a: Gedächtnis-Schreiber: atomar, Sperre, Journal, Vorzustand; `gedaechtnis.py` schreibt darüber"
level: A
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-06 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-06)" }
---

## Beschreibung
- **Ziel:** Gedächtnis-Schreiber: atomar, Sperre, Journal, Vorzustand; `gedaechtnis.py` schreibt darüber
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-06), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** ARCH-054, Verhalten unverändert
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Alle Schreibzugriffe von `gedaechtnis.py` auf `MEMORY.md`, Profil, Tagesnotizen und Eingang laufen über den neuen Schreiber (ARCH-054, Konzept §9.12); das Verhalten nach außen bleibt unverändert (bestehende Gedächtnistests laufen unverändert grün, keine Abschwächung)
- [ ] Atomar: temporäre Datei im selben Ordner (Name beginnt mit `.`), `fsync`, Umbenennen; nach Abbruch bleibt kein Rest liegen und keine halbe Datei sichtbar (Test mit simuliertem Abbruch)
- [ ] Schreibsperre `~/.jarvis/brain/.gk/sperre` (`flock`, nur während einer Operationsgruppe); der Dialog liest ohne Sperre; zwei gleichzeitige Schreiber werden serialisiert (Test)
- [ ] Vorzustand: vor jeder Änderung Kopie nach `.gk/versionen/<lauf>/<pfad>` (30 Tage bzw. letzte 200 Läufe, Bereinigung getestet); Rücknahme-Journal `.gk/journal/<datum>.jsonl` mit `lauf, nr, zeit, op, datei, vorher_sha, nachher_sha, modell, status`, nur anhängend (Test: Zeilen werden nie verändert)
- [ ] Nie löschen: „Entfernen“ heißt Verschieben nach `.gk/papierkorb/<lauf>/` mit Journalzeile, endgültig erst durch die Aufbewahrung nach 30 Tagen; es gibt keine Operation, die Inhalt löscht (Test: Löschversuch endet im Papierkorb)
- [ ] Prüfungen je Operation (§9.8): Schema, bekannte Operation, Verweise nur auf Vorhandenes, Textlängen (Fakt ≤ 300, `kurz` ≤ 300, Titel ≤ 60), eine Zeile, `<`/`>` maskiert, keine Überschriften, keine Verweissyntax aus Modellhand, Schwärzer auf jedem Schreibweg, `quelle` muss ein Abschnitt aus dem Auftrag sein
- [ ] Grenzen je Lauf gelten für Operationen und geschriebene Zeichen, **nicht** für neue Themen: die Zahl neu angelegter Themen je Lauf ist unbegrenzt (PO 2026-12-19; bisher im Konzept: höchstens 3 – entfällt, Konzept §9.8 und §9.2 entsprechend anpassen); neue Themen brauchen keine Bestätigung
- [ ] Idempotenz (§9.11): Wiederholen derselben Operation wirkt nicht doppelt (Faktanker aus Prüfsumme, Laufkennung), Journal vermerkt es
- [ ] Mensch gewinnt: Zieldatei mit `gesperrt` oder geänderter Prüfsumme wird nicht überschrieben, die Operation wird zum Vorschlag (§10.4, Test mit „vom Menschen geänderter“ Datei)
- [ ] Der bisherige Schreibweg und Datenbestand (`MEMORY.md`, Profil) werden nicht automatisch umgeschrieben; Erststand wird vor dem ersten Lauf vollständig nach `.gk/versionen/erststand/` kopiert (Test)
- [ ] Tests mit temporärem Vault; Regression grün, `ci/local` grün

## Nachweise
Datei `tests/test_gedaechtnis_schreiber.py` (22 Tests), dazu `tests/test_gedaechtnis.py` unverändert grün.
1. Schreibwege über den Schreiber: `test_gedaechtnis_schreibt_ueber_den_schreiber_und_bleibt_nach_aussen_gleich` + alle Tests aus `test_gedaechtnis.py` (unverändert).
2. Atomar: `test_atomar_temporaere_datei_beginnt_mit_punkt_liegt_im_selben_ordner`, `test_abbruch_beim_umbenennen_hinterlaesst_weder_rest_noch_halbe_datei`.
3. Sperre: `test_zwei_gleichzeitige_schreiber_werden_serialisiert`, `test_lesen_braucht_keine_sperre`.
4. Vorzustand/Journal/Bereinigung: `test_vorzustand_und_journal_nur_anhaengend`, `test_bereinigung_nach_30_tagen_und_nach_200_laeufen`.
5. Nie löschen: `test_loeschversuch_endet_im_papierkorb`, `test_papierkorb_wird_nach_30_tagen_geleert`, `test_es_gibt_keine_operation_die_inhalt_loescht`.
6. Prüfungen: `test_pruefung_lehnt_ungueltige_operationen_ab` (7 Fälle), `test_fakt_pruefungen_laenge_quelle_verweis`, `test_schwaerzer_laeuft_auf_jedem_schreibweg`, `test_pfade_ausserhalb_werden_abgelehnt`, `test_auffaelliger_text_wird_nur_vorschlag`.
7. Grenzen: `test_grenze_gilt_fuer_operationen_nicht_fuer_neue_themen`, `test_grenze_geschriebene_zeichen`; Konzept §9.8 angepasst (Parent, 2026-12-19).
8. Idempotenz: `test_wiederholte_operation_wirkt_nicht_doppelt`.
9. Mensch gewinnt: `test_gesperrte_datei_wird_nicht_ueberschrieben_sondern_zum_vorschlag`, `test_vom_menschen_geaenderte_datei_wird_nicht_ueberschrieben`.
10. Erststand: `test_erststand_wird_vor_dem_ersten_lauf_vollstaendig_kopiert_und_nichts_umgeschrieben`.
11. Temporärer Vault in allen Tests; Regression grün (außer `test_unterprozess` wegen fremder Datei `core/pdf.py`, TASK-127); `ci/local` läuft beim Commit.
- Umsetzung: `src/jarvis/core/gedaechtnis_schreiber.py`; Operationen nur `thema_anlegen`, `fakt_hinzufuegen` (Rest: TASK-121). Altbestand bleibt unter `memory/`, `verlauf/`; neue Themen unter `brain/memory/themen/`.

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.

## Notiz 2026-12-19 (PO)
- Neue Themen ohne Obergrenze je Lauf; neue Bereiche nur als Vorschlag (`bereich_vorschlagen`, Bestätigung durch den PO) – siehe DEC-006 Ergänzung.
- 2026-12-19: Akzeptanzkriterien Welle 2 ergänzt (Stand `backlog`, Freigabe durch den PO steht aus).

## Nachbesserung nach Kritiker und Security-Audit (2026-12-19)
Funde aus `docs/reviews/REVIEW-2026-12-19-gedaechtnis-116-119.md` und `docs/reviews/SECURITY-2026-12-19-welle2.md`, Tests zuerst:
- F-02 / SEC-F-01 (hoch): Titel mit Schlüssel, E-Mail oder Telefonnummer wird abgelehnt, nichts davon in Dateiname, Journal, `stand.json` – `test_titel_mit_geheimnis_wird_abgelehnt_und_steht_in_keinem_dateinamen` (3 Fälle, Schlüssel zusammengesetzt).
- F-03: ungültiger Name lehnt nur die Operation ab – `test_ungueltiger_name_lehnt_nur_die_operation_ab_der_lauf_geht_weiter`.
- F-04 / SEC-F-06: „Mensch gewinnt“ auf `merke`, `aufraeumen` und Rückfall wird zum Vorschlag in `_eingang/vorschlaege.md`, definierte Antwort („Das Profil ist gesperrt, ich habe es als Vorschlag abgelegt.“), keine Wiederholung bei jeder Pflege – `test_merk_dir_bei_gesperrtem_profil_wird_zum_vorschlag_ohne_ausnahme`, `test_aufraeumen_bei_gesperrtem_profil_wirft_nicht_und_legt_den_merkpunkt_als_vorschlag_ab`, `test_rueckfall_bei_gesperrtem_profil_wiederholt_sich_nicht_bei_jeder_pflege`.
- F-06: Papierkorb überschreibt nie (`.2`, `.3`) – `test_zweimal_aus_derselben_datei_entfernen_ueberschreibt_den_papierkorb_nicht`.
- SEC-F-07: Unicode-Zeilentrenner werden abgelehnt – `test_unicode_zeilentrenner_im_fakt_werden_abgelehnt` (5 Fälle).
- Wächtertest `tests/test_verlauf.py` prüft den neuen Wortlaut-Pfad `<wurzel>/wortlaut/` und die Vorbedingung.
- Weiter im Backlog: F-05, F-07, F-08, F-09, F-11, SEC-F-02/03/05/08/09/10/11. Status bleibt `in-arbeit` bis Kritiker und `ci/local`.

## Nachbesserung 2 (zweite Prüfrunde, 2026-12-19)
- Slug-Umgehung der Titelprüfung (U+200B): `_titel_ohne_geheimnis` prüft Titel **und** `slug(titel)` mit Schwärzer, Tag-Sperrmuster und Telefonspur. Test: `test_verschleierter_titel_mit_nullbreitem_zeichen_wird_abgelehnt_und_steht_in_keinem_namen`.
- „Vergiss …“ bei gesperrtem Profil: `entferne_zeilen` prüft „Mensch gewinnt“ vor dem Papierkorb (keine Datei angelegt), `Gedaechtnis.vergiss` fängt `MenschGewinnt` ab (`-1`), der Orchestrator antwortet „Das Profil ist gesperrt, ich habe nichts entfernt.“ Tests: `test_vergiss_bei_gesperrtem_profil_wirft_nicht_und_hinterlaesst_keine_papierkorbdatei`, `test_vergiss_bei_gesperrtem_profil_antwortet_verstaendlich`.
- Schnelle Regression 1167 grün, ruff sauber; `ci/local` beim Commit.
