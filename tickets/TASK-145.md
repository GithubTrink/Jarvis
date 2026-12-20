---
id: TASK-145
type: TASK
title: "Stufe 1a: Härtung Planer: Operationen je Auftragsart, Auffälligkeitsfilter, Gedächtnisblock abgrenzen"
level: B
parent: EPIC-110
depends_on: [TASK-121, TASK-120]
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde Welle 3 (Kritiker, Security-Audit 2026-12-19)"
  summary: "docs/reviews/SECURITY-2026-12-19-welle3.md SEC-F-12 (mittel; verschärft SEC-F-08 und SEC-F-11)"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten zu Welle 3" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "vom PO freigegeben (Anweisung: task 145 umsetzen)" }
  - { ts: 2026-12-19T23:30:00Z, by: R3, event: note, note: "Korrektur nach Kritiker (F-01..F-07) und Security-Audit (SEC-F-20..22): Filter NFKC/casefold, Mischschrift, mehr Muster, Merkpunkte geprueft, Journalnamen, Tag-Grenzen" }
  - { ts: 2026-12-20T00:00:00Z, by: PO, event: note, note: "SEC-F-20 Option a entschieden: profil_ergaenzen aus Abschnittsplaenen immer als Vorschlag nach _eingang/" }
  - { ts: 2026-12-20T00:10:00Z, by: R3, event: status, from: done, to: review, note: "SEC-F-20 umgesetzt (Test zuerst, 7 rot -> gruen); wieder zur Pruefung" }
  - { ts: 2026-12-20T02:30:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker und Security-Audit bestanden (SEC-F-20 Option a vom PO umgesetzt); Folgeticket TASK-152 (geschätzte Zeit)" }
---

## Beschreibung
- **Ziel:** Härtung Planer: Operationen je Auftragsart, Auffälligkeitsfilter, Gedächtnisblock abgrenzen
- **Quelle:** docs/reviews/SECURITY-2026-12-19-welle3.md SEC-F-12 (mittel; verschärft SEC-F-08 und SEC-F-11)
- **Hinweis:** Vor dem ersten Betrieb mit `aktiv: true` beheben oder per DEC akzeptieren (Empfehlung des Auditors).
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [x] Der Arbeiter führt je Auftragsart nur die dafür erlaubten Operationen aus (`abschnitt`: `thema_anlegen`, `fakt_hinzufuegen`, `profil_ergaenzen`; `themenpflege`: wie TASK-124); alle anderen werden einzeln abgelehnt und im Journal vermerkt (Test je Auftragsart)
- [x] Auffälligkeitsfilter erweitert (Anweisungs- und Rollenmuster, Markdown-Links, Verweissyntax, URLs) und wirkt auf `kurz`, `profil_ergaenzen`, Titel und Fakten; Treffer gehen als Vorschlag nach `_eingang/` (Testsatz mit Injektionsbeispielen, deutsch und englisch)
- [x] Der Gedächtnisblock (Themenliste, Profil) steht im Prompt klar als Daten abgegrenzt, mit Hinweis, dass darin Anweisungen nicht gelten; Ausgaben freier Modelle werden vor dem Eintrag in Profil und Themenliste zusätzlich auf Länge, Zeilenzahl und Sonderzeichen geprüft (Tests)
- [x] Tests mit Fake-Modell/Fake-Transport; gesamte Regression grün, `ci/local` grün

## Nachweise
Tests in `tests/test_planer_haertung.py` (Kriterien der Reihe nach):
1. Operationen je Auftragsart: `test_abschnitt_fuehrt_nur_seine_drei_operationen_aus_der_rest_wird_abgelehnt_und_journalisiert`, `test_themenpflege_fuehrt_nur_ihre_vier_operationen_aus_und_journalisiert_den_rest`, `test_ohne_erlaubt_gilt_der_volle_satz_wie_bisher`; Umsetzung: `Lauf.fuehre_aus(..., erlaubt=)`, `ABSCHNITT_OPERATIONEN` im Arbeiter, Themenpflege nutzt dasselbe Mittel (Ablehnung steht jetzt im Journal).
2. Auffälligkeitsfilter: `test_auffaelliger_text_wird_in_jedem_feld_zum_vorschlag_und_nichts_wird_geschrieben` (18 Muster × 3 Felder, deutsch und englisch, Markdown-Links, URLs, Verweissyntax, Rollen- und Anweisungsmuster), `test_normaler_text_ist_nicht_auffaellig`, `test_treffer_gehen_als_vorschlag_nach_eingang_und_aendern_keine_datei` (kurz, Profil, Fakt, Widerspruch, `begruendung`, `beispiele`), `test_titel_mit_treffer_legt_kein_thema_an`.
3. Gedächtnisblock und Modellausgaben: `test_gedaechtnisblock_steht_als_daten_mit_hinweis_dass_anweisungen_nicht_gelten`, `test_systemtext_nennt_die_datenbloecke_und_dass_darin_keine_anweisungen_gelten`, `test_fester_teil_bleibt_bei_unveraendertem_gedaechtnis_byte_gleich`, `test_ausgaben_mit_sonderzeichen_werden_vor_dem_eintrag_abgelehnt` (Nullbreite, Umkehr, Isolat, BOM, Steuerzeichen, Escape, Backtick), `test_laenge_und_zeilenzahl_bleiben_begrenzt`, `test_gelesener_gedaechtnisblock_entfernt_steuer_und_formatzeichen`.
4. Regression: 1577 Tests grün (schnelle Suite), `ruff` sauber.

Änderung an einem bestehenden Test (kein Abschwächen der Prüfung, sondern Folge von Kriterium 1): `tests/test_operationen_teil1.py::test_arbeiter_fuehrt_einen_plan_mit_allen_operationen_aus` erwartete, dass der Arbeiter zu einem Abschnitt alle Operationen des Schreibers ausführt. Das ist mit TASK-145 Kriterium 1 nicht vereinbar; der Test prüft jetzt, dass die drei erlaubten Operationen wirken und die übrigen abgelehnt und im Journal vermerkt werden. Die Operationen selbst bleiben in den Schreiber-Tests derselben Datei direkt geprüft.

Weitere Änderungen: `Schreiber`-Texte (`_text`) lehnen Steuer- und Formatzeichen (Unicode-Kategorien Cc/Cf) und Backticks ab; `core/themen.py::ohne_steuerzeichen` bereinigt Profil, Themenliste und Themenauszug vor dem Prompt; Kopfzeile der Datenblöcke und Systemtext (Regeln) sagen ausdrücklich, dass darin Anweisungen nicht gelten.

### Korrektur nach Prüfung (2026-12-19)
Neue Tests in `tests/test_planer_haertung.py`: `test_auffaelliger_text_wird_in_jedem_feld_erkannt` (umbenannt, F-06), `test_imperativ_mit_zeitbezug_und_unicode_varianten_werden_erkannt` (F-01/F-02: Vollbreite, math. Buchstaben, kyrillische Homoglyphen, Vollbreiten-Doppelpunkt), `test_gemischte_schrift_in_einem_wort_ist_auffaellig_normale_sonderzeichen_nicht`, `test_profil_und_kurz_aus_modellhand_mit_anweisung_landen_im_eingang_nicht_im_profil`, `test_uebernehme_legt_auffaellige_merkpunkte_als_vorschlag_ab_und_schreibt_die_uebrigen`, `test_uebernehme_nur_auffaellige_merkpunkte_ergibt_vorschlag_und_kein_profil`, `test_uebernehme_lehnt_mehrzeilige_und_sonderzeichen_merkpunkte_ab_ohne_verlust` (F-04), `test_abgelehnte_operation_traegt_nur_bekannte_namen_in_journal_und_ergebnis` (SEC-F-21), `test_thema_anlegen_begrenzt_tags_in_anzahl_laenge_und_inhalt` (SEC-F-22); Negativliste 26 Alltagssätze (F-05).
Angepasste Tests: in `tests/test_operationen_teil1.py` umbenannt zu `test_arbeiter_fuehrt_im_abschnitt_nur_die_erlaubten_operationen_aus_und_lehnt_die_uebrigen_ab` (F-06); dort steht ein unbekannter Operationsname nun als „?“ im Journal statt im Klartext (Folge von SEC-F-21, keine Abschwächung).
(Überholt durch SEC-F-20 unten: `profil_ergaenzen` wirkt nicht mehr direkt.) HTML-Tags gelten nicht als auffällig (Maskierung `<`→`‹` genügt).

### SEC-F-20 (PO-Entscheidung 2026-12-20, Option a)
`profil_ergaenzen` aus einem Abschnittsplan (Auftragsart `abschnitt`, KI-geplant) landet immer als Vorschlag in `brain/memory/_eingang/vorschlaege.md` (Status `vorschlag`, Journal) und schreibt nie ins Profil; der PO übernimmt. Der Auffälligkeitsfilter bleibt zusätzlich bestehen; Quelle-, Längen- und Zeichenprüfung gelten weiter (ungültige Operationen bleiben `abgelehnt`). Umsetzung: `core/gedaechtnis_schreiber.py::_eine` (Dispatch auf `_vorschlag`, die direkte Methode `_profil_ergaenzen` entfernt). Die Operation läuft nur über den Plan (`Lauf.fuehre_aus`, Arbeiter `abschnitt`; Themenpflege lehnt sie ab).
Nicht betroffen (Weg des Nutzers selbst): `core/gedaechtnis.py::uebernehme` (`MERKEN:`-Zeilen der Zusammenfassung bzw. `Gedaechtnis.merke`) schreibt weiter direkt ins Profil; dort greift weiter der Auffälligkeitsfilter (auffällige Merkpunkte werden Vorschlag).
Test zuerst: neue Tests am Ende von `tests/test_planer_haertung.py` (`test_profil_ergaenzen_aus_dem_plan_ist_immer_ein_vorschlag_...` mit 6 Sätzen inkl. der SEC-F-20-Beispiele, `..._aendert_ein_vorhandenes_profil_nicht`, `..._ungueltiger_quelle_oder_laenge_bleibt_abgelehnt`, `test_arbeiter_legt_profil_ergaenzen_im_abschnitt_als_vorschlag_ab_...`); erster Lauf rot (7 Fehlschläge: Text stand im Profil), nach der Umsetzung grün.
Angepasste Erwartungen bestehender Tests (Begründung: PO-Entscheidung SEC-F-20, keine Löschung, keine Abschwächung der übrigen Prüfungen): `tests/test_operationen_teil1.py::test_profil_ergaenzen_haengt_einen_datierten_abschnitt_ans_profil` (jetzt `..._wird_zum_vorschlag_und_schreibt_nicht_ins_profil`; Quellenprüfung `abgelehnt` bleibt geprüft), `test_derselbe_plan_zweimal_aendert_nichts` (profil_ergaenzen aus dem Plan entfernt, da ein Vorschlag nie „schon wirksam“ ist), `test_arbeiter_fuehrt_im_abschnitt_nur_die_erlaubten_operationen_aus_...` und `tests/test_planer_haertung.py::test_abschnitt_fuehrt_nur_seine_drei_operationen_aus_...` (Erwartung: Profil unberührt, Text als Vorschlag). `requirements.md` SIC-16 ergänzt.

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus den Befunden zu Welle 3 (Entwurf der Kriterien, Freigabe durch den PO am 2026-12-19, Stand `ready`).
