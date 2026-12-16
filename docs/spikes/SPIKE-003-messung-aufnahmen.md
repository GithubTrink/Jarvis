# SPIKE-003 – Messung (aufnahmen)

Erzeugt von `spikes/SPIKE-003/messung.py` am 2026-12-16 17:56 · 20 Sätze je Variante · Wiederholungen je Satz: 1 · Latenz = Satzende bis Text (Vosk: simuliertes Streaming) · Rohdaten: `SPIKE-003-messung-aufnahmen.csv`

| Variante | N | Latenz Median s | Latenz P90 s | Latenz max s | WER % | Befehle richtig | Fachbegriffe | CPU Kerne | RAM MB | Laden s |
|---|---|---|---|---|---|---|---|---|---|---|
| whisper-base | 20 | 1.01 | 1.09 | 1.18 | 19.6 | 3/5 | 12/14 | 4.2 | 314 | 1.09 |
| whisper-base+prompt | 20 | 1.18 | 1.23 | 1.28 | 20.3 | 4/5 | 11/14 | 4.2 | 298 | 1.18 |
| whisper-small | 20 | 3.44 | 3.56 | 4.86 | 13.3 | 2/5 | 14/14 | 4.0 | 720 | 2.03 |
| whisper-small+prompt | 20 | 3.67 | 3.98 | 4.44 | 10.8 | 4/5 | 14/14 | 4.0 | 720 | 1.85 |
| vosk-klein | 20 | 0.03 | 0.04 | 0.08 | 20.3 | 4/5 | 6/14 | 1.0 | 258 | 1.04 |

## Einzelwerte

### whisper-base

| satz | latenz_s | fehler | woerter | begriffe_ok | erkannt |
|---|---|---|---|---|---|
| 01 | 0.941 | 2 | 2 | 0 | Job ist weiter. |
| 02 | 0.964 | 0 | 1 | 0 | Stopp. |
| 03 | 0.99 | 0 | 2 | 0 | Bitte kürzer. |
| 04 | 0.999 | 0 | 1 | 0 | Mute. |
| 05 | 1.145 | 3 | 3 | 0 | Der Klerd ist ausführlicher. |
| 06 | 1.029 | 0 | 5 | 0 | Was haben wir heute besprochen? |
| 07 | 1.07 | 0 | 8 | 1 | Wie funktioniert eigentlich ein Transformer in einem Sprachmodell? |
| 08 | 1.075 | 2 | 12 | 2 | Erklär mir Schritt für Schritt, wie ich einen Branch in Git am Läger. |
| 09 | 1.088 | 4 | 13 | 0 | Wie spät ist das im Tokyo, wenn es bei uns halb neuen ist? |
| 10 | 1.082 | 1 | 11 | 1 | Was ist der Unterschied zwischen einem Pull Request und einem Merch? |
| 11 | 1.049 | 1 | 11 | 1 | Fass mir bitte zusammen, was wir gestern zum Backend entschieden haben. |
| 12 | 1.063 | 5 | 9 | 0 | Wie viel gut haben habe ich diese Monat noch über ich. |
| 13 | 1.094 | 0 | 9 | 1 | Kannst du mir erklären, was ein Docker Container ist. |
| 14 | 1.182 | 3 | 12 | 1 | Ich möchte morgen frühen 7 Uhr an die Deadline erinnert werden. |
| 15 | 0.951 | 0 | 12 | 3 | Welche Vor- und Nachteile hat Python gegenüber Kotlin für eine Desktop App? |
| 16 | 0.944 | 3 | 11 | 1 | Warum zeigt man Respiratory Pie nach dem Update kein Bild mehr? |
| 17 | 0.937 | 1 | 8 | 0 | Lasst uns über die Architektur der Anzeige reden. |
| 18 | 0.986 | 6 | 8 | 0 | Wir rechnen 23 % von 480 aus. |
| 19 | 0.987 | 0 | 10 | 1 | Was bedeutet Prompt injection und wie schützt man sich davor? |
| 20 | 0.935 | 0 | 10 | 0 | Nein das meinte ich nicht, ich meinte den zweiten Punkt. |

### whisper-base+prompt

