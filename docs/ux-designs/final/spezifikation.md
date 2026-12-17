# Spezifikation Anzeige Stufe 1 – Variante A „Reaktor-HUD“ (final)

| | |
|---|---|
| Status | final, wartet auf Bestätigung durch den PO (`../entscheidung.md`) |
| Stand | 2026-12-16 |
| Rolle | R4-UX → Übergabe an R4-FE |
| Mockup | [index.html](index.html) – Referenz 1920×1080, alle Ansichten und Zustände umschaltbar, Szene per Adresse (z. B. `index.html#ausweich`) |
| Tokens | [`design/tokens.json`](../../../design/tokens.json) (maßgeblich für Farben, Abstände, Schriftgrößen, Radien, Bewegung) |
| Grundlage | Variante A ([../variante-a/](../variante-a/README.md)), gewählt vom PO ohne Änderungen; `requirements/software.yaml` (Stand 2026-12-16); `docs/ipc-api.md` (v1); ARCH-004 (Entwurf) |
| Technik | PySide6 mit Qt Quick/QML (laut Koordination); Abweichung von ARCH-004 „Widgets“ – siehe §8 |

Alle px-Angaben gelten bei 1920×1080 und werden mit `Bildschirmhöhe / 1080` skaliert (tokens `meta.skalierung`). Wo diese Spezifikation und das Mockup voneinander abweichen, gilt die Spezifikation.

---

## 1 Änderungen gegenüber dem Mockup der Variante A

| # | Änderung | Grund |
|---|---|---|
| Ä1 | Referenzauflösung 1920×1080 statt 1280×800; alle Größen ×≈1,35 (Fließtext 28 px, Statuswerte 40 px) | Zielmonitor und xvfb-Testauflösung 1920×1080 (ARCH-004) |
| Ä2 | Kern-Spalte von 26 % auf 21 % der Breite (400 px); Panel ≈ 1460 px breit | Schwäche „Inhaltsbreite“ |
| Ä3 | Fließtext auf 1120 px Zeilenlänge begrenzt, Code und Tabellen nutzen die volle Panelbreite; Code bricht um statt waagerecht zu scrollen | Code/Tabellen lesbar, kein Scrollen per Sprache in zwei Richtungen |
| Ä4 | Ruhige Grundbewegung: äußerer Ring 1 Umdrehung/60 s (vorher 24 s), innerer Bogen steht beim Zuhören (vorher 9 s/Umdrehung); Rasterdeckkraft 3,5 % statt 5 %; kein Lade-Schimmer | Schwäche „Unruhe im Dauerbetrieb“ |
| Ä5 | **Ruhemodus:** nach 5 min ohne Ereignis keine Animation mehr, Ring auf 55 % gedimmt; jedes Ereignis beendet ihn | Ruhe, Energie, GPU-Last |
| Ä6 | **Bewegung reduzieren** als Einstellung (`anzeige.yaml`, Vorschlag `bewegung_reduzieren: system|an|aus`): keine Rotation, keine Kernskalierung, Puls als ruhige feste Blautönung | Barrierefreiheit, WCAG 2.3.3 |
| Ä7 | Grafik-Budget für Intel UHD 620: nur Deckkraft- und Drehanimationen vorgerenderter Elemente, keine Echtzeit-Unschärfe/-Schatten, höchstens zwei gleichzeitig laufende Animationen (§7) | Schwäche „GPU-Last“ |
| Ä8 | Puls aus dem Pegel des Kerns (10 Hz) mit Tiefpass und Deltabegrenzung statt Zufallstakt | SWR-UI-004, ARCH-004 |
| Ä9 | Neue Zustände `startet`, `erkennen`, „Kern nicht verbunden“; Laden-Skelett entfällt | IPC v1 `dialogzustand`, ARCH-004 |
| Ä10 | **„Ich denke …“** nach 3 s Arbeit unter dem Ring, nie gesprochen | SWR-VOICE-007 |
| Ä11 | **„Jarvis stopp“** statt „Stopp“ in Hilfe und Hinweisen | SWR-CORE-009 |
| Ä12 | Kosten mit Kennzeichnung **„≈ … · GESCHÄTZT“**, wenn nicht vom Anbieter gemeldet | SWR-CORE-015 |
| Ä13 | Guthaben 100 %: Segment **„Modell: OpenRouter (Ausweich)“** bzw. **„Modell: gesperrt“** in der Statusleiste plus Banner | SWR-CORE-016 (neu) |
| Ä14 | Hilfe ist ein **Zusatzfenster** wie der Verlauf (statt Panelinhalt); Zusatzfenster liegen über dem Panelbereich, der Ring bleibt sichtbar | IPC `fenster_oeffnen{art: hilfe}`; Leitidee „Kern immer sichtbar“ |
| Ä15 | Debugzeile ist zweite Zeile der Statusleiste und nennt den Erkenner (parakeet/vosk) | ARCH-004, IPC `debug_text.erkenner` |
| Ä16 | Allgemeine Meldungen (`meldung` info/warnung/fehler) als Banner, z. B. Lautstärke, „Echo-Unterdrückung fehlt“ | IPC `meldung` |
| Ä17 | Kleines Zustandssymbol (Mini-Ring) links in der Statusleiste statt Punkt | Zustand auch bei Zusatzfenster/Debug eindeutig |

