---
id: TASK-114
type: TASK
title: "Stufe 1a: Tag-Normalform und Tag-Register (lesen, zählen, Kandidaten)"
level: A
parent: EPIC-110
depends_on: [TASK-113]
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-04 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-04)" }
---

## Beschreibung
- **Ziel:** Tag-Normalform und Tag-Register (lesen, zählen, Kandidaten)
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-04), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** ARCH-055
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Normalform (Konzept §8.3) wird im Kern erzwungen, nicht im Prompt: Kleinbuchstaben, NFC, Leerzeichen und Unterstrich → Bindestrich, erlaubte Zeichen (Buchstaben inkl. ä ö ü ß, Ziffern, `-`, `/`), höchstens zwei Ebenen (`a/b/c` → `a/b` + `c`), mindestens ein Buchstabe, Länge 2–40, höchstens 5 Tags je Wortwechsel und höchstens 2 neue (Tabellentest je Regel mit den Beispielen aus §8.3)
- [ ] Gesperrte Muster werden verworfen: Schlüssel-ähnliche Zeichenfolgen, E-Mail-Adressen, Telefonnummern, reine Zahlen; Ausnahmeliste im Register (`c++` → `cpp`) (Tests)
- [ ] Register `~/.jarvis/brain/.gk/tags.json` (Schema 1, §8.4): Status `kandidat`, `aktiv`, `ersetzt`, `ruhend`, `fest`; Felder `synonyme`, `thema`, `erst`, `zuletzt`, `anzahl`, `quelle`; Synonyme werden beim Lesen aufgelöst, der Wortlaut nie umgeschrieben (Test)
- [ ] Übergänge als Regel testbar: `kandidat` → `aktiv` nach 3 Vorkommen an 2 verschiedenen Tagen (simulierte Uhr), `aktiv` → `ruhend` nach 90 Tagen ohne Nutzung, `ruhend` → `aktiv` bei Wiederverwendung; Tags mit Status `fest` ändert der Kern nie
- [ ] Der Kern schreibt Zähler und Kandidaten nur als Anhang in `.gk/tag-zugang.jsonl` (atomar anhängen, keine Schreibkonflikte mit dem Arbeiter); das Zusammenführen ins Register ist nicht Teil dieses Tickets, das Lesen ohne Sperre ist möglich (Test mit zwei Schreibern)
- [ ] Tag-Vorrat für den Prompt: die häufigsten 60 aktiven und festen Tags, stabil sortiert, je Abschnitt eingefroren (ändert sich innerhalb eines Abschnitts nicht, Test); Ausgabe als eine Zeile, damit der Zwischenspeicher wirksam bleibt
- [ ] **Neue Bereiche** (oberste Ebene, die nicht im Startvorrat `technik, haushalt, familie, gesundheit, arbeit, freizeit, finanzen, projekt, jarvis` stehen) werden nie automatisch aktiv: Tags mit unbekanntem Bereich bleiben `kandidat` und tauchen nicht als Bereich im Vorrat auf; ein Vorschlag für einen neuen Bereich ist ein Arbeiter-Thema (spätere Tickets, `bereich_vorschlagen`), hier nur das Datenmodell (Feld/Status, der Vorschläge trägt) und der Test, dass der Kern keinen Bereich selbst anlegt (PO 2026-12-19, Variante B)
- [ ] `~/.jarvis/brain/memory/Tags.md` wird als lesbare Übersicht aus dem Register erzeugt (nicht von Hand zu pflegen; Änderungen des Menschen an `fest`-Tags nur über die dort vorgesehene Stelle) – Test: Erzeugung ist deterministisch und idempotent
- [ ] Tests mit simulierter Uhr und temporärem Ordner; Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.

## Notiz 2026-12-19 (PO)
- Neue Themen ohne Obergrenze je Lauf; neue Bereiche nur als Vorschlag (`bereich_vorschlagen`, Bestätigung durch den PO) – siehe DEC-006 Ergänzung.
- 2026-12-19: Akzeptanzkriterien Welle 2 ergänzt (Stand `backlog`, Freigabe durch den PO steht aus).
