---
id: SPIKE-111
type: SPIKE
title: "Stufe 1a: Spike: freie Modelle – Katalog, Verfügbarkeit, Grenzwerte, Planqualität mit synthetischen Daten; Datenschutzschalter belegen"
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
  summary: "Stufe 1a, Zerlegung 1a-01 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-01)" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO gibt Welle 1 von Stufe 1a frei; Akzeptanzkriterien aus Konzept und ARCH-011 (Entwurf)" }
---

## Beschreibung
- **Ziel:** Spike: freie Modelle – Katalog, Verfügbarkeit, Grenzwerte, Planqualität mit synthetischen Daten; Datenschutzschalter belegen
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-01), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** Bericht `docs/spikes/`, Prüfpunkte ARCH-011
- **Voraussetzung:** G2 für ARCH-011 (Entwurf); Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Bericht `docs/spikes/SPIKE-111-freie-modelle.md` mit Messwerten (Datum, Zahl der Anfragen, Kostenprotokoll: 0 USD, nur freie Modelle)
- [ ] Katalog: Liste von `GET https://openrouter.ai/api/v1/models` abgerufen; Zahl der freien Modelle (`:free` oder Preis 0) und die belegten Felder (Kontextlänge, Preise, unterstützte Parameter) genannt (P-4)
- [ ] Verfügbarkeit: je ausgewähltem Modell eine Probe „Antworte mit genau: OK“ mit Streaming; Ergebnis je Modell (bereit, abkühlen, ungeeignet) und Fehlerdeutung 400/401/402/404/429/5xx belegt
- [ ] Grenzwerte je Minute und je Tag mit und ohne Guthaben gemessen oder aus der Anbieterdokumentation belegt (P-1)
- [ ] Planqualität: je Modell mindestens 20 **synthetische** Fälle; Quote gültiger Operationspläne im Schema; Empfehlung für die Rangliste in `gedaechtnis_ki.yaml` (Entscheidung bleibt beim PO)
- [ ] Datenschutzschalter (Training/Veröffentlichung freier Endpunkte): Wirkung belegt und die Zahl verbleibender freier Modelle bei „ohne Training“ genannt (P-2); Schalter im Konto bleibt, wie vom PO entschieden, offen
- [ ] Nur synthetische Daten, keine Gedächtnis- oder Verlaufsinhalte; Schlüssel (`~/.config/jarvis/openrouter.env`) nie gelesen, ausgegeben oder protokolliert; Messlauf nur über das Startskript

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19 PO: OpenRouter-Konto und Schlüssel vorhanden (`~/.config/jarvis/openrouter.env`). Der Datenschutz-Schalter im Konto bleibt offen; im Spike messen, wie viele freie Modelle bei „ohne Training“ blieben.
- 2026-12-19 PO: Welle 1 freigegeben (ready).
