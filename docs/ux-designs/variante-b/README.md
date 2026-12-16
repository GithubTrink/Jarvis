# Variante B – „Leseraum“

Mockup: [index.html](index.html) (Fenster 1280×800; Szenen oben umschaltbar, auch per Adresse, z. B. `index.html#schritte`).

## Leitidee

Die Anzeige ist eine ruhige Lese-Seite wie ein gut gesetztes Dokument: eine zentrierte Textspalte in Serifenschrift, darüber die schlichte, große Statusleiste – nichts lenkt vom Inhalt ab. Jarvis' gesprochener Satz steht als „Gesagt“-Vorspann über der Langfassung, damit Hören und Lesen zusammenpassen.

## Passt zu

P1 Creator in der typischen Stufe-1-Nutzung: Wissensfragen, Code, Tabellen, Anleitungen zum Nachlesen am Schreibtisch – auch über lange Zeit am Tag.

## Aufbau

| Bereich | Inhalt |
|---|---|
| Statusleiste (84 px) | links Zustand (30 px) mit Punkt, rechts Modus, Heute, Monat, Rest mit dünnem Verbrauchsbalken; „offline“ bei Bedarf; bei Mute wird die ganze Leiste weinrot |
| Hinweiszeilen | volle Breite unter der Statusleiste: Debug (erkannter Text), Offline, 80 %-Warnung, Guthaben aufgebraucht |
| Lesespalte (max. 780 px) | „Gesagt“-Vorspann, dann Langfassung; Schrittansicht als Checkliste (erledigt = Haken und durchgestrichen, aktueller aufgeklappt mit blauer Kante); Gespräch als mitlaufende Stichpunkte; Hilfe zweispaltig |
| Positionsmarke unten rechts | „Abschnitt 2 von 5 · weiter runter“ bzw. „Schritt 3 von 5“ – hilft beim Scrollen per Sprache |
| Leer / Laden | „Ich höre zu.“ mit Datum und Uhrzeit; Laden mit ruhig atmenden Platzhalterzeilen |
| Verlauf | eigenes rahmenloses Fenster rechts, Zusammenfassung oben, Wortlaut nach Uhrzeit |

## Stärken

- Beste Lesbarkeit für lange Antworten, Code und Tabellen; volle Breite für breite Inhalte möglich.
- Ruhig über Stunden; Pulsieren ist eine sanfte Tönung des ganzen Hintergrunds.
- Passt direkt zur späteren dreigeteilten Arbeitsansicht (Stufe 2, ANZ-06): links Zeilennummern, Mitte Spalte, rechts Befehle.
- Geringster Aufwand, Markdown wird von Qt nativ dargestellt.

## Schwächen

- Wenig „Iron Man“: wirkt eher wie ein guter Reader als wie ein Assistent mit Präsenz.
- Zustand nur in der Statusleiste – aus dem Augenwinkel schwächer erkennbar als in A (Ring) oder C (Farbband).
- Lange Antworten brauchen Scrollen („weiter runter“).

## Barrierefreiheit und Lesbarkeit auf Distanz

- Kontrast (WCAG 2.2 AA erfüllt): Text 14,7:1, gedämpft 7,3:1, Blau 8,8:1, Rot 7,8:1 auf `#16181c`; Text auf Pulsspitze 10,9:1.
- Schrift: Status 26–30 px, Fließtext 22 px bei Zeilenhöhe 1,6, Überschriften 25–34 px; Spaltenbreite ~65 Zeichen. Für 0,7–1,5 m ausgelegt.
- Zustand nie nur über Farbe: immer Text; Mute zusätzlich als ganze Leistenfarbe und Ring-Symbol statt Punkt.
- Erledigte Schritte: Haken und Durchstreichung (nicht nur Farbe); aktueller Schritt: Füllung, Kante und Wort „JETZT“.
- Pulsieren: Wechsel höchstens alle 450 ms (≤ 2,2/s), weicher Übergang, geringe Leuchtdichteänderung; bei „Bewegung reduzieren“ statische Tönung.
- Lesespalte, Verlauf und Schritte per Tastatur fokussierbar; Fokusrahmen Bernstein.

## Aufwand in PySide6: gering

- QWidgets reichen: `QLabel`-Statusleiste, `QTextBrowser` mit `setMarkdown()` und CSS-Teilmenge für die Spalte, eigenes Fenster (`Qt.FramelessWindowHint`) für den Verlauf.
- Puls: `QVariantAnimation` auf die Hintergrundfarbe (Palette), gedrosselt auf ≤ 3 Wechsel/s.
- Schriften: Systemschriften (Noto Serif/Sans, DejaVu Mono) – keine eingebetteten Webfonts nötig.

## Abgedeckte Anforderungen

SWR-UI-001, SWR-UI-002, SWR-UI-003, SWR-UI-004, SWR-UI-005, SWR-UI-006, SWR-UI-007 (Wortlaut der Frage erscheint nur im Debugmodus), SWR-CORE-006, SWR-CORE-008, SWR-CORE-010, SWR-CORE-011, SWR-CORE-016.

## Zustände im Mockup

Normal, Leer, Arbeiten (= Laden), Sprechen, Mute, Schrittansicht, Gespräch, Verlauf, Hilfe, Debug, Offline (= Fehler), Guthaben-Warnung, Guthaben-Stopp (= keine Berechtigung für Modellaufrufe). Alle Schalter kombinierbar.
