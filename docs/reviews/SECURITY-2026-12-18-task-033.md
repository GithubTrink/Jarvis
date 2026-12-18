# Security-Audit G8 – TASK-033 (Anzeige: Langfassung, Schrittansicht, Zusatzfenster, Debug, Scrollen)

Datum: 2026-12-18 · Auditor: msdp:security-auditor · Prüfgegenstand: Worktree-Branch worktree-agent-ad623e92a2c541187 (Commit d680c00 = bff7533 plus Merge von main; ein später gestagter Stand von `markdown.py` wurde getrennt gemessen). Bericht vom Auditor als Text geliefert, hier abgelegt von der Hauptsession.

## Urteil (Runde 1)
G8: zurück – 2 hohe Funde. SEC-F-08 durch Nacharbeit 355c7e0 behoben; SEC-F-09 war offen und geht in die Nacharbeit; F-10/F-11 niedrig ebenfalls.

## Befunde
- **SEC-F-08 (hoch) – ReDoS in den Markdown-Regexen.** `markdown.py:22` (`_KOPF` mit `(.*?)\s*#*\s*$`) kubisch, `_KURSIV`, `_LINK`, `_BILD`, `_TRENNER` quadratisch. Gemessen: `"# a" + 2000 Leerzeichen + "x"` 12,6 s; 20 000 Zeichen 2–8 s; 200 000 Zeichen > 30 s. Parser läuft im Qt-Hauptthread (Anzeige friert ein); über Prompt-Injection per Modellantwort einschleusbar; bleibt bei Neuverbindung (Abbild enthält dieselbe Langfassung) bestehen. Behebung: lineare Parser, Zeitgrenzentests (Commit 355c7e0; Eingaben bis 200 000 Zeichen unter 0,2 s).
- **SEC-F-09 (hoch) – Tabellen ohne Grenze für Spalten und Zellen.** `markdown.py:96-104`, `MarkdownAnsicht.qml:143-180`. 150×150 Zellen (606 Zeichen): 39 s Blockade, 424 MB RSS; 20 000 Zeichen: 44 Mio. Zellen im Python-Modell; 200 000 Zeichen: Speicher voll. `MAX_BLOECKE` greift nicht. Empfehlung: höchstens ~12 Spalten, ~500 Zellen je Tabelle plus Gesamtgrenze, Überschuss abschneiden mit Hinweis „gekürzt“; Abnahme: 200-KB-Tabelle in der echten Engine < 1 s, RSS unter fester Grenze.
- **SEC-F-10 (niedrig) – Zeilenumbrüche in einzeiligen Feldern** (`debugText` in `Main.qml`, `fensterTitel` in `ZusatzFenster.qml`; `bereinige` lässt `\n` stehen, U+2028/2029 nicht gefiltert) → Debugzeile kann Statusleiste überdecken/vortäuschen. Fix: Umbrüche in `zustand.py` durch Leerzeichen ersetzen, `maximumLineCount: 1`.
- **SEC-F-11 (niedrig) – Filter `_STEUER` lückenhaft:** fehlen U+061C, U+2028/2029, U+00AD, U+180E, U+034F, U+FFF9–FFFB, Tag-Zeichen U+E0000–E007F. Empfehlung: nach Unicode-Kategorie filtern (Cc, Cf, Zl, Zp, außer `\n`, `\t`).

## Ohne Befund
- Alle `Text`-Elemente in den 7 QML-Dateien auf `Text.PlainText`; keine Image-/Loader-/Link-Handler; Positivtest (SEC-F-02) vorhanden.
- Netzsperre gilt für die ganze Engine; Probe mit lokalem Listener und Kind-`Window` (wie Zusatzfenster) mit RichText-`<img>`/`Image`: mit Sperre 0 Anfragen, ohne 4 GET. (`file:`-Bilder laufen nicht über die Sperre; heute ohne Belang, da alles PlainText.)
- Links/Bilder/HTML (PI-21..23): Linkziele fallen weg, HTML bleibt wörtlicher Text; getäuschte Bedienelemente nur als Text ohne Klickziel unter festem Kopf.
- IPC: `scrollen` nur `runter`/`hoch` mit `unevaluatedProperties: false`, in `AUSGEHEND`; `fenster_geschlossen` sendet nur IDs bekannter Fenster (Schema erlaubt nur `maus`/`tastatur`); `MAX_FENSTER` = 10.
- Debugzeile: Text nur im Speicher, beim Ausschalten gelöscht, nicht geloggt oder gespeichert.
- 183 Anzeige- und IPC-Tests bestanden (offscreen), Secret-Scan rc=0, keine neuen Abhängigkeiten.

## Auflage
Vor G8-Freigabe: SEC-F-09 beheben (Zellen-/Spaltengrenze im Python-Modell, Test in echter Engine); F-10/F-11 mitnehmen. Danach Wiederholungsprüfung.
