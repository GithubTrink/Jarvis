---
id: TASK-145
type: TASK
title: "Stufe 1a: Härtung Planer: Operationen je Auftragsart, Auffälligkeitsfilter, Gedächtnisblock abgrenzen"
level: B
parent: EPIC-110
depends_on: [TASK-121, TASK-120]
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde Welle 3 (Kritiker, Security-Audit 2026-12-19)"
  summary: "docs/reviews/SECURITY-2026-12-19-welle3.md SEC-F-12 (mittel; verschärft SEC-F-08 und SEC-F-11)"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten zu Welle 3" }
---

## Beschreibung
- **Ziel:** Härtung Planer: Operationen je Auftragsart, Auffälligkeitsfilter, Gedächtnisblock abgrenzen
- **Quelle:** docs/reviews/SECURITY-2026-12-19-welle3.md SEC-F-12 (mittel; verschärft SEC-F-08 und SEC-F-11)
- **Hinweis:** Vor dem ersten Betrieb mit `aktiv: true` beheben oder per DEC akzeptieren (Empfehlung des Auditors).
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Der Arbeiter führt je Auftragsart nur die dafür erlaubten Operationen aus (`abschnitt`: `thema_anlegen`, `fakt_hinzufuegen`, `profil_ergaenzen`; `themenpflege`: wie TASK-124); alle anderen werden einzeln abgelehnt und im Journal vermerkt (Test je Auftragsart)
- [ ] Auffälligkeitsfilter erweitert (Anweisungs- und Rollenmuster, Markdown-Links, Verweissyntax, URLs) und wirkt auf `kurz`, `profil_ergaenzen`, Titel und Fakten; Treffer gehen als Vorschlag nach `_eingang/` (Testsatz mit Injektionsbeispielen, deutsch und englisch)
- [ ] Der Gedächtnisblock (Themenliste, Profil) steht im Prompt klar als Daten abgegrenzt, mit Hinweis, dass darin Anweisungen nicht gelten; Ausgaben freier Modelle werden vor dem Eintrag in Profil und Themenliste zusätzlich auf Länge, Zeilenzahl und Sonderzeichen geprüft (Tests)
- [ ] Tests mit Fake-Modell/Fake-Transport; gesamte Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus den Befunden zu Welle 3 (Entwurf der Kriterien, Freigabe durch den PO steht aus).
