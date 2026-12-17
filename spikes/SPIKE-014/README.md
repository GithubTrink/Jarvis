# SPIKE-014 – Durchstich: Antwortzeit messen

Wegwerf-Code. Nutzt die Spike-Umgebung von SPIKE-003 (`~/.local/share/jarvis-dev/spike-003/`: venv, Modelle,
deine Aufnahmen). In der venv ist zusätzlich das Paket `anthropic` installiert.

## Was gemessen wird
Pro Anfrage die Zeit vom Satzende bis zur ersten hörbaren Silbe, zerlegt in Stufen:
1. **Nachlauf der Sprachaktivitätserkennung:** Silero-VAD wartet 300, 500 oder 700 ms Stille ab, bevor sie das Satzende meldet.
2. **Erkennung:** whisper-base int8 mit Steuerwort-Prompt.
3. **Bis zum ersten Satz:** Claude Haiku 5.5 (`claude-haiku-5-5`) mit Streaming, ohne Thinking, Effort `low`; der erste Satz im `<sprechtext>`.
4. **Sprachausgabe:** Piper braucht Zeit für den ersten Satz, dazu kommt die Stille am Anfang des Audios.
5. **Ausgabepuffer:** 0,05 s, als Annahme eingesetzt.

Eingabe sind deine aufgenommenen Anfragen s06–s20, aufgefüllt auf N = 20 mit s06, s07, s08, s10 und s13.

Varianten des Modellzugangs:
- `haiku-warm`: eine Verbindung für alle Anfragen
- `haiku-warm+cache`: dazu Prompt-Caching des festen Anfangs, ~3000 Tokens mit synthetischem Gedächtnis
- `haiku-kalt+cache`: neue Verbindung je Anfrage

Kosten:
- 3 × 21 Aufrufe, geschätzt deutlich unter 0,10 USD.
- Harte Grenze im Skript: 1 USD.
- Die Kosten stehen danach in `docs/spikes/SPIKE-014-kosten.csv`.

## Ablauf (du im Terminal, im Projektstamm)

```bash
cd ~/NetworkDrives/Projekte/PRG_DesktopTools/Jarvis
PY=~/.local/share/jarvis-dev/spike-003/venv/bin/python

# 1) Probelauf ohne Netz und ohne Kosten (optional)
$PY spikes/SPIKE-014/durchstich.py probe

# 2) Echte Messung: Schlüssel nur für diesen einen Befehl in die Umgebung laden
( set -a; . ./.env; set +a; $PY spikes/SPIKE-014/durchstich.py messen )

# 3) Echo-Test, 10 Läufe: Jarvis spricht über die Monitorlautsprecher, du bleibst still
$PY spikes/SPIKE-014/durchstich.py echo-aufnehmen
$PY spikes/SPIKE-014/durchstich.py echo-auswerten

# 4) Stufe 2 (SPIKE-041): Erkennung während der Äußerung + kurzer Einstiegssatz
$PY spikes/SPIKE-014/durchstich.py probe-stufe2          # optional, ohne Netz und Kosten
( set -a; . ./.env; set +a; $PY spikes/SPIKE-014/durchstich.py messen-stufe2 )
```

Stufe 2 vergleicht im selben Lauf die bisherige Antwortvorgabe (`haiku-lang`) mit dem kurzen Einstiegssatz
(`haiku-kurz`): 2 × 20 Anfragen plus 2 zum Aufwärmen, erwartete Kosten ≈ 0,03 USD (Grenze 1 USD). Ergebnis:
`docs/spikes/SPIKE-041-messung.md/.csv/-kosten.csv`. Für saubere Zeiten möglichst ohne laufende VM messen.

Die Klammern in Schritt 2 sorgen dafür, dass der Schlüssel nur in dieser Unter-Shell gesetzt ist. Das Skript gibt
ihn nie aus.

## Alternativen zur Spracherkennung (SPIKE-044, offline, ohne Kosten)

```bash
# einmalig: Modelle laden (≈ 7 GB) und für diese CPU quantisieren; braucht in der venv onnx-asr und onnx
$PY -m pip install onnx-asr onnx
$PY spikes/SPIKE-014/alternativen.py vorbereiten
# Vergleich whisper-base / Parakeet deutsch / Parakeet mehrsprachig / Whisper-turbo deutsch
$PY spikes/SPIKE-014/alternativen.py messen
```

Ergebnis: `docs/spikes/SPIKE-044-alternativen.md/.csv`, Bewertung in `docs/spikes/SPIKE-044-bericht.md`.
Nimmt s21–s50 automatisch mit, sobald sie aufgenommen sind.

## Stufe 2 je Spracherkenner (SPIKE-045)

Voraussetzung: Modelle aus SPIKE-044 vorbereitet (`alternativen.py vorbereiten`).

```bash
$PY spikes/SPIKE-014/durchstich.py probe-erkenner        # optional, ohne Netz und Kosten
# echt: Schlüssel wie in Schritt 2 nur für diesen Befehl laden, dann
#   $PY spikes/SPIKE-014/durchstich.py messen-erkenner
```

Gleicher Ablauf wie Stufe 2 mit kurzem Einstiegssatz, aber je Erkenner (whisper-base, Parakeet v3, Parakeet deutsch).
Jede Äußerung läuft durch alle drei Erkenner direkt nacheinander; das Sprachmodell bekommt den jeweils erkannten
Text. 3 × 20 Anfragen plus eine zum Aufwärmen, erwartete Kosten ≈ 0,02 USD (Grenze 1 USD). Ergebnis:
`docs/spikes/SPIKE-045-messung.md/.csv/-kosten.csv`. Möglichst ohne laufende VM messen.

## Ergebnisse
- `docs/spikes/SPIKE-014-messung.md` und `.csv`: Messwerte je Variante und Nachlauf
- `docs/spikes/SPIKE-014-kosten.csv`: Kostenprotokoll
- `docs/spikes/SPIKE-014-echo.md`: Echo-Test

Die Aufnahmen bleiben unter `~/.local/share/jarvis-dev/` und werden nie eingecheckt.
