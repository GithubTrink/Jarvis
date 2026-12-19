# SPIKE-112 – Tags im selben Dialogaufruf, Messung mit echtem Modell (claude-haiku-5-5)

- Lauf: 2026-12-19 13:49 · Modell claude-haiku-5-5 (Ebene ebene_1) · Adapter: AnthropicAdapter (Produkt)
- 24 synthetische Wortwechsel, je einmal ohne (A) und mit Tags (B), Reihenfolge wechselnd; je Variante ein Aufwärmaufruf, der nicht zählt. Tag-Vorrat: 30 Tags; 18 Wortwechsel mit Vorratsthema, 6 ohne.
- Kosten dieses Laufs: 0.0140 USD in 53 Aufrufen · alle Läufe: 0.0140 USD (`SPIKE-112-kosten.csv`) · Grenze 0.2 USD
- Schwellen sind Arbeitsannahmen dieses Spikes (das Ticket nennt keine Zahlen); der PO entscheidet.

## Übersicht

| Kriterium | Messwert | Urteil |
|---|---|---|
| Zusatzlatenz erster Satz (paarweiser Median) | -0.078 s ≤ 0.15 s | **erfüllt** |
| Zusatzkosten je Anfrage | 0.000059 USD (24 %) ≤ 0.0003 USD | **erfüllt** |
| Treffer erwarteter Vorratstag | 17/18 = 94 % ≥ 80 % | **erfüllt** |
| Anteil Vorratstags an allen Tags | 24/35 = 69 % ≥ 70 % | **nicht erfüllt** |
| Quote gültiger meta.tags | 22/24 = 92 % ≥ 95 % | **nicht erfüllt** |
| Rückfall liefert Tags, Antwort bleibt gültig | Rückfall 2/2; gültige Antworten im 1. Versuch A 23/24, B 22/24 | **nicht erfüllt** |

## 1. Latenz (Sekunden ab Anfrage, Median / P90)

| Zeitpunkt | A ohne Tags | B mit Tags | Differenz (Median, paarweise) |
|---|---|---|---|
| erstes Token | 0.529 / 0.636 | 0.471 / 0.609 | -0.048 |
| **erster Satz** | 0.681 / 0.786 | 0.640 / 0.740 | -0.078 |
| Ende Sprechtext | 0.724 / 0.821 | 0.658 / 0.794 | -0.074 |
| Ende Antwort | 2.004 / 3.198 | 2.110 / 3.794 | 0.011 |

Erwartung: Tags stehen hinter Sprechtext und Anzeige. Der erste Satz bleibt unberührt; nur das Ende der Antwort wächst um die Zeit für rund 25 Token.

## 2. Kosten je Anfrage

| | A ohne Tags | B mit Tags | Differenz |
|---|---|---|---|
| Kosten (Mittel) | 0.000250 USD | 0.000309 USD | 0.000059 USD (24 %) |
| Eingabe-Tokens (Mittel) | 102 | 109 | +7 |
| Cache lesen (Mittel) | 1460 | 2001 | +540 |
| Cache schreiben (Mittel) | 0 | 0 | +0 |
| Ausgabe-Tokens (Mittel) | 450 | 555 | +105 |

## 3. Wiederverwendung (P-6)

- Erwarteter Vorratstag kommt vor: 17 von 18 Wortwechseln mit Vorratsthema (94 %).
- Tags aus dem Vorrat an allen gültigen Tags: 24 von 35 (69 %); neue Tags: 11.
- Wortwechsel ohne Vorratsthema mit mindestens einem neuen Tag: 5 von 6 (das Modell erfindet dort ein Tag statt einen unpassenden aus dem Vorrat zu nehmen).
- Normalisierung griff bei 0 Tags, verworfen wurden 0.

## 4. Zuverlässigkeit und Rückfall

- `meta.tags` im Schema gültig: 22 von 24 (92 %).
- Lokaler Rückfall ohne Modell griff 2-mal und lieferte 2-mal mindestens einen Tag.
- Antwort gültig im 1. Versuch (Schema des Produkts, ohne tags/art): A 23 von 24, B 22 von 24. Eine Antwort wird wegen Metadaten nie neu angefordert.

## 5. Empfehlung (Entscheidung beim PO)

Nicht erfüllt: Anteil Vorratstags an allen Tags; Quote gültiger meta.tags; Rückfall liefert Tags, Antwort bleibt gültig. Prüfen, ob der Vorrat, die Regel im Prompt oder die Schwelle angepasst werden muss, bevor T1 gewählt wird; Alternative ist ein getrennter Aufruf (T2/T3).

## 6. Einzelergebnisse

