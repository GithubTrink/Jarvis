# ARCH-011 Gedächtnis-KI: entkoppelter Arbeiter, freier Modellzugang, Themenbaum als Obsidian-Vault

- Status: **Entwurf; Entscheidungen des PO vom 2026-12-19 eingearbeitet (DEC-006: Prozess, Vault-Lage, Betriebsart direkt, OpenRouter/httpx)**; G2-Freigabe beim PO (im Automatikmodus durch den Auto-Kritiker, `process/docs/04` §5). Der Architekt gibt nichts frei.
- Datum: 2026-12-19
- Ticket: noch keines (Stufe 1a; Vorschlag der Zerlegung in `docs/discovery/stufe-1a-konzept.md` §18)
- Grundlage: `docs/discovery/stufe-1a-konzept.md` (ausführliche Fassung mit Schemas, Abläufen, Bedrohungen); ARCH-002, ARCH-003, ARCH-006, ARCH-007, ARCH-010; DEC-002, DEC-003; `process/docs/06_Security_Invarianten.md` (S13, A1–A8); Profil `agent-system` §3; Code `src/jarvis/core/gedaechtnis.py`, `verlauf.py`, `src/jarvis/sicherung.py`, `src/jarvis/app.py`; Vorbild `PRG_Android/CloudLLMTest`
- Ergänzt: ARCH-006 (Persistenz und Gedächtnis). Ersetzt nichts.
- Hinweis zur Kennung: `ARCH-011` ist in `docs/architecture.md` §3 zugleich die Komponente „Spracherkennung“ (dieselbe Doppelbelegung besteht bereits bei ARCH-010). Diese Datei ist die **ADR** ARCH-011; die neuen Komponenten heißen ARCH-051 … ARCH-056.

## Kontext

Der PO führt eine Stufe 1a ein (2026-12-19). Für diese ADR maßgeblich:

1. Eine **parallele Gedächtnis-KI** soll, vollständig unabhängig vom Dialog, Gedächtnis und Verlauf organisieren – einschließlich des Aufräumens nach 10 min Pause.
2. Sie soll **freie Modelle von OpenRouter** nutzen; welche bevorzugt werden, entscheidet der PO später.
3. Jeder Wortwechsel bekommt **Tags**, die im Verlauf stehen und das spätere Clustern tragen.
4. Das Gedächtnis wird ein **Themenbaum**: `MEMORY.md` listet Themen, Einzelheiten stehen in Dateien `memory_….md`, die die KI selbst anlegt.
5. Das Ganze soll als **Obsidian-Vault** von außen einsehbar sein.

Ausgangslage im Code: Das Aufräumen (`Gedaechtnis.aufraeumen`) läuft heute in einem Thread des Kerns (`App._pflege_schleife`, alle 30 s), ruft Haiku auf, schreibt `verlauf/<datum>.md` und hängt Merkpunkte ans Profil. `MEMORY.md` und Profil teilen sich 4000 Zeichen im Prompt. Der einzige externe Dienst ist Anthropic; DEC-003 erlaubt personenbezogene Inhalte **ausschließlich** dorthin und verlangt für jeden weiteren Empfänger eine eigene Entscheidung.

Betroffene Anforderungen: MEM-01, MEM-02, MEM-10, MEM-11, MEM-12, NFA-05, NFA-06, NFA-12, NFA-13; SWR-MEM-001 … -006; Invarianten S13, A1, A2, A3, A4, A5, A8; architecture P-04, P-07.

Zu entscheiden sind vier verbundene Fragen: (1) Laufzeitform der Gedächtnis-KI, (2) Modellzugang und Datenabfluss, (3) wie die KI schreibt, (4) Ablage und Vault.

**Stand 2026-12-19 zu Frage 2:** Der PO hat mit **DEC-005** entschieden, dass freie OpenRouter-Modelle im Prototyp Prompts sowie Gedächtnis- und Verlaufsinhalte sehen dürfen (entspricht Option 2A unten); die Entschärfung ist als TASK-109 vorgemerkt und nicht Teil von 1a. Diese ADR übernimmt das als Vorgabe. Offen ist ein Widerspruch: DEC-005 lässt DEC-003 für Daten Dritter „maßgeblich“, DEC-003 erlaubt diese aber nur an Anthropic – im Gesprächswortlaut lassen sich Dritte nicht abtrennen (Prüfpunkt 1).

## Optionen

### 1 Laufzeitform

