---
id: TASK-128
type: TASK
title: "Stufe 1a: Datenklassen an der Prompt-Stelle kennzeichnen, Schalter je Klasse (Vorgabe nach DEC-005), Protokoll je Aufruf ohne Inhalt"
level: B
parent: EPIC-110
depends_on: [TASK-120]
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-18 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-18)" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 3 vom PO freigegeben" }
---

## Beschreibung
- **Ziel:** Datenklassen an der Prompt-Stelle kennzeichnen, Schalter je Klasse (Vorgabe nach DEC-005), Protokoll je Aufruf ohne Inhalt
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-18), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** SIC-17; Namensersatz und strengere Vorgaben bleiben TASK-109
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [x] Jeder Prompt an ein freies Modell setzt sich aus Bausteinen mit einer Datenklasse zusammen: K0 nichts Privates (Katalog, Probe), K1 Tags und Zählwerte, K2 Zusammenfassungen, K3 Wortlaut, K4 Profil und Themeninhalte; die Klasse wird an der Stelle gesetzt, an der der Baustein in den Prompt kommt (Test: ein Baustein ohne Klasse wird nicht gesendet)
- [x] Konfiguration `datenklassen` in `gedaechtnis_ki.yaml`: je Klasse `frei_extern | anthropic | lokal | aus`; Vorgabe nach DEC-005: K1–K4 `frei_extern`, K0 immer erlaubt; `aus` lässt den Baustein weg, `anthropic` leitet den Auftrag an das bisherige Verfahren (Haiku), `lokal` ist reserviert und wird wie `aus` behandelt, bis ein lokales Modell besteht (Tests je Wert, ungültiger Wert wird abgelehnt)
- [x] Ist durch die Schalter ein Auftrag nicht mehr sinnvoll (z. B. K2 aus bei `organisieren`), wird er nicht gesendet und geht in den Rückfall; es entsteht kein halber Prompt (Test)
- [x] Protokoll je Aufruf **ohne Inhalt**: Zeit, Auftragsart, Modellkennung, Datenklassen im Prompt, Zeichenzahl, Ergebnis (ok/Fehlerart), Dauer – nie Text, nie Schlüssel; Datei `~/.jarvis/gk/anfragen.jsonl` mit Rechten 0600 (Test: Prompt mit Beispieltext und Beispielschlüssel, Protokollzeile enthält keines von beiden)
- [x] Der Schwärzer läuft vor jedem Aufruf an ein freies Modell (Konzept §9.13); Namensersatz und strengere Vorgaben bleiben TASK-109 und sind hier nicht enthalten (Abgrenzung im Ticket belegt, Konfigurationsschlüssel `namensersatz` ist vorhanden, aber nur `false` zulässig)
- [x] Der Datenschutzschalter des Anbieters („ohne Training“, `zugang.ohne_training`) wird an die Anfrage durchgereicht, wenn gesetzt; Vorgabe `false`; Warnhinweis in der Konfigurationsdatei, dass nach SPIKE-111 damit höchstens ein getestetes freies Modell übrig bleibt (Test auf den Anfragekörper)
- [x] Anforderung SIC-17 ist in `docs/requirements.md` mit Prüfung und Nachweis verknüpft
- [x] Tests mit Fake-Transport und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün

## Nachweise
Tests in `tests/test_datenklassen.py` (Fake-Transport, Fake-Uhr, temporäre Wurzel); Kriterien der Reihe nach:
1. Klassen an der Prompt-Stelle: `test_baustein_ohne_klasse_wird_nicht_gesendet`, `test_klassen_der_gesendeten_bausteine_werden_ermittelt`, `test_k0_ist_immer_erlaubt`, `test_planer_setzt_die_klassen_an_der_prompt_stelle_k2_und_k4` (Code: `gk/datenklassen.py`, `gk/planer.py::_bausteine`)
2. Konfiguration: `test_vorgabe_nach_dec_005_k1_bis_k4_frei_extern`, `test_jeder_erlaubte_wert_wird_gelesen` (4 Werte), `test_ungueltiger_wert_wird_abgelehnt_vorgabe_gilt` (4 Fälle), `test_aus_laesst_den_baustein_weg_ohne_den_auftrag_zu_kippen`, `test_lokal_wird_wie_aus_behandelt`, `test_anthropic_leitet_den_auftrag_an_das_bisherige_verfahren`, `test_anthropic_fuer_einen_optionalen_baustein_leitet_ebenfalls_um`
3. Rückfall statt halbem Prompt: `test_k2_aus_bei_abschnitt_oder_organisieren_sendet_nichts_und_geht_in_den_rueckfall`, `test_pflichtbaustein_ohne_freigabe_ist_ein_rueckfall`, `test_geschaeftsgang_arbeiter_liefert_kein_modell_ohne_netzaufruf_bei_k2_aus`, `test_buendel_bei_k2_aus_geht_komplett_in_den_rueckfall`
4. Protokoll: `test_protokoll_je_aufruf_ohne_inhalt_und_ohne_schluessel` (0600, Beispieltext und Beispielschlüssel kommen nicht vor), `test_protokoll_nennt_im_fehlerfall_nur_die_fehlerart`, `test_protokoll_bucht_auch_eignungstest_und_probe`, `test_protokolldatei_waechst_nur_zeilenweise` (Code: `gk/protokoll.py`; Felder werden gegen enge Muster geprüft)
5. Schwärzer und Namensersatz: `test_schwaerzer_laeuft_vor_jedem_aufruf_auch_bei_eignungstest_und_probe` (Schwärzung jetzt in `FreierZugang._rufe`, also für jeden Netzaufruf), `test_namensersatz_schluessel_ist_vorhanden_aber_nur_false_zulaessig`
6. Anbieter-Schalter: `test_ohne_training_wird_in_den_anfragekoerper_geschrieben_wenn_gesetzt`, `test_ohne_training_vorgabe_false_und_kein_provider_feld`, `test_konfigurationsdatei_warnt_vor_ohne_training_und_beschreibt_die_datenklassen`
7. SIC-17: `docs/requirements.md` verknüpft, geprüft durch `test_sic_17_ist_in_den_anforderungen_verknuepft`
8. Regression: siehe Abschlussbericht des Laufs; Strang-B-Tests (`test_themenabruf.py`, `test_themenpflege.py`) liefen zum Zeitpunkt parallel in Arbeit.
- Korrektur Kritiker-Funde (`tests/test_modellzugang_korrektur.py`): F-02 `test_protokoll_traegt_nach_dem_eignungstest_die_gesendeten_klassen`, `test_protokoll_traegt_auch_beim_modellwechsel_die_gesendeten_klassen`, `test_klassen_gelten_nicht_fuer_den_naechsten_unmarkierten_aufruf` (Markierung gilt für die ganze Anfrage, nicht nur den ersten Aufruf).

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 3 ergänzt (Freigabe durch den PO am 2026-12-19, Stand `ready`).
- 2026-12-19: umgesetzt (Welle 3, Strang A). `organisieren` ist als Auftragsart in `ERFORDERLICH` vorbereitet (K2 wesentlich); der Planer erzeugt bisher nur `abschnitt`.