---

## 2 Globale Regeln

### 2.1 Fenster und Bedienung
- Hauptfenster: `Qt.FramelessWindowHint`, Vollbild auf `anzeige.monitor` (Rückfall primärer Monitor), keine Menüs, Symbolleisten, Kontextmenüs; Schließversuch wird ignoriert. **@implements SWR-UI-001**
- Bedienung: Sprache führend. Maus: Scrollen (Rad, Ziehen der Bildlaufleiste), Klick auf Schritt (nur Hervorhebung lokal, kein Steuerbefehl an den Kern), × an Zusatzfenstern. Tastatur: Tab/Umschalt+Tab durch fokussierbare Flächen, Pfeiltasten/Bild↑↓ scrollen, Esc schließt das oberste Zusatzfenster (sendet `fenster_geschlossen{ursache: tastatur}`).
- Die Anzeige sendet keine Steuerbefehle außer `fenster_geschlossen` und `bedienung{aktion: zurueck}` (IPC §2).
- Alle Texte aus dem Kern (`markdown`, `debug_text`, `thema`, `meldung.text`) sind Daten: Markdown ohne HTML (`MarkdownNoHTML`), Links nicht anklickbar, keine Bilder/Ressourcen laden (ARCH-004).

### 2.2 Zuordnung IPC → Anzeige

| IPC (`docs/ipc-api.md`) | Wirkung |
|---|---|
| `zustand.zustand` | Statusleiste Zustand, Ring, Kern-Text (§3.2, §3.4) |
| `zustand.thema` | „arbeitet: {thema}“, Kern-Feld „Thema“ (fehlt → „arbeitet …“, Feld „–“) |
| `zustand.offline` | Segment „Verbindung: offline“, Banner, Bogen bernstein gestrichelt |
| `modus` | Segment Modus: `kurz` → „kurz“, `schritte` → „Schritt {schritt} von {schritte_gesamt}“, `gespraech` → „Gespräch“ |
| `kosten` | Heute, Monat, Rest, Ringanzeige, Farbe nach `warnstufe`, „≈/GESCHÄTZT“ nach `geschaetzt`, Segment Modell nach `zugang`/`zugang_name` |
| `zwischenmeldung` | „Ich denke …“ an/aus (§3.4) |
| `langfassung` | Panel Langfassung (§3.6); ersetzt den bisherigen Inhalt |
| `schritte` | Panel Schrittansicht (§3.7) |
| `pegel` | Puls (§3.10) |
| `debug`, `debug_text` | Debugzeile (§3.3), Wortlaut im Panelkopf |
| `fenster_oeffnen` / `fenster_schliessen` | Zusatzfenster-Stapel (§3.11, §3.12) |
| `anzeige_leeren` | Leerzustand (§3.5) |
| `meldung` | Banner (§3.9), `dauer_s` → automatisch ausblenden; ohne `dauer_s` bleibt es bis zur Gegenmeldung |
| keine Verbindung | Zustand „Kern nicht verbunden“ (§3.2), letzter Inhalt bleibt sichtbar, Werte „–“ |

Jede Änderung erscheint ≤ 200 ms nach Eingang (SWR-UI-002): Zustandswechsel ohne Übergangsanimation bzw. mit höchstens 150 ms (`motion.state_change_ms`).

### 2.3 Barrierefreiheit (für alle Ansichten)
- Kontrast WCAG 2.2 AA, gemessen: Text 17,9:1, gedämpft 9,4:1, Cyan 11,8:1, Bernstein 11,2:1, Rot 7,3:1 auf `bg`; Text auf maximaler Pulsstufe ≥ 7,0:1. Neue Farbkombinationen nur aus `tokens.json`.
- Zustand nie nur über Farbe: immer Text in der Statusleiste plus Form (Durchstreichung bei Mute, gestrichelter Ring bei startet/getrennt, Haken bei erledigten Schritten, Wort „AKTUELL“).
- Mindestschrift 16 px (nur Zusatzetiketten), Etiketten 18 px, Fließtext 28 px – lesbar bis ca. 1,5–2 m.
- Großbuchstaben-Monospace nur für Etiketten ≤ 3 Wörter.
- Fokus sichtbar: 3 px Bernstein (`color.warn`), nie entfernt.
- Bewegung: siehe §6; keine Blitze (WCAG 2.3.1).

