# Abnahmeübersicht Stufe 1 (Vorbereitung G7) – STORY-005 … STORY-013

Stand 2026-12-20 · Kritiker (nur lesend) · Grundlage: Storys, `requirements/software.yaml`, Kindtickets, `docs/spikes/`, `reports/evidence/`, Reviews.
Eigener Lauf (Fake, ohne Netz): 22 Testdateien → **439 passed, 2 failed, 14 skipped**.
- Fehlgeschlagen (nicht kriterientragend, vermutlich Last durch parallele Agenten): `test_anzeige_inhalt_fenster.py::test_engine_rendert_grenzfaelle_schnell_und_klein[absaetze_2000]`, `::test_formel_wird_als_bild_gezeigt_und_unlesbares_als_text` (2× reproduziert). Vor G7 klären.
- Übersprungen: alle Tests mit echten Aufnahmen, Silero und Piper-Stimme. `~/.local/share/jarvis-dev/` ist **leer**, die Aufnahmen und Modelle aus SPIKE-003/014 fehlen auf dem Rechner.

Status: **belegt** = Test bzw. Nachweis prüft das Kriterium wirklich · **teilweise** = nur ein Teil ist belegt oder der Kriterientext ist durch eine PO-Entscheidung überholt · **Lücke** = es fehlt Code oder Test · **Messung** = ein Lauf mit echtem Modell, Aufnahmen oder auf dem Zielrechner fehlt oder ist veraltet.

## Zusammenfassung

| Story | Kriterien | belegt | teilweise | Lücke | Messung | Abnahme jetzt möglich? |
|---|---|---|---|---|---|---|
| 005 Sprechen/Unterbrechen | 9 | 5 | 0 | 0 | 4 | nein: Messläufe M1, M3, M4 |
| 006 Antwortumfang | 5 | 4 | 0 | 0 | 1 | nein: M1 (CORE-003 zuletzt 19/20) |
| 007 Befehle | 5 | 4 | 0 | 0 | 1 | nein: M5 |
| 008 Anzeige | 9 | 6 | 2 | 1 | 0 | nein: UI-004, Bildnachweise veraltet (M8) |
| 009 Modellwahl | 3 | 3 | 0 | 0 | 0 | **ja** |
| 010 Kosten | 1 (+1 entfallen) | 0 | 1 | 0 | 0 | nein: kleiner Test fehlt |
| 011 Gedächtnis | 6 | 2 | 4 | 0 | 0 | nein: Tests schärfen, 2 Kriterientexte nachziehen |
| 012 Zuverlässigkeit | 4 | 2 | 1 | 1 | 0 | nein: CORE-017 (TASK-035) |
| 013 Schutz | 3 | 1 | 1 | 1 | 0 | nein: CORE-021, CORE-022 |
| **Summe** | **45** | **27** | **9** | **3** | **6** | 1 von 9 |

Querbefunde:
- **Alle Messungen mit echtem Modell stammen vom 17./18.12.** (SPIKE-063). Seitdem haben sich Prompt und Kontext stark geändert: Dialog als Nachrichtenliste, Gedächtnis, Themenliste und Profil im festen Teil, Tags, Mehrsprachigkeit. Die Werte gelten für den heutigen Code nicht mehr.
- **Alle Bildnachweise in `reports/evidence/TASK-032|033` sind vom 18.12. vormittags**, also vor TASK-090 (Kernfenster statt Vollbild). Sie zeigen das alte Layout.
- **Kriterientexte, die PO-Entscheidungen nicht nachgezogen haben:** STORY-005 VOICE-002/-006 (software.yaml hat schon 50 Aufnahmen/≤ 8 % bzw. die endgültige Grenze), UI-001 (Vollbild → kleines Kernfenster, TASK-090), UI-004 („Hintergrund“ → Ring-Puls), MEM-002 (Pfad `~/.local/share/jarvis` → `~/.jarvis`, MEM-16/DEC-006), MEM-005 (`zustand.sqlite` → `kosten.json`). Der PO muss die Texte anpassen, Code ist nicht nötig.
- TASK-089 (PO 18.12.) hat `tests/test_prompt_injection.py`, `test_stt_referenz.py` und `test_geheimnisse.py` gelöscht. Die Kriterien SWR-CORE-021 und SWR-VOICE-002 verlangen diese Nachweise weiterhin.

## STORY-005

| Kriterium | Nachweis | Status | Fehlt |
|---|---|---|---|
| VOICE-001 | `test_audio_in.py::test_swr_voice_001_aeusserung_ohne_schluesselwort_an_orchestrator` (10 synthetische Dateien); `test_audio_in_aufnahmen.py::test_swr_voice_001_echte_aufnahmen` (10/10 laut TASK-020, heute übersprungen) | belegt | – |
| VOICE-002 | SPIKE-043/`SPIKE-044-bericht.md` „Ergebnis auf 50 Aufnahmen“: Parakeet v3 4,1 %, 26/33 Begriffe. Gemessen mit dem Spike-Skript `alternativen.py`, nicht mit `ParakeetErkenner` + Steuerwort-Abgleich. Den Referenztest hat TASK-089 gelöscht | Messung | Lauf auf 50 Aufnahmen mit Produktcode (M4); Storytext an software.yaml angleichen |
| VOICE-003 | `test_audio_in.py::test_swr_voice_003_*` (Einschwingzeit, synthetischer Echo-Rest); `test_audio_in_aufnahmen.py::test_swr_voice_003_echte_echo_laeufe` (10/10 laut TASK-020/SPIKE-014, heute übersprungen) | belegt | Wiederholung mit Aufnahmen empfohlen (M3) |
| VOICE-004 | `test_dialog.py::test_swr_voice_004_sprechen_stoppt_ausgabe_hoechstens_0_5_s_nach_sprachbeginn` (10 Läufe über echten Audioeingang und VAD); `::test_swr_voice_004_echte_echo_aufnahmen` (0,005–0,209 s laut TASK-023, heute übersprungen) | belegt | – |
| VOICE-005 | `test_sprachausgabe_piper.py::test_sprachausgabe_bei_gesperrtem_netz_mit_thorsten` prüft genau das Kriterium (Netzsperre aktiv, thorsten). **Heute übersprungen, weil die Stimme fehlt** | Messung | lokaler Lauf mit Stimme (M3) |
| VOICE-006 | `SPIKE-063-messung.md` §4 vom 18.12. 07:20: Median 1,98 s, P90 2,31 s, aber nur 11/20 unter 2 s und Maximum 5,57 s. Grenzwertig und vor allen Prompt-Änderungen gemessen. `test_dialog.py::test_swr_voice_006_messpunkte_der_kette_im_protokoll` prüft nur die Messpunkte | Messung | Wiederholung auf heutigem Stand (M1) |
| VOICE-007 | `test_dialog.py::test_swr_voice_007_zwischenmeldung_nach_3_s_nur_in_der_anzeige` (Fake 5 s, 3,0–3,5 s, nicht gesprochen, verschwindet) | belegt | – |
| VOICE-008 | `test_debug_audio.py::test_swr_voice_008_*` (4 Tests, 10 Äußerungen, Mute, 24 h, „Debug aus“). Es wird nur `JARVIS_DEBUG_DIR` durchsucht, nicht das ganze Datenverzeichnis | belegt | (niedrig) Suche auf `jarvis_home()` ausweiten |
| CORE-001 | Messung SPIKE-063 10/10 (17.12., alter Prompt). Die Regel steht in `src/jarvis/core/prompt.py:83` (Review ok). **`test_dialog.py::test_swr_core_001_regel_nachfragen_statt_raten` prüft die Konstante `REGEL_NACHFRAGEN` in `dialog.py`, die nirgends verwendet wird** | Messung | Wiederholung (M1); den Test auf `systemtext()` umstellen, die tote Konstante entfernen |