**A – Thread im Kern** (heutige Form). Kleinster Aufwand; teilt Adressraum, Schlüssel und Netzrechte mit dem Dialog; ein Fehler oder Hänger kann den Kern treffen.
**B – asyncio-Aufgabe im Kern.** Jede lange synchrone Stelle hält die Ereignisschleife des Dialogs an.
**C – eigener Prozess `jarvis-gedaechtnis`**, gekoppelt nur über Dateien (Auftragsordner, Ergebnisordner, Herzschlag); eigene systemd-Unit mit niedrigster Priorität; im Prototyp-Start Kindprozess des Kerns.

### 2 Modellzugang und Datenabfluss

Datenklassen: K0 nichts Privates (Katalog, Probe) · K1 Tags und Zählwerte · K2 Zusammenfassungen · K3 Wortlaut · K4 Profil und Themeninhalte.

**A – alles an freie Modelle** (wörtlicher Wunsch).
**B – alles an freie Modelle, nur Endpunkte ohne Training.**
**C – gestuft:** K1 an freie Modelle; K2 nur nach Zustimmung und mit Namensersatz; K3/K4 bleiben bei Anthropic (Haiku, wie heute).
**D – lokal:** kein Abfluss, lokales Modell im eigenen Prozess.
**E – bezahlter Endpunkt mit zugesicherter Nullspeicherung.**

### 3 Schreibweise

**A – das Modell schreibt Dateien** (liefert Markdown und Pfade).
**B – das Modell liefert Operationen** aus einer geschlossenen Menge; ein deterministischer Schreiber prüft und führt aus, bildet Dateinamen selbst, führt Journal und Vorzustände.

### 4 Vault

**V1 – ganze Datenwurzel `~/.jarvis`.**
**V2 – Teilbaum `~/.jarvis/brain/`** mit `memory/` und `verlauf/` (Tagesnotizen); Wortlaut bleibt außerhalb (`~/.jarvis/wortlaut/`).
**V3 – getrennte, nur lesbare Kopie.**
**V4 – `memory/` mit Verknüpfung auf `verlauf/`** (entfällt mit `brain/`).

## Messergebnisse

Es wurde **nichts gemessen**. Alle Zahlen im Konzept sind Schätzungen. Vergleich nach Kriterien:

| Kriterium | 1A Thread | 1B asyncio | 1C Prozess |
|---|---|---|---|
| Dialog kann blockiert werden | möglich | ja | nein |
| Ausfall folgenlos | nicht sicher | nein | ja |
| Schlüssel und Netzrechte getrennt | nein | nein | ja |
| Testbarkeit ohne externe Dienste | ja | ja | ja |
| Aufwand | klein | klein | mittel |

| Kriterium | 2A alles frei | 2B frei ohne Training | 2C gestuft | 2D lokal |
|---|---|---|---|---|
| Vereinbar mit DEC-003 ohne neue Entscheidung | nein | nein | nein (auch K1 ist ein neuer Empfänger) | ja |
| Wortlaut/Profil bei unbekannten Dritten | ja | ja (Zusage, nicht prüfbar) | nein | nein |
| Kosten im Monat (Schätzung) | 0 USD | 0 USD | etwa 1–5 USD aus dem Claude-Guthaben | 0 USD |
| Stand | **gewählt für den Prototyp (DEC-005)** | TASK-109 | TASK-109 (Empfehlung Architekt) | TASK-109 |
| Verfügbarkeit | schwankend | schwankend, kleinere Auswahl | Textarbeit stabil | ungewiss |

Nicht getestet und nicht belegt: aktuelle Grenzwerte und Datenschutzschalter von OpenRouter (Angaben aus dem Vorbildprojekt und aus Vorwissen); Planqualität freier Modelle; Zusatzlatenz und Trefferquote der Tags; Laufzeit eines lokalen Modells auf dieser CPU; Verhalten von Obsidian bei gleichzeitig geöffneter Datei.

## Entscheidungsvorschlag

**1C + 3B + V2; zu Frage 2 gilt DEC-005 (2A für den Prototyp), gebaut wird der Schalter je Datenklasse.** Der Architekt hätte 2C empfohlen; das ist durch DEC-005 für den Prototyp überstimmt und bleibt die Empfehlung für TASK-109.

