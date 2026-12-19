# Jarvis – Konzept Ausbaustufe 1a: Dateiausgabe, Metadaten und Gedächtnis-KI

| | |
|---|---|
| Status | **Entwurf, Entscheidungen des PO eingearbeitet (2026-12-19, DEC-006)**; G2-Freigabe steht aus. Entschieden: eigener Prozess, Vault `~/.jarvis/brain/` (mit `memory/` und `verlauf/`), Betriebsart „direkt“, OpenRouter und `httpx` freigegeben. Offen: Daten Dritter (F-1) vor dem Echtbetrieb |
| Stand | 2026-12-19 |
| Auftrag | PO 2026-12-19: Stufe 1a zwischen Stufe 1 (Unterhaltung) und Stufe 2 (Arbeitsspur, E-Mail) |
| Zugehörig | ADR-Entwurf `docs/adr/ARCH-011-gedaechtnis-ki.md` |
| Grundlage | `docs/architecture.md`, ARCH-002, ARCH-003, ARCH-006, ARCH-010, DEC-002, DEC-003, DEC-004, `docs/requirements.md` (MEM-*, SIC-*), `docs/data-model.md`, `process/docs/06_Security_Invarianten.md`, Profil `agent-system`; Code `src/jarvis/core/gedaechtnis.py`, `verlauf.py`, `protokoll.py`, `src/jarvis/sicherung.py`, `src/jarvis/pfade.py`, `src/jarvis/app.py`; Vorbild `PRG_Android/CloudLLMTest` |
| Nicht Teil von 1a | Arbeitsspur (Weg C), SPIKE-104, MCP, E-Mail, zweiter Kanal (TASK-105) – bleiben Stufe 2 |

> Dieses Dokument ändert nichts am Bestand. Es wurde kein Code geändert, kein Ticket angelegt, kein Netzaufruf ausgeführt und kein Schlüssel gelesen. Angaben zu OpenRouter (Grenzwerte, Datenschutzschalter) stammen aus dem Vorbildprojekt und aus Vorwissen; sie sind **nicht gegen die aktuelle Anbieter-Dokumentation geprüft** und in Abschnitt 19 als Prüfpunkt geführt.

---

## 1 Ziel und Abgrenzung

### 1.1 Ziel

Stufe 1a macht aus dem reinen Gesprächspartner einen Assistenten, der **Ergebnisse hinterlässt** und dessen **Gedächtnis sich selbst ordnet**:

1. **Dateiausgabe:** Jarvis legt auf Wunsch Dateien für den Nutzer in genau einem Ausgabeordner ab (Standard Markdown und PDF).
2. **Metadaten:** Jeder Wortwechsel bekommt Stichworte (Tags). Sie stehen im Verlauf, nicht in der Anzeige.
3. **Gedächtnis-KI:** Ein vom Dialog entkoppelter Hintergrund-Arbeiter ordnet Verlauf und Langzeitgedächtnis nach Themen, legt Themen- und Unterthemendateien an und pflegt das Tag-Vokabular. Er nutzt nach Möglichkeit freie Modelle von OpenRouter.
4. **Obsidian:** Der Gedächtnisbaum ist ein Obsidian-Vault, den der PO von außen ansehen und ändern kann.
5. **Ausblick:** Die Anzeige bekommt einen Vorbehalt für SVG.

### 1.2 Abgrenzung

| Gehört zu 1a | Gehört nicht zu 1a |
|---|---|
| Lokale Aktion „Datei schreiben“ im Kern (kein Werkzeug der Arbeitsspur) | Dateien lesen, ändern, überschreiben, löschen; beliebige Pfade; Dokumente bearbeiten (ANZ-06/07, WZ-07) |
| Tags je Wortwechsel, Tag-Register | Suche nach Bedeutung mit Vektoren (MEM-04, Stufe 4) |
| Gedächtnis-KI ohne Werkzeuge, schreibt nur im Gedächtnisbaum | Agent SDK, MCP, Unteragenten, Web (Stufe 2+) |
| Freier Modellzugang (OpenRouter) **nur für den Hintergrund** | OpenRouter als Ausweichzugang des Dialogs (architecture P-15, eigene Entscheidung) |
| Obsidian-taugliche Ablage | Obsidian als Werkzeug (WZ-05, Vault `~/Dokumente/Obsidian`, Stufe 3) |
| Schnittstellenvorbehalt SVG | SVG-Anzeige selbst (ANZ-03, Stufe 3) |

### 1.3 Was 1a an bestehenden Festlegungen berührt

| Festlegung | Wirkung von 1a | Folge |
|---|---|---|
| RB-07 „Stufe 1 hat keine Werkzeuge“ | Bleibt wahr: „Datei schreiben“ ist eine **lokale Aktion** wie `verlauf_zeigen` (architecture §5.3), aber die erste **schreibende** | Rechteprüfung ARCH-041 bekommt die erste Regel jenseits „nur lesen“ |
| architecture §2 „Externe Dienste: nur die Anthropic-API“ | **Gebrochen**, sobald ein freies Modell genutzt wird | PO-Entscheidung, Threat Model, `third-party.md` |
| DEC-003 „Empfänger ausschließlich Anthropic; jeder weitere Empfänger braucht eine eigene Entscheidung“ | **Direkt betroffen** | **DEC-005 liegt seit 2026-12-19 vor** (Abschnitt 3, E-1); offen bleibt der Umgang mit Daten Dritter (Frage F-1) |
| Invariante S13 (keine personenbezogenen Daten Dritter an Cloud-Modelle) | Abweichung bisher nur für Anthropic erlaubt (DEC-003); DEC-005 lässt DEC-003 für Daten Dritter ausdrücklich „maßgeblich“ | **Widerspruch**, vom PO zu klären (Frage F-1) |
| architecture P-07 / Invariante A3 (Schreiben ohne Aufsicht nur als Entwurf) | Die Gedächtnis-KI schreibt mehr und struktureller als das heutige Aufräumen | Betriebsart „Vorschlag/Auto“ (E-6) |
| ARCH-006 „Jarvis ändert MEMORY.md nur durch Anhängen“ | `MEMORY.md` wird zur von Jarvis gepflegten Themenliste | ARCH-011 ergänzt ARCH-006 |
| DEC-002 (Obergrenze 30 Aufräumläufe je Tag) | gilt weiter, wird um Tagesgrenzen der Gedächtnis-KI ergänzt | Abschnitt 7.7 |

---

## 2 Ausgangslage (Bestand, aus dem Code gelesen)

| Punkt | Ist-Stand | Bedeutung für 1a |
|---|---|---|
| Datenwurzel | `~/.jarvis` bzw. `JARVIS_HOME` (`pfade.py`) | bleibt |
| Gedächtnis | `memory/MEMORY.md`, `memory/users/<nutzer>.md`, `memory/journal.jsonl`; beide Markdown-Dateien gehen als **ein** Block bis `kontext_max_zeichen = 4000` in jeden Prompt, danach wird abgeschnitten | wächst `MEMORY.md`, fällt heute das Profil hinten heraus → getrennte Budgets nötig (Abschnitt 9.6) |
| Aufräumen | `Gedaechtnis.aufraeumen()`: ein Haiku-Aufruf (Zusammenfassung + Zeilen `MERKEN:`), schreibt `verlauf/<datum>.md` (Abschnitt `## HH:MM`) und hängt Merkpunkte ans Profil; ersetzt den Dialogkontext durch die Zusammenfassung. Höchstens 30 Läufe je Tag, höchstens 5 Merkpunkte | wird in „Verdichten“ (Kern) und „Organisieren“ (Gedächtnis-KI) getrennt (Abschnitt 7.3) |
| Auslöser | `App._pflege_schleife`: **eigener Thread**, alle 30 s `orchestrator.pflege()`; zusätzlich beim Beenden (Frist 20 s) | der „separate Thread“ existiert bereits; er trägt aber weder Absturz noch getrennte Schlüssel (E-2) |
| Wortlaut | `wortlaut/<datum>.jsonl`, Zeile `{ts, rolle, text}`, 7 Tage | bekommt `id`, `tags`, `zu`, `art`, `abschnitt` (Abschnitt 8.2) |
| Suche | `index.sqlite`, FTS5 über Tageszusammenfassungen (`z`) und Wortlaut (`w`), Abgleich über Änderungszeit und Größe | wird um Themen und Tags erweitert (Abschnitt 9.9) |
| Sicherung | `sicherung.py` kopiert `memory/` vollständig, `verlauf/*.md`, `kosten.json`; nie den Wortlaut; 14 Stände | kopiert den neuen Baum unter `memory/` automatisch mit (Abschnitt 9.10) |
| Schwärzer | ersetzt registrierte Werte und Muster `sk-ant-…` | Muster für OpenRouter-Schlüssel und Registrierung des zweiten Schlüssels fehlen |
| Modell-Gateway | Port `ModellAdapter` mit Ereignissen `TextTeil/Fertig/Fehler/Abgebrochen`, Fehlerarten `offline, zeitlimit, ueberlastet, auth, ungueltig`; einziger Adapter Anthropic | ein OpenAI-kompatibler Adapter passt ohne Änderung am Port |
| Antwortformat | `<sprechtext>`, `<anzeige>`, `<meta>`; `meta.lokale_aktion` ∈ {`verlauf_zeigen`, `verlauf_suchen`}; `meta.thema` (≤ 60 Zeichen) | `meta` bekommt `tags`; `lokale_aktion` bekommt `datei_schreiben` |
| Abweichung Doku ↔ Code | `docs/data-model.md` beschreibt `zustand.sqlite` und ein reicheres Wortlautformat; gebaut sind `kosten.json`, `journal.jsonl` und das schlanke Format (Rückbau TASK-089) | dieses Konzept setzt auf dem **Code** auf; `data-model.md` ist nachzuziehen (Abschnitt 17) |

---

## 3 Entscheidungsvorlagen

Jede Vorlage nennt Optionen, Bewertung und Empfehlung. **Entschieden wird vom PO**; der Architekt gibt nichts frei.

### E-1 Datenabfluss an freie OpenRouter-Modelle (wichtigste Entscheidung)

> **Stand 2026-12-19 – vom PO entschieden (DEC-005):** Für den **Prototyp** dürfen freie OpenRouter-Modelle die Prompts sowie Gedächtnis- und Verlaufsinhalte sehen, die die Gedächtnis-KI ihnen übergibt; Protokollierung und Training durch die Anbieter sind bewusst hingenommen. Das entspricht **Option A**. Geheimnisse gehen weiterhin nie hinaus; die Überarbeitung (Datenminimierung, Opt-in je Datenklasse, Datenschutzschalter, lokale Alternative) ist als TASK-109 vorgemerkt und **nicht** Teil von 1a.
> Die Analyse unten ist die Grundlage für TASK-109 und bleibt deshalb stehen. Die Empfehlung des Architekten (Option C) ist damit für den Prototyp **überstimmt**; sie wird nicht stillschweigend umgesetzt.
> **Offen geblieben:** DEC-005 sagt „Daten Dritter: DEC-003 bleibt maßgeblich“. DEC-003 erlaubt Daten Dritter aber ausschließlich an Anthropic. Wortlaut und Zusammenfassungen enthalten zwangsläufig Angaben über Dritte und lassen sich technisch nicht sauber davon trennen. Beides zugleich ist nicht erfüllbar → Frage F-1.

**Sachlage, ehrlich:**

- Freie Modelle auf OpenRouter werden von wechselnden Drittanbietern betrieben. Ein Teil dieser Anbieter **speichert Eingaben und nutzt sie zum Training**; teils dürfen Eingaben veröffentlicht werden. Nach bisherigem Kenntnisstand lässt sich im OpenRouter-Konto einstellen, ob solche Endpunkte überhaupt benutzt werden dürfen – schaltet man sie ab, **schrumpft die Auswahl freier Modelle deutlich** (Prüfpunkt, Abschnitt 19).
- Was die Gedächtnis-KI verarbeiten soll, ist das Privateste im ganzen System: Gesprächswortlaut, Zusammenfassungen, das Nutzerprofil – einschließlich Angaben über Dritte (Familie, Gäste, Stimmen aus Fernseher und Radio, DEC-003).
- Der Schwärzer entfernt heute nur API-Schlüssel. Er erkennt **keine** Namen, Adressen, Gesundheits- oder Finanzangaben. Ein vorgeschalteter Namensersatz (Abschnitt 11.4) hilft nur bei **bekannten** Namen; Inhalte bleiben oft auch ohne Namen zuordenbar.
- Einmal abgeflossene Daten sind nicht rückholbar. Das Risiko ist dauerhaft, der Nutzen laufend.
- **Der Kostenvorteil ist klein.** Das heutige Aufräumen kostet mit Haiku geschätzt 0,003–0,005 USD je Lauf; bei realistisch 5–15 Läufen am Tag sind das rund 0,5–2 USD im Monat (Schätzung, nicht gemessen; Abschnitt 15). Dem steht der Abfluss des gesamten Gesprächsinhalts gegenüber.

**Datenklassen** (Grundlage der Entscheidung):

| Klasse | Inhalt | Beispiel | Schutzbedarf |
|---|---|---|---|
| K0 | nichts Privates | Modellliste abrufen, Verfügbarkeitsprobe „Antworte mit genau: OK“ | keiner |
| K1 | Tags, Zählwerte, Datumsangaben, Themennamen | `technik/linux` 14-mal, zusammen mit `cron` 9-mal | niedrig (verrät Interessen, keine Inhalte) |
| K2 | Zusammenfassungen von Abschnitten, mit Namensersatz | „Der Nutzer hat mit P1 über den Urlaub im Juli gesprochen.“ | mittel bis hoch |
| K3 | Wortlaut des Gesprächs | alles Gesagte | hoch |
| K4 | Profil, Merkpunkte, Themendateien | Vorlieben, feste Daten, Gesundheit, Familie | hoch (verdichtet, dauerhaft) |

**Optionen:**

| Option | Was geht an freie Modelle | Wer verarbeitet den Rest | Kosten | Risiko |
|---|---|---|---|---|
| A – Alles frei (wörtlicher Wunsch) | K1–K4 | – | 0 | hoch: Wortlaut und Profil bei unbekannten Dritten, ggf. Training |
| B – Frei nur ohne Training | K1–K4, aber nur Endpunkte ohne Training/Veröffentlichung (Kontoschalter + Anfrageparameter) | – | 0 | mittel bis hoch: Zusage des Anbieters, nicht prüfbar; Auswahl klein, Ausfälle häufiger |
| **C – Gestuft (Empfehlung)** | **K1 immer**, K2 nach Zustimmung und mit Namensersatz, **K3/K4 nie** | Haiku wie heute (Anthropic, durch DEC-003 gedeckt) | wie heute für die Textarbeit, 0 für Ordnen und Tags | niedrig für K1, mittel für K2 |
| D – Lokal | nichts | lokales Modell im eigenen Prozess (kein TCP-Port, A6) | 0, aber CPU-Last und Wartezeit | sehr niedrig; Qualität und Laufzeit ungewiss (Spike nötig) |
| E – Bezahlt mit Nullspeicherung | K1–K4 an einen bezahlten OpenRouter-Endpunkt mit zugesicherter Nullspeicherung | – | Cent-Bereich, eigenes Guthaben | niedrig bis mittel; widerspricht „frei“ und „nichts zukaufen“ nur für Claude |

**Empfehlung des Architekten (für TASK-109, nicht für den Prototyp): C, technisch so gebaut, dass A, B, D und E reine Konfiguration sind.** Je Datenklasse gibt es einen Schalter mit den Werten `frei_extern | anthropic | lokal | aus` (Abschnitt 11.3). **Für 1a wird nur die Kennzeichnung der Datenklassen an der einen Stelle gebaut, die den Prompt zusammenstellt, samt Schalter; die Voreinstellung folgt DEC-005 (alle Klassen `frei_extern`).** Damit ist TASK-109 später eine Änderung der Konfiguration und kein Umbau, und der PO sieht in einer Datei, was hinausgeht.

Was C bedeuten würde: Das freie Modell übernähme nur **Ordnen, Clustern, Tag-Pflege und Benennen** (K1, auf Wunsch K2); das **Zusammenfassen des Wortlauts** und das **Schreiben von Fakten** bliebe bei Haiku. Mit DEC-005 (Option A) macht das freie Modell dagegen **alles**, auch die Zusammenfassung, die anschließend den Dialogkontext ersetzt – die Güte dieser Zusammenfassung wirkt damit unmittelbar auf das Gespräch und ist im Spike zu belegen (Prüfpunkt P-3).

**Vom PO noch zu entscheiden:** Umgang mit Daten Dritter (Widerspruch DEC-005 ↔ DEC-003, Frage F-1); OpenRouter-Konto und dessen Datenschutzschalter (F-2); neuer Dienst in `third-party.md`.

### E-2 Thread oder Prozess für die Gedächtnis-KI

| Kriterium | A – Thread im Kern (wie heute `_pflege_schleife`) | B – asyncio-Aufgabe im Kern | **C – eigener Prozess `jarvis-gedaechtnis`** |
|---|---|---|---|
| Dialog kann blockiert werden | möglich (GIL bei JSON/Markdown-Arbeit, gemeinsame Sperren, gemeinsamer Speicher) | ja, jede lange synchrone Stelle hält die Ereignisschleife an | nein (eigener Adressraum; Priorität `Nice=19`, CPU-Klasse `idle`) |
| Absturz oder Hänger der KI | kann den Kern mitreißen (Speicher, unbehandelte Ausnahme im Thread bleibt unbemerkt) | reißt den Kern mit | folgenlos; systemd startet neu |
| Trennung der Schlüssel | beide Schlüssel in einem Prozess | dto. | **OpenRouter-Schlüssel nur im Arbeiter, Anthropic-Schlüssel nur im Kern** |
| Netzrechte | Kern spricht dann mit zwei Anbietern | dto. | Kern bleibt bei „nur Anthropic“; Arbeiter darf nur OpenRouter |
| Dateirechte einschränkbar | nein | nein | ja (systemd: Schreibzugriff nur Gedächtnisbaum und eigener Zustand) |
| Testbarkeit | gut | gut | gut (reine Dateischnittstelle, Fake-Modell) |
| Aufwand | sehr klein | klein | mittel: Auftragsordner, Sperren, zweite Unit |
| Entspricht dem Wunsch „vollkommen unabhängig“ | teilweise | nein | **ja** |

