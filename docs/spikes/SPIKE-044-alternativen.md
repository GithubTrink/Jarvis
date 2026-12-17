# SPIKE-044 – Alternativen zur Spracherkennung: Messung

Aufnahmen: 50 · fehlen: keine · Load am Ende 13.6 (Zeiten nur innerhalb dieses Laufs vergleichen)

Wortfehler ohne Zahlensätze. Warten = Sprechende bis fertiger Text (inkl. 0,1 s bis die VAD die Pause meldet).
Lange Äußerungen: je zwei Fragen mit 0,25 s Pause verbunden.

| Variante | WER einzeln | ohne Steuerwort-Abgleich | Begriffe | WER Befehle | WER lang | Warten Median | Warten P90 | Warten lang Median |
|---|---|---|---|---|---|---|---|---|
| whisper-base (heute) | 21.1 % (78/369) | 21.1 % (78/369) | 17/33 | 25.0 % (5/20) | 21.1 % (45/213) | 0.59 | 0.86 | 0.96 |
| Parakeet TDT deutsch (primeLine) | 4.9 % (18/369) | 5.7 % (21/369) | 27/33 | 10.0 % (2/20) | 4.7 % (10/213) | 0.81 | 0.98 | 0.91 |
| Parakeet TDT v3 mehrsprachig | 4.1 % (15/369) | 4.6 % (17/369) | 26/33 | 0.0 % (0/20) | 4.7 % (10/213) | 0.78 | 0.95 | 0.91 |
| Whisper-turbo deutsch, 5-s-Fenster | 7.6 % (28/369) | 8.1 % (30/369) | 27/33 | 20.0 % (4/20) | 6.1 % (13/213) | 2.71 | 3.13 | 4.55 |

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
| 23 | 1/3 | skräumen mal runter |
| 25 | 2/3 | noch mal von vorne |
| 26 | 2/11 | Was ist ein Mötzkonflikt und wie löse ich ihn auf? |
| 27 | 1/11 | Wie installiere ich ein Paket mit Pip in einer Bittuellen Umgebung? |
| 28 | 1/9 | Warum bricht mein Gradle-Bills mit einem Fehler ab? |
| 29 | 5/10 | Erklemmen den Unterschied zwischen Alms Red und Alm Prozess. |
| 30 | 2/10 | Welche Einstellungen im Sleiser helfen gegen Fedenz zwischen den Teilen? |
| 31 | 5/9 | Wie leh es sich mit dem Arduino eine Temperatur aus? |
| 32 | 1/6 | Was macht eigentlich eine reverse proxy? |
| 33 | 1/9 | Kannst du mir kurz erklären, wofür man KÜBANETES braucht? |
| 35 | 4/8 | Ich verstehe die Fehlambellung 0, pro unter Exception nicht. |
| 36 | 3/8 | Welche Vorteil hat SQLite gegenüber einer einfachen Texte teil? |
| 37 | 2/12 | Märkt hier bitte, dass ich Antworten lieber kurz und mit Beispiel mag. |
| 39 | 2/9 | Zeigt mir das bitte noch einmal auf der Handzeuge. |
| 40 | 4/8 | Wie schreibe ich an Junetist mit Peitest. |
| 41 | 1/8 | Was ist der Unterschied zwischen Rest und Kraftquell? |
| 42 | 2/11 | Warum ist man Laptops so langsam, wenn die virtuelle Maschine läuft? |
| 43 | 1/12 | Liff mir eine höfliche Absage für das Treffen am Freitag zu formulieren. |
| 44 | 3/7 | W funktioniert promm-caching bei Sprachmodellen. |
| 45 | 5/10 | Erklemmen einfach in Worten, was die Gabitsch-Kollektion macht. |
| 49 | 8/28 | Ich habe im meinem Android-Projekt das Problem, dass sie nach dem Drehendes Bild des Bildschirms die eingegebenden Daten verliert. Woran liegt das und wie behäbig es? |
| 50 | 1/23 | Lass uns heute Abend Schritt für Schritt durchgehen, wie ich die Anzeige für Jarvis aufbauen, angefangen beim Fenster bis zur Ausgabe der Antworten. |
| 08+10 | 4/23 | Erkleime Schritt für Schritt, wie ich einen Branch in Git anlege. Was ist der Unterschied zwischen einem Pool-Request und einem Merch? |
| 11+12 | 15/20 | Fast wir mir bitte zusammen, was wir gestern zum Backend entschieden haben. Wie viel gut haben habe ich diese Monat noch übrig? Wie viel gut haben habe ich diese Monat noch übrig? |
| 16+17 | 4/19 | Warum zeigt man Respiratory Pi nach dem Update kein Bild mehr? Lasst uns über die Architektur der Anzeiger reden. |
| 07+16 | 3/19 | Wie funktioniert eigentlich ein Transformer in allen Sprachmodellen? Warum zeigt man Raspberry Pi nach dem Update kein Bild mehr? |
| 10+15 | 2/23 | Was ist der Unterschied zwischen einem Pool-Request und einem Merch? Welche Vor- und Nachteile hat Python gegenüber Kotlin für eine Desktop App? |
| 26+27 | 5/22 | Was ist ein Möldsch konflikt und wie löse ich ihn auf? Wie installiere ich ein Paket mit Pip in einer Bithöhe nun Gebunk? |
| 30+35 | 6/18 | Welche Einstellungen im Sleiser helfen gegen Fedenz zwischen den Teilen? Ich verstehe die Fehlambellung 0, pro Inter-Exception nicht. |
| 40+44 | 6/15 | Wie schreibe ich an Unity Test mit Pay Test. Wie funktioniert eigentlich Prom Caching bei Sprachmodell? |

