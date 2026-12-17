# SPIKE-044 – Alternativen zur Spracherkennung: Messung

Aufnahmen: 20 · fehlen: 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50 · Load am Ende 8.7 (Zeiten nur innerhalb dieses Laufs vergleichen)

Wortfehler ohne Zahlensätze. Warten = Sprechende bis fertiger Text (inkl. 0,1 s bis die VAD die Pause meldet).
Lange Äußerungen: je zwei Fragen mit 0,25 s Pause verbunden.

| Variante | WER einzeln | ohne Steuerwort-Abgleich | Begriffe | WER Befehle | WER lang | Warten Median | Warten P90 | Warten lang Median |
|---|---|---|---|---|---|---|---|---|
| whisper-base (heute) | 16.8 % (21/125) | 16.8 % (21/125) | 10/14 | 22.2 % (2/9) | 17.7 % (28/158) | 0.41 | 0.46 | 0.61 |
| Parakeet TDT deutsch (primeLine) | 2.4 % (3/125) | 4.0 % (5/125) | 13/14 | 0.0 % (0/9) | 2.5 % (4/158) | 0.61 | 0.69 | 0.70 |
| Parakeet TDT v3 mehrsprachig | 2.4 % (3/125) | 3.2 % (4/125) | 13/14 | 0.0 % (0/9) | 1.3 % (2/158) | 0.58 | 0.71 | 0.69 |
| Whisper-turbo deutsch, 5-s-Fenster | 4.0 % (5/125) | 4.8 % (6/125) | 14/14 | 33.3 % (3/9) | 5.1 % (8/158) | 1.80 | 2.02 | 3.21 |

## Abweichungen whisper-base (heute)

| Fall | Fehler | erkannt |
|---|---|---|
| 05 | 2/3 | der klärt das ausführlicher |
| 07 | 1/8 | Wie funktioniert eigentlich ein Transformer in einen Sprachmodell? |
| 08 | 3/12 | Erklemme Schritt für Schritt, wie ich einen Brans in Git anlege. |
| 10 | 2/11 | Was ist der Unterschied zwischen einem Pool-Request und einem Merch? |
| 11 | 1/11 | Fass mir bitte zusammen, was wir gestern zum Backend entschieden haben. |
| 12 | 5/9 | Wie viel gut haben habe ich diese Monat noch über ich? |
| 16 | 6/11 | Warum sagt man Respiratory Pine, hat im Update kein Bild mehr? |
| 17 | 1/8 | Lasst uns über die Architektur der Anzeige reden. |
| 08+10 | 4/23 | Erkleime Schritt für Schritt, wie ich einen Branch in Git anlege. Was ist der Unterschied zwischen einem Pool-Request und einem Merch? |
| 11+12 | 15/20 | Fast wir mir bitte zusammen, was wir gestern zum Backend entschieden haben. Wie viel gut haben habe ich diese Monat noch übrig? Wie viel gut haben habe ich diese Monat noch übrig? |
| 16+17 | 4/19 | Warum zeigt man Respiratory Pi nach dem Update kein Bild mehr? Lasst uns über die Architektur der Anzeiger reden. |
| 07+16 | 3/19 | Wie funktioniert eigentlich ein Transformer in allen Sprachmodellen? Warum zeigt man Raspberry Pi nach dem Update kein Bild mehr? |
| 10+15 | 2/23 | Was ist der Unterschied zwischen einem Pool-Request und einem Merch? Welche Vor- und Nachteile hat Python gegenüber Kotlin für eine Desktop App? |

## Abweichungen Parakeet TDT deutsch (primeLine)

| Fall | Fehler | erkannt |
|---|---|---|
| 11 | 2/11 | Fassen wir bitte zusammen, was wir gestern zum Backend entschieden haben. |
| 15 | 1/12 | Welche Vor- und Nachteile hat Pyth gegenüber Kotlin für eine Desktop-App? |
| 11+12 | 1/20 | Fassen mir bitte zusammen, was wir gestern zum Backend entschieden haben. Wie viel Guthaben habe ich diesen Monat noch übrig? |
| 13+15 | 1/21 | Kannst du mir erklären, was ein Docker-Container ist? Welche Vor- und Nachteile hat Pyth gegenüber Kotlin für eine Desktop-App? |
| 07+16 | 1/19 | Wie funktioniert eigentlich ein Transformer in einem Sprachmodell? Warum zeigt man Raspberry Pi nach dem Update kein Bild mehr? |
| 10+15 | 1/23 | Was ist der Unterschied zwischen einem Pull-Request und einem Merge? Welche Vor- und Nachteile hat Pyth gegenüber Kotlin für eine Desktop-App? |

## Abweichungen Parakeet TDT v3 mehrsprachig

| Fall | Fehler | erkannt |
|---|---|---|
| 11 | 1/11 | Fassen mir bitte zusammen, was wir gestern zum Backend entschieden haben. |
| 13 | 2/9 | Kannst du mir erklären, was ein Dockercontainer ist? |
| 11+12 | 2/20 | Fassen wir bitte zusammen, was wir gestern zum Backend entschieden haben. Wie viel Guthaben habe ich diesen Monat noch übrig? |

## Abweichungen Whisper-turbo deutsch, 5-s-Fenster

| Fall | Fehler | erkannt |
|---|---|---|
| 02 | 1/1 | stopp stopp |
| 04 | 1/1 | mute mute |
| 05 | 1/3 | erklärt das ausführlicher |
| 11 | 1/11 | Passt mir bitte zusammen, was wir gestern zum Backend entschieden haben. |
| 16 | 1/11 | Warum zeigt man Raspberry Pi nach dem Update kein Bild mehr? |
| 11+12 | 6/20 | Fass mir bitte zusammen, was wir gestern zum Backend entschieden haben. Wie viel Guthaben habe ich diesen Monat noch übrig? Wie viel Guthaben habe ich |
| 16+17 | 1/19 | Warum zeigt man Raspberry Pi nach dem Update kein Bild mehr? Lass uns über die Architektur der Anzeige reden. |
| 07+16 | 1/19 | Wie funktioniert eigentlich ein Transformer in einem Sprachmodell? Warum zeigt man Raspberry Pi nach dem Update kein Bild mehr? |
