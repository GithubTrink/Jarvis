---
id: TASK-122
type: TASK
title: "Stufe 1a: `MEMORY.md` als erzeugte Themenliste; getrennte Prompt-Budgets"
level: B
parent: EPIC-110
depends_on: [TASK-121]
sprint: null
release: "0.1.0"
status: ready
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-12 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-12)" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 3 vom PO freigegeben" }
---

## Beschreibung
- **Ziel:** `MEMORY.md` als erzeugte Themenliste; getrennte Prompt-Budgets
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-12), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** löst das heutige Abschneiden des Profils
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] `MEMORY.md` hat Kopfdaten (`typ: hub`, `verwaltet: jarvis`, `aktualisiert`, `schema: 1`) und die Abschnitte `## Themen`, `## Immer wichtig`, `## Notizen` (Konzept §9.5); `## Themen` wird vom Schreiber aus den Kopfdaten der Themendateien erzeugt (Titel + `kurz`, nur Status `aktiv`, zwei Ebenen), nie frei vom Modell geschrieben (Test: Themenliste stimmt mit den Dateien überein, Reihenfolge stabil)
- [ ] Bereiche des Menschen bleiben unberührt: `## Immer wichtig` (höchstens 10 Zeilen) und `## Notizen` werden beim Erzeugen nicht verändert; hat der Mensch `## Themen` von Hand geändert, gilt „Mensch gewinnt“ (Vorschlag in `_eingang/`, Datei bleibt) (Tests)
- [ ] Bestandsdatei: eine vorhandene freie `MEMORY.md` (heutige Form mit Merkpunkten) geht nicht verloren; ihr Inhalt wird beim ersten Erzeugen nach `## Notizen` übernommen, der Vorzustand liegt in `.gk/versionen/` (Migrationstest mit Beispieldatei)
- [ ] Erzeugen ist idempotent und schreibt nur bei Änderung (gleicher Stand → keine neue Version, keine Journalzeile); die Datei entsteht über den Schreiber (atomar, Sperre, Journal)
- [ ] Getrennte Prompt-Budgets (Konzept §9.6): `MEMORY.md` 1500 Zeichen, Profil 1500, Themenauszug 1000, Summe ≤ `kontext_max_zeichen` (4000, bleibt Obergrenze); Kürzen nie mitten in der Zeile, bei `MEMORY.md` erst die Beschreibungen, dann die zweite Ebene; beim Profil Kürzung am Ende mit Vermerk; `Gedaechtnis.kontext()` liefert die Bausteine getrennt gekennzeichnet (Tests mit übergroßen Dateien; ein langes Profil verdrängt die Themenliste nicht mehr und umgekehrt)
- [ ] Der feste Teil des Prompts (Themenliste + Profil) ist bei unverändertem Gedächtnis byte-gleich, damit der Zwischenspeicher gilt (Test); der Themenauszug steht im veränderlichen Teil
- [ ] Ohne Themendateien verhält sich der Prompt wie heute (Regression der bestehenden Gedächtnis- und Prompt-Tests)
- [ ] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 3 ergänzt (Freigabe durch den PO am 2026-12-19, Stand `ready`).