## Abweichungen Parakeet TDT deutsch (primeLine)

| Fall | Fehler | erkannt |
|---|---|---|
| 11 | 2/11 | Fassen wir bitte zusammen, was wir gestern zum Backend entschieden haben. |
| 15 | 1/12 | Welche Vor- und Nachteile hat Pyth gegenüber Kotlin für eine Desktop-App? |
| 25 | 2/3 | noch mal von vorne |
| 26 | 2/11 | Was ist ein Merch-Konflikt und wie löse ich ihn auf? |
| 28 | 1/9 | Warum bricht mein Graddle-Build mit einem Fehler ab? |
| 29 | 2/10 | Erklären wir den Unterschied zwischen einem Thread und einem Prozess? |
| 32 | 1/6 | Was macht eigentlich eine Reverse-Proxy? |
| 39 | 1/9 | Zeigt mir das bitte noch einmal auf der Anzeige. |
| 40 | 4/8 | Wie schreibe ich einen Unitest mit Py-Test? |
| 44 | 2/7 | Wie funktioniert eigentlich Promptcaching bei Sprachmodellen? |
| 11+12 | 1/20 | Fassen mir bitte zusammen, was wir gestern zum Backend entschieden haben. Wie viel Guthaben habe ich diesen Monat noch übrig? |
| 13+15 | 1/21 | Kannst du mir erklären, was ein Docker-Container ist? Welche Vor- und Nachteile hat Pyth gegenüber Kotlin für eine Desktop-App? |
| 07+16 | 1/19 | Wie funktioniert eigentlich ein Transformer in einem Sprachmodell? Warum zeigt man Raspberry Pi nach dem Update kein Bild mehr? |
| 10+15 | 1/23 | Was ist der Unterschied zwischen einem Pull-Request und einem Merge? Welche Vor- und Nachteile hat Pyth gegenüber Kotlin für eine Desktop-App? |
| 26+27 | 2/22 | Was ist ein Merch-Konflikt und wie löse ich ihn auf? Wie installiere ich ein Paket mit Pip in einer virtuellen Umgebung? |
| 40+44 | 4/15 | Wie schreibe ich einen Unitest mit Py-Test? Wie funktioniert eigentlich Prompt-Caching bei Sprachmodellen? |

## Abweichungen Parakeet TDT v3 mehrsprachig

