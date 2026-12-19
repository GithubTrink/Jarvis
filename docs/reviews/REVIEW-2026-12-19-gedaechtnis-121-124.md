# Kritische Bestandsaufnahme – Gedächtnis Welle 3 (TASK-121 bis TASK-124)

> Kritiker-Review in frischem Kontext (`rollen/generalist-stufe-s.md`, `r7-reviewer.md`). Das Dokument ist eine **Empfehlung**, keine Freigabe.

Stand 2026-12-19 · Prüfer: MSDP-Kritiker (frischer Kontext, nur Beschreibung, Akzeptanzkriterien und Nachweise gelesen) · Commit: f2e59a2 + uncommittete Änderungen
Quellen: `src/jarvis/core/gedaechtnis_schreiber.py`, `core/themen.py` (376 Z.), `core/gedaechtnis.py`, `core/prompt.py`, `core/orchestrator.py`, `core/gk_auftrag.py`, `gk/arbeiter.py`, `gk/statistik.py` (208 Z.), `gk/themenpflege.py` (116 Z.), `gk/planer.py` (Ausschnitt `_bausteine`/`baue`), `model/anthropic_adapter.py:71-73`, `model/modell-antwort.schema.json`; Tests `tests/test_operationen_teil1.py`, `test_themenliste.py`, `test_themenabruf.py`, `test_themenpflege.py`, Diff `tests/test_gedaechtnis.py`, `tests/test_gk.py`; Konzept `docs/discovery/stufe-1a-konzept.md` §9.5–§9.7
Anlass: Abnahme Welle 3, Strang Gedächtnis
Auftrag: Ticket-Prüfung TASK-121, TASK-122, TASK-123, TASK-124 = Gate G4 und Abnahme G7 mit URTEIL (`docs/04` §1)
Bewusst nicht geprüft: Inhalte von TASK-120/128/129 im selben Diff (Bündeln, Hinweise, Freigabe/Datenklassen, OpenAI-Adapter) außer dort, wo TASK-124 sie nutzt; `ci/local` selbst (ersetzt durch vollständigen Lauf `pytest` + `ruff`).

Eigene Läufe: `pytest` vollständig **1501 passed** (175 s), `ruff check src tests` sauber; die vier Ticket-Testdateien + `test_gedaechtnis.py` + `test_prompt.py`: 130 passed.
Akzeptanzkriterien gegen den freigegebenen Stand (Commit f2e59a2, `ready`) verglichen: Wortlaut in allen vier Tickets unverändert, nur Häkchen gesetzt.

## Zusammenfassung in 60 Sekunden
Die Umsetzung trägt: Operationen mit Feld-, Längen-, Einzeiligkeits- und Schwärzungsprüfung, `bereich_vorschlagen` immer nur als Vorschlag, keine Themengrenze, Schemaprüfung vor dem Schreiben, „Mensch gewinnt“ an Themendateien und Hub, Idempotenz auf allen drei Ebenen (Plan, Hub, Themenpflege-Prüfsumme), Themenabruf ohne Modell im veränderlichen Teil, `gedaechtnis_zeigen` ohne jeden Pfadbezug und ein Themenpflege-Auftrag, der nur K1-Statistik an das freie Modell gibt (zusätzlich durch die Freigabe im Planer gefiltert). Die Tests sind überwiegend aussagekräftig (abgelehnte Fälle, Grenzfälle, Zählung der Dateilesungen).
**Hauptproblem (TASK-122):** Die Kürzung von `MEMORY.md` im Prompt schneidet hinten ab. Sobald die Themenliste ihr Budget füllt – bei unbegrenzten Themen bald der Fall –, fallen `## Immer wichtig` und `## Notizen` (dorthin wurde die alte `MEMORY.md` migriert) aus dem Prompt. Das widerspricht der im Kriterium festgelegten Kürzungsreihenfolge und macht die Migration für den Prompt verlustbehaftet. Daneben drei mittlere Funde (Sperre bei `stand.json`, Vorschlagsflut beim Hub, unbegrenzte Planablage).

Urteil je Ticket: TASK-121 bestanden · TASK-122 **zurück** (F-01) · TASK-123 bestanden · TASK-124 bestanden (F-02 als Folgeticket).

## Prüfung je Akzeptanzkriterium

### TASK-121 (Ebene A)
| # | Kriterium | Nachweis / Befund | Erfüllt |
|---|---|---|---|
| 1 | neue Operationen, Felder, Längen, Einzeiligkeit, Maskierung, Schwärzer | `_FELDER`, `_pruefe_operation`, `_text` (≤300/≤60, Zeilentrenner, keine `#`/`[[`); `schreibe()` schwärzt den ganzen Text; 11 Ablehnungsfälle + Schwärzungstest | ja |
| 2 | `bereich_vorschlagen` immer Vorschlag | `_bereich_vorschlagen` ruft nur `_vorschlag`; Test in `auto` und `probe` vergleicht Register-Datei byteweise; Begründung und Beispiele in `vorschlaege.md` | ja |
| 3 | Themen unbegrenzt, `probe` wirkt direkt | 25 Themen ohne Vorschlag; einzige Grenze `operationen_max` (Test 4 ok + 2 `grenze`); beide Betriebsarten | ja |
| 4 | Kopfschema, Schaden → Vorschlag | `_pruefe_themaschema` vor jedem `_schreibe_thema`; 4 Schäden, Test passt Prüfsumme an, damit wirklich die Schemaprüfung greift (gut) | ja |
| 5 | >6000 Zeichen/40 Fakten → einmal „teilen“ | `_teilen_pruefen` mit Entdoppelung; 45 Fakten → 1 Vorschlag | ja |
| 6 | Plan vor Ausführung gespeichert, zweiter Lauf ändert nichts | `_plan_speichern` (geschwärzt), Test vergleicht alle `.md` byteweise | ja (siehe F-04) |
| 7 | Arbeiter mit allen Operationen, unbekannte im Journal | `test_arbeiter_fuehrt_einen_plan_mit_allen_operationen_aus` | ja |
| 8 | Regression | 1501 passed, ruff sauber | ja |

