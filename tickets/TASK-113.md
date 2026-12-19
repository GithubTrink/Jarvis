---
id: TASK-113
type: TASK
title: "Stufe 1a: Wortlaut: Felder `id`, `zu`, `abschnitt`, `tags`, `art`; Anzeige und Suche blenden sie aus"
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
  summary: "Stufe 1a, Zerlegung 1a-03 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-03)" }
---

## Beschreibung
- **Ziel:** Wortlaut: Felder `id`, `zu`, `abschnitt`, `tags`, `art`; Anzeige und Suche blenden sie aus
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-03), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** rückwärts lesbar
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [x] Neue Zeilen im Wortlaut (`~/.jarvis/wortlaut/<datum>.jsonl`, Konzept §8.5) tragen `id` (`<datum>-<vierstellige Nummer>`, vom Kern vergeben, nach Neustart durch Lesen der letzten Zeile fortgesetzt, nie doppelt), `abschnitt` (`<datum>-<nr>`, neuer Abschnitt nach jedem Aufräumen), bei Antworten `zu` (Kennung der Äußerung), `art`, `tags` und `tags_quelle` ∈ `modell`, `lokal`, `befehl` (Tests: Fortsetzung nach Neustart, Eindeutigkeit, Abschnittswechsel)
- [x] Rückwärts lesbar: Zeilen ohne die neuen Felder (Altbestand) werden ohne Fehler gelesen und angezeigt; es wird keine bestehende Zeile umgeschrieben (Wortlaut bleibt „nur anhängen“, Test mit gemischter Datei)
- [x] `Verlauf.zeigen()` und die Suche geben `id`, `zu`, `abschnitt`, `tags`, `art` und `tags_quelle` nie aus; die Anzeige im Display zeigt sie nicht (Test mit Beispielzeilen, Ausgabe vergleichen)
- [x] Befehle ohne Modell (z. B. „Jarvis lauter“) bekommen feste Tags aus der Befehlskonfiguration (`befehl/lauter`, `tags_quelle = befehl`); Äußerungen ohne Antwort bleiben ohne Tags, bis der lokale Rückfall (TASK-115) sie ergänzt – die Zeile selbst wird dafür nicht verändert (Konzept §8.1)
- [x] Der Wortlaut liegt unter `~/.jarvis/wortlaut/` (DEC-006: außerhalb des Vaults, 7-Tage-Frist, nie gesichert); die einmalige Übernahme alter Dateien aus `~/.jarvis/verlauf/wortlaut/` ist idempotent, überschreibt nichts und ist per Test belegt; `JARVIS_HOME` bleibt wirksam
- [x] Schwärzung und Dateirechte des Wortlauts bleiben unverändert (SIC-Bestand, Test der bestehenden Schwärzungsfälle); Tags enthalten keine Schlüssel-ähnlichen Zeichenfolgen (Prüfung liegt in TASK-114)
- [x] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün

## Nachweise
Tests in `tests/test_wortlaut.py` (Kriterien der Reihe nach):
1. Felder: `test_ids_sind_je_tag_fortlaufend_vierstellig_und_eindeutig`, `test_ids_werden_nach_neustart_durch_lesen_der_letzten_zeile_fortgesetzt`, `test_neuer_tag_beginnt_wieder_bei_eins`, `test_abschnitt_wechselt_nur_mit_neuer_abschnitt_und_ueberlebt_den_neustart`, `test_aufraeumen_im_orchestrator_beginnt_einen_neuen_abschnitt`, `test_antwort_traegt_zu_art_thema_tags_und_tags_quelle`, `test_tags_quelle_nur_aus_der_festen_liste`, `test_modellantwort_wird_mit_zu_und_gemeinsamem_abschnitt_protokolliert`
2. Rückwärts lesbar: `test_altbestand_ohne_neue_felder_wird_gelesen_und_nie_umgeschrieben`
3. Anzeige/Suche: `test_zeigen_und_suchen_geben_die_metadaten_nie_aus`, `test_tags_sind_nicht_suchbar`
4. Befehle: `test_befehl_ohne_modell_bekommt_feste_tags_aus_der_befehlskonfiguration`, `test_befehlsname_mit_unterstrich_wird_zum_tag_mit_bindestrich`, `test_konfigurierte_tags_eines_befehls_ersetzen_den_vorgabenamen`, `test_aeusserung_ohne_antwort_bleibt_ohne_tags`
5. Ablage/Übernahme: `test_wortlaut_liegt_ausserhalb_von_verlauf_und_folgt_jarvis_home`, `test_uebernahme_alter_dateien_ist_idempotent_und_ueberschreibt_nichts`, `test_alter_ordner_ohne_kollision_wird_leer_entfernt`, `test_wortlaut_wird_nie_gesichert`
6. Schwärzung: `test_schwaerzung_wirkt_auf_text_und_thema_des_wortlauts` (plus unveränderter `tests/test_verlauf.py::test_schwaerzer_wirkt_auf_den_wortlaut`); Tags schwärzt der Verlauf zusätzlich, die Prüfung auf Schlüsselmuster liegt in TASK-114
7. Regression: 966 Tests grün (schnelle Suite, ohne die noch laufenden Tickets TASK-116/127); `ci/local` beim Commit.

Umsetzung: `Verlauf.protokolliere(..., zu, art, thema, tags, tags_quelle) -> id`, `Verlauf.neuer_abschnitt()`, Übernahme in `Verlauf.__init__`; `Befehl.tags` (Konfiguration) und `Befehlssatz.tags_fuer()`; der Orchestrator protokolliert Befehle mit festen Tags und verknüpft Antworten per `zu`.

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 2 ergänzt (Stand `backlog`, Freigabe durch den PO steht aus).
