---
id: TASK-120
type: TASK
title: "Stufe 1a: OpenAI-kompatibler Adapter und Katalog: Liste, Filter „frei“, Auswahl, Rangliste aus Konfiguration"
level: A
parent: EPIC-110
depends_on: [SPIKE-111, TASK-119]
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-10 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-10)" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 3 vom PO freigegeben" }
---

## Beschreibung
- **Ziel:** OpenAI-kompatibler Adapter und Katalog: Liste, Filter „frei“, Auswahl, Rangliste aus Konfiguration
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-10), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** ARCH-053
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [x] Adapter `openai_kompatibel` (`src/jarvis/model/`, `httpx`, DEC-006): `POST <basis_url>/chat/completions` mit `stream: true`, Auswertung von `data:`-Zeilen bis `[DONE]`, Basis-URL aus der Konfiguration, Zeitlimits 10 s Verbindung / 60 s Lesen; ein `error`-Block im Datenstrom gilt als Fehlschlag (Antwort verworfen). Abbildung auf die Fehlerarten des Ports: 401 → `auth`, 402/429/5xx → `ueberlastet`, Zeitlimit → `zeitlimit`, Netz → `offline`, 400/404 → `ungueltig`; Fehlertexte des Anbieters auf 500 Zeichen gekürzt und geschwärzt (Tests mit `httpx.MockTransport` oder lokalem Testserver je Fall, **kein** echter Netzaufruf)
- [x] Kopfzeilen: nur `Authorization`; `HTTP-Referer` und `X-Title` werden nicht gesendet, keine Projekt- oder Personennamen nach außen (Test auf die gesendeten Kopfzeilen und den Körper des Katalogabrufs)
- [x] Katalog: Abruf von `<basis_url>/models` **ohne** Schlüssel höchstens alle `erneuern_h` Stunden und nach einem 404 auf ein benutztes Modell; Größenobergrenze 5 MB, Schemaprüfung, Kennung gegen ein enges Zeichenmuster, nur Kennung, Name, Kontextlänge, Preise und unterstützte Parameter werden behalten; Ergebnis in `~/.jarvis/gk/katalog.json` mit Abrufzeit; bei Abruffehler gilt der letzte Katalog bis 7 Tage, danach „freier Zugang nicht verfügbar“ (Tests mit Beispielantwort aus SPIKE-111, übergroßer und fehlerhafter Antwort, Alterung per Fake-Uhr); nichts aus dem Katalog gelangt in einen Prompt (Test)
- [x] Filter „frei“: Kennung endet auf `:free` **oder** `pricing.prompt` und `pricing.completion` sind `0`; `nur_freie_modelle: true` wird bei **jeder** Anfrage gegen den aktuellen Katalogeintrag geprüft – wechselt ein Modell auf Preis > 0, wird es nicht mehr aufgerufen (Test mit Preiswechsel zwischen zwei Anfragen)
- [x] Auswahl nach Konzept §6.6: Kandidaten = Katalog ∩ frei ∩ nicht `gesperrt` ∩ Kontext ≥ `kontext_min`; Ordnung nach Rang in `bevorzugt` (Muster mit `*`), zuletzt erfolgreich, größerer Kontext; der erste Kandidat bleibt „klebend“, bis er ausfällt; kein Kandidat → der Planer meldet „kein Modell“ und der Kern greift auf das bisherige Verfahren zurück (Tests je Regel)
- [x] Konfiguration `gedaechtnis_ki.yaml` um `zugang` (`basis_url`, `schluessel_name`, `nur_freie_modelle`, `ohne_training`), `modelle` (`bevorzugt`, `gesperrt`, `kontext_min`), `katalog` (`erneuern_h`, `probe_gueltig_h`) und `betriebsart` (`probe|auto`, Vorgabe `auto`, DEC-006) erweitert; Vorgabe bleibt `aktiv: false`; unbekannte Schlüssel werden abgelehnt; es gibt **keinen** Schlüssel für eine Obergrenze neuer Themen je Lauf (PO 2026-12-19, Konzept §9.8); `bevorzugt` ist leer, die Auswahl der Modelle bleibt beim PO (Schema- und Vorgabetest)
- [x] Planer für den Arbeiter: baut den Prompt aus dem Auftrag, Zusammenfassung und Merkpunkte stehen nur als gekennzeichneter Datenblock (nie im Systemtext), verlangt einen Plan nach `schema: 1` (Konzept §9.8), liest die Antwort als JSON; leere, nicht lesbare oder schemawidrige Antwort → ein Wiederholungsversuch, danach „kein Plan“ (Rückfall); die Rohantwort gelangt nicht in Protokoll oder Journal (Tests mit Fake-Transport: gültiger Plan, Fremdtext um das JSON, ungültig, leer)
- [x] Schlüsseltrennung (Auflagen des Security-Audits Welle 2): Der Kern startet den Arbeiter als Kindprozess **nur bei `aktiv: true`** und über `sec/umgebung.minimale_umgebung`; übergeben wird ausschließlich der unter `schluessel_name` benannte Schlüssel, **nie** `ANTHROPIC_API_KEY`; der Kern liest die OpenRouter-Schlüsseldatei nie; der Arbeiter liest sie selbst (`~/.config/jarvis/`, Rechte 0600, bei anderen Rechten oder fehlender Datei startet der Zugang nicht, Meldung ohne Wert); der Schlüssel ist beim Schwärzer des Arbeiters registriert, dazu ein Muster für die Form von OpenRouter-Schlüsseln (Test mit aus Teilen zusammengesetztem Beispielschlüssel in Fehlertext, Protokoll, Journal und Plan: überall geschwärzt; Test auf die Umgebung des Kindprozesses)
- [x] Der Arbeiter nutzt das Modell nur über `Modell`/Adapter (ARCH-053) und schreibt weiterhin ausschließlich über den Schreiber; mit `aktiv: false` verhält sich der Kern byte-gleich wie nach Welle 2 (Regressionstest der bestehenden Rückfall-Tests)
- [x] Neue Abhängigkeit `httpx` ist in `pyproject.toml` festgelegt (DEC-006), `pip-audit` in `ci/local --voll` ohne Fund
- [ ] Gerätetest (PO, nach Umsetzung): ein Probelauf `python -m jarvis.gk --einmal` mit dem echten OpenRouter-Schlüssel, höchstens 5 Anfragen, nur freie Modelle, Kosten 0 USD; Ergebnis im Ticket vermerken
- [x] Tests mit Fake-Transport und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün

## Nachweise
Tests in `tests/test_freier_zugang.py` (Kriterien der Reihe nach, alles mit `MockTransport`/Fake, kein Netz):
1. Adapter: `test_adapter_streamt_text_bis_done_und_meldet_nutzung`, `test_anfragekoerper_stream_modell_und_nachrichten`, `test_fehlerarten_des_ports` (10 Statuscodes), `test_fehlertext_wird_auf_500_zeichen_gekuerzt_und_retry_after_gelesen`, `test_zeitlimit_und_netzfehler`, `test_fehlerblock_im_datenstrom_ist_ein_fehlschlag_ohne_fertig`, `test_unlesbare_datenzeile_ist_ein_fehlschlag`, `test_abbruch_vor_dem_senden_und_waehrend_des_stroms`, `test_erzeuge_setzt_die_zeitlimits_10_und_60_sekunden`; Anpassung `Fehler.status/warte_s` in `model/port.py`
2. Kopfzeilen: `test_nur_authorization_keine_referer_und_titelkopfzeilen`, `test_http_abruf_ohne_schluessel_und_mit_groessengrenze`
3. Katalog: `test_katalog_behaelt_nur_die_festgelegten_felder_und_gueltige_kennungen`, `test_erneuern_nur_nach_erneuern_h_stunden`, `test_abruffehler_nutzt_den_letzten_katalog_bis_7_tage_danach_nichts`, `test_fehlerhafte_antwort_wird_wie_ein_abruffehler_behandelt`, `test_neue_instanz_liest_den_gespeicherten_katalog_ohne_abruf`; nichts aus dem Katalog im Prompt: Planer baut den Prompt nur aus dem Auftrag (`test_auftragsinhalt_steht_nur_im_gekennzeichneten_datenblock`) und `katalog.json` enthält keine Beschreibungen
4. Filter „frei“: `test_ist_frei` (10 Fälle), `test_zugang_ruft_nie_ein_nicht_freies_modell_auf_auch_nicht_nach_preiswechsel`, `test_preiswechsel_zwischen_zwei_anfragen_sperrt_das_modell`
5. Auswahl: `test_kandidaten_frei_nicht_gesperrt_kontext_mindestens_kontext_min`, `test_ordnung_rang_dann_zuletzt_erfolgreich_dann_kontext`, `test_muster_mit_stern_trifft_nur_ganze_kennungen_und_ist_kein_regex`, `test_erster_kandidat_bleibt_klebend_bis_er_ausfaellt`, `test_kein_kandidat_ergibt_none`, `test_zugang_faellt_bei_fehler_auf_das_naechste_modell_zurueck_hoechstens_drei`
6. Konfiguration: `test_vorgaben_aktiv_false_bevorzugt_leer_kein_schluessel_fuer_themengrenze`, `test_unbekannter_schluessel_neue_themen_je_lauf_wird_nicht_uebernommen`, `test_ungueltige_werte_werden_abgelehnt_vorgabe_gilt` (7 Fälle), `test_gueltige_nutzerwerte_und_lokaler_dienst`
7. Planer: `test_planer_liest_einen_gueltigen_plan`, `test_planer_findet_das_json_in_fremdtext_und_codezaun`, `test_ungueltige_antwort_ein_wiederholungsversuch_dann_kein_plan` (8 Fälle), `test_wiederholung_liefert_den_plan`, `test_kein_modell_ergibt_kein_plan_ohne_wiederholung`, `test_auftragsinhalt_steht_nur_im_gekennzeichneten_datenblock`, `test_rohantwort_gelangt_nicht_ins_protokoll`
8. Schlüsseltrennung: `test_kern_startet_den_arbeiter_nicht_wenn_aktiv_false`, `test_kern_startet_den_arbeiter_mit_minimaler_umgebung_ohne_irgendeinen_schluessel`, `test_app_startet_den_arbeiter_bei_aktiv_true_und_beendet_ihn_am_ende`, `test_app_startet_den_arbeiter_nicht_bei_aktiv_false`, `test_kern_liest_die_openrouter_schluesseldatei_nie`, `test_schluessel_wird_aus_der_datei_gelesen`, `test_andere_rechte_als_0600_verweigern_den_zugang_ohne_den_wert_zu_nennen`, `test_zugang_schwaerzt_prompt_und_fehlertext_mit_dem_schluessel`, `test_openrouter_schluesselform_wird_auch_ohne_registrierung_geschwaerzt`, `test_arbeiter_main_mit_aktiv_true_und_ohne_schluessel_meldet_kein_modell`
9. Ende-zu-Ende: `test_baue_planer_mit_schluessel_und_fake_transport_schreibt_themen`; `aktiv: false` bleibt wie nach Welle 2 (`tests/test_gk.py` unverändert grün)
10. Abhängigkeit: `pyproject.toml` deklariert `httpx2` (schon über `anthropic` installiert und in `ci/requirements-ci.txt` mit Hashes gepinnt); `pip-audit` in `ci/local --voll`.
11. Regression: schnelle Suite grün, `ruff` sauber. Gerätetest (Kriterium offen): Probelauf mit echtem Schlüssel durch den PO.