### TASK-122 (Ebene B)
| # | Kriterium | Nachweis / Befund | Erfüllt |
|---|---|---|---|
| 1 | Hub-Kopf, Abschnitte, Liste aus Kopfdaten, stabil | `_neuer_hub`, `themenliste` (sortiert nach Stamm, nur `aktiv`, zwei Ebenen) | ja |
| 2 | Menschenbereiche unberührt, „Mensch gewinnt“ | `themen_sha` im Kopf erkennt Handänderung an `## Themen`; `gesperrt`/`verwaltet: mensch` → Vorschlag; Test vergleicht Rest byteweise | ja (siehe F-03) |
| 3 | Migration ohne Verlust | Inhalt nach `## Notizen`, Vorzustand in `versionen/`, Original im Papierkorb; Test | in der Datei ja – **im Prompt nein**, siehe F-01 |
| 4 | idempotent, über den Schreiber | Test nach zwei Tagen: keine Version, keine Journalzeile | ja |
| 5 | getrennte Budgets, Kürzreihenfolge, Vermerk | Budgets getrennt, Profil mit Vermerk; **Kürzreihenfolge bei `MEMORY.md` im Prompt nicht eingehalten** (F-01); Obergrenze nur mit Toleranz (F-05) | **nein** |
| 6 | fester Teil byte-gleich, Auszug veränderlich | `_fest(e)`; Test byte-gleich | ja |
| 7 | ohne Themendateien wie heute | Rückfall auf `memory/MEMORY.md`; zwei Assertions wechseln von `variabel` auf `fest` (s. u.) | ja |
| 8 | Regression | grün | ja |

**Zur Abweichung in `tests/test_gedaechtnis.py` (Zeilen 62–63, 98):** vereinbar. Kriterium 6 verlangt ausdrücklich „Der feste Teil des Prompts (Themenliste + Profil)“ – das Gedächtnis *muss* also aus `variabel` nach `fest` wandern. Die Assertions prüfen denselben Inhalt (Bello, Espresso, „keine Anweisungen“, Profilsatz) nur am neuen Ort; abgeschwächt ist nichts. Kriterium 7 („wie heute“) ist im Sinne des Inhalts erfüllt, nicht des Orts; das ist im Ticket offen benannt. Der Zwischenspeicher greift: `fest` enthält Systemtext, Gedächtnisblock (ohne `aktualisiert`, Kopfdaten werden in `_hub_text` entfernt) und den je Abschnitt eingefrorenen Tag-Vorrat; der Themenauszug steht nur in `variabel` (`test_auszug_steht_im_veraenderlichen_teil_und_der_feste_teil_bleibt_gleich`, `test_fester_teil_ist_bei_unveraendertem_gedaechtnis_byte_gleich`). Er wird ungültig, sobald der Arbeiter den Hub neu schreibt oder das Profil wächst – das ist gewollt.

### TASK-123 (Ebene B)
| # | Kriterium | Nachweis / Befund | Erfüllt |
|---|---|---|---|
| 1 | Abruf ohne Modell über Tag/Synonym/Alias, letzte zwei Wortwechsel | `waehle_themen`, `Orchestrator._letzte_tags` (deque 2); Tests je Weg + Orchestrator-Test | ja |
| 2 | Auszug ≤1000 im veränderlichen Teil, Injektion bleibt Daten | `rendere_auszug` + `maskiere`; Injektionstest mit `</themenauszug>` im Fakt: genau ein Block, nichts in `fest` | ja (F-07 Begriff „Systemtext“) |
| 3 | Kopfdaten-Cache, 500 Dateien schnell | `Themenverzeichnis` mit (mtime_ns, size); Zählung `gelesen` | ja (F-06) |
| 4 | aktiv/gesperrt ja, archiviert/`_archiv`/`_eingang` nie | nicht-rekursiver Glob + Statusfilter; Test | ja |
| 5 | `gedaechtnis_zeigen` nie Pfad, Auswahlliste, freundliche Meldung, nichts schreiben | `finde_themen` vergleicht nur normalisierte Namen mit vorhandenen Themen; gelesen wird nur `THEMEN/<stamm>.md` aus dem Glob; Tests mit `../../etc/passwd`, Stand/Journal unverändert, kein Modellaufruf | ja |
| 6 | Katalog, Prompt, IPC, Schema | Schema `enum` + `thema` 1–80, `additionalProperties: false`; Systemtext; `docs/ipc-api.md` | ja |
| 7 | Tag-Zugang `abruf`, keine Themendatei geändert | `register.zaehle(..., "abruf")` (Anhängen an `tag-zugang.jsonl`) | ja |
| 8 | Regression | grün | ja |

