# TASK-065 – Restlatenz Erkennung und Piper: Untersuchung

Stand 2026-12-17, ohne echte Modellaufrufe (Probelauf `spikes/SPIKE-063/messung.py probe` mit Fake-Modell, lokale
Aufnahmen s06–s20, Parakeet v3, Silero, Piper `de_DE-thorsten-medium`). **Rechnerlast während der Untersuchung:
Load Average 18–20 auf 8 Kernen** (parallele Sitzungen). Absolute Zeiten sind deshalb nur als Größenordnung und für
Vergleiche innerhalb derselben Messung verwertbar, nicht als Messlauf nach Kriterium 3.

## 1. Erkennung (Silero/Segmentierer → VorabErkennung → Parakeet)

Zerlegung je Aufnahme (Skript: Kopie von `erkennung_simuliert` mit Zeitprotokoll je Stück, 15 Aufnahmen):

| Anteil | Wert | Beleg |
|---|---|---|
| Nachlauf bis Sprachende (konfiguriert) | 0,32 s (alle Aufnahmen) | Segmentierer, `vad.nachlauf_s` 0,3 + 1 Block |
| Silero je Aufnahme | RTF 0,013–0,025 (< 0,1 s je Äußerung, praktisch nichts) | gemessen |
| Vorab-Stücke je Aufnahme | genau 1 Stück (2,3–4,2 s Audio), nur s06 keines | Pause ≥ 200 ms kommt erst am Satzende |
| Rechenzeit Parakeet je Stück | 1,07–1,87 s (Median ≈ 1,4 s) unter Last; Rest nach Sprachende bei s06/s14: 1,0/1,4 s | gemessen |
| Rückstau nach Sprachende | Median 1,34 s | Stück startet erst mit der Pause |
| Erkennung bereit (ab Satzende) | Median 1,75 s, 1,31–2,09 s | passt zum Wiederholungslauf (1,86 s) |

Ursache (strukturell belegt, Rechenzeit unter Last): Die Äußerungen sind Einzelsätze ohne Binnenpause. `VorabErkennung` schneidet erst bei Pause ≥ 200 ms
**und** Stück ≥ 2 s – beides trifft erst am Satzende zu. Das einzige Stück umfasst daher die ganze Äußerung und
wird nach Satzende als Ganzes erkannt; die Vorab-Erkennung bringt bei Einzelsätzen keinen Gewinn. „Erkennung
bereit“ = 0,2 s (Pause) + Rechenzeit des Stücks (hier unter Last 0,3–0,45 × Audiolänge; bei freiem Rechner
liegt SPIKE-045 bei 0,47–0,50 s gesamt). Die Wartezeit auf „Satzende erkannt“ ist nicht das Problem (konstant 0,32 s); die
Streuung zwischen den Läufen (1,08 → 1,86 s) ist die Rechenzeit des Stücks und folgt der Rechnerlast (Parakeet nutzt
4 Threads; bei Last 19 auf 8 Kernen kostet dasselbe 3,9-s-Stück 1,7 s Wanduhr, 5,9 s CPU – onnxruntime wartet aktiv).
SPIKE-045 meldete 0,47–0,50 s bei „Rechner weniger belastet“ (Bericht SPIKE-045, Zeile 17) und rechnete den Rest
ab Pausenbeginn mit inkrementellen Teildurchläufen (SPIKE-040); der Produktcode macht nur Pausen-Stücke.

Hebel (Entscheidung PO, ändert Schwellwerte aus `audio.yaml`/ARCH-001, deshalb nicht umgesetzt):
- `stt.stueck_s` kleiner (z. B. 1,0 s) und/oder `pause_ms` kleiner, damit schon Binnenpausen (Komma, Atem) Stücke
  schneiden und nach Satzende nur der kurze Rest bleibt; Preis: mehr Schnitte mitten im Satz (Wortfehler an den
  Schnitten, in SPIKE-045 nicht gemessen).
- Rechnerlast bei der Messung ausschließen (Kriterium 3 verlangt „ohne Nebenlast“).

## 2. Piper

| Befund | Wert |
|---|---|
| Produktcode `PiperSynthese(2 Threads)` vs. Spike `PiperVoice.load` (Standard) | gleich: 4 Wörter 0,37–0,45 s vs. 0,38–0,55 s; 6 Wörter 0,45 s vs. 0,64 s; 13 Wörter 1,29 s vs. 1,10 s (Median je 5 Läufe, Last 19) |
| Phonemisierung (espeak) | 0,02–0,05 s, vernachlässigbar |
| Zeit bis erstes Audio | wächst mit der Satzlänge: das VITS-Modell rechnet den ganzen Satz in einem Durchgang; `piper_tts.synthesize` liefert ein Stück je Satz, nicht je Block |
| Produktcode | gibt ab dem ersten fertigen Satz aus (Generator, kein Warten auf den Rest); SPIKE-045 misst ebenfalls `next(iter(synthesize(satz)))` |

Ursache (Codevergleich belegt, Anteil der Last vermutet): Kein Unterschied im Code zwischen Produkt und Spike. Die 0,74 s
(Messlauf) gegenüber 0,17 s (SPIKE-045) kommen vermutlich aus Rechnerlast und Satzlänge (Einstiegssatz bis 6 Wörter). Ein Fehler im Produktcode war hier:
`Sprachausgabe.sprich` zog den nächsten Satz erst aus dem Generator, wenn der vorige vollständig an die Senke
geschrieben war. Die Senke blockiert in Echtzeit (sounddevice), also begann die Synthese von Satz 2 erst am Ende von
Satz 1 – hörbare Lücke von der Dauer der Synthese zwischen den Sätzen. Das beeinflusst die Messgröße „bis erste
Silbe“ nicht, die Ausgabequalität schon.

## 3. Änderung

`Sprachausgabe(vorsynthese=True)` (im Betrieb über `aus_konfiguration`): Synthese in einem Hilfsthread, höchstens ein
Satz im Voraus; der erste Block geht sofort nach dem ersten fertigen Satz an die Senke, Satz 2 entsteht währenddessen.
`stopp` wirkt weiter nach höchstens einem Block, auch während der Synthese; Fehler der Synthese erreichen den
Aufrufer. Standardwert `False`, damit das Verhalten des bestehenden Tests
`test_stopp_waehrend_der_synthese_bricht_vor_dem_naechsten_satz_ab` (träge Erzeugung) unverändert bleibt.
Tests: `tests/test_sprachausgabe.py` (TASK-065).

## 4. Offen

- Kriterium 3 (Messlauf ohne Nebenlast): Median < 2 s ist mit dem heutigen Stück-Zuschnitt (Abschnitt 1) bei
  freiem Rechner nach den Werten aus SPIKE-045 und SPIKE-063 (Erkennung 0,5 s, Modell 0,9 s, Piper 0,2–0,4 s; Schätzung,
  nicht gemessen) knapp erreichbar; Entscheidung PO zu `stueck_s`/`pause_ms`
  nach dem Messlauf.

> Alle Zeiten stammen von einem belasteten Rechner (Load 18–20 auf 8 Kernen). Welcher Anteil auf Last zurückgeht, zeigt erst der Messlauf ohne Nebenlast (Kriterium 3).
