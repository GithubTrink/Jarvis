# SPIKE-003 – Spracherkennung und Echo auf dem Laptop

Ticket: `tickets/SPIKE-003.md` · Ergebnis: `docs/spikes/SPIKE-003-*.md` und ein ADR-Entwurf.
Wegwerf-Code, nicht Teil von Jarvis. Alles Schwere (venv, Modelle, Aufnahmen) liegt außerhalb des Repositorys unter
`~/.local/share/jarvis-dev/spike-003/`. **Die Aufnahmen enthalten deine Stimme und werden nie eingecheckt.**

## Ablauf

| Schritt | Wer | Befehl (im Projektordner) |
|---|---|---|
| 1 Umgebung einrichten (~1 GB) | Agent | `sh spikes/SPIKE-003/setup.sh` |
| 2 Probelauf ohne Mikrofon | Agent | `…/venv/bin/python spikes/SPIKE-003/messung.py stt --quelle synth` |
| 3 Geräte prüfen | du | `python3 spikes/SPIKE-003/aufnahme.py geraete` |
| 4 20 Sätze aufnehmen (~10 min) | du | `python3 spikes/SPIKE-003/aufnahme.py saetze` |
| 5 Echo-Test (~3 min) | du | `python3 spikes/SPIKE-003/aufnahme.py echo` |
| 6 30 weitere Sätze 21–50 (~15 min, SPIKE-043) | du | `python3 spikes/SPIKE-003/aufnahme.py saetze --datei saetze-2.txt` |
| 6 Messen und auswerten | Agent | `messung.py stt` und `messung.py echo` |

`…/venv` = `~/.local/share/jarvis-dev/spike-003/venv`. Die Aufnahme braucht keine venv.

## Hinweise zur Aufnahme
- Am Arbeitsplatz sitzen wie später mit Jarvis, Raummikrofon an seinem festen Platz, normale Lautstärke.
- Die Englischen Begriffe einfach normal aussprechen; nichts besonders deutlich betonen.
- Fortsetzbar: schon aufgenommene Sätze werden übersprungen (`--neu` nimmt alles neu auf).
- Echo-Test: Jarvis spricht über die Monitorlautsprecher. Läufe 1 und 3 still bleiben, in 2 und 4 bei „JETZT“ laut „Stopp“ sagen.
  Lauf 3/4 lädt kurz das PipeWire-Modul `module-echo-cancel` (WebRTC) und entlädt es danach wieder.

## Varianten
| Variante | Art |
|---|---|
| `whisper-base`, `whisper-small` | faster-whisper, int8, CPU, 4 Threads, Satz am Stück |
| `whisper-base+prompt`, `whisper-small+prompt` | dto. mit Steuerworten als Vorgabe (`initial_prompt`) |
| `vosk-klein` | Vosk `vosk-model-small-de-0.15`, streamend (0,2-s-Pakete, Echtzeit simuliert) |
| `vosk-gross` (optional) | Vosk `vosk-model-de-0.21` – `setup.sh --vosk-gross` |
| Cloud-Dienst | offen – Anbieter und Schlüssel entscheidet der PO |

## Messgrößen
Latenz (Median, P90, Maximum), Wortfehlerrate, richtig erkannte Befehle (Sätze 01–05), Fachbegriff-Treffer,
CPU-Last in Kernen, RAM, Ladezeit. Echo: Fehlauslösungen der Spracherkennung (Silero VAD) während Jarvis spricht,
Pegel, ob „Stopp“ trotz laufender Rede erkannt wird.
