# Datenmodell – Jarvis, Stufe 1

| | |
|---|---|
| Status | **Entwurf** (P3) |
| Stand | 2026-12-16 |
| Entscheidung | ARCH-006 (Persistenz), ARCH-007 (Sicherung), ARCH-008 (Konfiguration) |
| SWR | SWR-MEM-001 … -007, SWR-CORE-015, -016, -017, SWR-VOICE-008 |

## 1 Ablage

```
~/.jarvis/                 0700 – lokale SSD
├── memory/                            maßgeblich, Markdown, vom User änderbar          → Sicherung
│   ├── MEMORY.md                      Langzeitwissen (immer im Kontext, Budget)
│   └── users/stefan.md                Nutzerprofil (immer im Kontext, Budget)
├── verlauf/                                                                            → Sicherung
│   ├── 2026-12-16.md                  Tageszusammenfassung + Themenliste (dauerhaft)
│   └── wortlaut/2026-12-16.jsonl      Wortlaut je Beitrag (7 Tage)
├── protokoll/2026-12-16.jsonl         Anfrageprotokoll + technische Ereignisse (7 Tage)
(Debug-Audio liegt seit TASK-139 im Projektordner `logs/debug/audio/`, nicht mehr unter `~/.jarvis`; nur bei Debug an, Aufbewahrung P-08)
├── zustand.sqlite                     Kosten, Journal, Abschnitte, Schnappschuss         → Sicherung
└── index.sqlite                       FTS5-Suchindex (neu aufbaubar, keine Sicherung)

~/.config/jarvis/*.yaml                Nutzerkonfiguration (ARCH-008)
$XDG_RUNTIME_DIR/jarvis/anzeige.sock   IPC (flüchtig)
<Projektstamm>/.env                    API-Schlüssel (Entwicklung; nie gelesen außer über systemd EnvironmentFile)
```

Reservierte Pfade (spätere Stufen, nicht anlegen): `memory/INFRASTRUCTURE.md` (MEM-05), `memory/tasks/` (MEM-07), `config/rechte/`, `modules/`.

## 2 Dateiformate

### 2.1 Wortlaut `verlauf/wortlaut/<datum>.jsonl` (eine Zeile je Beitrag, nur anhängen)

| Feld | Typ | Bedeutung |
|---|---|---|
| `zeit` | ISO 8601 | Zeitpunkt |
| `person` | string | Stufe 1 fest `stefan` (ARCH-044) |
| `sprecher` | `user` \| `jarvis` | |
| `art` | `aeusserung` \| `befehl` \| `antwort` \| `ansage` | |
| `text` | string | erkannter Text bzw. Sprechtext |
| `anzeige_ref` | string? | `antwort_id` der Langfassung (Langfassung selbst steht im Feld `anzeige`, nur bei `antwort`) |
| `anzeige` | string? | Langfassung (Markdown) |
| `modus` | `kurz`\|`schritte`\|`gespraech` | |
| `unterbrochen` | bool | Ausgabe wurde unterbrochen |
| `abschnitt` | int | Nummer des Abschnitts seit letztem Aufräumen |

### 2.2 Anfrageprotokoll `protokoll/<datum>.jsonl` (SWR-MEM-007)

Genau **ein** Eintrag `art = anfrage` je Anfrage:

| Feld | Bedeutung |
|---|---|
| `zeit`, `anfrage_id` | |
| `weg` | `befehl` \| `modell` \| `lokale_aktion` \| `offline_meldung` \| `guthaben_sperre` |
| `modell` | logische Ebene und Modell-ID (bei `weg = modell`) |
| `modus` | Antwortmodus |
| `kosten_usd`, `kosten_status` (`geschaetzt`/`bestaetigt`), `zugang`, `tokens{eingabe, ausgabe, cache_lesen, cache_schreiben}` | Kennzeichnung Schätzung (SWR-CORE-015) |
| `eskaliert_von` | Ebene, falls eskaliert |
| `kategorie` | `dialog` \| `hintergrund` |
| `ergebnis` | `ok` \| `abgebrochen` \| `format_fehler` \| `fehler:<art>` |
| `dauer_ms{erkennung, erstes_token, erster_satz, gesamt}` | Latenzmessung (SWR-VOICE-006) |

