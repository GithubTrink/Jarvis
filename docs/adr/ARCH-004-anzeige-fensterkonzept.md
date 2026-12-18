# ARCH-004 Anzeige-Framework und Fensterkonzept

- Status: **entschieden** (Gate G2 freigegeben durch PO am 2026-12-16; Security-Review R10 bestätigt mit Auflagen)
- Datum: 2026-12-16
- Ticket: EPIC-002 (P3)
- Grundlage: konzept §10, §10.1; ANZ-01, -02, -09, -11, -12, -13; SWR-UI-001 … -007, SWR-VOICE-007, SWR-CORE-016; `docs/ux-designs/variante-a/README.md`, `docs/ux-designs/entscheidung.md`; finale Spezifikation folgt unter `docs/ux-designs/final/` (UX-Designer, in Arbeit); Desktop-Profil §5 (G2: Framework-ADR, Fensterkonzept)

## Kontext
Die Anzeige ist eine eigene Desktop-App, die nur anzeigt: rahmenlos, ohne Menüs und Symbolleisten, füllt einen ganzen Monitor, läuft im eigenen Prozess (SWR-UI-001). Der PO hat die Gestaltung „Reaktor-HUD“ gewählt: dauerhaft animierter Reaktor-Ring (dreht beim Zuhören, Bogen beim Arbeiten, pulsierender Kern beim Sprechen, durchgestrichen bei Mute), HUD-Panels mit Eckmarken auf Raster, Statusleiste 96 px, Ring-Spalte 330 px, Leuchteffekte, blauer Puls des Hintergrunds. Zielsystem: X11-Sitzung (Zorin/GNOME), Intel UHD 620 (integrierte Grafik, Mesa/OpenGL, keine eigene GPU), CPU wird zugleich von whisper (4 Kerne, ~1,2 s je Äußerung) belastet. Tests nur auf xvfb (dort Software-OpenGL).

## Optionen
**A – PySide6 Widgets** (`QTextBrowser`, eigene `paintEvent`-Widgets für Ring und Eckmarken).
**B – PySide6 + Qt Quick/QML**: Oberfläche in QML (Ring als `Shape`/`Canvas` mit Animationen, HUD-Panels als QML-Komponenten), Logik und IPC in Python, Übergabe über ein Python-Zustandsobjekt (`QObject` mit Properties/Signalen).
**C – Web-Technik (Electron/Tauri)** – durch RB-08 ausgeschlossen.

## Vergleich

| Kriterium | A Widgets | B Qt Quick/QML |
|---|---|---|
| Ring, Leuchten, weiche Animationen (Variante A) | nur über eigenes QPainter-Zeichnen, Animation per Timer – aufwendig | vorgesehen (`Shape`, `RotationAnimation`, `Behavior`), Empfehlung des UX-Designs |
| Markdown mit Tabellen/Code im HUD-Stil | `QTextBrowser` + Stylesheet | `Text` mit RichText aus in Python vorbereitetem HTML (siehe unten) |
| Last | Neuzeichnen nur bei Änderung | Szenengraph über OpenGL; Dauer-Animation erzwingt laufendes Rendern (bis 60 Bilder/s) – **Risiko R-02** |
| Testbarkeit auf xvfb | einfach | möglich (Software-OpenGL/llvmpipe), langsamer; Screenshots über `QQuickWindow.grabWindow` |
| Trennung Logik/Darstellung | gemischt | klar: QML nur Darstellung, Python-Zustandsobjekt |

## Entscheidungsvorschlag
**B – PySide6 + Qt Quick/QML** für die Anzeige, mit Python-Schicht für IPC-Client, Validierung, Markdown-Aufbereitung und Zustand.

### Aufbau des Anzeigeprozesses

| Teil | Sprache | Aufgabe |
|---|---|---|
| `ipc_client` | Python | `QLocalSocket`, NDJSON, Schema-Validierung jeder Nachricht (ARCH-005), Wiederverbindung |
| `anzeige_zustand` | Python (`QObject`) | Properties für QML: Zustand, Thema, Modus, Schritt, Kosten (inkl. `geschaetzt`, `zugang`), offline, debug, Zwischenmeldung, Pegel (geglättet), Langfassung (HTML), Schritte, Banner; keine Geschäftslogik |
| `markdown_aufbereitung` | Python | Markdown → bereinigtes HTML (siehe Sicherheit) |
| `qml/` | QML | Hauptfenster, Statusleiste, Reaktor-Ring, Panels (Langfassung, Schritte, Gespräch, Hilfe), Banner, Verlaufsfenster (Zusatzfenster wie Hilfe und Verlauf liegen über der rechten Spalte, der Ring bleibt sichtbar – PO 2026-12-16), Eckmarken-Komponente; Werte aus `design/tokens.json` (ARCH-027) |