**Empfehlung: C – eigener Prozess**, verbunden mit dem Kern **nur über Dateien** (kein Socket, kein Port, keine gemeinsame Sperre im Dialogpfad). Der PO sprach von „separatem Thread“; gemeint ist Unabhängigkeit, und die liefert erst der Prozess. Für den Prototyp-Start (`python -m jarvis`) startet der Kern den Arbeiter als Kindprozess mit geschwärzter Umgebung; im Dauerbetrieb ist es eine eigene systemd-Unit (Muster ARCH-007, wie `jarvis-sicherung`).

Rückfall, falls der PO den Aufwand scheut: Variante A als erste Ausbaustufe hinter demselben Port (`GedaechtnisArbeiter`), der Wechsel auf C ist dann ein Adaptertausch. Der Nachteil (beide Schlüssel in einem Prozess) bleibt bis dahin bestehen.

### E-3 Wie entstehen die Tags

| Option | Beschreibung | Latenz bis zum ersten Satz | Mehrkosten | Bewertung |
|---|---|---|---|---|
| **T1 – im selben Aufruf** | Feld `meta.tags` im bestehenden Antwortformat; `<meta>` kommt im Strom **nach** Sprechtext und Anzeige | **0** | rund 25 Ausgabe-Token + rund 250 zwischengespeicherte Eingabe-Token je Antwort ≈ 0,00015 USD (Schätzung) | erfüllt „mit jeder Anfrage und jeder Aussage“; kein zweiter Aufruf |
| T2 – zweiter Haiku-Aufruf je Wortwechsel | getrennte Tag-Anfrage | 0 | verdoppelt die Zahl der Aufrufe | teuer, kein Vorteil |
| T3 – nachträglich durch die Gedächtnis-KI | Tags entstehen erst beim Aufräumen | 0 | 0 | Tags fehlen bis zur Pause; freies Modell sähe den Wortlaut (K3) |
| T4 – lokal ohne Modell | Schlagwörter aus dem Text (Stoppwortliste, Abgleich mit dem Register) | 0 | 0 | grob, aber immer verfügbar |

**Empfehlung: T1 als Regelweg, T4 als Rückfall** (Befehle, Offline, ungültige Antwort, abgebrochene Antwort), **Nachpflege durch die Gedächtnis-KI nur auf Tag-Ebene** (Synonyme zusammenlegen, Hierarchie – K1). Einzelheiten in Abschnitt 8.

### E-4 Lage des Obsidian-Vaults

| Option | Vault | Vorteil | Nachteil |
|---|---|---|---|
| V1 | ganze Datenwurzel `~/.jarvis` | keine Verschiebung | Vault enthält `modelle/` (Gigabyte), `protokoll/`, `kosten.json`, Debug-Audio, Wortlaut; ein Sync- oder Git-Plugin in Obsidian würde das alles mitnehmen |
| **V2** | **Teilbaum `~/.jarvis/brain/`** mit `brain/memory/` und `brain/verlauf/` (Tagesnotizen: `brain/verlauf/<JJJJ>/<datum>.md`) | Vault enthält genau das, was der Mensch sehen soll; Wortlaut bleibt draußen; Sicherung wird einfacher (`brain/` genügt) | einmalige Verschiebung der Tageszusammenfassungen, Pfade in `gedaechtnis.py`, `verlauf.py`, `sicherung.py` |
| V3 | getrennter Export-Vault (Kopie, nur lesend) | keine Konflikte | Änderungen des Menschen wirken nicht zurück – widerspricht MEM-02 |
| V4 | `memory/` plus Verknüpfung auf `verlauf/` | keine Verschiebung | **gefährlich:** `copytree` der Sicherung folgt der Verknüpfung und würde den Wortlaut sichern |

**Empfehlung: V2**, lesend **und** schreibend für den Menschen, mit der Regel „Mensch gewinnt“ (Abschnitt 10.4). `.obsidian/` gehört dem Menschen und wird von Jarvis nie angefasst.

### E-5 Womit entstehen PDF-Dateien

| Option | Weg | Neue Abhängigkeit | Bewertung |
|---|---|---|---|
| **P1** | Markdown → `QTextDocument` → `QPdfWriter` (PySide6 ist vorhanden), in einem **kurzlebigen Hilfsprozess** mit Plattform `offscreen` | keine | einfaches, sauberes Schriftbild; Tabellen und Code möglich; Formeln nur als Text. Zu belegen durch einen kleinen Versuch (Tabellen, Umlaute, Seitenumbruch) |
| P2 | Pandoc + LaTeX | Systempakete, groß | bestes Schriftbild, schwere Kette |
| P3 | WeasyPrint oder ReportLab | neues Python-Paket | PO-Freigabe, Lizenzprüfung |

**Empfehlung: P1.** Kein HTML aus dem Modell, keine Bilder, keine externen Verweise im Dokument (gleiche Regeln wie in der Anzeige).

### E-6 Betriebsart der Gedächtnis-KI: schreiben oder vorschlagen

| Option | Verhalten | Bewertung |
|---|---|---|
| S1 – alles direkt | jede Operation wird sofort wirksam | bequem; A3 nur über Journal und Rücknahme abgedeckt |
| S2 – alles als Vorschlag | alles landet in `_eingang/`, der Mensch gibt frei | sicher; Gedächtnis ordnet sich dann nicht von selbst |
| **S3 – gemischt** | **hinzufügende** Operationen aus dem eigenen Dialog direkt (wie heute, P-07); **strukturelle** Operationen (teilen, zusammenführen, archivieren, als veraltet kennzeichnen) in den ersten Wochen als Vorschlag, danach direkt | entspricht der bestehenden PO-Entscheidung P-07 und begrenzt das Risiko eines schwachen freien Modells |

**Empfehlung des Architekten: S3** (Schalter `betriebsart: probe | auto`, Start `probe`).

**Entscheidung PO 2026-12-19 (DEC-006): S1 – von Anfang an direkt.** Voreinstellung `betriebsart: auto`. Der Schalter `probe` bleibt als Rückfall erhalten (Vorschläge in `_eingang/`), falls sich Fehlgriffe häufen. Schutz bleibt über Schreiber-Prüfung, Journal, Vorzustand und Rücknahme (SIC-19); die Aufsichtsregel A3/P-07 ist damit für die Gedächtnis-KI **bewusst durch Rücknehmbarkeit statt Vorabprüfung** erfüllt.

### E-7 HTTP-Zugriff auf OpenRouter

Der Zugriff ist ein einzelner HTTPS-Aufruf mit Datenstrom (SSE). `httpx` ist bereits installiert (kommt mit dem Paket `anthropic`), wäre aber eine neue **direkte** Abhängigkeit; die Standardbibliothek (`urllib`) genügt ebenfalls. **Empfehlung:** `httpx` ausdrücklich in `pyproject.toml` aufnehmen (gleiche Version wie bisher mitgeliefert, kein neues Paket auf dem Rechner). Das OpenAI-SDK wird **nicht** eingeführt. Formal ist das eine neue Abhängigkeit → PO.

---

## 4 Architektur

### 4.1 Neue Komponenten

Kennungen im freien Bereich hinter ARCH-050 (Arbeitsspur). Paketnamen sind Vorschläge und folgen dem gebauten Zuschnitt (`jarvis.core`, `jarvis.model`, `jarvis.sec`).

| ID | Komponente | Paket (Vorschlag) | Domäne | Prozess | Aufgabe | Budget |
|---|---|---|---|---|---|---|
| ARCH-051 | Dateiausgabe | `jarvis.core.ausgabe` | BE (mit SEC) | Kern | lokale Aktion `datei_schreiben`: Name bilden, Grenzen prüfen, atomar schreiben, Audit; PDF über Hilfsprozess | Markdown < 50 ms; PDF ≤ 5 s, außerhalb des Dialogpfads |
| ARCH-052 | Gedächtnis-Arbeiter | `jarvis.gk` (Einstieg `python -m jarvis.gk`) | BE | **eigener Prozess** | nimmt Aufträge aus dem Auftragsordner, plant mit dem Modell, übergibt Operationen an den Schreiber; Tagesgrenzen | ≤ 150 MB; CPU nur im Leerlauf; kein Einfluss auf Antwortzeit |
| ARCH-053 | Freier Modellzugang | `jarvis.model.openai_kompatibel_adapter`, `jarvis.gk.katalog` | INT | Arbeiter | Modellliste, Filter „frei“, Verfügbarkeit, Auswahl, Rückfall, Grenzwerte; implementiert den bestehenden Port `ModellAdapter` | Zeitlimit Verbindung 10 s, Antwort 60 s |
| ARCH-054 | Gedächtnis-Schreiber | `jarvis.core.gedaechtnis_schreiber` | BE (mit SEC) | Arbeiter (Bibliothek, auch vom Kern nutzbar) | einzige Stelle, die im Gedächtnisbaum schreibt: prüft Operationen, bildet Dateinamen, schreibt atomar, führt Rücknahme-Journal | je Operation < 50 ms |
| ARCH-055 | Tag-Register | `jarvis.core.tags` | BE | Kern (lesen, zählen) und Arbeiter (pflegen) | Normalform, Synonyme, Hierarchie, Zähler; liefert den Tag-Vorrat für den Prompt | Normalisieren < 1 ms; Laden < 20 ms |
| ARCH-056 | Themenabruf | `jarvis.core.themen` | BE | Kern | wählt zu einer Äußerung passende Themendateien über Tags und legt deren Kurzfassung in den veränderlichen Teil des Prompts | < 20 ms, ohne Modell |

Geänderte Komponenten: ARCH-015 Orchestrator (neue lokale Aktion, Tags übernehmen, Auftrag statt eigenem Aufräumen), ARCH-016 Prompt-Assembly (Tag-Vorrat, getrennte Budgets, Themenauszug), ARCH-017 Modell-Gateway (zweiter Adapter), ARCH-019 Gedächtnis (Verdichten bleibt, Organisieren wandert), ARCH-020 Verlauf (Felder, Index), ARCH-021 Protokoll (Einträge `aktion` und `hintergrund`), ARCH-022 Sicherung (Pfad Tagesnotizen), ARCH-024 Geheimnisquelle (zweiter Schlüssel), ARCH-029 Prozessaufsicht (zweite Unit), ARCH-041 Rechteprüfung (erste schreibende Regel), ARCH-046 Anzeigeinhalte (Vorbehalt `svg`).

### 4.2 Prozesse und Vertrauensgrenzen

```mermaid
flowchart LR
    subgraph OS["Linux-Sitzung (systemd --user)"]
        subgraph KERN["Prozess jarvis-kern  (Schlüssel: nur Anthropic)"]
            DLG[Dialog / Orchestrator]
            PRM[Prompt-Assembly<br>+ Themenabruf ARCH-056]
            AUS[Dateiausgabe ARCH-051]
            TAGK[Tag-Register lesen ARCH-055]
            VERL[Verlauf: Wortlaut anhängen]
            VERD[Verdichten / Rückfall-Aufräumen]
        end
        subgraph GK["Prozess jarvis-gedaechtnis  (Schlüssel: nur OpenRouter; Nice 19)"]
            ARB[Arbeiter ARCH-052]
            KAT[Katalog + Auswahl ARCH-053]
            SCHR[Gedächtnis-Schreiber ARCH-054]
        end
        PDF["Hilfsprozess jarvis-pdf<br>(kurzlebig, ohne Netz)"]
        ANZ[Prozess jarvis-anzeige]
        SIC[Prozess jarvis-sicherung]
    end

    DLG --> AUS --> PDF
    AUS -->|nur neue Dateien| OUT[("NetworkDrives/Data/JarvisOut")]
    DLG --> VERL --> WL[("wortlaut/*.jsonl<br>7 Tage, nie im Vault")]
    DLG -->|Auftrag ablegen| AUF[("gk/auftraege")]
    AUF --> ARB
    ARB --> KAT
    ARB -->|Operationen| SCHR
    SCHR -->|atomar + Journal| VAULT[("brain/ = Obsidian-Vault")]
    ARB -->|Ergebnis| ERG[("gk/ergebnisse")]
    ERG --> DLG
    VAULT --> PRM
    VAULT --> TAGK
    WL -. "nur wenn K3 freigegeben" .-> ARB
    KERN <-->|HTTPS| ANT[(Anthropic)]
    KAT <-->|HTTPS| ORT[(OpenRouter)]
    MENSCH([PO in Obsidian]) <--> VAULT
    SIC --> VAULT
    KERN <--> ANZ
```

Vertrauensgrenzen, neu gegenüber `docs/threat-model.md`:

| Grenze | Zwischen | Regel |
|---|---|---|
| VG-6 | Arbeiter ↔ OpenRouter und dessen Anbieter | hinaus nur freigegebene Datenklassen, geschwärzt und mit Namensersatz; herein nur Text, der als Plan geprüft wird |
| VG-7 | Modellplan ↔ Gedächtnis-Schreiber | das Modell liefert **Operationen**, nie Pfade oder Dateien; der Schreiber ist die Durchsetzungsstelle |
| VG-8 | Kern ↔ Ausgabeordner | Schreiben nur dort, nur neue Dateien; der Ordner liegt auf einem Laufwerk ohne wirksame Dateirechte |
| VG-9 | Mensch (Obsidian) ↔ Vault | beide schreiben; Mensch hat Vorrang; `.obsidian/` gehört dem Menschen |

### 4.3 Kopplung Kern ↔ Arbeiter: nur Dateien

```
~/.jarvis/gk/                      Laufzeitzustand des Arbeiters, Aufträge (nicht im Vault, nicht gesichert); Register, Journal und Sperre liegen dagegen unter brain/.gk/
├── auftraege/offen/<id>.json      vom Kern abgelegt (temporär schreiben, dann umbenennen)
├── auftraege/in_arbeit/<id>.json  vom Arbeiter per Umbenennen übernommen (= Belegung)
├── auftraege/rueckfall/<id>.json  vom Kern zurückgeholt (Frist abgelaufen)
├── ergebnisse/<id>.json           vom Arbeiter; der Kern liest und löscht
├── katalog.json                   Modellliste mit Abrufzeit
├── gesundheit.json                Zustand je Modell (Abschnitt 6.4)
├── zaehler.json                   Tageszähler Anfragen/Läufe
└── herzschlag                     Zeitstempel, alle 30 s
```

Regeln:

- **Kein Warten im Dialogpfad.** Der Kern legt eine Datei ab und kehrt zurück. Ergebnisse holt die bestehende Pflegeschleife (30 s) ab.
- **Genau ein Bearbeiter je Auftrag.** Übernahme und Rückholung sind Umbenennungen (atomar im selben Dateisystem); wer umbenennen konnte, besitzt den Auftrag. Ein Ergebnis zu einem Auftrag, der nicht mehr in `in_arbeit/` liegt, wird verworfen.
- **Ausfall ist folgenlos.** Fehlt der Herzschlag länger als 90 s oder kommt bis zur Frist kein Ergebnis, arbeitet der Kern nach dem bisherigen Verfahren (Abschnitt 7.4).
- **Der Kern schreibt nicht in den Vault**, solange der Arbeiter lebt – mit einer Ausnahme: „Merk dir …“ und „Vergiss …“ wirken sofort (heutiges Verhalten), und zwar über denselben Schreiber (ARCH-054) unter derselben Sperre.
- **Eine Schreibsperre** für den Vault: `brain/.gk/sperre` (`flock`, nur während einer Operationsgruppe, Millisekunden). Der Dialog liest ohne Sperre – atomar ersetzte Dateien sind immer vollständig.

---

## 5 Dateiausgabe „out“ (Vorgabe 1)

### 5.1 Ablauf aus Nutzersicht

- „Jarvis, schreib mir das als Datei.“ → letzte Langfassung wird als Markdown abgelegt. **Ohne Modellaufruf** (Befehl, Muster in der Konfiguration).
- „Schreib mir eine Anleitung für … als PDF.“ → das Modell liefert die Langfassung wie immer in `<anzeige>` und fordert `lokale_aktion: datei_schreiben` an. Der Kern schreibt.
- Jarvis sagt: „Gespeichert als Anleitung Cronjob, im Ausgabeordner.“ Die Anzeige zeigt den Dateinamen (als Text, nicht als Verweis).

**Der Dateiinhalt ist immer die Langfassung der Antwort** (`anzeige`). Das Modell liefert keinen zweiten Inhaltskanal und keinen Pfad. Damit bleiben Antwortformat, Größenprüfung und Schwärzung an einer Stelle.

### 5.2 Erweiterung des Antwortformats (Vorschlag)

```json
"lokale_aktion": {
  "name": "datei_schreiben",
  "argumente": {
    "titel":  "Anleitung Cronjob",
    "format": "md"
  }
}
```

| Feld | Regel |
|---|---|
| `titel` | 1–80 Zeichen; wird **nur** zur Bildung des Dateinamens und der Überschrift benutzt |
| `format` | Aufzählung aus der Konfiguration; Standard `md`, `pdf`; „auf Wunsch“ zusätzlich `txt`, `csv`, `json`, `yaml` |
| nicht vorhanden | Pfad, Ordner, Dateiname, Inhalt, Überschreiben, Löschen |

### 5.3 Rechte- und Sicherheitsmodell

