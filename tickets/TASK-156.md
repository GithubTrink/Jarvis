---
id: TASK-156
type: TASK
title: "Stufe 1a: „Vergiss …“ bereinigt auch Eingang, Wortlaut und Kurzfassung (SEC-F-55, F-02/F-03 TASK-132)"
level: C
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: in-arbeit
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
  - { ts: 2026-12-20T17:40:00Z, by: R4, event: status, from: review, to: in-arbeit, note: "Kritiker F-04 / Security SEC-F-68: Dateiname behält den vergessenen Text; wartet auf PO-Entscheidung a (Thema umbenennen) oder b (Name bleibt, Antwort nennt es) (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: „Vergiss …“ bereinigt auch Eingang, Wortlaut und Kurzfassung (SEC-F-55, F-02/F-03 TASK-132)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-task-132-126.md F-02, F-03; docs/reviews/SECURITY-2026-12-20-task-132-126.md SEC-F-55
- **Abgrenzung:** nur die genannten Befunde; vor der Umsetzung entscheidet der PO die offene Frage.

## Akzeptanzkriterien
- [x] PO-Entscheidung liegt vor (2026-12-20)
- [x] Nach „Vergiss X“ ist der Text in Eingang, Kurzfassung/Titel nicht mehr suchbar; der Wortlaut des Gesprächs bleibt (Test mit Fakt aus echtem Dialog)
- [x] Die Antwort nennt ehrlich, was bleibt
- [ ] `ci/local` grün; Kritiker und Security-Auditor geben frei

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
