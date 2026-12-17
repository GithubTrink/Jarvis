# SPIKE-045 – Stufe 2 je Spracherkenner: Auswertung

Lauf des PO 2026-12-17 07:56 · Claude Haiku 5.5, kurzer Einstiegssatz · N = 20 Anfragen je Erkenner (s06–s20, aufgefüllt) ·
Kosten 0,0143 USD (61 Aufrufe) · Messwerte: `SPIKE-045-messung.md/.csv`

## Ergebnis

| Erkenner | Wortfehler¹ | Erkennung bereit | erster Satz | Piper | **gesamt Median / P90** | max | < 2 s |
|---|---|---|---|---|---|---|---|
| whisper-base (heute) | 18,6 % | 0,36 / 0,41 | 0,67 / 0,90 | 0,17 / 0,22 | **1,25 / 1,56** | 1,57 | 20/20 |
| Parakeet v3 mehrsprachig | 2,6 % | 0,47 / 0,56 | 0,70 / 0,79 | 0,17 / 0,27 | **1,45 / 1,58** | 1,65 | 20/20 |
| Parakeet deutsch (primeLine) | 2,6 % | 0,50 / 0,58 | 0,69 / 0,74 | 0,15 / 0,25 | **1,41 / 1,57** | 1,81 | 20/20 |

¹ auf den Anfragen 06–20 einschließlich der Zahlensätze 09 und 14, Wiederholungen mitgezählt (194 Wörter)

- **Antwortzeit:** Parakeet kostet im Median 0,16–0,20 s mehr als whisper-base. Der P90 ist gleich (1,57 statt 1,56 s), denn die Streuung von Haiku überdeckt den Unterschied. Alle 60 Antworten lagen unter 2 s, auch die längste (1,81 s). SWR-VOICE-006 (Median < 2 s, P90 < 2,5 s) ist mit Parakeet deutlich erfüllt.
- **Schätzung aus SPIKE-044 bestätigt:** Erwartet waren +0,15–0,2 s. Die Schätzung des Gesamtwerts (≈ 1,7 s) war zu vorsichtig, weil dieser Lauf schneller war als SPIKE-041 (whisper-base hier 1,25 statt 1,54 s; Rechner weniger belastet).
- **Erkennungsgüte im echten Ablauf:** 2,6 % statt 18,6 % Wortfehler.

## Wirkung auf die Antworten
Falsch erkannte Fachbegriffe führten mit whisper-base zu falschen oder ausweichenden Antworten:

| Satz | whisper-base erkannt → Antwort | Parakeet erkannt → Antwort |
|---|---|---|
| s16 | „Respiratory Pine, hat im Update …“ → „Das ist mir nicht bekannt.“ | „Raspberry Pi nach dem Update …“ → „Dafür brauche ich ein paar Details.“ |
| s10 | „Pool-Request und Merch“ → „Pool-Request und Merch sind verschiedene Dinge.“ | „Pull-Request und Merge“ → „Ein Pull Request ist ein Vorschlag, ein Merge führt ihn aus.“ |
| s12 | „Wie viel gut haben … über ich?“ → „keine Kontodaten“ | „Wie viel Guthaben … übrig?“ → „Dazu fehlen mir die Kontodaten.“ |
| s14 | „morgen frühen 7 Uhr … ehenat werden“ | „morgen früh um sieben Uhr … erinnert werden“ |

Zwei Fehler von Haiku bleiben auch mit Parakeet bestehen, beide gehören zu TASK-042:
- s14: „Erinnerung … notiert“, obwohl kein Werkzeug lief.
- s09: „Tokio ist sieben Stunden voraus“; im Winter sind es acht.

## Parakeet v3 oder deutsch?
- Zeit und Güte sind auf diesen Sätzen gleich.
- Beim P90 der Erkennung hat v3 einen leichten Vorsprung (0,56 statt 0,58 s), das liegt im Rauschen.
- Die Entscheidung bleibt bei den 50 Aufnahmen (SPIKE-043/044). Bei Gleichstand empfehle ich weiter v3: Es stammt direkt von NVIDIA, die Umwandlung kommt vom Autor von `onnx-asr`, und es versteht auch Englisch.

## Empfehlung an den PO
1. **ARCH-001 ändern: Parakeet TDT ersetzt whisper-base** für Äußerungen.
   - Die Umsetzung umfasst: selbst quantisiert (U8U8), 0,3 s Randstille, Vorab-Erkennung an Sprechpausen, Steuerwort-Abgleich.
   - Unverändert bleiben: Vosk für „Jarvis weiter“ im Mute, Unterbrechen über die VAD, Echo-Unterdrückung.
   - Die Fenstergröße `stt.fenster_s` aus TASK-021 entfällt, weil Parakeet kein festes Fenster hat. Dafür kommen Schwellen für die Vorab-Erkennung hinzu: Pause 200 ms, Stück 2 s.
   - Das braucht deine Freigabe (G2).
2. **SWR-VOICE-006** (Median < 2 s, P90 < 2,5 s) als endgültig bestätigen. Gemessen sind 1,41–1,45 s Median und 1,58 s P90.
3. **SWR-VOICE-002** nach den 50 Aufnahmen verschärfen, Vorschlag ≤ 8 % Wortfehler.
4. **Neue Abhängigkeiten im Produkt:** `onnx-asr` (MIT) und `onnxruntime`; dazu `onnx` für die einmalige Quantisierung bei der Einrichtung. Das Modell hat 0,9 GB und steht unter CC-BY-4.0, also mit Namensnennung.