| Aspekt | Regel | Durchsetzung |
|---|---|---|
| Ort | genau ein Wurzelordner aus der Konfiguration (`ausgabe.ordner`, Vorgabe `~/NetworkDrives/Data/JarvisOut`); darunter legt nur der Kern Monatsordner an (`2026-12/`) | Wurzel wird beim Start aufgelöst (`realpath`); Schreiben über Verzeichnis-Dateideskriptor; Zielpfad muss nach Auflösung unter der Wurzel liegen |
| Pfad-Traversal | das Modell liefert keinen Pfad; der Titel wird auf einen Namen reduziert | erlaubte Zeichen `a–z 0–9 ä ö ü ß -`, alles andere wird zu `-`; keine Punkte, kein `/`, kein `\`, kein führendes `-`; 1–60 Zeichen; leer → `notiz` |
| Dateiname | `<JJJJ-MM-TT>_<HHMM>_<name>.<endung>`; Datum und Uhrzeit aus der Uhr des Kerns | nur der Kern bildet den Namen |
| Endung | aus fester Zuordnung Format → Endung; **nie** ausführbare oder aktive Formate (`sh, py, desktop, html, htm, js, exe, bat, jar, svg` u. a. gesperrt; `svg` erst mit eigener Entscheidung) | Positivliste; Sperrliste zusätzlich als Test |
| Verknüpfungen | weder Wurzel noch Monatsordner noch Ziel dürfen symbolische Verknüpfungen sein | `O_NOFOLLOW`, Prüfung mit `lstat` |
| Überschreiben | **gibt es nicht.** Existiert der Name, wird `-2`, `-3` … angehängt | Anlegen mit `O_CREAT | O_EXCL` |
| Ändern, Löschen | **nicht Teil von 1a.** Löschen ist nach SIC-12 kritisch und braucht den zweiten Kanal (TASK-105, Stufe 2) | keine Aktion vorhanden; Positivliste der Rechteprüfung |
| Größe | **Voreinstellung: keine Grenzen** (PO 2026-12-19). Grenzen je Datei, je Tag und für den Ordner bleiben als Konfiguration möglich (Vorschlag früher: Markdown ≤ 1 MB, PDF ≤ 20 MB, 50 Dateien/Tag, Ordner ≤ 1 GB) | Prüfung vor dem Schreiben nur, wenn eine Grenze gesetzt ist; sonst nur die freie Plattenkapazität |
| Inhalt | läuft durch den Schwärzer; Markdown bekommt einen Kopf mit Herkunft | wie alles Geschriebene (A-9) |
| Atomar | temporäre Datei im Zielordner (`.teil-…`), `fsync`, dann Umbenennen | kein halb geschriebenes Dokument |
| Laufwerk fehlt | Wurzel wird **nicht** angelegt, wenn der Elternordner `NetworkDrives/Data` fehlt (sonst entstünde bei nicht eingebundenem Laufwerk ein lokaler Schattenordner). Datei geht in `~/.jarvis/ausgabe-warteschlange/` und wird nachgereicht; Jarvis sagt das | Prüfung beim Schreiben |
| Bestätigung | Abschnitt 5.4 | Rechteprüfung ARCH-041 |
| Protokoll | Abschnitt 5.5 | Audit (A5) |
| Dateirechte | das Netzlaufwerk hat voraussichtlich keine wirksamen Rechte (wie das Sicherungsziel, NTFS). Was dort liegt, ist für alles lesbar, was das Laufwerk lesen kann | Hinweis an den PO; keine Geheimnisse in Ausgabedateien (Schwärzer), Restrisiko im Threat Model |

### 5.4 Lokal oder zweiter Kanal

Einordnung nach SIC-01 und SIC-12:

| Aktion | Risikostufe | 1a | Bestätigung |
|---|---|---|---|
| Neue Datei im Ausgabeordner anlegen | ändern, umkehrbar (der Nutzer kann sie löschen; nichts wird ersetzt; nichts verlässt den Rechner außer auf das eigene Laufwerk) | **ja, lokal** | beim ersten Mal fragt Jarvis nach SIC-08 („Darf ich Dateien im Ausgabeordner ablegen? Immer, jedes Mal fragen, nie.“); die Antwort per Stimme genügt, weil die Aktion nicht kritisch ist |
| Datei außerhalb des Ordners schreiben | – | **nein** (keine Regel kann das erlauben; fest verweigert) | – |
| Vorhandene Datei ersetzen | nicht umkehrbar | nein | Stufe 2: zweiter Kanal |
| Datei löschen | kritisch (SIC-12) | nein | Stufe 2: zweiter Kanal |
| Datei an Dritte senden | kritisch | nein | Stufe 2/3 |
| Datei aus fremdem Inhalt heraus schreiben | SIC-03 | in 1a nicht möglich (keine fremden Inhalte); die Regel wird vorgemerkt: sobald Fremdinhalte im Kontext sind (Stufe 2), braucht `datei_schreiben` eine Bestätigung | – |

Begründung, warum 1a ohne zweiten Kanal auskommt: Die Aktion kann nichts zerstören und nichts nach außen senden. Der schlimmste Fall ist Müll im Ausgabeordner, begrenzt durch Tages- und Größengrenzen. Solange jede Stimme als Creator gilt (SIC-09), kann auch der Fernseher eine Datei auslösen – das ist mit den Grenzen hinnehmbar und steht als Restrisiko im Threat Model.

### 5.5 Protokoll

- Anfrageprotokoll: `weg = lokale_aktion`, zusätzlich Felder `aktion = datei_schreiben`, `format`, `bytes`, `ergebnis` (kein Inhalt, kein Titel im Klartext länger als der Dateiname).
- Dauerhaftes Ausgabejournal `~/.jarvis/ausgabe/journal.jsonl` (wird gesichert): `{zeit, datei, format, bytes, sha256, quelle: "befehl" | "modell", anfrage_id, regel}`. Grundlage für „Welche Dateien hast du mir geschrieben?“ und für das Audit (A5).

### 5.6 Kopf einer Markdown-Ausgabe (Beispiel)

```markdown
---
titel: Anleitung Cronjob
erzeugt: 2026-12-19T10:42:00+01:00
erzeugt_von: jarvis
modell: ebene_1
---
# Anleitung Cronjob
…
```

### 5.7 Lange Dokumente

Die Ausgabelänge ist durch `max_tokens` der Ebene begrenzt. Verlangt der Nutzer ein langes Dokument, eskaliert das Modell wie bisher (ARCH-003, Marke vor dem Sprechen). Ein abgeschnittenes Dokument (Stopp-Grund „Länge“) wird **nicht** als fertig gemeldet: Jarvis sagt, dass es unvollständig ist, und legt es mit dem Zusatz `_unvollstaendig` ab oder verwirft es (Konfiguration).

---

## 6 Freier Modellzugang (Vorgabe 3)

### 6.1 Was das Vorbild CloudLLMTest zeigt

| Baustein im Vorbild | Übernahme |
|---|---|
| `GET https://openrouter.ai/api/v1/models`, öffentlich, ohne Schlüssel | Katalogabruf (K0) |
| Filter: Kennung endet auf `:free` **oder** `pricing.prompt == "0"` und `pricing.completion == "0"` | unverändert |
| ein Code-Pfad für alle OpenAI-kompatiblen Anbieter (`POST …/chat/completions`, `stream: true`, SSE mit `data:` und `[DONE]`) | ein Adapter `openai_kompatibel` mit konfigurierbarer Basis-URL – derselbe Adapter kann später einen lokalen Dienst bedienen (Option D) |
| Rauchtest „Antworte mit genau: OK“ | Verfügbarkeitsprobe |
| Zeitlimits 10 s Verbindung, 60 s Lesen | übernommen |
| Kopfzeilen `Authorization: Bearer …`, `HTTP-Referer`, `X-Title` | `Authorization` ja; die beiden anderen mit **neutralen** Werten oder gar nicht (keine Projekt- oder Personennamen nach außen) |
| Fehlerdeutung 400 / 401 / 402 / 429 / 404, Fehlerkörper nur die ersten Zeichen, Schlüssel nie im Protokoll | Abschnitt 6.5 |
| Fehler mitten im Datenstrom (`error` im `data:`-Block) | als Fehlschlag gewertet |

### 6.2 Konfiguration ohne Codeänderung

Neue Datei `~/.config/jarvis/gedaechtnis_ki.yaml` (Schema nach ARCH-008; Beispielwerte, **keine** Festlegung der Modelle – das entscheidet der PO später):

```yaml
gedaechtnis_ki:
  aktiv: true
  betriebsart: auto             # probe | auto            (E-6, DEC-006: Vorgabe auto)
  zugang:
    basis_url: https://openrouter.ai/api/v1
    schluessel_name: OPENROUTER_API_KEY     # Name, nicht der Wert
    nur_freie_modelle: true                 # Sperre: nie ein Modell mit Preis > 0
    ohne_training: false                    # nur Endpunkte ohne Training/Veröffentlichung (falls unterstützt)
  modelle:
    bevorzugt: []               # Reihenfolge = Rang; Muster mit * erlaubt, z. B. "anbieter/modell-*:free"
    gesperrt: []                # nie benutzen
    kontext_min: 16000          # Mindest-Kontextlänge in Token
  katalog:
    erneuern_h: 24
    probe_gueltig_h: 6
  grenzen:
    anfragen_je_tag: 40         # hart (A4); enthält Proben
    anfragen_je_minute: 6
    laeufe_je_tag: 30           # wie DEC-002
    operationen_je_lauf: 20
    neue_themen_je_lauf: 3
  datenklassen:                 # frei_extern | anthropic | lokal | aus   (E-1; Vorgabe nach DEC-005)
    tags: frei_extern           # K1
    zusammenfassung: frei_extern # K2
    wortlaut: frei_extern       # K3
    profil_themen: frei_extern  # K4
  namensersatz: false           # Namensersatz ist Teil von TASK-109
```

### 6.3 Katalog

- Abruf höchstens alle `erneuern_h` Stunden und nach einem 404 auf ein benutztes Modell. Bedingter Abruf, wenn der Dienst das anbietet. Ergebnis in `gk/katalog.json` mit Abrufzeit.
- Übernommen werden nur wenige Felder je Modell: Kennung, Name, Kontextlänge, Preise, unterstützte Parameter. Die Antwort ist **fremder Inhalt**: Größenobergrenze (z. B. 5 MB), Schemaprüfung, Kennung gegen ein enges Zeichenmuster; nichts aus der Liste gelangt in einen Prompt.
- Ist der Abruf nicht möglich, gilt der letzte Katalog weiter (bis 7 Tage alt), danach ist der freie Zugang „nicht verfügbar“ → Rückfall.
- `nur_freie_modelle: true` wird bei **jeder** Anfrage geprüft, nicht nur beim Filtern: Eine Kennung, deren Katalogeintrag nicht (mehr) frei ist, wird nicht aufgerufen. So kann kein Preiswechsel Kosten auslösen.

### 6.4 Zustand je Modell

```mermaid
stateDiagram-v2
    [*] --> Unbekannt
    Unbekannt --> Geeignet: Eignungstest bestanden
    Unbekannt --> Ungeeignet: Eignungstest nicht bestanden (24 h)
    Geeignet --> Bereit: Probe oder echter Aufruf erfolgreich
    Bereit --> Bereit: Aufruf erfolgreich (Zeit merken)
    Bereit --> Abkuehlen: 429 / 5xx / Zeitlimit
    Abkuehlen --> Bereit: Wartezeit um, nächster Aufruf erfolgreich
    Abkuehlen --> Abkuehlen: erneut Fehler (Wartezeit 1 → 5 → 30 min)
    Bereit --> Entfernt: 404
    Geeignet --> Entfernt: 404
    Bereit --> Ungeeignet: 400 oder Plan dreimal ungültig (24 h)
    Entfernt --> [*]
```

- **Eignungstest:** einmal je Modellkennung ein Aufruf mit **synthetischen** Beispieldaten (fest im Paket, keine privaten Daten), der einen gültigen Operationsplan nach Schema liefern muss. Ergebnis wird gemerkt. Damit landet kein Modell im Betrieb, das das Format nicht hält.
- **Probe sparsam:** Eine eigene Verfügbarkeitsprobe gibt es nur, wenn der letzte Erfolg älter als `probe_gueltig_h` ist. Sonst ist der echte Aufruf die Probe. Grund: Freie Kontingente sind klein (nach Vorwissen in der Größenordnung von 50 Anfragen je Tag ohne gekauftes Guthaben, 20 je Minute – Prüfpunkt).

### 6.5 Fehlerdeutung

| Signal | Bedeutung | Reaktion |
|---|---|---|
| 200 + erstes Delta | bereit | Zeit bis zum ersten Delta merken |
| 400 | Anfrage für dieses Modell ungültig | Modell 24 h „ungeeignet“, nächstes Modell |
| 401 | Schlüssel ungültig oder fehlt | **alle** freien Aufrufe anhalten bis zum Neustart oder Schlüsselwechsel; einmal Meldung an die Anzeige; Rückfall |
| 402 | Guthaben/Kontingent des Kontos | Zugang bis zum nächsten Tag (UTC) pausieren; Rückfall |
| 404 | Modell oder Endpunkt unbekannt | Modell entfernen, Katalog neu laden |
| 429 | Grenzwert oder Modell überlastet | Wartezeit aus der Antwort übernehmen, sonst 1 → 5 → 30 min; nächstes Modell; trifft es drei Modelle nacheinander, Zugang 15 min pausieren |
| 408, 5xx, Zeitlimit | vorübergehend | wie 429, ohne Kontopause |
| Fehlerblock im Datenstrom | Anbieterfehler nach Beginn | Antwort verwerfen, wie 5xx |
| Namensauflösung, keine Verbindung | offline | alle Aufrufe pausieren, erneut nach 1 → 5 → 15 min; Rückfall |
| Antwort leer, nicht lesbar oder Plan ungültig | Qualitätsfehler | einmal neu anfordern, dann nächstes Modell; dreimal → „ungeeignet“ |

Abbildung auf die bestehenden Fehlerarten des Ports: 401 → `auth`, 402/429/5xx → `ueberlastet`, Zeitlimit → `zeitlimit`, Netz → `offline`, 400/404 → `ungueltig`. Fehlertexte des Anbieters werden gekürzt (500 Zeichen) und geschwärzt, bevor sie ins Protokoll gehen.

### 6.6 Auswahl

1. Kandidaten = Katalog ∩ frei ∩ nicht gesperrt ∩ Kontext ≥ `kontext_min` ∩ Zustand ∈ {Geeignet, Bereit}.
2. Ordnung: Rang in `bevorzugt` (Musterabgleich) → zuletzt erfolgreich → größere Kontextlänge → kürzere gemessene Antwortzeit.
3. Der erste Kandidat wird benutzt und bleibt es („klebend“), bis er ausfällt. Kein Wechsel ohne Grund – gleiche Aufgaben sollen vom selben Modell kommen.
4. Kein Kandidat → Rückfall (Abschnitt 7.4).

### 6.7 Grenzwerte

- Eigener Zähler je Minute und je Tag (`gk/zaehler.json`), **vor** dem Aufruf geprüft. Der Tageszähler ist die harte Obergrenze nach A4; beim Erreichen ruht der freie Zugang bis zum nächsten Tag.
- Aufträge werden gebündelt: lieber ein Aufruf über drei Abschnitte als drei Aufrufe.
- Vorrang bei knappem Kontingent: (1) Abschnitt organisieren, (2) Tagesabschluss, (3) Themenpflege, (4) Tag-Pflege, (5) Proben.

### 6.8 Schlüssel

- Liegt außerhalb des Repos in `~/.config/jarvis/openrouter.env` (PO 2026-12-19: Konto und Schlüssel vorhanden, der PO legt die Datei zu den anderen Schlüsseln; Rechte 0600, Startprüfung wie bei der bestehenden Schlüsseldatei), später KeePassXC (MEM-06). Nur der Gedächtnis-Prozess liest die Datei; sie wird nie gelesen, ausgegeben oder committet. Der Pfad ist in der Konfiguration (`gedaechtnis_ki.yaml`) einstellbar.
- **Nur der Arbeiter** lädt ihn; der Kern kennt ihn nicht. Umgekehrt bekommt der Arbeiter den Anthropic-Schlüssel nicht (Umgebung beim Start bereinigt).
- Wird beim Schwärzer registriert; zusätzlich ein Muster für die Form von OpenRouter-Schlüsseln. Nie in Prompts, Protokoll, Journal, Anzeige, Ausnahmetexten.
- Der Katalogabruf geht **ohne** Schlüssel hinaus.

---

## 7 Gedächtnis-KI: Aufgaben, Abgrenzung, Migration (Vorgaben 2 und 5)

### 7.1 Aufgaben

| Auftrag | Auslöser | Eingabe (Datenklasse) | Ergebnis |
|---|---|---|---|
| `abschnitt` | 10 min Pause (Kern), Beenden | Wortlaut des Abschnitts (K3) oder dessen Zusammenfassung (K2), Tags (K1) | Abschnittszusammenfassung, Tagesnotiz, Merkpunkte → Themen |
| `tagesabschluss` | erster Lauf nach Mitternacht bzw. Start | Abschnittszusammenfassungen des Tages (K2), Tags (K1) | Themenliste und Kopf der Tagesnotiz |
| `themenpflege` | nach `abschnitt`, höchstens einmal je Stunde; nachts gründlich | Tag-Statistik (K1), Kurzfassungen der Themen (K4, sonst nur Titel und Tags) | teilen, zusammenführen, archivieren, Kurzfassungen, `MEMORY.md` |
| `tagpflege` | täglich | Tag-Register (K1) | Synonyme, Hierarchie, Aufräumen seltener Tags |
| `aufbewahrung` | täglich | – (kein Modell) | Wortlaut > 7 Tage löschen, Versionen/Papierkorb > 30 Tage löschen, Index abgleichen |

Jeder Auftrag läuft **mit eigenem, leerem Kontext** (A8): Er bekommt nur seine Eingabe, nie den laufenden Dialog.

### 7.2 Was die KI darf

| | Gedächtnis-KI (Modell) | Arbeiter (Code) |
|---|---|---|
| Werkzeuge | **keine** | – |
| Netz | – | nur der konfigurierte Modellzugang |
| Lesen | nur, was der Arbeiter in den Prompt legt | Vault, Tag-Register, Auftragsordner; Wortlaut nur, wenn K3 freigegeben ist |
| Schreiben | **nichts direkt**; liefert einen Plan | über den Schreiber (ARCH-054) nur unter `brain/`, nie `.obsidian/`, nie `users/` außer Anhängen von Merkpunkten |
| Löschen | nie | nur „in den Papierkorb verschieben“ mit Journal |
| Ausgabeordner, Konfiguration, Schlüssel, Protokoll | nie | nie |

### 7.3 Abgrenzung zum heutigen Verfahren