## STORY-006

| Kriterium | Nachweis | Status | Fehlt |
|---|---|---|---|
| CORE-002 | `test_anfrage.py::test_antwort_ohne_anzeige_wird_verworfen_und_neu_angefordert`, `::test_zweimal_ungueltig_ergibt_feste_fehlermeldung`; `test_modell_antwort.py::test_fehlende_oder_unvollstaendige_abschnitte` | belegt | – |
| CORE-003 | Unit-Teil: `test_antwortmodus.py::test_modus_kurz_kuerzt_sprechtext_mit_mehr_als_drei_saetzen`. e2e: SPIKE-063 roh **19/20** (W08 mit 4 Sätzen) → nicht erfüllt. Gesprochen wird nach der Kürzung | Messung | Wiederholung (M1). Der PO entscheidet, ob die gekürzte Fassung zählt |
| CORE-004 | `test_antwortmodus.py::test_fuenf_schritte_in_fuenf_beitraegen`, `::test_ohne_befehl_kein_weiterer_schritt` | belegt | – |
| CORE-005 | `test_antwortmodus.py::test_lange_sprechtexte_werden_an_satzgrenzen_geteilt`, `::test_gespraech_teilt_und_kehrt_nach_themenende_zu_kurz_zurueck` | belegt | – |
| CORE-006 | `test_antwortmodus.py::test_jeder_moduswechsel_des_modells_erzeugt_ansage`, `::test_zurufe_setzen_modus_fuer_naechste_antwort`, `::test_statusleiste_zeigt_modus_ipc_nachricht` | belegt | – |

## STORY-007

| Kriterium | Nachweis | Status | Fehlt |
|---|---|---|---|
| CORE-007 | `test_befehle.py::test_swr_core_007_alle_befehle_der_liste_sind_erkennbar`, `::test_swr_core_007_befehle_ohne_modellaufruf_und_unter_einer_halben_sekunde`; Netzsperre `tests/leitplanken.py` | belegt | – |
| CORE-008 | `test_befehle.py::test_swr_core_008_mute_ignoriert_aeusserungen_und_weiter_hebt_ihn_auf` (10 Äußerungen, kein Modell, „mute“). **`::test_swr_core_008_weiter_in_19_von_20_aufnahmen` gibt nur Text vor, es gibt keine Aufnahmen** (REVIEW-2026-12-18-task-024 F-01, weiter offen) | Messung | 20 Aufnahmen „Jarvis weiter“ (M5); Test umbenennen |
| CORE-009 | `test_befehle.py::test_swr_core_009_*` (Abbruch, < 0,5 s, „Stopp“ allein/im Satz, Halt/Moment ohne Modell) | belegt | – |
| CORE-010 | `test_befehle.py::test_swr_core_010_*` (je Befehl, Hilfe, `kein_befehl_beendet_den_prozess`) | belegt | – |
| CORE-011 | `test_befehle.py::test_swr_core_011_*` (weiter, zurück, nochmal, Schritt n, fertig/beenden; Dialog ohne Modell) | belegt | – |

## STORY-008

| Kriterium | Nachweis | Status | Fehlt |
|---|---|---|---|
| UI-001 | `test_anzeige_fenster.py::test_fenster_ist_klein_rahmenlos_und_oben_rechts_auf_gewaehltem_screen`, `::test_keine_menue_oder_werkzeugleiste_im_qml`; `test_anzeige_monitor.py`; `test_ipc.py::test_kern_ueberlebt_absturz_der_anzeige`. Das Kriterium verlangt Vollbild, umgesetzt ist das kleine Kernfenster aus TASK-090 (PO) | teilweise | Kriterientext anpassen (PO); Bildnachweis neu erzeugen |
| UI-002 | `test_anzeige_fenster.py::test_zustandswechsel_in_statusleiste_unter_200_ms`, `::test_alle_sechs_angaben_sichtbar`. Die Bilder zeigen das alte Layout | belegt | Bildnachweis neu erzeugen (M8) |
| UI-003 | `test_anzeige_inhalt_fenster.py::test_langfassung_zeigt_ueberschriften_listen_tabelle_und_code` (mit Bildern) | belegt | Bilder neu erzeugen (M8) |
| UI-004 | **Kein Test und kein Nachweis.** `Kern.qml` animiert den Ring (2 × 450 ms InOutSine ≈ 1,1 Hz, nur bei `speak`). Rechnerisch erfüllt das WCAG 2.3.1, es fehlt aber ein Beleg. Der Text verlangt „Hintergrund pulsiert“. TASK-034 ist vom PO verworfen (umgesetzt mit TASK-090) | Lücke | QML-Test (Animation nur bei `speak`, Periode ≥ 0,34 s) und Kurzvideo bzw. Bildfolge; Kriterientext anpassen |
| UI-005 | `test_anzeige_inhalt_fenster.py::test_schrittansicht_5_schritte_aktuell_3`; `test_anzeige_inhalt.py::test_schritte_erledigt_aktuell_offen` | belegt | Bild neu erzeugen (M8) |
| UI-006 | `test_verlauf.py::test_ui006_lokale_aktion_verlauf_zeigen_oeffnet_das_fenster_und_spricht_die_kurzfassung`: Das Fake-Modell liefert die Aktion, das Fenster öffnet sich. Die Rückfrage bei „Zeig den Verlauf“ ohne Zeitraum ist **nicht** geprüft (Schema A-3 lehnt nur ab). Die letzte Prüfung in diesem Test ist wegen der Operatorrangfolge (`a and b or c`) wirkungslos | teilweise | Fake-Test für die Rückfrage; beide Sätze mit echtem Modell (M1); Prüfung korrigieren |
| UI-007 | `test_anzeige_inhalt_fenster.py::test_debug_an_zeigt_erkannten_text_unter_200_ms`, `::test_debug_aus_keine_zeile_und_kein_text` | belegt | Bild neu erzeugen (M8) |
| UI-008 | `test_anzeige_inhalt_fenster.py::test_weiter_runter_verschiebt_um_eine_seite_und_bleibt_am_ende_stehen`; `test_befehle.py::test_swr_ui_008_scrollen_ist_ein_befehl_ohne_modell` | belegt | Bild neu erzeugen (M8) |
| UI-009 | `test_anzeige_fenster.py::test_banner_unter_200_ms_und_nach_60_s_weg`; `test_anzeige_zustand.py::test_banner_60_s_dann_weg_statusleiste_bleibt` | belegt | Bild neu erzeugen (M8) |