---

## 3 Ansichten

### 3.1 Grundgerüst Hauptfenster — @implements SWR-UI-001

**Zweck:** dauerhafte Fläche für Status, Kern und Inhalt.

**Elemente (oben nach unten, links nach rechts):**
1. Hintergrund `bg` mit statischem Raster (48 px, `grid`), darüber das Pulsbild (Deckkraft 0 außer beim Sprechen).
2. Statusleiste (120 px), optional Debugzeile (60 px).
3. Hauptfläche: Kern-Spalte 400 px | rechte Spalte (Banner-Stapel, Panel). Im Leerzustand nur Kern (zentriert, groß).
4. Zusatzfenster (eigene Top-Level-Fenster) über der rechten Spalte.

**Zustände:** Normal (Inhalt), Leer, Laden (= `arbeiten`), Fehler (offline, Meldung fehler, Kern nicht verbunden), keine Berechtigung (= Guthaben gesperrt). Matrix in §4.

### 3.2 Statusleiste — @implements SWR-UI-002, SWR-CORE-006, SWR-CORE-008, SWR-CORE-015, SWR-CORE-016

**Zweck:** jederzeit sehen, was Jarvis tut und was es kostet.

**Elemente** (Segmente mit Eckmarken 14 px, Reihenfolge fest):

| Segment | Etikett | Wert | Sichtbar |
|---|---|---|---|
| Zustand (füllt Restbreite) | „JARVIS“ | Mini-Ring 52 px + Text 40 px fett, abgeschnitten mit „…“ | immer |
| Modus | „MODUS“ | „kurz“ / „Schritt 3 von 5“ / „Gespräch“, Cyan | immer |
| Modell | „MODELL“ | `zugang_name` + „(Ausweich)“ in Bernstein bzw. „gesperrt“ in Rot, 32 px | nur `zugang ≠ haupt` |
| Verbindung | „VERBINDUNG“ | „offline“ Bernstein, 32 px | nur `offline = true` |
| Heute | „HEUTE“ (+ „· GESCHÄTZT“) | Betrag Mono 40 px | immer |
| Monat | „MONAT“ (+ „· GESCHÄTZT“) | Betrag Mono 40 px | immer |
| Rest | „REST VON {budget} $“ | Ringanzeige 76 px (Anteil verbraucht) + Betrag | immer |

**Zustandstexte:** `zuhoeren` „hört zu“ (bei `offline` oder `zugang = gesperrt`: „hört zu – nur Befehle“) · `erkennen`/`arbeiten` „arbeitet: {thema}“ bzw. „arbeitet …“ · `sprechen` „spricht“ · `mute` „Mute – sag „Jarvis weiter““ (Rahmen und Text rot) · `startet` „startet …“ · keine Verbindung „Kern nicht verbunden“ (Rahmen rot).

**Kosten:** Format `de-DE`, zwei Nachkommastellen, „ $“. `geschaetzt = true` → Präfix „≈ “ und Etikett-Zusatz „· GESCHÄTZT“ in Bernstein (SWR-CORE-015). `warnstufe = warnung` → Rest-Segment, Ring und Betrag Bernstein. `warnstufe = gesperrt` → Rot. Ohne Verbindung: „–“.

**Interaktionen:** keine (nur Anzeige). Änderungen ≤ 200 ms.

**Barrierefreiheit:** Werte 40 px; Warnung/Sperre zusätzlich durch Banner in Worten (§3.9); Bildschirmleser-Rolle `status` (Accessible.role: StatusBar), Name = vollständiger Satz („Jarvis hört zu, Modus kurz, heute 0,42 Dollar …“).

### 3.3 Debugzeile — @implements SWR-UI-007

**Zweck:** erkannten Text prüfen.

**Elemente:** zweite Zeile der Statusleiste (60 px, gestrichelte Unterkante): Etikett „ERKANNT“ (Bernstein), Text „„{text}““ Mono 24 px, rechts `erkenner` und Uhrzeit (18 px, gedämpft). Zusätzlich zeigt der Panelkopf den Wortlaut der Frage, auf die sich die Langfassung bezieht.

**Zustände:** aus (Standard, Zeile fehlt, Layout rückt hoch) · an ohne Text („„–““) · an mit Text. Neuer `debug_text` ersetzt den alten ≤ 200 ms.

**Regel:** Im Normalbetrieb erscheint der erkannte Wortlaut **nirgends** auf der Hauptanzeige (nur Thema); im Verlauf ja (auf Wunsch, SWR-UI-006).

