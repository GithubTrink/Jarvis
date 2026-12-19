---
id: TASK-146
type: TASK
title: "Stufe 1a: Härtung Modellzugang: Größengrenzen, Preisfelder, Probe, Proxy, Schlüsselablage, Zähler-Sperre"
level: C
parent: EPIC-110
depends_on: [TASK-120, TASK-129]
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde Welle 3 (Kritiker, Security-Audit 2026-12-19)"
  summary: "docs/reviews/SECURITY-2026-12-19-welle3.md SEC-F-13 bis -17, -19; docs/reviews/REVIEW-2026-12-19-modellzugang-120-128-129.md F-07, F-08"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten zu Welle 3" }
---

## Beschreibung
- **Ziel:** Härtung Modellzugang: Größengrenzen, Preisfelder, Probe, Proxy, Schlüsselablage, Zähler-Sperre
- **Quelle:** docs/reviews/SECURITY-2026-12-19-welle3.md SEC-F-13 bis -17, -19; docs/reviews/REVIEW-2026-12-19-modellzugang-120-128-129.md F-07, F-08
- **Hinweis:** Bündelt die niedrigen Befunde des Audits und des Kritikers.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Antwort- und Fehlerkörper haben eine Größengrenze (SEC-F-13); `ist_frei` prüft auch `request`, `image`, `web_search` und weitere Preisfelder (SEC-F-14)
- [ ] `FreierZugang.probe` prüft „nur frei“ wie jeder Aufruf oder wird entfernt; Probe ist verdrahtet oder das Ticket vermerkt, warum nicht (SEC-F-15, F-08)
- [ ] HTTP-Clients ohne `trust_env` (kein netrc, keine Proxy-Variablen) (SEC-F-16); `basis_url` nur aus einer Positivliste oder mit Warnung bei Änderung, Schlüsseldatei mit Eigentümer- und Symlink-Prüfung (SEC-F-17)
- [ ] Instanzschutz für den Arbeiter (Sperrdatei) und Sperre für `zaehler.json` und `modelle.json`; beschädigte `modelle.json` führt zu Neuaufbau statt `KeyError` (SEC-F-19, F-08)
- [ ] Katalogabruf nach Fehlschlag mit Pause statt Neuversuch bei jeder Anfrage (F-07); Datenstrom ohne `[DONE]` gilt nicht als Erfolg (F-08)
- [ ] Tests mit Fake-Modell/Fake-Transport; gesamte Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus den Befunden zu Welle 3 (Entwurf der Kriterien, Freigabe durch den PO steht aus).