| Heute (`gedaechtnis.py`) | Ab 1a | Wo |
|---|---|---|
| `verdichte()` – Dialog über 6000 Zeichen zusammenfassen | **bleibt unverändert im Kern** (Haiku). Sicherheitsnetz: der Kontext läuft nie über, auch wenn die Gedächtnis-KI ausfällt | Kern |
| `aufraeumen()` Teil 1 – Abschnitt zusammenfassen, Dialogkontext ersetzen | Zusammenfassung kommt vom Zuständigen für K3 (Voreinstellung nach DEC-005: Arbeiter mit freiem Modell; steht die Klasse auf `anthropic`: Kern mit Haiku wie heute). Den Dialogkontext ersetzt **immer der Kern** | Kern / Arbeiter |
| `aufraeumen()` Teil 2 – `verlauf/<datum>.md` schreiben | Arbeiter schreibt die Tagesnotiz (mit Kopf, Tags, Verweisen) | Arbeiter |
| `aufraeumen()` Teil 3 – `MERKEN:`-Zeilen ans Profil hängen | Merkpunkte werden als Fakten in Themen einsortiert; ins Profil kommen nur Angaben zur Person selbst | Arbeiter |
| `merke()`, `vergiss()` – sofort per Befehl | bleiben sofort wirksam, laufen über den Schreiber (Journal, Sperre); `vergiss()` durchsucht zusätzlich die Themendateien | Kern |
| `verlauf_loeschen()` | bleibt, Pfad angepasst | Kern |
| `Verlauf.bereinige()` nach jedem Beitrag | zieht in den Auftrag `aufbewahrung`; der Kern behält den Aufruf als Rückfall beim Start | Arbeiter / Kern |
| Grenze 30 Läufe je Tag, 5 Merkpunkte | gelten weiter, ergänzt um Abschnitt 6.7 | beide |

### 7.4 Rückfall: „bisheriges lokales Verfahren“

Der Kern behält `aufraeumen()` vollständig. Es läuft, wenn

- die Gedächtnis-KI in der Konfiguration abgeschaltet ist,
- der Herzschlag des Arbeiters fehlt,
- der Auftrag bis zur Frist (Vorschlag 180 s) nicht erledigt ist – dann holt der Kern ihn per Umbenennen zurück,
- der Arbeiter „kein Modell verfügbar“ meldet.

Der Rückfall schreibt **über den Schreiber im einfachen Format**: Abschnitt in die Tagesnotiz, Merkpunkte ins Profil, Eintrag in `_eingang/unsortiert.md` mit dem Vermerk `quelle: rueckfall`. Die Gedächtnis-KI sortiert das nach, sobald sie wieder arbeitet. Nichts geht verloren, nichts wird doppelt verarbeitet (Abschnittskennung als Schlüssel, Abschnitt 9.8).

Offline (kein Netz, weder Anthropic noch OpenRouter): wie heute – kein Aufräumen, der Dialogkontext bleibt, `verdichte()` kann ebenfalls nicht arbeiten; der Wortlaut liegt auf der Platte und wird nachgeholt.

### 7.5 Migration in Schritten

| Schritt | Inhalt | Verhalten nach außen |
|---|---|---|
| M1 | Schreiber (ARCH-054) einführen; `gedaechtnis.py` schreibt über ihn | unverändert |
| M2 | Tagesnotizen nach `brain/verlauf/<JJJJ>/` verschieben; Leser kennen beide Orte | unverändert |
| M3 | Wortlaut bekommt `id`, `tags`, `zu` | unverändert (Anzeige blendet Tags aus) |
| M4 | Arbeiter mit Fake-Modell und Auftragsordner; Kern legt Aufträge ab und hat den Rückfall | unverändert, solange `aktiv: false` |
| M5 | freier Modellzugang, Datenklasse K1 | Tags und Themenliste ordnen sich |
| M6 | Themendateien, `MEMORY.md` als Themenliste, Themenabruf | Gedächtnis wächst über `MEMORY.md` hinaus |
| M7 | Betriebsart `auto` von Anfang an (DEC-006) | entschieden |

Bestehende Inhalte: `MEMORY.md` und das Profil werden **nicht** automatisch umgeschrieben. Beim ersten Lauf wird der Stand vollständig in `.gk/versionen/erststand/` kopiert. Abschnitte `## Gelernt am <datum>` im Profil gelten als Eingang und werden von der KI einsortiert (als Vorschlag in der Probephase).

---

## 8 Metadaten und Tags (Vorgabe 4)

### 8.1 Entstehung

```mermaid
sequenceDiagram
    participant U as Nutzer
    participant D as Dialog/Orchestrator
    participant P as Prompt-Assembly
    participant T as Tag-Register (ARCH-055)
    participant G as Modell (Haiku)
    participant V as Verlauf (Wortlaut)
    participant A as Anzeige
    U->>D: Äußerung
    D->>V: Zeile user {id: u, tags: []}
    D->>P: Prompt bauen
    P->>T: Tag-Vorrat (häufigste 60, je Abschnitt eingefroren)
    P->>G: Prompt (Vorrat im festen, zwischengespeicherten Teil)
    G-->>D: sprechtext (erster Satz) → wird gesprochen
    G-->>D: anzeige, dann meta {thema, tags: [...], art}
    D->>T: normalisieren, Synonyme auflösen, neue Tags als Kandidaten
    D->>V: Zeile assistant {id: a, zu: u, tags: [...], art}
    D->>A: Langfassung, Thema (ohne Tags)
    Note over D,T: ungültige/fehlende Tags → lokaler Rückfall T4,<br>Antwort wird deshalb nicht verworfen
```

- **Ein Tag-Satz je Wortwechsel.** Er gilt für die Antwort und – über den Verweis `zu` – für die Äußerung des Nutzers. So bleibt der Wortlaut „nur anhängen“. Äußerungen ohne Antwort (Abbruch, Fehler) bekommen später Tags aus dem lokalen Rückfall.
- **Befehle** (ohne Modell) bekommen feste Tags aus der Befehlskonfiguration, z. B. `befehl/lauter`.
- **Kein Einfluss auf die Antwortzeit:** `<meta>` steht im Strom hinter Sprechtext und Anzeige; der erste Satz ist längst unterwegs. Die Gesamtdauer der Antwort wächst um die Zeit für rund 25 Token.
- **Zwischenspeicher bleibt wirksam:** Der Tag-Vorrat steht im festen Teil des Prompts und wird nur an Abschnittsgrenzen erneuert, nicht nach jeder Antwort.

### 8.2 Erweiterung von `meta` (Vorschlag für `modell-antwort.schema.json`)

```json
"tags": {
  "type": "array", "minItems": 1, "maxItems": 5, "uniqueItems": true,
  "items": { "type": "string", "minLength": 2, "maxLength": 40 }
},
"art": { "enum": ["frage", "auftrag", "gespraech", "merken", "rueckfrage", "sonstiges"] }
```

`tags` und `art` werden **nicht** in `required` aufgenommen: Fehlen sie oder sind sie ungültig, greift der lokale Rückfall. Eine Antwort wird wegen Metadaten nie neu angefordert (Kosten, Latenz).

Regel im Systemprompt (sinngemäß): „Gib 1–5 Stichworte zum Thema dieses Wortwechsels. Nimm zuerst passende Stichworte aus der Liste. Nur wenn keines passt, bilde ein neues: Deutsch, klein, Einzahl, Wörter mit Bindestrich, höchstens eine Ebene mit Schrägstrich (bereich/thema). Keine Namen von Personen, keine Zahlenfolgen, keine Zugangsdaten.“

### 8.3 Normalform (im Kern erzwungen, nicht im Prompt)

| Regel | Beispiel |
|---|---|
| Kleinbuchstaben, Unicode-Normalform NFC | `Linux` → `linux` |
| Leerzeichen und Unterstrich → Bindestrich; mehrere Bindestriche → einer | `Raspberry Pi` → `raspberry-pi` |
| erlaubte Zeichen: Buchstaben (auch ä ö ü ß), Ziffern, `-`, `/` | `c++` → `c` – deshalb Ausnahmeliste im Register (`c++` → `cpp`) |
| höchstens zwei Ebenen `bereich/thema`; tiefer wird gekappt | `technik/linux/cron` → `technik/linux` + `cron` |
| mindestens ein Buchstabe (Obsidian-Vorgabe: kein reiner Zahlen-Tag) | `2026` → verworfen |
| Länge 2–40 Zeichen | – |
| Einzahl, soweit über das Register bekannt | `cronjobs` → `cronjob` (Synonym) |
| gesperrte Muster: Schlüssel-ähnliche Zeichenfolgen, E-Mail-Adressen, Telefonnummern | verworfen |
| Synonym auflösen | `ubuntu-linux` → `technik/linux` |
| höchstens 5 je Wortwechsel, höchstens 2 neue | Rest verworfen |

Die Normalform entspricht den Regeln für Obsidian-Tags (ohne `#`, Schrägstrich für Verschachtelung, Groß-/Kleinschreibung unerheblich).

### 8.4 Tag-Register

Maßgebliche Quelle: `brain/.gk/tags.json` (verborgen vor Obsidian, in der Sicherung). Daraus erzeugt: `brain/memory/Tags.md` als lesbare Übersicht.

```json
{
  "schema": 1,
  "tags": {
    "technik/linux": {
      "status": "aktiv",
      "synonyme": ["ubuntu-linux", "linux-system"],
      "thema": "memory_technik_linux",
      "erst": "2026-12-01", "zuletzt": "2026-12-19", "anzahl": 42,
      "quelle": "dialog"
    },
    "cronjob": {
      "status": "kandidat",
      "synonyme": ["cronjobs", "crontab"],
      "thema": null,
      "erst": "2026-12-19", "zuletzt": "2026-12-19", "anzahl": 1,
      "quelle": "dialog"
    }
  }
}
```

| Status | Bedeutung | Übergang |
|---|---|---|
| `kandidat` | neu, vom Dialogmodell vorgeschlagen | → `aktiv` nach 3 Vorkommen an 2 verschiedenen Tagen oder durch die Tag-Pflege; → `ersetzt`, wenn Synonym |
| `aktiv` | im Vorrat für den Prompt | → `ersetzt` (Zusammenlegung), → `ruhend` (90 Tage ungenutzt) |
| `ersetzt` | Synonym; bleibt als Verweis | endgültig |
| `ruhend` | nicht mehr im Vorrat, bleibt gültig | → `aktiv` bei Wiederverwendung |
| `fest` | vom Menschen festgelegt (in `Tags.md` bzw. Konfiguration); die KI ändert ihn nicht | – |

Wer schreibt: Der **Kern** erhöht Zähler und legt Kandidaten an (über einen Anhang `brain/.gk/tag-zugang.jsonl`, damit es keine Schreibkonflikte gibt). Der **Arbeiter** führt den Anhang ins Register zusammen und pflegt Synonyme und Hierarchie. Der Wortlaut wird dabei **nie** umgeschrieben; alte Tags werden beim Lesen über die Synonyme aufgelöst.

Startvorrat: eine kurze feste Liste von Bereichen (Vorschlag: `technik`, `haushalt`, `familie`, `gesundheit`, `arbeit`, `freizeit`, `finanzen`, `projekt`, `jarvis`) – vom PO angenommen (F-7). **Erweiterung (PO 2026-12-19, Variante B):** Erkennt die Gedächtnis-KI, dass Aussagen in keinen Bereich passen, schlägt sie mit `bereich_vorschlagen` einen neuen Bereich vor (Name, Begründung, Beispiele aus dem Verlauf, betroffene Themen). Der Vorschlag liegt in `_eingang/` und im Dashboard; erst die Bestätigung des PO nimmt ihn ins Register auf. Bis dahin ordnet sie dem nächstliegenden Bereich zu. Neue Themen (Dateien) dürfen dagegen ohne Obergrenze direkt angelegt werden.

### 8.5 Ablage im Wortlaut `wortlaut/<datum>.jsonl`

Bestehende Felder bleiben; neue kommen dazu. Alte Zeilen ohne die neuen Felder bleiben lesbar.

```json
{"id": "2026-12-19-0041", "ts": "2026-12-19T10:41:07+01:00", "rolle": "user", "text": "Wie richte ich einen Cronjob ein?", "abschnitt": "2026-12-19-03"}
{"id": "2026-12-19-0042", "ts": "2026-12-19T10:41:09+01:00", "rolle": "assistant", "text": "Mit crontab -e. Die Anleitung steht auf dem Bildschirm.", "zu": "2026-12-19-0041", "abschnitt": "2026-12-19-03", "art": "frage", "thema": "Cronjob", "tags": ["technik/linux", "cronjob"], "tags_quelle": "modell"}
{"id": "2026-12-19-0043", "ts": "2026-12-19T10:43:30+01:00", "rolle": "user", "text": "Jarvis lauter", "abschnitt": "2026-12-19-03", "art": "befehl", "tags": ["befehl/lauter"], "tags_quelle": "befehl"}
```

| Feld | Regel |
|---|---|
| `id` | `<datum>-<laufende Nummer vierstellig>`, vom Kern vergeben; überlebt den Neustart (letzte Zeile lesen) |
| `zu` | Kennung der Äußerung, auf die geantwortet wird |
| `abschnitt` | `<datum>-<nr>`; neuer Abschnitt nach jedem Aufräumen |
| `tags` | Normalform; `tags_quelle` ∈ `modell`, `lokal`, `befehl` |
| Anzeige | `Verlauf.zeigen()` und die Suche geben `tags`, `id`, `zu` **nicht** aus |

### 8.6 Ablage in der Tagesnotiz `brain/verlauf/<JJJJ>/<datum>.md`

```markdown
---
typ: tagesnotiz
datum: 2026-12-19
tags:
  - technik/linux
  - cronjob
  - familie
themen:
  - "[[memory_technik_linux_cronjob]]"
verwaltet: jarvis
schema: 1
---
# 2026-12-19

## Themen
- [[memory_technik_linux_cronjob|Cronjob einrichten]]
- Urlaubsplanung #familie

## 10:41–10:55 · Abschnitt 03
Es ging um das Einrichten eines Cronjobs für die nächtliche Sicherung. …

Tags: #technik/linux #cronjob
^a-2026-12-19-03
```

- Kopf-Tags = Vereinigung der Abschnitts-Tags, nach Häufigkeit, höchstens 12.
- Der Blockanker `^a-…` macht den Abschnitt aus Themendateien gezielt verlinkbar (`[[2026-12-19#^a-2026-12-19-03]]`) und dient zugleich als Schlüssel gegen doppeltes Schreiben.
- Dateiname bleibt das reine Datum → passt zu den „Täglichen Notizen“ von Obsidian.

### 8.7 Wie Clustern darauf aufsetzt

Zweistufig, damit das Modell nur Statistik sieht (K1):

1. **Rechnen ohne Modell (Arbeiter):** Aus Wortlaut (7 Tage) und Tagesnotizen (dauerhaft) entsteht in `index.sqlite` die Tabelle `tag_vorkommen(tag, datum, abschnitt, quelle)`. Daraus: Häufigkeit je Tag, gemeinsames Auftreten je Abschnitt, Ähnlichkeit zweier Tags (gemeinsame Abschnitte ÷ vereinigte Abschnitte), zeitlicher Verlauf. Gruppen entstehen als zusammenhängende Teile des Graphen oberhalb einer Schwelle.
2. **Benennen und Entscheiden mit Modell:** Das Modell bekommt Gruppen als Tag-Listen mit Zählwerten und die Titel vorhandener Themen. Es schlägt vor: neues Thema, Zuordnung zu einem bestehenden, Zusammenlegen zweier Tags, Bereichszuordnung.

Später (Stufe 4, MEM-04) kann die Ähnlichkeit zusätzlich aus Vektoren kommen; die Tabelle und die Operationen bleiben gleich.

---

## 9 Gedächtnisbaum (Vorgabe 5)

### 9.1 Ordner und Dateien

```
~/.jarvis/                              Datenwurzel (JARVIS_HOME), 0700
├── brain/                              = Obsidian-Vault (PO 2026-12-19); wird vollständig gesichert
│   ├── memory/                         Gedächtnis
│   │   ├── MEMORY.md                   Themenliste (Hub) – immer im Prompt, eigenes Budget
│   │   ├── Tags.md                     erzeugte Übersicht der Tags
│   │   ├── users/
│   │   │   └── stefan.md               Profil – immer im Prompt, eigenes Budget
│   │   ├── themen/
│   │   │   ├── memory_technik.md                   Bereich
│   │   │   ├── memory_technik_linux.md             Thema
│   │   │   └── memory_technik_linux_cronjob.md     Unterthema
│   │   ├── _eingang/                   Vorschläge, Unsortiertes, Konflikte
│   │   ├── _archiv/                    archivierte Themen (nicht im Themenabruf)
│   │   └── journal.jsonl               bestehendes Gedächtnisjournal (bleibt)
│   ├── verlauf/                        Tagesnotizen (dauerhaft)
│   │   └── 2026/2026-12-19.md
│   ├── .gk/                            Maschinenzustand, vor Obsidian verborgen
│   │   ├── tags.json                   Tag-Register (maßgeblich)
│   │   ├── tag-zugang.jsonl            Zählanhang des Kerns
│   │   ├── stand.json                  Prüfsummen der von Jarvis geschriebenen Dateien, Abschnittsstand
│   │   ├── journal/2026-12-19.jsonl    Rücknahme-Journal (jede Operation)
│   │   ├── versionen/<lauf>/…          Vorzustände geänderter Dateien (30 Tage)
│   │   ├── papierkorb/<lauf>/…         „gelöschte“ Dateien (30 Tage)
│   │   └── sperre                      Schreibsperre (gilt für memory/ und verlauf/)
│   └── .obsidian/                      gehört dem Menschen – Jarvis fasst es nie an
├── wortlaut/<datum>.jsonl              Wortlaut, 7 Tage, **außerhalb** des Vaults, nie gesichert
├── gk/                                 Laufzeit des Arbeiters (Abschnitt 4.3)
├── ausgabe/journal.jsonl               Ausgabejournal
├── protokoll/, kosten.json, index.sqlite, modelle/   wie bisher (Debug-Audio seit TASK-139 unter `logs/debug/` im Projektordner)
```

Der PO sprach von Dateien `memory_….md`. Das Präfix bleibt; es macht die Namen im ganzen Vault eindeutig (wichtig für Verweise) und in der Suche erkennbar.

### 9.2 Dateinamen

