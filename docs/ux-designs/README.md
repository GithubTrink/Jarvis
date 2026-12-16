# UX-Designauswahl – Jarvis-Anzeige, Ausbaustufe 1

MSDP P2, Schritt 6 (`process/docs/02_Phasen.md`). Gegenstand: die rahmenlose Anzeige-App (PySide6) auf eigenem Monitor, bedient per Sprache, Maus ergänzend. Grundlage: SWR-UI-001…007, SWR-CORE-006/008/010/011/016, ANZ-01…13, SPR-03/04/09/10, `docs/discovery/konzept.md` §5 und §10, Persona P1 (`docs/nutzerprofile.md`).

- Übersicht mit allen drei Mockups nebeneinander: [index.html](index.html) (Szene für alle drei gleichzeitig umschaltbar)
- Varianten: [A – Reaktor-HUD](variante-a/README.md) · [B – Leseraum](variante-b/README.md) · [C – Bühne](variante-c/README.md)
- Entscheidung des PO: [entscheidung.md](entscheidung.md) (Status `offen`)

Alle Mockups: eine HTML-Datei je Variante, keine externen Ressourcen, offline lauffähig, Fenster 1280×800. Szenen: Normal, Leer, Arbeiten (= Laden), Sprechen, Mute, Schrittansicht, Gespräch, Verlauf, Hilfe, Debug, Offline (= Fehler), Guthaben-Warnung, Guthaben-Stopp (= keine Berechtigung für Modellaufrufe) – zusätzlich frei kombinierbar und mit Schalter „Bewegung reduzieren“. Direktaufruf einer Szene per Adresse, z. B. `variante-b/index.html#mute`.

## Gemeinsam in allen Varianten

- Statusleiste mit Zustand (hört zu / arbeitet: Thema / spricht / Mute – sag „Jarvis weiter“), Modus (kurz / Schritt n von 5 / Gespräch), Heute, Monat, Rest von 100 $; Warnzustand ab 80 %, Zustand „Guthaben aufgebraucht“ mit Hinweis „Befehle gehen weiter“.
- Der erkannte Wortlaut der Frage erscheint nur im Debugmodus (SPR-03); im Normalbetrieb steht dort das Thema.
- Pulsieren beim Sprechen: weiche Blautönung, höchstens ein Wechsel je 450 ms (≤ 2,2/s), geringe Leuchtdichte-Spanne – erfüllt WCAG 2.3.1; bei „Bewegung reduzieren“ statisch.
- Verlauf in einem eigenen rahmenlosen Fenster: Zusammenfassung oben, Wortlaut darunter, scrollbar, schließbar per Maus und „Anzeige schließen“.
- Hilfe zeigt alle Befehle aus SWR-CORE-010/011, ausdrücklich ohne Beenden-Befehl.
- Kontrast aller Texte ≥ 5,8:1 (WCAG 2.2 AA), Zustand nie nur über Farbe.

## Vergleich

| Kriterium | A – Reaktor-HUD | B – Leseraum | C – Bühne |
|---|---|---|---|
| Leitidee | Sichtbarer „Kern“ (Ring) zeigt den Zustand; Inhalte als HUD-Panels | Ruhiges Dokument; Inhalt zuerst, Status schlicht und groß | Eine Folie zur Zeit, per Sprache adressiert; Zustand als Farbfläche |
| Navigation | Scrollen im Panel | Scrollen in der Spalte („weiter runter“) | Blättern: „Folie 3“, „weiter“, „alles zeigen“ |
| Informationsdichte | mittel-hoch | mittel | niedrig |
| Bildsprache | dunkel, Cyan, Raster, Leuchten | dunkel, warm, Serifenschrift | hell, Papier, große fette Typografie |
| Zustand aus dem Augenwinkel | sehr gut | mittel | sehr gut |
| Lesbar auf Distanz | bis ca. 1,5 m | bis ca. 1,5 m | bis ca. 3 m |
| Lange Antworten, Code, Tabellen | gut, aber 330 px schmaler | sehr gut | eingeschränkt (auf Folien verteilt) |
| „Iron-Man“-Gefühl | hoch | gering | mittel |
| Dauerbetrieb (Ruhe, Energie) | unruhiger, GPU-Last | sehr ruhig | ruhig; im dunklen Raum grell |
| Kontrast (kleinster Wert Text) | 7,0:1 | 7,3:1 | 5,8:1 |
| Aufwand PySide6 | hoch (QML, eigene Grafik) | gering (QTextBrowser, QWidgets) | mittel (Foliensplitter, Größenanpassung) |
| Passt zu Stufe 2 (Arbeitsansicht ANZ-06) | mittel | sehr gut | schwach |
| Neue Anforderungen nötig | keine | keine | „Folie n“, „alles zeigen“, Folienregel |

## Empfehlung R4-UX

**Variante B „Leseraum“ als Basis, mit zwei Übernahmen:**

1. **Zustandsband aus C:** Die Statusleiste färbt sich je Zustand (zuhören neutral, arbeiten violett, sprechen blau, Mute weinrot gestreift). Das behebt B's größte Schwäche – den schwach erkennbaren Zustand aus dem Augenwinkel – ohne Mehraufwand.
2. **Reaktor-Ring aus A, klein:** als animiertes Zustandssymbol links in der Statusleiste (statt des Punkts). Das bringt das gewünschte Jarvis-Gefühl, ohne 330 px Inhaltsbreite und Dauerunruhe zu kosten.

**Begründung:**

- Ab Stufe 1 ist die Langfassung der Hauptinhalt der Anzeige (Konzept §10), und P1 will „Details zum Nachlesen“ – Code, Tabellen, Anleitungen. Dafür ist eine ruhige, breite Lesespalte am besten.
- Geringster Umsetzungsaufwand: `QTextBrowser.setMarkdown()` deckt SWR-UI-003 fast ohne Eigenbau ab; das Risiko bleibt beim Kern (Sprache, Echo), nicht bei der Anzeige.
- B wächst ohne Bruch in Stufe 2 (dreigeteilte Arbeitsansicht mit Zeilennummern) und Stufe 3 (Dokumente, Galerien).
- Keine neuen Anforderungen nötig; C bräuchte neue Befehle und eine Folienregel für das Modell.

**Wann eine andere Wahl besser ist:** Steht das Erlebnis „Iron Man“ im Vordergrund und ist der höhere Aufwand in Ordnung → A. Soll die Anzeige oft aus mehreren Metern gelesen werden (Werkbank, Drucker) → C, dann mit dunklem Gegenstück.

Die Wahl trifft der PO in [entscheidung.md](entscheidung.md).
