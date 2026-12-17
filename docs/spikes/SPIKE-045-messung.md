# SPIKE-045 – Stufe 2 je Spracherkenner (echt, claude-haiku-5-5)

Lauf 2026-12-17T07:56:34 · N = 15 Äußerungen je Erkenner · Kosten gesamt 0.0143 USD · Load am Ende 4.2

Kurzer Einstiegssatz (SPIKE-041), Nachlauf 300 ms, Stille am Anfang abgeschnitten. Zeiten in s, Median / P90. „gesamt“ = Erkennung bereit + bis erster Satz + Piper erster Satz + 0.05 s Ausgabepuffer (Annahme). Wortfehler auf den Anfragen 06–20.

| Erkenner | Wortfehler | Erkennung bereit | erster Satz | Piper | gesamt | < 2 s | P90 < 2,5 s |
|---|---|---|---|---|---|---|---|
| base | 18.6 % (36/194) | 0.36 / 0.41 | 0.67 / 0.90 | 0.17 / 0.22 | 1.25 / 1.56 | 20 von 20 | ja |
| parakeet-v3 | 2.6 % (5/194) | 0.47 / 0.56 | 0.70 / 0.79 | 0.17 / 0.27 | 1.45 / 1.58 | 20 von 20 | ja |
| parakeet-de | 2.6 % (5/194) | 0.50 / 0.58 | 0.69 / 0.74 | 0.15 / 0.25 | 1.41 / 1.57 | 20 von 20 | ja |

## Erkannte Texte und erste Sätze