Kein Prompt-Inhalt, kein Antwortinhalt, keine Header im Protokoll (Inhalte stehen im Wortlaut). Weitere Einträge `art = ereignis` (Start, Neustart, Konfigurationsfehler, IPC-Abweisung) ohne personenbezogene Inhalte. Alles wird vor dem Schreiben gegen bekannte Geheimnisse geschwärzt (ARCH-021).

### 2.3 Tageszusammenfassung `verlauf/<datum>.md`

```markdown
# 2026-12-16
## Themen
- Cronjob einrichten
- SSH-Schlüssel (Schritt für Schritt)
## Abschnitte
### 09:12–09:40
<Zusammenfassung>
```
Aus den Abschnittszusammenfassungen des Aufräumens zusammengesetzt; Tagesabschluss beim ersten Aufräumen nach Mitternacht bzw. beim Start.

### 2.4 `MEMORY.md` und Nutzerprofil

Freier Markdown-Text des Users. Jarvis hängt nur an, in Abschnitten `## Von Jarvis ergänzt (YYYY-MM-DD)`, jede Zeile mit Journal-ID-Kommentar `<!-- j:123 -->`. Entfernen auf Zuruf löscht die Zeile und setzt das Journal auf `rejected`.

## 3 SQLite `zustand.sqlite` (WAL, nicht neu aufbaubar, wird gesichert)

| Tabelle | Spalten (Auszug) | Zweck | Aufbewahrung |
|---|---|---|---|
| `kosten_buchung` | `id`, `zeit`, `anfrage_id`, `person`, `zugang` (haupt/ausweich), `kategorie` (dialog/hintergrund/ausweich/korrektur), `modell_id`, `tokens_ein`, `tokens_aus`, `tokens_cache_lesen`, `tokens_cache_schreiben`, `preis_stand`, `usd`, `status` (`geschaetzt`/`bestaetigt`) | jede Buchung (auch Korrekturbuchung, P-05) | 7 Tage, dann in Summen verdichtet |
| `kosten_abgleich` | `fenster_beginn`, `fenster_ende`, `quelle` (Endpunkt), `usd_anbieter`, `usd_geschaetzt`, `abweichung_prozent`, `abgerufen` | Anbieterwerte je abgeschlossenem Zeitfenster; ersetzen die Schätzungen (SWR-CORE-015) | dauerhaft (klein) |
| `kosten_summe` | `zeitraum` (`T:2026-12-16` / `M:2026-12`), `kategorie`, `usd`, `usd_geschaetzt_anteil`, `anfragen` | Summen je Tag/Monat | **dauerhaft** |
| `budget_ereignis` | `monat`, `art` (`warnung_80`/`ausweich_100`/`sperre_100`/`zurueck_haupt`), `zeit` | „genau eine Warnung je Monat“ (SWR-CORE-016) | dauerhaft |
| `gedaechtnis_journal` | `id`, `zeit`, `person`, `ziel` (`MEMORY.md`/`users/<p>.md`), `text`, `quelle` (`abschnitt:<n>`/`user`), `status` (`draft`/`approved`/`rejected`), `geaendert` | append-only Journal aller Gedächtnisänderungen durch Jarvis (Profil agent-system §3) | dauerhaft |
| `abschnitt` | `nr`, `beginn`, `ende`, `zusammenfassung`, `themen_json`, `status` (`offen`/`zusammengefasst`/`fehler`) | Aufräumläufe (SWR-MEM-003) | dauerhaft |
| `verdichtung` | `id`, `abschnitt_nr`, `zeit`, `bis_beitrag`, `zusammenfassung`, `tokens_vorher`, `tokens_nachher` | Verdichtungen des Kurzzeitkontexts (SWR-MEM-001); Grundlage für Neustart und Aufräumen | bis Abschnitt aufgeräumt, dann 7 Tage |
| `dialog_schnappschuss` | `id=1`, `zeit`, `zustand_json` (Modus, Schritt, Schritte, letzte Antwort-ID, Kontext-Beitragsliste-Verweis, Lautstärke, Debug) | Wiederaufnahme nach Neustart (SWR-CORE-017) | überschrieben |
| `meta` | `schluessel`, `wert` | Schemaversion u. a. | – |

