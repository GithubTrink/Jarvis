# ARCH-006 Persistenz und Gedächtnis

- Status: **angenommen** (Empfehlung vom PO am 2026-12-16 angenommen; wird mit Gate G2 nach dem Security-Audit R10 „entschieden“)
- Datum: 2026-12-16
- Ticket: EPIC-002 (P3)
- Grundlage: konzept §8.1–§8.3; MEM-01 … -03, -10 … -12, NFA-08, NFA-13; SWR-MEM-001 … -007, SWR-CORE-015, -017; Profil agent-system §3 (append-only, transaktional, Entwurfsstatus); `docs/data-model.md`

## Kontext
Gedächtnis und Verlauf sollen lesbar und von Hand änderbar sein (Markdown), schnell durchsuchbar (< 0,2 s), lokal auf der SSD liegen, 7 Tage Wortlaut aufbewahren, Kostensummen dauerhaft behalten und nach Absturz den Kontext wiederherstellen (≤ 10 s). Kostensummen und Zustand dürfen nicht verloren gehen, der Suchindex dagegen ist jederzeit neu aufbaubar.

## Optionen
**A – Markdown + JSONL als Quelle, eine SQLite-Datei für Index *und* Zustand.**
**B – Markdown + JSONL als Quelle, zwei SQLite-Dateien:** `zustand.sqlite` (Kosten, Gedächtnisjournal, Abschnitte, Dialogzustand – nicht neu aufbaubar, wird gesichert) und `index.sqlite` (FTS5, später sqlite-vec – jederzeit aus den Dateien neu aufbaubar, nicht gesichert).
**C – Alles in SQLite**, Markdown nur als Export.

## Entscheidungsvorschlag
**B.**
- Maßgeblich für Inhalte sind die Dateien unter `~/.local/share/jarvis/` (Struktur konzept §8.1): `memory/MEMORY.md`, `memory/users/<person>.md`, `verlauf/<datum>.md` (Tageszusammenfassung), `verlauf/wortlaut/<datum>.jsonl`, `protokoll/<datum>.jsonl`.
- `zustand.sqlite` (WAL-Modus, `synchronous=FULL` für Kostenbuchungen) hält, was nicht verloren gehen darf: Kostenbuchungen und -summen, Gedächtnisjournal (append-only, Status `draft/approved/rejected`), Abschnitte/Aufräumläufe, Dialog-Schnappschuss für den Neustart.
- `index.sqlite` hält den FTS5-Index; beim Start Abgleich über Dateigröße/Änderungszeit/Hash, bei Fehler oder Schemawechsel vollständiger Neuaufbau.
- Wortlaut wird **nach jedem Beitrag** angehängt (`fsync`), der Dialog-Schnappschuss nach jedem Beitrag transaktional geschrieben – damit Neustart ≤ 10 s „mit dem Kontext der letzten Äußerung“ (SWR-CORE-017).
- Jarvis ändert `MEMORY.md` und Profil nur durch **Anhängen** in einen datierten Abschnitt „Von Jarvis ergänzt“ unter Dateisperre; vorher wird geprüft, ob der User die Datei seit dem letzten Lesen geändert hat (Hash) – dann neu einlesen und erst danach anhängen. Jede Änderung steht zusätzlich im Gedächtnisjournal (Quelle, Zeit, Status).
- Erinnerungen an Vergangenes nur aus gespeicherten Einträgen (Profilregel): Antworten auf „gestern“ beruhen auf `verlauf/<datum>.md`, nicht auf Modellwissen.
- Aufbewahrung: täglicher Lauf (und beim Start) löscht Wortlaut- und Protokolldateien älter als 7 Tage samt Indexeinträgen; Tageszusammenfassungen, Gedächtnis, Kostensummen bleiben (SWR-MEM-004, -007).
- Datenbankzugriff nur mit parametrisierten Abfragen (S3); Schemaänderungen über nummerierte, umkehrbare Migrationen (`PRAGMA user_version`).

## Bedingungen und Folgerungen (unabhängig von der Wahl)
- Datenverzeichnis `0700`, Dateien `0600`.
- Keine Zugangsdaten in Gedächtnisdateien (MEM-06); Schwärzung bekannter Geheimnisse vor jedem Schreiben (ARCH-021).
- Sicherung (ARCH-007/ARCH-022) kopiert `memory/`, `verlauf/` und `zustand.sqlite` (über die SQLite-Backup-API, konsistent); nicht `index.sqlite`, nicht `protokoll/`.

## Prüfpunkte vor der Freigabe

| # | Prüfpunkt | Stand |
|---|---|---|
| 1 | FTS5 mit deutschem Text: Tokenizer `unicode61 remove_diacritics 2`; Wortstamm-Suche nicht nötig für Stufe 1 (Präfixsuche) | offen (Umsetzung) |
| 2 | Messung SWR-MEM-006 mit 1 Jahr synthetischer Daten | offen (Umsetzung) |
| 3 | PO bestätigt automatische Übernahme ins Langzeitgedächtnis (architecture.md P-07) | offen |

## Alternativen, nicht weiterverfolgt
- A: Neuaufbau des Index würde Kostensummen gefährden; Sicherung müsste den großen Index mitkopieren.
- C: widerspricht „lesbar und von Hand änderbar“ (MEM-02).
- mem0 als Gedächtnis: konzept §8.1 ausgeschlossen (zusätzlicher Dienst, Modellaufrufe je Speichern).

## Konsequenzen
- Stufe 4 (MEM-04): `sqlite-vec`-Tabelle in `index.sqlite` ergänzen, ohne Quelle zu ändern (ARCH-045).
- Stufe 6 (MEM-09): Pfade sind schon je `person` getrennt (`users/<person>.md`), Journal und Kosten tragen das Feld `person`.

## Entscheidung
Tech Lead: ______ · Datum: ______ · Entscheidung: A / B / C / weitere Prüfung
