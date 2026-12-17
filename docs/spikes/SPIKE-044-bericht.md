# SPIKE-044 – Zwei Alternativen zur Spracherkennung: Bericht

Stand 2026-12-17 · Grundlage: 20 Aufnahmen des PO (s01–s20) und 8 daraus gebildete lange Äußerungen ·
Messwerte: `SPIKE-044-alternativen.md/.csv` · Skript: `spikes/SPIKE-014/alternativen.py`

## Ergebnis in einem Satz
**Parakeet TDT senkt die Wortfehler von 16,8 % auf 2,4 %**: 13 von 14 Fachbegriffen und alle Befehle werden erkannt. Nach dem Sprechende wartet man etwa 0,15–0,2 s länger als heute. Whisper-turbo erkennt ähnlich gut, ist auf diesem Rechner aber zu langsam.

## Vergleich (ein gemeinsamer Lauf, Rechnerlast 7–9 durch die VM)

| Variante | Wortfehler | Fachbegriffe | lange Äußerungen | Warten Median / P90 | Warten lang |
|---|---|---|---|---|---|
| whisper-base (heute, SPIKE-040/041) | 16,8 % | 10/14 | 17,7 % | 0,41 / 0,46 s | 0,61 s |
| **Alt. 1a Parakeet TDT deutsch (primeLine)** | **2,4 %** | 13/14 | 2,5 % | 0,61 / 0,69 s | 0,70 s |
| **Alt. 1b Parakeet TDT v3 mehrsprachig** | **2,4 %** | 13/14 | 1,3 % | 0,58 / 0,71 s | 0,69 s |
| Alt. 2 Whisper-turbo deutsch, 5-s-Fenster | 4,0 % | 14/14 | 5,1 % | 1,80 / 2,02 s | 3,21 s |

Erläuterungen:
- **Wortfehler:** ohne Zahlensätze. Alle Varianten nutzen den gleichen Steuerwort-Abgleich.
- **Lange Äußerungen:** je zwei Fragen mit 0,25 s Pause verbunden, Ø 6,8 s.
- **Warten:** Zeit vom Sprechende bis zum fertigen Text, einschließlich 0,1 s, bis die VAD (Sprachaktivitätserkennung) die Pause meldet.

Die restlichen Parakeet-Fehler sind fast nur „Fassen wir/mir“ statt „Fass mir“ (s11, undeutlich gesprochen), „Pyth“ statt „Python“ (s15) und „Dockercontainer“ zusammengeschrieben (s13).

Bei whisper-base sind es dagegen Fehler wie „Brans“ (Branch), „Pool-Request/Merch“ (Pull-Request/Merge), „Respiratory Pine“ (Raspberry Pi) und „gut haben … über ich“ (Guthaben … übrig).

## Alternative 1 – NVIDIA Parakeet TDT 0.6B v3

**Was es ist:**
- Ein Transducer-Modell: Es schreibt nicht Wort für Wort aus wie Whisper, sondern markiert direkt im Takt der Audioframes.
- Es gibt keine 30-s-Polsterung, die Rechenzeit wächst nur mit der Sprechdauer: etwa 0,15 s Grundkosten plus 0,11 s je Sekunde Sprache (unter Last).
- Läuft als ONNX über `onnx-asr` 0.13 (MIT-Lizenz, braucht nur numpy und onnxruntime).
- Die Modelle stehen unter CC-BY-4.0, das heißt mit Namensnennung.

**Optimierungen (wie beim ersten Konzept geprüft):**

| Maßnahme | Ergebnis | Entscheidung |
|---|---|---|
| Veröffentlichte int8-Dateien (U8S8) | liefern auf dieser CPU (AVX2, kein VNNI) leeren oder unsinnigen Text | verworfen |
| fp32 | 3,2 % Wortfehler, 0,60 s | Referenz |
| **Selbst quantisiert, int8 U8U8** (nur MatMul/Gemm) | gleiche Güte, ≈ 20 % schneller, 0,9 GB | übernommen |
| **0,3 s Stille an beiden Rändern** | fp32: 5,6 → 3,2 % (letztes Wort wurde sonst abgeschnitten) | übernommen |
| Threads 2 / 3 / 4 | Unterschiede im Rauschen der Last | 4 Threads |
| **Vorab-Erkennung an Sprechpausen** (Schnitt ab 200 ms Pause, Stück ≥ 2 s): fertige Stücke werden schon während der Äußerung erkannt | lange Äußerungen: Warten 1,05 → 0,70 s, +2 Wortfehler auf 158 Wörter; kurze Sätze unverändert | übernommen |
| Feinere Schnitte (150 ms / 1 s), Rand 0,15 s | kein messbarer Gewinn | verworfen |
| **Steuerwort-Abgleich** bei Äußerungen bis 4 Wörter („Javis“ → Jarvis, „Stop“ → Stopp) | 3,2/4,0 → 2,4 % | übernommen. Ersetzt die Steuerwort-Vorgabe, die Parakeet nicht kennt. |
| Teildurchläufe mit Präfix (wie whisper-base) | nicht übertragbar: Das Modell nimmt keinen Textanfang entgegen, die Vorab-Erkennung erfüllt denselben Zweck | – |