### TASK-124 (Ebene B)
| # | Kriterium | Nachweis / Befund | Erfüllt |
|---|---|---|---|
| 1 | `tag_vorkommen` in `index.sqlite`, neu aufbaubar, Abgleich mtime/Größe | `Tagstatistik.aktualisiere` mit `tag_quellen`; Tests Neuaufbau, Altbestand | ja |
| 2 | Kennzahlen von Hand nachgerechnet | `haeufigkeit`, `gemeinsam`, `aehnlichkeit` (Jaccard über Abschnitte), `verlauf` | ja |
| 3 | Gruppen ≥ Schwelle, Neues-Thema-Auslöser, deterministisch | Union-Find über sortierte Tags; Grenzfälle getestet | ja (F-09) |
| 4 | Auftrag nach Abschnitt ≤1/h, nachts gründlich, nur K1, K4 nur mit `profil_themen` | Auftrag enthält `gruppen` (Tags+Zahlen) und `themen` (Titel+Tags); `kurzfassungen` nur bei Freigabe K4; im Planer zweite Filterung über `Freigabe.pruefe` (`planer.py:80-121`), Datenblock maskiert `<`/`>` | ja |
| 5 | nur vier Operationen, strukturelle abgelehnt | `ERLAUBTE_OPERATIONEN`-Filter im Arbeiter + Schreiber kennt sie ohnehin nicht | ja |
| 6 | Vorrang, Zurückstellen bei Tageszähler | `_vorrang` (Nr. ≥ 900 nachrangig), `stelle_zurueck` bis nächster UTC-Tag, `hole_zurueckgestellte`; Teilumsetzung offen benannt | ja |
| 7 | Idempotenz über Prüfsumme in `stand.json` | `pruefsumme` der Gruppen | ja (F-02) |
| 8 | Regression | grün; `test_gk.py` erlaubt zusätzlich `index.sqlite` – vom Kriterium gedeckt, keine Abschwächung | ja |

## F-01 — `MEMORY.md` wird im Prompt hinten abgeschnitten: „Immer wichtig“ und migrierte Notizen fallen heraus [hoch]
**Befund.** `themenliste()` füllt allein die Liste bis an das Hub-Budget (`themen.py:166-193`, `passt`: ≤ 1500). `Gedaechtnis.kontext()` kürzt danach den *gesamten* Hub-Text (`# Gedächtnis`, `## Themen` + Liste, `## Immer wichtig`, `## Notizen`) mit `kuerze(…, hub_budget)` am Ende (`gedaechtnis.py`, `kontext()`/`_hub_text`; `themen.py:277-284`). Liste + Überschriften sind dann schon > 1500 Zeichen, also schneidet `kuerze` genau die Bereiche des Menschen weg, dazu die letzten Listenzeilen.
**Szenario.** 20–25 Themen mit üblicher `kurz`-Länge (Konzept: Themen unbegrenzt, TASK-121) → die Liste wird auf ≈1500 Zeichen gekürzt → im Prompt fehlen `- Antworten kurz halten …` aus `## Immer wichtig` und „Der Hund heißt Bello.“ aus der migrierten alten `MEMORY.md`. Bis TASK-122 standen diese Merkpunkte sicher im Prompt (MEM-002); jetzt verschwinden sie still, sobald der Themenbaum wächst.
**Warum das trägt.** Kriterium 5 legt die Kürzreihenfolge für `MEMORY.md` fest („erst die Beschreibungen, dann die zweite Ebene“); Konzept §9.5: `## Immer wichtig` „gilt in jedem Gespräch“. Kriterium 3 (Migration „geht nicht verloren“) ist für die Datei erfüllt, für die Wirkung im Gespräch nicht. Die Tests decken den Fall nicht: `test_themenliste_wird_auf_das_budget_gekuerzt…` prüft nur den Listenabschnitt der Datei, `test_langes_profil_verdraengt…` nur, dass der *Anfang* des Hubs bleibt; `test_bestehende_freie_memory_md…` nutzt einen kleinen Baum.
**Was ich anders machen würde.** Im Prompt den Hub aus seinen Teilen zusammensetzen: `## Immer wichtig` (≤ 10 Zeilen) zuerst reservieren, Rest des Budgets für die Liste, die mit `themenliste(themen, rest)` (Beschreibungen → zweite Ebene) gekürzt wird; für `## Notizen` entweder ein eigener Anteil oder ausdrücklich „nur in der Datei“ (dann PO-Entscheid, weil die Migration die alten Merkpunkte dorthin legt). Test: 30 Themen + Immer-wichtig-Zeile + migrierte Notiz → beide im Prompt, Länge ≤ Budget. · Aufwand: klein (≈ 1–2 h).