| Satz | Erkenner | erkannt | erster Satz |
|---|---|---|---|
| s06 | base | Was haben wir heute besprochen? | Heute liegen mir keine Gesprächsdaten vor. |
| s06 | parakeet-v3 | Was haben wir heute besprochen? | Heute liegen mir keine Gesprächsdaten vor. |
| s06 | parakeet-de | Was haben wir heute besprochen? | Heute liegen mir keine Gesprächsdaten vor. |
| s07 | base | Wie funktioniert eigentlich ein Transformer in einen Sprachmodell? | Ein Transformer verarbeitet Text über Aufmerksamkeit. |
| s07 | parakeet-v3 | Wie funktioniert eigentlich ein Transformer in einem Sprachmodell? | Ein Transformer verarbeitet Text über Aufmerksamkeit. |
| s07 | parakeet-de | Wie funktioniert eigentlich ein Transformer in einem Sprachmodell? | Ein Transformer verarbeitet Text über Aufmerksamkeit. |
| s08 | base | Erklemme Schritt für Schritt, wie ich einen Brans in Git anlege. | Ein Branch in Git legst du so an. |
| s08 | parakeet-v3 | Erklär mir Schritt für Schritt, wie ich einen Branch in Git anlege. | Einen Branch legst du mit einem Befehl an. |
| s08 | parakeet-de | Erklär mir Schritt für Schritt, wie ich einen Branch in Git anlege. | Branch in Git anlegen geht schnell. |
| s09 | base | Wie spät ist es in Tokyo, wenn es bei uns halb neuen ist? | In Tokio ist es dann 8:30 Uhr. |
| s09 | parakeet-v3 | Wie spät ist es in Tokio, wenn es bei uns halb neun ist? | Tokio ist sieben Stunden voraus. |
| s09 | parakeet-de | Wie spät ist es in Tokio, wenn es bei uns halb neun ist? | Tokio ist sieben Stunden voraus. |
| s10 | base | Was ist der Unterschied zwischen einem Pool-Request und einem Merch? | Pool-Request und Merch sind verschiedene Dinge. |
| s10 | parakeet-v3 | Was ist der Unterschied zwischen einem Pull Request und einem Merge? | Ein Pull Request ist ein Vorschlag, ein Merge führt ihn aus. |
| s10 | parakeet-de | Was ist der Unterschied zwischen einem Pull-Request und einem Merge? | Kurz gesagt: Ein Pull-Request fragt nach Zusammenführung, der Merge führt sie aus. |
| s11 | base | Fass mir bitte zusammen, was wir gestern zum Backend entschieden haben. | Dazu habe ich keine Entscheidung gespeichert. |
| s11 | parakeet-v3 | Fassen mir bitte zusammen, was wir gestern zum Backend entschieden haben. | Dazu liegt mir keine Entscheidung vor. |
| s11 | parakeet-de | Fassen wir bitte zusammen, was wir gestern zum Backend entschieden haben. | Ich habe dazu keine Entscheidung gespeichert. |
| s12 | base | Wie viel gut haben habe ich diese Monat noch über ich? | Dazu habe ich keine Kontodaten. |
| s12 | parakeet-v3 | Wie viel Guthaben habe ich diesen Monat noch übrig? | Dazu fehlen mir die Kontodaten. |
| s12 | parakeet-de | Wie viel Guthaben habe ich diesen Monat noch übrig? | Dazu fehlt mir der Zugriff. |
| s13 | base | Kannst du mir erklären, was ein Docker Container ist? | Ein Docker Container ist eine isolierte Laufzeitumgebung. |
| s13 | parakeet-v3 | Kannst du mir erklären, was ein Dockercontainer ist? | Ein Docker-Container ist eine isolierte Laufzeitumgebung. |
| s13 | parakeet-de | Kannst du mir erklären, was ein Docker-Container ist? | Ein Docker-Container ist eine isolierte Laufzeitumgebung. |
| s14 | base | Ich möchte morgen frühen 7 Uhr an die Deadline ehenat werden. | Alles klar, Erinnerung für morgen früh. |
| s14 | parakeet-v3 | Ich möchte morgen früh um sieben Uhr an die Deadline erinnert werden. | Erinnerung für morgen sieben Uhr notiert. |
| s14 | parakeet-de | Ich möchte morgen früh um sieben Uhr an die Deadline erinnert werden. | Erinnerung für morgen sieben Uhr notiert. |
| s15 | base | Welche Vor- und Nachteile hat Python gegenüber Kotlin für eine Desktop App? | Python ist schneller zu schreiben, Kotlin robuster. |
| s15 | parakeet-v3 | Welche Vor und Nachteile hat Python gegenüber Kotlin für eine Desktop App? | Python ist schneller zu schreiben, Kotlin ist robuster. |
| s15 | parakeet-de | Welche Vor- und Nachteile hat Pyth gegenüber Kotlin für eine Desktop-App? | Kurz gesagt: Python ist schneller zu schreiben, Kotlin ist robuster. |
| s16 | base | Warum sagt man Respiratory Pine, hat im Update kein Bild mehr? | Das ist mir nicht bekannt. |
| s16 | parakeet-v3 | Warum zeigt mein Raspberry Pi nach dem Update kein Bild mehr? | Dafür brauche ich noch ein paar Details. |
| s16 | parakeet-de | Warum zeigt mein Raspberry Pi nach dem Update kein Bild mehr? | Dafür brauche ich ein paar Details. |
| s17 | base | Lasst uns über die Architektur der Anzeige reden. | Gern, welcher Teil der Anzeige interessiert dich? |
| s17 | parakeet-v3 | Lass uns über die Architektur der Anzeige reden. | Gern, welche Anzeige meinst du genau? |
| s17 | parakeet-de | Lass uns über die Architektur der Anzeige reden. | Gern, welche Teile der Anzeige meinst du? |
| s18 | base | Wir rechnen nicht 23 Prozent von 480 aus. | Stimmt, das war nicht sinnvoll. |
| s18 | parakeet-v3 | Wie rechne ich dreiundzwanzig Prozent von vierhundertachtzig aus? | Dreiundzwanzig Prozent von vierhundertachtzig sind 110,4. |
| s18 | parakeet-de | Wie rechne ich 23 % von vierhundertachtzig aus? | 23 Prozent von 480 sind 110,4. |
| s19 | base | Was bedeutet prompt Injection und wie schützt man sich davor? | Prompt Injection ist ein Angriff auf Sprachmodelle. |
| s19 | parakeet-v3 | Was bedeutet Prompt Injection und wie schützt man sich davor? | Prompt Injection ist ein Angriff auf Sprachmodelle. |
| s19 | parakeet-de | Was bedeutet Prompt Injection und wie schützt man sich davor? | Prompt Injection heißt, dass versteckter Text ein Sprachmodell zu fremden Befehlen verleitet. |
| s20 | base | Nein, das meinte ich nicht. Ich meinte den zweiten Punkt. | Welchen zweiten Punkt meinst du genau? |
| s20 | parakeet-v3 | Nein, das meinte ich nicht, ich meinte den zweiten Punkt. | Welchen zweiten Punkt meinst du genau? |
| s20 | parakeet-de | Nein, das meinte ich nicht, ich meinte den zweiten Punkt. | Verstanden, ich prüfe den zweiten Punkt. |
| s06 | base | Was haben wir heute besprochen? | Heute haben wir noch nichts besprochen. |
| s06 | parakeet-v3 | Was haben wir heute besprochen? | Heute liegen mir keine Gesprächsnotizen vor. |
| s06 | parakeet-de | Was haben wir heute besprochen? | Heute hatten wir noch kein Gespräch. |
| s07 | base | Wie funktioniert eigentlich ein Transformer in einen Sprachmodell? | Ein Transformer verarbeitet Text, indem er jedes Wort mit allen anderen verknüpft. |
| s07 | parakeet-v3 | Wie funktioniert eigentlich ein Transformer in einem Sprachmodell? | Ein Transformer verarbeitet Text, indem er Wörter zueinander in Beziehung setzt. |
| s07 | parakeet-de | Wie funktioniert eigentlich ein Transformer in einem Sprachmodell? | Ein Transformer verarbeitet Text über Aufmerksamkeit. |
| s08 | base | Erklemme Schritt für Schritt, wie ich einen Brans in Git anlege. | Ein neuer Branch in Git ist schnell angelegt. |
| s08 | parakeet-v3 | Erklär mir Schritt für Schritt, wie ich einen Branch in Git anlege. | Branch anlegen geht in drei Schritten. |
| s08 | parakeet-de | Erklär mir Schritt für Schritt, wie ich einen Branch in Git anlege. | Ein Branch legst du mit einem Befehl an. |
| s10 | base | Was ist der Unterschied zwischen einem Pool-Request und einem Merch? | Pull Request und Merge sind verschiedene Schritte. |
| s10 | parakeet-v3 | Was ist der Unterschied zwischen einem Pull Request und einem Merge? | Ein Pull Request ist ein Vorschlag, ein Merge ist die Umsetzung. |
| s10 | parakeet-de | Was ist der Unterschied zwischen einem Pull-Request und einem Merge? | Kurz gesagt: Pull-Request ist der Vorschlag, Merge ist das Übernehmen. |
| s13 | base | Kannst du mir erklären, was ein Docker Container ist? | Ein Docker Container ist eine isolierte Laufzeitumgebung. |
| s13 | parakeet-v3 | Kannst du mir erklären, was ein Dockercontainer ist? | Ein Docker-Container ist eine isolierte Laufzeitumgebung. |
| s13 | parakeet-de | Kannst du mir erklären, was ein Docker-Container ist? | Ein Docker-Container ist ein isoliertes Laufzeitpaket. |
