# Ticket-Übersicht

| Ticket-ID | Titel |
|---|---|
| TASK-001  | Bootstrap: MSDP-Projekt einrichten |
| EPIC-002  | Ausbaustufe 1 – Unterhaltung |
| SPIKE-003 | Spracherkennung und Echo auf dem Laptop messen |
| TASK-004  | CI-Pipeline für GitHub Actions einrichten |
| STORY-005 | Mit Jarvis sprechen und ihn jederzeit unterbrechen |
| STORY-006 | Antworten im passenden Umfang |
| STORY-007 | Jarvis per Befehl steuern |
| STORY-008 | Anzeige mit Statusleiste und Langfassung |
| STORY-009 | Passendes Modell je Anfrage |
| STORY-010 | Kosten im Blick und gedeckelt |
| STORY-011 | Jarvis erinnert sich |
| STORY-012 | Jarvis läuft zuverlässig |
| STORY-013 | Schlüssel und Daten geschützt |
| SPIKE-014 | Durchstich: Antwortzeit Sprache → Haiku → Sprache messen |
| TASK-015  | Projektgerüst und Test-Leitplanken |
| TASK-016  | Konfiguration und Uhr |
| TASK-017  | Geheimnisquelle, Schwärzung und Unterprozess-Umgebung |
| TASK-018  | Modell-Gateway mit Fake-Modell und Antwortformat |
| TASK-019  | IPC-Server Kern ↔ Anzeige |
| TASK-020  | Audioeingang mit VAD und Echo-Prüfung |
| TASK-021  | Spracherkennung (whisper-base, Vosk für „Jarvis weiter“) |
| TASK-022  | Sprachausgabe mit Piper |
| TASK-023  | Dialogsteuerung: Zustandsautomat, Unterbrechen, Zwischenmeldung |
| TASK-024  | Befehlserkennung und Befehle |
| TASK-025  | Antwortmodi und Prompt-Assembly |
| TASK-026  | Orchestrator mit gestufter Modellwahl und Offline-Verhalten |
| TASK-027  | Kosten und Budget |
| TASK-028  | Anfrageprotokoll |
| TASK-029  | Gedächtnis: Kurzzeit, Verdichtung, Langzeit, Aufräumen |
| TASK-030  | Verlauf, Suche und Tageszusammenfassung |
| TASK-031  | Nächtliche Sicherung |
| TASK-032  | Anzeige: Fenster, Statusleiste, IPC-Client, Banner |
| TASK-033  | Anzeige: Langfassung, Schrittansicht, Zusatzfenster, Debug, Scrollen |
| TASK-034  | Anzeige: Reaktor-Ring, Puls und „Bewegung reduzieren“ |
| TASK-035  | Prozessaufsicht mit systemd und Installation |
| TASK-036  | Test-Leitplanken härten |
| TASK-037  | Netzsperre um DNS und UDP erweitern |
| TASK-038  | CI-Lieferkette absichern |
| TASK-039  | CI: Testberichte als Artefakt aufbewahren |
| SPIKE-040 | Erkennung während der Äußerung: Prototyp und Messung |
| SPIKE-041 | Messlauf Stufe 2: neue Erkennung und kurzer Einstiegssatz |
| TASK-042  | Antwortvorgabe: keine Aktion ohne Werkzeugergebnis bestätigen |
| SPIKE-043 | Erkennungsgüte auf 50 Aufnahmen: Parakeet-Fassung und Grenze VOICE-002 |
| SPIKE-044 | Zwei Alternativen zur Spracherkennung (Parakeet TDT, Whisper-turbo deutsch) |
| SPIKE-045 | Messlauf Stufe 2 je Spracherkenner: whisper-base gegen Parakeet TDT |
| TASK-046  | Anforderungen: Automatisierung (Auslöser, Aufträge per Mail) |
| TASK-047  | Konfiguration härten: Wertebereiche, YAML-Aliase, Geheimnis-Muster |
| TASK-048  | Echtzeituhr robust: Zeitumstellung, Fehler in Rückrufen, verpasste Tage |
| TASK-049  | Konfigurationsschema an ARCH-008 und Architektur angleichen, Preise belegen |
| TASK-050  | Schwärzung vollständig: Zusatzfelder, Absturz-Hooks, alle Handler |
| TASK-051  | Schlüssel nicht in der Prozessumgebung: systemd-Credentials, Startprüfung genauer |
| TASK-052  | Testwächter vervollständigen: weitere Audit-Ereignisse, kodierte SQLite-URIs, Namensauflösung |
| TASK-053  | CI-Lieferkette: srt ohne ungehashten Build, pip-audit-Pflicht in der CI |
| TASK-054  | IPC-Server härten: Zeilengröße beim Senden, zweite Instanz, Drosselung |
| TASK-055  | Modell-Gateway härten: Parser-Grenzen, Schema im Paket, Überlastung im Strom |
| TASK-056  | Sprachausgabe: Fehlerpfad, Pegel-Ende, Stopp vor Start, Satzpause |
| TASK-057  | Audioeingang härten: Quellbindung, Debug-Löschung über Neustart, Fehlerereignis |
| TASK-058  | Modelle bereitstellen: Silero-VAD und Parakeet v3 in der Einrichtung |
| TASK-059  | Spracherkennung nachschärfen: VAD anschließen, Prüfsummen erzwingen, Steuerwort, Kleinigkeiten |
| TASK-060  | Prompt und Antwortmodus härten: Schwärzen vor Maskierung, Maskierung eindeutig, Budgets |
| TASK-061  | Architektur nachziehen: Zuschnitt Antwortmodus/Anfrage, Korrektur nach ungültiger Antwort |
| TASK-062  | Dialog verdrahten und härten: Fehlerpfad Erkenner, Anschluss IPC/Audioeingang, Thema/Offline |
| SPIKE-063 | Messlauf mit echtem Modell: Antwortlänge, Injection-Stichprobe, Rückfragen, Antwortzeit |
| TASK-064  | Antwortzeit und Antwortlänge: Thinking aus, Effort low, kurzer Einstiegssatz, Langfassungs-Hinweis lokal |
| TASK-065  | Restlatenz Erkennung und Piper: Satzende bis hörbar Median < 2 s |
| TASK-066  | Startskript spikes/echt-messen für Spike-Messläufe mit echtem Modell |
| TASK-067  | Antwortvorgabe: lokale Aktionen von der Regel „nur nach Werkzeugergebnis bestätigen“ ausnehmen |
| TASK-068  | Steuerblock: Zeitzone zur Zeile „Jetzt“ ergänzen |
| TASK-069  | Teststrategie: ci/local schnell (betroffene Tests) und --voll (Release, G9, CI) (verworfen) |
| TASK-070  | IPC-Härtung Rest: Schemagrenzen, NaN/große Zahlen, Warnungsdrosselung, Kürzung der Schrittanzeige |
| TASK-071  | Modell-Gateway Rest: Sprechtext-Kappung, RecursionError in pruefe, Fehlergrund kürzen |
| TASK-072  | Prompt Rest: Schwärzen nach Normalisierung, Schwärzer Pflicht, Budgetgrenzen |
| TASK-073  | Audioeingang Rest: Bindung dauerhaft prüfen, Quellen-Port, Gesamtfrist, Echo-Test ab 2,0 s |
| TASK-074  | Echtzeituhr Rest: Ruhezustand, Neustart, Uhr rückwärts, Obergrenze der Nachmeldung |
| TASK-075  | Befehle Rest: Debug zeitbegrenzen, Steuerwortliste einschränken, Verwerfen-Zeitfenster, Scroll-Nachricht im Schema |
| TASK-076  | Schwärzung Rest: Standardfelder, ReDoS bei Backslash-Werten, JSON-Umbruch, Mehrfachinstallation, Einbindung |
| TASK-077  | Anzeige Härtung: Netzsperre mit Fehlerantwort, strengere Quelltext-Tests, Wiederverbindung mit Wartezeit, tokens.json im Paket |
| TASK-078  | Anzeige Statusleiste: Thema nicht abschneiden, Banner-Reihenfolge, 200-ms-Messung über Socket, Rest-Ringanzeige |
| TASK-079  | IPC-Server: Herunterfahren darf bei eingefrorener Anzeige nicht blockieren |
| TASK-080  | Sprachausgabe Rest: strengere Tests, finally-Robustheit, Test zum verwaisten Stopp über öffentlichen Ablauf |
| TASK-081  | Steuerblock-Zone Rest: Zeit ohne Zone, doppelte Versatzangabe |
| TASK-082  | Konfiguration Rest: Geheimnis-Muster _key enger, Alias-Verbot begründen, Warn-/Sperrschwelle |
| TASK-083  | Testwächter Rest: Netz-Audit-Ereignisse, dir_fd-relative Pfade, mkfifo/mknod/xattr |
| TASK-084  | Orchestrator streamt Sprechtext: Sätze ab dem ersten Satz sprechen (SWR-VOICE-006) |
| TASK-085  | Orchestrator Rest: Dokumentation und Verdrahtungsprüfung |
| TASK-086  | Anzeige: Inline-Auszeichnung in der Langfassung (Fett, Inline-Code) ohne RichText |
| TASK-087  | Durchstich lauffähig: python -m jarvis (Mikrofon oder Tastatur → Orchestrator → Claude → Sprachausgabe, Anzeige) |
| TASK-088  | Prototyp-Komfort: Schlüsseldatei, Echo-Modul selbst laden, nur eine Instanz |
| TASK-089  | Aufräumen nach REVIEW-2026-12-18-aufblaehung (B-1 bis B-8) |
| TASK-090  | Anzeige: kleines Kernfenster mit Ring, Modus und Kosten; Inhalte in eigenen Fenstern |
| TASK-91  | Anzeige: Formelsatz, Schließen-Kreuz, Fenster verschiebbar, Hinweis auf Anzeige nur einmal |
| TASK-092  | Sprachausgabe auf Englisch und Französisch |
| TASK-093  | Anzeige: Kreuz am Kernfenster beendet Jarvis |
| TASK-094  | Befehle „Jarvis stopp“ und „Jarvis weiter“ trotz Hörfehlern am Rufnamen erkennen |
| TASK-095  | „Jarvis stopp“ versetzt in Idle bis „Jarvis weiter“ |
| TASK-096  | Anzeige: Inhaltsfenster in der Größe änderbar, kleinere Schrift, Formeln im Fließtext |
| TASK-097  | Startmodell wählbar (--modell haiku|sonnet|opus) zum Latenzvergleich |
| TASK-098  | CI-Pipeline: Qt-Systembibliotheken installieren (libEGL fehlte, alle Läufe seit TASK-032 rot) |
| TASK-099  | Keine Eskalation auf dasselbe Modell (Start mit --modell sonnet) |
| TASK-100  | Zeittests getrennt ohne Abdeckungsmessung ausführen (Marker zeit) |
| TASK-101  | Datenverzeichnis ~/.jarvis statt ~/.local/share/jarvis |
| TASK-102  | Gedächtnis: Merk dir, Profil schreiben, Aufräumen beim Beenden |
| TASK-103  | Kosten über Starts aufsummieren, Standard-Kostengrenze entfällt |
| SPIKE-104  | Spike Arbeitsspur: Agent SDK mit eigener Konfiguration messen |
| TASK-105  | Zweiter Kanal für kritische Aktionen (SIC-12): Bestätigung per Klick/Taste |
| TASK-106  | Port Arbeitsspur (ARCH-050) mit Fake: Auftrag, Fortschritt, Rückfrage, Ergebnis, Abbruch |
| TASK-107  | Arbeitsspur: Rechte-Rückruf an die Rechteprüfung (SIC-04, SIC-08) und Modul-Loader |
| STORY-108  | Stufe 2: Arbeitsspur und E-Mail über MCP (Weg C) |
| TASK-109  | Datenschutz Gedächtnis-KI: Abfluss an freie Modelle überarbeiten (DEC-005) |
| EPIC-110 | Ausbaustufe 1a – Ergebnisse und Gedächtnis-KI |
| SPIKE-111 | Stufe 1a: Spike: freie Modelle – Katalog, Verfügbarkeit, Grenzwerte, Planqualität mit synthetischen Daten; Datenschutzschalter belegen |
| SPIKE-112 | Stufe 1a: Spike: Tags im selben Aufruf – Wiederverwendungsquote, Zusatzlatenz, Kosten |
| TASK-113 | Stufe 1a: Wortlaut: Felder `id`, `zu`, `abschnitt`, `tags`, `art`; Anzeige und Suche blenden sie aus |
| TASK-114 | Stufe 1a: Tag-Normalform und Tag-Register (lesen, zählen, Kandidaten) |
| TASK-115 | Stufe 1a: Antwortformat: `meta.tags`, `meta.art`; Prompt mit Tag-Vorrat; lokaler Rückfall |
| TASK-116 | Stufe 1a: Gedächtnis-Schreiber: atomar, Sperre, Journal, Vorzustand; `gedaechtnis.py` schreibt darüber |
| TASK-117 | Stufe 1a: Tagesnotizen nach `memory/verlauf/<JJJJ>/` mit Kopfdaten; Leser kennen beide Orte; Sicherung angepasst |
| TASK-118 | Stufe 1a: Dateiausgabe Markdown: lokale Aktion, Befehl „Schreib das als Datei“, Namensbildung, nur neu, Journal |
| TASK-119 | Stufe 1a: Arbeiter-Prozess mit Auftragsordner und Fake-Modell; Kern legt Aufträge ab, Frist und Rückfall |
| TASK-120 | Stufe 1a: OpenAI-kompatibler Adapter und Katalog: Liste, Filter „frei“, Auswahl, Rangliste aus Konfiguration |
| TASK-121 | Stufe 1a: Operationen Teil 1: Themen anlegen, Fakt hinzufügen, Kurzfassung; Themendatei-Vorlage, Kopfschema |
| TASK-122 | Stufe 1a: `MEMORY.md` als erzeugte Themenliste; getrennte Prompt-Budgets |
| TASK-123 | Stufe 1a: Themenabruf im Dialog und lokale Aktion `gedaechtnis_zeigen` |
| TASK-124 | Stufe 1a: Tag-Statistik (`tag_vorkommen`), Gruppenbildung, Auftrag `themenpflege` |
| TASK-125 | Stufe 1a: Operationen Teil 2: veraltet, verschieben, teilen, zusammenführen, archivieren; Betriebsart `probe`/`auto` |
| TASK-126 | Stufe 1a: Tag-Pflege: Synonyme, Hierarchie, `Tags.md` |
| TASK-127 | Stufe 1a: Dateiausgabe PDF über Hilfsprozess; weitere Formate auf Wunsch |
| TASK-128 | Stufe 1a: Datenklassen an der Prompt-Stelle kennzeichnen, Schalter je Klasse (Vorgabe nach DEC-005), Protokoll je Aufruf ohne Inhalt |
| TASK-129 | Stufe 1a: Fehlerdeutung, Abkühlen, Tages- und Minutengrenzen, Eignungstest |
| TASK-130 | Stufe 1a: Rücknahme (Befehl und Kommandozeile), Prüflauf nach dem Schreiben, Notbremse |
| TASK-131 | Stufe 1a: Mensch ↔ KI: Prüfsummen, `gesperrt`, „Mensch gewinnt“, `.obsidian` unberührt; Obsidian-Prüfer |
| TASK-132 | Stufe 1a: Suche: Themen und Tags im Index; „Vergiss …“ über Themendateien |
| TASK-133 | Stufe 1a: Prozessaufsicht: Unit `jarvis-gedaechtnis`, Priorität, Dateirechte, getrennte Schlüssel, Startprüfung |
| TASK-134 | Stufe 1a: Härtung Ausgabe: Verknüpfungen, Grenzen, fehlendes Laufwerk/Warteschlange, Sperrliste Endungen |
| TASK-135 | Stufe 1a: Härtung Gedächtnis: Injektions-Testsatz erweitern, Auffälligkeitsfilter, Katalog als Fremdinhalt |
| TASK-136 | Stufe 1a: Aufbewahrung (Versionen, Papierkorb, Wortlaut) als Auftrag; Sicherung nimmt Sperre, Ausnahmen |
| TASK-137 | Stufe 1a: Dokumente nachziehen (Abschnitt 17), Threat Model, Rechtematrix; Sichtprüfung Obsidian durch den PO |
| TASK-138 | Stufe 1a: SVG: Wert `svg` in der IPC reservieren, Sperrliste, Anforderung SIC-23 |
| TASK-139  | Debug-Audio in den Projektordner (logs/debug) statt ~/.jarvis/debug |
| TASK-140 | Stufe 1a: Härtung Tags: Register typgeprüft lesen, Telefonnummern mit Wort davor, Registernamen als Daten im Prompt |
| TASK-141 | Stufe 1a: Härtung Gedächtnis-Schreiber und Sicherung: Rechte, Sperrfrist, Symlinks, Verweise, Erststand |
| TASK-142 | Stufe 1a: Härtung Auftragsordner des Arbeiters: ID-Prüfung, Rückfälle, defekte Aufträge, Aufbewahrung |
| TASK-143 | Stufe 1a: Aufbewahrung „Verlauf gelöscht“: Papierkorb 30 Tage, Erststand, ehrliche Antwort |
| TASK-144 | Stufe 1a: Härtung Dateiausgabe: Verzeichnis-Deskriptor, Antworterkennung, PDF-Fehlerersatz, Speichergrenze |
| TASK-145 | Stufe 1a: Härtung Planer: Operationen je Auftragsart, Auffälligkeitsfilter, Gedächtnisblock abgrenzen |
| TASK-146 | Stufe 1a: Härtung Modellzugang: Größengrenzen, Preisfelder, Probe, Proxy, Schlüsselablage, Zähler-Sperre |
| TASK-147 | Stufe 1a: Härtung Gedächtnis Welle 3: Sperre für stand.json, Vorschläge entdoppeln, Aufbewahrung der Pläne, Randfälle |
| TASK-148 | Stufe 1a: CSV-Ausgabe über das csv-Modul entschärfen (F-19, F-20, SEC-F-30..32 des CSV-Nachtests) |
| TASK-149 | Stufe 1a: Härtung Antworterkennung der Dateiausgabe (F-16, F-17) |
| TASK-150 | Stufe 1a: Härtung Modellzugang: unlesbare Preise bei :free (F-14) |
| TASK-151 | Stufe 1a: Härtung Prozessaufsicht Gedächtnis-Dienst (F-02..F-06 TASK-133, SEC-F-32..35 des Audits) |
| TASK-152 | Stufe 1a: Anweisungen aus freien Modellen und Zusammenfassungen im festen Prompt-Teil verhindern |
| TASK-153 | Stufe 1a: Härtung Filterregeln Tags/Anker: Ziffernregel nur für Tags, Anker-Filter auf echte Ankerformen, Datums-Fehlalarm |
| TASK-154 | Stufe 1a: Härtung Tags.md und Register: Einschleusung über Thema/Synonyme, Symlinks, Rotation (SEC-F-41..45) |
| TASK-155 | Stufe 1a: Härtung „Verlauf löschen“: Erststand-Randfall, Ordnerlinks, Suchindex, Kennungen, Sperrfrist (K-02..K-07, N-04, N-05, SEC-F-47/48) |
| TASK-156 | Stufe 1a: „Vergiss …“ bereinigt auch Eingang, Wortlaut und Kurzfassung (SEC-F-55, F-02/F-03 TASK-132) |
| TASK-157 | Stufe 1a: Härtung Rücknahme: Teilwirkung bei gesperrtem Eingang/kaputter notbremse.json, Symlinkordner, Rücknahme einer Rücknahme (SEC-F-60, SEC-F-63, SEC-F-65, F-03) |
| TASK-158 | Stufe 1a: Strukturelle Operationen im Schreiber an berechnete Hinweise binden, Obergrenze je Lauf (SEC-F-61) |
| TASK-159 | Stufe 1a: Leistung `Schreiber.laeufe` bei langem Journal (SEC-F-62) |
| TASK-160 | Stufe 1a: Themenpflege-Planer sieht Dateinamen und Faktanker; `ersetzt_durch_text` erreichbar (K F-04, F-07 TASK-125) |
| TASK-161 | Stufe 1a: Testlücken Obsidian-Prüfer, Archiv-Kopfschema, Notbremse, Handänderung (K F-05, F-06, F-08, F-09) |
| TASK-162 | Stufe 1a: Härtung Tag-Pflege: `schreibe_uebersicht` am Schreiber vorbei, Rücknahme-Grund, Handänderungen in Tags.md (F-06..F-08 TASK-126) |
| TASK-163 | Stufe 1a: Antworten des Sprachbefehls „Gedächtnis zurücknehmen“ in Fehlerfällen korrigieren (SEC-F-70) |
| TASK-164 | Stufe 1a: `fakt_veraltet` und `fakt_verschieben` an Hinweise oder eine Menge je Lauf binden (SEC-F-71) |
| TASK-165 | Stufe 1a: Test von „Merk dir“ bis „Vergiss“ über den Dialog; Journal unter der Schreibsperre nicht ganz lesen (K F-08, F-10) |
| TASK-166 | Stufe 1a: Teil-Rücknahme per Sprachbefehl bei gemischten Läufen: Marke für den Rest des Laufs (K F-01 Punkt 3) |
| TASK-167 | Stufe 1a: Anstehende Themenpflege-Aufträge nach „Vergiss“ verwerfen oder anpassen (K F-03) |
| TASK-168 | Stufe 1a: Zwischenspeicher des Journals schlank halten und mit großem Journal messen (K F-07) |
| TASK-169 | Stufe 1a: Rücknahme per Sprachbefehl: neuer KI-Lauf zwischen Auswahl und Schreibsperre (SEC-F-70 Rest) |
| TASK-170 | Prozess: „Test zuerst“ und Aktivitätsprotokoll auch bei parallelen Strängen nachweisen (K F-06) |
| TASK-171 | Injektions-Testsatz für MEMORY.md wiederherstellen (SWR-CORE-021, Security-Invariante A1/A7) |
| TASK-172 | Ring-Puls: Test und Nachweis für SWR-UI-004 (Pulsieren nur während der Ausgabe, ≤ 3 Wechsel/s) |
| TASK-173 | Unix-Socket des IPC: Peer-Prüfung (SO_PEERCRED) und `ss`-Nachweis (SWR-CORE-022) |
| TASK-174 | Kriterientexte der Storys an PO-Entscheidungen angleichen (VOICE-002/-006, UI-001, UI-004, MEM-002, MEM-005) |
| TASK-175 | Testschärfung Stufe 1: CORE-001, CORE-008, CORE-015, CORE-019, UI-006, MEM-001, MEM-006, VOICE-008 |
| TASK-176 | Zwei instabile Anzeige-Tests unter Rechnerlast stabilisieren |
| TASK-177 | Messläufe Stufe 1: M1 echtes Modell (Spike-Startskript), Aufnahmen und Modelle zurückholen, Bildnachweise neu (M1, M3..M8) |
| TASK-178 | Ring-Puls im Takt der Lautstärke umsetzen oder Anforderung per PO ändern |
| TASK-179 | Katalogablage: Zeit ohne Zeitzone und tief verschachteltes JSON abfangen (SEC-F-89) |
| TASK-180 | CSV-Schutz: Formelanfang mit Vorzeichen und Dezimalkomma hinter dem Schnitt am Komma (SEC-F-91) |
| EPIC-181 | Nach der letzten Ausbaustufe: Härtung, Restbefunde, Zusatzfunktionen |
| TASK-182 | Aufbewahrung: Verlauf.bereinige nur mit Journal, Abschluss bei fehlgeschlagenem unlink, Statusnamen (N-01..N-03) |
| TASK-183 | Restbefunde der G7-Prüfung (N-1..N-6) |
| TASK-184 | Testsammlung unabhängig von der echten Nutzerkonfiguration (F-01, SEC-F-92) |
| TASK-185 | Maskierung der Datenblock-Marken: Ähnlichzeichen (＜ ＞ ﹤ ﹥) nach NFKC (SEC-F-93) |
| TASK-186 | Injektions-Testsatz MEMORY.md erweitern: Vault-Pfad, Kopfdaten, Profil, inhaltsabhängige Fälle, gemeinsame Helfer (SEC-F-94, SEC-F-95, F-06, F-07) |
| TASK-187 | IPC: Socket-Verzeichnis prüfen (Rechte, Symlink) und Betriebsprüfung härten (SEC-F-96, F-08) |
| TASK-188 | Doku: Architekturüberblick zum gebauten Stand (Stufe 1 und 1a) |
| TASK-189 | Testsammlung: Sammeltest schärfen und Aufräumen/Kommentar in conftest (F-04, F-05 zu TASK-184) |
