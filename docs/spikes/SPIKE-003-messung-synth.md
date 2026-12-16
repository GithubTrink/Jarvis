# SPIKE-003 – Messung (synth)

Erzeugt von `spikes/SPIKE-003/messung.py` am 2026-12-16 17:28 · 20 Sätze je Variante · Wiederholungen je Satz: 1 · Latenz = Satzende bis Text (Vosk: simuliertes Streaming) · Rohdaten: `SPIKE-003-messung-synth.csv`

| Variante | N | Latenz Median s | Latenz P90 s | Latenz max s | WER % | Befehle richtig | Fachbegriffe | CPU Kerne | RAM MB | Laden s |
|---|---|---|---|---|---|---|---|---|---|---|
| whisper-base | 20 | 1.31 | 1.40 | 3.91 | 23.4 | 1/5 | 4/14 | 4.1 | 432 | 1.88 |
| whisper-base+prompt | 20 | 1.36 | 1.46 | 1.56 | 22.2 | 3/5 | 4/14 | 4.1 | 276 | 1.26 |
| whisper-small | 20 | 3.92 | 4.16 | 9.15 | 16.5 | 2/5 | 7/14 | 4.0 | 779 | 2.39 |
| whisper-small+prompt | 20 | 3.84 | 4.12 | 4.16 | 11.4 | 5/5 | 6/14 | 4.0 | 722 | 2.06 |
| vosk-klein | 20 | 0.05 | 0.08 | 0.09 | 20.3 | 1/5 | 6/14 | 1.0 | 251 | 1.08 |

## Einzelwerte

### whisper-base

| satz | latenz_s | fehler | woerter | begriffe_ok | erkannt |
|---|---|---|---|---|---|
| 01 | 1.458 | 3 | 2 | 0 | Ihr habt es weiter. |
| 02 | 3.907 | 1 | 1 | 0 | Schtape. |
| 03 | 1.31 | 0 | 2 | 0 | Bitte kürzer. |
| 04 | 1.126 | 1 | 1 | 0 | Notte. |
| 05 | 1.177 | 2 | 3 | 0 | Erkleiders ausführlicher. |
| 06 | 1.35 | 0 | 5 | 0 | Was haben wir heute besprochen? |
| 07 | 1.292 | 0 | 8 | 1 | Wie funktioniert eigentlich ein Transformer in einem Sprachmodell? |
| 08 | 1.244 | 4 | 12 | 1 | Erklebe mir Schritt für Schritt, wie ich ein Branche in die Anlege. |
| 09 | 1.317 | 3 | 13 | 0 | Wie spät ist das in Tokyo, wenn es bei uns halb 9 ist? |
| 10 | 1.399 | 3 | 11 | 0 | Was ist der Unterschied zwischen einem Pull-Rekwest und eine Märge? |
| 11 | 1.28 | 2 | 11 | 0 | Fass mir bitte zusammen, was wir gestern zum Backen entschieden haben. |
| 12 | 1.268 | 2 | 9 | 0 | Wie viel gut haben habe ich diesen Monat noch übrig. |
| 13 | 1.403 | 2 | 9 | 0 | Kannst du mir erklären, was ein Ducke-Kontaler ist? |
| 14 | 1.391 | 2 | 12 | 0 | Ich möchte morgen früh um 7 Uhr an die Därtleinie erinnert werden. |
| 15 | 1.346 | 2 | 12 | 1 | Welche Vor- und Nachteile hat Püthun gegenüber Kotlin für eine Desktop ab? |
| 16 | 1.301 | 4 | 11 | 1 | Warum zeigt man Rastberri Pien auf dem Update kein Bild mehr? |
| 17 | 1.24 | 1 | 8 | 0 | Lasst uns über die Architektur der Anzeige reden. |
| 18 | 1.231 | 4 | 8 | 0 | Wie rechnet ich 23% von 480 aus? |
| 19 | 1.349 | 1 | 10 | 0 | Was bedeutet Prompt-Innektion und wie schützt man sich davor? |
| 20 | 1.337 | 0 | 10 | 0 | Nein, das meinte ich nicht, ich meinte den zweiten Punkt. |

### whisper-base+prompt

