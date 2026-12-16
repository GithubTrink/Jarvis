# ARCH-009 Kernlaufzeit: Nebenläufigkeit und Audio-Ein-/Ausgabe

- Status: **angenommen** (Empfehlung vom PO am 2026-12-16 angenommen; wird mit Gate G2 nach dem Security-Audit R10 „entschieden“)
- Datum: 2026-12-16
- Ticket: EPIC-002 (P3)
- Grundlage: ARCH-001 (C′), SPIKE-003; SWR-VOICE-001, -004, -006, -007, SWR-CORE-009, SWR-MEM-003; Profil agent-system §3 (Zustandsautomat, Dialog vor Hintergrund)

## Kontext
Im Kern laufen gleichzeitig: Audioaufnahme mit VAD (Echtzeit, 32-ms-Blöcke), Erkennung (whisper ~1,2 s CPU-Last auf 4 Kernen), Modell-Streaming (Netz), Sprachausgabe (Synthese + Wiedergabe), IPC, Zeitgeber, Hintergrundaufträge. Unterbrechen muss ≤ 0,5 s wirken, auch während whisper rechnet.

## Optionen
**A – asyncio-Ereignisschleife als Rückgrat**, Echtzeit-Audio in eigenen Threads (Rückruf der Audiobibliothek), rechenintensive Teile (whisper, Vosk, Piper) in einem Thread-Pool (die Bibliotheken geben die GIL in nativem Code frei).
**B – Alles in Threads** mit Warteschlangen, ohne asyncio.
**C – Mehrere Prozesse** (Audio, Erkennung, Dialog getrennt).

Audio-E/A:
**a – `sounddevice` (PortAudio) auf die PipeWire-Quelle/-Senke** (über den PulseAudio-/PipeWire-Kompatibilitätsweg bzw. ALSA-pipewire-Gerät).
**b – Unterprozesse `pw-record`/`pw-play`** mit Rohdaten über Pipes.

## Entscheidungsvorschlag
**A + a.**
- asyncio für Dialogsteuerung, Orchestrator, Gateway (`anthropic`-SDK hat einen async-Client), IPC, Zeitgeber. Der Zustandsautomat (ARCH-013) läuft nur in der Ereignisschleife – keine Zustandsänderung aus Threads; Threads melden über `loop.call_soon_threadsafe`.
- Aufnahme-Thread: Rückruf liefert Blöcke → Ringpuffer → VAD (Silero über onnxruntime, **ohne** PyTorch) im selben Thread; meldet Sprachbeginn/-ende als Ereignis.
- Erkennung und Synthese in einem `ThreadPoolExecutor` mit 2 Plätzen (whisper/Vosk, Piper), Threads je Bibliothek begrenzt (whisper `cpu_threads=4`, Piper 1–2), damit VAD und Ereignisschleife nicht verhungern.
- Wiedergabe-Thread mit kleinem Puffer (≤ 100 ms); Abbruch leert den Puffer sofort.
- Hintergrundaufträge (Aufräumen, Tageszusammenfassung) als asyncio-Tasks mit niedriger Priorität: starten nur in den Zuständen `zuhoeren`/`mute`; der Dialog wartet nie auf sie (Vorrangregel).
- Uhr als Port (ARCH-028), damit Zeitgeber (3 s, 10 min, Tageswechsel) in Tests simuliert werden.
- Audioquelle in Tests: Dateiquelle (WAV/aufgezeichnete Echo-Tests) mit gleicher Schnittstelle; ffmpeg/numpy zum Einlesen (ARCH-001, PyAV-Pfad meiden).

## Bedingungen und Folgerungen (unabhängig von der Wahl)
- Mute-Zustand: Audio geht nur an Vosk; whisper wird nicht aufgerufen.
- Ohne Debugmodus wird Audio nur im Speicher gehalten (Ringpuffer, Äußerungspuffer) und nach der Erkennung verworfen (SWR-VOICE-008).

## Prüfpunkte vor der Freigabe

| # | Prüfpunkt | Stand |
|---|---|---|
| 1 | `sounddevice` erreicht die benannte echo-cancel-Quelle/-Senke unter PipeWire 1.0.5; sonst Variante b | offen (Durchstich) |
| 2 | Silero-VAD über onnxruntime ohne PyTorch einsetzbar (Paketwahl), Lizenz MIT bestätigt | offen (Durchstich) |
| 3 | VAD-Ereignis kommt auch während whisper alle Kerne belegt in ≤ 100 ms | offen (Durchstich) |

## Alternativen, nicht weiterverfolgt
- B: Abbruch und Zeitgeber in Threads fehleranfälliger; Async-Client des SDK ungenutzt.
- C: IPC-Aufwand und Latenz ohne Nutzen bei einem Nutzer auf einem Rechner.

## Konsequenzen
- Abhängigkeiten: `sounddevice` (MIT) + PortAudio (MIT), `onnxruntime` (MIT), Silero-VAD-Modell (MIT), `numpy`.
- Rückweg: Audio-E/A und VAD hinter Ports; Wechsel auf Variante b nur im Adapter.

## Entscheidung
Tech Lead: ______ · Datum: ______ · Entscheidung: A+a / weitere Prüfung