### 3.4 Kern (Reaktor-Ring) — @implements SWR-CORE-008, SWR-VOICE-007, SWR-UI-004

**Zweck:** Zustand aus dem Augenwinkel, Präsenz von Jarvis.

**Elemente:** Ring 280 px (Leerzustand 420 px): äußerer gepunkteter Ring, mittlerer Ring, innerer Bogen (120°+ Lücke), Kern mit radialem Verlauf (`core_gradient`), Durchstreichung (nur Mute). Darunter Kern-Satz (34 px fett), „Ich denke …“-Kasten (30 px Bernstein, Rahmen), Hinweis (22 px gedämpft), Trennlinie, Feld „Thema“.

| Zustand | Ring | Kern-Satz | Hinweis |
|---|---|---|---|
| zuhoeren | Cyan; äußerer Ring dreht 60 s/Umdrehung, Bogen steht | „Ich höre zu.“ | „Frag weiter – oder sag „Wiederholen“.“ (leer: Datum · Uhrzeit – „sag „Hilfe“ für alle Befehle“) |
| erkennen, arbeiten | Bogen Bernstein, dreht 2 s/Umdrehung | „Ich arbeite …“ | „„Jarvis stopp“ bricht ab.“ |
| arbeiten + `zwischenmeldung.an` | wie arbeiten | „Ich arbeite …“ + Kasten „Ich denke …“ (Text aus `zwischenmeldung.text`) | – |
| sprechen | Cyan, Kern skaliert 0,94–1,10 mit geglättetem Pegel | „Ich spreche …“ | „„Jarvis stopp“ unterbricht mich.“ |
| sprechen (Rückfrage Verlauf) | wie sprechen | „Ich frage nach …“ | Text der Rückfrage („Welchen Teil … heute, gestern oder ein Thema?“) |
| mute | grau, Kern dunkel, rote Durchstreichung, keine Bewegung | „Mute“ | „Ich reagiere nur auf „Jarvis weiter“.“ |
| startet | 45 % Deckkraft, gestrichelt, keine Bewegung | „Ich starte …“ | „Sprachmodelle werden geladen.“ |
| keine Verbindung | wie startet, Kern dunkel | „Keine Verbindung“ | „Neuer Versuch jede Sekunde.“ |
| offline (Zusatz) | Bogen Bernstein gestrichelt | (Leerzustand) „Offline“ | „Kein Sprachmodell erreichbar. Befehle gehen weiter.“ |
| Ruhemodus | 55 % Deckkraft, keine Bewegung | unverändert | Uhrzeit ohne Befehlshinweis |

**„Ich denke …“ (SWR-VOICE-007):** erscheint, wenn der Kern `zwischenmeldung{an:true}` sendet (3 s nach Satzende); die Anzeige blendet ohne Animation ein und mit `{an:false}`, mit der ersten Antwort oder mit „Jarvis stopp“ sofort aus. Nie Ton oder Sprachausgabe. Falls die Anzeige selbst zählen soll (Fallback), gilt `motion.think_after_s = 3,0`.

**Interaktionen:** keine.

**Barrierefreiheit:** Ring ist dekorativ (`Accessible.ignored: true`); Zustand steht als Text in Statusleiste und Kern-Satz. „Ich denke …“ hat Rolle `status`.

### 3.5 Leerzustand — @implements SWR-UI-002, SWR-CORE-010

**Zweck:** zeigen, dass Jarvis bereit ist, wenn nichts angezeigt wird (nach Start, nach `anzeige_leeren`/„Anzeige schließen“).

**Elemente:** Kern zentriert (Ring 420 px, Satz 52 px, Hinweis 28 px), Banner oben über volle Breite. Kein Panel.

**Zustände:** wie §3.4; Laden im Leerzustand = Ring „arbeiten“ zentriert; keine Berechtigung = „Guthaben aufgebraucht – Fragen wieder ab {Monatswechsel}. Befehle gehen weiter.“ (nur bei `zugang = gesperrt`; bei Ausweichzugang normal „Ich höre zu.“).

### 3.6 Panel Langfassung — @implements SWR-UI-003

**Zweck:** ausführliche Antwort gegliedert lesen.

**Elemente:** Panel mit Eckmarken 30 px, Kopfzeile (Typ „LANGFASSUNG“, im Debugmodus Wortlaut der Frage, Uhrzeit der Antwort), Inhalt scrollbar:
- `##` → h2 40 px weiß; `###` → h3 30 px Cyan; erster Absatz → Vorspann mit 5-px-Linie Cyan.
- Listen nummeriert/ungeordnet, Einzug 40 px, Abstand 6 px.
- Tabellen: Kopf Cyan auf `code_inline_bg`, Rahmen `line_table`, Zellen 8/20 px, höchstens Panelbreite, Zellen umbrechen.
- Code-Block: `code_bg`, Linie links 5 px Cyan, Mono 25 px, Umbruch an Panelbreite, kein waagerechtes Scrollen. Inline-Code mit Hintergrund und Rand.
- Absätze und Listen höchstens 1120 px breit; Code und Tabellen volle Breite.

