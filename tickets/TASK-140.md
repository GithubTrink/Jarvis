---
id: TASK-140
type: TASK
title: "Stufe 1a: Härtung Tags: Register typgeprüft lesen, Telefonnummern mit Wort davor, Registernamen als Daten im Prompt"
level: B
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "Review Welle 2, 2026-12-19"
  summary: "Kritiker TASK-113..115 F-01..F-06; Security SEC-F-11"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "Funde aus Kritiker- und Security-Review Welle 2" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 4 / Härtung vom PO freigegeben ('ist so freigegeben')" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Umsetzung begonnen, Test zuerst" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Tests zuerst rot (18 von 26 neuen), danach grün; Regression grün; Kritiker steht aus" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: review, to: in-arbeit, note: "Rücksprung: Security-Auflage SEC-F-39 (ausnahmen falsch typisiert, Kriterium 1), SEC-F-40 mitgenommen" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "SEC-F-39/40 behoben; Tests zuerst rot (11 neue), danach grün; Regression grün; Kritiker steht aus" }
  - { ts: 2026-12-20T05:00:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker (Nachtest) und Security-Audit bestanden; Folgetickets TASK-153, TASK-154 (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Härtung Tags: Register typgeprüft lesen, Telefonnummern mit Wort davor, Registernamen als Daten im Prompt
- **Quelle:** Kritiker TASK-113..115 F-01..F-06; Security SEC-F-11; Berichte unter `docs/reviews/` (2026-12-19)
- **Abgrenzung:** nur die genannten Funde.

## Akzeptanzkriterien
- [x] Register mit falschen Typen (`synonyme: 5`, `anzahl: "viel"`) wirft nicht; Eintrag wird verworfen, Anfrage läuft
- [x] `normalisiere_tag` verwirft Tags mit 7 oder mehr Ziffern
- [x] `vorrat()` und `uebersicht()` lassen nur Namen zu, für die `normalisiere_tag(name) == [name]` gilt; Vorrat steht im Datenblock des Prompts (vor TASK-131)
- [x] Abschnittswechsel geht nach Neustart nicht verloren; `_eingefroren` begrenzt; Docstring `sicherung.py` und Zählung „Wortwechsel“ korrigiert

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus den Reviews zu Welle 2.
- 2026-12-20: Nachweise. Neue Tests `tests/test_haertung_tags.py` (26 Fälle). Zuerst rot: 18 failed, 8 passed (Register mit falschen Typen, Ziffern, Registernamen, Datenblock, Abschnitt-Neustart, `_eingefroren`, Docstring, Wortwechsel-Zählung). Nach Umsetzung 26 passed; ruff sauber; Regression `not langsam and not zeit` ohne Fehler außerhalb der fremden, parallel entstehenden `test_haertung_schreiber.py` (TASK-141).
- Umsetzung: `tags.py` (`lese` typprüft je Eintrag und verwirft; `MAX_ZIFFERN = 7` gesamt je Tag; `vorrat`/`uebersicht` nur Namen mit `normalisiere_tag(name) == [name]`; `_eingefroren` auf 8 begrenzt), `prompt.py` (Vorrat in `<daten art="stichworte">`, Regel im Systemtext), `verlauf.py` (Abschnittsmarke `wortlaut/<datum>.abschnitt`, mit `bereinige` entfernt; „Wortwechsel“ ohne Befehlszeilen), `sicherung.py` (Docstring).
- Auslegung: „7 oder mehr Ziffern“ = Summe aller Ziffern im Tag (Trennzeichen egal); Abschnittswechsel über Marke statt „Neustart = Grenze“, weil der bestehende Test `test_abschnitt_wechselt_nur_mit_neuer_abschnitt_und_ueberlebt_den_neustart` das Weiterschreiben im alten Abschnitt verlangt.
- 2026-12-20: Nachtrag SEC-F-39 (mittel) und SEC-F-40 (niedrig). Neue Tests in `tests/test_haertung_tags.py` (17 Fälle: `ausnahmen` als Liste, Zeichenkette, Zahl, Bool, Float, Nicht-String-Werte; falsch typisierte `bereiche`/`bereich_vorschlaege`; Ersatzwerte mit Telefon, Schlüssel, E-Mail). Zuerst rot: 11 failed, 32 passed (alle 8 `ausnahmen`-Typfälle ohne Dict-Form-Fehler sowie 3 Ersatzwert-Fälle). Nach Umsetzung 42 passed; ruff sauber.
- Umsetzung: `tags.py` `lese()` verwirft `ausnahmen`, wenn kein dict mit str-Schlüsseln und -Werten (Anfrage läuft weiter); `normalisiere_tag` prüft den Ersatzwert erneut mit `_gesperrt`; `bereite_auf` übernimmt nur Ersatzwerte, die der Schwärzer unverändert lässt. `bereiche`/`bereich_vorschlaege` waren bereits typgeprüft (Test ergänzt). Akzeptanzkriterien unverändert; Testfall mit int-Schlüssel entfällt, da JSON nur Zeichenketten als Schlüssel kennt.
