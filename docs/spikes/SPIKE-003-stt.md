# SPIKE-003 – Spracherkennung und Echo auf dem Laptop (Bericht)

- Ticket: `tickets/SPIKE-003.md` · Datum: 2026-12-16 · Code: `spikes/SPIKE-003/`
- Rohdaten: [Messung Aufnahmen](SPIKE-003-messung-aufnahmen.md) (+ `.csv`), [Probelauf Piper](SPIKE-003-messung-synth.md), [Echo-Test](SPIKE-003-echo.md)
- Entscheidung: `docs/adr/ARCH-001-spracherkennung.md` – Option C′, freigegeben 2026-12-16

## Aufbau
- Rechner: Intel i7-8565U (4 Kerne/8 Threads), 31 GB RAM, keine GPU; Python 3.12.
- Mikrofon: USB-Raummikrofon (CMEDIA USB PnP), Lautsprecher: Monitor über HDMI.
- 20 eigene Sätze des PO, aufgenommen am Arbeitsplatz (Ø 4,6 s): 5 Steuerworte, 15 typische Fragen mit 14 englischen Fachbegriffen.
- Varianten: faster-whisper `base` und `small` (int8, CPU, 4 Threads, beam 1), je mit und ohne Vorgabe der Steuerworte (`initial_prompt`); Vosk `vosk-model-small-de-0.15` streamend (Echtzeit simuliert, 0,2-s-Pakete).
- Latenz = Ende der Äußerung bis Text. N = 20 je Variante, eine Messung je Satz.

## Ergebnisse Spracherkennung (eigene Aufnahmen)

| Variante | Latenz Median / P90 / max | WER | Befehle | Fachbegriffe | CPU | RAM |
|---|---|---|---|---|---|---|
| whisper-base | 1,01 / 1,09 / 1,18 s | 19,6 % | 3/5 | 12/14 | 4 Kerne | 314 MB |
| whisper-base+prompt | 1,18 / 1,23 / 1,28 s | 20,3 % | 4/5 | 11/14 | 4 Kerne | 298 MB |
| whisper-small | 3,44 / 3,56 / 4,86 s | 13,3 % | 2/5 | 14/14 | 4 Kerne | 720 MB |
| whisper-small+prompt | 3,67 / 3,98 / 4,44 s | 10,8 % | 4/5 | 14/14 | 4 Kerne | 720 MB |
| vosk-klein | 0,03 / 0,04 / 0,08 s | 20,3 % | 4/5 | 6/14 | 1 Kern | 258 MB |

Beobachtungen:
- **Ohne die drei Sätze mit Zahlen (09, 14, 18)** liegt die Wortfehlerrate bei: whisper-base 14,4 % (mit und ohne Vorgabe), whisper-small 11,2 %, whisper-small+prompt 8,0 %, Vosk 19,2 %.
- **Die rohe Wortfehlerrate überzeichnet:** Whisper schreibt Zahlen als Ziffern („23 % von 480“ statt „dreiundzwanzig Prozent …“) – Satz 18 zählt so 6 Fehler, obwohl der Inhalt stimmt. Viele übrige Fehler sind Kleinigkeiten („diese Monat“, „Anzeiger“), die ein Sprachmodell problemlos versteht.
- **Steuerworte:** Mit Vorgabe erkennen beide Whisper-Modelle „Jarvis weiter“, „Stopp“, „Bitte kürzer“ und „Mute“ fehlerfrei; einziger Ausrutscher ist „Erklär das …“ → „Er klärt das …“. Vosk erkennt dieselben vier Steuerworte – in 0,03 s und mit einem Kern.
- **Fachbegriffe:** whisper-small trifft alle 14, base 11–12 („Respiratory Pie“, „Pool-Request“), Vosk nur 6 („polemik weist“).
- **Latenz:** Gemessen ist Dateiende → Text. Im Betrieb kommt die Wartezeit hinzu, bis die Sprachaktivitätserkennung das Satzende erkennt (typisch 0,3–0,7 s). Nur base bleibt auch damit unter 2 s. small braucht allein für die Erkennung 3,4–4 s und reißt damit NFA-01 (gesprochene Antwort nach < 2 s), bevor das Sprachmodell überhaupt angefragt ist.
- **Piper-Probelauf vs. eigene Stimme:** Mit der echten Stimme sind alle Varianten besser als mit Piper; die Rangfolge bleibt gleich.

## Ergebnisse Echo-Test

| Lauf | Echo-Pegel | Jarvis für Sprache gehalten | „Stopp“ erkannt |
|---|---|---|---|
| ohne Echo-Unterdrückung | −26 dBFS | ganze Rede (14,5 s) | nein |
| mit WebRTC-echo-cancel (PipeWire) | −48 dBFS | 1,4 s direkt nach dem Laden des Moduls | ja („Stopp!“) |

- Ohne Echo-Unterdrückung ist der Dauerdialog über Monitorlautsprecher nicht möglich: Jarvis würde sich selbst unterbrechen und das „Stopp“ überhören.
- Mit `module-echo-cancel` (WebRTC) sinkt das Echo um ~22 dB. Die Restauslösung liegt in den ersten 1,5 s nach dem Laden des Moduls; dass sie vom Einschwingen kommt, ist eine Vermutung (ein Lauf je Bedingung).
- **Vosk auf den Echo-Aufnahmen:** ohne echo-cancel schreibt Vosk Jarvis' eigene Rede mit; mit echo-cancel liefert es im stillen Lauf nichts (gut), erkennt das „Stopp“ aber **nicht** („ja da“). whisper-base erkennt es. Vosk ist damit für das Unterbrechen während Jarvis spricht nicht belegt (N = 1).

## Nicht gemessen
- **Cloud-Dienst** – vom PO am 2026-12-16 gestrichen; bleibt Ausweg (ARCH-001, Option D).
- Gesamtlatenz bis zum ersten gesprochenen Wort (Sprachmodell + Piper) – folgt mit dem Durchstich.
- Erkennung während der Äußerung (Teilergebnisse), Vosk mit fester Grammatik für Steuerworte, Vosk groß, Nebengeräusche/weitere Sprecher.
- Nur ein Sprecher, ein Raum, eine Sitzung; N = 20 je Variante; Echo-Test nur ein Lauf je Bedingung.
- Dauerlast von Vosk im Leerlauf (gemessen ist die Last während der Verarbeitung).

## Modelle und Versionen

| Baustein | Quelle | Lizenz | Größe |
|---|---|---|---|
| faster-whisper `base`, `small` (CTranslate2, int8) | Hugging Face `Systran/faster-whisper-*` (Gewichte von OpenAI Whisper) | MIT | 605 MB zusammen |
| Vosk `vosk-model-small-de-0.15` | alphacephei.com/vosk/models | Apache 2.0 | 92 MB |
| Piper-Stimme `de_DE-thorsten-medium` | Hugging Face `rhasspy/piper-voices` | Datensatz Thorsten: CC0 | 61 MB |
| piper-tts (Programm) | PyPI | GPL-3.0 (nur privater Einsatz, Lizenzprüfung bei Weitergabe) | – |

Spike-Umgebung (`pip freeze`, Auszug): faster-whisper 1.2.1, ctranslate2 4.9.3, vosk 0.3.45, piper-tts 1.9.2, onnxruntime 1.32.0, av 19.1.0, numpy 2.5.5, psutil 7.2.2. Für die Umsetzung Versionen festschreiben; faster-whispers PyAV-Pfad (`decode_audio`) passt nicht zur installierten PyAV-Version.

## Timebox
3 Tage vorgesehen, Ergebnisse am 2026-12-16 (1 Tag).
