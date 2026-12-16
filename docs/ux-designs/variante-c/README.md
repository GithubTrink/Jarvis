# Variante C – „Bühne“

Mockup: [index.html](index.html) (Fenster 1280×800; Szenen oben umschaltbar, auch per Adresse, z. B. `index.html#schritte`; in der Leiste unten Folien anklicken).

## Leitidee

Die Anzeige wird nie gescrollt: Jarvis zerlegt jede Langfassung in nummerierte Folien, von denen immer genau eine groß auf der Bühne steht – angesprochen per Sprache („Folie 3“, „weiter“, „alles zeigen“), so wie die Schrittansicht. Der Zustand ist ein farbiges Band über die volle Breite (Schiefer = zuhören, Violett = arbeiten, Blau = sprechen, gestreift Weinrot = Mute), auf hellem Papiergrund – erkennbar aus dem Augenwinkel und aus mehreren Metern.

Das ist die bewusst abweichende Variante: kein dunkles HUD, kein Scrollen, Sprache als Navigation erster Klasse.

## Passt zu

P1 Creator, wenn er nicht direkt vor dem Monitor sitzt (Werkbank, 3D-Drucker, am Rechner daneben) und die Anzeige aus 2–3 m lesen will; außerdem für Anleitungen, bei denen die Hände beschäftigt sind.

## Aufbau

| Bereich | Inhalt |
|---|---|
| Zustandsband (104 px) | Zustand 38 px fett mit Symbol, Modus-Pille, Heute, Monat, Rest-Kachel (Bernstein bei Warnung, weiß/rot bei Stopp), OFFLINE-Kachel bei Bedarf; Arbeiten zeigt einen wandernden Balken an der Unterkante |
| Meldestreifen | volle Breite in Bernstein (Offline, 80 %) bzw. Rot (aufgebraucht) |
| Bühne | eine Folie: große Umriss-Nummer, Rubrik, Überschrift 48 px, Inhalt 28 px. Folie 1 ist immer „Kurz gesagt“ (Kernaussage mit Markierung) |
| Leiste unten | alle Folien bzw. alle Schritte nummeriert mit Titel; aktuelle schwarz, erledigte grün mit Haken; per Maus anklickbar; daneben die passenden Sprachbefehle |
| „Alles zeigen“ | alle Folien verkleinert im Raster (Schalter „Alle Folien“) |
| Schrittansicht | aktueller Schritt füllt die Bühne, alle fünf Schritte in der Leiste |
| Leer | Umgebungsanzeige: große Uhr, Datum, „Ich höre zu.“, zuletzt besprochene Themen |
| Debug | erkannter Text als Untertitel über der Leiste |
| Verlauf | eigenes rahmenloses Fenster, Zusammenfassung oben, Wortlaut mit Uhrzeit |

## Stärken

- Lesbar aus der größten Entfernung (Inhalt 28–48 px, Zustand 38 px).
- Ein einziges Interaktionsmuster für Langfassung und Schritte: nummerierte Einheiten, per Sprache adressierbar – passt zu ANZ-05 (Nummern an allem, was man ansprechen kann).
- Zustand über Flächenfarbe sofort erfassbar; Mute ist unübersehbar.
- Kein Scrollen per Sprache nötig.

## Schwächen

- Langfassung muss in Folien zerlegt werden (Regel: je `##`-Abschnitt eine Folie, Kurz-gesagt-Folie vorne). Das braucht eine Vorgabe an das Modell bzw. Logik in der Anzeige; zu lange Abschnitte müssen geteilt oder verkleinert werden.
- Weniger Überblick: Tabelle und Code stehen nicht gleichzeitig auf dem Schirm (Abhilfe „alles zeigen“).
- Heller Grund ist im abgedunkelten Raum grell; braucht vermutlich ein dunkles Gegenstück.
- Abnahme SWR-UI-003 (alle vier Elemente gerendert) gilt dann über mehrere Folien – mit R2/PO abzustimmen.

## Barrierefreiheit und Lesbarkeit auf Distanz

- Kontrast (WCAG 2.2 AA erfüllt): Text 15,9:1, gedämpft 6,8:1, Blau 5,8:1 auf `#f5f3ee`; Weiß auf Band: Schiefer 13,4:1, Violett 8,5:1, Blau 6,4:1, Weinrot 12,0:1; Bernstein-Streifen 9,8:1, Rot-Streifen 6,5:1; Text auf Pulsspitze 13,2:1.
- Schrift: Zustand 38 px, Überschrift 48 px, Inhalt 28 px, Leiste 17–28 px – ausgelegt für bis zu 3 m.
- Zustand nie nur über Farbe: Text im Band, Mute zusätzlich gestreift; erledigt = Haken plus Farbe, aktuell = invertiert.
- Pulsieren: helle Blautönung, Wechsel höchstens alle 450 ms (≤ 2,2/s), weich; Leuchtdichte-Spanne nur 1,2:1. Bei „Bewegung reduzieren“ statisch, Arbeiten-Balken steht.
- Alle Folien- und Schrittkacheln sind echte Schaltflächen (Tab, Enter), Fokusrahmen Blau 4 px.

## Aufwand in PySide6: mittel

- QWidgets: Band als `QFrame` mit Palette je Zustand, Bühne als `QStackedWidget` mit je einem `QTextBrowser` pro Folie, Leiste aus `QPushButton`s; Verlauf als eigenes Fenster.
- Zusätzlich: Zerlegen des Markdown in Folien (nach `##`), Anpassen der Schriftgröße, wenn eine Folie nicht passt (Messung über `QTextDocument.size()`), Befehle „Folie n“, „alles zeigen“ (neue Befehle → Anforderung ergänzen, BEF/SWR-CORE-010).
- Keine aufwendigen Grafikeffekte.

## Abgedeckte Anforderungen

SWR-UI-001, SWR-UI-002, SWR-UI-003 (über Folien verteilt, siehe Schwächen), SWR-UI-004, SWR-UI-005, SWR-UI-006, SWR-UI-007, SWR-CORE-006, SWR-CORE-008, SWR-CORE-010, SWR-CORE-011, SWR-CORE-016. Vorgriff auf ANZ-05 (Nummern). Neu und noch nicht gefordert: Befehle „Folie n“ und „alles zeigen“.

## Zustände im Mockup

Normal, Leer, Arbeiten (= Laden), Sprechen, Mute, Schrittansicht, Gespräch, Verlauf, Hilfe, Debug, Offline (= Fehler), Guthaben-Warnung, Guthaben-Stopp (= keine Berechtigung für Modellaufrufe), Folienübersicht. Alle Schalter kombinierbar.
