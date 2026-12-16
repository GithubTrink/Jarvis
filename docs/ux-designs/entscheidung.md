# UX-Designauswahl – Jarvis (Anzeige, Ausbaustufe 1)

Status: final            <!-- offen | gewählt | final -->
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

- [x] keine Änderungen genannt; R4-UX finalisiert A unverändert und beachtet die in der README genannten Schwächen (Inhaltsbreite, Ruhe im Dauerbetrieb, Last auf Intel UHD 620, „Bewegung reduzieren“) – umgesetzt in `final/` (Liste Ä1–Ä17 in `final/spezifikation.md` §1):
  - [x] Inhaltsbreite: Kern-Spalte 21 % statt 26 %, Fließtext ≤ 1120 px, Code/Tabellen volle Breite, Code bricht um (Ä2, Ä3)
  - [x] Ruhe im Dauerbetrieb: langsamere Grundbewegung, Ruhemodus nach 5 min (Ä4, Ä5)
  - [x] Last auf Intel UHD 620: nur vorgerenderte Grafik, Deckkraft/Drehung, max. zwei Animationen (Ä7, Spezifikation §7)
  - [x] „Bewegung reduzieren“ als Einstellung (Ä6, Spezifikation §6)
- [x] Angleichung an geänderte Anforderungen: SWR-VOICE-007 „Ich denke …“ (Ä10), SWR-CORE-009 „Jarvis stopp“ (Ä11), SWR-CORE-015 Kosten „geschätzt“ (Ä12), SWR-CORE-016 Ausweichzugang/Sperre in der Statusleiste (Ä13)
- [x] Angleichung an IPC v1 und ARCH-004: Zustände startet/erkennen/Kern nicht verbunden, Hilfe als Zusatzfenster, Debugzeile in der Statusleiste, Meldungsbanner, Puls aus Pegel (Ä8, Ä9, Ä14–Ä17)
- [x] Referenzauflösung 1920×1080, Design-Tokens `design/tokens.json` (Ä1)

## Freigabe der finalen Fassung

- [x] `final/index.html` und `final/spezifikation.md` geprüft, Umsetzung freigegeben (PO Stefan Trinkert, 2026-12-16)
- Dazu entschieden (PO 2026-12-16): Zusatzfenster über der rechten Spalte (Ring bleibt sichtbar); Banner 60 s (SWR-UI-009); Scrollen per Sprache als SWR-UI-008; CPU-/GPU-Zielwerte erst nach Messung im Durchstich; Ausweichzugang in Stufe 1 nicht konfiguriert, die Szene „Ausweich“ zeigt den späteren Fall.