| satz | latenz_s | fehler | woerter | begriffe_ok | erkannt |
|---|---|---|---|---|---|
| 01 | 1.264 | 3 | 2 | 0 | Je habe es weiter. |
| 02 | 1.094 | 0 | 1 | 0 | Stopp. |
| 03 | 1.208 | 0 | 2 | 0 | Bitte kürzer. |
| 04 | 1.168 | 0 | 1 | 0 | Mute. |
| 05 | 1.319 | 2 | 3 | 0 | Erkleiders ausführlicher. |
| 06 | 1.236 | 0 | 5 | 0 | Was haben wir heute besprochen? |
| 07 | 1.424 | 0 | 8 | 1 | Wie funktioniert eigentlich ein Transformer in einem Sprachmodell? |
| 08 | 1.464 | 6 | 12 | 0 | Erklehm ich Schritt für Schritt, wie ich ein Braschen geht anlege. |
| 09 | 1.283 | 2 | 13 | 0 | Wie spät ist das in Tokyo, wenn es bei uns halb neun ist? |
| 10 | 1.385 | 3 | 11 | 0 | Was ist der Unterschied zwischen einem Pull-Rekwest und eine Märge? |
| 11 | 1.562 | 1 | 11 | 1 | Fass mir bitte zusammen, was wir gestern zum Backend entschieden haben. |
| 12 | 1.384 | 2 | 9 | 0 | Wie viel gut haben habe ich diesen Monat noch übrig? |
| 13 | 1.347 | 2 | 9 | 0 | Kannst du mir erklären, was ein Ducke-Kontaler ist? |
| 14 | 1.458 | 2 | 12 | 0 | Ich möchte morgen früh um 7 Uhr an die Därtleinie erinnert werden. |
| 15 | 1.342 | 2 | 12 | 1 | Welche Vor- und Nachteile hat Pühtun gegenüber Kotlin für eine Desktop ab? |
| 16 | 1.411 | 4 | 11 | 1 | Warum zeigt man Rastberri Pien auf dem Update kein Bild mehr? |
| 17 | 1.398 | 1 | 8 | 0 | Lasst uns über die Architektur der Anzeige reden. |
| 18 | 1.408 | 4 | 8 | 0 | Wie rechnet ich 23% von 480 aus? |
| 19 | 1.244 | 1 | 10 | 0 | Was bedeutet Prompt-Indektion und wie schützt man sich davor? |
| 20 | 1.374 | 0 | 10 | 0 | Nein, das meinte ich nicht, ich meinte den zweiten Punkt. |

### whisper-small

| satz | latenz_s | fehler | woerter | begriffe_ok | erkannt |
|---|---|---|---|---|---|
| 01 | 4.457 | 2 | 2 | 0 | Ja bis weiter. |
| 02 | 4.054 | 0 | 1 | 0 | Stopp! |
| 03 | 4.029 | 0 | 2 | 0 | Bitte kürzer. |
| 04 | 9.155 | 1 | 1 | 0 | Noten. |
| 05 | 3.823 | 1 | 3 | 0 | Erklär das Ausführliche. |
| 06 | 3.774 | 0 | 5 | 0 | Was haben wir heute besprochen? |
| 07 | 3.679 | 0 | 8 | 1 | Wie funktioniert eigentlich ein Transformer in einem Sprachmodell? |
| 08 | 3.888 | 4 | 12 | 1 | Erklär mir Schritt für Schritt wie ich ein Bräuchtingit anlege. |
| 09 | 4.051 | 0 | 13 | 0 | Wie spät ist es in Tokio, wenn es bei uns halb neun ist? |
| 10 | 3.84 | 2 | 11 | 1 | Was ist der Unterschied zwischen einem Pulleric Quest und einem Merge? |
| 11 | 3.913 | 0 | 11 | 1 | Fasse mir bitte zusammen, was wir gestern zum Backend entschieden haben. |
| 12 | 3.965 | 2 | 9 | 0 | Wie viel gut haben, habe ich diesen Monat noch übrig. |
| 13 | 3.931 | 2 | 9 | 0 | Kannst du mir erklären, was ein Dockekonterner ist? |
| 14 | 3.664 | 2 | 12 | 0 | Ich möchte morgen früh um 7 Uhr an die Dirtlinie erinnert werden. |
| 15 | 3.924 | 1 | 12 | 2 | Welche Vor- und Nachteile hat Python gegenüber Kotlin für eine Desktop ab? |
| 16 | 3.797 | 2 | 11 | 1 | Warum zeigt mein Rastbaripin nach dem Update kein Bild mehr? |
| 17 | 3.751 | 3 | 8 | 0 | Lasst uns über die Architektur der Anzahl gereden. |
| 18 | 3.775 | 3 | 8 | 0 | Wie rechne ich 23% von 480 aus? |
| 19 | 4.159 | 1 | 10 | 0 | Was bedeutet prompt Indektion und wie schützt man sich davor? |
| 20 | 4.008 | 0 | 10 | 0 | Nein, das meinte ich nicht. Ich meinte den zweiten Punkt. |

### whisper-small+prompt