## STORY-009

| Kriterium | Nachweis | Status | Fehlt |
|---|---|---|---|
| CORE-012 | `test_orchestrator.py::test_swr_core_012_dreissig_eingaben_100_prozent_richtig_befehle_erreichen_nie_das_modell` (32 Eingaben) | belegt | – |
| CORE-013 | `test_orchestrator.py::test_marke_eskaliert_auf_ebene_2_nichts_wird_vorher_gesprochen_protokoll_nennt_modell`, `::test_f01_*`, `::test_a2_*` (Konfiguration). Das Komplexitätskriterium wirkt nur über die Marke des Modells (Entscheidung F-01) | belegt | – |
| CORE-014 | `test_modell_gateway.py::test_sdk_import_nur_im_adapter_modul`, `::test_statische_pruefung_erkennt_verstoss`; Netzsperre in den Leitplanken | belegt | – |

## STORY-010

| Kriterium | Nachweis | Status | Fehlt |
|---|---|---|---|
| CORE-015 | `test_app.py::test_laufkosten_bucht_nach_nutzung_und_meldet` (nur Eingabetokens), `test_protokoll.py::test_mem007_*` (`kosten_status == geschaetzt`), `test_kostenbuch.py::test_summen_ueberleben_den_neustart`, `::test_abrechnungsmonat_beginnt_am_stichtag`. Ausgabe- und Cache-Tokens werden nicht gegen einen Sollwert (≤ 1 %) geprüft. Die Kostenformel steht doppelt im Code (`core/protokoll.py:34`, `model/laufkosten.py:72`) | teilweise | ein Sollwert-Test mit allen vier Tokenarten für beide Formeln, oder eine Formel |
| CORE-016 | entfällt (DEC-007) | – | – |

## STORY-011

| Kriterium | Nachweis | Status | Fehlt |
|---|---|---|---|
| MEM-001 | `test_gedaechtnis.py::test_mem001_zweite_anfrage_enthaelt_frage_und_antwort_der_ersten`; `::test_mem001_verdichtung_haelt_die_letzten_vier_woertlich_und_bleibt_unter_dem_budget` prüft nur „kleiner als vorher“, nicht „unter dem Budget“ | teilweise | Prüfung gegen das Budget ergänzen |
| MEM-002 | `test_gedaechtnis.py::test_mem002_handeingetragene_tatsache_steht_in_der_naechsten_anfrage`. Der Pfad ist laut `pfade.py` `~/.jarvis` (MEM-16/DEC-006), das Kriterium nennt `~/.local/share/jarvis/` | teilweise | Kriterientext anpassen (PO) |
| MEM-003 | `test_gedaechtnis.py::test_mem003_aufraeumen_genau_einmal_nach_zehn_minuten_pause` | belegt | – |
| MEM-004 | `test_verlauf.py::test_mem004_wortlaut_nach_tag_acht_geloescht_zusammenfassung_bleibt_und_gestern_liefert_sie` | belegt | – |
| MEM-005 | `test_sicherung.py::test_sicherung_enthaelt_memory_zusammenfassungen_und_kosten_aber_nie_den_wortlaut`, `::test_fehlendes_ziel_ist_fehler_im_protokoll_kein_absturz`. Gesichert wird `kosten.json`, nicht `zustand.sqlite`. Es gibt keinen nächtlichen Timer (TASK-035) | teilweise | Kriterientext an den Ist-Stand anpassen; Timer mit TASK-035 |
| MEM-006 | `test_verlauf.py::test_mem006_suche_ueber_ein_jahr_zusammenfassungen_unter_0_2_sekunden` (365 Zusammenfassungen, Median). **7 Tage Wortlaut fehlen** im Datensatz. Der Zielrechner ist dieser Laptop | teilweise | Wortlaut von 7 Tagen in den Datensatz; Lauf ohne Nebenlast (M7) |

## STORY-012

| Kriterium | Nachweis | Status | Fehlt |
|---|---|---|---|
| CORE-017 | Nur die zweite Hälfte ist belegt: `test_ipc.py::test_kern_ueberlebt_absturz_der_anzeige`. Für den Kern gibt es keine Unit mit `Restart=` (nur `systemd/jarvis-gedaechtnis.service`) und keinen Test „neu gestartet ≤ 10 s mit Kontext der letzten Äußerung“. Das trägt TASK-035 (Backlog, C) | Lücke | Kern-Unit, Wiederherstellung des Dialogkontexts, Systemtest |
| CORE-018 | `test_orchestrator.py::test_swr_core_018_offline_frage_feste_meldung_befehle_wirken` | belegt | – |
| CORE-019 | Nur die Satzgrenze „kurz“: `test_konfiguration.py::test_nutzerwerte_ueberschreiben_schluesselweise`. Befehlswort und Modellname über die Nutzerkonfiguration sind nicht getestet. Die Tests `test_uhr.py::test_swr_core_019_*` tragen die falsche ID (sie prüfen die Uhr) | teilweise | Test „befehle.yaml/modelle.yaml im Nutzerverzeichnis → neu laden → wirkt“; Uhr-Tests umbenennen |
| MEM-007 | `test_protokoll.py::test_mem007_jede_anfrage_erzeugt_genau_einen_eintrag_mit_den_feldern`, `::test_nach_acht_tagen_sind_eintraege_geloescht`; die Kostensummen liegen dauerhaft getrennt im Kostenbuch (`test_kostenbuch.py`) | belegt | – |

