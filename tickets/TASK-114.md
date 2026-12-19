---
id: TASK-114
type: TASK
title: "Stufe 1a: Tag-Normalform und Tag-Register (lesen, zählen, Kandidaten)"
level: A
parent: EPIC-110
depends_on: [TASK-113]
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-04 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-04)" }
---

## Beschreibung
- **Ziel:** Tag-Normalform und Tag-Register (lesen, zählen, Kandidaten)
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-04), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** ARCH-055
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [x] Normalform (Konzept §8.3) wird im Kern erzwungen, nicht im Prompt: Kleinbuchstaben, NFC, Leerzeichen und Unterstrich → Bindestrich, erlaubte Zeichen (Buchstaben inkl. ä ö ü ß, Ziffern, `-`, `/`), höchstens zwei Ebenen (`a/b/c` → `a/b` + `c`), mindestens ein Buchstabe, Länge 2–40, höchstens 5 Tags je Wortwechsel und höchstens 2 neue (Tabellentest je Regel mit den Beispielen aus §8.3)
- [x] Gesperrte Muster werden verworfen: Schlüssel-ähnliche Zeichenfolgen, E-Mail-Adressen, Telefonnummern, reine Zahlen; Ausnahmeliste im Register (`c++` → `cpp`) (Tests)
- [x] Register `~/.jarvis/brain/.gk/tags.json` (Schema 1, §8.4): Status `kandidat`, `aktiv`, `ersetzt`, `ruhend`, `fest`; Felder `synonyme`, `thema`, `erst`, `zuletzt`, `anzahl`, `quelle`; Synonyme werden beim Lesen aufgelöst, der Wortlaut nie umgeschrieben (Test)
- [x] Übergänge als Regel testbar: `kandidat` → `aktiv` nach 3 Vorkommen an 2 verschiedenen Tagen (simulierte Uhr), `aktiv` → `ruhend` nach 90 Tagen ohne Nutzung, `ruhend` → `aktiv` bei Wiederverwendung; Tags mit Status `fest` ändert der Kern nie
- [x] Der Kern schreibt Zähler und Kandidaten nur als Anhang in `.gk/tag-zugang.jsonl` (atomar anhängen, keine Schreibkonflikte mit dem Arbeiter); das Zusammenführen ins Register ist nicht Teil dieses Tickets, das Lesen ohne Sperre ist möglich (Test mit zwei Schreibern)
- [x] Tag-Vorrat für den Prompt: die häufigsten 60 aktiven und festen Tags, stabil sortiert, je Abschnitt eingefroren (ändert sich innerhalb eines Abschnitts nicht, Test); Ausgabe als eine Zeile, damit der Zwischenspeicher wirksam bleibt
- [x] **Neue Bereiche** (oberste Ebene, die nicht im Startvorrat `technik, haushalt, familie, gesundheit, arbeit, freizeit, finanzen, projekt, jarvis` stehen) werden nie automatisch aktiv: Tags mit unbekanntem Bereich bleiben `kandidat` und tauchen nicht als Bereich im Vorrat auf; ein Vorschlag für einen neuen Bereich ist ein Arbeiter-Thema (spätere Tickets, `bereich_vorschlagen`), hier nur das Datenmodell (Feld/Status, der Vorschläge trägt) und der Test, dass der Kern keinen Bereich selbst anlegt (PO 2026-12-19, Variante B)
- [x] `~/.jarvis/brain/memory/Tags.md` wird als lesbare Übersicht aus dem Register erzeugt (nicht von Hand zu pflegen; Änderungen des Menschen an `fest`-Tags nur über die dort vorgesehene Stelle) – Test: Erzeugung ist deterministisch und idempotent
- [x] Tests mit simulierter Uhr und temporärem Ordner; Regression grün, `ci/local` grün

## Nachweise
Tests in `tests/test_tags.py` (Kriterien der Reihe nach):
1. Normalform: `test_normalform_je_regel` (19 Fälle: NFC, Bindestriche, ä ö ü ß, zwei Ebenen, mindestens ein Buchstabe, Länge 2–40, `c++` → `cpp`), `test_hoechstens_fuenf_tags_und_zwei_neue_je_wortwechsel`, `test_doppelte_tags_werden_zusammengefasst`
2. Gesperrte Muster: `test_gesperrte_muster_werden_verworfen` (E-Mail, Schlüssel, Telefon, lange Zeichenfolgen, JWT), `test_ein_registrierter_schluessel_wird_verworfen`, `test_normale_woerter_mit_zahlen_bleiben_erlaubt`, `test_ausnahmeliste_kommt_aus_dem_register`
3. Register: `test_register_wird_gelesen_und_synonyme_beim_lesen_aufgeloest`, `test_fehlendes_oder_kaputtes_register_ist_leer_und_wirft_nicht`, `test_der_kern_schreibt_das_register_nie_und_laesst_wortlaut_tags_unberuehrt`
4. Übergänge (simulierte Zeit): `test_kandidat_wird_aktiv_nach_drei_vorkommen_an_zwei_tagen`, `test_zwei_vorkommen_an_zwei_tagen_reichen_nicht`, `test_aktiv_wird_ruhend_nach_90_tagen_und_bei_wiederverwendung_wieder_aktiv`, `test_fest_aendert_der_kern_nie`, `test_pflege_veraendert_die_eingabe_nicht`, `test_synonym_im_zugang_zaehlt_fuer_das_ziel`
5. Zugangsanhang: `test_zaehle_haengt_nur_an_den_zugang_an`, `test_zwei_schreiber_verlieren_und_zerreissen_keine_zeile`, `test_uhr_wird_fuer_zeitstempel_genutzt`
6. Vorrat: `test_vorrat_nimmt_die_haeufigsten_60_aktiven_und_festen_stabil_sortiert`, `test_feste_tags_gehoeren_in_den_vorrat`, `test_vorrat_ist_je_abschnitt_eingefroren`, `test_leeres_register_ergibt_leeren_vorrat`
7. Neue Bereiche: `test_startvorrat_der_bereiche`, `test_unbekannter_bereich_bleibt_kandidat_und_erscheint_nicht_im_vorrat`, `test_aktiver_eintrag_mit_unbekanntem_bereich_kommt_nicht_in_den_vorrat`, `test_bestaetigte_bereiche_stehen_im_register_und_vorschlaege_tragen_ein_eigenes_feld`, `test_der_kern_legt_nie_einen_bereich_an`
8. `Tags.md`: `test_tags_md_ist_deterministisch_und_idempotent`, `test_tags_md_ohne_register_ist_leer_aber_gueltig`
9. Regression grün; `ci/local` beim Commit.

Umsetzung: `src/jarvis/core/tags.py` (`normalisiere_tag`, `TagRegister`, `wende_zugang_an`, `pflege_status`). Das Zusammenführen des Zugangs ins Register und das Pflegen von `Tags.md` durch den Menschen (feste Tags) folgen in späteren Tickets (Arbeiter, TASK-131); hier nur die Regeln als reine Funktionen und die Erzeugung der Übersicht.

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.

## Notiz 2026-12-19 (PO)
- Neue Themen ohne Obergrenze je Lauf; neue Bereiche nur als Vorschlag (`bereich_vorschlagen`, Bestätigung durch den PO) – siehe DEC-006 Ergänzung.
- 2026-12-19: Akzeptanzkriterien Welle 2 ergänzt (Stand `backlog`, Freigabe durch den PO steht aus).
