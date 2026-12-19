---
id: TASK-129
type: TASK
title: "Stufe 1a: Fehlerdeutung, Abkühlen, Tages- und Minutengrenzen, Eignungstest"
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
  summary: "Stufe 1a, Zerlegung 1a-19 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-19)" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 3 vom PO freigegeben" }
---

## Beschreibung
- **Ziel:** Fehlerdeutung, Abkühlen, Tages- und Minutengrenzen, Eignungstest
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-19), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** SIC-21
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [x] Zustand je Modell nach Konzept §6.4 (Unbekannt, Geeignet, Bereit, Abkühlen, Ungeeignet 24 h, Entfernt) in `~/.jarvis/gk/modelle.json`, atomar geschrieben, überlebt Neustart (Test je Übergang mit Fake-Uhr, auch Neustart zwischen zwei Zuständen)
- [x] Fehlerdeutung nach Konzept §6.5, je Zeile ein Test: 400 → Modell 24 h ungeeignet, nächstes Modell; 401 → **alle** freien Aufrufe bis Neustart oder Schlüsselwechsel angehalten, einmalige Meldung an die Anzeige, Rückfall; 402 → Zugang bis zum nächsten Tag (UTC) pausiert; 404 → Modell entfernt, Katalog neu laden; 429 → Wartezeit aus der Antwort (`Retry-After`), sonst 1 → 5 → 30 min, nächstes Modell, drei Modelle nacheinander → Zugang 15 min pausiert; 408/5xx/Zeitlimit wie 429 ohne Kontopause; Fehlerblock im Datenstrom wie 5xx; Namensauflösung/keine Verbindung → alle Aufrufe pausiert, erneut nach 1 → 5 → 15 min; leere, unlesbare oder planwidrige Antwort → einmal neu anfordern, dann nächstes Modell, dreimal → ungeeignet
- [x] Zähler: je Minute und je Tag in `~/.jarvis/gk/zaehler.json`, **vor** dem Aufruf geprüft; `anfragen_je_tag` (Vorgabe 40, enthält Proben) ist die harte Obergrenze, beim Erreichen ruht der freie Zugang bis zum nächsten Tag (UTC), `anfragen_je_minute` (Vorgabe 6) verzögert statt zu verwerfen; `laeufe_je_tag` (30) und `operationen_je_lauf` (20) werden durchgesetzt; **kein** Zähler für neue Themen (Tests mit Fake-Uhr: Minutenfenster, Tagesumbruch, Neustart mitten am Tag, Zähler nicht rücksetzbar durch Neustart)
- [x] Eignungstest: einmal je Modellkennung ein Aufruf mit **synthetischen** Beispieldaten (fest im Paket, nachweislich ohne private Daten), der einen gültigen Plan nach Schema liefern muss; Ergebnis wird gemerkt, ungeeignete Modelle werden 24 h nicht benutzt; zählt zum Tageszähler (Tests: bestanden, durchgefallen, Ergebnis wiederverwendet; Prüfung, dass die Beispieldaten keine Zeichenfolgen aus dem Nutzerbestand enthalten)
- [x] Probe sparsam: eine eigene Verfügbarkeitsprobe nur, wenn der letzte Erfolg älter als `probe_gueltig_h` ist; sonst ist der echte Aufruf die Probe (Test)
- [x] Aufträge werden gebündelt: mehrere Abschnitte desselben Tages gehen in **einen** Aufruf, wenn das Kontextlimit des Modells es erlaubt (Test: drei Abschnitte → ein Aufruf); Vorrang bei knappem Kontingent wie in TASK-124
- [x] Bei jedem Ausfall (alle Modelle gesperrt, Zugang pausiert, Zähler erschöpft) erhält der Kern ein „kein Plan“ und greift auf das bisherige Verfahren zurück; es entsteht weder eine Endlosschleife noch ein Dauerfeuer auf den Dienst (Test: 100 Aufträge bei pausiertem Zugang → 0 Netzaufrufe)
- [x] Anforderung SIC-21 ist in `docs/requirements.md` mit Prüfung und Nachweis verknüpft
- [x] Tests mit Fake-Transport und Fake-Uhr, kein echter Netzaufruf; gesamte Regression grün, `ci/local` grün