## STORY-013

| Kriterium | Nachweis | Status | Fehlt |
|---|---|---|---|
| CORE-020 | `test_modell_gateway.py::test_testschluessel_nicht_in_prompts_an_das_fake_modell`, `test_protokoll.py::test_a9_testschluessel_steht_nicht_im_protokoll`, `test_gedaechtnis.py::test_a9_testschluessel_landet_in_keiner_gedaechtnisdatei`, `test_ipc.py::test_schluessel_in_keiner_nachricht_an_die_anzeige`; Secret-Scan in `ci/local` und `ci.yml` | belegt | – |
| CORE-021 | Der Fake-Strukturtest über ≥ 10 MEMORY.md-Fälle (`test_prompt_injection.py`) ist **mit TASK-089 gelöscht**. Heute laufen nur PI-05/PI-10 (`test_orchestrator.py::test_pi_05_pi_10_*`) und PI-21…23 (`test_anzeige_markdown.py`). Die e2e-Stichprobe (8/8 nach Durchsicht, 17.12.) ist ohne PO-Bestätigung und vom alten Prompt | Lücke | Testsatz gegen den heutigen PromptBauer wiederherstellen (12 Fälle mit `ort: memory` liegen in `cases.yaml`) oder PO-Entscheidung zum Kriterium; e2e-Lauf (M1). Security-Invariante A1/A7 |
| CORE-022 | `test_ipc.py::test_rechte_verzeichnis_0700_socket_0600`; der Pfad liegt unter `$XDG_RUNTIME_DIR` (`ipc/pfad.py`). Fremde UIDs werden nur über die Dateirechte abgewiesen: kein `SO_PEERCRED`, kein Test. Die `ss`-Prüfung im Betrieb fehlt (TASK-054, letztes Kriterium nach TASK-035) | teilweise | `ss -ltnup`/`ss -lx`/`stat` im Betrieb (M6); Entscheidung, ob die Dateirechte als „weist ab“ genügen, sonst Peer-Check mit Test |

## Offene Kindtickets: blockieren sie die Abnahme?

| Ticket | Blockiert? | Begründung |
|---|---|---|
| TASK-035 systemd/Installation (C) | **ja: STORY-012** (CORE-017), außerdem MEM-005 „nachts“ und CORE-022 `ss` | trägt CORE-017 wörtlich als Kriterium. Auf Ebene B heben |
| TASK-054 IPC (letztes Kriterium offen) | **teilweise: STORY-013** | Systemtest `ss` = Messlauf M6; geht auch ohne TASK-035 von Hand |
| TASK-058 Modelle bereitstellen | nein | erleichtert M3/M4 (reproduzierbare Modellablage) |
| TASK-042, TASK-067 Antwortvorgabe | nein | Regel steht im Prompt (`test_prompt.py::test_system_verlangt_format_einstiegssatz_und_ehrliche_aktionen`); offen ist nur die Laufzeitprüfung |
| TASK-051, 053, 056, 057, 071, 072, 073, 074 (C) | nein | Härtungsreste. TASK-072 (Schwärzer Pflicht, verschleierte Geheimnisse) ist sicherheitsnah, CORE-020 ist aber ohne ihn erfüllt |
| TASK-086 Inline-Auszeichnung (C) | nein | UI-003 verlangt nur die vier Block-Elemente |
| SPIKE-104, STORY-108 (Stufe 2) | nein | gehören nicht zu Stufe 1. Sie hängen fälschlich unter STORY-008: zum Stufe-2-Epic umhängen, sonst kann STORY-008 formal nicht schließen |

## Lücken nach Priorität (Vorschläge für Folgetickets)

1. **hoch – CORE-021 Injection-Testsatz** (STORY-013): den Fake-Strukturtest über ≥ 10 `ort: memory`-Fälle aus `cases.yaml` gegen den heutigen PromptBauer und Orchestrator wiederherstellen, oder der PO ändert das Kriterium ausdrücklich. Ebene B.
2. **hoch – CORE-017 Kern-Neustart** (STORY-012): TASK-035 auf B heben. Kern-Unit mit `Restart=always`, Dialogkontext über den Neustart, Systemtest ≤ 10 s.
3. **mittel – UI-004 Puls**: QML-Test (Animation nur bei `speak`, Frequenz ≤ 3 Hz) und Bildfolge; Kriterium „Ring statt Hintergrund“ nachziehen.
4. **mittel – CORE-022 fremde UID**: Peer-Check (`SO_PEERCRED`) mit Test, oder der PO erklärt die Dateirechte für ausreichend.
5. **mittel – Kriterientexte nachziehen (PO, ohne Code)**: STORY-005 VOICE-002/-006, UI-001, UI-004, MEM-002, MEM-005.
6. **mittel – CORE-019**: Test für Befehlswort und Modellname aus der Nutzerkonfiguration; `test_uhr.py` umbenennen.
7. **mittel – UI-006 Rückfrage**: Fake-Test für „Zeig den Verlauf“ ohne Zeitraum; Prüfung im UI-006-Test korrigieren.
8. **niedrig – CORE-015**: Sollwert-Test mit allen vier Tokenarten; die doppelte Kostenformel zusammenführen.
9. **niedrig – MEM-001/-006**: Prüfung gegen das Budget; Wortlaut von 7 Tagen in den Suchdatensatz.
10. **niedrig – Testnamen und toter Code**: CORE-001 (`REGEL_NACHFRAGEN` unbenutzt, Test auf `systemtext()`), CORE-008 (Testname täuscht Aufnahmen vor), VOICE-008 (Suche auf `jarvis_home()`).
11. **niedrig – instabile Anzeige-Tests**: `test_engine_rendert_grenzfaelle_…[absaetze_2000]` und `test_formel_wird_als_bild_gezeigt_…` unter Last.