**Zustände:**
| Zustand | Darstellung |
|---|---|
| Normal | Inhalt, oben beginnend |
| Laden | bisheriger Inhalt bleibt stehen, Ring/Statusleiste zeigen „arbeitet“; neue `langfassung` ersetzt ihn und springt nach oben |
| Leer | Panel entfällt → §3.5 (eine Antwort ohne Langfassung zeigt den Leerzustand) |
| Fehler | ungültiges/zu langes Markdown (> 200 000 Zeichen): Kopfzeile „LANGFASSUNG“, Inhalt „Die Antwort lässt sich nicht anzeigen.“ + `anzeige_fehler` an den Kern |
| keine Berechtigung | Inhalt bleibt, Banner §3.9 |

**Interaktionen:** Mausrad/Bildlaufleiste, Tastatur (Fokus auf Inhalt: Pfeile, Bild↑↓, Pos1/Ende). Sprachbefehle „weiter runter/hoch“ scrollen um 80 % der Höhe (sobald der Kern sie sendet; derzeit kein SWR – siehe §8).

**Barrierefreiheit:** 28 px, Zeilenhöhe 1,5, Zeilenlänge ≤ 1120 px; Inhalt fokussierbar mit sichtbarem Fokus; Überschriften als Überschriften ausgezeichnet (Accessible.role: Heading).

### 3.7 Panel Schrittansicht — @implements SWR-UI-005, SWR-CORE-011, SWR-CORE-006

**Zweck:** Anleitung Schritt für Schritt verfolgen.

**Elemente:** Titel (h2), senkrechte Zeitleiste; je Schritt Kreis 72 px mit Nummer, Titel 30 px fett, Detail 26 px (Inline-Code erlaubt).
- erledigt: Kreis grün umrandet auf `success_bg`, Haken-Plakette 28 px, Titel gedämpft grün.
- aktuell: Kreis Cyan gefüllt, Zeile mit Cyan-Rahmen und 8 % Cyan-Fläche, Wort „AKTUELL“, Detail in voller Textfarbe.
- offen: Kreis Rand `ring_mid`, Text normal.
Modus-Segment zeigt „Schritt {aktuell} von {n}“.

**Zustände:** Normal (Abnahme: 5 Schritte, aktuell 3 → 1–2 erledigt, 3 aktuell); Laden (Schrittliste kommt mit erster Antwort; vorher §3.5); letzter Schritt erledigt → Kern sendet Moduswechsel, Ansicht bleibt bis zur nächsten Antwort; Fehler: `schritte` ohne Einträge → wie Langfassung-Fehler.

**Interaktionen:** aktueller Schritt wird automatisch in den sichtbaren Bereich gescrollt. Mausklick/Enter auf einen Schritt hebt ihn nur lokal kurz hervor (kein Befehl an den Kern; Schrittwechsel nur per Sprache).

**Barrierefreiheit:** erledigt = Haken + Farbe, aktuell = Füllung + Rahmen + Wort; `aria-current`-Entsprechung: Accessible.name enthält „Schritt 3 von 5, aktuell“.

### 3.8 Panel Gespräch — @implements SWR-CORE-006

**Zweck:** im Modus „Gespräch“ mitlaufende Stichpunkte.

**Elemente:** wie Langfassung (Kopf „GESPRÄCH“); offene Punkte darf das Modell als eigene Liste liefern. Neue Langfassung ersetzt die alte ohne Sprung, wenn der Nutzer nicht gescrollt hat; sonst bleibt die Position.

**Zustände:** wie §3.6.

### 3.9 Banner (Meldungen) — @implements SWR-CORE-016, SWR-CORE-015

**Zweck:** Warnungen und Fehler in Worten.

**Elemente:** Stapel über dem Panel (im Leerzustand oben über volle Breite), Text 26 px, Symbol 30 px, Rahmen 2 px. Reihenfolge von oben: Kern nicht verbunden · offline · Guthaben · sonstige `meldung`.