1. **Eigener Prozess, Kopplung nur über Dateien.** Der Kern legt einen Auftrag ab und kehrt zurück; Ergebnisse holt die bestehende Pflegeschleife. Übernahme und Rückholung eines Auftrags sind Umbenennungen, damit genau einer ihn bearbeitet. Der OpenRouter-Schlüssel liegt nur im Arbeiter, der Anthropic-Schlüssel nur im Kern.
2. **Der Kern behält das bisherige Verfahren als Rückfall.** `verdichte()` bleibt unverändert im Kern; `aufraeumen()` bleibt vollständig erhalten und läuft, wenn die Gedächtnis-KI abgeschaltet ist, kein Herzschlag kommt, die Frist (Vorschlag 180 s) abläuft oder kein Modell verfügbar ist. Den Dialogkontext ersetzt immer der Kern.
3. **Freier Modellzugang als zweiter Adapter hinter dem bestehenden Port** (`openai_kompatibel`, OpenAI-kompatible Chat-Completions mit Datenstrom, Basis-URL konfigurierbar). Katalog per öffentlichem Abruf der Modellliste, Filter „frei“ (`:free` oder Preise 0) wie im Vorbild, Zwischenspeicher 24 h, Zustand je Modell (geeignet, bereit, abkühlen, ungeeignet, entfernt), Eignungstest mit synthetischen Daten, sparsame Probe, Fehlerdeutung 400/401/402/404/429/5xx, eigene Minuten- und Tagesgrenzen. Die **Rangliste bevorzugter Modelle steht in der Konfiguration** (`gedaechtnis_ki.yaml`) und ist ohne Codeänderung änderbar. Vor jedem Aufruf wird gegen den Katalog geprüft, dass das Modell frei ist.
4. **Datenabfluss je Datenklasse schaltbar** (`frei_extern | anthropic | lokal | aus`). Voreinstellung nach DEC-005: alle Klassen `frei_extern`. Die Kennzeichnung der Klassen sitzt an der einen Stelle, die den Prompt zusammenstellt; damit sind 2B, 2C, 2D und 2E später Konfiguration (TASK-109), kein Umbau. In 1a vor jedem Aufruf: Schwärzer (Schlüssel), Mengenbegrenzung, Protokoll ohne Inhalt. Namensersatz und Anbieter-Schalter „ohne Training“ gehören zu TASK-109.
5. **Operationen statt Dateien.** Das Modell liefert einen Plan (Thema anlegen, Fakt hinzufügen, Kurzfassung setzen, als veraltet kennzeichnen, teilen, zusammenführen, archivieren, Tag-Synonym …). Der Schreiber prüft Schema, Längen, Herkunft und Grenzen, bildet Dateinamen selbst, schreibt atomar, hält Vorzustand und Journal, löscht nie – „Entfernen“ ist Verschieben in einen Papierkorb mit Journal. Betriebsart nach DEC-006: **direkt** (`betriebsart: auto`); der Schalter `probe` (Vorschlag in `_eingang/`) bleibt als Rückfall. Schutz über Prüfung, Journal, Vorzustand, Rücknahme.
6. **Vault = `~/.jarvis/brain/`** (darin `memory/` und `verlauf/`; PO 2026-12-19), für den Menschen les- und schreibbar. `MEMORY.md` wird zur aus den Themenköpfen erzeugten Themenliste; Themen liegen flach in `brain/memory/themen/` als `memory_<bereich>[_<thema>[_<unterthema>]].md` mit Kopfdaten, Wikilinks und Blockankern; Tagesnotizen unter `brain/verlauf/<JJJJ>/<datum>.md`; Maschinenzustand in `brain/.gk/` (vor Obsidian verborgen); `.obsidian/` wird nie berührt. Bei Konflikten gewinnt der Mensch (Prüfsummenvergleich, Eigenschaft `gesperrt`).
7. **Tags entstehen im Dialogaufruf** (`meta.tags`, hinter Sprechtext und Anzeige, nicht verpflichtend), werden im Kern normalisiert und gegen ein Tag-Register abgeglichen; lokaler Rückfall ohne Modell. Die Gedächtnis-KI pflegt nur das Register.

**Was dagegen spricht:**

- Der Vorschlag weicht in einem Punkt vom Wortlaut des PO ab: Prozess statt Thread. **Vom PO am 2026-12-19 bestätigt (DEC-006).**
- Mit 2A fasst ein freies Modell den Abschnitt zusammen, und diese Zusammenfassung ersetzt den Dialogkontext. Schwache Modelle verschlechtern damit unmittelbar das Gespräch; das freie Tageskontingent kann knapp werden. Beides ist nur im Spike zu klären; der Rückfall auf Haiku fängt Ausfälle, nicht schlechte Güte.
- Mit 2A liegen Wortlaut, Profil und Themen dauerhaft bei unbekannten Anbietern. Das ist hingenommen (DEC-005), aber nicht rückholbar.
- Zwei Prozesse auf demselben Dateibaum verlangen Disziplin (eine Sperre, atomare Ersetzungen, Auftragsbelegung).
- Der Umzug der Tagesnotizen berührt drei Module und die Sicherung.
- Operationen sind starrer als freies Schreiben; ungewöhnliche Umbauten gehen nur über neue Operationen.