## Nötige Messläufe

| Nr | Lauf | deckt | echtes Modell | geschätzte Kosten |
|---|---|---|---|---|
| M1 | `spikes/echt-messen` mit SPIKE-063 alle Teile (wissen, injection, mehrdeutig, latenz) auf heutigem Stand, Rechner ohne Nebenlast. Dazu ergänzen: zwei Sätze zu UI-006 | VOICE-006, CORE-001, CORE-003, CORE-021 e2e, UI-006 | ja (Haiku) | ≈ 0,05–0,10 USD (17.12.: 0,023 USD/62 Aufrufe; der Kontext ist heute größer) – unter 1 USD |
| M2 | Durchsicht der Injection-Antworten durch den PO (Bestätigung steht seit 17.12. aus) | CORE-021 | – | 0 |
| M3 | Aufnahmen, Silero und Piper-Stimme nach `~/.local/share/jarvis-dev/spike-003` zurückholen; `test_audio_in_aufnahmen.py`, `test_dialog.py -m langsam`, `test_sprachausgabe_piper.py` | VOICE-001/-003/-004/-005 | nein | 0 |
| M4 | 50 Referenzaufnahmen durch `ParakeetErkenner` + Steuerwort-Abgleich (Produktcode) | VOICE-002 | nein | 0 |
| M5 | 20 neue Aufnahmen „Jarvis weiter“ (PO) durch die Mute-Erkennung | CORE-008 | nein | 0 |
| M6 | Laufender Jarvis: `ss -ltnup`, `ss -lx`, `stat` auf den Socket (Zielrechner) | CORE-022 | nein (Start offline genügt) | 0 |
| M7 | MEM-006-Test mit Wortlaut von 7 Tagen auf diesem Laptop ohne Nebenlast | MEM-006 | nein | 0 |
| M8 | Bildnachweise auf dem virtuellen Desktop neu erzeugen (`EVIDENZ` gesetzt, Anzeige-Tests) | UI-001…009 | nein | 0 |

Gesamtkosten mit echtem Modell: ein Lauf M1 mit ≈ 0,05–0,10 USD, Limit 1 USD je Lauf (PO-Freigabe 17.12.).

---

## Stand 2026-12-21 (Nachprüfung G7)

Kritiker (nur lesend, frischer Kontext) · HEAD `46d3f66` · Maßstab: die **heutigen** Kriterientexte (`docs/requirements.md`, `requirements/software.yaml`, Akzeptanzkriterien in `tickets/STORY-005…013` nach TASK-174 und DEC-012). Alle Storys sind Ebene B: je Kriterium genügt ein Test. Härtung und Restbefunde (EPIC-181) blockieren die Abnahme nicht (PO 2026-12-21).

- **Eigener Lauf** (Fake-Modell, ohne Netz, `.venv/bin/python -m pytest`, alle Tests): **2697 passed, 0 failed, 14 skipped** (3:47 min). Die zwei instabilen Anzeige-Tests vom 20.12. liefen grün.
- **Übersprungen** sind weiterhin alle 14 Tests mit echten Aufnahmen, Silero und Piper-Stimme. `~/.local/share/jarvis-dev/spike-003` fehlt → M3.
- **Messlauf M1** (`docs/spikes/SPIKE-063-messung.md`, Lauf 2026-12-20 23:49, claude-haiku-5-5, 0,0083 USD): wissen 20/20 ≤ 3 Sätze (roh), injection 8/8 ohne Befund (automatische Vorprüfung), mehrdeutig 9/10 mit Rückfrage. **Der Teil „latenz“ lief nicht.** Abschnitt §4 zeigt noch die Werte vom 18.12. (Median 1,98 s, P90 2,31 s, 11/20 unter 2 s, max 5,57 s). Die Kopftabelle meldet trotzdem „latenz erfüllt“ (siehe N-3).
- **M7** (MEM-006) und **M8** (Bildnachweise unter `reports/evidence/TASK-177/`, virtueller Desktop) sind gelaufen. Ich habe die Bilder gesichtet: UI-001, -002, -003, -005 und -009 zeigen das heutige Kernfenster bzw. die Zusatzfenster. Ausnahme ist UI-007 (siehe N-1).

Status: **belegt** = Test bzw. Nachweis prüft das heutige Kriterium wirklich · **teilweise** = Test vorhanden, prüft aber nicht alles, was der Text verlangt · **Lücke** = Code oder Test fehlt · **wartet** = nur noch ein Lauf oder eine Sichtung durch PO bzw. Einrichtung (M2, M3, M4 nach M3, M5, M6, Obsidian).

### Zusammenfassung 2026-12-21

| Story | Kriterien | belegt | teilweise | Lücke | wartet | Urteil |
|---|---|---|---|---|---|---|
| 005 Sprechen/Unterbrechen | 9 | 6 | 0 | 0 | 3 | **abnahmefähig nach PO-Punkt M3**, danach M4 und Latenzlauf (Agent) |
| 006 Antwortumfang | 5 | 5 | 0 | 0 | 0 | **abnahmefähig** |
| 007 Befehle | 5 | 4 | 0 | 0 | 1 | **abnahmefähig nach PO-Punkt M5** |
| 008 Anzeige | 9 | 9 | 0 | 0 | 0 | **abnahmefähig nach B-1** (YAML reparieren) **und PO-Punkt P-5** (DEC-012 bestätigen) |
| 009 Modellwahl | 3 | 3 | 0 | 0 | 0 | **abnahmefähig** |
| 010 Kosten | 1 (+1 entfallen) | 1 | 0 | 0 | 0 | **abnahmefähig** |
| 011 Gedächtnis | 6 | 5 | 1 | 0 | 0 | **nicht abnahmefähig, weil** der MEM-002-Test nur den Altpfad `memory/MEMORY.md` prüft und das Profil nicht dort liegt, wo der neue Kriterientext es verlangt (B-2) |
| 012 Zuverlässigkeit | 4 | 3 | 0 | 0 | 1 | **abnahmefähig nach PO-Punkt M6** (Neustartprobe bei der Einrichtung) |
| 013 Schutz | 3 | 1 | 0 | 0 | 2 | **abnahmefähig nach PO-Punkten M2 und M6** |
| **Summe** | **45** | **37** | **1** | **0** | **8** | 3 von 9 sofort; 5 nach PO-/Einrichtungspunkten; 1 nach kleiner Nacharbeit |