## F-02 — `stand.json` wird von der Themenpflege ohne Schreibsperre geschrieben [mittel]
**Befund.** `Schreiber.stand_setze()` (`gedaechtnis_schreiber.py:241-248`) liest, ändert und schreibt `brain/.gk/stand.json` ohne `schreibsperre`; aufgerufen aus `Themenpflege._erzeuge()` (`themenpflege.py:115`) außerhalb eines Laufs, im Arbeiter-Prozess. Der Kern schreibt dieselbe Datei in seinen Läufen (Vergessen, Rückfall) unter der Sperre.
**Szenario.** Kern-Lauf setzt die Prüfsumme einer gerade geschriebenen Datei; gleichzeitig liest der Arbeiter den alten Stand und schreibt ihn mit dem Themenpflege-Eintrag zurück → der neue Dateistand ist verloren → der nächste Schreibversuch von Jarvis auf diese Datei gilt als „von Hand geändert“ und wird dauerhaft zum Vorschlag.
**Was ich anders machen würde.** `stand_setze` unter `schreibsperre` (oder innerhalb eines Laufs) ausführen; Test mit zwei verschachtelten Schreibern. · Aufwand: klein.

## F-03 — Hub-Vorschlag ohne Entdoppelung [mittel]
**Befund.** `schreibe_hub` legt bei `MenschGewinnt` jedes Mal einen Vorschlag mit der ganzen Themenliste ab (`themen.py:238-240`, `vorschlag_ablegen` ohne Prüfung auf Vorhandenes); der Arbeiter ruft `schreibe_hub` nach jedem Plan und jeder Themenpflege (`arbeiter.py`).
**Szenario.** Der Mensch ändert eine Zeile in `## Themen` oder sperrt den Hub → jeder folgende Abschnitt hängt eine weitere Zeile von bis zu 1500 Zeichen an `_eingang/vorschlaege.md` an.
**Was ich anders machen würde.** Wie bei `thema_teilen`/`bereich_vorschlagen`: nur einen offenen Hub-Vorschlag je Listen-Prüfsumme. · Aufwand: klein.

## F-04 — Planablage `brain/.gk/plaene/` wächst unbegrenzt und überlebt „Vergessen“ [mittel]
**Befund.** `_plan_speichern` (`gedaechtnis_schreiber.py:408-415`) legt je Lauf eine Datei mit allen Operationen (Fakt-, Profil-, Widerspruchstexte) ab; `bereinige()` (`:201-216`) räumt nur `versionen` und `papierkorb`.
**Szenario.** Der Nutzer sagt „Vergiss, dass …“ → `vergessen` entfernt die Zeile aus Profil/Hub, der Text bleibt aber dauerhaft im gespeicherten Plan. Außerdem wächst der Ordner ohne Ende.
**Was ich anders machen würde.** `plaene` in `bereinige()` mit derselben Frist (30 Tage) aufnehmen; Vergessen-Pfad prüfen. · Aufwand: klein.

## F-05 — Budgetgrenzen nur mit Toleranz; Einzeiler wird doch mitten geschnitten [niedrig]
**Befund.** `kuerze()` (`themen.py:277-284`) kürzt auf das Budget und hängt danach `"\n… (gekürzt)"` an (Überschreitung um 13 Zeichen je Baustein); eine einzelne Zeile ohne Zeilenumbruch wird bei `budget` mitten in der Zeile abgeschnitten. Die Tests erlauben dafür `+100`/`+120`/`+200` (`test_themenliste.py`, Budget-Tests), das Kriterium sagt „Summe ≤ `kontext_max_zeichen`“.
**Was ich anders machen würde.** Vermerk in das Budget einrechnen, Einzeiler am Wortende kürzen; Toleranzen in den Tests auf die Länge der Kennzeichnungen begrenzen. · Aufwand: klein.

## F-06 — 500-Themen-Test misst echte Zeit [niedrig]
**Befund.** `test_abruf_mit_500_themendateien_ist_schnell_wenn_der_cache_warm_ist` (`test_themenabruf.py:213-224`) misst mit `time.perf_counter()` < 50 ms, ohne Marker `zeit`; das Kriterium nennt „Fake-Uhr und Zählung der Dateizugriffe“. Die Zählung ist da und trägt den Nachweis; die Echtzeit-Schranke kann auf einer belasteten Maschine flackern.
**Was ich anders machen würde.** Test mit `@pytest.mark.zeit` kennzeichnen (läuft dann in `--voll` getrennt). · Aufwand: Minuten.

## F-07 — „Systemtext“ ist mehrdeutig [niedrig]
**Befund.** Der Anthropic-Adapter sendet `fest` *und* `variabel` als `system`-Blöcke (`anthropic_adapter.py:71-73`). Der Themenauszug ist also nicht im festen Teil, aber formal doch im System-Teil der Anfrage (wie vorher schon der Gedächtnisblock). Der Test prüft – sinnvoll – `prompt.fest`. Zusätzlich stehen Themenliste und Profil jetzt im zwischengespeicherten festen Teil; das verlangt TASK-122, erhöht aber das Gewicht von Inhalt, den das freie Modell über `kurz_setzen`/`thema_anlegen` beeinflussen kann (abgemildert durch `maskiere`, `_auffaellig`, „keine Anweisungen“).
**Was ich anders machen würde.** Im ADR/Konzept festhalten, dass „Systemtext“ den festen Teil meint; mittelfristig den veränderlichen Datenblock als Nutzernachricht statt als System-Block senden (Ebene B, eigenes Ticket). · Aufwand: klein.