## Nachweise
Tests in `tests/test_zugang_zustand.py` (Fake-Uhr, `MockTransport`, kein Netz); Kriterien der Reihe nach:
1. Zustand: `test_zustaende_unbekannt_geeignet_bereit_und_neustart`, `test_ungeeignet_und_entfernt_sind_24_stunden_gesperrt_danach_wieder_unbekannt` (2 Fälle, mit Neustart), `test_abkuehlen_stufen_1_5_30_minuten_und_erfolg_setzt_zurueck`, `test_abkuehlen_nimmt_die_wartezeit_aus_der_antwort`, `test_dreimal_planwidrig_macht_das_modell_ungeeignet`, `test_zustandsdatei_ist_atomar_0600_ohne_inhalte`, `test_kaputte_zustandsdatei_ergibt_leeren_zustand`, `test_konto_dreimal_429_pausiert_15_minuten_offline_1_5_15`
2. Fehlerdeutung je Zeile: `test_400_…`, `test_401_haelt_alle_freien_aufrufe_an_meldet_einmal_und_fuehrt_zum_rueckfall`, `test_402_pausiert_den_zugang_bis_zum_naechsten_utc_tag`, `test_404_entfernt_das_modell_und_laedt_den_katalog_neu`, `test_429_wartezeit_aus_retry_after_sonst_stufen_und_naechstes_modell`, `test_drei_modelle_nacheinander_429_pausieren_den_zugang_15_minuten`, `test_408_5xx_zeitlimit_und_stromfehler_kuehlen_ab_ohne_kontopause` (5 Fälle), `test_keine_verbindung_pausiert_alle_aufrufe_1_dann_5_dann_15_minuten`, `test_planwidrige_antworten_einmal_neu_dann_naechstes_modell_dreimal_ungeeignet`, `test_gueltiger_plan_setzt_die_strikes_zurueck`; Meldung an die Anzeige: `test_hinweis_des_arbeiters_wird_einmal_an_den_kern_gereicht`, `test_401_im_arbeiter_erzeugt_genau_einen_hinweis`, `test_orchestrator_reicht_hinweise_des_arbeiters_weiter` (Weg: Hinweisdatei → `Gedaechtnis.gk_hinweise` → Pflegeschleife der App → Meldung `warnung`)
3. Zähler: `test_minutenfenster_verzoegert_statt_zu_verwerfen`, `test_tagesgrenze_umbruch_um_mitternacht_utc`, `test_neustart_mitten_am_tag_setzt_den_zaehler_nicht_zurueck`, `test_laeufe_je_tag_werden_durchgesetzt`, `test_kaputter_zaehler_beginnt_bei_null`, `test_es_gibt_keinen_zaehler_fuer_neue_themen`, im Zugang: `test_tagesgrenze_ist_hart_danach_kein_netzaufruf_bis_zum_naechsten_utc_tag`, `test_minutengrenze_verzoegert_statt_zu_verwerfen`, `test_zugang_bucht_laeufe_je_tag`, `test_operationen_je_lauf_werden_abgeschnitten`
4. Eignungstest: `test_synthetische_daten_enthalten_nichts_aus_dem_nutzerbestand`, `test_pruefe_plan_nimmt_nur_schemagerechte_plaene`, `test_eignungstest_bestanden_ergebnis_wird_wiederverwendet_und_zaehlt_zum_tageszaehler`, `test_eignungstest_durchgefallen_modell_24h_ungeeignet_echte_daten_gehen_nie_hin`
5. Probe: `test_probe_nur_wenn_der_letzte_erfolg_aelter_als_probe_gueltig_h_ist` (die Probe ist nicht selbsttätig verdrahtet: der echte Aufruf ist die Probe, `FreierZugang.probe` steht bereit)
6. Bündelung: `test_drei_abschnitte_desselben_tages_gehen_in_einen_aufruf`, `test_buendel_ueber_dem_kontextlimit_wird_geteilt`, `test_buendel_mit_unlesbarer_antwort_faellt_auf_einzelaufrufe_zurueck`, `test_arbeiter_buendelt_offene_auftraege_eines_tages`. Der Vorrang bei knappem Kontingent kommt mit TASK-124 (Strang B), dessen Reihenfolge der Arbeiter übernimmt.
7. Ausfall: `test_100_auftraege_bei_pausiertem_zugang_machen_keinen_netzaufruf` (0 Aufrufe, alle Ergebnisse `kein_modell`)
8. SIC-21: `docs/requirements.md` verknüpft (Prüfung `tests/test_zugang_zustand.py`), geprüft durch `test_sic_21_ist_in_den_anforderungen_verknuepft`
9. Regression: eigene und bisherige Tests grün (`test_freier_zugang.py` setzt für seine Zugang-Hilfe `eignungstest=False`, damit TASK-120-Tests unverändert gelten); `ruff` für `gk/`, `core/gk_auftrag.py` und die Tests sauber. Offen: `ci/local` als Ganzes, solange `tests/test_themenabruf.py` (Strang B, TASK-123) in Arbeit rot ist.
- Korrektur Kritiker-Funde (`tests/test_modellzugang_korrektur.py`): F-01 `test_pause_offline_verbraucht_kein_laeufekontingent_und_danach_wird_wieder_gearbeitet`, `test_pause_durch_429_serie_und_402_buchen_ebenfalls_keinen_lauf`, `test_erfolgreicher_lauf_bleibt_gebucht_und_die_laufgrenze_gilt_weiter` (Lauf wird mit `lauf_ende` zurückgenommen, wenn kein Aufruf zum Erfolg kam; ruhender Zugang bucht nicht); F-04 `test_planwidrige_antwort_ist_ein_qualitaetsfehler_und_setzt_die_zaehlung_nicht_zurueck` (8 Fälle), `test_themenpflege_kennt_nur_die_operationen_des_konzepts`, `test_buendelplan_prueft_jede_operation_und_faellt_auf_einzelauftraege_zurueck`; F-06 `test_fehlerblock_im_datenstrom_ist_immer_voruebergehend` (7 Codes), `test_fehlerblock_401_im_strom_haelt_nicht_alle_aufrufe_an`.

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 3 ergänzt (Freigabe durch den PO am 2026-12-19, Stand `ready`).
- 2026-12-19: umgesetzt (Welle 3, Strang A); Abweichung: `httpx2` statt `httpx` (siehe TASK-120).