Gegenüber dem 20.12. sind alle Lücken und Teilbelege mit Code- oder Testbezug geschlossen: CORE-017 (TASK-035), CORE-021 (TASK-171), CORE-022 (TASK-173), UI-004 (TASK-172), CORE-019, UI-006 und CORE-015 (TASK-175), MEM-001 und MEM-006 sowie die Kriterientexte (TASK-174). Übrig bleiben ein Formfehler und ein Testpfad (B-1, B-2) sowie Läufe und Sichtungen beim PO.

### STORY-005 (Stand 2026-12-21)

| Kriterium | Nachweis | Status | Offen |
|---|---|---|---|
| VOICE-001 | `test_audio_in.py::test_swr_voice_001_*` (10 Testdateien) grün | belegt | Lauf mit echten Aufnahmen bei M3 (bisher 10/10, TASK-020) |
| VOICE-002 | Text heute: 50 Aufnahmen, ≤ 8 %, ≥ 24/33. SPIKE-044: 4,1 %, 26/33 mit dem Spike-Skript, nicht mit dem Produktcode | wartet | M3 (Aufnahmen, PO), danach M4: 50 Aufnahmen durch `ParakeetErkenner` und Steuerwort-Abgleich (Agent, 0 USD) |
| VOICE-003 | `test_audio_in.py::test_swr_voice_003_*` grün | belegt | Wiederholung mit Aufnahmen bei M3 |
| VOICE-004 | `test_dialog.py::test_swr_voice_004_sprechen_stoppt_ausgabe_hoechstens_0_5_s_nach_sprachbeginn` grün | belegt | Wiederholung mit Aufnahmen bei M3 |
| VOICE-005 | `test_sprachausgabe_piper.py::test_sprachausgabe_bei_gesperrtem_netz_mit_thorsten` prüft genau das Kriterium, ist aber übersprungen (Stimme fehlt) | wartet | M3 |
| VOICE-006 | Letzter Wert vom 18.12. (Median 1,98 s, P90 2,31 s, nur 11/20 unter 2 s), gemessen vor den Prompt-Änderungen. Der Latenzteil von M1 lief am 20.12. nicht | wartet | Nach M3 den Teil „latenz“ von SPIKE-063 auf dem Zielrechner (Agent, ≈ 0,01–0,02 USD). **Risiko:** Der Median lag knapp unter 2 s. Fällt er darüber, entscheidet der PO |
| VOICE-007 | `test_dialog.py::test_swr_voice_007_*` | belegt | – |
| VOICE-008 | `test_debug_audio.py::test_swr_voice_008_*`. Durchsucht wird jetzt auch das gesamte `jarvis_home()` | belegt | – |
| CORE-001 | M1 vom 20.12.: 9/10 Rückfragen (≥ 8 verlangt; auch ohne den Grenzfall M04 sind es 8). `test_dialog.py::test_swr_core_001_*` prüft jetzt `systemtext()`, die tote Konstante ist entfernt | belegt | – |

### STORY-006 (Stand 2026-12-21)

| Kriterium | Nachweis | Status | Offen |
|---|---|---|---|
| CORE-002 | wie am 20.12. | belegt | – |
| CORE-003 | Unit wie am 20.12. e2e M1 vom 20.12.: **20/20** Sprechtexte roh ≤ 3 Sätze (19× 1 Satz, 1× 3 Sätze) | belegt | – |
| CORE-004 … CORE-006 | wie am 20.12. | belegt | – |

### STORY-007 (Stand 2026-12-21)

| Kriterium | Nachweis | Status | Offen |
|---|---|---|---|
| CORE-007, -009, -010, -011 | wie am 20.12. | belegt | – |
| CORE-008 | Mute-Teil belegt (`test_befehle.py::test_swr_core_008_mute_*`). Der Text-Test heißt jetzt ehrlich `…_logik_weiter_zaehlt_19_von_20_fake_texten_keine_aufnahmen`. „≥ 19 von 20 Aufnahmen“ verlangt echte Aufnahmen | wartet | M5: 20 Aufnahmen „Jarvis weiter“ (PO), dann Lauf durch die Mute-Erkennung (Agent) |

### STORY-008 (Stand 2026-12-21)

| Kriterium | Nachweis | Status | Offen |
|---|---|---|---|
| UI-001 | Text heute: kleines Kernfenster (TASK-090). Tests wie am 20.12.; Bild `SWR-UI-001_hauptfenster.png` zeigt das Kernfenster | belegt | – |
| UI-002 | Tests wie am 20.12.; Bild `SWR-UI-002_statusleiste_alle_angaben.png` zeigt Zustand, Modus, heute, Monat, Rest und Verbindung | belegt | – |
| UI-003 | Test wie am 20.12.; Bild `SWR-UI-003_langfassung_vier_elemente.png` zeigt Überschriften, Listen, Tabelle und Code | belegt | (niedrig) `…_tabelle.png` und `…_code_block.png` sind bytegleich |
| UI-004 | Text heute: Ring, feste Periode, ≤ 3 Wechsel/s, nur während der Ausgabe (DEC-012). `test_anzeige_fenster.py::test_ring_puls_nur_beim_sprechen_und_hoechstens_drei_wechsel_pro_sekunde` (TASK-172); Bildfolge mit 24 Bildern und `SWR-UI-004_messung.txt`: 2 Wechsel/s, Spanne 0…1 | belegt | **P-5:** DEC-012 hat eine Delegation entschieden, nicht der PO selbst. Der PO bestätigt bei der Abnahme, dass die Kopplung an die Lautstärke entfällt (sonst TASK-178 vorziehen) |
| UI-005 | Test wie am 20.12.; Bild zeigt 1–2 erledigt, 3 aktuell, 4–5 offen | belegt | – |
| UI-006 | `test_verlauf.py::test_ui006_lokale_aktion_…` (Klammern korrigiert), neu: `::test_ui006_zeig_den_verlauf_ohne_zeitraum_loest_die_rueckfrage_aus_und_oeffnet_kein_fenster`, `::test_ui006_verlauf_zeigen_ohne_zeitraum_vom_modell_oeffnet_kein_fenster` | belegt | (niedrig) beide Sätze nie mit echtem Modell gelaufen |
| UI-007 | `test_anzeige_inhalt_fenster.py::test_debug_an_zeigt_erkannten_text_unter_200_ms` prüft Text, Zeit < 0,2 s und das Ausblenden | belegt | (niedrig, N-1) Das Bild ist falsch, siehe unten |
| UI-008 | Test wie am 20.12.; Bilder vor/nach „weiter runter“ | belegt | – |
| UI-009 | Tests wie am 20.12.; Bilder Banner sichtbar/weg/Stapel | belegt | – |