## F-08 — Kleinigkeiten an `kurz_setzen` und `bereich_vorschlagen` [niedrig]
**Befund.** `_kurz_setzen` ersetzt den Abschnitt nur, wenn exakt `"\n\n## Fakten\n"` folgt (`gedaechtnis_schreiber.py:633-646`); bei abweichendem Leerraum werden Kopf und Abschnitt Kurzfassung uneinheitlich, ohne dass die Schemaprüfung es merkt. „Alter Stand im Journal“ ist als `vorher_sha` + Versionskopie umgesetzt, nicht als Text im Journal. „Bis zur Bestätigung gilt der nächstliegende vorhandene Bereich“ ergibt sich nur implizit (Register unverändert), ohne Test.
**Was ich anders machen würde.** Abschnitt über `_abschnitt`-Logik statt fester Leerzeilen ersetzen; im Ticket klarstellen, dass SHA + Version der „alte Stand“ ist. · Aufwand: klein.

## F-09 — Neues-Thema-Auslöser nur auf Gruppenebene [niedrig]
**Befund.** `neue_themen` (`statistik.py:171-175`) prüft ganze Gruppen; ein häufiger Einzel-Tag innerhalb einer größeren Gruppe, die schon ein Thema berührt, wird nie als „neu“ erkannt, obwohl das Kriterium „Tag oder Gruppe“ nennt. Das Ergebnis geht nur als Kennzeichen `neu` in den Auftrag.
**Was ich anders machen würde.** Einzel-Tags zusätzlich prüfen oder die Auslegung im Ticket festhalten. · Aufwand: klein.

## Ausdrücklich geprüft, ohne Fund
- `bereich_vorschlagen` legt in `auto` und `probe` nur einen Vorschlag ab; Register-Datei byte-gleich.
- Keine Themengrenze, keine Rückfrage; `thema_anlegen` in `probe` direkt.
- „Mensch gewinnt“: Themendateien über `stand.json`-Prüfsumme, `gesperrt`, `verwaltet: mensch`; Hub über `themen_sha` im Kopf, Bereiche des Menschen bleiben byte-gleich.
- `gedaechtnis_zeigen`: Name wird nie Pfad; Schema verbietet Zusatzfelder; kein Schreib- und kein Modellzugriff.
- Injektion im Fakt bleibt im `<themenauszug>`-Block (Markierungen maskiert).
- Idempotenz: Plan zweimal → alle `schon_wirksam`, Dateien byte-gleich; Hub ohne neue Version/Journalzeile; Themenpflege über Prüfsumme.
- Datenfluss Themenpflege → freies Modell: nur Gruppen (Tag-Namen, Zählwerte) und Titel/Tags (K1); Kurzfassungen (K4) nur nach `Freigabe.pruefe`, im Planer ein zweites Mal gefiltert; kein Wortlaut, keine Zusammenfassung.
- Keine Tests entfernt oder abgeschwächt (die zwei geänderten Assertions in `test_gedaechtnis.py` prüfen gleichen Inhalt am vom Kriterium verlangten Ort; `test_gk.py` erweitert die erlaubten Einträge um den vom Kriterium verlangten `index.sqlite`).
- Fokus: Der Diff enthält Teile von TASK-120/128/129 (Bündeln, Hinweise, Datenklassen); sie sind dort zu prüfen. In den vier Tickets kein Überschuss über die Kriterien hinaus.

## Vorgeschlagene Reihenfolge
1. F-01 beheben (Voraussetzung für G7 von TASK-122).
2. F-02 (Sperre) – vor dem Dauerbetrieb des Arbeiters.
3. F-03, F-04 als je ein kleines Folgeticket (Ebene B).
4. F-05 bis F-09 gebündelt als Ebene-C-Ticket.

## Entscheidung (PO / Tech Lead)
| Fund | Entscheidung (umsetzen → Ticket / zurückstellen / ablehnen) | Ticket |
|---|---|---|
| F-01 | | TASK-122 (zurück) |
| F-02 | | |
| F-03 | | |
| F-04 | | |
| F-05 | | |
| F-06 | | |
| F-07 | | |
| F-08 | | |
| F-09 | | |

---

## Zweiter Durchgang (2026-12-19, Kritiker, frischer Kontext)

Geprüft wurden nur die Korrekturen zu F-01 (hoch), F-05 und F-06. Grundlage: Arbeitsbaum auf f2e59a2. Code: `core/themen.py` (`kuerze`, `_liste_stufen`, `kuerze_hub`), `core/gedaechtnis.py` (`budgets`, `kontext`). Tests: `tests/test_themenliste.py` (neu: `test_viele_themen_verdraengen_immer_wichtig_und_notizen_nicht_aus_dem_prompt`, `test_zu_grosse_notizen_werden_zuletzt_am_ende_gekuerzt_die_themenliste_bleibt`, `test_kuerze_hub_kuerzt_beschreibungen_vor_der_zweiten_ebene`, `test_kuerze_haelt_das_budget_exakt_ein_auch_mit_vermerk`, `test_kuerze_schneidet_eine_einzelne_lange_zeile_am_wortende…`), `tests/test_themenabruf.py:213`.
Eigene Läufe: betroffene Testdateien 302 bestanden. Volle Suite **1540 bestanden**, `ruff` sauber. Dazu Messläufe mit `kuerze_hub` direkt und über `Gedaechtnis.kontext()` (Hilfsfunktion `hub_mit_vielen_themen` der Tests, temporäre Wurzel).
Der Wortlaut der Akzeptanzkriterien von TASK-122 ist gegenüber `ready` (f2e59a2) **unverändert** (8 Kriterien).