| Nr | Äußerung | erwartet | A Satz s | B Satz s | A USD | B USD | Tags (roh) | Schema | Rückfall |
|---|---|---|---|---|---|---|---|---|---|
| G01 | Wie richte ich einen Cronjob ein, der jede Nacht um drei läuft? | cron, technik/linux | 0.652 | 0.576 | 0.000209 | 0.000212 | ["cron", "technik/linux"] | ok | – |
| G02 | Mein WLAN ist abends ständig langsam, woran kann das liegen? | netzwerk/wlan | 0.685 | 0.579 | 0.000276 | 0.000336 | ["netzwerk/wlan", "technik/linux"] | ok | – |
| G03 | Welche Zutaten brauche ich für eine Linsensuppe? | rezept, kochen | 0.760 | 0.681 | 0.000229 | 0.000222 | ["kochen", "rezept"] | ok | – |
| G04 | Wie sichere ich meinen Ordner Dokumente jede Woche automatisch? | backup | 0.642 | 0.712 | 0.000109 | 0.000492 | null | tags fehlen | auto |
| G05 | Meine Heizung gluckert, was kann ich tun? | haushalt/heizung | 0.668 | 0.555 | 0.000245 | 0.000453 | ["haushalt/heizung"] | ok | – |
| G06 | Wie wird das Wetter am Wochenende in Hamburg? | wetter | 0.622 | 0.635 | 0.000146 | 0.000112 | ["wetter"] | ok | – |
| G07 | Trag mir bitte am Dienstag um zehn einen Zahnarzttermin ein. | termin | 0.821 | 0.659 | 0.000105 | 0.000109 | ["termin"] | ok | – |
| G08 | Was brauche ich für Pfannkuchen auf dem Einkaufszettel? | einkaufen, rezept, kochen | 0.671 | 0.576 | 0.000158 | 0.000178 | ["kochen", "rezept", "einkaufen"] | ok | – |
| G09 | Warum wache ich nachts immer um vier Uhr auf? | gesundheit/schlaf | 0.561 | 0.619 | 0.000290 | 0.000119 | ["gesundheit/schlaf"] | ok | – |
| G10 | Wie fange ich mit Laufen an, wenn ich lange keinen Sport gemacht habe? | gesundheit/sport | 0.717 | 0.904 | 0.000103 | 0.000446 | ["gesundheit/sport", "laufen"] | ok | – |
| G11 | Wie komme ich am besten mit dem Zug von Köln nach München? | bahn, reise | 0.750 | 0.740 | 0.000163 | 0.000221 | ["bahn", "reise"] | ok | – |
| G12 | Wie oft sollte ich das Öl in meinem Auto wechseln? | auto | 0.786 | 0.772 | 0.000099 | 0.000205 | ["auto"] | ok | – |
| G13 | Wie flicke ich einen platten Fahrradreifen? | fahrrad | 0.760 | 0.641 | 0.000497 | 0.000438 | null | tags fehlen | fahrrad |
| G14 | Welche Hausmusik passt gut zu einem ruhigen Abend? | musik | 0.762 | 0.667 | 0.000109 | 0.000260 | ["musik"] | ok | – |
| G15 | Kennst du einen guten Krimi aus den Neunzigern? | film, buch | 0.624 | 0.733 | 0.000262 | 0.000135 | ["buch"] | ok | – |
| G16 | Wann ist die beste Zeit, Tomaten zu pflanzen? | garten | 0.679 | 0.599 | 0.000211 | 0.000229 | ["garten"] | ok | – |
| G17 | Kann ich ein Arbeitszimmer in der Steuererklärung ansetzen? | finanzen/steuer | 0.672 | 0.551 | 0.000354 | 0.000737 | ["finanzen/steuer"] | ok | – |
| G18 | Wie schreibe ich in Python eine Liste in eine Datei? | programmierung/python | 0.607 | 0.561 | 0.000161 | 0.000192 | ["programmierung/python"] | ok | – |
| G19 | Wie funktioniert ein Kernkraftwerk? | – | 0.705 | 0.638 | 0.000995 | 0.000355 | ["technik/kernenergie", "energie"] | ok | – |
| G20 | Was ist der Unterschied zwischen Alligator und Krokodil? | – | 0.618 | 0.658 | 0.000261 | 0.000282 | ["tiere", "wissen"] | ok | – |
| G21 | Was bedeutet das Wort Schadenfreude? | – | 0.684 | 0.574 | 0.000097 | 0.000199 | ["sprache/deutsch", "wortbedeutung"] | ok | – |
| G22 | Wie wird Schokolade hergestellt? | – | 0.849 | 0.688 | 0.000608 | 0.001156 | ["kochen", "rezept"] | ok | – |
| G23 | Warum sind Flamingos rosa? | – | 0.520 | 0.662 | 0.000209 | 0.000197 | ["tiere/vogel", "ernaehrung"] | ok | – |
| G24 | Wie lange braucht Licht von der Sonne bis zur Erde? | – | 0.754 | 0.618 | 0.000098 | 0.000119 | ["astronomie/sonne", "physik/licht"] | ok | – |