Umsetzung: `jarvis.model.openai_adapter`, `jarvis.model.http`, `jarvis.gk.katalog|auswahl|planer|zugang|schluessel`, `jarvis.core.gk_start`, Schwärzer-Muster `sk-or-…`, `gedaechtnis_ki.yaml`/`schema.py`/`laden.py` erweitert, `Arbeiter(schwaerzer=…)`, `app.py` startet/beendet den Arbeiter.
Abweichung: Der Kern übergibt dem Arbeiter **gar keinen** Schlüssel (auch den OpenRouter-Schlüssel nicht); der Arbeiter liest seine Datei selbst. Als HTTP-Bibliothek dient `httpx2` statt `httpx` (Nachfolger, bereits installiert).
- Korrektur Kritiker-Funde (`tests/test_modellzugang_korrektur.py`): F-04 Planer prüft `schema` (falls genannt = 1) und die Operationen (Abschnitt: zwei Operationen; Themenpflege: geschlossene Menge des Konzepts, Felder und Typen wo der Schreiber sie kennt); F-05 `test_anthropic_schluesselname_wird_abgelehnt` (3 Namen), `test_pfad_auf_die_anthropic_schluesseldatei_wird_abgelehnt_auch_verschleiert` (nur Pfadvergleich, die Datei wird nie geöffnet), `test_gueltiger_eigener_name_und_pfad_bleiben_erlaubt`. F-03 (`httpx2`) entschieden: der PO akzeptiert `httpx2` am 2026-12-19 als Erfüllung der Freigabe `httpx` (DEC-006, `docs/third-party.md`); der Rückgriff auf `httpx` in `model/http.py` ist entfernt.

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 3 ergänzt (Freigabe durch den PO am 2026-12-19, Stand `ready`).