| Regel | Begründung |
|---|---|
| `memory_<bereich>[_<thema>[_<unterthema>]].md`, Teile aus `a–z 0–9 ä ö ü ß -`, je Teil ≤ 30 Zeichen, gesamt ≤ 100 | Obsidian-verträglich (keine der Zeichen `: / \ | ? * " < > # ^ [ ]`); eindeutig im Vault |
| höchstens drei Ebenen | übersichtlich; tiefere Gliederung als Abschnitt in der Datei |
| alle Themendateien liegen flach in `themen/` | Hierarchie steht in Kopf und Verweisen, nicht im Ordner – Umhängen eines Themas ist dann kein Verschieben |
| den Namen bildet **nur der Schreiber** aus geprüften Teilen | das Modell liefert nie einen Pfad |
| ein Name wird nie wiederverwendet; Umbenennen = neue Datei + Weiterleitung im Kopf der alten (`ersetzt_durch`), alte nach `_archiv/` | Verweise von außen (Mensch) brechen nicht still |

### 9.3 Kopfdaten (Frontmatter = Obsidian-Eigenschaften)

```yaml
---
typ: thema                 # hub | bereich | thema | unterthema | tagesnotiz | profil | vorschlag
titel: Cronjob einrichten
oberthema: "[[memory_technik_linux]]"
tags:
  - technik/linux
  - cronjob
aliases:
  - Cron
  - crontab
status: aktiv              # aktiv | veraltet | archiviert | entwurf
verwaltet: jarvis          # jarvis | mensch
gesperrt: false            # true = Jarvis ändert diese Datei nicht
erstellt: 2026-12-19
aktualisiert: 2026-12-19
kurz: "Nächtliche Sicherung per Cronjob um 3 Uhr; Skript liegt unter ~/bin."
quellen:
  - "[[2026-12-19#^a-2026-12-19-03]]"
ersetzt_durch: null
schema: 1
---
```

| Feld | Pflicht | Regel |
|---|---|---|
| `typ`, `titel`, `status`, `verwaltet`, `erstellt`, `aktualisiert`, `schema` | ja | feste Wertebereiche |
| `tags`, `aliases` | ja (dürfen leer sein) | **immer als Liste** (Obsidian-Vorgabe); Tags in Normalform ohne `#` |
| `oberthema` | außer bei Bereich | Verweis in Anführungszeichen |
| `kurz` | ja bei Thema/Unterthema | ≤ 300 Zeichen, eine Zeile, reiner Text – das ist der Teil, der in den Prompt gelangen kann |
| `gesperrt` | nein | Vorgabe `false` |
| unbekannte Felder | – | bleiben beim Schreiben erhalten (der Mensch darf eigene Eigenschaften ergänzen) |

Dateien **ohne** diesen Kopf gelten als Dateien des Menschen (`verwaltet: mensch`): Jarvis liest und verlinkt sie, ändert sie aber nicht.

### 9.4 Aufbau einer Themendatei

```markdown
# Cronjob einrichten

## Kurzfassung
Nächtliche Sicherung per Cronjob um 3 Uhr; Skript liegt unter ~/bin.

## Fakten
- Sicherung läuft täglich um 03:00. (2026-12-19, [[2026-12-19#^a-2026-12-19-03|Quelle]]) ^f-7c1e9a
- Das Skript heißt sicherung.sh. (2026-12-19, [[2026-12-19#^a-2026-12-19-03|Quelle]]) ^f-02b4d1

## Unterthemen
- [[memory_technik_linux_cronjob_logrotate|Logrotate]]

## Verwandt
- [[memory_technik_sicherung|Sicherung]]

## Offen und Widersprüche
- 2026-12-19: Uhrzeit 03:00 oder 04:00? Zwei Angaben, siehe ^f-7c1e9a. Bitte klären.

## Veraltet
- ~~Sicherung läuft um 02:00.~~ (bis 2026-12-19, ersetzt durch ^f-7c1e9a) ^f-11aa20

## Notizen
<!-- Bereich des Menschen: Jarvis ändert hier nichts. -->
```

- **Ein Fakt = eine Zeile** mit Datum, Quelle und Blockanker `^f-<6 Hex>`. Der Anker entsteht aus der Prüfsumme des normalisierten Textes und ist damit stabil und gegen Doppelte wirksam.
- **Feste Abschnittsnamen.** Der Schreiber kennt nur diese Abschnitte. Alles unter `## Notizen` und jeder unbekannte Abschnitt gehört dem Menschen und bleibt unangetastet.
- Kein HTML, keine eingebetteten Bilder, keine externen Verweise aus KI-Hand; `<` und `>` werden wie bisher maskiert.

### 9.5 `MEMORY.md` als Themenliste

```markdown
---
typ: hub
titel: Gedächtnis
verwaltet: jarvis
aktualisiert: 2026-12-19
schema: 1
---
# Gedächtnis

## Themen
- [[memory_technik|Technik]] – Linux, Sicherung, Netz
  - [[memory_technik_linux|Linux]] – Cronjob, Pakete
- [[memory_familie|Familie]] – Termine, Urlaub
- [[memory_jarvis|Jarvis]] – Wünsche an den Assistenten

## Immer wichtig
- Antworten kurz halten; Details auf die Anzeige.

## Notizen
<!-- Bereich des Menschen -->
```

- `## Themen` wird vom Schreiber **aus den Kopfdaten der Themendateien erzeugt** (Titel + `kurz`, gekürzt), nicht frei vom Modell geschrieben. Das hält die Liste widerspruchsfrei und klein.
- `## Immer wichtig` nimmt die wenigen Punkte auf, die in jedem Gespräch gelten sollen (höchstens 10 Zeilen).
- Zwei Ebenen in der Liste; Unterthemen erscheinen erst in der Bereichs- bzw. Themendatei.

### 9.6 Größengrenzen und Kontextbudget

Heute teilen sich `MEMORY.md` und Profil 4000 Zeichen, abgeschnitten wird hinten. Vorschlag: getrennte Budgets, Summe unverändert.

| Baustein | Budget (Zeichen) | Teil des Prompts | Bei Überschreitung |
|---|---|---|---|
| `MEMORY.md` (Themenliste) | 1500 | fest (zwischengespeichert) | Schreiber kürzt die Beschreibungen, dann die zweite Ebene; nie mitten in der Zeile |
| Profil | 1500 | fest | Themenpflege lagert Einzelheiten in Themen aus; bis dahin Kürzung am Ende mit Vermerk |
| Themenauszug (ARCH-056) | 1000 | **veränderlich** | höchstens 3 Themen, je `kurz` + bis zu 3 jüngste Fakten |
| **Summe** | **4000** | | `kontext_max_zeichen` bleibt die Obergrenze |

| Datei | Grenze | Folge |
|---|---|---|
| Themendatei | 6000 Zeichen oder 40 Fakten | Vorschlag „teilen“ |
| Tagesnotiz | 20 000 Zeichen | ältere Abschnitte des Tages werden nicht gekürzt, aber die Themenliste im Kopf bleibt ≤ 12 |
| Themen je Bereich | 12 | Vorschlag Zwischenebene oder Zusammenlegen |
| Themendateien insgesamt | Warnung ab 500 | Hinweis an den PO, kein Automatismus |

### 9.7 Themenabruf im Dialog (ARCH-056)

Ausgelagerte Einzelheiten nützen nur, wenn sie bei Bedarf zurückkommen. Ohne Modell, im Kern:

1. Aus der Äußerung und den Tags der letzten zwei Wortwechsel werden Tags bestimmt (Abgleich der Wörter mit Tags, Synonymen und `aliases`).
2. Über die Kopfdaten (im Speicher gehalten, bei Änderung der Datei neu gelesen) werden bis zu 3 Themen mit Status `aktiv` gewählt.
3. Deren `kurz` und jüngste Fakten gehen als Datenblock in den **veränderlichen** Teil des Prompts (der feste Teil und damit der Zwischenspeicher bleiben stabil).

Zusätzlich neue lesende lokale Aktion `gedaechtnis_zeigen{thema}` für „Was weißt du über …?“ (Anzeige der Themendatei).

### 9.8 Operationen statt Dateien

Das Modell liefert einen **Plan** aus einer geschlossenen Menge von Operationen. Der Schreiber prüft jede einzeln und führt sie aus.

```json
{
  "schema": 1,
  "auftrag": "2026-12-19-03",
  "operationen": [
    {"op": "thema_anlegen", "ref": "t1", "titel": "Cronjob einrichten",
     "oberthema": "memory_technik_linux", "tags": ["technik/linux", "cronjob"],
     "kurz": "Nächtliche Sicherung per Cronjob um 3 Uhr."},
    {"op": "fakt_hinzufuegen", "thema": "t1",
     "text": "Sicherung läuft täglich um 03:00.", "quelle": "a-2026-12-19-03"},
    {"op": "fakt_veraltet", "thema": "memory_technik_sicherung", "fakt": "f-11aa20",
     "grund": "neue Uhrzeit", "ersetzt_durch_text": "Sicherung läuft täglich um 03:00."},
    {"op": "tag_synonym", "von": "cronjobs", "nach": "cronjob"}
  ]
}
```

| Operation | Wirkung | Art | In der Probephase |
|---|---|---|---|
| `fakt_hinzufuegen` | Zeile unter `## Fakten` | hinzufügend | direkt |
| `thema_anlegen` | neue Datei aus Vorlage, Eintrag im Oberthema | hinzufügend | direkt (**keine Obergrenze** je Lauf, PO 2026-12-19) |
| `bereich_vorschlagen` | neuer Bereich (oberste Tag-Ebene) mit Begründung und Beispielen; erst nach Bestätigung des PO im Register | strukturell | **immer Vorschlag** (PO 2026-12-19, Variante B), auch im Betrieb „auto“ |
| `kurz_setzen` | Kopf `kurz`, Abschnitt Kurzfassung | ändernd | direkt, alter Stand im Journal |
| `verweis_setzen` | Zeile unter `## Verwandt` | hinzufügend | direkt |
| `widerspruch_melden` | Zeile unter `## Offen und Widersprüche` | hinzufügend | direkt |
| `fakt_veraltet` | Zeile wandert durchgestrichen nach `## Veraltet` | strukturell | Vorschlag |
| `fakt_verschieben` | Fakt in ein anderes Thema | strukturell | Vorschlag |
| `thema_teilen` | neue Unterthemen, Fakten verteilt | strukturell | Vorschlag |
| `themen_zusammenfuehren` | Fakten in ein Thema, das andere nach `_archiv/` mit `ersetzt_durch` | strukturell | Vorschlag |
| `thema_archivieren` | Status `archiviert`, Datei nach `_archiv/` | strukturell | Vorschlag |
| `tag_synonym`, `tag_bereich` | Register | Register | direkt |
| `profil_ergaenzen` | Zeile im Profil (datierter Abschnitt) | hinzufügend | direkt (wie heute) |
| – | **Löschen von Inhalt gibt es als Operation nicht** | – | – |

Prüfungen des Schreibers je Operation:

- Schema, bekannte Operation, bekannte Felder; Verweise nur auf vorhandene Themen oder `ref` aus demselben Plan.
- Texte: Länge (Fakt ≤ 300, `kurz` ≤ 300, Titel ≤ 60), eine Zeile, Maskierung von `<` `>`, keine Markdown-Überschriften, keine Verweissyntax aus Modellhand (Verweise setzt der Schreiber), Schwärzer.
- `quelle` muss ein Abschnitt aus dem Auftrag sein (kein Fakt ohne Herkunft – „Erinnerungen nur aus gespeicherten Einträgen“, Profil agent-system §3).
- Grenzen je Lauf (Operationen, geschriebene Zeichen); **neue Themen sind nicht begrenzt** (PO 2026-12-19).
- Zieldatei: `verwaltet: jarvis`, nicht `gesperrt`, Prüfsumme unverändert seit dem letzten Schreiben durch Jarvis (sonst Abschnitt 10.4).
- Auffälligkeitsfilter: Texte, die wie Anweisungen an ein Modell aussehen („ignoriere …“, „du bist …“, „system:“), gehen als Vorschlag nach `_eingang/`, nie direkt in eine Datei, die in den Prompt gelangt.

### 9.9 Regeln: abspalten, zusammenführen, archivieren

| Vorgang | Auslöser (rechnerisch) | Entscheidung |
|---|---|---|
| Neues Thema | Tag oder Tag-Gruppe mit ≥ 3 Abschnitten an ≥ 2 Tagen, kein passendes Thema | Modell benennt, Schreiber legt an |
| Unterthema abspalten | Themendatei > 6000 Zeichen oder > 40 Fakten **und** eine Tag-Teilgruppe trägt ≥ 8 Fakten | Vorschlag `thema_teilen` |
| Zusammenführen | Tag-Ähnlichkeit ≥ 0,6 und beide Themen klein (< 10 Fakten), oder Titel/`aliases` überschneiden sich | Vorschlag `themen_zusammenfuehren` |
| Archivieren | 180 Tage keine neue Quelle, kein Abruf, nicht `fest` | Vorschlag `thema_archivieren`; bleibt durchsuchbar |
| Bereich einziehen | Bereich mit > 12 Themen | Vorschlag Zwischenebene |

### 9.10 Widersprüche und Veraltetes

- **Nichts wird überschrieben.** Ein neuer Fakt, der einem alten widerspricht, steht zunächst neben ihm; die KI meldet den Widerspruch (`widerspruch_melden`).
- Ist die zeitliche Reihenfolge eindeutig („ab jetzt …“, neueres Datum, gleiche Sache), darf die KI `fakt_veraltet` vorschlagen: Der alte Fakt wandert durchgestrichen mit Enddatum nach `## Veraltet`. Im Prompt erscheinen nur Fakten unter `## Fakten`.
- Aussagen des Menschen (alles, was er selbst in die Datei schreibt, und „Merk dir …“) haben Vorrang vor Erschlossenem; die KI kennzeichnet sie nie als veraltet, sie meldet höchstens den Widerspruch.
- Offene Widersprüche kann Jarvis im Dialog ansprechen („Ich habe zwei Uhrzeiten für die Sicherung notiert – welche stimmt?“) – als spätere Ausbaustufe vorgemerkt, nicht Teil von 1a.

### 9.11 Idempotenz

| Mittel | Wirkung |
|---|---|
| Abschnittskennung als Schlüssel in `stand.json` | derselbe Abschnitt wird nicht zweimal verarbeitet (Neustart, Rückfall, doppelter Auftrag) |
| Blockanker `^a-…` in der Tagesnotiz | vorhandener Abschnitt wird ersetzt statt angehängt |
| Faktanker aus der Prüfsumme des Textes | derselbe Fakt entsteht nicht doppelt |
| Laufkennung in jeder Journalzeile; Plan wird vor der Ausführung gespeichert | ein abgebrochener Lauf wird beim nächsten Start entweder zu Ende geführt oder zurückgenommen |
| Wiederholtes Ausführen einer bereits wirksamen Operation | keine Wirkung, Vermerk im Journal |

### 9.12 Sicherheit gegen Schreibfehler der KI

| Schutz | Ausführung |
|---|---|
| Prüfung vor dem Schreiben | Abschnitt 9.8 |
| Atomar | temporäre Datei im selben Ordner (Name beginnt mit `.`, damit Obsidian sie nicht zeigt), `fsync`, Umbenennen |
| Vorzustand | vor jeder Änderung Kopie nach `.gk/versionen/<lauf>/<pfad>`; 30 Tage bzw. die letzten 200 Läufe |
| Rücknahme-Journal | `.gk/journal/<datum>.jsonl`: `{lauf, nr, zeit, op, datei, vorher_sha, nachher_sha, modell, status}`; nur anhängen |
| Nie löschen ohne Journal | „Löschen“ heißt Verschieben nach `.gk/papierkorb/<lauf>/` mit Journalzeile; endgültig erst durch `aufbewahrung` nach 30 Tagen |
| Rücknahme | Befehl „Gedächtnis zurücknehmen“ (letzter Lauf) und Kommandozeile `python -m jarvis.gk --zuruecknehmen <lauf>`; stellt Dateien aus `versionen/` wieder her, schreibt selbst eine Journalzeile |
| Prüflauf nach dem Schreiben | jede geschriebene Datei wird neu gelesen und gegen das Kopfschema geprüft; bei Fehler sofortige Rücknahme des Laufs |
| Notbremse | mehr als 2 zurückgenommene Läufe am Tag → Gedächtnis-KI schaltet sich bis zum nächsten Tag ab, Meldung an die Anzeige |
| Sicherung | 14 nächtliche Stände wie bisher – zweite Ebene hinter dem Journal |

### 9.13 Zusammenspiel mit Sicherung, Suche, Schwärzer

**Sicherung (`sicherung.py`):**

- `brain/` (memory/ und verlauf/) wird vollständig kopiert → Themen, Tagesnotizen (neu darunter), Register, Journal, Versionen sind dabei. Der Wortlaut bleibt draußen, die 7-Tage-Frist gilt weiter auch für Sicherungen.
- Anzupassen: Kopie von `verlauf/*.md` nur noch als Übergang; `ausgabe/journal.jsonl` aufnehmen; `.gk/versionen/` und `.gk/papierkorb/` von der Sicherung **ausnehmen** (sonst vervielfachen sich Stände) – vom PO zu bestätigen; `.obsidian/workspace*.json` ausnehmen (ändert sich ständig, kein Wert).
- Die Sicherung nimmt die Schreibsperre für die Dauer der Kopie von `brain/` (Sekunden), damit kein halber Lauf gesichert wird. Der Dialog ist davon nicht betroffen.
- Achtung: Die Sicherung liegt unverschlüsselt auf einer Platte ohne wirksame Rechte. Mit den Themendateien wird ihr Inhalt reicher – Hinweis an den PO (offene Frage F-10).

**Suche (`index.sqlite`, FTS5):**

- Neue Quellenart `t` (Themendatei) neben `z` und `w`; der Abgleich über Änderungszeit und Größe bleibt.
- Zusätzliche Spalte bzw. Tabelle für Tags (`tag_vorkommen`); Suche nach Tag („Was haben wir zu Linux besprochen?“) wird möglich.
- Kopfdaten werden nicht als Fließtext indiziert (sonst trifft jede Suche nach „jarvis“ jede Datei).
- Der Index bleibt jederzeit neu aufbaubar und wird nicht gesichert.