QML enthält **kein** JavaScript mit Logik außer Darstellung (Bindungen, Animationen); keine Netz- oder Dateizugriffe aus QML.

### Fensterkonzept (nach Variante A, Details aus `docs/ux-designs/final/`)

| Fenster | Art | Inhalt | Verhalten |
|---|---|---|---|
| Hauptfenster | QML `Window`, `flags: Qt.FramelessWindowHint`, Vollbild auf dem konfigurierten Monitor (`anzeige.monitor` = Anschlussname aus `QScreen.name()`, von Python vor dem Anzeigen gesetzt; Rückfall: primärer Monitor) | **Statusleiste** 96 px (Zustand, Modus, Heute, Monat, Rest mit „≈“ bei Schätzung, Zugang bei Ausweich, „offline“), **Debugzeile** (nur Debug), **Kern-Spalte** 330 px (Ring, Zustandssatz, Thema), **Panel** (Langfassung, Schrittansicht, Gespräch, Hilfe), **Banner** (offline, 80 %, Ausweichzugang aktiv, Guthaben aufgebraucht), Leerzustand (Ring groß mittig, „Ich höre zu.“ / „Ich denke …“ = Zwischenmeldung SWR-VOICE-007) | nie vom Kern geschlossen; Schließen per Maus/Tastatur wird ignoriert; Beenden nur über systemd |
| Verlauf | eigenes rahmenloses QML-`Window`, rechts auf demselben Monitor | Zusammenfassung oben, Wortlaut darunter, scrollbar | Stapel; „Anzeige schließen“/„Zurück“/Esc schließen das oberste |
| Hilfe | Panel im Hauptfenster (Kachelraster) | Befehlsliste | wie Zusatzinhalt; „Zurück“ schließt |

- **Puls (SWR-UI-004):** Pegel vom Kern 10 Hz → Glättung in Python → Deckkraft des blauen Hintergrunds; Wechsel höchstens alle 450 ms mit 450 ms weichem Übergang (≤ 2,2 Wechsel/s), Leuchtdichte-Spanne ≤ 1,8:1 (UX-Vorgabe), Schriftkontrast auf maximalem Puls ≥ 7:1.
- **Bewegung reduzieren:** Einstellung `anzeige.bewegung: auto | reduziert | voll` (Start `auto` = GNOME-Einstellung „Animationen“ beim Start lesen). Reduziert: keine Rotation, kein Puls, kein Leuchten-Flackern – stattdessen ruhige blaue Tönung beim Sprechen und statische Ringformen je Zustand. Zustand bleibt über Text + Form erkennbar (nie nur Farbe).
- **Bildrate und Last (R-02):** Animationen laufen nur, solange der Zustand sie verlangt (Rotation nur in `zuhoeren`, Bogen nur in `arbeiten`, Puls nur in `sprechen`); Raster und Eckmarken statisch (einmal gezeichnet, `layer.enabled`); Ziel-Bildrate der Ring-Animation konfigurierbar (Start 30/s); Budget Anzeigeprozess: Mittel ≤ 10 % eines Kerns im Zuhören, ≤ 20 % beim Sprechen, ≤ 300 MB RAM; whisper-Latenz darf durch die Anzeige um höchstens 5 % steigen. Rückfall bei Überschreitung: Modus „reduziert“ als Standard.
- **Verbindung:** Ohne Kern zeigt die Statusleiste „Kern nicht verbunden“, Ring statisch grau; Neuversuch jede 1 s.
- Bedienung mit Maus und Tastatur: Fokusrahmen sichtbar, Schritte per Klick/Enter anwählbar (nur Anzeige-Fokus; wirksame Schrittwechsel kommen vom Kern), Scrollen, Esc.

