---
id: TASK-156
type: TASK
title: "Stufe 1a: „Vergiss …“ bereinigt auch Eingang, Wortlaut und Kurzfassung (SEC-F-55, F-02/F-03 TASK-132)"
level: C
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde 2026-12-20 (Kritiker, Security-Audit)"
  summary: "docs/reviews/REVIEW-2026-12-20-task-132-126.md F-02, F-03; docs/reviews/SECURITY-2026-12-20-task-132-126.md SEC-F-55"
history:
  - { ts: 2026-12-20T15:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T16:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO-Entscheidungen vom 2026-12-20 eingetragen, Freigabe zur Umsetzung (Zeit geschätzt)" }
  - { ts: 2026-12-20T17:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Umsetzung begonnen (Zeit geschätzt)" }
  - { ts: 2026-12-20T18:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Umsetzung und gezielte Tests grün; ci/local und Freigaben stehen aus (Zeit geschätzt)" }
  - { ts: 2026-12-20T18:20:00Z, by: R4, event: status, from: review, to: in-arbeit, note: "Kritiker F-04 / Security SEC-F-68: Dateiname behält den vergessenen Text; wartet auf PO-Entscheidung a (Thema umbenennen) oder b (Name bleibt, Antwort nennt es) (Zeit geschätzt)" }
  - { ts: 2026-12-20T19:30:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Variante a (Umbenennung mit Link-Pflege) umgesetzt, gezielte Tests grün; ci/local und Freigaben stehen aus (Zeit geschätzt)" }
  - { ts: 2026-12-20T20:00:00Z, by: R4, event: status, from: review, to: in-arbeit, note: "Kritiker F-01 (REVIEW task-156-163-166) und Security SEC-F-72..76: zurück an die Umsetzung (Zeit geschätzt)" }
  - { ts: 2026-12-20T21:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Korrekturrunde umgesetzt, gezielte Tests grün; ci/local und Freigaben stehen aus (Zeit geschätzt)" }
  - { ts: 2026-12-20T19:30:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker F-01/F-02 und Security SEC-F-72..76 behoben (Umbenennung, Wortteile wie die Suche, Transaktion mit Register), Security-Audit G8 bestanden; PO-Entscheidungen a (umbenennen) und Wortteile; ci/local grün (2347 passed) (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: „Vergiss …“ bereinigt auch Eingang, Wortlaut und Kurzfassung (SEC-F-55, F-02/F-03 TASK-132)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-task-132-126.md F-02, F-03; docs/reviews/SECURITY-2026-12-20-task-132-126.md SEC-F-55
- **Abgrenzung:** nur die genannten Befunde; vor der Umsetzung entscheidet der PO die offene Frage.

## Akzeptanzkriterien
- [x] PO-Entscheidung liegt vor (2026-12-20)
- [x] Nach „Vergiss X“ ist der Text in Eingang, Kurzfassung/Titel nicht mehr suchbar; der Wortlaut des Gesprächs bleibt (Test mit Fakt aus echtem Dialog)
- [x] Die Antwort nennt ehrlich, was bleibt
- [x] Enthält der Dateiname eines Themas den vergessenen Text, wird die Datei umbenannt; Wikilinks, `MEMORY.md`, `stand.json` und Suchindex folgen, der Stamm im Themenpflege-Prompt enthält den Text nicht mehr; gesperrte Dateien und Dateien des Menschen werden nicht umbenannt, die Antwort nennt das (Test; PO 2026-12-20, SEC-F-68)
- [x] `ci/local` grün; Kritiker und Security-Auditor geben frei  _(ci/local grün 2026-12-20: 2347 passed, 13 skipped; Kritiker und Security-Audit: REVIEW/SECURITY-2026-12-20-task-156-163-166)_

## Notizen & Entscheidungen
- 2026-12-20: angelegt. **PO-Frage offen:** soll „Vergiss“ auch `## Offen und Widersprüche`, `_eingang/`, Kurzfassung/Titel und Wortlaut bereinigen? (Entwurf der Kriterien, Freigabe steht aus.)
- 2026-12-20: **PO-Entscheidung** (Empfehlung übernommen): „Vergiss“ bereinigt Themen, `_eingang/` und Kurzfassung/Titel; der Wortlaut bleibt und die Antwort nennt ihn (zu entfernen mit „Lösche den Verlauf“).

## Umsetzung und Nachweis
- 2026-12-20: `Gedaechtnis.vergiss_bericht` bereinigt zusätzlich Widerspruchszeilen (`^w-`), Dateien in `brain/memory/_eingang/` (Zeilen mit allen Suchwörtern) sowie Titel und Kurzfassung (Kopf und Körper) der Themendateien, die den Text enthalten: sie werden durch „(entfernt)“ ersetzt (über `Lauf._schreibe_thema`: Schemaprüfung, Mensch gewinnt; der Dateiname bleibt). `VergissBericht.eingang` neu. Die Themenliste wird danach neu erzeugt; der Suchindex gleicht sich über Dateistand ab.
- Antwort (`orchestrator.VERGISS_BLEIBT`): nennt den Wortlaut des Gesprächs und „Lösche den Verlauf von heute/gestern“; Orte nennen jetzt auch „Eingang“.
- Test `test_vergiss_lässt_themenliste_und_kopfdaten_der_themen_unberuehrt`: Eingabe angepasst (Kurzfassung ohne den vergessenen Text), da PO jetzt Kurzfassung bereinigen lässt; Aussage (nicht betroffene Kopfdaten bleiben) unverändert.
- Neue Tests in `tests/test_suche_vergiss.py` (TASK-156): Fakt, Widerspruch, Eingang, Kurzfassung, Titel weg und Wortlaut bleibt suchbar; Kurzfassung allein; Antwort nennt Wortlaut und Eingang; gesperrte Datei bleibt.
- Offen: Dateiname einer Themendatei, dessen Titel den Text enthielt, bleibt (Umbenennen ist eine strukturelle Operation). `ci/local` und Freigaben von Kritiker und Security-Auditor stehen aus.
- 2026-12-20: **Offen, PO:** Dateiname, `MEMORY.md`, Wikilinks und der `stamm` im Prompt an das externe Modell behalten den vergessenen Text. a) Thema umbenennen (empfohlen) oder b) Name bleibt und die Antwort nennt es.
- 2026-12-20: **PO-Entscheidung:** Variante a: „Vergiss“ benennt die Themendatei um, sodass der vergessene Text weder im Dateinamen noch in `MEMORY.md`, Wikilinks oder im `stamm` des Prompts steht (Link-Pflege über die Operation `thema_verschieben` bzw. gleichwertig). Neues Kriterium unten.
- 2026-12-20: **Variante a umgesetzt.** Neue Schreiber-Operation `Lauf.thema_umbenennen(alt, neu)` (`thema_verschieben` gab es nicht): neue Datei über `_schreibe_thema` (Schemaprüfung), alte in den Papierkorb des Laufs (`stand.json` folgt), Links `[[alt]]`/`[[alt|…]]`/`[[alt#…]]` in allen Themendateien samt `_archiv/` (Oberthema, Unterthemen, Verwandt, Notizen, `ersetzt_durch`) und das Feld `thema` im Tag-Register samt `Tags.md`; alles in einer Transaktion (scheitert etwas, wird zurückgesetzt). Gesperrte, `verwaltet: mensch`- und von Hand geänderte Dateien werden nie umbenannt (`MenschGewinnt`); Links in solchen Dateien bleiben. `Gedaechtnis.vergiss_bericht` benennt jede Themendatei (auch Archiv), deren Name (Stamm ohne `memory_`) alle Suchwörter enthält, in `memory_entfernt-<n>` um (kleinste freie Zahl, eindeutig auch gegen `_archiv/`, Namensregeln wie `thema_anlegen`; die Hierarchie steht im Kopf `oberthema`, nicht im Namen) und erzeugt `MEMORY.md` neu; `VergissBericht.umbenannt` und `name_bleibt` neu. Antwort nennt Umbenennungen und ehrlich, wenn der Name bleibt (gesperrt/vom Menschen verwaltet). Der Suchindex gleicht sich über den Dateistand ab; der `stamm` im Themenpflege-Prompt wird aus den Dateien erzeugt. Tests: 6 neue in `tests/test_suche_vergiss.py` (Umbenennung samt Link, Hub, stand.json, Tag-Register, Index, Stamm; eindeutige Namen; gesperrt; nur gesperrt; von Hand geändert; Antwort); gezielt 34 grün, dazu `test_gedaechtnis*`, `test_orchestrator`, `test_bindung_struktur`, `test_haertung_schreiber`, Tags/Notbremse grün; `ruff` für die geänderten Dateien sauber (zwei fremde Funde in `config/schema.py`, `test_ruecknahme_folge.py`). Bleibt: Journal, Vorzustände, Papierkorb und gespeicherte Pläne enthalten den alten Namen (steht in der Antwort); Links in gesperrten Dateien behalten den alten Namen. `ci/local` und Freigaben stehen aus.
- 2026-12-20: **PO-Entscheidung (a), Wortteile:** „Vergiss“ behandelt Wortteile wie die Suche. Ein Suchwort trifft jedes Token, das damit beginnt (gleiche Normalisierung und Präfixregel wie `Verlauf.suchen`); gilt für Fakten, Widersprüche, Titel, Kurzfassung, Eingang und Dateinamen. Ein einzelner Buchstabe gilt nur als ganzes Token (die Suche ignoriert ihn).

## Korrekturrunde 2026-12-20 (Kritiker F-01, F-02, F-09; Security SEC-F-72, -73, -75, -76)
- **F-01 / SEC-F-72:** `Lauf.thema_umbenennen` meldet Dateien, in denen der alte Name bleibt (gesperrt, `verwaltet: mensch`, von Hand geändert; auch `Tags.md`); `vergiss_bericht` übernimmt sie samt `MEMORY.md` in `VergissBericht.links_bleiben`, die Antwort nennt sie („Links in … zeigen noch auf den alten Namen“), ohne den vergessenen Text (trägt der Dateiname selbst den Text, steht ein Platzhalter). Links `[[alt.md]]`, `[[themen/alt]]` und `[[_archiv/alt]]` werden mit ersetzt. `Tags.md` und `MEMORY.md` werden nach der Umbenennung neu erzeugt.
- **F-02:** Präfixregel in `vergiss_bericht` (siehe PO-Entscheidung). Kein Bestandstest festgeschrieben die Ganzwort-Regel; keiner wurde angepasst.
- **SEC-F-73:** `tags.json` und `Tags.md` liegen in der Transaktion von `thema_umbenennen`; ein Fehler (`OSError`, `GrenzeUeberschritten`) setzt beide zurück (Tests parametrisiert).
- **SEC-F-75:** `_zurueck_auf` setzt eine Datei nur zurück, wenn ihr Inhalt dem entspricht, was der Lauf zuletzt geschrieben hat; sonst bleibt sie (Handänderung des Menschen), der Vorzustand liegt als Kopie im Papierkorb, das Journal vermerkt `op_zurueck`/`konflikt`. Ein `HandGeaendert` beim Schreiben eines Links lässt nur diese Datei aus (sie steht in `links_bleiben`).
- **SEC-F-76:** `_neuer_name` prüft im ganzen Vault (alle `*.md` unter `brain/` außer versteckten Ordnern, auch hängende Symlinks); die Antwort unterscheidet gesperrt/verwaltet von technischen Gründen (`name_technisch`, z. B. Grenze je Lauf) und nennt den echten Grund.
- **F-09:** Antwort bei `PfadUnzulaessig` unterscheidet „Journal nennt einen Ort, den ich nie beschreibe“ von Symlink/außerhalb; „Vergiss“ benennt bereits `memory_entfernt-<n>` nicht erneut um.
- Tests: `tests/test_vergiss_korrektur.py` (neu, vor der Umsetzung rot: 24 von 26). Nicht Teil dieser Runde: F-03 (anstehende Themenpflege-Aufträge), Register in der Transaktion war SEC-F-73 und ist jetzt erledigt.