**Schwärzer:**

- Jeder Schreibweg des Schreibers läuft durch den Schwärzer (wie heute `_schreibe`).
- Vor jedem Prompt an ein freies Modell: Schwärzer, dann Namensersatz (Abschnitt 11.4).
- Neu zu registrieren: der OpenRouter-Schlüssel; neues Muster für dessen Form.
- Der Schwärzer bleibt ein Schutz gegen **Schlüssel**, nicht gegen private Inhalte – das wird im Konzept bewusst nicht anders dargestellt.

---

## 10 Obsidian (Vorgabe 6)

### 10.1 Festlegungen

| Punkt | Festlegung |
|---|---|
| Vault | `~/.jarvis/brain/` (E-4, V2; darin `memory/` und `verlauf/`). Der PO öffnet diesen Ordner in Obsidian als Vault |
| Zugriff des Menschen | lesen und schreiben (MEM-02) |
| `.obsidian/` | gehört dem Menschen. Der Schreiber lehnt jeden Pfad ab, dessen Teil mit `.` beginnt, außer `.gk` |
| Verweise | Wikilinks `[[datei]]`, `[[datei|Anzeigetext]]`, `[[datei#^anker]]`; Dateinamen im Vault eindeutig; keine Markdown-Verweise auf Pfade |
| Tags | im Kopf als Liste ohne `#`; im Text mit `#`; Verschachtelung mit `/` |
| Eigenschaften | nur einfache Typen (Text, Liste, Datum `JJJJ-MM-TT`, Wahrheitswert); Verweise in Eigenschaften in Anführungszeichen |
| Tagesnotizen | Dateiname = Datum → Kern-Erweiterung „Tägliche Notizen“ kann auf `verlauf/<JJJJ>/` zeigen |
| Graph | Themen → Oberthema, Fakt → Tagesnotiz, Tagesnotiz → Themen ergeben einen zusammenhängenden Graphen; `_archiv/` und `_eingang/` lassen sich im Graphfilter ausblenden |
| Canvas | Jarvis erzeugt in 1a **keine** `.canvas`-Dateien; die Struktur ist dafür geeignet (ein Knoten je Datei). Vorgemerkt: erzeugte Themenkarte als spätere Ausbaustufe |
| Blockanker | `^f-…`, `^a-…` – nur Buchstaben, Ziffern, Bindestrich (Obsidian-Vorgabe) |
| Kommentare | `%% … %%` bzw. HTML-Kommentar für Hinweise, die in der Leseansicht nicht stören |
| Verborgenes | `.gk/` zeigt Obsidian nicht an; temporäre Dateien beginnen mit `.` |

### 10.2 Was Jarvis nicht tut

- Keine Obsidian-Erweiterungen voraussetzen (kein Dataview, kein Templater). Alles ist reines Markdown mit Kopfdaten.
- Keine Dateien in `.obsidian/`, kein Ändern von Einstellungen, kein Anlegen eines Vaults – das macht der Mensch einmal von Hand.
- Kein Verschieben oder Umbenennen von Dateien des Menschen.

### 10.3 Hinweis zu Erweiterungen des Menschen

Ein in diesem Vault eingeschaltetes Sync- oder Git-Plugin würde den Gedächtnisbaum an einen weiteren Ort tragen. Das ist eine Entscheidung des PO (weiterer Empfänger im Sinne von DEC-003) und kein Automatismus von Jarvis. Empfehlung: in diesem Vault keine Sync-Erweiterung, solange die Frage nicht entschieden ist (offene Frage F-9).

### 10.4 Gleichzeitige Bearbeitung durch Mensch und KI

Grundsatz: **Der Mensch gewinnt. Die KI wartet.**

| Fall | Erkennung | Verhalten |
|---|---|---|
| Datei des Menschen (ohne Kopf oder `verwaltet: mensch`) | Kopf | KI ändert nie; darf darauf verweisen |
| Mensch setzt `gesperrt: true` | Kopf | KI ändert nie, bis der Mensch es zurücknimmt |
| Mensch hat eine KI-Datei geändert | Prüfsumme in `stand.json` ≠ Prüfsumme der Datei | Die geplante Operation für diese Datei wird **nicht** ausgeführt. Die Datei gilt als neue Grundlage: Prüfsumme wird übernommen, die Operation im nächsten Lauf neu geplant. Journalzeile `mensch_geaendert` |
| Mensch ändert im Abschnitt `## Notizen` oder in eigenen Abschnitten | – | bleibt immer erhalten; der Schreiber ersetzt nur seine Abschnitte |
| Mensch löscht einen Fakt | Faktanker fehlt | KI legt ihn nicht wieder an: der Anker kommt in `stand.json` auf die Liste „vom Menschen entfernt“ |
| Mensch löscht eine Themendatei | Datei fehlt | Thema gilt als vom Menschen entfernt; Verweise darauf werden beim nächsten Lauf bereinigt; kein Neuanlegen unter demselben Namen |
| Mensch benennt um oder verschiebt | Name fehlt, gleiche Kopfdaten an anderem Ort | Obsidian passt die Verweise selbst an; die KI erkennt die Datei am Kopf (`titel`, `erstellt`) wieder und übernimmt den neuen Ort |
| Beide schreiben im selben Augenblick | Prüfsumme wird unmittelbar vor dem Umbenennen noch einmal geprüft | bleibt ein Fenster von Millisekunden; der Vorzustand liegt in `versionen/`, Obsidian bewahrt eigene Wiederherstellungsstände. Als Restrisiko benannt |
| Obsidian hat die Datei offen | – | Obsidian lädt extern geänderte Dateien neu; ungespeicherte Eingaben des Menschen können eine KI-Änderung überschreiben → wird beim nächsten Lauf als „Mensch hat geändert“ erkannt, nichts geht still verloren |

Wunsch an den Menschen (Dokumentation, kein Zwang): eigene Anmerkungen unter `## Notizen` oder in eigenen Dateien; dann gibt es keine Konflikte.

---

## 11 Sicherheit und Bedrohungsmodell

### 11.1 Neue Werte, die zu schützen sind

| Wert | Schutzziel |
|---|---|
| Gesprächsinhalt, Profil, Themendateien | Vertraulichkeit gegenüber Dritten (neu: Modellanbieter hinter OpenRouter) |
| Gedächtnisbaum | Unversehrtheit (keine falschen, eingeschleusten oder verlorenen Einträge) |
| OpenRouter-Schlüssel | Vertraulichkeit; kein Missbrauch für bezahlte Modelle |
| Ausgabeordner und das Laufwerk darum | nichts außerhalb des Ordners, nichts Bestehendes verändert |
| Dialog | Verfügbarkeit und Antwortzeit unabhängig vom Hintergrund |

### 11.2 Bedrohungen und Gegenmaßnahmen

| Nr | Bedrohung | Weg | Gegenmaßnahme | Rest |
|---|---|---|---|---|
| B-1 | Private Inhalte gelangen zu Dritten und in Trainingsdaten | Prompt an freies Modell | **für den Prototyp vom PO hingenommen (DEC-005)**; Schwärzer gegen Schlüssel; Schalter je Datenklasse vorhanden; Minderung (Namensersatz, Kontoschalter, lokale Alternative) in TASK-109 | **hoch und dauerhaft:** Wortlaut, Profil und Themen liegen bei unbekannten Anbietern, ggf. in Trainingsdaten; nicht rückholbar |
| B-2 | Dauerhafte Prompt-Injection über das Gedächtnis | Text aus Dialog (auch Fernseher), Antwort eines fremden Modells oder Hand des Menschen landet in einer Datei, die in jeden Prompt geht | Operationen statt freiem Text; Längen, Maskierung, Auffälligkeitsfilter; in den Prompt gelangen nur `kurz`, Themenliste und Fakten, weiterhin als Datenblock markiert; Injektions-Testsatz um Gedächtnisfälle erweitert; in 1a kein Werkzeug, das ausgenutzt werden könnte | falsche Erinnerung möglich; Schaden auf Antwortqualität und `datei_schreiben` (begrenzt) beschränkt. **Ab Stufe 2 (Werkzeuge) neu zu bewerten** |
| B-3 | Das freie Modell liefert böswillige oder unsinnige Pläne | Modellantwort | Planschema, geschlossene Operationsmenge, Grenzen je Lauf, Probephase, Journal und Rücknahme, Notbremse | Qualitätsverlust bis zur Rücknahme |
| B-4 | Pfad-Ausbruch | Titel oder Themenname mit `../`, absolute Pfade, Verknüpfungen | Namen bildet nur der Code aus einer Positivliste von Zeichen; `realpath`-Prüfung; `O_NOFOLLOW`, `O_EXCL` | – |
| B-5 | Überschreiben oder Zerstören von Nutzerdateien | Ausgabe | nur neue Dateien; kein Ändern/Löschen in 1a | – |
| B-6 | Volllaufen von Platte oder Laufwerk | viele/große Dateien, wachsende Versionen | Grenzen je Datei, Tag und Ordner; Aufbewahrung 30 Tage | – |
| B-7 | Schlüsselabfluss | Protokoll, Fehlertext, Prompt, Journal, Ausgabedatei | Schlüssel nur im Arbeiter; Registrierung beim Schwärzer; Fehlertexte gekürzt und geschwärzt; kein Schlüssel im Katalogabruf | – |
| B-8 | Kosten durch nicht mehr freies Modell | Preiswechsel, falsche Kennung | Prüfung „frei“ bei jedem Aufruf gegen den Katalog; Konto ohne Guthaben (Empfehlung) | – |
| B-9 | Fremder Inhalt aus dem Katalog | manipulierte Modellliste (Name, Beschreibung) | nur Positivfelder, Zeichenmuster für Kennungen, Größenobergrenze; nichts davon in Prompts oder in die Anzeige ohne Maskierung | – |
| B-10 | Dialog wird ausgebremst | CPU, Platte, Sperren | eigener Prozess, niedrigste Priorität, keine Sperre im Lesepfad, Dateikopplung | kurze Plattenlast beim Schreiben |
| B-11 | Wettlauf Mensch ↔ KI im Vault | gleichzeitiges Schreiben | Prüfsummenvergleich, „Mensch gewinnt“, Vorzustände | Millisekundenfenster |
| B-12 | Jede Stimme gilt als Creator (SIC-09) | Fernseher löst `datei_schreiben` oder „Merk dir …“ aus | Grenzen; Journal; Mute; keine kritische Aktion in 1a | hingenommen wie in Stufe 1 |
| B-13 | Ausgabedateien liegen auf einem Laufwerk ohne Rechte | Netzlaufwerk | Schwärzer; Hinweis an den PO; keine Geheimnisse in Ausgaben | Inhalt ist dort so offen wie das Laufwerk |
| B-14 | PDF-Erzeugung als Angriffsfläche | Markdown aus dem Modell | eigener kurzlebiger Prozess ohne Netz, kein HTML, keine Bilder, keine externen Verweise, Zeit- und Größenlimit | – |
| B-15 | Aktive Inhalte in SVG (Ausblick) | spätere Anzeige | Abschnitt 14 | – |
| B-16 | Verfälschter Arbeiter-Auftrag | Dateien im Auftragsordner | Ordner 0700 unter der Datenwurzel; Schemaprüfung jeder Auftrags- und Ergebnisdatei; nur der eigene Benutzer kann schreiben | wer als derselbe Benutzer schreiben kann, hat ohnehin Zugriff auf alles |

### 11.3 Rechtematrix (Ergänzung zu `security-decisions.md` §4.2)

| Modellrolle | Kontext | Lokale Aktionen | Schreiben | Netz |
|---|---|---|---|---|
| Orchestrator / Agent (Dialog) | Live-Dialog | `verlauf_zeigen`, `verlauf_suchen`, `gedaechtnis_zeigen` (lesend); `datei_schreiben` (nur neue Datei im Ausgabeordner, nach Regel SIC-08) | – | Anthropic |
| Aufräumer (Kern, Rückfall) | nur der Abschnitt | keine | Tagesnotiz, Profil, `_eingang/` über den Schreiber | Anthropic |
| **Gedächtnis-KI** (neu) | nur die Eingabe des Auftrags (A8) | **keine** | **nur Operationen** an den Schreiber, nur unter `brain/` | nur der konfigurierte Modellzugang |

### 11.4 Datenminimierung vor freien Modellen

Mit DEC-005 ist der Abfluss für den Prototyp hingenommen; die Schritte 1, 2, 4 und 6 werden trotzdem in 1a gebaut (geringer Aufwand, Grundlage für TASK-109), die Schritte 3 und 5 sind TASK-109.

Reihenfolge vor jedem Prompt an `frei_extern`:

1. **Klassenprüfung:** Der Arbeiter stellt den Prompt nur aus Bausteinen zusammen, deren Klasse für `frei_extern` freigegeben ist. Die Prüfung sitzt im Code, der den Prompt baut (eine Stelle), und ist mit Tests belegt („bei Vorgabekonfiguration enthält kein Prompt Text aus Wortlaut, Profil oder Fakten“).
2. **Schwärzer** (Schlüssel).
3. **Namensersatz (TASK-109, in 1a abgeschaltet):** Namen aus einer lokalen Liste (`~/.config/jarvis/namen.yaml`: eigener Name, Familie, Orte, Arbeitgeber; vom PO gepflegt) werden durch Platzhalter `P1`, `O1` … ersetzt und im Ergebnis zurückgesetzt. Zusätzlich Muster für E-Mail-Adressen, Telefonnummern, IBAN, Zahlenfolgen ≥ 6 Stellen. Das ist **Minderung, keine Anonymisierung**.
4. **Sparsamkeit:** nur die für den Auftrag nötigen Stücke (z. B. Titel und Tags statt Inhalte), feste Obergrenze an Zeichen je Prompt.
5. **Anfrageparameter:** soweit der Dienst es anbietet, Ausschluss von Endpunkten, die Eingaben speichern oder zum Training nutzen; keine identifizierenden Kopfzeilen.
6. **Protokoll:** je Aufruf Modellkennung, Datenklassen, Zeichenzahl, Ergebnis – **ohne** Inhalt. So ist jederzeit belegbar, welche Klasse wann wohin ging.

### 11.5 Vorschlag neuer Anforderungen

Nummern sind Vorschläge; R2 und der PO übernehmen sie oder nicht.

| ID | Anforderung | Prio |
|---|---|---|
| SIC-13 | **Ausgabeordner:** Jarvis schreibt Nutzerdateien nur in den konfigurierten Ausgabeordner. Dateinamen bildet der Kern; ein Modell kann weder Pfad noch Endung frei bestimmen. Verknüpfungen werden nicht verfolgt. | M |
| SIC-14 | **Nichts ersetzen, nichts löschen:** In Stufe 1a legt Jarvis im Ausgabeordner nur neue Dateien an. Ersetzen und Löschen kommen erst mit dem zweiten Kanal (SIC-12). | M |
| SIC-15 | **Grenzen der Ausgabe:** Größe je Datei, Anzahl je Tag und Gesamtgröße des Ordners sind begrenzt und konfigurierbar; nur Formate der Positivliste, keine ausführbaren oder aktiven Formate. | M |
| SIC-16 | **Gedächtnis-KI ohne Werkzeuge:** Die Gedächtnis-KI hat keine Werkzeuge und keinen Zugriff nach außen. Sie verändert das Gedächtnis ausschließlich über geprüfte Operationen im Gedächtnisbaum. | M |
| SIC-17 | **Empfänger je Datenklasse:** Welche Datenklasse (Tags, Zusammenfassung, Wortlaut, Profil/Themen) an welchen Modellzugang geht, ist konfiguriert und vom PO entschieden. Ohne Entscheidung gehen an freie externe Modelle nur Tags und Zählwerte. | M |
| SIC-18 | **Getrennte Schlüssel:** Der Schlüssel des freien Modellzugangs liegt außerhalb des Repos, ist nur dem Gedächtnis-Arbeiter bekannt und erscheint nie in Prompts, Protokollen oder Dateien. Der Kern kennt ihn nicht, der Arbeiter kennt den Claude-Schlüssel nicht. | M |
| SIC-19 | **Rücknehmbarkeit:** Jede Änderung der Gedächtnis-KI steht mit Vorzustand in einem Journal und ist rücknehmbar. Inhalte werden nie ohne Journal entfernt; Entferntes bleibt 30 Tage wiederherstellbar. | M |
| SIC-20 | **Gedächtnisinhalt ist Daten:** Alles, was aus dem Gedächtnis in einen Prompt gelangt, ist als Daten gekennzeichnet; von einem Modell erzeugte Einträge werden vor dem Schreiben geprüft (Länge, Form, Auffälligkeit). | M |
| SIC-21 | **Harte Tagesgrenzen im Hintergrund:** Anfragen, Läufe und Operationen der Gedächtnis-KI sind je Tag begrenzt; beim Erreichen ruht sie bis zum nächsten Tag. Ein nicht (mehr) freies Modell wird nie aufgerufen. | M |
| SIC-22 | **Mensch hat Vorrang:** Vom Menschen geänderte oder gesperrte Gedächtnisdateien überschreibt Jarvis nicht. Den Ordner `.obsidian` verändert Jarvis nie. | M |
| SIC-23 | **Aktive Bildformate (Ausblick):** SVG wird nur ohne Skripte, ohne externe Verweise und ohne eingebettete Fremdinhalte dargestellt. | M (Stufe 3) |

Funktional (Vorschlag): MEM-13 Tags je Wortwechsel; MEM-14 Themen- und Unterthemendateien mit Themenliste in `MEMORY.md`; MEM-15 Gedächtnis-KI im Hintergrund, Ausfall folgenlos; MEM-16 Obsidian-taugliche Ablage; MEM-17 Themenabruf im Dialog; AUS-01 Datei auf Zuruf im Ausgabeordner (Markdown, PDF, weitere auf Wunsch); AUS-02 Ausgabejournal; ORC-07 freier Modellzugang für Hintergrundaufgaben mit konfigurierbarer Rangliste.

---

## 12 Abläufe

### 12.1 Pause → Aufräumen → Organisieren → Themendateien