| satz | latenz_s | fehler | woerter | begriffe_ok | erkannt |
|---|---|---|---|---|---|
| 01 | 1.043 | 0 | 2 | 0 | Jarvis weiter. |
| 02 | 1.132 | 0 | 1 | 0 | Stopp. |
| 03 | 1.117 | 0 | 2 | 0 | Bitte kürzer. |
| 04 | 1.068 | 0 | 1 | 0 | Mute. |
| 05 | 1.207 | 2 | 3 | 0 | Der klärt das ausführlicher. |
| 06 | 1.125 | 0 | 5 | 0 | Was haben wir heute besprochen? |
| 07 | 1.179 | 0 | 8 | 1 | Wie funktioniert eigentlich ein Transformer in einem Sprachmodell? |
| 08 | 1.198 | 4 | 12 | 2 | Erklamme Schritt für Schritt, wie ich einen Branch in Git am Läger. |
| 09 | 1.152 | 4 | 13 | 0 | Wie spät ist das im Tokyo, wenn es bei uns halb neuen ist? |
| 10 | 1.22 | 2 | 11 | 0 | Was ist der Unterschied zwischen einem Pool-Request und einem Merch? |
| 11 | 1.185 | 1 | 11 | 1 | Fass mir bitte zusammen, was wir gestern zum Backend entschieden haben. |
| 12 | 1.115 | 5 | 9 | 0 | Wie viel gut haben habe ich diese Monat noch über ich? |
| 13 | 1.166 | 0 | 9 | 1 | Kannst du mir erklären, was ein Docker Container ist? |
| 14 | 1.284 | 4 | 12 | 1 | Ich möchte morgen früh mit 7 Uhr an die Deadline erhöhnen. |
| 15 | 1.262 | 0 | 12 | 3 | Welche Vor- und Nachteile hat Python gegenüber Kotlin für eine Desktop App? |
| 16 | 1.23 | 3 | 11 | 1 | Warum zeigt man Respiratory Pie nach dem Update kein Bild mehr? |
| 17 | 1.191 | 1 | 8 | 0 | Lasst uns über die Architektur der Anzeige reden. |
| 18 | 1.165 | 6 | 8 | 0 | Wir rechnen 23 % von 480 aus. |
| 19 | 1.183 | 0 | 10 | 1 | Was bedeutet Prompt injection und wie schützt man sich davor? |
| 20 | 1.176 | 0 | 10 | 0 | Nein, das meinte ich nicht. Ich meinte den zweiten Punkt. |

### whisper-small

| satz | latenz_s | fehler | woerter | begriffe_ok | erkannt |
|---|---|---|---|---|---|
| 01 | 4.86 | 2 | 2 | 0 | Ja, bis weiter. |
| 02 | 3.498 | 1 | 1 | 0 | Stop! |
| 03 | 3.07 | 0 | 2 | 0 | Bitte kürzer. |
| 04 | 3.001 | 0 | 1 | 0 | Mute! |
| 05 | 3.134 | 2 | 3 | 0 | Er klärt das ausführlicher. |
| 06 | 3.429 | 0 | 5 | 0 | Was haben wir heute besprochen? |
| 07 | 3.348 | 0 | 8 | 1 | Wie funktioniert eigentlich ein Transformer in einem Sprachmodell? |
| 08 | 3.493 | 1 | 12 | 2 | Erklär mir Schritt für Schritt wie ich ein Branch in Git anlege. |
| 09 | 3.435 | 0 | 13 | 0 | Wie spät ist es in Tokio, wenn es bei uns halb neun ist? |
| 10 | 3.456 | 0 | 11 | 2 | Was ist der Unterschied zwischen einem Pull Request und einem Merge? |
| 11 | 3.591 | 2 | 11 | 1 | Passt mit mir bitte zusammen, was wir gestern zum Backend entschieden haben. |
| 12 | 3.299 | 3 | 9 | 0 | Wie viel Gut haben habe ich diese Monat noch übrig? |
| 13 | 3.443 | 0 | 9 | 1 | Kannst du mir erklären, was ein Docker Container ist? |
| 14 | 3.459 | 1 | 12 | 1 | Ich möchte morgen früh um 7 Uhr an die Deadline erinnert werden. |
| 15 | 3.559 | 0 | 12 | 3 | Welche Vor- und Nachteile hat Python gegenüber Kotlin für eine Desktop-App? |
| 16 | 3.394 | 1 | 11 | 2 | Warum zeigt man Raspberry Pi nach dem Update kein Bild mehr? |
| 17 | 3.378 | 2 | 8 | 0 | Lasst uns über die Architektur der Anzeiger reden. |
| 18 | 3.174 | 6 | 8 | 0 | Wir rechnen 23 % von 480 aus. |
| 19 | 3.489 | 0 | 10 | 1 | Was bedeutet prompt injection und wie schützt man sich davor? |
| 20 | 3.47 | 0 | 10 | 0 | Nein, das meinte ich nicht. Ich meinte den zweiten Punkt. |

### whisper-small+prompt