### Sicherheit der Darstellung (SD-02)
- Langfassung und Verlauf kommen vom Modell bzw. aus Dateien und sind unvertrauenswürdig. Python wandelt Markdown mit `QTextDocument.setMarkdown(…, MarkdownNoHTML)` in ein Dokument, entfernt Bilder und Link-Ziele und erzeugt daraus HTML; QML zeigt es mit `textFormat: Text.RichText` (nie `AutoText`) und ohne `onLinkActivated`-Handler.
- Die QML-Engine bekommt eine `QQmlNetworkAccessManagerFactory`, deren Manager jede Anfrage ablehnt (kein Nachladen von Bildern/URLs aus Inhalten); QML-Dateien nur aus dem Paket (`qrc`/Installationspfad), nie aus Daten.
- Maximale Länge der Langfassung 200 000 Zeichen.

## Bedingungen und Folgerungen (unabhängig von der Wahl)
- Anzeige hat keinen Mikrofon-, Netz- oder Datenzugriff außer Socket, `design/tokens.json` und Konfiguration (Minimalprinzip).
- UI-Tests nur auf xvfb (`test_env.ui: xvfb`, 1920×1080) mit Software-OpenGL; Lastmessung (R-02) zusätzlich auf dem Zielrechner durch den Menschen bzw. im Gerätetest (G6), nie automatisch auf dem echten Desktop.

## Prüfpunkte vor der Freigabe

| # | Prüfpunkt | Stand |
|---|---|---|
| 1 | PO wählt Monitor für die Anzeige (architecture.md P-11) | offen |
| 2 | Finale UX-Spezifikation `docs/ux-designs/final/` liegt vor; Maße, Farben, Animationen in `design/tokens.json` übernommen | offen (UX) |
| 3 | **Last auf Intel UHD 620**: Prototyp des Rings (Rotation, Puls, Leuchten) misst CPU/GPU-Last, Bildrate, Einfluss auf whisper-Latenz und Lüfter über 10 min je Zustand (R-02) | offen (Durchstich) |
| 4 | „Bewegung reduzieren“: Erkennung der GNOME-Einstellung und reduzierte Darstellung erfüllen SWR-UI-004 (Sprechen bleibt sichtbar) | offen (Umsetzung) |
| 5 | QML-`Text` mit RichText stellt Tabellen und Code-Blöcke ausreichend dar; sonst Rendern in ein Bild/`QQuickPaintedItem` mit `QTextDocument` | offen (Umsetzung) |
| 6 | Vollbild auf gewähltem Nicht-Primärmonitor unter X11/GNOME (DisplayLink-Anschlüsse DVI-I-*) – DisplayLink-Ausgabe kostet zusätzlich CPU | offen (Durchstich) |
| 7 | Qt-Quick-Software-Renderer (`QT_QUICK_BACKEND=software`) als Notlösung: unterstützt er die verwendeten Elemente (Shapes, Layer)? | offen |

## Alternativen, nicht weiterverfolgt
- A (Widgets): für das gewählte HUD mit Animationen deutlich aufwendiger (UX-README: „machbar, aber aufwendig“); bleibt Rückweg für einzelne Inhalte (`QQuickPaintedItem` mit `QTextDocument`).
- C: ausgeschlossen durch RB-08.
- Anzeige im Kernprozess: verletzt SWR-UI-001.

## Konsequenzen
- Zwei Techniken in der Anzeige (Python + QML); QML-Komponenten werden mit `qmllint` geprüft.
- Lizenzen: PySide6/Qt Quick/Qt Quick Shapes LGPL-3.0 (Qt Quick 3D für spätere STL-Anzeige GPL-3.0) – für den privaten Einsatz unproblematisch (`docs/third-party.md`).
- Laufende Animationen kosten Energie; im Akkubetrieb ggf. automatisch „reduziert“ (späteres Ticket).
- Wayland ist nicht Ziel; ein Wechsel der Sitzung erfordert Prüfung der Monitorwahl.

## Nachtrag 2026-12-18 (Auto-Kritiker AUTO-003, TASK-033)
Die Langfassung wird nicht als bereinigtes HTML mit `Text.RichText` dargestellt. Python zerlegt Markdown in ein Blockmodell aus Überschrift, Absatz, Liste, Tabelle und Code mit reinem Klartext. Rohes HTML bleibt wörtlicher Text, Link- und Bildziele entfallen. QML zeigt jedes Feld nur mit `Text.PlainText`. Die Netzsperre der QML-Engine (`QQmlNetworkAccessManagerFactory`) und „QML nur aus dem Paket“ gelten unverändert. Prüfpunkt #5: erledigt durch das Blockmodell.

## Entscheidung
Tech Lead: ______ · Datum: ______ · Entscheidung: A / B / weitere Prüfung
