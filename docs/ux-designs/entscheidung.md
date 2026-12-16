# UX-Designauswahl – Jarvis (Anzeige, Ausbaustufe 1)

Status: gewählt          <!-- offen | gewählt | final -->
Datum der Wahl: 2026-12-16
Gewählt von: PO (Stefan Trinkert)

## Varianten

| Variante | Leitidee | Stärken | Schwächen | Aufwand |
|---|---|---|---|---|
| A – Reaktor-HUD | Leuchtender Ring als sichtbarer Kern zeigt den Zustand; Inhalte in HUD-Panels auf dunklem Raster | stärkstes „Iron-Man“-Gefühl; Zustand dreifach codiert; lebendiger Leerzustand | 330 px weniger Inhaltsbreite; unruhiger im Dauerbetrieb; GPU-Last | hoch |
| B – Leseraum | Ruhige Lesespalte in Serifenschrift, schlichte große Statusleiste, „Gesagt“-Vorspann über der Langfassung | beste Lesbarkeit für Code/Tabellen; sehr ruhig; passt zu Stufe 2; Markdown nativ in Qt | wenig „Jarvis“-Präsenz; Zustand aus dem Augenwinkel schwächer; Scrollen nötig | gering |
| C – Bühne | Kein Scrollen: Langfassung als nummerierte Folien, per Sprache angesprochen; Zustand als farbiges Band auf hellem Grund | lesbar aus 3 m; ein Muster für Folien und Schritte; Mute unübersehbar | weniger Überblick; Foliensplitter nötig; neue Befehle; hell im dunklen Raum | mittel |

Empfehlung R4-UX: B mit Zustandsband aus C und kleinem Reaktor-Ring aus A – die Langfassung ist der Hauptinhalt, B liest sich am besten, kostet am wenigsten und wächst ohne Bruch in Stufe 2; die Übernahmen gleichen B's schwache Zustandsanzeige und das fehlende Jarvis-Gefühl aus.

## Entscheidung (füllt der PO)

Gewählte Variante: **A – Reaktor-HUD** (PO: „Variante A ist der Hammer“)
Übernehmen aus anderen Varianten: –

## Änderungen an der gewählten Variante

- keine Änderungen genannt; R4-UX finalisiert A unverändert und beachtet die in der README genannten Schwächen (Inhaltsbreite, Ruhe im Dauerbetrieb, Last auf Intel UHD 620, „Bewegung reduzieren“)

## Freigabe der finalen Fassung

- [ ] `final/index.html` und `final/spezifikation.md` geprüft, Umsetzung freigegeben (PO, Datum)
