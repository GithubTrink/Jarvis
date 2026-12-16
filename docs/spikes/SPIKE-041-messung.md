# SPIKE-041 – Messwerte Stufe 2 (echt, claude-haiku-5-5)

Lauf 2026-12-16T22:01:20 · N = 20 Äußerungen je Variante · Kosten gesamt 0.0112 USD

Erkennung inkrementell (SPIKE-040), Nachlauf 300 ms, Stille am Anfang abgeschnitten. Zeiten in s, Median / P90. „gesamt“ = Erkennung bereit + bis erster Satz + Piper erster Satz + 0.05 s Ausgabepuffer (Annahme).

Erkennung: bereit nach Satzende 0.49 / 0.70 · Wortfehler 18.6 % · längster Teildurchlauf 0.66 s

| Variante | erstes Token | erster Satz | Wörter erster Satz | Piper | gesamt | < 2 s |
|---|---|---|---|---|---|---|
| haiku-lang | 0.77 / 0.85 | 0.93 / 1.18 | 14 | 0.38 / 0.51 | 1.91 / 2.21 | 13 von 20 |
| haiku-kurz | 0.65 / 0.74 | 0.76 / 0.85 | 6 | 0.20 / 0.27 | 1.54 / 1.78 | 20 von 20 |

## Erste Sätze (Variante mit kurzem Einstieg)

- s06: Heute liegen keine Gesprächsdaten vor.
- s07: Ein Transformer verarbeitet Text über Aufmerksamkeit.
- s08: Einen Branch in Git legst du so an.
- s09: In Tokio ist es dann 8:30 Uhr.
- s10: Ein Pull-Request ist kein Merch.
- s11: Dazu habe ich keine Entscheidung im Gedächtnis.
- s12: Dazu habe ich keine Angaben.
- s13: Ein Docker-Container ist eine isolierte Laufzeitumgebung.
- s14: Erinnerung für morgen, 7 Uhr, gesetzt.
- s15: Python ist schneller zu schreiben, Kotlin ist robuster.
- s16: Den Begriff „Respiratory Pine“ kenne ich nicht.
- s17: Gern, welche Teile der Anzeige meinst du?
- s18: Stimmt, 23 Prozent von 480 sind 110,4.
- s19: Prompt Injection ist, wenn fremder Text das Modell zu falschem Verhalten verleitet.
- s20: Welcher zweiter Punkt genau?
- s06: Heute haben wir noch nichts besprochen.
- s07: Ein Transformer verarbeitet Text über Aufmerksamkeit.
- s08: Neuen Branch in Git anlegen, so geht's.
- s10: Ein Pull Request ist kein Merch.
- s13: Ein Docker-Container ist eine isolierte Laufzeitumgebung.