**1a oder 1b?**
- Auf 20 Sätzen sind beide gleich gut.
- Die deutsche Nachschulung von primeLine gibt laut Modellkarte 2,95 % Wortfehler auf deutschen Testsätzen an. Das mehrsprachige Grundmodell kommt laut NVIDIA auf 5,04 % (FLEURS deutsch).
- Entscheiden sollen die 50 Aufnahmen (SPIKE-043). Bei Gleichstand empfehle ich 1b: Es stammt direkt von NVIDIA, die Umwandlung kommt vom Autor von `onnx-asr`, und es versteht auch englische Sätze.

## Alternative 2 – Whisper large-v3-turbo, deutsch nachtrainiert (primeLine)

**Was es ist:** Läuft im vorhandenen faster-whisper-Stack und nimmt die Steuerwort-Vorgabe an. Die CT2-Umwandlung stammt von einem Dritten (`jimmymeister`); Lizenz Apache-2.0.

**Optimierungen:**

| Maßnahme | Ergebnis | Entscheidung |
|---|---|---|
| 10-s-Fenster | 3,2 % Wortfehler, 14/14 Begriffe, aber 3,4 s | Referenz |
| Fenster 8 / 6 / 5 / 4 s | 3,0 / 2,0 / 1,8 / 1,5 s, aber Wiederholungsschleifen („Stop, Stop, Stop …“, ganzer Satz doppelt) bis 54 % Wortfehler | nur zusammen mit den nächsten beiden Zeilen |
| **Ausgabelänge nach Sprechdauer begrenzt** (6 Tokens/s + 6) | Schleifen enden früh | übernommen |
| **Wiederholungen abschneiden** (Satz beginnt erneut, Wortgruppe doppelt) | 5 s: 54 → 4,8 % | übernommen |
| Wiederholungsstrafe 1,2 | schwächer als Abschneiden | verworfen |
| Teildurchläufe und Präfix | nutzlos: Fast die ganze Zeit steckt im Encoder (32 Schichten), der sich nicht vorziehen lässt | verworfen |

**Grenze:**
- Auch optimiert dauert es 1,4–1,8 s nach dem Sprechende. Bei langen Äußerungen wächst das Fenster mit und es werden 3,2 s.
- Zusammen mit Haiku (≈ 0,95 s) und Piper liegt das deutlich über 2 s (SWR-VOICE-006).
- Auf diesem Laptop ohne GPU ist Alternative 2 deshalb nur eine Qualitätsreferenz.

## Auswirkung auf die Antwortzeit (Abschätzung)
- SPIKE-041 (ruhiger Rechner, echter Lauf) ergab 1,54 s Median und 1,78 s P90, davon Erkennung fertig nach 0,49 s.
- Parakeet braucht hier unter gleicher Last etwa 0,15–0,2 s mehr als whisper-base.
- **Erwartung: ≈ 1,7 s Median und ≈ 2,0 s P90.** Der Median bleibt damit unter 2 s, für P90 wird es knapp.
- Belastbar wird das erst durch einen Messlauf von Stufe 2 mit Parakeet (Kosten ≈ 0,01 USD, du startest ihn mit deinem Schlüssel).

**Rechenlast:**
- Parakeet belegt 4 Kerne für ≈ 0,3–0,6 s je Äußerung.
- Arbeitsspeicher etwa 1–1,5 GB. Das ist nicht genau gemessen, das Modell hat 0,9 GB.

## Empfehlung an den PO
1. **Spracherkennung auf Parakeet TDT umstellen.** Das ist eine Änderung von ARCH-001 C′ und braucht deine Freigabe (G2).
   - Der Adapter `erkenne(audio) → Text` ist dafür vorgesehen.
   - Vosk für „Jarvis weiter“ im Mute und die Unterbrechung über die VAD bleiben unverändert.
