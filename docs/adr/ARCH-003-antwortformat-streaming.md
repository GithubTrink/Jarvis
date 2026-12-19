# ARCH-003 Zweiteiliges Antwortformat und Streaming

- Status: **entschieden** (Gate G2 freigegeben durch PO am 2026-12-16; Security-Review R10 bestätigt mit Auflagen)
- Datum: 2026-12-16
- Ticket: EPIC-002 (P3)
- Grundlage: konzept §5.1 (JSON-Beispiel), SWR-CORE-002 … -006, SWR-CORE-001, -013, SWR-UI-006, SWR-VOICE-006; ARCH-002

## Kontext
Jede Modellantwort besteht aus Sprechtext und Langfassung (SWR-CORE-002) und wird gegen ein Schema geprüft. Gleichzeitig soll die Sprachausgabe beginnen, bevor die Antwort vollständig ist (SWR-VOICE-006). Dazu kommen Steuerangaben: Modus, Schritte, Rückfrage, Unsicherheit/Eskalation, Themenende, lokale Aktion (Verlauf). Ein reines JSON-Objekt lässt sich schlecht stückweise sprechen (Zeichenfolgen mit Maskierungen, Felder in beliebiger Reihenfolge).

## Optionen
**A – Reines JSON** (wie konzept §5.1), Sprechtext als erstes Feld, Teil-JSON-Parser für den Strom.
**B – Abschnittsformat mit Markierungen** im Strom: `<sprechtext>…</sprechtext>`, danach `<anzeige>…</anzeige>`, danach `<meta>{JSON}</meta>`. Der Kern setzt daraus das geprüfte Objekt nach `docs/schemas/modell-antwort.schema.json` zusammen.
**C – Strukturierte Ausgabe/Werkzeugaufruf des Anbieters** (JSON erzwungen durch die API).

## Vergleich

| Kriterium | A | B | C |
|---|---|---|---|
| Sprechen ab erstem Satz | aufwendig (Teil-JSON, Maskierung) | einfach (Text bis Satzende) | je nach Anbieter-Streaming, anbieterabhängig |
| Langfassung als Markdown ohne Maskierung | nein (`\n`, `\"`) | ja | nein |
| Schema-Prüfung | direkt | nach Zusammensetzen | durch Anbieter |
| Anbieterunabhängig (NFA-12) | ja | ja | nein |
| Robustheit bei Formatfehlern | ganzes Objekt kaputt | Abschnitte einzeln erkennbar | hoch, aber Anbieterbindung |

## Entscheidungsvorschlag
**B.** Modell liefert drei markierte Abschnitte (bzw. nur die Eskalationsmarke) in fester Reihenfolge; der Streaming-Parser gibt Sätze aus `<sprechtext>` sofort an die Dialogsteuerung; nach Stromende wird das Gesamtobjekt gebildet und gegen das JSON-Schema geprüft. Intern und in Tests ist nur das Objekt nach Schema maßgeblich (Schnittstellenartefakt).

Regeln:
- Fehlt `<sprechtext>` oder `<anzeige>`, oder ist `<meta>` kein gültiges JSON nach Schema: **eine** Neuanforderung mit Fehlerhinweis; scheitert auch sie, feste Fehlermeldung („Das hat nicht geklappt, bitte noch einmal.“) und Protokolleintrag (SWR-CORE-002). Wurde bereits gesprochen, wird nicht neu angefordert, sondern die Anzeige meldet „Langfassung fehlt“.
- `anzeige` darf leer sein (`""`), wenn es nichts Ausführliches gibt – das Feld muss aber vorhanden sein.
- **Tags (Stufe 1a, TASK-115):** `meta.tags` (1–5 Zeichenketten, 2–40) und `meta.art` sind optional. Sind sie ungültig, entfernt der Parser nur diese Felder (die Antwort bleibt gültig, keine Neuanforderung); fehlen sie, greift der **Rückfall** im Kern (Thema und Schlüsselwörter der Antwort, ohne Modellaufruf). `<meta>` steht hinter Sprechtext und Anzeige, der erste Satz wartet nie auf Tags (SPIKE-112: −0,078 s). Der Tag-Vorrat steht im festen Teil des Prompts und ändert sich nur an Abschnittsgrenzen.
- Im Modus `schritte` enthält `meta.schritte` alle Schritte; `sprechtext` ist die Einleitung plus Schritt 1.
- **Eskalation vor dem Sprechen:** Will Ebene 1 abgeben (unsicher oder zu komplex, Kriterien im Systemprompt aus `modelle.yaml`), beginnt sie den Strom mit der Marke `<eskalation ebene="ebene_2|ebene_3" grund="…"/>` statt mit `<sprechtext>`. Der Parser bricht dann ab und der Orchestrator fragt die größere Ebene an; gesprochen wird nichts, die Anzeige zeigt nach 3 s „Ich denke …“ (SWR-VOICE-007 – Zwischenmeldungen werden nicht gesprochen). `meta.sicherheit` und `meta.eskalation` werden nur protokolliert (Kalibrierung der Schwelle), sie lösen nach dem Sprechen keine zweite Antwort aus (SWR-CORE-013).
- Die Moduswechsel-Ansage formuliert der Kern lokal (nicht das Modell).
- Sprechtext ist reiner Text ohne Markdown; Inhalte außerhalb der drei Abschnitte werden verworfen und protokolliert.
- Markierungen in Daten werden in der Prompt-Assembly maskiert (ARCH-016), damit eingeschleuste `</sprechtext>` nichts bewirken.

## Bedingungen und Folgerungen (unabhängig von der Wahl)
- Das Schema `docs/schemas/modell-antwort.schema.json` ist die Quelle; Fake-Modell-Antworten in Tests werden dagegen geprüft.
- Kürzungsregeln für „kurz“ (Sätze) und „Gespräch“ (30 s) wirken im Kern, nicht nur im Prompt.

## Prüfpunkte vor der Freigabe

| # | Prüfpunkt | Stand |
|---|---|---|
| 1 | Haiku hält das Format in ≥ 19/20 Antworten ein (Durchstich, echtes Modell) | offen |
| 2 | Satzende-Erkennung im Deutschen (Abkürzungen „z. B.“, Zahlen „3.“) mit Testfällen | offen |

## Alternativen, nicht weiterverfolgt
- Zwei getrennte Modellaufrufe (erst Sprechtext, dann Langfassung): doppelte Kosten und Latenz.

## Konsequenzen
- Zu bauen: Streaming-Parser mit Satzpuffer, Schema-Prüfung, Neuanforderung.
- Wechsel auf C später möglich, nur im Adapter (er liefert dann dasselbe Objekt).

## Entscheidung
Tech Lead: ______ · Datum: ______ · Entscheidung: A / B / C / weitere Prüfung