### Je Fund

| Fund | Korrektur | Ursache behoben? | Test rot vor der Korrektur? |
|---|---|---|---|
| F-01 | `kuerze_hub` zerlegt den Hub in Kopf, Liste und Rest. Die Liste schrumpft in Stufen (Beschreibungen 60 → 30 → 0, dann zweite Ebene, dann Themen von hinten). Passt nicht einmal die erste Ebene, wird der Rest am Ende gekürzt. | **Nur teilweise**, siehe Z-01. Bei großem und bei kleinem Notizenbereich bleibt „Immer wichtig“ im Prompt. Bei mittlerem Notizenbereich verdrängt er die Themenliste. | Ja: Mit dem alten hinteren Schnitt wären `IMMERWICHTIG` und `ALTMERKPUNKT` bei 40 Themen weggefallen. |
| F-05 | `kuerze` rechnet den Vermerk ins Budget ein. Einzeiler werden am Wortende gekürzt, ohne Leerzeichen hart. Die Budget-Tests prüfen exakt (`<= budget`). | **Ja** für `kuerze` und `kuerze_hub`. Gemessen: `len(kuerze_hub(...)) <= budget` in allen Messläufen. `test_summe…` erlaubt weiter +120, das deckt nur die Kennzeichnungen `[Themenliste]`/`[Profil]` ab und ist vertretbar. | Ja (`len <= budget`). |
| F-06 | `@pytest.mark.zeit` am 500-Themen-Test. | **Ja.** | entfällt |

### Z-01 — Kürzung von `MEMORY.md` nicht monoton: ein mittlerer Notizenbereich wirft die Themenliste aus dem Prompt [hoch] (TASK-122, AC 3/5)
**Befund.** Die erste Schleife in `kuerze_hub` (`themen.py:342-345`) läuft durch *alle* Stufen, auch die, in denen Themen der ersten Ebene von hinten wegfallen. Dabei bleibt der volle Rest (`## Immer wichtig` + `## Notizen`) stehen. Erst wenn der Rest auch ohne ein einziges Thema nicht passt, kommt der Rückweg (`:346-351`), und der lässt alle Namen stehen und kürzt die Notizen. Gemessen über `Gedaechtnis.kontext()` mit 30 Themen und „Immer wichtig“:

| Notizen (Zeichen) | Themen im Prompt |
|---|---|
| 120 | 30 |
| 480 | 29 |
| 960 | 13 |
| 1200 | **6** |
| 7200 | 30 |

Direkt mit `kuerze_hub` und 40 Themen: Bei Notizen von 1400 Zeichen bleiben **0** Themen, bei 1600 Zeichen alle 40.
**Szenario.** Die Migration (AC 3) legt die alte freie `MEMORY.md` nach `## Notizen`. Typisch sind ein- bis zweitausend Zeichen Merkpunkte, also genau der Bereich, in dem die Themenliste aus dem Prompt fällt. Jarvis kennt dann im Gespräch seine Themen nicht mehr. Wächst der Notizenbereich weiter, kehren sie plötzlich zurück. Das ist das Spiegelbild des ursprünglichen F-01: ein Bereich verdrängt still den anderen, nur in umgekehrter Richtung. Der eigene Testname „…die_themenliste_bleibt“ gilt nur für den großen Fall. Kein Test prüft die mittleren Größen.
**Zweite Ursache, gleiche Stelle.** Der Rückweg erkennt die Stufe „nur Namen“ an `"–" in s` (`:347`). Enthält ein Thementitel einen Gedankenstrich („Urlaub – Italien“; `_bezeichnung` lässt ihn stehen), findet er diese Stufe nicht. Gemessen: 40 Themen mit „–“ im Titel und großer Notizbereich ergeben 0 Themen, ohne „–“ alle 40.
**Was ich anders machen würde.** Eine feste, monotone Rangfolge: Kopf und „Immer wichtig“ (≤ 10 Zeilen) zuerst, dann die erste Ebene der Liste (nur Namen), dann Notizen bis zum Rest des Budgets, dann Beschreibungen und zweite Ebene, soweit Platz bleibt. Die erste Ebene wird erst gekürzt, wenn Notizen schon auf null stehen. Alternativ einen festen Anteil des Budgets für Notizen vorsehen (PO-Entscheid). Die Stufe „nur Namen“ über `_BESCHREIBUNG.match(z).group(2)` erkennen statt über das Zeichen „–“. Test: Notizen 0…3000 Zeichen in Schritten. Die Zahl der Themen der ersten Ebene darf mit wachsenden Notizen nie unter die volle Anzahl fallen, solange die Namen allein ins Budget passen. Dazu ein Titel mit „–“. · Aufwand: klein (≈ 1 h).

