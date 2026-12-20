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