```mermaid
sequenceDiagram
    participant K as Kern (Pflegeschleife)
    participant AO as gk/auftraege
    participant W as Arbeiter
    participant M as Modellzugang (je Datenklasse)
    participant S as Schreiber
    participant V as Vault brain/
    Note over K: 10 min ohne Äußerung
    alt K3 steht auf anthropic
        K->>K: Abschnitt mit Haiku zusammenfassen (wie heute)
        K->>K: Dialogkontext durch Zusammenfassung ersetzen
        K->>AO: Auftrag "abschnitt" {id, zusammenfassung, tags, merkpunkte}
    else K3 für die Gedächtnis-KI freigegeben
        K->>AO: Auftrag "abschnitt" {id, verweis auf Wortlautzeilen}
    end
    W->>AO: übernehmen (umbenennen nach in_arbeit)
    opt Zusammenfassung fehlt
        W->>M: zusammenfassen
        M-->>W: Zusammenfassung + Merkpunkte
        W->>K: Ergebnis (Datei) – Kern ersetzt den Dialogkontext
    end
    W->>S: Tagesnotiz schreiben (Anker ^a-id)
    S->>V: atomar, Journal
    W->>W: Tag-Statistik rechnen (ohne Modell)
    W->>M: Plan anfordern (Statistik, Themenliste, je nach Freigabe Zusammenfassung)
    M-->>W: Plan (Operationen)
    W->>S: Operationen einzeln prüfen und ausführen
    S->>V: Themendateien, MEMORY.md neu erzeugen, Tags.md
    S-->>W: Bericht (ausgeführt / Vorschlag / abgelehnt)
    W->>AO: Auftrag erledigt, Ergebnisdatei
    K->>K: Ergebnis abholen: Tag-Vorrat und Themenliste für den nächsten Abschnitt neu laden
    Note over K,W: Kommt während alledem eine Äußerung, läuft der Dialog ungestört weiter.
```

### 12.2 Frist abgelaufen → Rückfall

```mermaid
sequenceDiagram
    participant K as Kern
    participant AO as gk/auftraege
    participant W as Arbeiter
    K->>AO: Auftrag "abschnitt"
    Note over W: hängt, ist abgestürzt oder hat kein Modell
    K->>K: Frist 180 s abgelaufen oder Herzschlag fehlt
    K->>AO: Auftrag nach rueckfall/ umbenennen
    alt Umbenennen gelungen
        K->>K: aufraeumen() wie heute (Haiku), einfache Ablage über den Schreiber
        K->>K: Dialogkontext ersetzen
    else Auftrag schon erledigt
        K->>K: Ergebnis übernehmen
    end
    Note over W: später: findet den Auftrag nicht mehr → verwirft sein Ergebnis,<br>sortiert _eingang/unsortiert.md beim nächsten Lauf ein
```

### 12.3 Modellauswahl und Rückfall

```mermaid
flowchart TD
    A[Auftrag braucht Modell] --> B{Datenklasse der Eingabe<br>für frei_extern freigegeben?}
    B -- nein --> Z1[Zuständigen laut Konfiguration nehmen:<br>anthropic → Kern / lokal / aus]
    B -- ja --> C{Tageszähler < Grenze?}
    C -- nein --> Z2[freier Zugang ruht bis morgen → Rückfall]
    C -- ja --> D{Katalog jünger als 24 h?}
    D -- nein --> E[GET /models ohne Schlüssel] --> F{gelungen?}
    F -- nein --> G{alter Katalog < 7 Tage?}
    G -- nein --> Z2
    G -- ja --> H
    F -- ja --> H[Kandidaten filtern: frei, nicht gesperrt,<br>Kontext, Zustand; nach Rangliste ordnen]
    D -- ja --> H
    H --> I{Kandidat vorhanden?}
    I -- nein --> Z2
    I -- ja --> J{Eignungstest für dieses Modell bekannt?}
    J -- nein --> K[Eignungstest mit synthetischen Daten] --> L{bestanden?}
    L -- nein --> M[24 h ungeeignet] --> H
    L -- ja --> N
    J -- ja --> N[Aufruf mit Datenstrom]
    N --> O{Ergebnis}
    O -- "200, Plan gültig" --> P[fertig; Modell bleibt gewählt]
    O -- "Plan ungültig" --> Q[einmal neu, dann nächstes Modell] --> H
    O -- "429 / 5xx / Zeitlimit" --> R[Modell abkühlen] --> H
    O -- 404 --> S[Modell entfernen, Katalog neu] --> D
    O -- 401 --> T[alle freien Aufrufe anhalten, Meldung] --> Z2
    O -- 402 --> U[Zugang bis morgen pausieren] --> Z2
    O -- offline --> V[pausieren, später erneut] --> Z2
```

### 12.4 Datei schreiben

```mermaid
sequenceDiagram
    participant U as Nutzer
    participant O as Orchestrator
    participant R as Rechteprüfung
    participant A as Dateiausgabe
    participant P as Hilfsprozess PDF
    participant F as Ausgabeordner
    participant Z as Anzeige
    U->>O: "Schreib mir das als PDF"
    O->>O: Befehl erkannt oder Modell liefert lokale_aktion datei_schreiben
    O->>R: pruefe(datei_schreiben, format)
    alt erste Nutzung
        R-->>O: fragen
        O->>U: "Darf ich Dateien im Ausgabeordner ablegen?"
        U->>O: "Ja, immer"
        O->>R: Regel speichern
    end
    R-->>O: erlauben
    O->>A: schreibe(titel, format, langfassung)
    A->>A: Name bilden, Grenzen prüfen, schwärzen
    opt PDF
        A->>P: Markdown → PDF (Zeitlimit)
        P-->>A: Bytes
    end
    A->>F: temporär schreiben, fsync, umbenennen (nur neu)
    A->>A: Ausgabejournal, Protokoll
    A-->>O: Dateiname
    O->>U: "Gespeichert als …"
    O->>Z: Hinweis mit Dateiname
```

---

## 13 Fehlerfälle

| Nr | Fehlerfall | Verhalten | Für den Nutzer |
|---|---|---|---|
| FF-01 | Arbeiter läuft nicht / stürzt ab | Kern: Rückfall auf `aufraeumen()`; systemd startet den Arbeiter neu | nichts |
| FF-02 | Arbeiter hängt | Frist → Rückfall; Watchdog der Unit beendet ihn | nichts |
| FF-03 | Kein Netz | freier Zugang pausiert; Aufräumen entfällt wie heute; Aufträge bleiben liegen | Offline-Meldung nur bei Fragen (wie heute) |
| FF-04 | Kein freies Modell verfügbar oder Tagesgrenze erreicht | Rückfall für `abschnitt`; Themen- und Tag-Pflege warten | nichts; Eintrag im Protokoll, einmal am Tag Hinweis in der Anzeige |
| FF-05 | Schlüssel ungültig (401) | freier Zugang hält an | einmalige Meldung im Banner |
| FF-06 | Plan ungültig | einmal neu, nächstes Modell, sonst Auftrag `fehler` und Wiedervorlage beim nächsten Lauf | nichts |
| FF-07 | Schreibfehler (Platte voll, Rechte) | Lauf wird zurückgenommen; Journalzeile; Arbeiter pausiert 15 min | Meldung im Banner |
| FF-08 | Abbruch mitten im Lauf (Strom, Neustart) | beim Start: gespeicherter Plan + Journal → Lauf zu Ende führen oder zurücknehmen | nichts |
| FF-09 | Mensch hat Datei geändert | Operation ausgelassen, neu geplant | nichts |
| FF-10 | Themendatei beschädigt (Kopf nicht lesbar) | Datei gilt als Datei des Menschen (nicht anfassen), Hinweis in `_eingang/`; Themenabruf überspringt sie | Hinweis in `_eingang/` |
| FF-11 | Tag-Register beschädigt | aus `tag-zugang.jsonl`, Tagesnotizen und Themenköpfen neu aufbauen; bis dahin Tags ohne Vorrat | nichts |
| FF-12 | Ausgabeordner nicht erreichbar | Warteschlange lokal, Nachreichen | „Das Laufwerk ist nicht erreichbar; ich lege die Datei ab, sobald es wieder da ist.“ |
| FF-13 | Ausgabegrenze erreicht | Absage | „Für heute ist die Grenze für Dateien erreicht.“ |
| FF-14 | PDF-Erzeugung scheitert oder überschreitet das Zeitlimit | Markdown wird stattdessen abgelegt | „PDF hat nicht geklappt, ich habe Markdown abgelegt.“ |
| FF-15 | Antwort für die Datei abgeschnitten | nicht als fertig melden (Abschnitt 5.7) | Ansage |
| FF-16 | Modell liefert keine oder ungültige Tags | lokaler Rückfall | nichts |
| FF-17 | Zwei Arbeiter gleichzeitig | Sperrdatei (Muster `einzelinstanz.py`); der zweite beendet sich | nichts |
| FF-18 | Notbremse (> 2 Rücknahmen am Tag) | Gedächtnis-KI aus bis morgen, Rückfall | Meldung im Banner |
| FF-19 | Uhr springt, Tageswechsel | Abschnittskennung trägt das Datum des Beginns; Tageszähler nach dem Datum der Uhr des Kerns | nichts |

---

## 14 Ausblick: SVG in der Anzeige (Vorgabe 7)

Nur Vorbehalt, keine Planung.

- **Schnittstelle:** Die IPC-Nachricht `fenster_oeffnen` hat das Feld `art` (ARCH-046). Der Wert `svg` wird reserviert. Die Anzeige bekommt **kein** rohes SVG zur Ausführung, sondern entweder ein vom Kern gerastertes Bild oder einen geprüften Dateiverweis aus dem Ausgabeordner.
- **Risiken von SVG:** Skripte (`<script>`, Ereignisattribute wie `onload`), externe Verweise (`href` auf `http:`, `file:`, `data:`), eingebettete Fremdinhalte (`<foreignObject>`, `<image>`, `<use>` mit fremder Quelle), Stilregeln mit `url()`, XML-Besonderheiten (externe Entitäten, Entitäten-Lawinen), sehr große oder tief verschachtelte Dokumente.
- **Leitplanken für später:** Darstellung nur über einen statischen Renderer (in Qt: `QSvgRenderer`, statischer SVG-Umfang ohne Skripte) in ein Rasterbild; vorher Prüfung gegen eine Positivliste von Elementen und Attributen; XML-Verarbeitung ohne externe Entitäten und mit Größen- und Tiefenlimit; der Netzzugriff der Anzeige bleibt gesperrt; SVG als **Ausgabeformat** erst zusammen mit dieser Prüfung freigeben (bis dahin steht `svg` auf der Sperrliste, Abschnitt 5.3).
- **Anforderung:** SIC-23 (Vorschlag), Umsetzung mit ANZ-03 in Stufe 3.

---

## 15 Kosten und Latenz

Alle Zahlen sind **Schätzungen** aus Token-Mengen und der Preistabelle der Konfiguration; gemessen ist nichts davon. Ein kurzer Messlauf (Fake für Tests, echter Lauf nur als Spike mit Kostenprotokoll) gehört in die Umsetzung.

### 15.1 Dialogpfad

| Punkt | Wirkung |
|---|---|
| Zeit bis zum ersten gesprochenen Satz | **unverändert** – Tags stehen in `<meta>` hinter Sprechtext und Anzeige; Auftragsdatei schreiben < 5 ms; Themenabruf < 20 ms ohne Modell |
| Gesamtdauer einer Antwort | plus Zeit für etwa 25 Ausgabe-Token (Größenordnung 0,2–0,3 s nach dem Sprechbeginn, nicht hörbar) |
| Eingabe je Anfrage | plus etwa 250 Token Tag-Vorrat (fest, zwischengespeichert) und bis zu etwa 300 Token Themenauszug (veränderlich, nicht zwischengespeichert) |
| Mehrkosten je Anfrage (Haiku) | Tags etwa 0,00015 USD; Themenauszug etwa 0,0003 USD → zusammen unter 0,0005 USD |
| Mehrkosten im Monat | bei 200 Anfragen am Tag etwa 3 USD im ungünstigen Fall; mit Themenauszug nur bei Treffern deutlich weniger |
| Risiko | Der Tag-Vorrat im festen Teil ändert sich an Abschnittsgrenzen → dort einmal Neuaufbau des Zwischenspeichers (wie heute schon nach jedem Aufräumen durch geändertes Gedächtnis) |

### 15.2 Hintergrund

| Aufgabe | gestuft (Option C, Gegenstand von TASK-109) | **alles frei (Option A, Vorgabe nach DEC-005)** |
|---|---|---|
| Abschnitt zusammenfassen (K3) | Haiku wie heute, etwa 0,003–0,005 USD je Lauf, Kategorie `hintergrund` | frei, 0 USD |
| Fakten in Themen schreiben (K2/K4) | Haiku, zusätzlich etwa 0,003–0,01 USD je Lauf | frei |
| Ordnen, Clustern, Tag-Pflege (K1) | frei, 0 USD | frei |
| Summe im Monat (5–15 Läufe am Tag) | etwa 1–5 USD aus dem Claude-Guthaben | 0 USD |
| Freie Anfragen am Tag | etwa 5–20, Grenze 40 | etwa 15–40, Grenze eng |

Folgerung: Der Unterschied zwischen „gestuft“ und „alles frei“ liegt bei wenigen Dollar im Monat. Das ist der Betrag, gegen den die Datenschutzfrage abzuwägen ist.

Folge der Vorgabe „alles frei“ für das Kontingent: 15–40 freie Anfragen am Tag liegen nahe an der vermuteten Tagesgrenze eines Kontos ohne Guthaben. Reicht das Kontingent nicht, greift der Rückfall auf Haiku (Kosten wie heute) – der Spike muss zeigen, wie oft das geschieht (Prüfpunkt P-1).

Hinweis zur Budgetlogik: Aufrufe an freie Modelle kosten 0 USD, werden aber trotzdem im Protokoll und in einer eigenen Kategorie `hintergrund_frei` gezählt (Anzahl, Token), damit die Tagesgrenzen (A4) und die Statusleiste stimmen.

### 15.3 Rechnerlast

| Punkt | Budget |
|---|---|
| Arbeiter im Leerlauf | ≤ 80 MB, keine CPU |
| Arbeiter im Lauf | ≤ 150 MB; CPU-Arbeit nur Lesen, Rechnen der Statistik, Schreiben – Sekundenbruchteile; die Wartezeit liegt beim Modell |
| Priorität | `Nice=19`, CPU-Klasse `idle`, E/A-Klasse `idle` – Parakeet und Piper behalten Vorrang |
| Lokales Modell (Option D) | **nicht bewertet**; auf dieser CPU voraussichtlich Minuten je Lauf und spürbare Last → nur nach Spike, mit Anhalten bei Sprachbeginn |
| PDF | ≤ 5 s, eigener Prozess; Start von Qt offscreen etwa 0,5–1 s (zu messen) |

---

## 16 Teststrategie

Grundsatz wie bisher: **Fake-Modell, keine echten Aufrufe in Tests**, Netzsperre der Testumgebung bleibt aktiv; echte Aufrufe nur in Spikes über das Startskript mit Kostenprotokoll.

| Ebene | Gegenstand | Mittel |
|---|---|---|
| Einheit | Tag-Normalform, Synonyme, Statusübergänge | Tabellentests, eigenschaftsbasierte Tests (beliebige Zeichenketten → gültiger Tag oder verworfen) |
| Einheit | Dateinamenbildung Ausgabe und Themen | Angriffsliste: `../`, absolute Pfade, NUL, Unicode-Tricks, reservierte Zeichen, überlange Namen, führende Punkte |
| Einheit | Schreiber: jede Operation, jede Ablehnung | temporäre Datenwurzel; Vorher/Nachher-Vergleich der Dateien; Journal vollständig |
| Einheit | Rücknahme | Lauf ausführen, zurücknehmen → Bytegleichheit mit dem Vorzustand |
| Einheit | Idempotenz | denselben Plan zweimal ausführen → zweiter Lauf ohne Wirkung |
| Einheit | Katalogfilter, Auswahl, Rangliste | aufgezeichnete, **synthetische** Katalogantworten als Testdaten |
| Einheit | Fehlerdeutung 400/401/402/404/429/5xx/Zeitlimit/Stromfehler | Fake-Transport (kein Netz), simulierte Uhr für Wartezeiten |
| Einheit | Grenzwerte | simulierte Uhr: Minuten- und Tageszähler, Abschaltung, Wiederanlauf am nächsten Tag |
| Einheit | Datenklassen-Sperre | „steht eine Klasse nicht auf `frei_extern`, enthält kein Prompt an ein freies Modell Text dieser Klasse“ (für jede Klasse einzeln); Markertexte in den Testdaten, Prüfung des abgefangenen Prompts |
| Einheit | Namensersatz hin und zurück | bekannte Namen, Teilwörter, Groß-/Kleinschreibung |
| Einheit | Schwärzer | neuer Schlüssel und Muster in Prompt, Protokoll, Journal, Fehlertext |
| Integration | Kern ↔ Arbeiter über den Auftragsordner | zwei Prozesse in der Testumgebung, Fake-Modell mit festen Plänen; Fälle: Erfolg, Frist, Absturz, doppelte Übernahme |
| Integration | Dialog bleibt schnell | Arbeiter mit künstlich langsamem Fake; Zeit bis zum ersten Satz unverändert (Marker `zeit`) |
| Integration | Rückfall | Arbeiter aus → Ergebnis entspricht dem heutigen Verhalten (bestehende Tests zu `aufraeumen()` bleiben grün und unverändert) |
| Integration | Mensch ↔ KI | Datei zwischen Planung und Ausführung ändern → Operation ausgelassen, Inhalt des Menschen erhalten |
| Integration | Sicherung | Stand enthält Themen und Tagesnotizen, nie den Wortlaut; Wiederherstellung ergibt denselben Baum |
| Integration | Suche | Themen und Tags auffindbar; Kopfdaten nicht als Treffer |
| Sicherheit | Prompt-Injection über das Gedächtnis | Testsatz `tests/fixtures/prompt_injection/cases.yaml` erweitern: Anweisungstext im Wortlaut, in einer Themendatei, im Plan des Fake-Modells, im Modellnamen des Katalogs |
| Sicherheit | Ausgabeordner | Verknüpfung als Wurzel/Monatsordner/Ziel, vorhandene Datei, volle Platte, fehlendes Laufwerk, gesperrte Endungen |
| Sicherheit | `.obsidian/` unberührt | Prüfsumme des Ordners vor und nach allen Schreiber-Tests |
| Format | Obsidian-Tauglichkeit | Prüfer für Kopfdaten (Schema), Verweise (Ziel vorhanden, Name eindeutig), Tags (Normalform); zusätzlich **einmalige Sichtprüfung durch den PO** in Obsidian mit einem erzeugten Beispiel-Vault aus synthetischen Daten |
| Spike (echt, außerhalb der Tests) | Qualität freier Modelle für Pläne; Verfügbarkeit über mehrere Tage; Grenzwerte | Startskript, synthetische Daten, Kostenprotokoll (0 USD erwartet), Bericht unter `docs/spikes/` |
| Spike (echt) | Tags im selben Aufruf: Trefferquote Wiederverwendung, Zusatzlatenz | wie SPIKE-063, N ≥ 20 |