| Anlass | Stufe/Farbe | Text (Vorschlag; `meldung.text` hat Vorrang) | Dauer |
|---|---|---|---|
| keine Verbindung zum Kern | Fehler, Rot | „Kern nicht verbunden. Neuer Versuch jede Sekunde.“ | bis Verbindung |
| `offline` | Warnung, Bernstein | „Keine Verbindung zum Sprachmodell. Befehle funktionieren weiter.“ | bis `offline=false` |
| Guthaben 80 % | Warnung, Bernstein | „80 % des Monatsguthabens verbraucht. Noch {rest} bis zum {Monatswechsel}.“ | `dauer_s` (Vorschlag 60 s); Segmentfarbe bleibt |
| 100 %, Ausweichzugang | Warnung, Bernstein, Symbol ⇄ | „Claude-Guthaben aufgebraucht. Bis {Monatswechsel} antworte ich über {zugang_name} (Ausweichzugang, eigenes Guthaben).“ | `dauer_s` (Vorschlag 60 s); Segment „Modell“ bleibt |
| 100 %, kein Ausweich | Fehler, Rot | „Guthaben aufgebraucht, kein Ausweichzugang. Fragen wieder ab {Monatswechsel}. Befehle und Verlauf funktionieren weiter.“ | bleibt bis Monatswechsel |
| `meldung` info | Cyan | z. B. „Lautstärke 70 %“ | `dauer_s` |
| `meldung` fehler | Rot | z. B. „Echo-Unterdrückung fehlt. …“ | bis Gegenmeldung |

**Interaktionen:** keine (nicht wegklickbar; Statusleiste trägt den Dauerzustand).

**Barrierefreiheit:** Rolle `alert` für warnung/fehler, `status` für info; Farbe + Symbol + Text.

### 3.10 Puls beim Sprechen — @implements SWR-UI-004

**Zweck:** Sprechen sichtbar machen.

**Elemente:** ein vorgerendertes, statisches Verlaufsbild (`color.pulse`, radial um den Kern); nur seine Deckkraft ändert sich.

**Regel:** `opacity = pulse_min + p · pulse_range` (0,2 + p · 0,55), p = Pegel nach Tiefpass (Glättung 0,18 je 100-ms-Takt, Grenzfrequenz ≤ 1,5 Hz) und Deltabegrenzung (≤ 0,05 je 100 ms) → höchstens 3 Helligkeitswechsel/s, weich; Leuchtdichte-Spanne `bg` ↔ Pulsspitze ≈ 1,8:1 (kein Blitz im Sinne WCAG 2.3.1). Nur im Zustand `sprechen`; danach in 300 ms auf 0. Bei Rückstau verworfene `pegel` → letzten Wert halten.

**Bewegung reduzieren:** feste Deckkraft 0,4 während `sprechen`, keine Kernskalierung.

**Prüfung:** Unit-Test der Filterfunktion (Sprungeingabe 0→1→0 mit 10 Hz: ≤ 3 Richtungswechsel/s, max. Δ je 100 ms ≤ 0,05).

### 3.11 Zusatzfenster Verlauf — @implements SWR-UI-006

**Zweck:** Gesprächsverlauf eines Zeitraums nachlesen.

**Elemente:** eigenes rahmenloses Top-Level-Fenster über der rechten Spalte (links 400 px frei → Ring bleibt sichtbar; oben 30 px unter Statusleiste/Debugzeile; rechts/unten 28 px). Rahmen 2 px Cyan, Kopf: „VERLAUF“ + Titel aus `fenster_oeffnen.titel` (30 px) + Schließen × (52 px). Inhalt (`markdown`, max. 1300 px Zeilenlänge, 26 px): Zusammenfassung mit Cyan-Linie, darunter Einträge „Uhrzeit · Du: … · Jarvis: …“. Fußzeile mit Bedienhinweisen (20 px).

**Zustände:** Normal; Leer („Für {Zeitraum} gibt es keinen Verlauf.“ – Text liefert der Kern); Laden: Fenster erscheint erst mit Inhalt, bis dahin „arbeitet: Verlauf“ in der Statusleiste; Rückfrage bei unklarem Zeitraum: kein Fenster, Kern spricht, Kern-Satz „Ich frage nach …“ mit Rückfragetext; Fehler: wie Langfassung.

**Interaktionen:** Mausrad/Ziehen, Pfeile/Bild↑↓, Esc oder × → `fenster_geschlossen`; „Anzeige schließen“/„Zurück“ schließt das oberste Fenster (Kern sendet `fenster_schliessen`). Mehrere Fenster stapeln sich mit 24 px Versatz.

**Barrierefreiheit:** Fenster erhält beim Öffnen den Fokus (Inhalt), Esc schließt, Fokus zurück an Hauptfenster; Rolle Dialog mit Titel.

### 3.12 Zusatzfenster Hilfe — @implements SWR-CORE-010, SWR-CORE-011, SWR-CORE-009, SWR-CORE-008

**Zweck:** Befehlsliste.

