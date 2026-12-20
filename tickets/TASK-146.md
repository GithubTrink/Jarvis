---
id: TASK-146
type: TASK
title: "Stufe 1a: Härtung Modellzugang: Größengrenzen, Preisfelder, Probe, Proxy, Schlüsselablage, Zähler-Sperre"
level: C
parent: EPIC-110
depends_on: [TASK-120, TASK-129]
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde Welle 3 (Kritiker, Security-Audit 2026-12-19)"
  summary: "docs/reviews/SECURITY-2026-12-19-welle3.md SEC-F-13 bis -17, -19; docs/reviews/REVIEW-2026-12-19-modellzugang-120-128-129.md F-07, F-08"
history:
  - { ts: 2026-12-19T20:27:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten zu Welle 3 (Zeit: Commit f2e59a2, 21:27 Ortszeit)" }
  - { ts: 2026-12-19T21:40:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 4 / Härtung vom PO freigegeben ('ist so freigegeben'); Zeit geschätzt, nach dem Commit der Anlage" }
  - { ts: 2026-12-19T22:10:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "gestartet; Zeit geschätzt (UTC = Ortszeit minus 1 h)" }
  - { ts: 2026-12-19T23:20:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "umgesetzt, Regression grün, Kritiker prüft" }
  - { ts: 2026-12-19T23:50:00Z, by: R4-BE, event: status, from: review, to: in-arbeit, note: "zurück: F-04, F-05, F-06, F-10, SEC-F-24, SEC-F-25" }
  - { ts: 2026-12-19T23:55:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Korrekturen umgesetzt, Kritiker prüft erneut" }
  - { ts: 2026-12-20T00:30:00Z, by: R4-BE, event: status, from: review, to: in-arbeit, note: "SEC-F-27: Preisfeld-Kollision Prompt/Completion" }
  - { ts: 2026-12-20T00:40:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "SEC-F-27 behoben, Test erst rot, dann grün" }
  - { ts: 2026-12-20T02:30:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker (3. Durchgang) und Security-Nachprüfung bestanden; Folgeticket TASK-150 (geschätzte Zeit)" }
---

## Beschreibung
- **Ziel:** Härtung Modellzugang: Größengrenzen, Preisfelder, Probe, Proxy, Schlüsselablage, Zähler-Sperre
- **Quelle:** docs/reviews/SECURITY-2026-12-19-welle3.md SEC-F-13 bis -17, -19; docs/reviews/REVIEW-2026-12-19-modellzugang-120-128-129.md F-07, F-08
- **Hinweis:** Bündelt die niedrigen Befunde des Audits und des Kritikers.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [x] Antwort- und Fehlerkörper haben eine Größengrenze (SEC-F-13); `ist_frei` prüft auch `request`, `image`, `web_search` und weitere Preisfelder (SEC-F-14)
- [x] `FreierZugang.probe` prüft „nur frei“ wie jeder Aufruf oder wird entfernt; Probe ist verdrahtet oder das Ticket vermerkt, warum nicht (SEC-F-15, F-08)
- [x] HTTP-Clients ohne `trust_env` (kein netrc, keine Proxy-Variablen) (SEC-F-16); `basis_url` nur aus einer Positivliste oder mit Warnung bei Änderung, Schlüsseldatei mit Eigentümer- und Symlink-Prüfung (SEC-F-17)
- [x] Instanzschutz für den Arbeiter (Sperrdatei) und Sperre für `zaehler.json` und `modelle.json`; beschädigte `modelle.json` führt zu Neuaufbau statt `KeyError` (SEC-F-19, F-08)
- [x] Katalogabruf nach Fehlschlag mit Pause statt Neuversuch bei jeder Anfrage (F-07); Datenstrom ohne `[DONE]` gilt nicht als Erfolg (F-08)
- [x] Tests mit Fake-Modell/Fake-Transport; gesamte Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus den Befunden zu Welle 3 (Entwurf der Kriterien, Freigabe durch den PO am 2026-12-19, Stand `ready`).

## Nachweise
Alle Tests in `tests/test_modellzugang_haertung.py` (Fake-Transport, Fake-Uhr).
- Größengrenzen (SEC-F-13): `test_fehlerkoerper_wird_nur_begrenzt_gelesen_und_gekuerzt`, `test_antwortstrom_ueber_der_gesamtgrenze_ist_ein_fehlschlag_ohne_weiteres_lesen`, `test_einzelne_endlose_zeile_ohne_umbruch_ist_ein_fehlschlag`, `test_normale_antwort_mit_crlf_und_kommentaren_bleibt_lesbar`.
- Preisfelder (SEC-F-14): `test_ein_preis_ungleich_null_in_einem_beliebigen_feld_macht_das_modell_nicht_frei`, `test_alle_felder_null_oder_fehlend_bleibt_frei`, `test_weitere_preise_ueberstehen_die_ablage`.
- Probe (SEC-F-15, F-08): `test_probe_ruft_kein_bezahltes_und_kein_unbekanntes_modell_auf`, `test_probe_eines_freien_modells_ruft_auf_und_ist_danach_gueltig`. Die Probe bleibt **nicht verdrahtet**: der echte Aufruf ist die Probe (Konzept §6.4); sie prüft nun „nur frei“ und Katalogeintrag wie jeder Aufruf.
- `trust_env` (SEC-F-16): `test_clients_nutzen_weder_proxy_variablen_noch_netrc` (Fabrik `model/http.py:neuer_client`).
- Positivliste und Schlüsseldatei (SEC-F-17): `test_vorgabe_host_ist_openrouter_und_andere_hosts_werden_abgelehnt`, `test_ein_anderer_host_geht_nur_ueber_die_ausdrueckliche_liste`, `test_host_wird_exakt_verglichen_nicht_als_praefix`, `test_lokaler_dienst_bleibt_ohne_liste_erlaubt`, `test_schluesseldatei_*` (normal, Symlink, fremder Eigentümer, keine normale Datei). Neuer additiver Schlüssel `zugang.erlaubte_hosts`.
- Sperren und Neuaufbau (SEC-F-19, F-08): `test_instanzsperre_laesst_nur_eine_instanz_zu`, `test_zweiter_arbeiter_arbeitet_nicht_solange_der_erste_die_sperre_haelt`, `test_arbeiter_gibt_die_sperre_nach_der_schleife_frei`, `test_zaehler_schreibt_unter_der_dateisperre`, `test_zustaende_schreiben_unter_der_dateisperre`, `test_zwei_zustandsobjekte_ueberschreiben_sich_nicht`, `test_zaehler_zwei_objekte_zaehlen_zusammen`, `test_beschaedigte_zustandsdatei_fuehrt_zum_neuaufbau_statt_keyerror`.
- Katalogpause (F-07): `test_katalogabruf_nach_fehlschlag_pausiert_statt_bei_jeder_anfrage_neu_zu_versuchen`, `test_nach_der_pause_gilt_ein_gelungener_abruf_wieder_normal`, `test_alter_katalog_bleibt_in_der_pause_nutzbar`.
- Strom ohne `[DONE]` (F-08): `test_strom_ohne_done_ist_kein_erfolg`, `test_zugang_wertet_strom_ohne_done_als_fehlschlag_und_kuehlt_ab`.
- Neue Datei `src/jarvis/gk/sperre.py` (`Instanzsperre`, `ablage_sperre`). `ci/local` läuft beim Commit durch den Hauptagenten.
- Korrekturrunde: `test_unbekannt_benannte_oder_kollidierende_preisfelder_verlieren_nie_ihren_preis` (Preisfeldnamen bereinigt, Kollisionen mit Zähler eindeutig; SEC-F-24, F-04), `test_einzellauf_nimmt_die_instanzsperre` (`--einmal` in `gk/__main__.py`, Exit 3 mit Meldung; SEC-F-25, F-06); ruff in `tests/test_freier_zugang.py` behoben (F-05).
- SEC-F-27: `test_preisfelder_mit_namen_von_prompt_und_completion_ueberschreiben_sich_nie_auch_nicht_aus_der_ablage` (vor der Korrektur rot in 2 von 4 Fällen, danach grün; `gk/katalog.py`: Namen `prompt`/`completion` sind für die Hauptpreise reserviert, `_zurueck` setzt sie zuletzt). Zeiten in der history: alle UTC, mit „geschätzt“ markiert, wo nicht belegbar (F-12).
