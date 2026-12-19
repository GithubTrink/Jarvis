---
id: TASK-115
type: TASK
title: "Stufe 1a: Antwortformat: `meta.tags`, `meta.art`; Prompt mit Tag-Vorrat; lokaler Rückfall"
level: A
parent: EPIC-110
depends_on: [TASK-114]
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-05 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-05)" }
---

## Beschreibung
- **Ziel:** Antwortformat: `meta.tags`, `meta.art`; Prompt mit Tag-Vorrat; lokaler Rückfall
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-05), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** ARCH-003 nachziehen
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Schema `modell-antwort.schema.json`: `meta.tags` (Liste, 1–5, eindeutig, Zeichenketten 2–40) und `meta.art` (`frage`, `auftrag`, `gespraech`, `merken`, `rueckfrage`, `sonstiges`) sind **nicht** in `required`; Altantworten ohne beide Felder bleiben gültig (Schematests, §8.2)
- [ ] Reihenfolge im Strom: `<meta>` steht hinter Sprechtext und Anzeige; der erste Satz wird nie auf Tags gewartet (Test mit Fake-Strom, Zeitpunkt „erster Satz an Sprachausgabe“ unverändert); gemessen im Spike: Zusatzlatenz −0,078 s, also nicht merklich (SPIKE-112)
- [ ] Der Prompt enthält den Tag-Vorrat (TASK-114) im festen, zwischengespeicherten Teil und die Regel aus §8.2 („zuerst Stichworte aus der Liste, nur sonst neue bilden …, keine Namen, keine Zugangsdaten“); der Vorrat ändert sich nur an Abschnittsgrenzen (Test: Vorrat bleibt innerhalb des Abschnitts bytegleich)
- [ ] Ergebnis aus `meta.tags` wird im Kern normalisiert und über Synonyme aufgelöst (TASK-114), die Antwortzeile im Wortlaut bekommt `tags`, `art`, `tags_quelle = modell`; neue Tags werden nur als Kandidaten gezählt (Test)
- [ ] **Lokaler Rückfall (T4):** fehlen die Tags oder sind sie ungültig, entstehen sie ohne Modellaufruf aus Thema und Schlüsselwörtern der Antwort (`tags_quelle = lokal`); die Antwort wird nie verworfen und wegen Metadaten nie neu angefordert (Kosten, Latenz). Grund der Vorgabe: im Spike waren 92 % der `meta.tags` gültig (Ziel 95 %), der Rückfall ist also im Dauerbetrieb Normalfall (Test mit 8 % ungültigen Fake-Antworten: alle Wortwechsel haben danach Tags)
- [ ] Kosten und Anteil: Zusatzkosten je Anfrage im Kostenprotokoll sichtbar (Spike: 0,000059 USD, 24 %); der Tag-Vorratsanteil (Tags aus dem Vorrat / alle Tags) wird im Protokoll als Zahl geführt (Spike: 69 % bei Ziel 70 %) – kein Abbruchkriterium, nur Messgröße
- [ ] Antwortformat ARCH-003 und `docs/ipc-api.md` sind nachgezogen (Felder, Rückfall, Anzeige blendet Tags aus); die Anzeige und IPC übertragen keine Tags
- [ ] Tests mit Fake-Modell (kein echter Modellaufruf); Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 2 ergänzt (Stand `backlog`, Freigabe durch den PO steht aus).