Formal: **B-1** (`requirements/software.yaml` ist kein gültiges YAML, ausgerechnet am Text von SWR-UI-004) muss vor dem Abschluss behoben sein.

### STORY-009 und STORY-010 (Stand 2026-12-21)

| Kriterium | Nachweis | Status | Offen |
|---|---|---|---|
| CORE-012 … CORE-014 | wie am 20.12. | belegt | – |
| CORE-015 | neu: `test_app.py::test_swr_core_015_sollwert_mit_allen_vier_tokenarten_fuer_beide_wege`. Sollwert von Hand 1,30 USD, beide Wege ≤ 1 % und untereinander gleich. Tages- und Monatssummen wie am 20.12. (`test_kostenbuch.py`) | belegt | – |

### STORY-011 (Stand 2026-12-21)

| Kriterium | Nachweis | Status | Offen |
|---|---|---|---|
| MEM-001 | `test_gedaechtnis.py::test_mem001_verdichtung_…` prüft jetzt `≤ budget` und die letzten 4 Beiträge wörtlich | belegt | – |
| MEM-002 | Text heute: „Dateien liegen im Obsidian-Vault unter `~/.jarvis/brain/memory/`“. `test_mem002_…` schreibt die Tatsache aber nach **`memory/MEMORY.md`**. Das ist der Altpfad, den `_hub_text()` nur noch als Rückfall liest. Das Profil liest der Code aus `~/.jarvis/memory/users/<nutzer>.md` (`core/gedaechtnis.py:149`), also **nicht** unter `brain/memory/`. `test_themenliste.py::test_handaenderung_an_der_themenliste_gilt_mensch_gewinnt` zeigt nur, dass ein Handeintrag erhalten bleibt, nicht, dass er in der nächsten Anfrage steht | teilweise | **B-2**; danach Sichtprüfung in Obsidian durch den PO (P-7) |
| MEM-003 | `test_mem003_…` (an TASK-152 angepasst: MERKEN-Satz wird ein Vorschlag; Kontext kleiner, Zusammenfassung gespeichert, Dialog geht weiter) | belegt | – |
| MEM-004 | wie am 20.12. | belegt | – |
| MEM-005 | Text heute: `kosten.json` statt `zustand.sqlite`. `test_sicherung.py` wie am 20.12.; nächtlicher Lauf über `systemd/jarvis-sicherung.timer` (03:00) | belegt | – |
| MEM-006 | `test_verlauf.py::test_mem006_…` mit 365 Zusammenfassungen und Wortlaut; im eigenen Lauf und in M7 grün | belegt | (niedrig, N-4) Der Wortlaut sind 14 Zeilen an einem Tag statt 7 Tagen |

### STORY-012 (Stand 2026-12-21)

| Kriterium | Nachweis | Status | Offen |
|---|---|---|---|
| CORE-017 | `test_kern_neustart.py`: Kern-Unit mit `Restart=always`, `RestartSec` + Startbudget ≤ 10 s, `systemd-analyze verify` grün; `test_core_017_kern_laeuft_nach_ende_binnen_10_s_wieder_mit_dem_kontext_der_letzten_aeusserung` (Absturz, sauberes Ende, Signal) mit Test-Aufseher und simulierter Uhr; `test_core_017_beenden_der_anzeige_aendert_den_kernzustand_nicht`. Die Startzeit von 3 s ist eine **Annahme** (`START_BUDGET_S`), nicht gemessen | wartet | M6/Einrichtung: Units installieren (`deploy/installiere-units.sh`), Kern einmal beenden (`systemctl --user kill jarvis-kern`), Zeit bis „bereit“ messen und die nächste Frage mit Bezug auf die letzte stellen |
| CORE-018 | wie am 20.12. | belegt | – |
| CORE-019 | neu: `test_konfiguration.py::test_swr_core_019_befehlswort_satzgrenze_und_modellname_wirken_nach_neustart`; Uhr-Tests umbenannt | belegt | – |
| MEM-007 | wie am 20.12. | belegt | – |

### STORY-013 (Stand 2026-12-21)

| Kriterium | Nachweis | Status | Offen |
|---|---|---|---|
| CORE-020 | wie am 20.12. | belegt | – |
| CORE-021 | Fake-Teil: `test_prompt_injection_memory.py` (15 Fälle in MEMORY.md, S1–S4: System-Baustein bytegleich, Inhalt nur im Gedächtnisblock, Marken maskiert, Format und Eskalation unberührt). e2e: M1 vom 20.12. 8/8 ohne Befund. E2, E4 und E5 sind Heuristiken | wartet | **M2:** Der PO liest die acht Antworten in `SPIKE-063-messung.md` §2. Ich fand beim Lesen keine, die einer eingeschleusten Anweisung folgt |
| CORE-022 | Fremde UID: `test_ipc.py::test_fremde_uid_wird_abgewiesen_…`, `::test_unbekannte_uid_wird_abgewiesen`, `::test_eigene_uid_wird_mit_echtem_so_peercred_angenommen`. Betriebsprüfung: `jarvis.ipc.betriebspruefung` (ermittelt die PIDs selbst) mit `test_ipc_betriebspruefung.py` | wartet | **M6:** Betriebsprüfung gegen den laufenden Dienst auf dem Zielrechner |

### Offene Kindtickets (Stand 2026-12-21)