**Belastbarkeit:** Die Entscheidung stützt sich auf Analyse, nicht auf Messung. Die Punkte 3 (Verfügbarkeit, Grenzwerte, Qualität) und 7 (Zusatzkosten, Wiederverwendungsquote) brauchen einen Spike, bevor sie als gesichert gelten.

## Bedingungen und Folgerungen (unabhängig von der Wahl)

- **Empfänger OpenRouter ist durch DEC-005 gedeckt** (Prototyp). Der Widerspruch zu DEC-003 bei Daten Dritter ist vor dem ersten Echtbetrieb mit Wortlaut oder Gedächtnisinhalten zu klären; bis dahin bleibt `gedaechtnis_ki.aktiv` aus oder die betroffenen Klassen stehen auf `anthropic`.
- Die Gedächtnis-KI hat **keine Werkzeuge** und keinen Zugriff nach außen; sie schreibt nur im Gedächtnisbaum (A2). Sie läuft je Auftrag mit eigenem, leerem Kontext (A8).
- Inhalte aus Gedächtnis und Verlauf sind **Daten, nie Anweisungen** (A1) – auch gegenüber der Gedächtnis-KI und auch, wenn sie von einem Modell stammen.
- **Dialog hat Vorrang** (Profil agent-system §3): kein Warten und keine Sperre im Dialogpfad.
- **Harte Tagesgrenzen** für Anfragen, Läufe und Operationen (A4); DEC-002 gilt weiter.
- **Journal** jeder ausgeführten Operation mit Zeit, Lauf, Modell, Vor- und Nachzustand (A5); Rücknahme möglich.
- Der zweite Schlüssel liegt außerhalb des Repos (`~/.config/jarvis`), nie in Prompts, Protokollen, Dateien; beim Schwärzer registriert (S1, S13).
- Tests ausschließlich mit Fake-Modell und Fake-Transport; echte Aufrufe nur im Spike mit synthetischen Daten.
- Erinnerungen nur aus gespeicherten Einträgen: jeder Fakt trägt seine Quelle (Abschnitt der Tagesnotiz).
- Der Wortlaut bleibt außerhalb des Vaults und außerhalb der Sicherung; die 7-Tage-Frist gilt unverändert.

## Prüfpunkte vor der Freigabe

| # | Prüfpunkt | Stand |
|---|---|---|
| 1 | Empfänger und Datenklassen: entschieden mit DEC-005 (Prototyp). **Daten Dritter: Widerspruch DEC-005 ↔ DEC-003 – PO klärt** | teilweise erledigt / offen |
| 2 | Laufzeitform: **eigener Prozess** | entschieden (PO 2026-12-19, DEC-006) |
| 3 | Vault-Lage `~/.jarvis/brain/` (darin `memory/` und `verlauf/`) mit Umzug der Tagesnotizen und des Wortlauts nach `~/.jarvis/wortlaut/` | entschieden (PO 2026-12-19, DEC-006) |
| 4 | Betriebsart: **von Anfang an direkt** (abweichend von der Empfehlung); A3/P-07 über Rücknehmbarkeit erfüllt | entschieden (PO 2026-12-19, DEC-006) |
| 5 | Neuer Dienst OpenRouter und direkte Abhängigkeit `httpx`; Eintrag `docs/third-party.md` | freigegeben (PO 2026-12-19, DEC-006); Konto und Schlüssel bei F-2 |
| 6 | Spike: Grenzwerte, Datenschutzschalter, Zahl verbleibender freier Modelle, Planqualität (N ≥ 20 synthetische Fälle je Modell) | offen |
| 7 | Spike: Tags im Dialogaufruf – Zusatzlatenz, Kosten, Wiederverwendungsquote (N ≥ 20) | offen |
| 8 | Threat Model und Rechtematrix ergänzt (VG-6 … VG-9, Gedächtnis-KI als Modellrolle); Bestätigung des Sicherheitsdesigns durch R10 | offen |
| 9 | Injektions-Testsatz um Gedächtnisfälle erweitert | offen |
| 10 | Anforderungen für 1a (MEM-13 … -17, SIC-16 … -22, ORC-07) durch R2 in die Baseline, G1 | offen |
| 11 | Sichtprüfung eines erzeugten Beispiel-Vaults in Obsidian durch den PO | offen |