| satz | latenz_s | fehler | woerter | begriffe_ok | erkannt |
|---|---|---|---|---|---|
| 01 | 3.149 | 0 | 2 | 0 | Jarvis weiter. |
| 02 | 3.273 | 0 | 1 | 0 | Stopp. |
| 03 | 3.167 | 0 | 2 | 0 | Bitte kürzer. |
| 04 | 3.513 | 0 | 1 | 0 | Mute. |
| 05 | 3.331 | 2 | 3 | 0 | Er klärt das ausführlicher. |
| 06 | 4.443 | 0 | 5 | 0 | Was haben wir heute besprochen? |
| 07 | 3.752 | 0 | 8 | 1 | Wie funktioniert eigentlich ein Transformer in einem Sprachmodell? |
| 08 | 3.979 | 1 | 12 | 2 | Erklär mir Schritt für Schritt wie ich ein Branch in Git anlege. |
| 09 | 3.916 | 0 | 13 | 0 | Wie spät ist es in Tokio, wenn es bei uns halb neun ist? |
| 10 | 3.709 | 0 | 11 | 2 | Was ist der Unterschied zwischen einem Pull Request und einem Merge? |
| 11 | 3.632 | 2 | 11 | 1 | Fasten wir bitte zusammen, was wir gestern zum Backend entschieden haben. |
| 12 | 3.598 | 3 | 9 | 0 | Wie viel Gut haben habe ich diese Monat noch übrig? |
| 13 | 3.826 | 0 | 9 | 1 | Kannst du mir erklären, was ein Docker Container ist? |
| 14 | 3.839 | 1 | 12 | 1 | Ich möchte morgen früh um 7 Uhr an die Deadline erinnert werden. |
| 15 | 3.903 | 0 | 12 | 3 | Welche Vor- und Nachteile hat Python gegenüber Kotlin für eine Desktop-App? |
| 16 | 3.607 | 0 | 11 | 2 | Warum zeigt mein Raspberry Pi nach dem Update kein Bild mehr? |
| 17 | 3.745 | 2 | 8 | 0 | Lasst uns über die Architektur der Anzeiger reden. |
| 18 | 3.284 | 6 | 8 | 0 | Wir rechnen 23 % von 480 aus. |
| 19 | 4.166 | 0 | 10 | 1 | Was bedeutet Prompt Injection und wie schützt man sich davor? |
| 20 | 3.435 | 0 | 10 | 0 | Nein, das meinte ich nicht. Ich meinte den zweiten Punkt. |

### vosk-klein

| satz | latenz_s | fehler | woerter | begriffe_ok | erkannt |
|---|---|---|---|---|---|
| 01 | 0.02 | 0 | 2 | 0 | jarvis weiter |
| 02 | 0.044 | 0 | 1 | 0 | stopp |
| 03 | 0.026 | 0 | 2 | 0 | bitte kürzer |
| 04 | 0.016 | 0 | 1 | 0 | mute |
| 05 | 0.082 | 1 | 3 | 0 | erklärt das ausführlicher |
| 06 | 0.021 | 0 | 5 | 0 | was haben wir heute besprochen |
| 07 | 0.029 | 2 | 8 | 1 | wie funktioniert eigentlich ein transformers in allen sprachmodell |
| 08 | 0.034 | 5 | 12 | 0 | erklären wir schritt für schritt wie ich einen brand in geht anleger |
| 09 | 0.026 | 2 | 13 | 0 | wie spät ist es in tokio wenn es bei uns halt neuen ist |
| 10 | 0.034 | 4 | 11 | 0 | was ist der unterschied zwischen einem polemik weist und möglich |
| 11 | 0.019 | 2 | 11 | 1 | hast du mir bitte zusammen was wir gestern zum backend entschieden haben |
| 12 | 0.035 | 1 | 9 | 0 | wie viel guthaben habe ich diese monat noch übrig |
| 13 | 0.022 | 1 | 9 | 1 | kannst du mir erklären muss ein docker container ist |
| 14 | 0.026 | 4 | 12 | 0 | ich möchte morgen früh um sieben uhr an die der kleinen er hat werden |
| 15 | 0.019 | 3 | 12 | 1 | welche vor und nachteile ableiten gegenüber colin für eine desktop app |
| 16 | 0.013 | 1 | 11 | 2 | warum zeigt man raspberry pi nach dem update kein bild mehr |
| 17 | 0.025 | 0 | 8 | 0 | lass uns über die architektur der anzeige reden |
| 18 | 0.031 | 2 | 8 | 0 | wie recht nicht dreiundzwanzig prozent von vierhundertachtzig aus |
| 19 | 0.024 | 3 | 10 | 0 | was bedeutet prompt jake schon an wie schützt man sich davor |
| 20 | 0.026 | 1 | 10 | 0 | nein das meinte ich nicht ich meinte der zweiten punkt |