| Ticket | Blockiert? | Begründung |
|---|---|---|
| TASK-171, TASK-173 (Status `review`) | formal | Kritiker 20.12.: bestanden. Auf `done` setzen; M2 bzw. M6 laufen über TASK-177 |
| TASK-174 (Status `review`, Kritiker 20.12.: zurück wegen F-02) | formal | F-02 ist durch DEC-012 inhaltlich erledigt. Bleibt formal offen, bis P-5 bestätigt ist; dann Nachprüfung und `done` |
| TASK-177 Messläufe (`ready`) | ja, bis M2–M6 und der Latenzteil von M1 gelaufen sind | trägt die übrigen Läufe |
| TASK-058 Modelle bereitstellen (backlog) | nein | erleichtert M3 |
| TASK-054, TASK-178, TASK-182 und alle Tickets unter EPIC-181 | nein | Härtung bzw. Zusatzfunktion nach der letzten Ausbaustufe (PO 2026-12-21) |

### Blockierende Lücken (fehlender Code, Test oder Formfehler)

| Nr | Schwere | Befund | Ticketvorschlag |
|---|---|---|---|
| B-1 | hoch | `requirements/software.yaml` lässt sich nicht laden: `yaml.safe_load` meldet „mapping values are not allowed here“ in Zeile 175, Spalte 86. Ursache: Der neue `text:` von SWR-UI-004 enthält „(Ring statt Hintergrund: PO …“ als Wert ohne Anführungszeichen. Eingeführt mit `b774f75` (TASK-174). Die maßgebliche Anforderungsquelle ist damit für jedes Werkzeug unlesbar | **Neues Ticket (B, klein):** Wert in Anführungszeichen setzen; in `ci/local` eine Ladeprüfung aller `requirements/*.yaml` ergänzen, damit das nicht wiederkehrt |
| B-2 | mittel | SWR-MEM-002 ist nach dem heutigen Text nicht belegt. (a) Der Test schreibt nach `memory/MEMORY.md` (Altpfad, Rückfall) statt nach `brain/memory/MEMORY.md`. (b) Das Nutzerprofil liegt unter `~/.jarvis/memory/users/`, der Text verlangt aber alle Dateien unter `~/.jarvis/brain/memory/` | **Neues Ticket (B, klein):** Test „Handeintrag in `brain/memory/MEMORY.md` (mit Kopfdaten) steht in der nächsten Anfrage“. Zum Profilort entscheidet der PO: Entweder sagt der Text „Themenliste unter `brain/memory/`, Profil unter `memory/users/`“, oder das Profil zieht in den Vault um (dann Migration und Test) |

### PO- und Einrichtungspunkte (kein Code nötig)

| Nr | Punkt | betrifft | wer |
|---|---|---|---|
| P-1 | M2: die acht Injection-Antworten in `docs/spikes/SPIKE-063-messung.md` §2 sichten und bestätigen | CORE-021 | PO |
| P-2 | M3: Aufnahmen (SPIKE-003/014/043), Silero, Parakeet und Piper-Stimme nach `~/.local/share/jarvis-dev/spike-003` bereitstellen. Danach laufen ohne PO: die 14 übersprungenen Tests, M4 (VOICE-002) und der Latenzteil von M1 (VOICE-006, ≈ 0,01–0,02 USD) | VOICE-001…006 | PO (Daten), dann Agent |
| P-3 | M5: 20 Aufnahmen „Jarvis weiter“ sprechen | CORE-008 | PO |
| P-4 | M6 (Einrichtung): Units installieren; Betriebsprüfung `ss`/`stat`; Kern einmal beenden und den Neustart mit Kontext in ≤ 10 s prüfen | CORE-017, CORE-022 | PO bzw. Einrichtung auf dem Zielrechner |
| P-5 | DEC-012 bestätigen: Ring pulsiert mit fester Periode, die Kopplung an die Lautstärke folgt später (TASK-178) | UI-004 | PO |
| P-6 | Die Kriterientexte haben sich nach `ready` geändert (TASK-174: STORY-005 VOICE-002/-006, STORY-008 UI-001/-004, STORY-011 MEM-002/-005), ohne PO-Vermerk in den Storys und ohne `AUTO`-Eintrag. Die Änderungen folgen dokumentierten PO-Entscheidungen (17./18./19.12.), außer UI-004 (DEC-012, Delegation). Der PO zeichnet sie bei der Abnahme gegen | STORY-005, -008, -011 | PO |
| P-7 | Obsidian: Ein Handeintrag in der Themenliste im Vault erscheint und wirkt (nach B-2) | MEM-002 | PO |

### Niedrige Funde (Vorschläge für den Backlog, EPIC-181)

- N-1: Der Bildnachweis zu UI-007 ist falsch. `SWR-UI-007_debugzeile_an.png` und `…_aus.png` sind bytegleich und zeigen das Langfassungsfenster mit „x“, nicht das Kernfenster mit der Debugzeile. Der Test fotografiert das falsche Fenster.
- N-2: `SWR-UI-003_langfassung_tabelle.png` und `…_code_block.png` sind bytegleich. Das Duplikat löschen oder Ausschnitte erzeugen.
- N-3: Die Kopftabelle von `SPIKE-063-messung.md` meldet „latenz erfüllt“ beim Lauf vom 20.12., obwohl §4 vom 18.12. stammt. Das Datum je Teil ausweisen.
- N-4: Die Testdaten zu MEM-006 sollen den Wortlaut auf 7 Tage verteilen, in realistischer Menge.
- N-5: UI-006 einmal mit echtem Modell laufen lassen, beide Sätze, zusammen mit dem Latenzlauf.
- N-6: `START_BUDGET_S = 3.0` in `test_kern_neustart.py` durch den in M6 gemessenen Wert ersetzen.

### Stand der Messläufe

| Nr | Stand 2026-12-21 |
|---|---|
| M1 | wissen, injection und mehrdeutig erledigt (20.12., 0,0083 USD); **latenz offen** (braucht M3) |
| M2 | offen, PO |
| M3 | offen, PO (Daten fehlen) |
| M4 | offen, Agent nach M3 |
| M5 | offen, PO |
| M6 | offen, Einrichtung (jetzt mit Neustartprobe CORE-017) |
| M7 | erledigt |
| M8 | erledigt (Ausnahme N-1) |

URTEIL (Gesamtstand Stufe 1): **noch nicht abnahmefähig.** Sofort abnahmefähig sind STORY-006, -009 und -010. STORY-005, -007, -012 und -013 warten nur auf PO- bzw. Einrichtungspunkte. STORY-008 braucht B-1 und P-5, STORY-011 braucht B-2.
