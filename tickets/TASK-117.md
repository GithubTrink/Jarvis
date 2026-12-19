---
id: TASK-117
type: TASK
title: "Stufe 1a: Tagesnotizen nach `memory/verlauf/<JJJJ>/` mit Kopfdaten; Leser kennen beide Orte; Sicherung angepasst"
level: A
parent: EPIC-110
depends_on: [TASK-116]
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-07 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-07)" }
---

## Beschreibung
- **Ziel:** Tagesnotizen nach `memory/verlauf/<JJJJ>/` mit Kopfdaten; Leser kennen beide Orte; Sicherung angepasst
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-07), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** Migration M2
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Tagesnotizen entstehen unter `~/.jarvis/brain/verlauf/<JJJJ>/<datum>.md` (Dateiname nur das Datum, Konzept §8.6/§9.1); das bisherige `~/.jarvis/verlauf/<datum>.md` wird nicht mehr neu angelegt (Test)
- [ ] Kopfdaten (Frontmatter, §9.3): `typ: tagesnotiz`, `datum`, `tags` (Vereinigung der Abschnitts-Tags nach Häufigkeit, höchstens 12), `themen` (Wikilinks), `verwaltet: jarvis`, `schema: 1`; Abschnitt `## HH:MM–HH:MM · Abschnitt NN` mit Blockanker `^a-<datum>-<nr>`; vorhandener Abschnitt mit demselben Anker wird ersetzt statt angehängt (Idempotenz-Test)
- [ ] Die Tags eines Abschnitts stammen aus dem Wortlaut der betroffenen Wortwechsel (TASK-113/114); fehlen sie, steht der Abschnitt ohne Tags und wird nicht blockiert
- [ ] Leser kennen beide Orte: Gedächtnis, Suche (`index.sqlite`) und Aufräumen finden alte Notizen im bisherigen Ordner und neue unter `brain/verlauf/<JJJJ>/`; der Index bleibt neu aufbaubar, Kopfdaten werden nicht als Fließtext indiziert (Tests mit gemischtem Bestand)
- [ ] Migration M2: bestehende Dateien werden nicht automatisch verschoben oder umgeschrieben; die Verschiebung erfolgt über den Schreiber (Journal, Vorzustand), idempotent und rücknehmbar; ein Teilabbruch hinterlässt keine doppelten Notizen (Test)
- [ ] Sicherung (`sicherung.py`) kopiert `brain/` (memory und verlauf) vollständig und nimmt dafür die Schreibsperre; `.gk/versionen/`, `.gk/papierkorb/` und `.obsidian/workspace*.json` sind ausgenommen, `ausgabe/journal.jsonl` ist aufgenommen; der Wortlaut bleibt draußen (Test mit simuliertem Vault, kein Zugriff auf den echten Vault). **PO-Bestätigung** für die Ausnahmen steht noch aus (Konzept §9.13, offen)
- [ ] Der Schwärzer läuft auf jedem Schreibweg; keine Tagesnotiz enthält Schlüssel-ähnliche Zeichenfolgen (Test mit Beispielschlüssel, zusammengesetzt statt als Literal)
- [ ] Der Vault ist Obsidian-tauglich (Wikilinks, Eigenschaften, Tags ohne `#` im Kopf), `.obsidian/` wird nie angelegt oder verändert; Sichtprüfung in Obsidian macht der Mensch in TASK-137
- [ ] Tests mit temporärem `JARVIS_HOME`; Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 2 ergänzt (Stand `backlog`, Freigabe durch den PO steht aus).
