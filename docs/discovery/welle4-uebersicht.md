# Welle 4 – Übersicht (Stand 2026-12-19, Entwurf, Freigabe durch den PO steht aus)

Grundlage: Konzept Stufe 1a (`stufe-1a-konzept.md`), Berichte zu Welle 3 (`docs/reviews/…welle3.md`, `…gedaechtnis-121-124.md`, `…modellzugang-120-128-129.md`). Alle Tickets stehen auf `backlog`; die Akzeptanzkriterien sind ergänzt, nichts ist freigegeben.

## Umfang

| Ticket | Inhalt | Hängt ab von |
|---|---|---|
| TASK-145 | Härtung Planer (Operationen je Auftragsart, Filter, Datenblock) – **Voraussetzung**, läuft bereits | – |
| TASK-140 | Härtung Tags (Register typgeprüft, Telefonnummern, Registernamen als Daten) | – |
| TASK-141 | Härtung Schreiber/Sicherung (Rechte, Sperrfrist, Symlinks, Verweise, `Tags.md` über den Schreiber) | – |
| TASK-146 | Härtung Modellzugang (Größengrenzen, Preisfelder, Proxy, **Instanzschutz**) | – |
| TASK-130 | Rücknahme (Befehl, Kommandozeile), Prüflauf, Notbremse | 116, 121 |
| TASK-131 | Mensch ↔ KI (Neuplanung, entfernte Fakten/Themen, Umbenennen), Punkt-Pfad-Sperre, Obsidian-Prüfer | 121, 122 |
| TASK-125 | fünf strukturelle Operationen, Betriebsart `probe`/`auto` | 121, 124, 130, 145 |
| TASK-126 | Tag-Pflege (`tag_synonym`, `tag_bereich`, `Tags.md`, Auftrag `tagpflege`) | 124, 140, 141, 145 |
| TASK-132 | Suche über Themen/Tags, „Vergiss …“ über Themendateien | 121, 122, 124 |
| TASK-133 | Unit `jarvis-gedaechtnis`, Betriebsart `kern`/`extern`, Priorität, Startprüfung | 119, 120, 141, 146 |
| TASK-136 | Aufbewahrung als Auftrag, zentrale Fristenliste | 130, 132, 143 |
| TASK-142 / 143 | Härtung Auftragsordner / Aufbewahrung „Verlauf gelöscht“ | 143 braucht eine PO-Entscheidung |

Nicht in Welle 4: TASK-134, 135, 137, 138, 144 (Härtung Ausgabe, Gedächtnis-Testsatz, Dokumente nachziehen mit Sichtprüfung Obsidian, SVG-Vorbehalt).

## Reihenfolge und Stränge

1. **Phase A (parallel, drei Stränge):** TASK-141 (Schreiber, Sicherung) · TASK-140 (Tags) · TASK-146 (Modellzugang). Sie schaffen die Voraussetzungen für 126 und 133 und berühren sich kaum.
2. **Phase B (parallel):**
   - Strang 1 (Schreiber-Kern, **nacheinander**): TASK-130 → TASK-131 → TASK-125.
   - Strang 2: TASK-132 → TASK-126.
   - Strang 3: TASK-133 (nach 146 und 141).
3. **Phase C:** TASK-136 (nach 130, 132 und der Entscheidung zu TASK-143), TASK-142 (Auftragsordner).
4. Danach Kritiker (je Strang), Security-Audit (gesamt, besonders 130, 131, 133), Korrekturrunden, `ci/local --voll`, Commit.

## Konflikte (gemeinsame Dateien)

- `core/gedaechtnis_schreiber.py`: 130, 131, 125, 141, 126 – deshalb Strang 1 nacheinander und 141 zuerst.
- `gk/planer.py`, `gk/arbeiter.py`: 145, 125, 126, 130 (Notbremse) – additive Änderungen, Erlaubnisliste je Auftragsart aus 145.
- `config/schema.py`, `laden.py`, `gedaechtnis_ki.yaml`: 133 (`start`), 136 (`aufbewahrung`), 125 (`betriebsart` besteht) – nur additiv.
- `sicherung.py`: 141 und 136 (Ausnahmen bestehen bereits seit TASK-117; 136 ergänzt nur Tests).
- Überschneidungen sind per Verweis geregelt: Rechte 0700/0600 → 141 (133 nur `gk/`), Instanzschutz → 146, Pläne-Aufbewahrung → 147, Wiedererkennung nach Umbenennen → 131.

## Noch fehlende Entscheidungen des PO

**Entschieden am 2026-12-19 (DEC-008):** Nr. 1 (30 Tage), 2 (Markdown als Ersatz), 3 (bestätigt), 4 (Konzept, neu planen), 5 (Vorgabe `kern`). 6 (Rücknahmen des PO zählen für die Notbremse) und 7 (Journal unbegrenzt, Hinweis ab 50 MB) gelten mit der Freigabe vom 2026-12-19 als bestätigt.

1. **TASK-143:** Aufbewahrung „Verlauf gelöscht“ – Empfehlung 30 Tage Papierkorb; bestimmt die Voreinstellung in 136.
2. **TASK-144 / Konzept FF-14:** Bei PDF-Fehler zusätzlich Markdown als Ersatz speichern oder nur melden?
3. **Sicherungsausnahmen bestätigen:** `.gk/versionen/`, `.gk/papierkorb/`, `.gk/sperre`, `.obsidian/workspace*.json` (bereits umgesetzt, TASK-117 Kriterium 6).
4. **Handänderung (TASK-131, Kriterium 1):** Konzept §10.4 verlangt „Grundlage übernehmen und im nächsten Lauf neu planen“; heute legt der Schreiber stattdessen einen Vorschlag in `_eingang/` ab. Änderung bestätigen? (Empfehlung: Konzept, weil sonst Vorschläge auflaufen.) Die zugehörigen Tests würden nur angepasst, wenn du das bestätigst.
5. **Startweg des Arbeiters (TASK-133):** Vorgabe `kern` (Kindprozess, wie heute) und optional `extern` (eigene Unit). Das Installieren der Unit bleibt bei dir.
6. **Notbremse (TASK-130):** Zählt eine Rücknahme durch dich (Sprachbefehl) mit? Entwurf: ja.
7. **Journal (TASK-136):** unbegrenzt behalten, ab 50 MB nur Hinweis – einverstanden?

## Gerätetests / Handarbeit des PO

TASK-120 (Probelauf mit echtem OpenRouter-Schlüssel, bereits offen), TASK-133 (Unit von Hand installieren), TASK-137 (Sichtprüfung in Obsidian, später).
