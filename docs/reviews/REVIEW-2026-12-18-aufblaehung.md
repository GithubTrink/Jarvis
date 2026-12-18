# Befund: Umfang, Einfachheit und Modularität des Prototyps

- **Datum:** 2026-12-18
- **Auftrag:** kritische Durchsicht des gesamten Projekts aus Sicht eines erfahrenen Entwicklers; Frage des PO: „Ist das für einen kleinen Prototyp zu aufgebläht?“
- **Gegenstand:** Arbeitsstand `main` bei Commit `a94ca4a` (Code, Tests, Doku, Prozess)
- **Art:** nur gelesen und gezählt; es wurde nichts geändert und kein Test ausgeführt

## 1 Urteil

Ja, das Projekt ist deutlich zu groß für seinen Stand. Der Code selbst ist sauber geschrieben, aber es wurde ein Produkt abgesichert, bevor der Prototyp seine Kernfrage beantwortet hat.

Die Kernfrage lautet: Fühlt sich ein gesprochener Dialog über Raummikrofon und Lautsprecher gut an (Erkennung, Echo, Unterbrechen, Antwortzeit)? Dafür reichen etwa 1 500 bis 2 000 Zeilen. Vorhanden sind 7 200 Zeilen Code, 13 500 Zeilen Tests und rund 157 000 Wörter Doku und Tickets.

Gleichzeitig fehlt das Wichtigste für eine „Unterhaltung“: Das Modell bekommt den bisherigen Dialog nicht mit. Jede Frage steht für sich (siehe B-1).

## 2 Zahlen

| Messgröße | Wert |
|---|---|
| Projektalter | 3 Tage (16.–18.12.2026), 201 Commits |
| Commits ohne Änderung an `src/` oder `tests/` | 120 von 201 |
| Produktivcode `src/` | 7 176 Zeilen in 57 Dateien, dazu 966 Zeilen QML |
| Tests | 13 477 Zeilen, 902 Testfunktionen, Abdeckung 99,7 % |
| davon Härtung, Leitplanken, Prompt-Injection | 3 433 Zeilen |
| Doku in `docs/` (Markdown) | rund 113 000 Wörter in 216 Dateien |
| Tickets | 92 Dateien, rund 44 000 Wörter |
| Review-Berichte | 51 in drei Tagen |
| Architekturentscheidungen (ARCH-…) | 38, dazu 54 fachliche Entscheidungen, 46 SWR, 9 SYS-REQ |
| Verweise auf Tickets und Anforderungen im Quelltext | 183 |
| Laufzeit-Abhängigkeiten | 10, darunter zwei Spracherkenner (Parakeet, Vosk) |

Auf eine Zeile Code kommen fast zwei Zeilen Test und rund 22 Wörter Prosa.

## 3 Befunde

Schwere: **hoch** = kostet laufend Zeit oder verstellt das Ziel, **mittel** = unnötige Komplexität, **niedrig** = Aufräumen.

### B-1 Kernfunktion fehlt, Randfunktionen sind ausgebaut (hoch)

`core/orchestrator.py:81` baut die Eingabe nur aus dem aktuellen Text. Die Felder `dialog`, `zusammenfassung`, `memory`, `profil`, `tageskontext` und `verlauf` in `core/prompt.py` werden nirgends gefüllt. Der Prompt-Bauer hat 343 Zeilen mit Token-Budgets je Baustein, Kürzungsregeln und Maskierung von Fremdinhalten, aber Jarvis weiß bei der zweiten Frage nicht mehr, was die erste war.

Dagegen sind fertig: drei Modell-Ebenen mit Eskalationsmarke, Schrittmodus, Zusatzfenster, Debugzeile, Kostenschätzung aus einer Preistabelle.

**Empfehlung:** Dialogverlauf als einfache Nachrichtenliste an das Modell geben (wenige Zeilen). Alles andere im Prompt-Bauer zurückstellen, bis es Gedächtnis gibt.

### B-2 Absicherung gegen Angreifer, die es hier nicht gibt (hoch)

Der Prototyp läuft als ein Nutzer auf einem Laptop, ohne Werkzeuge und ohne fremde Inhalte. Trotzdem gibt es:

- `ipc/server.py` (387 Zeilen): Prüfung der Peer-UID, Sperrdatei, Prüfung des Laufzeitverzeichnisses, Filter für Steuerzeichen, Zähler für abgewiesene Nachrichten, JSON-Schema in beide Richtungen (798 Zeilen Schema). Die Gegenstelle ist der eigene Anzeige-Prozess.
- `sec/` (455 Zeilen): Schwärzung mit abgeleiteten Mustern, Ersatz aller Ausnahme-Hooks, Geheimnisquelle als Port. Es gibt genau ein Geheimnis (den API-Schlüssel), und das SDK liest ihn selbst aus der Umgebung.
- `core/prompt.py`: Maskierung von Unicode-Klammern und unsichtbaren Zeichen für Fremdinhalte. In Stufe 1 gibt es keine Fremdinhalte.
- `anzeige/app.py`: Netzsperre für QML.
- `tests/leitplanken.py` (300 Zeilen) mit Audit-Hooks und DNS-Sperre, dazu rund 3 100 Zeilen Härtungstests.