Alle Zugriffe parametrisiert (S3). Migrationen nummeriert, umkehrbar (`PRAGMA user_version`).

## 4 SQLite `index.sqlite` (neu aufbaubar)

| Tabelle | Zweck |
|---|---|
| `quelle(id, pfad, art, datum, groesse, mtime, sha256)` | Abgleich mit den Dateien |
| `suche` (FTS5, `tokenize='unicode61 remove_diacritics 2'`, Spalten `titel`, `inhalt`, `art` UNINDEXED, `datum` UNINDEXED, `quelle_id` UNINDEXED) | Volltextsuche über Tageszusammenfassungen, Gedächtnis, Wortlaut (SWR-MEM-006) |
| reserviert: `vektor` (sqlite-vec) | Stufe 4 (ARCH-045) |

## 5 Aufbewahrung und Löschung

| Daten | Dauer | Mechanismus |
|---|---|---|
| Tageszusammenfassungen, `MEMORY.md`, Nutzerprofil, Journal, Kostensummen | dauerhaft | – (Löschen auf Zuruf ab Stufe 4, MEM-08) |
| Wortlaut | 7 Tage (Tag 8 gelöscht) | täglicher Lauf + beim Start; Indexeinträge mit |
| Anfrageprotokoll, Kostenbuchungen | 7 Tage | dto.; vorher in `kosten_summe` verdichtet |
| Audio | nie; nur Debugmodus | Aufbewahrung Debug-Audio offen (P-08) |
| Sicherungen (ohne Wortlaut) | 14 tägliche Stände rollierend | PO 2026-12-16 |

„7 Tage“ = Dateien mit Datum < heute − 7 werden gelöscht (heute 16.12. → 08.12. und älter). Simulierte Uhr im Test (SWR-MEM-004, -007).

## 6 Sicherung (SWR-MEM-005)

- Eigenständiger Prozess `jarvis-sicherung` per systemd-Timer 03:00, `Persistent=true` (ARCH-007).
- Kopiert `memory/`, die Tageszusammenfassungen `verlauf/*.md` (**ohne** `verlauf/wortlaut/`) und `zustand.sqlite` (über SQLite-Backup-API, Kontext-Schnappschuss in der Kopie geleert) in `<ziel>/<YYYY-MM-DD>/`; erst in ein Temporärverzeichnis, dann umbenennen.
- Ziel aus `jarvis.yaml` (`sicherung.ziel`, Vorgabe `~/NetworkDrives/Projekte/Backup/Jarvis`, PO 2026-12-16; NTFS ohne wirksame Dateirechte); fehlt es oder ist es nicht erreichbar → Fehler im Protokoll und `meldung` beim nächsten Kontakt mit der Anzeige; Kern unberührt.
- Wiederherstellung: Kopie zurück, `index.sqlite` löschen (Neuaufbau beim Start). Test der Wiederherstellung vor Abnahme Stufe 1.
- Entschieden (PO 2026-12-16): Ziel siehe oben, unverschlüsselt, kein Wortlaut in der Sicherung – damit gilt die 7-Tage-Frist des Wortlauts auch für Sicherungen; 14 Stände rollierend.

## 7 Datenklassifizierung

Siehe `docs/security-decisions.md` §3.