2. **Fassung 1a oder 1b** entscheiden die 50 Aufnahmen. Danach liegt SWR-VOICE-002 mit großem Abstand unter 15 %; die Grenze ließe sich verschärfen, etwa auf ≤ 8 %.
3. **Stufe 2 mit Parakeet messen**, bevor die Entscheidung fällt (Gesamtzeit; P90 gegen 2,5 s).
4. **Neue Abhängigkeiten im Produkt:** `onnx-asr` und `onnxruntime`. Dazu kommen das Modell (0,9 GB) und ein Quantisierungsschritt bei der Einrichtung (braucht `onnx`) oder fertig quantisierte Dateien.

## Ergebnis auf 50 Aufnahmen (SPIKE-043, 2026-12-17)
Ein gemeinsamer Lauf, 50 Aufnahmen und 10 lange Äußerungen. 369 Wörter ohne Zahlensätze, 1 Wort ≈ 0,27 Prozentpunkte. Die Rechnerlast lag bei 13,6, deshalb liegen die Wartezeiten höher als im ersten Lauf. Tabelle und Einzelfälle: `SPIKE-044-alternativen.md`.

| Erkenner | Wortfehler | davon nur Schreibweise¹ | Fachbegriffe | Befehle (20 Wörter) | lange Äußerungen | Warten Median / P90 |
|---|---|---|---|---|---|---|
| whisper-base (bisher) | 21,1 % | 2 | 17/33 | 25 % | 21,1 % | 0,59 / 0,86 s |
| Parakeet deutsch (1a) | 4,9 % | 4 | 27/33 | 10 % | 4,7 % | 0,81 / 0,98 s |
| **Parakeet v3 (1b)** | **4,1 %** | 4 | 26/33 | **0 %** | 4,7 % | 0,78 / 0,95 s |
| Whisper-turbo deutsch | 7,6 % | 2 | 27/33 | 20 % | 6,1 % | 2,71 / 3,13 s |

¹ Wörter, die nur anders zusammen- oder getrennt geschrieben sind („Promptcaching“ statt „Prompt Caching“, „Dockercontainer“). Ohne sie: v3 3,0 %, deutsch 3,8 %.

- Mit den 30 neuen Sätzen steigen alle Fehlerquoten. Die neuen Sätze enthalten deutlich mehr Fachbegriffe. Der Abstand zu whisper-base bleibt gleich groß (Faktor 4–5).
- **v3 ist hier knapp besser als die deutsche Fassung.** Den Unterschied machen die Befehle: Die deutsche Fassung erkennt „Noch mal von vorne“ falsch, v3 erkennt alle Befehle richtig. Die übrigen Fehler sind bei beiden fast dieselben: „Merge-Konflikt“, „Gradle-Build“, „Unit Test mit pytest“.
- Der Unterschied von 3 Wörtern ist klein. Für v3 sprechen außerdem die Herkunft direkt von NVIDIA und dass v3 auch englische Sätze erkennt (siehe oben).
- Die verbleibenden echten Fehler betreffen englische Fachbegriffe in deutschen Sätzen (SQLite, Build, Merge). Wenn das stört, wäre der nächste Hebel eine Liste mit Fachbegriffen zur Nachkorrektur. Ein eigenes Ticket ist dafür erst sinnvoll, wenn es im Betrieb auffällt.

**Empfehlung:** Parakeet v3 (1b) und Grenze SWR-VOICE-002 ≤ 8 %. Gemessen sind 4,1 %. Die doppelte Reserve deckt andere Tagesform, Raum und Last ab und liegt trotzdem weit unter den bisherigen 15 %.

## Grenzen der Aussage
- Ein Sprecher, ein Raum, 20 Sätze (125 Wörter, 1 Wort ≈ 0,8 Prozentpunkte). Die langen Äußerungen sind zusammengesetzt, nicht frei gesprochen.
- Zeiten unter starker Last (VM). Zu vergleichen sind nur die Werte innerhalb eines Laufs.
- Third-Party-Umwandlungen (primeLine-ONNX von OpenVoiceOS, Turbo-CT2) sind reine Gewichtsdateien und führen keinen Code aus. Ihre Herkunft ist hier genannt, geprüft wurde sie nicht.
- Nicht geprüft: Störgeräusche, Echo während Jarvis spricht, Dauerlast, Speicherbedarf.