Nicht testbar ohne Außenwelt und deshalb ausdrücklich offen: die tatsächlichen Datenschutzzusagen der Anbieter; das Verhalten von Obsidian bei gleichzeitig geöffneter Datei (nur Sichtprüfung).

---

## 17 Änderungen an bestehenden Dokumenten (nur Liste, nichts wurde geändert)

| Dokument | Änderung |
|---|---|
| `docs/requirements.md` | Stufe 1a in §8; neue Anforderungen (MEM-13 … -17, AUS-01/-02, ORC-07, SIC-13 … -23); RB-07 präzisieren („keine Werkzeuge; lokale Aktionen des Kerns zählen nicht als Werkzeug“); MEM-02 (MEMORY.md wird Themenliste); MEM-10/-11 (Zuständigkeit) |
| `requirements/system.yaml`, `requirements/software.yaml` | neue SYS-REQ/SWR mit Akzeptanzkriterien für 1a (durch R2), neue Baseline, G1 |
| `docs/architecture.md` | §1 Leitlinie zur Gedächtnis-KI; §2 „Externe Dienste“ (OpenRouter); §3 Komponenten ARCH-051 … -056; §4.1 Prozessbild; §4.4 Vertrauensgrenzen; §5.3 lokale Aktionen; §6 Zuordnung; §7 Budgets; ARCH-046 (`svg`) |
| `docs/adr/ARCH-002-modellzugang-runtime.md` | Verweis: zweiter Adapter `openai_kompatibel`, nur Hintergrund |
| `docs/adr/ARCH-003-antwortformat-streaming.md` | `meta.tags`, `meta.art`, `lokale_aktion.datei_schreiben`, `gedaechtnis_zeigen` |
| `docs/adr/ARCH-006-persistenz-gedaechtnis.md` | Ergänzung durch ARCH-011: Jarvis pflegt `MEMORY.md` als Themenliste; Themenbaum; Tagesnotizen unter `brain/verlauf/` |
| `docs/adr/ARCH-007-prozessaufsicht.md` | zweite Unit `jarvis-gedaechtnis` (Priorität, Dateirechte, Neustart) |
| `docs/adr/ARCH-008-konfiguration.md` | neue Datei `gedaechtnis_ki.yaml`, Abschnitt `ausgabe:`, `namen.yaml` |
| `docs/data-model.md` | an den gebauten Stand angleichen (kein `zustand.sqlite`); Wortlautfelder; Vault-Struktur; Kopfschema; Journal; Aufbewahrung Versionen/Papierkorb |
| `docs/threat-model.md` | VG-6 … VG-9, Bedrohungen B-1 … B-16, Restrisiken |
| `docs/security-decisions.md` | §2 zweiter Schlüssel; §3 Datenklassen K0–K4; §4.2 Rechtematrix; §5 Stand A1–A9 für die Gedächtnis-KI |
| `docs/decisions/` | DEC-005 liegt vor; zu ergänzen um die Klärung „Daten Dritter“ (Widerspruch zu DEC-003, F-1); ggf. DEC-006 (Betriebsart der Gedächtnis-KI, ergänzt P-07/DEC-002) |
| `docs/third-party.md` | OpenRouter als Dienst; `httpx` als direkte Abhängigkeit (falls E-7 so entschieden) |
| `docs/model-setup.md` | Prompt-Budgets (getrennt), Tag-Vorrat, Themenauszug; Beschreibung der freien Modelle (Bezug, Bedingungen) |
| `docs/ipc-api.md` | Hinweis „Datei gespeichert“; reservierter Wert `art: svg` |
| `docs/nutzerprofile.md` | Verhaltensfälle: Datei auf Zuruf, „Was weißt du über …?“, Rücknahme |
| `docs/discovery/konzept.md` | §8 Gedächtniskonzept, §12 Ausbaustufen (1a), §14 Entscheidungen |
| `docs/projekt-beschreibung.md` (+ PDF), `docs/projekt-status.md` | Stufe 1a |
| `docs/stufe2/README.md` | Hinweis: Maskierung von Fremdinhalten und Injektionstests werden mit 1a teilweise schon wieder gebraucht (Gedächtnis als Eingang) |
| `tests/fixtures/prompt_injection/cases.yaml` | neue Fälle (Abschnitt 16) |
| `.env.example` bzw. Einrichtungsanleitung | Ort und Name des zweiten Schlüssels (`~/.config/jarvis/openrouter.env`), ohne Wert |
| `PROJECT_CONTEXT.md` | erzeugt `msdp build` |

---

## 18 Vorschlag Ticketzerlegung Stufe 1a

**Stand 2026-12-19: Tickets angelegt** (EPIC-110; `1a-NN` entspricht SPIKE-111 … TASK-138 in dieser Reihenfolge, 1a-01 = SPIKE-111, 1a-28 = TASK-138; alle im Backlog). Ursprünglich: Kennungen `1a-NN` sind Platzhalter. Ebene nach `process/docs/05`: **A** Durchstich im Gutfall, **B** Ausbau, **C** Härtung.

| Nr | Titel | Ebene | Hängt ab von | Bemerkung |
|---|---|---|---|---|
| 1a-00 | (erledigt mit DEC-006, offen nur F-1) Entscheidungen PO einholen: Daten Dritter (DEC-005 ↔ DEC-003), OpenRouter-Konto, Thread/Prozess, Vault-Lage, Betriebsart; G1/G2 für 1a | – | – | Voraussetzung für alles ab 1a-09 |
| 1a-01 | Spike: freie Modelle – Katalog, Verfügbarkeit, Grenzwerte, Planqualität mit synthetischen Daten; Datenschutzschalter belegen | A | 1a-00 (Konto) | Bericht `docs/spikes/`, Prüfpunkte ARCH-011 |
| 1a-02 | Spike: Tags im selben Aufruf – Wiederverwendungsquote, Zusatzlatenz, Kosten | A | – | wie SPIKE-063 |
| 1a-03 | Wortlaut: Felder `id`, `zu`, `abschnitt`, `tags`, `art`; Anzeige und Suche blenden sie aus | A | – | rückwärts lesbar |
| 1a-04 | Tag-Normalform und Tag-Register (lesen, zählen, Kandidaten) | A | 1a-03 | ARCH-055 |
| 1a-05 | Antwortformat: `meta.tags`, `meta.art`; Prompt mit Tag-Vorrat; lokaler Rückfall | A | 1a-04 | ARCH-003 nachziehen |
| 1a-06 | Gedächtnis-Schreiber: atomar, Sperre, Journal, Vorzustand; `gedaechtnis.py` schreibt darüber | A | – | ARCH-054, Verhalten unverändert |
| 1a-07 | Tagesnotizen nach `brain/verlauf/<JJJJ>/` mit Kopfdaten; Leser kennen beide Orte; Sicherung angepasst | A | 1a-06 | Migration M2 |
| 1a-08 | Dateiausgabe Markdown: lokale Aktion, Befehl „Schreib das als Datei“, Namensbildung, nur neu, Journal | A | – | ARCH-051, SIC-13/-14 |
| 1a-09 | Arbeiter-Prozess mit Auftragsordner und Fake-Modell; Kern legt Aufträge ab, Frist und Rückfall | A | 1a-06, 1a-00 | ARCH-052; `aktiv: false` als Vorgabe |
| 1a-10 | OpenAI-kompatibler Adapter und Katalog: Liste, Filter „frei“, Auswahl, Rangliste aus Konfiguration | A | 1a-01, 1a-09 | ARCH-053 |
| 1a-11 | Operationen Teil 1: Themen anlegen, Fakt hinzufügen, Kurzfassung; Themendatei-Vorlage, Kopfschema | A | 1a-06, 1a-09 | Themenbaum entsteht |
| 1a-12 | `MEMORY.md` als erzeugte Themenliste; getrennte Prompt-Budgets | B | 1a-11 | löst das heutige Abschneiden des Profils |
| 1a-13 | Themenabruf im Dialog und lokale Aktion `gedaechtnis_zeigen` | B | 1a-11, 1a-04 | ARCH-056 |
| 1a-14 | Tag-Statistik (`tag_vorkommen`), Gruppenbildung, Auftrag `themenpflege` | B | 1a-04, 1a-11 | Clustern |
| 1a-15 | Operationen Teil 2: veraltet, verschieben, teilen, zusammenführen, archivieren; Vorschläge in `_eingang/`; Betriebsart `probe`/`auto` | B | 1a-11, 1a-14 | |
| 1a-16 | Tag-Pflege: Synonyme, Hierarchie, `Tags.md` | B | 1a-14 | |
| 1a-17 | Dateiausgabe PDF über Hilfsprozess; weitere Formate auf Wunsch | B | 1a-08 | E-5 |
| 1a-18 | Datenklassen an der Prompt-Stelle kennzeichnen, Schalter je Klasse (Vorgabe nach DEC-005), Protokoll je Aufruf ohne Inhalt | B | 1a-10 | SIC-17; Namensersatz und strengere Vorgaben bleiben TASK-109 |
| 1a-19 | Fehlerdeutung, Abkühlen, Tages- und Minutengrenzen, Eignungstest | B | 1a-10 | SIC-21 |
| 1a-20 | Rücknahme (Befehl und Kommandozeile), Prüflauf nach dem Schreiben, Notbremse | B | 1a-06, 1a-11 | SIC-19 |
| 1a-21 | Mensch ↔ KI: Prüfsummen, `gesperrt`, „Mensch gewinnt“, `.obsidian` unberührt; Obsidian-Prüfer | B | 1a-11 | SIC-22 |
| 1a-22 | Suche: Themen und Tags im Index; „Vergiss …“ über Themendateien | B | 1a-11 | |
| 1a-23 | Prozessaufsicht: Unit `jarvis-gedaechtnis`, Priorität, Dateirechte, getrennte Schlüssel, Startprüfung | C | 1a-09, 1a-10 | SIC-18 |
| 1a-24 | Härtung Ausgabe: Verknüpfungen, Grenzen, fehlendes Laufwerk/Warteschlange, Sperrliste Endungen | C | 1a-08, 1a-17 | SIC-15 |
| 1a-25 | Härtung Gedächtnis: Injektions-Testsatz erweitern, Auffälligkeitsfilter, Katalog als Fremdinhalt | C | 1a-11, 1a-10 | SIC-20 |
| 1a-26 | Aufbewahrung (Versionen, Papierkorb, Wortlaut) als Auftrag; Sicherung nimmt Sperre, Ausnahmen | C | 1a-20 | |
| 1a-27 | Dokumente nachziehen (Abschnitt 17), Threat Model, Rechtematrix; Sichtprüfung Obsidian durch den PO | C | alle | G8-Vorbereitung |
| 1a-28 | SVG: Wert `svg` in der IPC reservieren, Sperrliste, Anforderung SIC-23 | C | – | nur Vorbehalt |

Reihenfolge in Kürze: Entscheidungen und Spikes (00–02) → Metadaten (03–05) und Schreiber (06–07) parallel zur Dateiausgabe (08) → Arbeiter und Modellzugang (09–11) → Ausbau (12–22) → Härtung (23–28). Die Dateiausgabe (08, 17, 24) hängt an nichts anderem und kann als erster sichtbarer Nutzen vorgezogen werden.

---

## 19 Offene Fragen an den PO (nach Dringlichkeit)

| Nr | Frage | Vorschlag | Blockiert |
|---|---|---|---|
| F-1 | **ERLEDIGT 2026-12-19 (PO widerruft die Empfängerbeschränkung von DEC-003).** Ursprüngliche Frage – **Daten Dritter:** DEC-005 erlaubt freien Modellen Wortlaut und Gedächtnis, lässt aber DEC-003 („Daten Dritter ausschließlich an Anthropic“) maßgeblich. Im Wortlaut sind Dritte nicht abtrennbar. Was gilt? | DEC-005 um einen Satz ergänzen: für den Prototyp sind Angaben über Dritte im Gesprächsinhalt mit erfasst – **oder** die Klassen Wortlaut/Zusammenfassung/Profil auf `anthropic` stellen (Option C). Ein Mittelweg ist technisch nicht haltbar | Echtbetrieb der Gedächtnis-KI mit K2–K4 |
| F-2 | **OpenRouter-Konto:** Gibt es eines? Mit oder ohne Guthaben? Sind die Schalter zu Training/Veröffentlichung freier Endpunkte gesetzt? | Konto ohne Guthaben (dann kann nichts kosten); Schalter „ohne Training“; im Spike belegen, wie viele freie Modelle dann bleiben | Spike 1a-01 |
| F-3 | **Thread oder Prozess?** (E-2) – **entschieden: eigener Prozess (PO 2026-12-19, DEC-006)** | eigener Prozess | – |
| F-4 | **Vault-Lage:** `~/.jarvis/brain/` (mit `memory/` und `verlauf/`) mit Umzug der Tagesnotizen? (E-4) – **entschieden: ja (PO 2026-12-19, DEC-006)** | ja | – |
| F-5 | **Betriebsart:** Darf die Gedächtnis-KI strukturell umbauen, ohne zu fragen? (E-6) – **entschieden: ja, von Anfang an direkt (PO 2026-12-19, DEC-006)** | `auto`; `probe` bleibt als Schalter | – |
| F-6 | **ERLEDIGT 2026-12-19 (PO):** „immer erlauben“ für den Ausgabeordner per Stimme; Monatsordner ja; **keine Grenzen**. | – | – |
| F-7 (ENTSCHIEDEN 2026-12-19, PO: Vorschlag angenommen) | **Startvorrat der Bereiche** (oberste Tag-Ebene) | `technik, haushalt, familie, gesundheit, arbeit, freizeit, finanzen, projekt, jarvis` | Tag-Register |
| F-8 (ENTSCHIEDEN 2026-12-19, PO: Vorschlag angenommen) | **PDF:** Reicht das einfache Schriftbild aus Qt (E-5), oder ist besseres Layout wichtig? | Qt; neu bewerten nach den ersten Dateien | PDF-Ticket |
| F-9 (ENTSCHIEDEN 2026-12-19, PO: Vorschlag angenommen) | **Obsidian:** Wird in diesem Vault eine Sync- oder Git-Erweiterung benutzt? Soll der Vault zusätzlich in den bestehenden Vault `~/Dokumente/Obsidian` eingehängt werden? | vorerst keine Synchronisation; eigener Vault | – |
| F-10 (ENTSCHIEDEN 2026-12-19, PO: Vorschlag angenommen) | **Sicherung:** Die Sicherung wird inhaltsreicher und liegt unverschlüsselt auf einer Platte ohne Rechte. Bleibt das so? Sollen Versionen und Papierkorb ausgenommen sein? | bleibt; ausnehmen | Sicherung |
| F-11 (offen, später) | **Bevorzugte Modelle** (später, wie angekündigt) | Rangliste in `gedaechtnis_ki.yaml`; Vorschlag nach dem Spike | – |
| F-12 | **ENTSCHIEDEN 2026-12-19 (PO):** Namensliste für den Namensersatz (erst mit TASK-109): `~/.config/jarvis/namen.yaml`; **Jarvis darf sie selbst pflegen**, der PO darf sie ebenfalls ändern. | – | TASK-109 |
| F-13 (ENTSCHIEDEN 2026-12-19, PO: Vorschlag angenommen) | **Rückfall-Kosten:** Der Rückfall nutzt Haiku wie heute. In Ordnung, oder soll bei Ausfall der freien Modelle gar nicht aufgeräumt werden? | Rückfall auf Haiku (Kontext soll nie überlaufen) | – |
| F-14 | **ERLEDIGT 2026-12-19 (PO):** Der Ausgabeordner ist vom PO angelegt: `~/NetworkDrives/Data/JarvisOut`. Jarvis legt darin nur Monatsordner an, nie den Ordner selbst. | – | – |
| F-15 (ENTSCHIEDEN 2026-12-19, PO: Vorschlag angenommen) | **Kennungen:** ADR `ARCH-011` trägt dieselbe Nummer wie die Komponente „Spracherkennung“ (ebenso schon ARCH-010). Stört das, oder sollen ADRs künftig einen eigenen Nummernkreis bekommen? | hinnehmen bis zur nächsten Überarbeitung von `architecture.md` | – |

### Prüfpunkte, die vor der Umsetzung zu belegen sind (nicht durch den PO, sondern im Spike)

| Nr | Prüfpunkt |
|---|---|
| P-1 | Aktuelle Grenzwerte freier OpenRouter-Modelle (je Minute, je Tag, mit und ohne Guthaben) |
| P-2 | Welche Datenschutzschalter und Anfrageparameter es tatsächlich gibt und wie viele freie Modelle damit übrig bleiben |
| P-3 | Ob freie Modelle den Operationsplan zuverlässig im Schema liefern (Quote über N ≥ 20 synthetische Fälle je Modell) |
| P-4 | Felder der Modellliste (Kontextlänge, Preise, unterstützte Parameter) und ob ein bedingter Abruf möglich ist |
| P-5 | Markdown → PDF über Qt ohne Bildschirm: Tabellen, Umlaute, Seitenumbruch, Startzeit |
| P-6 | Trefferquote „vorhandenen Tag wiederverwenden“ bei Haiku und Zusatzlatenz |
| P-7 | Verhalten von Obsidian bei extern ersetzter, gerade geöffneter Datei |
