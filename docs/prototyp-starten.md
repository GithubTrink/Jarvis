# Prototyp starten (`python -m jarvis`)

Kurzanleitung für den ersten lauffähigen Durchstich (TASK-087). Funktion vor Härte: Es gibt kein Gedächtnis, keine
Kostenbuchung über Läufe hinweg und kein Anfrageprotokoll. Je Lauf gilt eine harte Kostengrenze.

Alle Befehle im Projektstamm (`Jarvis/`) mit dem Python der Projektumgebung (`.venv`):

```sh
cd /home/stefantrinkert/NetworkDrives/Projekte/PRG_DesktopTools/Jarvis
source .venv/bin/activate        # oder: .venv/bin/python statt python
```

## 1 Ohne Schlüssel und ohne Mikrofon ansehen (Fake-Modell)

```sh
python -m jarvis --fake --text
```

Tastatureingabe, Probeantworten des Fake-Modells, keine Kosten, kein Netz. Eine Frage eintippen und Enter drücken;
`ende` oder Strg+D beendet. Die Anzeige startet als eigener Prozess, wenn eine grafische Sitzung da ist; ohne sie
(oder mit `--ohne-anzeige`) erscheinen die Antworten und die Langfassung im Terminal.

Die Sätze der Antwort erscheinen immer als Text (`Jarvis: …`) und werden zusätzlich gesprochen, sobald eine
Piper-Stimme eingerichtet ist (siehe Abschnitt 4).

## 2 Mit echtem Modell (Claude), Tastatur

Den Schlüssel **in der eigenen Shell** setzen, nicht in einer Datei des Projekts. Der Prototyp liest ihn nur aus der
Prozessumgebung (`ANTHROPIC_API_KEY`), gibt ihn nie aus und entfernt ihn nach dem Lesen aus seiner Umgebung:

```sh
read -rs ANTHROPIC_API_KEY && export ANTHROPIC_API_KEY     # Schlüssel einfügen, Enter (Eingabe bleibt unsichtbar)
python -m jarvis --text
```

Ohne gesetzten Schlüssel läuft der Fake-Modus mit deutlichem Hinweis. Kostengrenze je Lauf: Standard und Höchstwert
1,00 USD, niedriger mit `--kosten-max 0.20`. Wird sie erreicht (die Kosten werden vor und nach jedem Aufruf aus
Tokens × Preistabelle geschätzt), beendet sich der Lauf mit Meldung (Exitcode 3). Die Kosten stehen in der
Anzeige (kleines Kernfenster mit Ring, Modus und Kosten) und am Ende im Terminal.

## 3 Mit Sprache (Mikrofon → Erkennung → Antwort gesprochen)

```sh
python -m jarvis --sprache            # echtes Modell (Schlüssel gesetzt), sonst Fake
python -m jarvis --sprache --fake     # Sprache ohne Schlüssel und Kosten
python -m jarvis --sprache --modell sonnet   # Startmodell wählen: haiku (Standard), sonnet oder opus – Antwortzeit vergleichen
python -m jarvis --sprache --fake --audiodatei aufnahme.wav    # aufgezeichnete Datei statt Mikrofon
```

Ohne `--text` und `--sprache` versucht der Prototyp ebenfalls die Sprache. Fehlt ein Teil, meldet er es beim Start
und fällt auf die Tastatur zurück; er stürzt nicht ab. Strg+C beendet.

Die Spracherkennung (Parakeet) braucht beim ersten Laden einige Sekunden. Zuhören startet nur, wenn die
Echo-Unterdrückung von PipeWire geladen ist (sonst Meldung und Rückfall auf Text), z. B. mit
`pactl load-module module-echo-cancel source_name=echo-cancel-source sink_name=echo-cancel-sink`.

## 4 Was auf diesem Rechner (Stand 2026-12-18) fehlt

Alle Python-Pakete sind in `.venv` vorhanden (PySide6, onnxruntime, onnx-asr, vosk, piper-tts, sounddevice,
anthropic); ffmpeg und pactl sind installiert. **Es fehlen die Modelldateien**, das Verzeichnis
`~/.local/share/jarvis/` gibt es noch nicht:

| Teil | Erwarteter Ort unter `~/.local/share/jarvis/modelle/` | Folge, wenn es fehlt |
|---|---|---|
| Parakeet TDT 0.6B v3 (int8 U8U8, mit `sha256.json`) | `parakeet-v3-u8/` | `--sprache` fällt auf Text zurück |
| Silero VAD | `silero_vad_v6.onnx` | einfache Pegelerkennung statt VAD (ungenauer) |
| Piper-Stimme `de_DE-thorsten-medium` | `piper/de_DE-thorsten-medium.onnx` und `.onnx.json` | Antworten nur als Text, nicht gesprochen |
| Vosk `vosk-model-small-de-0.15` (optional) | `vosk-model-small-de-0.15/` | „Jarvis weiter“ im Mute erkennt Parakeet |
| Echo-Unterdrückung (PipeWire) | `module-echo-cancel` geladen | Zuhören nicht möglich, Rückfall auf Text |

Quellen und Einrichtung der Modelle: `docs/model-setup.md` §1.2 (kein Download zur Laufzeit). Ohne diese Dateien
funktionieren `--fake --text` und `--text` mit Schlüssel vollständig; nur Spracheingabe und Stimme brauchen sie.

## 5 Bedienung im Lauf

- Sprachbefehle gelten auch per Tastatur: „stopp“, „lauter“, „leiser“, „wiederholen“, „kürzer“, „ausführlicher“,
  „schritt für schritt“, „mute“ und „Jarvis weiter“.
- Beenden: `ende`, Strg+D (Tastatur), Strg+C, oder die Kostengrenze.
- Eingabe über eine Pipe oder Datei wird Zeile für Zeile nacheinander abgearbeitet:
  `printf 'Wie hoch ist die Zugspitze?\n' | python -m jarvis --fake --text`.

## 6 Komfort beim Start (TASK-088)

- **Schlüssel:** Steht `ANTHROPIC_API_KEY` nicht in der Umgebung, liest Jarvis ihn aus der Schlüsseldatei im Projektstamm (nur diese eine Variable; nie ausgegeben). Eine gesetzte Umgebungsvariable gewinnt.
- **Echo-Unterdrückung:** `module-echo-cancel` wird beim Start geladen, falls es fehlt (gilt bis zum Neustart von PipeWire).
- **Eine Instanz:** Läuft noch ein älteres `python -m jarvis`, wird es beendet (Prozessnummer in `$XDG_RUNTIME_DIR/jarvis.pid`).

## 7 Messung der Spracherkennung (TASK-088)

`python -m jarvis.messung_stt` (Jarvis darf dabei nicht laufen): zehn feste Sätze werden vorgelesen und gleichzeitig vom
rohen Mikrofon und von der echo-bereinigten Quelle aufgenommen. Parakeet erkennt beide, die Wortfehlerrate gegen den
Referenzsatz steht in `logs/messung/ergebnis.md`, die Aufnahmen daneben (`NN-roh.wav`, `NN-aec.wav`; nicht im Git).
Nach „Enter = Aufnahme starten“ erst bei `>>> JETZT SPRECHEN <<<` sprechen (die Quelle braucht etwa eine Sekunde).
