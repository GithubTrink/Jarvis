---
id: TASK-128
type: TASK
title: "Stufe 1a: Datenklassen an der Prompt-Stelle kennzeichnen, Schalter je Klasse (Vorgabe nach DEC-005), Protokoll je Aufruf ohne Inhalt"
level: B
parent: EPIC-110
depends_on: [TASK-120]
sprint: null
release: "0.1.0"
status: ready
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-18 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-18)" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 3 vom PO freigegeben" }
---

## Beschreibung
- **Ziel:** Datenklassen an der Prompt-Stelle kennzeichnen, Schalter je Klasse (Vorgabe nach DEC-005), Protokoll je Aufruf ohne Inhalt
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-18), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** SIC-17; Namensersatz und strengere Vorgaben bleiben TASK-109
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Jeder Prompt an ein freies Modell setzt sich aus Bausteinen mit einer Datenklasse zusammen: K0 nichts Privates (Katalog, Probe), K1 Tags und Zählwerte, K2 Zusammenfassungen, K3 Wortlaut, K4 Profil und Themeninhalte; die Klasse wird an der Stelle gesetzt, an der der Baustein in den Prompt kommt (Test: ein Baustein ohne Klasse wird nicht gesendet)
- [ ] Konfiguration `datenklassen` in `gedaechtnis_ki.yaml`: je Klasse `frei_extern | anthropic | lokal | aus`; Vorgabe nach DEC-005: K1–K4 `frei_extern`, K0 immer erlaubt; `aus` lässt den Baustein weg, `anthropic` leitet den Auftrag an das bisherige Verfahren (Haiku), `lokal` ist reserviert und wird wie `aus` behandelt, bis ein lokales Modell besteht (Tests je Wert, ungültiger Wert wird abgelehnt)
- [ ] Ist durch die Schalter ein Auftrag nicht mehr sinnvoll (z. B. K2 aus bei `organisieren`), wird er nicht gesendet und geht in den Rückfall; es entsteht kein halber Prompt (Test)
- [ ] Protokoll je Aufruf **ohne Inhalt**: Zeit, Auftragsart, Modellkennung, Datenklassen im Prompt, Zeichenzahl, Ergebnis (ok/Fehlerart), Dauer – nie Text, nie Schlüssel; Datei `~/.jarvis/gk/anfragen.jsonl` mit Rechten 0600 (Test: Prompt mit Beispieltext und Beispielschlüssel, Protokollzeile enthält keines von beiden)
- [ ] Der Schwärzer läuft vor jedem Aufruf an ein freies Modell (Konzept §9.13); Namensersatz und strengere Vorgaben bleiben TASK-109 und sind hier nicht enthalten (Abgrenzung im Ticket belegt, Konfigurationsschlüssel `namensersatz` ist vorhanden, aber nur `false` zulässig)
- [ ] Der Datenschutzschalter des Anbieters („ohne Training“, `zugang.ohne_training`) wird an die Anfrage durchgereicht, wenn gesetzt; Vorgabe `false`; Warnhinweis in der Konfigurationsdatei, dass nach SPIKE-111 damit höchstens ein getestetes freies Modell übrig bleibt (Test auf den Anfragekörper)
- [ ] Anforderung SIC-17 ist in `docs/requirements.md` mit Prüfung und Nachweis verknüpft
- [ ] Tests mit Fake-Transport und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 3 ergänzt (Freigabe durch den PO am 2026-12-19, Stand `ready`).