**Empfehlung:** Für den Prototyp auf das Nötige zurückführen: Schlüssel nicht loggen, Socket mit Rechten 0600. Die Bedrohungsanalyse und die Härtung gehören vor Stufe 2 (Werkzeuge, Mails, Web), nicht davor.

### B-3 Der Prozess erzeugt mehr als das Produkt (hoch)

120 von 201 Commits ändern keinen Code. 51 Review-Berichte, 9 ADRs, Bedrohungsmodell, Datenmodell, IPC-Spezifikation, Anforderungen in zwei Ebenen mit Rückverfolgung, PDF-Historie der Projektbeschreibung, Screenshots als Nachweise im Repository. Das ist Stufe M eines Prozesses für Software, die ausgeliefert wird.

Folge im Code: 183 Verweise wie `TASK-088`, `ARCH-013`, `A-9`, `N-3` in Kommentaren und Docstrings. Man muss Tickets nachschlagen, um den Code zu verstehen. Die Docstrings beschreiben Entstehungsgeschichte statt Verhalten.

**Empfehlung:** Für die Prototyp-Phase auf Stufe S wechseln oder den Prozess aussetzen: ein README, eine Seite Architektur, eine Liste offener Punkte. Reviews nur noch bei Bedarf. Verweise auf Tickets gehören in die Commit-Nachricht, nicht in den Quelltext. Diese Entscheidung liegt beim PO.

### B-4 Konfiguration und Schnittstellen für Dinge, die es nicht gibt (mittel)

- `config/` hat 490 Zeilen Lade- und Prüfcode für 92 Zeilen YAML. Die Abschnitte `sicherung`, `hintergrund`, `ausweich`, `korrektur`, `budget` und `allgemein` liest außerhalb von `config/` niemand.
- `core/uhr.py` (255 Zeilen): `bei_tageswechsel` und `bei_stichtag` werden nicht verwendet. Gebraucht wird ein Zeitgeber für 3 Sekunden.
- `voice/stt.py`: `VorabErkennung` (76 Zeilen) wird im Produktivcode nicht verwendet.
- Leere Pakete: `jarvis/mem`, `jarvis/ops`, `jarvis_anzeige`.
- Zwei Fake-Modelle im Produktivcode (`model/fake.py`, `model/probe.py`); `FakeModell`, `FakeSprecher`, `FakeSynthese` und `FakeSenke` sind Testhilfen und liegen in `src/`.
- Beide JSON-Schemas liegen doppelt vor (`docs/schemas/` und `src/`), ein Test prüft die Gleichheit.
- Vosk ist eine zweite Spracherkennung nur für „Jarvis weiter“ im Mute; fehlt sie, übernimmt Parakeet ohnehin.

**Empfehlung:** Unbenutztes löschen (es steht im Git). Konfiguration als eine Datei mit einfachen Dataclasses und Standardwerten. Schemas nur an einer Stelle. Testhilfen nach `tests/`. Vosk entfernen, bis eine Messung zeigt, dass es nötig ist.

### B-5 Modularität: Schichten sind benannt, aber nicht getrennt (mittel)

- `core` hängt von `voice` ab: `core/dialog.py` importiert `voice.audio_in`, `voice.stt`, `voice.tts`; `core/befehle.py` importiert `voice.tts` und `voice.steuerwort`. Der Kern sollte eigene Typen haben (Text herein, Sätze heraus), und `voice` sollte sich daran anpassen.
- `core/orchestrator.py` importiert `core/dialog.py` nur für den Typ `Anfrage`; `dialog` kennt wiederum den Port `Bearbeiter`. Die beiden sind verschränkt.
- Die Anzeige importiert aus dem Server-Modul (`anzeige/ipc_client.py:19` → `ipc.server`). Der gemeinsame Teil (Socket-Pfad) gehört in ein neutrales Modul.
- Der Dialog nimmt nur Audio an. Deshalb gibt die Tastatureingabe ein „Audio“ aus einem Sample als Marke herein (`app.py:77`, `TastaturErkenner`). Das zeigt, dass die Schnittstelle an der falschen Stelle sitzt: Der Dialog sollte Text annehmen, die Erkennung davor liegen.
- `app.py` (717 Zeilen) enthält eine Klasse `Laufzeit` mit 421 Zeilen und 31 Methoden: Optionen, Schlüssel, Laden der Modelle, Rückfälle, Tastatur, Überwachung des Mikrofons, Kosten, IPC, Beenden. Sie greift auf private Felder zu (`eingang._zeit_s`, `sprecher._innen`). `Bausteine` hat 15 Felder nur für Tests.
- `core/dialog.py`: eine Klasse mit 363 Zeilen und 37 Methoden, Zustand verteilt auf Zähler (`_nr`, `_generation`, `_zeitgeber_nr`, `_offen`) und Schalter. Schwer nachzuvollziehen und anfällig für Wettläufe.
- Drei Wege für Protokolle nebeneinander: `logging`, die Klasse `Logdatei` und durchgereichte `protokoll`-Rückrufe.