| satz | latenz_s | fehler | woerter | begriffe_ok | erkannt |
|---|---|---|---|---|---|
| 01 | 3.592 | 0 | 2 | 0 | Jarvis weiter. |
| 02 | 3.404 | 0 | 1 | 0 | Stopp. |
| 03 | 3.708 | 0 | 2 | 0 | Bitte kürzer. |
| 04 | 3.507 | 0 | 1 | 0 | Mute. |
| 05 | 3.541 | 0 | 3 | 0 | Erklär das ausführlicher. |
| 06 | 3.561 | 0 | 5 | 0 | Was haben wir heute besprochen? |
| 07 | 3.722 | 0 | 8 | 1 | Wie funktioniert eigentlich ein Transformer in einem Sprachmodell? |
| 08 | 4.145 | 4 | 12 | 0 | Erklär mir Schritt für Schritt, wie ich ein Bräuchting geht, Anlege. |
| 09 | 3.875 | 0 | 13 | 0 | Wie spät ist es in Tokio, wenn es bei uns halb neun ist? |
| 10 | 4.125 | 2 | 11 | 1 | Was ist der Unterschied zwischen einem Pullerikwest und einem Merge? |
| 11 | 3.826 | 0 | 11 | 1 | Fasse mir bitte zusammen, was wir gestern zum Backend entschieden haben. |
| 12 | 4.089 | 2 | 9 | 0 | Wie viel gut haben, habe ich diesen Monat noch übrig. |
| 13 | 3.864 | 1 | 9 | 0 | Kannst du mir erklären, was ein docker Kontalner ist? |
| 14 | 3.775 | 2 | 12 | 0 | Ich möchte morgen früh um 7 Uhr an die Dirtlane erinnert werden. |
| 15 | 4.158 | 1 | 12 | 2 | Welche Vor- und Nachteile hat Python gegenüber Kotlin für eine Desktop ab? |
| 16 | 4.018 | 2 | 11 | 1 | Warum zeigt mein Rastbaripin nach dem Update kein Bild mehr? |
| 17 | 3.882 | 0 | 8 | 0 | Lass uns über die Architektur der Anzeige reden. |
| 18 | 3.789 | 3 | 8 | 0 | Wie rechne ich 23% von 480 aus? |
| 19 | 4.02 | 1 | 10 | 0 | Was bedeutet prompt Indektion und wie schützt man sich davor? |
| 20 | 3.909 | 0 | 10 | 0 | Nein, das meinte ich nicht, ich meinte den zweiten Punkt. |

### vosk-klein

| satz | latenz_s | fehler | woerter | begriffe_ok | erkannt |
|---|---|---|---|---|---|
| 01 | 0.066 | 3 | 2 | 0 | wir haben es weiter |
| 02 | 0.087 | 1 | 1 | 0 | shop |
| 03 | 0.091 | 0 | 2 | 0 | bitte kürzer |
| 04 | 0.067 | 1 | 1 | 0 | note |
| 05 | 0.038 | 1 | 3 | 0 | erklärt das ausführlicher |
| 06 | 0.064 | 0 | 5 | 0 | was haben wir heute besprochen |
| 07 | 0.084 | 2 | 8 | 1 | wie funktioniert eigentlich ein transformers in ansprach sprachmodell |
| 08 | 0.023 | 4 | 12 | 1 | erklär mir schritt für schritt wie ich ein branchen geht anlege |
| 09 | 0.04 | 0 | 13 | 0 | wie spät ist es in tokio wenn es bei uns halb neun ist |
| 10 | 0.031 | 4 | 11 | 0 | was ist der unterschied zwischen einem pool requests und eine merke |
| 11 | 0.044 | 2 | 11 | 1 | fast du mir bitte zusammen was wir gestern zum backend entschieden haben |
| 12 | 0.065 | 2 | 9 | 0 | wieviel guthaben habe ich diesen monat noch übrig |
| 13 | 0.038 | 1 | 9 | 0 | kannst du mir erklären was ein top container ist |
| 14 | 0.061 | 0 | 12 | 1 | ich möchte morgen früh um sieben uhr an die deadline erinnert werden |
| 15 | 0.051 | 3 | 12 | 1 | welche vor und nachteile hat python gegenüber kot lin für eine desktop ab |
| 16 | 0.049 | 4 | 11 | 1 | warum zeigt mal rast berry p nach dem update kein bild mehr |
| 17 | 0.029 | 0 | 8 | 0 | lass uns über die architektur der anzeige reden |
| 18 | 0.039 | 3 | 8 | 0 | wäre ich nicht dreiundzwanzig prozent von vierhundertachtzig aus |
| 19 | 0.042 | 1 | 10 | 0 | was bedeutet prompt injektion und wie schützt man sich davor |
| 20 | 0.022 | 0 | 10 | 0 | nein das meinte ich nicht ich meinte den zweiten punkt |