### Weitere Randfälle (geprüft)
- **Leere Liste:** Liefert Kopf, „Immer wichtig“ und die gekürzten Notizen, Budget eingehalten. In Ordnung.
- **Budget 0:** `kuerze_hub(..., 0)` liefert `""`, `kuerze("abc", 0)` ebenso. In Ordnung. Bei sehr kleinen Budgets (3, 5) bleibt nur ein Bruchstück des Vermerks („… (ge“): kosmetisch, niedrig.
- **Umlaute:** Gemessen wird in Zeichen, nicht in Bytes. Das Budget gilt für Zeichen, also konsistent.
- **Sehr lange Zeile ohne Leerzeichen in „Immer wichtig“:** `kuerze` wirft die ganze Zeile weg, weil vorher ein Zeilenumbruch steht. Übrig bleibt nur die Überschrift (70 von 200 Zeichen genutzt). Ein harter Schnitt wäre nützlicher. Niedrig.
- **Vom Menschen umgebaute Struktur:** Fehlt `# Gedächtnis` (die Datei beginnt mit `## Themen`) oder steht `## Immer wichtig` hinter `## Notizen`, fällt „Immer wichtig“ wieder heraus (gemessen). Der erste Fall geht über `kuerze` (hinterer Schnitt), der zweite kürzt am Ende. Bei „Mensch gewinnt“ ist das hinzunehmen, sollte aber im Rahmen von Z-01 mitgelöst werden, indem die Abschnitte nach Namen und nicht nach Position gesucht werden. Niedrig.

### Abnahme
- **TASK-122:** AC 5 (Kürzreihenfolge) und AC 3 (Migration verlustfrei auch in der Wirkung) sind für mittlere Notizenbereiche weiterhin nicht erfüllt (Z-01). F-05 und F-06 sind behoben. → **URTEIL: zurück**
- TASK-121, TASK-123 und TASK-124 waren nicht Gegenstand dieses Durchgangs. Ihr Urteil aus dem ersten Durchgang gilt unverändert.

| Fund (2. Durchgang) | Entscheidung (PO / Tech Lead) | Ticket |
|---|---|---|
| Z-01 | | TASK-122 (zurück) |

---

## Dritter Durchgang (2026-12-19, Kritiker, frischer Kontext)

Geprüft wurde nur die Korrektur zu Z-01 in TASK-122. Code: `core/themen.py` (`kuerze`, `_liste_stufen`, `_zerlege_hub`, `_baue_hub`, `kuerze_hub`, Z. 277–406) und der Aufruf in `core/gedaechtnis.py` (`kontext()`, Z. 97–110: `kuerze_hub(maskiere(text), hub_budget)` für die Themenliste, `kuerze` für das Profil). Tests: `tests/test_themenliste.py` Z. 382–441 (fünf neue Tests, einer davon mit 30 und 40 Themen parametrisiert).
Eigene Läufe: `tests/test_themenliste.py`, `test_gedaechtnis.py`, `test_prompt.py`, `test_themenabruf.py`: **78 bestanden**. Volle Suite **1546 bestanden** (111 s). `ruff` für die geänderten Dateien sauber.
Kriterien: Der Wortlaut der 8 Akzeptanzkriterien in `tickets/TASK-122.md` ist gegenüber f2e59a2 **unverändert**. Der Diff setzt nur die Häkchen und den Status und ergänzt den Abschnitt „Nachweise“ (5a, 5b).

### Neuer Aufbau
`kuerze_hub` findet die Abschnitte über ihre Überschrift (`## Themen`, `## Immer wichtig`, ohne Rücksicht auf Groß- und Kleinschreibung; alle übrigen gelten als Notizen). Die Reihenfolge in der Datei bleibt erhalten. Gekürzt wird nach fester Rangfolge:
1. Kopf, Überschriften und „Immer wichtig“ (auf ein Drittel des Budgets begrenzt)
2. Namen der ersten Ebene
3. Notizen und übrige Abschnitte
4. Beschreibungen und zweite Ebene

Zuerst werden die Listenstufen bei vollem Notizenbereich durchprobiert. Passt keine Stufe, bleiben alle Namen stehen und die Notizen füllen den Rest des Budgets mit Vermerk. Nur wenn schon die Namen allein nicht passen, fallen Themen von hinten weg. Diese Zahl hängt nicht von der Notizengröße ab. Die Stufe „nur Namen“ wird jetzt über die Regex `_BESCHREIBUNG` erkannt, nicht mehr über das Zeichen „–“. Damit sind beide Ursachen von Z-01 behoben.

### Messungen (Python-Aufrufe im Projekt, Daten nur im Speicher)
| Prüfung | Ergebnis |
|---|---|
| Notizen 0–3000 Zeichen in 25er-Schritten, 30 und 40 Themen, je ohne und mit zweiter Ebene, Notizen als Zeilen, als Einzeile mit Leerzeichen und als Umlaute (12 Reihen × 121 Größen) | Erste Ebene stets **30 bzw. 40** (Minimum = Maximum). Zweite Ebene fällt monoton (22 → 0 bzw. 13 → 0). Budget nie überschritten. „Immer wichtig“ immer enthalten. |
| Idempotenz: `kuerze_hub(kuerze_hub(x)) == kuerze_hub(x)` in allen 1452 Fällen oben und in allen Sonderfällen unten | gilt ausnahmslos |
| Titel mit „–“ („Urlaub – Italien n“), 40 Themen, Notizen 0–3000 | konstant **38** Themen. Die 40 Namen allein brauchen 1470 Zeichen und passen neben Überschriften und „Immer wichtig“ nicht ganz in 1500. 38 ist also das Maximum, kein Verlust durch den Gedankenstrich. |
| Abschnitte vertauscht (Notizen, Immer wichtig, Themen), ohne `# Gedächtnis`, „Immer wichtig“ hinter den Notizen, Überschriften in Großbuchstaben | jeweils alle 35 Themen, „Immer wichtig“ enthalten, ≤ 1500 Zeichen, Reihenfolge bleibt |
| Leere Themenliste, großer Notizenbereich | 1500 Zeichen genau, „Immer wichtig“ enthalten, endet auf „… (gekürzt)“ |
| Budget genau: Text mit genau 1500 Zeichen / 1501 Zeichen; Notizen 1000–4000 in 7er-Schritten | Bei 1500 Zeichen unverändert. Bei 1501 Zeichen auf 1461 gekürzt (am Zeilenende, mit Vermerk). In keinem Fall mehr als 1500 Zeichen, einschließlich Vermerk. |
| Überlange Zeile ohne Leerzeichen: in den Notizen (5000 Zeichen) / als einzige Zeile in „Immer wichtig“ (5000 Zeichen) | Notizen: harter Schnitt, alle 30 Themen, 1500 Zeichen. Immer wichtig: auf ≤ 500 Zeichen gekürzt (487 Zeichen bleiben stehen), alle 30 Themen. |
| 200 Themen (Namen passen nicht) | konstant 54 Themen über alle Notizengrößen, „Immer wichtig“ enthalten |
| Fester Prompt-Teil | `kuerze_hub` ist eine reine Funktion ohne Zeit- oder Zufallsanteil. `test_fester_teil_ist_bei_unveraendertem_gedaechtnis_byte_gleich` ist grün. Bei unverändertem Gedächtnis ist der feste Teil damit byte-gleich. |

Hinweis zur Transparenz: Die Messreihe über `Gedaechtnis.kontext()` mit Hub-Dateien in einer temporären Wurzel hat die automatische Prüfung dieser Sitzung abgelehnt, weil dabei Dateien geschrieben werden. Die Wirkung über `kontext()` belegen deshalb die grünen Tests `test_viele_themen_verdraengen_immer_wichtig_und_notizen_nicht_aus_dem_prompt`, `test_zu_grosse_notizen_werden_zuletzt_am_ende_gekuerzt_die_themenliste_bleibt` und `test_fester_teil_…`. `kontext()` reicht den Hub-Text unverändert (nur maskiert) an `kuerze_hub` weiter. Ob die neuen Tests vor der Korrektur rot waren, habe ich nicht nachgestellt. Die Messwerte des zweiten Durchgangs (0 bzw. 6 Themen) zeigen aber, dass die Monotonie-Prüfung am alten Stand fehlgeschlagen wäre.

### Restfunde (alle niedrig, kein Hindernis für G7)
- **D-01 Umbenannter Themenabschnitt:** Heißt die Überschrift anders als `## Themen` (z. B. „## Meine Themen“), gilt der Abschnitt als Notizen. Die Liste wird dann am Ende gekürzt (gemessen 26 von 35 Themen). Das ist eine Änderung durch den Menschen („Mensch gewinnt“), der Generator schreibt immer `## Themen`. Niedrig, Ebene C.
- **D-02 Übrige Abschnitte nach zu großen Notizen:** Passt ein Abschnitt der Rangstufe 3 nicht mehr ganz, wird er gekürzt und alle folgenden fallen weg, auch kleine (gemessen: `## Eigenes` mit einer Zeile hinter großen Notizen fehlt). Niedrig, Ebene C.
- **D-03 Mehrzeiliges „Immer wichtig“ mit einer überlangen Zeile:** `kuerze` schneidet am letzten Zeilenumbruch, deshalb fällt die überlange Folgezeile ganz weg (gemessen: „- kurz“ bleibt, 5000 × „W“ fehlt). Das entspricht der Regel „nie mitten in der Zeile“. Bei höchstens 10 Zeilen ist der Fall unrealistisch. Niedrig, Ebene C.

### Abnahme
- **Z-01 behoben.** AC 3 und AC 5 sind jetzt auch für mittlere Notizenbereiche erfüllt: Die Themenzahl ist monoton und nie 0, solange alle Namen passen. „Immer wichtig“ bleibt immer im Prompt. Das Budget gilt einschließlich Vermerk. Die übrigen Kriterien von TASK-122 sind wie im ersten Durchgang erfüllt. Nichts abgeschwächt oder entfernt, kein Überschuss über die Kriterien hinaus.
- **TASK-122: URTEIL: freigegeben (G4/G7 bestanden).**

| Fund (3. Durchgang) | Entscheidung (PO / Tech Lead) | Ticket |
|---|---|---|
| Z-01 | behoben | TASK-122 |
| D-01 | | (Vorschlag: Ebene-C-Sammelticket mit F-05..F-09) |
| D-02 | | (dto.) |
| D-03 | | (dto.) |
