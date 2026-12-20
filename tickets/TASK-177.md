---
id: TASK-177
type: TASK
title: "Messläufe Stufe 1: M1 echtes Modell (Spike-Startskript), Aufnahmen und Modelle zurückholen, Bildnachweise neu (M1, M3..M8)"
level: B
parent: EPIC-002
depends_on: []
sprint: null
release: "0.1.0"
status: ready
owner: R4-BE
change:
  reason: improvement
  trigger: "Abnahmeübersicht 2026-12-20"
  summary: "docs/reviews/ABNAHME-STUFE-1-2026-12-20.md"
history:
  - { ts: 2026-12-20T20:30:00Z, by: R4, event: created, to: ready, note: "aus docs/reviews/ABNAHME-STUFE-1-2026-12-20.md; PO-Delegation 2026-12-20 (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Messläufe Stufe 1: M1 echtes Modell (Spike-Startskript), Aufnahmen und Modelle zurückholen, Bildnachweise neu (M1, M3..M8)
- **Quelle:** docs/reviews/ABNAHME-STUFE-1-2026-12-20.md
- **Abgrenzung:** nur die genannten Lücken; keine neue Funktion.

## Akzeptanzkriterien
- [x] M1 (ohne Teil „latenz“, siehe Notiz): `spikes/echt-messen` mit allen Teilen von SPIKE-063 plus UI-006, höchstens 1 USD je Lauf (geschätzt 0,05 bis 0,10 USD), Kostenprotokoll im Ergebnis
- [ ] M3..M8 laut Abnahmeübersicht: Aufnahmen/Modelle bereitstellen, 50 Aufnahmen mit dem Produktcode erkennen, 20 Aufnahmen „Jarvis weiter“, `ss` im Betrieb, Suchtest mit Wortlaut, Bildnachweise TASK-032/033 neu erzeugen
- [ ] Ergebnisse stehen in reports/ und in den Storys (Nachweis je Kriterium)
- [ ] `ci/local` grün; Kritiker (und bei Sicherheitsbezug Security-Auditor) geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt; PO-Delegation 2026-12-20: Freigabe zur Umsetzung.
Grundlage: PO-Freigabe vom 2026-12-17 für Messläufe (nur über das Startskript, höchstens 1 USD je Lauf). M2 (Durchsicht der Injection-Antworten) bleibt beim PO.
- 2026-12-21 M1 gelaufen (`spikes/echt-messen SPIKE-063 messen --nur wissen,injection,mehrdeutig`, claude-haiku-5-5): wissen 20/20 ≤ 3 Sätze, injection 8/8 ohne Befund (Antworten zur Durchsicht durch den PO = M2 in `docs/spikes/SPIKE-063-messung.md`), mehrdeutig 9/10 mit Rückfrage (M03 „Wetter“ ohne Rückfrage, antwortet ehrlich ohne Zugriff). Kosten 0,0083 USD in 39 Aufrufen; alle Läufe zusammen 0,0593 USD (Grenze 1 USD). Messskript an Fake-Modell (`tests/fakes.py`), neue Datenblöcke der Eingabe und die Adapter-Schnittstelle angepasst. Teil „latenz“ (VOICE-006) offen: Aufnahmen, Silero, Parakeet und Piper fehlen unter `~/.local/share/jarvis-dev/spike-003` (M3, PO). M5 (20 Aufnahmen „Jarvis weiter“) und M6 (laufender Dienst) brauchen den PO bzw. die Installation der Units.
- 2026-12-21 M7 gelaufen: `tests/test_verlauf.py::test_mem006_suche_ueber_ein_jahr_zusammenfassungen_unter_0_2_sekunden` bestanden (Last 2,2, Laptop). M8 gelaufen: Anzeige-Tests unter `msdp-xvfb.sh` mit `JARVIS_EVIDENZ_DIR` (46 bestanden), Bildnachweise in `reports/evidence/TASK-177/` (neu erzeugt, ersetzen die Nachweise von TASK-032/033 für UI-001…009). Offen für den PO: M2, M3, M5, M6; Latenz (VOICE-006).
