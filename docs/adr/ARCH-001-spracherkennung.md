# ARCH-001 Spracherkennung und Echo-Unterdrückung für Stufe 1

- Status: **entschieden**
- Datum: 2026-12-16
- Ticket: SPIKE-003
- Grundlage: `docs/spikes/SPIKE-003-stt.md` (mit Rohdaten), `docs/discovery/konzept.md` §4.1, §13; Anforderungen NFA-01, RB-06, SPR-*, BEF-01–04

## Kontext
Jarvis hört im Dauerdialog über ein Raummikrofon zu und spricht über Monitorlautsprecher. Der Laptop hat keine GPU. Gefordert sind: Befehle < 0,5 s, gesprochene Antwort bei einfachen Anfragen < 2 s (NFA-01), Unterbrechen durch Sprechen, „Jarvis weiter“ im Mute-Zustand. Geprüft wurden faster-whisper base/small (int8, CPU) mit und ohne Vorgabe der Steuerworte sowie Vosk klein (streamend), jeweils an 20 eigenen Sätzen des PO, und die PipeWire-Echo-Unterdrückung (WebRTC).

## Optionen
**A – whisper-base mit Steuerwort-Vorgabe** für alles.
**B – whisper-small mit Steuerwort-Vorgabe** für alles.
**C – Zweistufig: Vosk klein für Steuerworte + whisper-base mit Vorgabe für Äußerungen.** Vosk läuft streamend mit, erkennt Steuerworte sofort (auch „Jarvis weiter“ im Mute); Äußerungen gehen nach Sprechende an whisper-base.
**C′ – wie C, Unterbrechen aber über die Sprachaktivitätserkennung:** Spricht der User, während Jarvis spricht, hält Jarvis sofort an (VAD auf der echo-bereinigten Quelle); was gesagt wurde, erkennt whisper-base. Vosk nur für „Jarvis weiter“ im Mute (dann spricht Jarvis nicht, kein Echo).
**D – Cloud-Dienst** (z. B. Deepgram) als Erkennung.

## Messergebnisse

| Kriterium | A base+prompt | B small+prompt | C/C′ Vosk + base | D Cloud |
|---|---|---|---|---|
| Latenz Äußerung Median / max (N=20) | 1,18 / 1,28 s | 3,67 / 4,44 s ✗ | 1,18 / 1,28 s | nicht gemessen |
| Latenz Steuerwort (ohne VAD-Wartezeit) | ~1,2 s ✗ (> 0,5 s) | ~3,7 s ✗ | 0,03 s ✔ | nicht gemessen |
| „Stopp“ während Jarvis spricht (echo-cancel, N=1) | erkannt | nicht gemessen | Vosk ✗ („ja da“), C′ über VAD + base ✔ | – |
| Wortfehlerrate roh / ohne Zahlensätze | 20,3 / 14,4 % | 10,8 / 8,0 % | 20,3 / 14,4 % | – |
| Steuerworte richtig | 4/5 | 4/5 | 4/5 | – |
| Fachbegriffe | 11/14 | 14/14 | 11/14 | – |
| CPU während Erkennung | 4 Kerne ~1 s | 4 Kerne ~3,5 s | dto. + Vosk 1 Kern während Verarbeitung (Dauerlast nicht gemessen) | ~0 |
| RAM | ~300 MB | ~720 MB | ~560 MB (Summe zweier getrennt gemessener Prozesse) | ~0 |
| Audio verlässt das Haus | nein | nein | nein | ja ✗ (auch fremde Gespräche) |
| Testbarkeit ohne externe Dienste | ja | ja | ja | nein |

Nicht getestet: Cloud-Dienst, Gesamtlatenz mit Sprachmodell und Piper, Wartezeit der VAD bis zum erkannten Satzende (typisch 0,3–0,7 s), Erkennung während der Äußerung, Vosk-Grammatik, Dauerlast Vosk, Störgeräusche, weitere Sprecher. Echo-Test nur ein Lauf je Bedingung.

## Entscheidungsvorschlag
**C′ – whisper-base mit Steuerwort-Vorgabe für Äußerungen; Unterbrechen über die Sprachaktivitätserkennung auf der echo-bereinigten Quelle; Vosk klein nur für „Jarvis weiter“ im Mute; PipeWire-echo-cancel (WebRTC) dauerhaft vorgeschaltet.**

