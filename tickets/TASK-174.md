---
id: TASK-174
type: TASK
title: "Kriterientexte der Storys an PO-Entscheidungen angleichen (VOICE-002/-006, UI-001, UI-004, MEM-002, MEM-005)"
level: B
parent: EPIC-002
depends_on: []
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: improvement
  trigger: "Abnahmeübersicht 2026-12-20"
  summary: "docs/reviews/ABNAHME-STUFE-1-2026-12-20.md"
history:
  - { ts: 2026-12-20T20:30:00Z, by: R4, event: created, to: ready, note: "aus docs/reviews/ABNAHME-STUFE-1-2026-12-20.md; PO-Delegation 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T21:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Umsetzung begonnen" }
  - { ts: 2026-12-20T21:40:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Texte nur mit dokumentierter Entscheidung geändert, Rest als PO-Frage; ci/local und Freigabe stehen aus" }
  - { ts: 2026-12-22T16:00:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker Nachprüfung bestanden (docs/reviews/REVIEW-2026-12-22-task-174-184.md), ci/local grün (2650 passed); offen bleibt die PO-Bestätigung von DEC-012 bei der Abnahme von STORY-008" }
---

## Beschreibung
- **Ziel:** Kriterientexte der Storys an PO-Entscheidungen angleichen (VOICE-002/-006, UI-001, UI-004, MEM-002, MEM-005)
- **Quelle:** docs/reviews/ABNAHME-STUFE-1-2026-12-20.md
- **Abgrenzung:** nur die genannten Lücken; keine neue Funktion.

## Akzeptanzkriterien
- [x] Die Texte der Kriterien in STORY-005, STORY-008 und STORY-011 spiegeln die dokumentierten PO-Entscheidungen (DEC-xxx, Ticketnotizen) wider; je Änderung steht Quelle und Datum im Ticket
- [x] docs/requirements.md ist konsistent; Änderungen am Wortlaut von Anforderungen nur, wo eine Entscheidung dokumentiert ist, sonst als PO-Frage vermerkt
- [x] `ci/local` grün; Kritiker (und bei Sicherheitsbezug Security-Auditor) geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt; PO-Delegation 2026-12-20: Freigabe zur Umsetzung.
Anlass: Abnahmeübersicht „veraltete Kriterientexte“. Keine neuen Anforderungen erfinden.

## Umsetzung (2026-12-20)
Geändert in `tickets/STORY-005|008|011.md` (Kriterien) und, damit Quelle und Story nicht auseinanderlaufen, in `requirements/software.yaml`, `requirements/system.yaml`, `docs/requirements.md` (ANZ-11):

| Kriterium | Änderung | Quelle (Datum) |
|---|---|---|
| SWR-VOICE-002 | 50 Aufnahmen, WER ≤ 8 %, ≥ 24 von 33 Fachbegriffen (war 20 Aufnahmen, ≤ 15 %, 10 von 14) | SPIKE-043 Notizen „PO-Entscheidung: Parakeet v3, Grenze ≤ 8 % bestätigt“ und „Schwelle ≥ 24 von 33“ (2026-12-17); entsprach schon `software.yaml` |
| SWR-VOICE-006 | „Vorläufiger Zielwert“ gestrichen, Zielwert endgültig | SPIKE-044 Notiz „PO-Entscheidung (G2) … SWR-VOICE-006 endgültig bestätigt“ (2026-12-17); entsprach schon `software.yaml` |
| SWR-UI-001 | kleines Kernfenster oben rechts statt Vollbild; Zusatzinhalte in eigenen Fenstern (Software-Yaml gleich) | TASK-090 (PO-Wunsch Layout Kernfenster, 2026-12-18) |
| SWR-UI-004 | *(überholt durch DEC-012: feste Periode)* in STORY-008 bereits „Der Ring pulsiert …“ (Zeile von anderem Agenten, TASK-176); in `software.yaml` Text „Hintergrund“ → „Ring“, ebenso `system.yaml` SYS-REQ-UI-001 und `docs/requirements.md` ANZ-11 | TASK-034 cancelled: „Ring und Puls sind mit TASK-090 umgesetzt“ (PO, 2026-12-18) |
| SWR-MEM-002 | Pfad `~/.jarvis/brain/memory/` statt `~/.local/share/jarvis/` (nur `MEMORY.md`; Nutzerprofil bleibt außerhalb des Vaults) | DEC-006 Punkt 2 und MEM-16 (PO 2026-12-19); DEC-013 (PO-Delegation, 2026-12-21) |
| SWR-MEM-005 | `kosten.json` statt `zustand.sqlite`; Tageszusammenfassungen als `verlauf/*.md` | TASK-089 (PO 2026-12-18, Rückbau), TASK-031 Notiz 2026-12-18, `docs/discovery/stufe-1a-konzept.md` (DEC-006) |

### Offene Fragen an den PO (nicht geändert, keine Entscheidung belegt)
- ~~SWR-UI-004 / ANZ-11: Der Text „im Takt der Lautstärke“ …~~ **Vorläufig beantwortet (Korrekturrunde 2):** DEC-012 (PO-Delegation 2026-12-21) legt die feste Periode (2 × 450 ms) fest; der PO bestätigt oder kehrt das bei der Abnahme von STORY-008 um (dann wird TASK-178 vorgezogen); alle Texte (`software.yaml`, `system.yaml`, `docs/requirements.md` ANZ-11, STORY-008) nennen sie.
- SWR-MEM-005: „nächtlich“ bleibt im Anforderungstext stehen; der Timer fehlt bis TASK-035.
- ANZ-09 („darf einen ganzen Monitor füllen“) und die Quelle in `system.yaml` bleiben, weil nicht widersprüchlich; bei Bedarf an das Kernfenster anpassen.
- SWR-CORE-021/VOICE-002 (gelöschte Testsätze, TASK-089) und CORE-003 (19/20) sind keine Textfragen und gehören nicht zu diesem Ticket.

### Nachweis
Nur Texte (Markdown, YAML); `ci/local` und Kritiker-/PO-Freigabe stehen aus (Kriterium 3 daher offen).

## Korrekturrunde 1 (Kritiker, 2026-12-20)
Status bleibt `review`. *(Überholt durch DEC-012, siehe Korrekturrunde 2.)* **F-02 (zurückgenommen, PO-Delegation 2026-12-20):** „blau im Takt der Lautstärke“ steht wieder in `requirements/software.yaml` (SWR-UI-004, Titel „Pulsierender Ring“), `requirements/system.yaml` (SYS-REQ-UI-001) und `docs/requirements.md` (ANZ-11); belegt ist nur „Ring statt Hintergrund“ (PO 2026-12-18, TASK-090/TASK-034), das bleibt.
- **Lücke:** Der Test belegt eine feste Periode (2 × 450 ms), das Kriterium fordert den Lautstärketakt. Folgeticket **TASK-178** (Ring-Puls im Takt der Lautstärke umsetzen oder Anforderung per PO ändern).
  - *Stand:* TASK-178 bleibt Backlog (EPIC-181): Die Kopplung an die Lautstärke ist laut DEC-012 eine Zusatzfunktion nach der letzten Ausbaustufe; die Anforderungstexte nennen die feste Periode.

## Korrekturrunde 2 (Kritiker, 2026-12-22)
Status bleibt `review`. Texte nur mit dokumentierter Entscheidung geändert:
- **F-02 (hoch):** `tickets/STORY-011.md` (SWR-MEM-002) nennt jetzt wie `requirements/software.yaml` nur `MEMORY.md` im Vault (`~/.jarvis/brain/memory/`); das Nutzerprofil liegt außerhalb unter `~/.jarvis/memory/users/<user>.md` (DEC-013, PO-Delegation).
- **F-03 (mittel):** Die Ticketnotizen oben (Tabellenzeile SWR-UI-004, offene Frage zum Puls, Korrekturrunde 1) sind als überholt gekennzeichnet; maßgeblich ist DEC-012 (feste Periode, PO-Delegation 2026-12-21, Bestätigung bei der Abnahme von STORY-008).
- **F-04 (niedrig):** `tickets/STORY-008.md` Ziel: „pulsiert der Ring blau“ statt „Hintergrund“ (PO 2026-12-18, TASK-090/TASK-034; DEC-012).
- Nachprüfung durch den Kritiker nach Korrekturrunde 2: F-01..F-03 der Prüfung vom 2026-12-22 (Bericht `docs/reviews/REVIEW-2026-12-22-task-174-184.md`) sind hiermit korrigiert.
- F-05 (SWR-UI-001: „ganzer Monitor“ gegen „kleines Kernfenster“) bleibt PO-Frage bei der Abnahme von STORY-008.
