---
id: SPIKE-112
type: SPIKE
title: "Stufe 1a: Spike: Tags im selben Aufruf – Wiederverwendungsquote, Zusatzlatenz, Kosten"
level: A
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: in-arbeit
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-02 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-02)" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO gibt Welle 1 von Stufe 1a frei; Akzeptanzkriterien aus Konzept und ARCH-011 (Entwurf)" }
---

## Beschreibung
- **Ziel:** Spike: Tags im selben Aufruf – Wiederverwendungsquote, Zusatzlatenz, Kosten
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-02), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** wie SPIKE-063
- **Voraussetzung:** G2 für ARCH-011 (Entwurf); Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Bericht `docs/spikes/SPIKE-112-tags-im-dialogaufruf.md` mit Kostenprotokoll (Limit 1 USD je Lauf, PO-Freigabe Spike-Messläufe vom 2026-12-17)
- [ ] Zusatzlatenz bis zum ersten Satz: mit und ohne `meta.tags` gemessen (Haiku, N ≥ 20); der erste gesprochene Satz verzögert sich nicht merklich (Tags stehen hinter Sprechtext und Anzeige)
- [ ] Zusatzkosten je Anfrage in USD und Prozent genannt
- [ ] Wiederverwendungsquote: Anteil der Tags, die aus dem mitgegebenen Tag-Vorrat stammen, über N ≥ 20 synthetische Gespräche (P-6)
- [ ] Zuverlässigkeit: Quote gültiger `meta.tags` im Schema; bei Fehlern greift der lokale Rückfall ohne Modell
- [ ] Empfehlung: Tags im selben Aufruf oder separat; Entscheidung bleibt beim PO
- [ ] Nur synthetische Daten; keine Geheimnisse in Prompts

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19 PO: Welle 1 freigegeben (ready).