- Nur C/C′ kommen an beide Zeitgrenzen aus NFA-01 heran: Steuerworte ~0,03 s plus VAD-Wartezeit, Äußerungen ~1,2 s plus VAD-Wartezeit (zusammen ~1,5–1,9 s). Für Sprachmodell und erste Piper-Silbe bleibt damit wenig bis nichts – ob NFA-01 hält, entscheidet erst der Durchstich (Prüfpunkt 1); notfalls Zwischenmeldung nach NFA-01 oder Erkennung schon während der Äußerung.
- C′ statt C, weil Vosk das „Stopp“ auf der echo-bereinigten Aufnahme nicht erkannt hat, whisper-base dagegen schon; Anhalten bei jeder Nutzer-Sprache ist ohnehin das geforderte Verhalten („unterbrechbar durch erneute Sprache“).
- B ist genauer (alle Fachbegriffe, WER 10,8 %), reißt aber mit 3,7 s allein für die Erkennung die 2-s-Grenze. Die Fehler von base sind überwiegend so, dass das Orchestrierungsmodell die Frage trotzdem versteht.
- D bleibt Ausweg, falls base sich im Alltag als zu ungenau erweist; dagegen sprechen Kosten je Minute und dass im Dauerdialog auch fremde Gespräche das Haus verlassen.
- Belastbarkeit: ein Sprecher, ein Raum, N = 20 je Variante – für die Rangfolge ausreichend, nicht für Grenzfälle.

## Bedingungen und Folgerungen (unabhängig von der Wahl)
- Echo-Unterdrückung ist Pflicht: ohne sie wird die ganze Jarvis-Rede als Sprache erkannt und „Stopp“ überhört. Modul beim Start laden und geladen lassen (Einschwingzeit ~1,5 s).
- Spracherkennung hinter einem Adapter (`erkenne(audio) → Text`), damit small, Cloud oder spätere Modelle ohne Umbau tauschbar sind.
- Steuerworte als Vorgabe an Whisper; Zahlen in Ziffern sind zulässig (Normalisierung vor dem Vergleich).
- Audio über ffmpeg/numpy einlesen statt über faster-whispers PyAV-Pfad (PyAV 15 inkompatibel) bzw. Versionen festschreiben.

## Prüfpunkte vor der Freigabe

| # | Prüfpunkt | Stand |
|---|---|---|
| 1 | Gesamtlatenz Satzende → erste gesprochene Silbe < 2 s im Durchstich (VAD-Wartezeit + Erkennung + Haiku + Piper) | erreicht 2026-12-16 mit Stufe 2: 1,54 s Median / 1,78 s P90 (docs/spikes/SPIKE-041-bericht.md); Fenstergröße wegen SWR-VOICE-002 beim PO |
| 1a | Echo-Test mit ≥ 10 Läufen je Bedingung (Pausen, Lautstärkewechsel): Fehlauslösungen und Erkennung „Stopp“ | erledigt – 10/10 ohne Fehlauslösung (docs/spikes/SPIKE-014-echo.md) |
| 2 | Vosk mit fester Grammatik für Steuerworte (weniger Fehlauslösungen bei Gesprächen) | offen |
| 3 | Erkennung während der Äußerung (Teilergebnisse), um small doch nutzen zu können | erledigt (SPIKE-040): 10-s-Fenster + Teildurchläufe, Erkennung nach Satzende 1,2 → ≈ 0,4 s, Wortfehler 16 → 18,6 % (docs/spikes/SPIKE-040-inkrementell.md) |
| 4 | Cloud-Vergleich | gestrichen (PO 2026-12-16) |

## Alternativen, nicht weiterverfolgt
- Vosk groß (1,9 GB): Vosk klein trifft die Steuerworte bereits; für freie Sätze ist Vosk bei Fachbegriffen deutlich schwächer als Whisper.
- whisper-small ohne Vorgabe: langsamer als base und schlechter bei Steuerworten als mit Vorgabe.
- Whisper large-v3-turbo, deutsch nachtrainiert (SPIKE-044): Güte wie Parakeet (4,0 % Wortfehler, 14/14 Fachbegriffe), aber auch optimiert (5-s-Fenster, Längenbegrenzung, Wiederholungen abschneiden) 1,4–1,8 s nach Sprechende, lange Äußerungen 3,2 s – auf diesem Laptop ohne GPU zu langsam für SWR-VOICE-006.

