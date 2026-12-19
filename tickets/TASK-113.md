---
id: TASK-113
type: TASK
title: "Stufe 1a: Wortlaut: Felder `id`, `zu`, `abschnitt`, `tags`, `art`; Anzeige und Suche blenden sie aus"
level: A
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-03 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-03)" }
---

## Beschreibung
- **Ziel:** Wortlaut: Felder `id`, `zu`, `abschnitt`, `tags`, `art`; Anzeige und Suche blenden sie aus
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-03), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** rückwärts lesbar
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Neue Zeilen im Wortlaut (`~/.jarvis/wortlaut/<datum>.jsonl`, Konzept §8.5) tragen `id` (`<datum>-<vierstellige Nummer>`, vom Kern vergeben, nach Neustart durch Lesen der letzten Zeile fortgesetzt, nie doppelt), `abschnitt` (`<datum>-<nr>`, neuer Abschnitt nach jedem Aufräumen), bei Antworten `zu` (Kennung der Äußerung), `art`, `tags` und `tags_quelle` ∈ `modell`, `lokal`, `befehl` (Tests: Fortsetzung nach Neustart, Eindeutigkeit, Abschnittswechsel)
- [ ] Rückwärts lesbar: Zeilen ohne die neuen Felder (Altbestand) werden ohne Fehler gelesen und angezeigt; es wird keine bestehende Zeile umgeschrieben (Wortlaut bleibt „nur anhängen“, Test mit gemischter Datei)
- [ ] `Verlauf.zeigen()` und die Suche geben `id`, `zu`, `abschnitt`, `tags`, `art` und `tags_quelle` nie aus; die Anzeige im Display zeigt sie nicht (Test mit Beispielzeilen, Ausgabe vergleichen)
- [ ] Befehle ohne Modell (z. B. „Jarvis lauter“) bekommen feste Tags aus der Befehlskonfiguration (`befehl/lauter`, `tags_quelle = befehl`); Äußerungen ohne Antwort bleiben ohne Tags, bis der lokale Rückfall (TASK-115) sie ergänzt – die Zeile selbst wird dafür nicht verändert (Konzept §8.1)
- [ ] Der Wortlaut liegt unter `~/.jarvis/wortlaut/` (DEC-006: außerhalb des Vaults, 7-Tage-Frist, nie gesichert); die einmalige Übernahme alter Dateien aus `~/.jarvis/verlauf/wortlaut/` ist idempotent, überschreibt nichts und ist per Test belegt; `JARVIS_HOME` bleibt wirksam
- [ ] Schwärzung und Dateirechte des Wortlauts bleiben unverändert (SIC-Bestand, Test der bestehenden Schwärzungsfälle); Tags enthalten keine Schlüssel-ähnlichen Zeichenfolgen (Prüfung liegt in TASK-114)
- [ ] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 2 ergänzt (Stand `backlog`, Freigabe durch den PO steht aus).
