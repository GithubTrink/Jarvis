# Variante A – „Reaktor-HUD“

Mockup: [index.html](index.html) (Fenster 1280×800; Szenen oben umschaltbar, auch per Adresse, z. B. `index.html#schritte`).

## Leitidee

Jarvis hat einen sichtbaren „Kern“: Ein leuchtender Reaktor-Ring links zeigt jederzeit, was Jarvis tut (drehen = zuhören, orangefarbener Bogen = arbeiten, pulsierender Kern = sprechen, durchgestrichen = Mute). Inhalte erscheinen als HUD-Panels mit Eckmarken auf dunklem Raster – das „Iron-Man“-Bild, das die Projektidee nennt.

## Passt zu

P1 Creator, wenn das Erlebnis „persönlicher Assistent mit Präsenz“ im Vordergrund steht. Der Ring ist aus dem Augenwinkel lesbar, auch wenn der Monitor seitlich steht.

## Aufbau

| Bereich | Inhalt |
|---|---|
| Statusleiste (96 px) | Segmente mit Eckmarken: Zustand (30 px fett), Modus, Heute, Monat, Rest mit Ringanzeige; Segment „offline“ nur bei Bedarf |
| Debugzeile | gestrichelte Zeile „ERKANNT“ unter der Statusleiste, nur im Debugmodus |
| Kern (links, 330 px) | Reaktor-Ring, Zustandssatz, Thema |
| Panel (rechts) | Langfassung, Schrittansicht (Knoten-Zeitleiste), Gespräch, Hilfe (Kachelraster) |
| Leer / Laden | Ring wandert groß in die Mitte, darunter „Ich höre zu.“ bzw. „Ich arbeite …“ |
| Verlauf | eigenes rahmenloses Fenster rechts, Zusammenfassung oben, Wortlaut darunter, scrollbar |
| Meldungen | Banner im Panelbereich: Offline (Bernstein), 80 %-Warnung (Bernstein), Guthaben aufgebraucht (Rot) |

## Stärken

- Stärkstes „Jarvis“-Gefühl; der Zustand ist dreifach codiert (Ring, Farbe, Text).
- Sprechen ist doppelt sichtbar: Kern pulsiert und Hintergrund glüht blau.
- Leerzustand wirkt lebendig statt leer.

## Schwächen

- Ring-Spalte kostet 330 px Breite; lange Code-Zeilen und breite Tabellen haben weniger Platz.
- Viele Linien, Raster und Leuchteffekte – auf Dauer unruhiger als B; Gefahr, dass die Optik den Inhalt überstrahlt.
- Monospace-Großbuchstaben in Etiketten sind weniger gut lesbar (bewusst nur für kurze Etiketten).
- Höchster Umsetzungsaufwand.

## Barrierefreiheit und Lesbarkeit auf Distanz

- Kontrast (WCAG 2.2 AA erfüllt): Text 17,9:1, gedämpfter Text 9,4:1, Cyan 11,8:1, Bernstein 11,2:1, Rot 7,3:1 auf `#050b14`; Text auf maximal blauem Puls noch 7,0:1.
- Schrift: Statuswerte 30 px, Fließtext 21 px, Überschriften 22–30 px, Etiketten mindestens 14 px – für 0,7–1,5 m Sitzabstand ausgelegt, nicht für 3 m.
- Zustand nie nur über Farbe: Text in der Statusleiste plus Form des Rings (Durchstreichung bei Mute).
- Pulsieren (SWR-UI-004): Deckkraftwechsel höchstens alle 450 ms (≤ 2,2 Wechsel/s) mit 450 ms weichem Übergang; Leuchtdichte-Spanne Hintergrund ↔ Pulsspitze 1,8:1 – kein Blitz im Sinne von WCAG 2.3.1. „Bewegung reduzieren“ (bzw. Systemeinstellung) ersetzt Puls und Rotation durch eine ruhige blaue Tönung.
- Maus/Tastatur: Schritte, Verlauf-Schließen und Inhaltsflächen sind fokussierbar (sichtbarer Fokusrahmen in Bernstein); Schritte per Klick/Enter anwählbar.

## Aufwand in PySide6: hoch

- Empfohlen Qt Quick (QML): Ring als `Shape`/`Canvas` mit `RotationAnimation`, Puls über `Behavior on opacity`; Eckmarken als eigene Komponente.
- Mit QWidgets nur über eigene `paintEvent`-Widgets (QPainter) – machbar, aber aufwendig.
- Langfassung: Markdown → HTML, Anzeige in QML `Text { textFormat: Text.MarkdownText }` oder `QTextBrowser`; Tabellen- und Code-Stil im HUD-Look erfordern eigenes Stylesheet.
- Rotation/Leuchten kosten dauerhaft GPU; auf dem Laptop prüfen (Energie, Lüfter).

## Abgedeckte Anforderungen

SWR-UI-001 (rahmenlos, nur Anzeige), SWR-UI-002 (Statusleiste mit sechs Angaben), SWR-UI-003 (Überschriften, Liste, Tabelle, Code), SWR-UI-004 (Puls), SWR-UI-005 (Schrittansicht, Schritt 3 von 5), SWR-UI-006 (Verlaufsfenster), SWR-UI-007 (Debug: erkannter Text nur im Debugmodus), SWR-CORE-006 (Modus in Statusleiste), SWR-CORE-008 (Mute sichtbar), SWR-CORE-010 (Hilfe/Befehlsliste, kein Beenden), SWR-CORE-011 (Schrittbefehle in Hilfe), SWR-CORE-016 (Warnung 80 %, Stopp 100 %).

## Zustände im Mockup

Normal, Leer, Arbeiten (= Laden), Sprechen, Mute, Schrittansicht, Gespräch, Verlauf, Hilfe, Debug, Offline (= Fehler), Guthaben-Warnung, Guthaben-Stopp (= keine Berechtigung: Modellaufrufe gesperrt, Befehle gehen weiter). Alle Schalter sind kombinierbar.