## Konsequenzen
- Zu bauen: Audiokette (PipeWire-Quelle mit echo-cancel → VAD → Puffer für Whisper; Vosk-Strom im Mute), Adapter, Steuerwortliste. Der Vosk-Adapter muss Zwischenergebnisse sammeln, wenn `AcceptWaveform` mitten im Satz abschließt (im Spike verworfen).
- Versionen festschreiben (Liste in `docs/spikes/SPIKE-003-stt.md`); Lizenz von piper-tts (GPL-3.0) vor jeder Weitergabe prüfen.
- Dauerlast: ein Kern für Vosk; Whisper belegt alle vier Kerne für ~1 s je Äußerung.
- Rückweg: Wechsel auf small oder Cloud nur im Adapter.

## Entscheidung
Tech Lead: Stefan Trinkert · Datum: 2026-12-16 · Entscheidung: **C′**. Cloud-Vergleich für diesen Spike gestrichen; Cloud bleibt dokumentierter Ausweg (Option D). Offene Prüfpunkte 1–3 werden in der Umsetzung geklärt.

**Nachtrag 2026-12-16 (PO, nach SPIKE-040/041):** Erkennung schon während der Äußerung (Teildurchläufe, Schlussdurchlauf ab Pausenbeginn). Fenstergröße des Encoders einstellbar (`stt.fenster_s`), Start mit **10 s** (Antwortbeginn 1,54 / 1,78 s). Fenster und Grenze von SWR-VOICE-002 legt der PO nach der Messung auf 50 Aufnahmen fest (SPIKE-043).

**Nachtrag 2026-12-17 (PO, G2, nach SPIKE-044/045): Erkennung der Äußerungen mit NVIDIA Parakeet TDT 0.6B v3 statt whisper-base.** Der Nachtrag vom 2026-12-16 (Fenster `stt.fenster_s`, Teildurchläufe mit Präfix) ist damit überholt.
- Grund: Wortfehler 16,8 → 2,4 % (Referenzsatz, offline) bzw. 18,6 → 2,6 % im echten Ablauf, Fachbegriffe 10 → 13 von 14, alle Befehle erkannt; Antwortbeginn 1,41–1,45 s Median, P90 1,58 s, 20/20 unter 2 s (whisper-base im selben Lauf 1,25 / 1,56 s).
- Umsetzung: ONNX über `onnx-asr`; Modell bei der Einrichtung selbst nach int8 **U8U8** quantisiert (veröffentlichte U8S8-Dateien liefern auf AVX2-CPUs ohne VNNI leeren Text); 0,3 s Stille an beiden Rändern; Vorab-Erkennung fertiger Stücke an Sprechpausen während der Äußerung (Pause ≥ 200 ms, Stück ≥ 2 s); Steuerwort-Abgleich bei Äußerungen bis 4 Wörter (ersetzt die Steuerwort-Vorgabe, die Parakeet nicht kennt); 4 Threads.
- Fassung: **mehrsprachig v3 (NVIDIA)**, vom PO am 2026-12-17 freigegeben nach 50 Aufnahmen (SPIKE-043): v3 4,1 % Wortfehler, alle Befehle erkannt; deutsche Nachschulung primeLine 4,9 %. Grenze SWR-VOICE-002 dabei auf ≤ 8 % gesenkt.
- Unverändert: Vosk klein für „Jarvis weiter“ im Mute, Unterbrechen über die VAD, PipeWire-echo-cancel, Adapter `erkenne(audio) → Text`. Rückweg: whisper-base-Adapter (Stand SPIKE-041).
- Last: 4 Kerne ≈ 0,3–0,6 s je Äußerung, Modell 0,9 GB. Neue Abhängigkeiten `onnx-asr` (MIT), `onnx` (Apache-2.0, nur zur Quantisierung bei der Einrichtung); Modell CC-BY-4.0 (Namensnennung).
- Bericht: `docs/spikes/SPIKE-044-bericht.md`, `docs/spikes/SPIKE-045-bericht.md`.