**Elemente:** wie §3.11, Titel „Was du sagen kannst“, Raster 3 Spalten × 2 Zeilen, Kacheln mit Etikett (18 px) und Befehlen (26 px, Cyan fett):
- Steuerung: „Mute“ – nur noch „Jarvis weiter“ · „Jarvis weiter“ · „Jarvis stopp“ – Ausgabe und Anfrage abbrechen
- Ausgabe: „Wiederholen“ · „Lauter“/„Leiser“ · „Zurück“ · „Anzeige schließen“
- Antwortmodus: „Kürzer“ · „Ausführlicher“ · „Schritt für Schritt“
- In Schritten: „Weiter“/„Zurück“ · „Nochmal“/„Schritt 3“ · „Fertig“/„Beenden“
- Verlauf: „Was haben wir heute besprochen?“ · „Zeig den Verlauf“ – ich frage nach dem Zeitraum
- Anzeige: „Debug an“/„Debug aus“ · „Hilfe“ · Hinweis „Einen Befehl zum Beenden gibt es nicht.“

Inhalt kommt als `markdown` vom Kern (aus `config/befehle.yaml`); die Kachelaufteilung folgt den `###`-Abschnitten. „Stopp“ allein erscheint nicht als Befehl.

**Zustände/Interaktionen/Barrierefreiheit:** wie §3.11.

---

## 4 Zustandsmatrix (MSDP: Normal, Laden, Leer, Fehler, keine Berechtigung)

| Ansicht | Normal | Laden | Leer | Fehler | keine Berechtigung |
|---|---|---|---|---|---|
| Statusleiste | sechs Angaben | „arbeitet: {thema}“ | Werte bleiben | „Kern nicht verbunden“, Werte „–“; offline-Segment | Rest rot, Segment „Modell: gesperrt“ bzw. „OpenRouter (Ausweich)“ |
| Debugzeile | Text | voriger Text | „„–““ | – | unverändert |
| Kern | „Ich höre zu.“ | Bogen dreht, nach 3 s „Ich denke …“ | groß zentriert | gestrichelt, „Keine Verbindung“/„Offline“ | „Guthaben aufgebraucht“ (nur Leerzustand) |
| Langfassung/Gespräch | Inhalt | alter Inhalt bleibt | → Leerzustand | „lässt sich nicht anzeigen“ | Inhalt + Banner |
| Schritte | 1–2 erledigt, 3 aktuell | wie Langfassung | → Leerzustand | wie Langfassung | wie Langfassung |
| Verlauf | Fenster | kein Fenster bis Inhalt | Text „kein Verlauf“ | wie Langfassung | funktioniert (lokal) |
| Hilfe | Fenster | – | – | wie Langfassung | funktioniert (lokal) |
| Banner | keine | keine | keine | Rot/Bernstein | Rot (gesperrt) / Bernstein (Ausweich) |

---

## 5 Szenen im Mockup → Abnahme-Screenshots (xvfb, 1920×1080)

| Szene (`index.html#…`) | Belegt |
|---|---|
| `normal` | SWR-UI-002 (sechs Angaben), SWR-UI-003 |
| `schritte` | SWR-UI-005 (5 Schritte, aktuell 3) |
| `sprechen` | SWR-UI-004 |
| `mute` | SWR-CORE-008 |
| `arbeiten` / `denke` | SWR-VOICE-007 (Meldung nach 3 s) |
| `verlauf`, `rueckfrage` | SWR-UI-006 |
| `hilfe` | SWR-CORE-010, SWR-CORE-009 („Jarvis stopp“) |
| `debug` | SWR-UI-007 |
| `schaetzung` | SWR-CORE-015 |
| `warn`, `ausweich`, `gesperrt` | SWR-CORE-016 |
| `offline`, `getrennt`, `meldung`, `startet`, `ruhe`, `leer` | Fehler-, Lade- und Leerzustände |

---

## 6 Bewegung, Ruhe, „Bewegung reduzieren“

| Element | Normal | Ruhemodus (≥ 300 s ohne Ereignis, nur `zuhoeren`) | Bewegung reduzieren |
|---|---|---|---|
| äußerer Ring | 1 Umdrehung / 60 s | steht, Ring 55 % | steht |
| innerer Bogen | steht; beim Arbeiten 1 Umdrehung / 2 s | steht | steht (Farbe zeigt arbeiten) |
| Kern beim Sprechen | Skalierung 0,94–1,10 nach Pegel | – | keine |
| Puls | nach Pegel (§3.10) | – | feste Tönung 0,4 |
| Zustandswechsel | ≤ 150 ms Überblendung | sofort | sofort |

- „Ereignis“ = jede Kern-Nachricht außer `pegel`/`kosten`. Ruhemodus endet sofort.
- Einstellung `anzeige.yaml: bewegung_reduzieren: system | an | aus` (Vorschlag, Standard `system` = GNOME `org.gnome.desktop.interface enable-animations`); neuer Schlüssel → R3/ARCH-008.
- Keine weiteren Animationen (kein Schimmer, kein Blinken, kein Lauftext).

