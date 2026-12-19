---
id: TASK-127
type: TASK
title: "Stufe 1a: Dateiausgabe PDF über Hilfsprozess; weitere Formate auf Wunsch"
level: B
parent: EPIC-110
depends_on: [TASK-118]
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-17 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-17)" }
---

## Beschreibung
- **Ziel:** Dateiausgabe PDF über Hilfsprozess; weitere Formate auf Wunsch
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-17), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** E-5
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Die Aktion `datei_schreiben` und der Befehl akzeptieren `format = pdf` (Schema erlaubt es bereits, TASK-118); die Positivliste in `ausgabe.yaml` enthält danach `md` und `pdf` (Test)
- [ ] PDF entsteht in einem **kurzlebigen Hilfsprozess** (Markdown → `QTextDocument` → `QPdfWriter`, Plattform `offscreen`, keine neue Abhängigkeit, E-5 Option P1, PO 2026-12-19 angenommen); der Hilfsprozess bekommt keine Schlüssel und keine Umgebung außer der Minimalumgebung (`sec/umgebung.py`), hat ein Zeitlimit und wird bei Zeitüberschreitung beendet (Tests mit Fake-Hilfsprozess)
- [ ] Kein HTML aus dem Modell, keine Bilder, keine externen Verweise im PDF (gleiche Regeln wie in der Anzeige); aktive Inhalte sind ausgeschlossen (Test mit eingebettetem HTML/Link)
- [ ] Layout nach den ersten Dateien bewerten (PO 2026-12-19): Versuch mit Tabellen, Umlauten, Code, Seitenumbruch; Bericht oder Notiz im Ticket mit Beispiel-PDF (synthetischer Inhalt) – ob das Schriftbild reicht, entscheidet der PO
- [ ] Dieselben Regeln wie TASK-118 gelten unverändert für PDF: Namensbildung, nur neue Dateien (`O_EXCL`), Verknüpfungen abgelehnt, atomar, Schwärzer vor der Umwandlung, Journal ohne Inhalt, Erlaubnis „immer“; Fehler des Hilfsprozesses führen zu einer verständlichen Meldung und lassen keine Teildatei zurück (Test)
- [ ] Weitere Formate (`txt`, `csv`, …) nur über die Positivliste in der Konfiguration; ausführbare und aktive Endungen (`sh, py, html, js, exe, svg`) bleiben gesperrt, auch bei geänderter Konfiguration (Test); SVG bleibt TASK-138
- [ ] Tests ohne echten Ausgabeordner (nur `tmp_path`), die Qt-Tests laufen auf dem virtuellen Desktop (offscreen/xvfb); Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 2 ergänzt (Stand `backlog`, Freigabe durch den PO steht aus).