**Empfehlung:** Abhängigkeit umdrehen (Kern kennt weder Audio noch Qt). `app.py` teilen in Aufbau der Teile und Betrieb. Ein Weg für Protokolle (`logging` mit einem Filter). Den Dialog als Zustandstabelle mit einer laufenden Aufgabe schreiben.

### B-6 Zwei Prozesse mit eigenem Protokoll für eine Anzeige (mittel)

Kern und Anzeige sind getrennte Prozesse mit 16 Nachrichtentypen, Versionierung, Zustandsabbild bei Wiederverbindung und Schemaprüfung. Das kostet rund 620 Zeilen (`ipc/`, `ipc_client.py`) und 1 280 Zeilen Tests. Für den Prototyp genügt ein Prozess: Qt im Hauptthread, der Kern in einem Thread, Signale dazwischen.

**Empfehlung:** Die Trennung ist für später vertretbar. Wenn sie bleibt, dann ohne Schemaprüfung und ohne Härtung. Wenn zügig vorangehen wichtiger ist, zusammenlegen.

### B-7 Tests sichern Einzelheiten statt Verhalten (mittel)

902 Tests und 99,7 % Abdeckung bei einem Prototyp bedeuten: Jede Umgestaltung bricht Dutzende Tests. Die Schwelle von 95 % erzwingt Tests für Code, der bald wegfällt. `ci/local` braucht bereits eine eigene Testauswahl (`ci/tools/testauswahl.py` mit eigenen Tests), weil der ganze Lauf zu lange dauert. `ci/requirements-ci.txt` hat 1 578 Zeilen mit Hashes.

**Empfehlung:** Für den Prototyp wenige Tests an den Nahtstellen: Dialogablauf mit Fake-Modell, Satzzerlegung, Befehlserkennung, ein Durchlauf von Ende zu Ende. Schwelle für die Abdeckung aussetzen. Bestehende Tests zu Code, der gelöscht wird, gehen mit ihm; das ist kein Abschwächen, braucht aber die Zustimmung des PO, weil die Projektregel das Löschen von Tests verbietet.

### B-8 Aufräumen (niedrig)

- `reports/evidence/` (Screenshots) und `docs/historie/*.pdf` liegen im Git.
- `logs/` hat 15 MB.
- `process/` ist Version 2.30.0, das Werkzeug 2.62.0.
- 49 offene Tickets ohne Ebene, 22 im Backlog für Funktionen, deren Grundlage noch nicht steht.
- `PROJECT_CONTEXT.md` nennt Tech-Stack und ADRs noch als „offen“ und „geplant“.

## 4 Was gut ist und bleiben sollte

- Die Spikes: Spracherkennung, Echo und Kosten wurden gemessen, bevor gebaut wurde. Das ist der wertvollste Teil des Projekts.
- Modell-Port mit austauschbarem Adapter und Abbruchsignal.
- Strom-Parser für die Antwort und satzweise Sprachausgabe.
- Audioeingang mit Quelle als Schnittstelle (Datei oder Mikrofon), dadurch Tests ohne Mikrofon.
- Harte Kostengrenze je Lauf.
- Rückfall auf Text, wenn ein Teil fehlt.

## 5 Vorschlag: Reihenfolge

1. **Entscheiden (PO):** Prozessstufe für die Prototyp-Phase senken oder aussetzen; Schwelle für die Abdeckung aussetzen. Ohne diese Entscheidung wächst alles Weitere wieder nach.
2. **Dialogverlauf ans Modell geben** (B-1). Erst danach ist es eine Unterhaltung.
3. **Löschen:** unbenutzte Konfiguration, Tageswechsel in der Uhr, `VorabErkennung`, leere Pakete, Vosk, doppelte Schemas, Testhilfen aus `src/` (B-4).
4. **Härtung zurückbauen** auf das Nötige (B-2); die Dokumente dazu für Stufe 2 aufheben.
5. **Kern von Audio trennen:** Dialog nimmt Text, `app.py` teilen, ein Protokollweg (B-5).
6. **Erst dann** weitere Funktionen aus dem Backlog.

Zielgröße nach Schritt 3 bis 5: rund 3 000 Zeilen Code und 2 000 bis 3 000 Zeilen Tests, bei gleichem sichtbaren Verhalten.

## 6 Grenzen dieser Durchsicht

- Gelesen wurden vollständig oder in großen Teilen: `app.py`, `core/orchestrator.py`, `core/anfrage.py`, Anfänge von `core/dialog.py`, `core/prompt.py`, `ipc/server.py`, dazu `model/port.py` und `config/schema.py` in Auszügen. Die übrigen Module wurden über Gliederung, Importe und Verwendungssuche beurteilt.
- QML und die Spike-Skripte wurden nicht inhaltlich geprüft.
- „Nicht verwendet“ heißt: kein Treffer im Produktivcode unter `src/` per Textsuche. Vor dem Löschen je Stelle kurz gegenprüfen.
- Die Zielgrößen in Abschnitt 5 sind Schätzungen.
