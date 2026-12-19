---
id: TASK-120
type: TASK
title: "Stufe 1a: OpenAI-kompatibler Adapter und Katalog: Liste, Filter „frei“, Auswahl, Rangliste aus Konfiguration"
level: A
parent: EPIC-110
depends_on: [SPIKE-111, TASK-119]
sprint: null
release: "0.1.0"
status: ready
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-10 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-10)" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 3 vom PO freigegeben" }
---

## Beschreibung
- **Ziel:** OpenAI-kompatibler Adapter und Katalog: Liste, Filter „frei“, Auswahl, Rangliste aus Konfiguration
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-10), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** ARCH-053
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Adapter `openai_kompatibel` (`src/jarvis/model/`, `httpx`, DEC-006): `POST <basis_url>/chat/completions` mit `stream: true`, Auswertung von `data:`-Zeilen bis `[DONE]`, Basis-URL aus der Konfiguration, Zeitlimits 10 s Verbindung / 60 s Lesen; ein `error`-Block im Datenstrom gilt als Fehlschlag (Antwort verworfen). Abbildung auf die Fehlerarten des Ports: 401 → `auth`, 402/429/5xx → `ueberlastet`, Zeitlimit → `zeitlimit`, Netz → `offline`, 400/404 → `ungueltig`; Fehlertexte des Anbieters auf 500 Zeichen gekürzt und geschwärzt (Tests mit `httpx.MockTransport` oder lokalem Testserver je Fall, **kein** echter Netzaufruf)
- [ ] Kopfzeilen: nur `Authorization`; `HTTP-Referer` und `X-Title` werden nicht gesendet, keine Projekt- oder Personennamen nach außen (Test auf die gesendeten Kopfzeilen und den Körper des Katalogabrufs)
- [ ] Katalog: Abruf von `<basis_url>/models` **ohne** Schlüssel höchstens alle `erneuern_h` Stunden und nach einem 404 auf ein benutztes Modell; Größenobergrenze 5 MB, Schemaprüfung, Kennung gegen ein enges Zeichenmuster, nur Kennung, Name, Kontextlänge, Preise und unterstützte Parameter werden behalten; Ergebnis in `~/.jarvis/gk/katalog.json` mit Abrufzeit; bei Abruffehler gilt der letzte Katalog bis 7 Tage, danach „freier Zugang nicht verfügbar“ (Tests mit Beispielantwort aus SPIKE-111, übergroßer und fehlerhafter Antwort, Alterung per Fake-Uhr); nichts aus dem Katalog gelangt in einen Prompt (Test)
- [ ] Filter „frei“: Kennung endet auf `:free` **oder** `pricing.prompt` und `pricing.completion` sind `0`; `nur_freie_modelle: true` wird bei **jeder** Anfrage gegen den aktuellen Katalogeintrag geprüft – wechselt ein Modell auf Preis > 0, wird es nicht mehr aufgerufen (Test mit Preiswechsel zwischen zwei Anfragen)
- [ ] Auswahl nach Konzept §6.6: Kandidaten = Katalog ∩ frei ∩ nicht `gesperrt` ∩ Kontext ≥ `kontext_min`; Ordnung nach Rang in `bevorzugt` (Muster mit `*`), zuletzt erfolgreich, größerer Kontext; der erste Kandidat bleibt „klebend“, bis er ausfällt; kein Kandidat → der Planer meldet „kein Modell“ und der Kern greift auf das bisherige Verfahren zurück (Tests je Regel)
- [ ] Konfiguration `gedaechtnis_ki.yaml` um `zugang` (`basis_url`, `schluessel_name`, `nur_freie_modelle`, `ohne_training`), `modelle` (`bevorzugt`, `gesperrt`, `kontext_min`), `katalog` (`erneuern_h`, `probe_gueltig_h`) und `betriebsart` (`probe|auto`, Vorgabe `auto`, DEC-006) erweitert; Vorgabe bleibt `aktiv: false`; unbekannte Schlüssel werden abgelehnt; es gibt **keinen** Schlüssel für eine Obergrenze neuer Themen je Lauf (PO 2026-12-19, Konzept §9.8); `bevorzugt` ist leer, die Auswahl der Modelle bleibt beim PO (Schema- und Vorgabetest)
- [ ] Planer für den Arbeiter: baut den Prompt aus dem Auftrag, Zusammenfassung und Merkpunkte stehen nur als gekennzeichneter Datenblock (nie im Systemtext), verlangt einen Plan nach `schema: 1` (Konzept §9.8), liest die Antwort als JSON; leere, nicht lesbare oder schemawidrige Antwort → ein Wiederholungsversuch, danach „kein Plan“ (Rückfall); die Rohantwort gelangt nicht in Protokoll oder Journal (Tests mit Fake-Transport: gültiger Plan, Fremdtext um das JSON, ungültig, leer)
- [ ] Schlüsseltrennung (Auflagen des Security-Audits Welle 2): Der Kern startet den Arbeiter als Kindprozess **nur bei `aktiv: true`** und über `sec/umgebung.minimale_umgebung`; übergeben wird ausschließlich der unter `schluessel_name` benannte Schlüssel, **nie** `ANTHROPIC_API_KEY`; der Kern liest die OpenRouter-Schlüsseldatei nie; der Arbeiter liest sie selbst (`~/.config/jarvis/`, Rechte 0600, bei anderen Rechten oder fehlender Datei startet der Zugang nicht, Meldung ohne Wert); der Schlüssel ist beim Schwärzer des Arbeiters registriert, dazu ein Muster für die Form von OpenRouter-Schlüsseln (Test mit aus Teilen zusammengesetztem Beispielschlüssel in Fehlertext, Protokoll, Journal und Plan: überall geschwärzt; Test auf die Umgebung des Kindprozesses)
- [ ] Der Arbeiter nutzt das Modell nur über `Modell`/Adapter (ARCH-053) und schreibt weiterhin ausschließlich über den Schreiber; mit `aktiv: false` verhält sich der Kern byte-gleich wie nach Welle 2 (Regressionstest der bestehenden Rückfall-Tests)
- [ ] Neue Abhängigkeit `httpx` ist in `pyproject.toml` festgelegt (DEC-006), `pip-audit` in `ci/local --voll` ohne Fund
- [ ] Gerätetest (PO, nach Umsetzung): ein Probelauf `python -m jarvis.gk --einmal` mit dem echten OpenRouter-Schlüssel, höchstens 5 Anfragen, nur freie Modelle, Kosten 0 USD; Ergebnis im Ticket vermerken
- [ ] Tests mit Fake-Transport und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 3 ergänzt (Freigabe durch den PO am 2026-12-19, Stand `ready`).