---

## 7 Umsetzung in PySide6 / Qt Quick (Hinweise für R4-FE)

**Komponenten (Vorschlag):** `Main.qml` (Window, `flags: Qt.FramelessWindowHint`, `visibility: Window.FullScreen`) · `StatusBar.qml` mit `Segment.qml`, `StateSymbol.qml`, `Gauge.qml` · `DebugBar.qml` · `Kern.qml` (Ring) · `BannerStack.qml` · `Panel.qml` (Eckmarken) mit `MarkdownView.qml` und `StepList.qml` · `ExtraWindow.qml` (eigenes `Window`) · `Theme.qml` (Singleton, liest `design/tokens.json`). Python: `IpcClient` (QLocalSocket) → `QObject`-Modell mit Properties je IPC-Feld.

**Grafik-Budget (Intel UHD 620, kein eigener Grafikspeicher):**
- Ring, Eckmarken, Raster und Pulsbild als statische Grafiken: Ring als `Shape` mit `layer.enabled: true` (einmal rasterisiert) oder als SVG/PNG-Bild; gedreht wird das gecachte Bild (`RotationAnimator`, läuft im Render-Thread).
- Puls: ein `Image`/`Rectangle` mit `RadialGradient` (statisch); `opacity` direkt an die geglättete Pegel-Property gebunden (Glättung im Python-Modell, kein zusätzlicher Animator) – keine Echtzeit-`MultiEffect`-Unschärfe, kein `DropShadow`, kein `ShaderEffect`.
- Höchstens zwei Animationen gleichzeitig (Ring + Puls). Stehen alle, rendert Qt Quick keine Frames.
- Zielwerte zur Messung (Vorschlag, kein SWR): Leerlauf/Ruhemodus ≈ 0 % GPU, Zuhören < 5 % CPU, Sprechen < 15 % CPU des Anzeigeprozesses auf dem Laptop. Bei Überschreitung: `ring_out_rotation` abschalten, nicht die Pulslogik.
- Rendering: Standard-Backend (OpenGL); auf xvfb Software-Backend (`QT_QUICK_BACKEND=software`) für Tests.

**Markdown:** `QTextDocument.setMarkdown(md, QTextDocument.MarkdownNoHTML)` im Python-Teil, danach Formate aus den Tokens setzen (Überschriften-, Code-Block-, Tabellenformate über `QTextCursor`/`QTextBlockFormat`/`QTextFrameFormat`) und über `QQuickTextDocument` an ein schreibgeschütztes `TextEdit` geben; `wrapMode: TextEdit.Wrap`, Code-Blöcke `WrapAnywhere`. Links deaktivieren (`onLinkActivated` leer, kein `openExternalLinks`). Reicht das nicht für Tabellen/Code (ARCH-004 Prüfpunkt 2): `markdown-it-py` → eingeschränktes HTML-Subset (nur nach ADR/Lizenzprüfung).

**Schriften:** Systemschriften DejaVu Sans / DejaVu Sans Mono (auf Zorin vorhanden), keine eingebetteten Schriften.

**Tests (xvfb):** Screenshot je Szene aus §5; Unit-Test Pulsfilter (§3.10); Unit-Test Zustandstexte (Tabelle §3.2) und Kostenformat (≈/GESCHÄTZT); Test „erkannter Text nie ohne Debug sichtbar“.

---

## 8 Offene Punkte (vor der Umsetzung zu klären)

| # | Punkt | Wer |
|---|---|---|
| O1 | ARCH-004 schlägt QWidgets vor; diese Spezifikation geht von Qt Quick/QML aus (Ring, Puls, Animatoren). ADR anpassen und entscheiden. | R3, Tech Lead |
| O2 | Zusatzfenster über der rechten Spalte statt „zentriert, 80 %“ (ARCH-004), damit der Ring sichtbar bleibt. | R3 bestätigen |
| O3 | Neue Konfigurationsschlüssel `anzeige.bewegung_reduzieren`, `anzeige.ruhe_nach_s` (ARCH-008, `anzeige.yaml`). | R3 |
| O4 | Scrollen per Sprache („weiter runter/hoch“) ist im Konzept §5.5 genannt, aber ohne SWR und ohne IPC-Nachricht. | R2/PO |
| O5 | Anzeigedauer der Warn-/Ausweich-Banner (`meldung.dauer_s`, Vorschlag 60 s). | PO |
| O6 | Zielwerte CPU/GPU (§7) nur als Messvorschlag; verbindlich nur als NFA/SWR. | PO/R2 |
