# SPIKE-041 – Stufe 2: Bericht

Stand 2026-12-16 · Messlauf des PO 22:01 (Rechner unter Last, Load ≈ 7) · Rohdaten `SPIKE-041-messung.md/.csv`, Kosten `SPIKE-041-kosten.csv`

## Ergebnis
Mit allen Maßnahmen (Nachlauf 300 ms, Erkennung während der Äußerung mit 10-s-Fenster, Stille abgeschnitten, kurzer Einstiegssatz) beginnt die Antwort nach **1,54 s Median / 1,78 s P90**, **20 von 20 Anfragen unter 2 s**. Ausgangslage SPIKE-014: 3,65 / 4,17 s.

| Stufe (haiku-kurz) | Median | Ausgangslage SPIKE-014 |
|---|---|---|
| Erkennung bereit nach Satzende (inkl. Nachlauf) | 0,49 | 1,74 (Nachlauf 0,5 + VAD + 1,21) |
| Haiku bis erster Satz | 0,76 | 0,95 |
| Piper erster Satz (ohne Anfangsstille) | 0,20 | 0,44 + 0,21 |
| gesamt | **1,54** (P90 1,78) | 3,65 (P90 4,17) |

Der kurze Einstiegssatz bringt gegenüber der bisherigen Vorgabe im selben Lauf 0,37 s (haiku-lang 1,91 / 2,21 s, 13 von 20 unter 2 s). Erste Sätze: Median 6 Wörter, inhaltlich brauchbar und natürlich (Liste in `SPIKE-041-messung.md`); einer hatte 12 Wörter (s19). Kosten 0,011 USD für 42 Anfragen.

## Zielkonflikt mit SWR-VOICE-002 (Erkennungsgüte)
SWR-VOICE-002 verlangt ≤ 15 % Wortfehler ohne die Zahlensätze 09/14/18 und ≥ 10 von 14 Fachbegriffen. Nachmessung offline auf allen 20 Aufnahmen (Rechner unter Last, Zeiten nur relativ):

| Fenster | Encoder + Decoder (relativ) | Wortfehler ohne Zahlensätze | Fachbegriffe |
|---|---|---|---|
| 10 s | 1,0× | 16,8 % | 10/14 |
| 20 s | ≈ 1,9× (+ ≈ 0,4 s auf ruhigem Rechner) | 14,4 % | 10/14 |
| 30 s (bisher) | ≈ 3,3× | 13,6 % | 10/14 |

Beam-Suche (3 oder 5) ändert die Wortfehler nur im Rauschen. Der Referenzsatz ist klein (≈ 125 Wörter ohne Zahlensätze, 1 Wort ≈ 0,8 Prozentpunkte); 10 s und 20 s unterscheiden sich um drei Wörter.

**Optionen (Entscheidung des PO):**
- **A:** 10-s-Fenster, SWR-VOICE-002 auf ≤ 17 % anpassen → 1,54 / 1,78 s mit Reserve.
- **B:** 20-s-Fenster, beide Anforderungen unverändert → rechnerisch ≈ 1,95 / 2,2 s, ohne Reserve; ein Bestätigungslauf (≈ 0,01 USD) wäre nötig.
- **C:** Fenster konfigurierbar (`stt.fenster_s`), Start mit 10 s; SWR-VOICE-002 erst nach einem größeren Referenzsatz (z. B. 50 Aufnahmen) endgültig festlegen.

## Inhaltliche Befunde (für die Umsetzung)
- **s14 „Erinnerung für morgen, 7 Uhr, gesetzt.“** – das Modell behauptet eine Aktion, die nie ausgeführt wurde. Die Antwortvorgabe muss das ausschließen (nur Werkzeugergebnisse bestätigen) → Folgeticket.
- **s09 „In Tokio ist es dann 8:30 Uhr.“** – falsch (richtig: 4:30 Uhr am Folgetag); Zeit- und Datumsfragen brauchen Uhrzeit im Kontext bzw. ein Werkzeug.
- **s10 „kein Merch“, s16 „Respiratory Pine“** – Erkennungsfehler schlagen bis in die Antwort durch; der Einstiegssatz macht sie sofort hörbar (gut zum Nachfragen).

## Übernahme in die Umsetzung
TASK-020 (Nachlauf 300 ms, Pausenbeginn melden), TASK-021 (Fenster nach Entscheidung, Teildurchläufe, Schluss ab Pausenbeginn mit Präfix, Audio mit Stille auffüllen, Textlänge begrenzen, 4 Threads), TASK-022 (Anfangsstille abschneiden, ersten Satz sofort synthetisieren), TASK-018 (Einstiegssatz ≤ 6 Wörter in der Antwortvorgabe).