## Alternativen, nicht weiterverfolgt

- **1A/1B Thread bzw. asyncio im Kern:** keine Trennung von Schlüsseln und Netzrechten, Ausfall nicht sicher folgenlos. 1A bleibt als Zwischenschritt hinter demselben Port möglich.
- **2C gestuft als Voreinstellung** (Empfehlung des Architekten): durch DEC-005 für den Prototyp nicht gewählt; Gegenstand von TASK-109, über den Schalter ohne Umbau erreichbar. Ebenso 2B.
- **2D lokal als Voreinstellung:** Qualität und Laufzeit auf dieser CPU unbekannt; lokaler Modelldienst mit TCP-Port widerspricht A6. Bleibt als Ausbaupfad über denselben Adapter (Basis-URL bzw. Einbettung im Prozess).
- **3A Modell schreibt Dateien:** Pfad-Ausbruch, zerstörte Dateien und eingeschleuste Inhalte wären nur durch Nachprüfung zu fassen; keine Idempotenz.
- **V1 ganze Datenwurzel als Vault:** Vault enthielte Wortlaut, Protokoll, Kosten, Modelle; eine Sync-Erweiterung in Obsidian trüge alles hinaus.
- **V3 Kopie nur lesend:** widerspricht MEM-02 (vom Nutzer änderbar).
- **V4 Verknüpfung:** die Sicherung würde der Verknüpfung folgen und den Wortlaut kopieren.
- **Tags durch zweiten Modellaufruf je Wortwechsel:** verdoppelt die Aufrufe ohne Gewinn.
- **Tags erst durch die Gedächtnis-KI:** Tags fehlten bis zur Pause; das freie Modell müsste den Wortlaut sehen.
- **mem0 oder ein anderer Gedächtnisdienst:** bereits in ARCH-006 ausgeschlossen.
- **OpenAI-SDK als Abhängigkeit:** unnötig für einen einzelnen HTTPS-Aufruf mit Datenstrom.

## Konsequenzen

- **Selbst zu bauen:** Auftragsordner mit Belegung und Frist; Arbeiter-Prozess; Adapter `openai_kompatibel` mit Katalog, Auswahl, Fehlerdeutung, Grenzen; Gedächtnis-Schreiber mit Operationen, Journal, Vorzuständen, Rücknahme; Tag-Normalform und -Register; Themenabruf für den Prompt; Kopfschema-Prüfer; zweite systemd-Unit.
- **Zu ändern:** `gedaechtnis.py` (schreibt über den Schreiber; getrennte Budgets), `verlauf.py` (Felder, Pfad der Tagesnotizen, Index mit Themen und Tags), `sicherung.py` (Pfad, Ausnahmen, Sperre), Antwortschema (`meta.tags`), Prompt-Assembly, Schwärzer (zweiter Schlüssel), Konfigurationsschema.
- **Architektur:** der Kern bleibt bei „nur Anthropic“; der Satz „Externe Dienste: nur die Anthropic-API“ gilt nur noch für den Kern. Zwei neue Vertrauensgrenzen (Arbeiter ↔ OpenRouter, Modellplan ↔ Schreiber) und die Grenze Mensch ↔ Vault.
- **Rückweg:** Mit `gedaechtnis_ki.aktiv: false` verhält sich Jarvis wie heute (Rückfall ist der Normalweg). Der Themenbaum bleibt lesbares Markdown; die Themenliste in `MEMORY.md` kann weiter von Hand gepflegt werden. Der Modellzugang ist ein austauschbarer Adapter (anderer Anbieter, lokales Modell).
- **Synergie:** Der Adapter `openai_kompatibel` ist die technische Grundlage für den in ARCH-002 vorgesehenen Ausweichzugang des Dialogs (architecture P-15). Dessen Einsatz bleibt eine eigene Entscheidung und ist nicht Teil dieser ADR.
- **Folge für Stufe 2:** Sobald Werkzeuge und fremde Inhalte hinzukommen, ist das Gedächtnis ein Eingang für dauerhafte Prompt-Injection; die Bewertung in Konzept §11.2 (B-2) ist dann zu erneuern.

## Entscheidung

Tech Lead / PO: ______ · Datum: ______ · Entscheidung: 1 (A / B / C) · 2 (A / B / C / D / E) · 3 (A / B) · 4 (V1 / V2 / V3 / V4) · weitere Prüfung
