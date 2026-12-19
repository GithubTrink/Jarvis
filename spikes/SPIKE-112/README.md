# SPIKE-112 – Tags im selben Dialogaufruf

Wegwerf-Code. Läuft in der Projekt-venv und nutzt den Produktcode in `src/jarvis/` (`PromptBauer`, `frage_geprueft`,
`Modell`, Ebene `ebene_1` = Claude Haiku 5.5). `src/` bleibt unverändert. Zweck: Konzept Stufe 1a §8 und Prüfpunkt P-6
belegen – Wiederverwendungsquote, Zusatzlatenz und Zusatzkosten von `meta.tags`.

## Was gemessen wird
24 synthetische Wortwechsel (18 mit Vorratsthema, 6 ohne), jeder zweimal, Reihenfolge wechselnd:

- **A** – unveränderter Dialogaufruf.
- **B** – gleicher Aufruf, aber der feste Promptteil bekommt die Regel für `meta.tags` und `meta.art` samt Tag-Vorrat
  (30 Tags). Das Produktschema kennt `tags` noch nicht; der `TagFilter` im Skript hält `<meta>` zurück, entfernt beide
  Felder und merkt sie sich. Sprechtext und Anzeige laufen ungebremst. So bildet B die spätere Schemaerweiterung nach.

| Kriterium (Ticket) | Messwert | Arbeitsschwelle |
|---|---|---|
| Zusatzlatenz bis zum ersten Satz | paarweise Differenz B − A, Median/P90 aus 24 Paaren; dazu erstes Token, Ende Sprechtext, Ende Antwort | ≤ 0,15 s |
| Zusatzkosten je Anfrage | Mittel B − A in USD und % (aus usage × `preise.yaml`) | ≤ 0,0003 USD |
| Wiederverwendung (P-6) | Anteil Tags aus dem Vorrat an allen gültigen Tags; Treffer des erwarteten Vorratstags bei den 18 Vorratsthemen | ≥ 70 % bzw. ≥ 80 % |
| Zuverlässigkeit | Quote gültiger `meta.tags` nach §8.2 (Liste, 1–5, eindeutig, 2–40 Zeichen); Rückfall ohne Modell bei Fehlern; Antwort bleibt gültig | ≥ 95 % |

Die Schwellen sind Arbeitsannahmen dieses Spikes (das Ticket nennt keine Zahlen). Der Bericht nennt Messwerte und
Urteil; die Entscheidung „im selben Aufruf oder separat“ bleibt beim PO. Normalform nach §8.3 (ohne Register),
Rückfall T4 als einfache lokale Stichwortsuche. Je Variante gibt es einen Aufwärmaufruf, der in die Kosten zählt, aber
nicht in die Messung. Nur synthetische Äußerungen, keine Nutzerdateien, keine Geheimnisse im Prompt.

## Kosten
- **Aufrufe:** 2 Aufwärmen + 48 Messung = 50, mit Neuanforderungen bei Formatfehlern höchstens rund 100.
- **Erwartung ≈ 0,012 USD:** A rund 1 000 Eingabe- und 150 Ausgabetokens (≈ 0,0002 USD), B zusätzlich rund 350
  Eingabe- und 30 Ausgabetokens (≈ 0,00025 USD). Preise Haiku 5.5: 0,10 / 0,50 USD je 1 Mio. Tokens (Cache lesen
  0,01, schreiben 0,125). Zum Vergleich: SPIKE-063 kostete rund 0,0002 USD je Aufruf.
- **Schlimmster Fall ≈ 0,09 USD:** jeder Aufruf schöpft `max_tokens` 1200 voll aus (≈ 0,0009 USD) bei 100 Aufrufen.
- **Harte Grenze `KOSTEN_GRENZE_USD = 0.2`** über alle Läufe in `docs/spikes/SPIKE-112-kosten.csv`. Vor jedem Aufruf
  (auch vor einer Neuanforderung) prüft das Skript mit einer vorsichtigen Schätzung (2 Zeichen je Token, Cache-
  Schreibpreis, volle `max_tokens`) und bricht ohne Aufruf ab, wenn die Grenze überschritten würde.
- **Protokoll:** je Aufruf usage, Kosten und laufende Summe sofort in `docs/spikes/SPIKE-112-kosten.csv`.
- Kein Nachkauf von Guthaben.

## Ablauf
```
spikes/echt-messen SPIKE-112 probe      # Fake-Modell, ohne Netz und Kosten
spikes/echt-messen SPIKE-112 messen     # echt, nur nach Commit (Startskript prüft sauberen Stand)
```
`probe` schreibt `docs/spikes/SPIKE-112-PROBE-tags-im-dialogaufruf.md` und `…-PROBE-kosten.csv` (nicht einchecken;
Werte stammen aus dem Drehbuch und sind kein Nachweis). `messen` schreibt `docs/spikes/SPIKE-112-tags-im-dialogaufruf.md`
und `docs/spikes/SPIKE-112-kosten.csv`. Der Schlüssel kommt nur über das Startskript in die Umgebung und wird über die
Geheimnisquelle des Produkts gelesen, nie ausgegeben.