| Fall | Fehler | erkannt |
|---|---|---|
| 11 | 1/11 | Fassen mir bitte zusammen, was wir gestern zum Backend entschieden haben. |
| 13 | 2/9 | Kannst du mir erklären, was ein Dockercontainer ist? |
| 26 | 2/11 | Was ist ein Merchekonflikt und wie löse ich ihn auf? |
| 28 | 1/9 | Warum bricht mein Gradle Bild mit einem Fehler ab? |
| 32 | 1/6 | Was macht eigentlich eine Reverse Proxy? |
| 36 | 2/8 | Welche Vorteile hat Esq Lite gegenüber einer einfachen Textdatei? |
| 40 | 4/8 | Wie schreibe ich einen Unitest mit Py-Test? |
| 44 | 2/7 | Wie funktioniert eigentlich Promptcaching bei Sprachmodellen? |
| 11+12 | 2/20 | Fassen wir bitte zusammen, was wir gestern zum Backend entschieden haben. Wie viel Guthaben habe ich diesen Monat noch übrig? |
| 26+27 | 2/22 | Was ist ein Merchekonflikt und wie löse ich ihn auf? Wie installiere ich ein Paket mit Pip in einer virtuellen Umgebung? |
| 40+44 | 6/15 | Wie schreibe ich einen Unitest mit Py-Test? Wie funktioniert eigentlich Promptcaching bei Sprachmodellen? |

## Abweichungen Whisper-turbo deutsch, 5-s-Fenster

| Fall | Fehler | erkannt |
|---|---|---|
| 02 | 1/1 | stopp stopp |
| 04 | 1/1 | mute mute |
| 05 | 1/3 | erklärt das ausführlicher |
| 11 | 1/11 | Passt mir bitte zusammen, was wir gestern zum Backend entschieden haben. |
| 16 | 1/11 | Warum zeigt man Raspberry Pi nach dem Update kein Bild mehr? |
| 21 | 1/1 | zurück zurück |
| 26 | 2/11 | Was ist ein Merch-Konflikt und wie löse ich ihn auf? |
| 28 | 3/9 | Darum bricht mein Grettlebills mit einem Fehler ab. |
| 32 | 1/6 | Was macht eigentlich eine Reverse Proxy? |
| 33 | 1/9 | Kannst du mir kurz erklären, wofür man Kybernetis braucht? |
| 35 | 1/8 | Ich verstehe die Fehlanmeldung Null-Pointer-Exception nicht |
| 39 | 2/9 | Zeigt mir das bitte noch einmal auf der Anzeuge. |
| 40 | 4/8 | Wie schraube ich ein Unitist mit PyTest? |
| 41 | 2/8 | Was ist der Unterschied zwischen Rest und Graph QL? |
| 44 | 3/7 | Wie funktioniert eigentlich Promcaching bei Sprachmodell? |
| 49 | 3/28 | Ich habe in meinem Android-Projekt das Problem, dass die App nach dem Drehen des Bildschirms die eingegebenen Daten verliert. Woran liegt das und wie behäbig ist? |
| 11+12 | 6/20 | Fass mir bitte zusammen, was wir gestern zum Backend entschieden haben. Wie viel Guthaben habe ich diesen Monat noch übrig? Wie viel Guthaben habe ich |
| 16+17 | 1/19 | Warum zeigt man Raspberry Pi nach dem Update kein Bild mehr? Lass uns über die Architektur der Anzeige reden. |
| 07+16 | 1/19 | Wie funktioniert eigentlich ein Transformer in einem Sprachmodell? Warum zeigt man Raspberry Pi nach dem Update kein Bild mehr? |
| 26+27 | 1/22 | Was ist ein Merge-Konflikt und wie löse ich ihn auf? Wie installiere ich ein Paket mit Pip in einer virtuellen Umgebung? |
| 40+44 | 4/15 | Wie schreibe ich einen Unitist mit PyTest? Wie funktioniert eigentlich Promcaching bei Sprachmodellen? |
