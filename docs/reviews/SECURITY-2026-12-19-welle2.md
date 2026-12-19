# Security-Audit Welle 2 (G8) – TASK-114, 116, 117, 119

Datum 2026-12-19 · Stand 4b2242e + uncommittete Änderungen · Prüfer: Security-Auditor (R10, nur lesend; Bericht vom Elternprozess abgelegt)
Scope: `core/gedaechtnis_schreiber.py`, `gk/`, `core/gk_auftrag.py`, `sicherung.py`, Tagesnotiz in `core/gedaechtnis.py`, `core/verlauf.py`, `core/tags.py`, Einbindung in `prompt.py`/`orchestrator.py`.
Maßstab: `docs/threat-model.md`, `docs/security-decisions.md`, SIC/A1–A9, `process/docs/06`.

**URTEIL: G8 bestanden (Go).** kritisch 0 · hoch 0 · mittel 4 · niedrig 7. 182 Tests der betroffenen Dateien grün. Secret-Scan ohne Treffer, keine neue Abhängigkeit.

## Geprüft ohne Befund
- Pfadausbruch/Symlink im Schreiber: abgewiesen (`_ziel` mit `resolve`).
- Löschen: nur nach Plan (Papierkorb/Vorzustände 30 Tage bzw. 200 Läufe, Wortlaut 7 Tage, Auftragsordner-Marken 14 Tage).
- Journal enthält keine Inhalte (außer dem Dateinamen, siehe SEC-F-01).
- Schlüsseltrennung: Der Arbeiter liest in TASK-119 keinen Schlüssel, kein Netz, kein Startweg (`aktiv: false`).
- Prompt-Injektion: Fremdinhalte sind Daten (Maskierung `<`/`>`, YAML-Kopf gequotet, Modell liefert nie einen Pfad, Tags auf `[alnum-/]`).

## Mittlere Befunde (je ein Befundticket)
- **SEC-F-01** Der Dateiname eines Themas umgeht den Schwärzer (`slug`, `gedaechtnis_schreiber.py:123-126`, `:399-405`): Ein Schlüssel, eine E-Mail-Adresse oder eine Telefonnummer im Titel landet im Klartext im Dateinamen, im Journal, in `stand.json` und in der Sicherung. Empfehlung: Titel ablehnen bzw. als Vorschlag ablegen, wenn `schwaerze(titel) != titel` oder das Tag-Sperrmuster trifft. Test: zusammengesetzter Beispielschlüssel, E-Mail und Telefonnummer im Titel ergeben keinen solchen Dateinamen. **Vor TASK-120 beheben.**
- **SEC-F-02** Dateirechte: Journal, Vorzustände, Papierkorb, `Tags.md` mit 0644, Ordner 0755; kein Code erzwingt 0700 für `~/.jarvis`. Test mit umask 022: Wurzel 0700, alles unter `brain/.gk` 0600.
- **SEC-F-03** Der Dialog blockiert ohne Frist an der Schreibsperre (`flock` ohne Zeitlimit, die Sicherung hält die Sperre während der Kopie aufs Netzlaufwerk). Empfehlung: Sperre im Dialogpfad mit Frist (`LOCK_NB`, ca. 2 s) oder Sicherung zuerst lokal kopieren.
- **SEC-F-04** Rennen zwischen Rückfall und Arbeiter verdoppelt Merkpunkte (`gk_auftrag.py:141-156`, `arbeiter.py:63-74`, `uebernehme` nicht idempotent). Empfehlung: `haelt(id)` unter der Sperre prüfen, `uebernehme` über Anker je Auftrags-ID idempotent. **Vor TASK-120 beheben** (freie Modelle brauchen länger als `frist_s` = 180 s).

## Niedrige Befunde
- **SEC-F-05** Sicherung folgt Symlinks (`copytree` ohne `symlinks=True`) und kopiert `memory/` außerhalb der Sperre.
- **SEC-F-06** `MenschGewinnt` beim Profil bricht „Merk dir“ mit Ausnahme ab (`orchestrator.py:205`); als Vorschlag in `_eingang` ablegen.
- **SEC-F-07** Prüfung „eine Zeile“ lässt Unicode-Zeilentrenner durch (U+2028, U+0085, `\x0b`, `\x0c`); `len(wert.splitlines()) > 1` ablehnen.
- **SEC-F-08** Auffälligkeitsfilter schwach (nur „ignore“), Markdown-Links in Fakten erlaubt; Muster erweitern, Links maskieren oder als Vorschlag ablegen.
- **SEC-F-09** Auftragsordner: ID der Rückfälle ungeprüft, unlesbare Aufträge werden gelöscht statt nach `defekt/` verschoben, `rueckfall/` wird nie geleert.
- **SEC-F-10** `Tags.md` am Schreiber vorbei (ohne Sperre, Journal, Schwärzer; Zellen ungemaskt); derzeit ohne Aufrufer.
- **SEC-F-11** Tag-Vorrat steht im festen Systemtext statt im `<daten>`-Block.

## Auflagen für TASK-120 (freier Modellzugang)
- Arbeiter über `sec/umgebung.minimale_umgebung` starten und nur den OpenRouter-Schlüssel ausdrücklich übergeben.
- Nie `ANTHROPIC_API_KEY` an den Arbeiter; der Kern erhält keinen OpenRouter-Schlüssel.
- Den OpenRouter-Schlüssel beim Schwärzer des Arbeiters registrieren.
- Der Planer bekommt Zusammenfassung und Merkpunkte nur als gekennzeichnete Daten.

Restrisiko: Prozesse desselben Benutzers können Auftragsordner und Vault manipulieren (akzeptiert, Threat Model §6, A-1).
