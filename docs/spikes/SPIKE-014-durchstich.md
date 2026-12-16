# SPIKE-014 – Durchstich Sprache → Haiku → Sprache: Bericht

Stand 2026-12-16 · Messlauf des PO 21:28 · Rohdaten: `SPIKE-014-messung.md/.csv`, Kosten: `SPIKE-014-kosten.csv`, Echo: `SPIKE-014-echo.md`

## Ergebnis in einem Satz
Die Kette erreicht heute **3,65 s Median / 4,17 s P90** (Variante warm+cache, Nachlauf 500 ms) – das vorläufige Ziel von SWR-VOICE-006 (< 2 s / < 2,5 s) wird klar verfehlt; mit vier einfachen Maßnahmen sind rechnerisch **≈ 2,3–2,6 s** erreichbar, < 2 s erst mit Erkennung schon während der Äußerung.

## Messung (N = 20 je Variante, claude-haiku-5-5, Kosten 0,033 USD für 63 Anfragen)

| Stufe (warm+cache) | Median | P90 | Anteil am Median |
|---|---|---|---|
| Nachlauf der Sprachaktivitätserkennung (Einstellung) | 0,50 | 0,50 | 14 % |
| VAD-Block | 0,03 | 0,03 | 1 % |
| Erkennung (whisper base int8, 4 Threads, beam 1) | **1,21** | 1,99 | **33 %** |
| Haiku bis erster vollständiger Satz | **0,95** | 1,06 | **26 %** (davon erstes Token 0,75) |
| Piper erster Satz | 0,44 | 0,76 | 12 % |
| Stille am Anfang der Piper-Ausgabe | 0,21 | 0,24 | 6 % |
| Ausgabepuffer (Annahme) | 0,05 | 0,05 | 1 % |
| **gesamt** | **3,65** | **4,17** | |

- **Nachlauf:** 300 ms zerteilt keine der 20 Äußerungen (auch 500/700 ms nicht) → 300 ms reicht, spart 0,2 s.
- **Echo (ARCH-001 Prüfpunkt 1a):** 10 von 10 Läufen ohne Fehlauslösung bei allen drei Nachlaufwerten.
- **Cache:** Der Systemteil (≈ 9 640 Tokens) wird gelesen statt neu berechnet; das senkt Kosten (≈ 0,0005 USD je Anfrage), die Zeit bis zum ersten Token kaum (0,73 → 0,75 s, Rauschen). Hinweis: Auch die Variante „kalt+cache“ las aus dem Cache (vom vorherigen Lauf noch warm) – sie misst nur eine neue Verbindung, keinen kalten Cache. Für die Latenz unerheblich, für die Kostenschätzung (CORE-015) einmaliger Schreibzuschlag je 5 min Pause.
- **Piper** hängt an der Länge des ersten Satzes (0,07–0,88 s); die Antworten hatten im Median 254 Ausgabe-Tokens, der erste Satz war oft lang.

## Engpass
1. **Erkennung (1,2 s)** – größter Posten, läuft erst nach Satzende los.
2. **Haiku bis erster Satz (0,95 s)** – erstes Token ≈ 0,75 s ist Netz + Modell, kaum beeinflussbar; der Rest hängt an der Länge des ersten Satzes.
3. **Piper + Stille (0,65 s)** – Stille ist reiner Verschnitt, Synthesezeit hängt an der Satzlänge.

## Maßnahmen (Schätzung, nicht gemessen)

| # | Maßnahme | Ersparnis (Median) | Aufwand |
|---|---|---|---|
| M1 | Nachlauf 300 ms (`voice.nachlauf_ms`) | 0,20 s (gemessen) | Konfiguration |
| M2 | Stille am Anfang der Piper-Ausgabe abschneiden | 0,21 s (gemessen) | klein |
| M3 | Kurzer Einstiegssatz: Sprechtext beginnt mit einem Satz ≤ 6 Wörter; Piper synthetisiert ihn sofort | 0,1 s Modell + ≈ 0,3 s Piper | Prompt |
| M4 | Whisper mit 8 statt 4 Threads (Laptop hat 8) | ≈ 0,2–0,4 s (zu messen) | Konfiguration |
| M5 | Erkennung schon während der Äußerung (ARCH-001 Prüfpunkt 3) | ≈ 0,8 s | groß |

Rechnung: heute 3,25 s ohne Stille bei 300 ms → mit M1–M4 ≈ **2,3–2,6 s Median**, P90 ≈ 2,8–3,2 s; mit M5 zusätzlich ≈ **1,6–1,9 s**.

## Empfehlung für SWR-VOICE-006 (Entscheidung des PO)

| Option | Zielwert | Folge |
|---|---|---|
| **A (empfohlen)** | Stufe 1: Median < 2,5 s, P90 < 3,0 s; < 2 s bleibt Ziel für Stufe 2 | M1–M4 in die Umsetzungstickets (VOICE/TTS), M5 als eigenes Ticket für Stufe 2 |
| B | < 2 s / < 2,5 s bleibt | M5 wird Pflicht in Stufe 1 (größerer Umbau der Erkennung, mehr Risiko) |
| C | < 3,5 s / < 4,0 s | keine Maßnahmen nötig, spürbar träge |

Begründung für A: erreichbar mit kleinen, gut prüfbaren Änderungen; das Ziel von unter 2 s geht nicht verloren, sondern wandert mit M5 in Stufe 2.

## Kosten
63 Anfragen, 0,0331 USD (Grenze 1 USD). Ein Dialogschritt kostet mit Cache ≈ 0,0005 USD.
