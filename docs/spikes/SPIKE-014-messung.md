# SPIKE-014 – Messwerte (echt, claude-haiku-5-5)

Lauf 2026-12-16T21:28:29 · N = 20 Äußerungen je Variante · Kosten gesamt 0.0331 USD

Alle Zeiten in s, Median / P90. „gesamt“ = Nachlauf + 32 ms VAD-Block + Erkennung + bis erster Satz + Piper erster Satz + Stille am Anfang + 0.05 s Ausgabepuffer (Annahme).

| Variante | Erkennung | erstes Token | erster Satz | Piper | Stille | gesamt 300 ms | gesamt 500 ms | gesamt 700 ms |
|---|---|---|---|---|---|---|---|---|
| haiku-warm | 1.21 / 1.99 | 0.73 / 0.84 | 0.99 / 1.14 | 0.68 / 0.98 | 0.22 / 0.24 | 3.74 / 4.19 | 3.94 / 4.39 | 4.14 / 4.59 |
| haiku-warm+cache | 1.21 / 1.99 | 0.75 / 0.84 | 0.95 / 1.06 | 0.44 / 0.76 | 0.21 / 0.24 | 3.45 / 3.97 | 3.65 / 4.17 | 3.85 / 4.37 |
| haiku-kalt+cache | 1.21 / 1.99 | 0.81 / 0.89 | 1.08 / 1.13 | 0.34 / 0.47 | 0.21 / 0.24 | 3.35 / 3.92 | 3.55 / 4.12 | 3.75 / 4.32 |

## Nachlauf der Sprachaktivitätserkennung

Äußerungen, die bei diesem Nachlauf in mehrere Abschnitte zerfallen (Jarvis würde mitten im Satz loslegen):

| Nachlauf | zerteilte Äußerungen |
|---|---|
| 300 ms | 0 von 20  |
| 500 ms | 0 von 20  |
| 700 ms | 0 von 20  |

## Cache

| Variante | Eingabe-Tokens (Median) | aus Cache gelesen (Median) | in Cache geschrieben (Summe) |
|---|---|---|---|
| haiku-warm | 9672 | 0 | 0 |
| haiku-warm+cache | 36 | 9637 | 0 |
| haiku-kalt+cache | 36 | 9637 | 0 |
