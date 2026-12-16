# SPIKE-040 – Erkennung während der Äußerung (Messung offline)

N = 20 Äußerungen (Anfragen aus SPIKE-014, haiku-warm+cache) · Nachlauf 300 ms · Pausenbeginn erkannt nach 0.1 s (Annahme) · Haiku/Piper-Zeiten aus SPIKE-014, Stille abgeschnitten

Zeiten in s, Median / P90.

| Variante | Erkennung nach Satzende | Wortfehler % | gesamt Satzende → erste Silbe |
|---|---|---|---|
| referenz (30 s) | 1.73 / 1.90 | 16.0 | 3.58 / 3.86 |
| kurzfenster (10 s) | 0.57 / 0.64 | 18.6 | 2.33 / 2.73 |
| inkrementell | 0.57 / 0.68 | 18.6 | 2.26 / 2.66 |

Teildurchläufe: längster je Äußerung Median 0.61 s, Maximum 0.82 s (Echtzeit gehalten, wenn < 1.0 s); Präfix im Median 2.5 Wörter.

## Bewertung (2026-12-16)

**Rechnerlast:** Während der Messung lief eine VM (Load 7–14). Die Referenz brauchte 1,73 s statt 1,21 s im Messlauf von SPIKE-014. Auf den ruhigen Rechner umgerechnet (Faktor 0,7, nur der Erkennungsanteil): kurzfenster ≈ 2,16 / 2,53 s, **inkrementell ≈ 2,09 / 2,45 s**.

**Was wirkt:**
1. **10-s-Fenster statt 30 s** – der größte Gewinn. faster-whisper 1.2.1 füllt jedes Stück auf 30 s auf (`pad_or_trim`), der Encoder rechnet dann ≈ 1 s; mit 10 s ein Drittel davon. Kürzere Fenster verschlechtern die Erkennung stark (alle 20 Aufnahmen: Länge + 1 s 43 %, 8 s 22 %, 10 s 20 %, 30 s 18 % Wortfehler; vor allem kurze Befehle leiden). Aufgefüllt wird das Audio mit Stille, nicht die Mel-Merkmale (sonst Endlosschleifen wie „W W W …“).
2. **Teildurchläufe während der Äußerung** halten Echtzeit (längster 0,82 s < 1 s) und liefern laufend den bisherigen Text. Für die Latenz bringen sie allein wenig (≈ 0,07 s), weil der Schlussdurchlauf das 10-s-Fenster ohnehin neu rechnet und ein noch laufender Teildurchlauf ihn verzögern kann. Ihr Nutzen: Zwischentext für die Anzeige, frühes Erkennen von „Stopp“, Präfix für den Schlussdurchlauf.
3. **8 statt 4 Threads** sind langsamer (2,5 s statt 1,25 s) – der Laptop hat 4 echte Kerne. Maßnahme M4 aus SPIKE-014 verworfen.

**Stand gegen SWR-VOICE-006 (< 2 s / < 2,5 s):** knapp darüber (≈ 2,1 / 2,45 s). Der Rest liegt bei Haiku bis zum ersten Satz (0,95 s) und Piper (0,44 s); beide hängen an der Länge des ersten Satzes. Maßnahme M3 (Einstiegssatz ≤ 6 Wörter) ist der nächste Hebel und braucht einen echten Messlauf (≈ 0,03 USD).

**Empfehlung für die Umsetzung (Erkennungsticket):** 10-s-Fenster über `model.generate` (CTranslate2), Audio mit Stille auffüllen, Textlänge nach Sprechdauer begrenzen; Teildurchläufe je 1 s mit LocalAgreement; Schlussdurchlauf ab Pausenbeginn mit stabilem Präfix; Teildurchlauf nicht starten, wenn die VAD gerade Stille meldet.
