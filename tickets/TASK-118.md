---
id: TASK-118
type: TASK
title: "Stufe 1a: Dateiausgabe Markdown: lokale Aktion, Befehl „Schreib das als Datei“, Namensbildung, nur neu, Journal"
level: A
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: ready
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-08 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-08)" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO gibt Welle 1 von Stufe 1a frei; Akzeptanzkriterien aus Konzept und ARCH-011 (Entwurf)" }
---

## Beschreibung
- **Ziel:** Dateiausgabe Markdown: lokale Aktion, Befehl „Schreib das als Datei“, Namensbildung, nur neu, Journal
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-08), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** ARCH-051, SIC-13/-14
- **Voraussetzung:** G2 für ARCH-011 (Entwurf); Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] „Jarvis, schreib mir das als Datei“ legt die letzte Langfassung als Markdown-Datei im Ausgabeordner ab, ohne Modellaufruf (Befehl, Muster in der Konfiguration)
- [ ] Lokale Aktion `datei_schreiben{titel, format}` im Antwortformat (ARCH-003); das Modell liefert weder Pfad noch Dateiname noch Inhalt außer der Langfassung
- [ ] Ausgabeordner `~/NetworkDrives/Data/JarvisOut` (Konfiguration `ausgabe.ordner`), Monatsunterordner `JJJJ-MM/` legt nur der Kern an; der Wurzelordner selbst wird nie angelegt; fehlt `NetworkDrives/Data`, entsteht kein lokaler Schattenordner
- [ ] Dateiname `<JJJJ-MM-TT>_<HHMM>_<name>.md`; Titel wird auf `a-z 0-9 ä ö ü ß -` reduziert (1–60 Zeichen, leer → `notiz`); Pfad-Traversal (`../`, `/`, Punkte) wirkungslos (Test)
- [ ] Nur neue Dateien: existiert der Name, wird `-2`, `-3` angehängt (Anlegen mit `O_EXCL`); kein Ersetzen, kein Löschen; Verknüpfungen als Wurzel, Monatsordner oder Ziel werden abgelehnt
- [ ] Positivliste der Formate; ausführbare und aktive Endungen (`sh, py, html, js, exe, svg` u. a.) sind gesperrt (Test)
- [ ] Atomar geschrieben (temporäre Datei, fsync, Umbenennen); Inhalt läuft durch den Schwärzer; Markdown bekommt einen Kopf mit Herkunft
- [ ] Beim ersten Mal fragt Jarvis nach SIC-08, ob er immer in den Ausgabeordner schreiben darf; „immer“ per Stimme wird gespeichert, danach keine Frage mehr
- [ ] Jarvis sagt „Gespeichert als …, im Ausgabeordner“; die Anzeige zeigt den Dateinamen als Text
- [ ] Ausgabejournal `~/.jarvis/ausgabe/journal.jsonl` (Zeit, Datei, Format, Bytes, sha256, Quelle) und Eintrag im Anfrageprotokoll (`aktion = datei_schreiben`), ohne Inhalt
- [ ] Keine Größen- oder Mengengrenzen in der Voreinstellung (PO 2026-12-19); Grenzen sind als Konfiguration möglich
- [ ] Tests mit Fake-Modell und temporärem Ordner; die Tests schreiben nie in den echten Ausgabeordner

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19 PO: Welle 1 freigegeben (ready).
