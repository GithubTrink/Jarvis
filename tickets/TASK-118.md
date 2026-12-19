---
id: TASK-118
type: TASK
title: "Stufe 1a: Dateiausgabe Markdown: lokale Aktion, Befehl „Schreib das als Datei“, Namensbildung, nur neu, Journal"
level: A
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: in-arbeit
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-08 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-08)" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO gibt Welle 1 von Stufe 1a frei; Akzeptanzkriterien aus Konzept und ARCH-011 (Entwurf)" }
---

## Beschreibung
- **Ziel:** Dateiausgabe Markdown: lokale Aktion, Befehl „Schreib das als Datei“, Namensbildung, nur neu, Journal
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-08), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** ARCH-051, SIC-13/-14
- **Voraussetzung:** G2 für ARCH-011 (Entwurf); Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] „Jarvis, schreib mir das als Datei“ legt die letzte Langfassung als Markdown-Datei im Ausgabeordner ab, ohne Modellaufruf (Befehl, Muster in der Konfiguration)
- [ ] Lokale Aktion `datei_schreiben{titel, format}` im Antwortformat (ARCH-003); das Modell liefert weder Pfad noch Dateiname noch Inhalt außer der Langfassung
- [ ] Ausgabeordner `~/NetworkDrives/Data/JarvisOut` (Konfiguration `ausgabe.ordner`), Monatsunterordner `JJJJ-MM/` legt nur der Kern an; der Wurzelordner selbst wird nie angelegt; fehlt `NetworkDrives/Data`, entsteht kein lokaler Schattenordner
- [ ] Dateiname `<JJJJ-MM-TT>_<HHMM>_<name>.md`; Titel wird auf `a-z 0-9 ä ö ü ß -` reduziert (1–60 Zeichen, leer → `notiz`); Pfad-Traversal (`../`, `/`, Punkte) wirkungslos (Test)
- [ ] Nur neue Dateien: existiert der Name, wird `-2`, `-3` angehängt (Anlegen mit `O_EXCL`); kein Ersetzen, kein Löschen; Verknüpfungen als Wurzel, Monatsordner oder Ziel werden abgelehnt
- [ ] Positivliste der Formate; ausführbare und aktive Endungen (`sh, py, html, js, exe, svg` u. a.) sind gesperrt (Test)
- [ ] Atomar geschrieben (temporäre Datei, fsync, Umbenennen); Inhalt läuft durch den Schwärzer; Markdown bekommt einen Kopf mit Herkunft
- [ ] Beim ersten Mal fragt Jarvis nach SIC-08, ob er immer in den Ausgabeordner schreiben darf; „immer“ per Stimme wird gespeichert, danach keine Frage mehr
- [ ] Jarvis sagt „Gespeichert als …, im Ausgabeordner“; die Anzeige zeigt den Dateinamen als Text
- [ ] Ausgabejournal `~/.jarvis/ausgabe/journal.jsonl` (Zeit, Datei, Format, Bytes, sha256, Quelle) und Eintrag im Anfrageprotokoll (`aktion = datei_schreiben`), ohne Inhalt
- [ ] Keine Größen- oder Mengengrenzen in der Voreinstellung (PO 2026-12-19); Grenzen sind als Konfiguration möglich
- [ ] Tests mit Fake-Modell und temporärem Ordner; die Tests schreiben nie in den echten Ausgabeordner

## Nachweise
Tests in `tests/test_ausgabe.py` (Kriterien der Reihe nach):
1. Befehl ohne Modellaufruf: `test_befehl_schreibt_letzte_langfassung_ohne_modellaufruf`, `test_befehl_ohne_langfassung_sagt_es`
2. Aktion `datei_schreiben`: `test_aktion_schreibt_die_langfassung_und_meldet_den_dateinamen`, `test_aktion_mit_pdf_oder_fremdem_format_schreibt_nichts`; Schema in `tests/test_modell_antwort.py`
3. Ordner/Monatsordner/Wurzel: `test_vorgabe_ordner_formate_und_keine_grenzen`, `test_fehlende_wurzel_wird_nie_angelegt`, `test_monatsordner_wird_vom_kern_angelegt`, `test_aktion_ohne_ausgabeordner_meldet_es_und_legt_nichts_an`
4. Dateiname: `test_dateiname_hat_datum_zeit_und_endung`, `test_titel_wird_reduziert`, `test_pfad_traversal_bleibt_im_monatsordner`
5. Nur neu/Verknüpfungen: `test_bestehende_datei_wird_nie_ersetzt`, `test_wurzel_als_verknuepfung_wird_abgelehnt`, `test_monatsordner_als_verknuepfung_wird_abgelehnt`, `test_ziel_als_verknuepfung_wird_nicht_beschrieben`
6. Formate: `test_nur_positivliste_und_nie_aktive_endungen`, `test_aktive_endung_ist_auch_per_konfiguration_gesperrt`
7. Atomar/Schwärzer/Kopf: `test_kein_temporaerer_rest`, `test_kopf_mit_herkunft_und_schwaerzung`, `test_titel_im_kopf_kann_keine_zeilen_einschleusen`
8. Erste Frage/„immer“: `test_erstes_mal_fragt_jarvis_und_immer_wird_gespeichert`, `test_erlaubnis_wird_gespeichert_und_ueberlebt_neustart`, `test_nein_schreibt_nichts_und_speichert_keine_erlaubnis`, `test_ja_schreibt_einmal_ohne_dauerhafte_erlaubnis`
9. Meldung „Gespeichert als …“: `test_aktion_schreibt_die_langfassung_und_meldet_den_dateinamen`
10. Journal/Anfrageprotokoll: `test_journal_ohne_inhalt_mit_pruefsumme`, `test_journal_quelle_modell_auch_nach_rueckfrage`, `test_journal_quelle_befehl_nach_rueckfrage`, `test_anfrageprotokoll_nennt_aktion_ohne_inhalt`
11. Grenzen: `test_keine_grenzen_in_der_voreinstellung_aber_konfigurierbar`, `test_grenze_dateien_pro_tag`, `test_grenze_dateien_pro_tag_zaehlt_nur_den_heutigen_tag`, `test_grenze_ordnergroesse`
12. Fake-Modell/tmp: alle Tests nutzen `tmp_path`; `test_os_flags_nofollow_verfuegbar`

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19 PO: Welle 1 freigegeben (ready).
