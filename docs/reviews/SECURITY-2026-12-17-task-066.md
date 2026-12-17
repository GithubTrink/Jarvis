# Security-Audit-Bericht – Jarvis · TASK-066 (Startskript `spikes/echt-messen`)

> Ticket-Audit durch R10 (sicherheitsrelevantes Technik-Ticket, kein Release-G8). Vorlage `process/templates/security-audit-report.md`.

**Datum:** 2026-12-17 · **Commit:** 6ca65b6 · **Version:** 0.1.0 · **Prüfer:** R10 (eigener Kontext, Subagent)
**Scope:** `spikes/echt-messen` (51 Zeilen), Zusammenspiel mit `spikes/SPIKE-063/messung.py` (Kasse, Schlüsselübernahme), `src/jarvis/sec/geheimnisse.py`, `src/jarvis/model/anthropic_adapter.py`. Geprüft gegen `docs/security-decisions.md` §2, `process/docs/06_Security_Invarianten.md` (S1, S2, S5, S6, S13, A4), `AGENTS.md`.
**Domänen-Checklisten:** `process/domains/desktop/checklisten/security-checklist.md` (überwiegend Electron/Tauri, hier nur „kein Secret im Code“ einschlägig; agent-system hat keine eigene Checkliste)
**Hinweis:** Die Schlüsseldatei wurde nicht gelesen. Versuche liefen auf einer Kopie des Skripts im Scratch-Verzeichnis mit Platzhalter-Messskripten und `JARVIS_PY=/bin/echo`, ohne Schlüsseldatei.

## Zusammenfassung

| Schweregrad | Anzahl | behoben | offen |
|---|---|---|---|
| kritisch | 0 | – | 0 |
| hoch | 1 | 0 | 1 |
| mittel | 2 | 0 | 2 |
| niedrig | 3 | 0 | 3 |

## Prüfungen
| Prüfung | Werkzeug / Methode | Ergebnis |
|---|---|---|
| Secret-Scan Commit 6ca65b6 und Verlauf von `spikes/echt-messen` | `git show`/`git log -p` + Muster `sk-ant`, `sk-…{20,}` (gitleaks nicht installiert) | 0 Funde |
| Abhängigkeiten | – | keine neuen Abhängigkeiten (bash, grep, sed, awk, env) |
| SAST | manuelle Durchsicht (shellcheck nicht installiert) | siehe Befunde |
| Schlüssel-Leck: Ausgabe, Fehlermeldungen | Durchsicht Z. 20, 40–50 | ok – keine Meldung enthält den Wert; Z. 50 gibt nur ID/Argumente/Grenze aus |
| Schlüssel-Leck: Prozessliste | Durchsicht | ok – Wert nur als Umgebungszuweisung vor `exec`, nie in argv; `grep` bekommt nur den Pfad |
| Schlüssel-Leck: xtrace | `set +x` Z. 14 vor jedem Umgang mit dem Wert; greift auch bei `bash -x` / `SHELLOPTS=xtrace` | ok |
| Schlüssel-Leck: Kind-Prozesse | `messung.py` Z. 755 → `UmgebungsQuelle` entfernt die Variable per `pop` und registriert sie im Schwärzer; Unterprozesse über `sec/umgebung.starte` mit Minimalumgebung | ok (hängt am Messskript, siehe SEC-F-01) |
| `probe` ohne Schlüssel | `exec env -u ANTHROPIC_API_KEY`; jedes zweite Argument ≠ `messen` läuft ohne Schlüssel (sichere Vorgabe) | ok |
| Fehlende/leere Schlüsseldatei bzw. leerer Wert | Versuch ohne Datei → „Schlüsseldatei im Projektstamm fehlt“, rc=2; Z. 42/47 Durchsicht | ok, kein Wert in Meldungen |
| Befehlsinjektion Spike-ID / Argumente | Versuch `SPIKE-001/../x` → rc=2; Regex `^SPIKE-[0-9]{3}$` verankert; `"$@"` gequotet, kein `eval` | ok |
| Kostengrenze (A4, Freigabe PO 1 USD) | 11 Varianten von Messskripten gegen die grep-Prüfung | **9 Umgehungen**, siehe SEC-F-02 |
| Pfadtricks | Durchsicht Z. 17, 25, 39 | Schlüsselpfad fest an `WURZEL`; Restpunkte SEC-F-01 (`JARVIS_PY`), SEC-F-05 |

## Befunde

### SEC-F-01 Der Schlüssel erreicht beliebigen, nicht geprüften Code (`JARVIS_PY`, nicht committetes Messskript)
- Kategorie: S13 / AGENTS.md „nie lesen, ausgeben“ / S7
- Schweregrad: **hoch**
- Beleg: `spikes/echt-messen:18` `PY="${JARVIS_PY:-$WURZEL/.venv/bin/python}"` gilt auch für `messen` (Z. 51). Versuch mit `JARVIS_PY=/bin/echo … probe` zeigt: das Skript führt jedes über die Variable genannte Programm aus; bei `messen` bekäme es `ANTHROPIC_API_KEY` in die Umgebung. Ebenso läuft jedes `spikes/SPIKE-NNN/messung.py`, auch uncommittet oder frisch geändert.
- Missbrauchs-/Fehlerszenario: Ein Agent (Fehler, Prompt-Injection aus Messdaten, Abkürzung bei der Fehlersuche) startet `JARVIS_PY=<eigenes Skript>` oder ein Messskript, das die Prozessumgebung ausgibt (Debug-Dump). Der Wert landet in der Werkzeugausgabe und damit im Prompt an das externe Modell (S13) und im Sitzungsprotokoll. Die Agenten-Sperren auf Lesen der Schlüsseldatei greifen nicht, weil der Befehl den Dateinamen nicht enthält – das Skript ist damit eine freigegebene Umgehung dieser Sperren, deren einzige Grenze der Inhalt von Code ist, den der Agent selbst schreibt.
- Empfehlung (pragmatisch, ohne Neuentwurf):
  1. Bei `messen` `JARVIS_PY` ignorieren bzw. nur `$WURZEL/.venv/bin/python` (aufgelöst) zulassen.
  2. Bei `messen` verlangen, dass `spikes/SPIKE-NNN/` versioniert und gegenüber `HEAD` unverändert ist (`git ls-files --error-unmatch`, `git diff --quiet HEAD -- spikes/SPIKE-NNN`, keine unversionierten Dateien dort). So ist jeder Code, der den Schlüssel sieht, committet und im Review sichtbar.
  3. Optional: Ausgabe des Messprozesses durch einen Schwärzungsfilter leiten (der Wert ist dem Startskript bekannt), damit auch ein Fehler im Messskript nichts ausgibt.
  4. Als Hintergrundschutz einen eigenen Spike-Schlüssel (eigener Workspace mit niedrigem Ausgabenlimit) statt des Produktschlüssels verwenden – Entscheidung PO.
- Akzeptanzkriterium: Test/Nachweis, dass `messen` mit gesetztem `JARVIS_PY` und mit uncommittetem bzw. geändertem Messskript mit rc=2 abbricht, bevor die Schlüsseldatei gelesen wird; `probe` bleibt unverändert nutzbar.
- Status: offen

### SEC-F-02 Kostengrenzen-Prüfung per grep ist umgehbar
- Kategorie: A4 (harte Obergrenze), Bedingung der PO-Freigabe 2026-12-17
- Schweregrad: **mittel**
- Beleg: `spikes/echt-messen:29–32`. Versuch mit Platzhalter-Messskripten – die Prüfung lässt durch:
  `KOSTEN_GRENZE_USD = 1.00 + 49` · `= .5e3` (geprüft 0.5, wirksam 500) · `= 1.0; KOSTEN_GRENZE_USD = 99` · eingerückte Neuzuweisung (`if True:` / `    KOSTEN_GRENZE_USD = 99`) · `KOSTEN_GRENZE_USD += 99` · Docstring-Zeile `KOSTEN_GRENZE_USD = 1.00` plus annotierte Zuweisung `KOSTEN_GRENZE_USD: float = 99` · `globals()[…] = 99` · `Kasse(…, grenze=99)` · `= 0.5.9`. Abgewiesen wurden korrekt `= 5` und fehlende Zuweisung.
  Außerdem: Die Grenze gilt in `messung.py:73/154` „über alle Läufe“ anhand von `docs/spikes/SPIKE-063-kosten.csv`; Löschen oder Kürzen der Datei setzt den Zähler zurück. Und die Prüfung belegt nur eine Konstante, nicht dass die Kasse sie verwendet.
- Beschreibung: Die Prüfung schützt vor dem Vergessen der Konstante, nicht vor einem fehlerhaften oder absichtlich abweichenden Messskript. Schon versehentliche Änderungen (z. B. `grenze=` beim Kassenaufruf, `+=` beim Nachmessen) reichen. Rückhalt ist allein das Ausgabenlimit der API-Organisation ohne Aufladung (E-54).
- Empfehlung: (a) Zeile streng prüfen: `^KOSTEN_GRENZE_USD[[:space:]]*=[[:space:]]*[0-9]+(\.[0-9]+)?[[:space:]]*(#.*)?$`; (b) zusätzlich abbrechen, wenn `KOSTEN_GRENZE_USD` irgendwo sonst zugewiesen wird (eingerückt, `+=`/`-=`/`*=`, annotiert, `globals`) oder `grenze=` außerhalb der Kassendefinition vorkommt; (c) zusammen mit SEC-F-01 (2) wird jede Änderung der Grenze im Commit sichtbar; (d) Restrisiko „Grenze im Messskript ist Selbstkontrolle des Agenten“ als DEC durch den PO festhalten oder durch eigenen Spike-Schlüssel mit Ausgabenlimit technisch absichern.
- Akzeptanzkriterium: automatisierte Tests mit den oben genannten 9 Varianten → rc=2; `KOSTEN_GRENZE_USD = 1.00  # Kommentar` → zugelassen.
- Status: offen

### SEC-F-03 Geerbte Umgebung kann den Schlüssel umleiten (`ANTHROPIC_BASE_URL` u. a.)
- Kategorie: S5 / S13
- Schweregrad: **mittel**
- Beleg: `spikes/echt-messen:51` übergibt die gesamte Aufruferumgebung; `src/jarvis/model/anthropic_adapter.py:131` baut `anthropic.Anthropic(api_key=…)` ohne `base_url`, das SDK liest dann `ANTHROPIC_BASE_URL` aus der Umgebung.
- Szenario: Läuft das Skript aus einer Sitzung, in der `ANTHROPIC_BASE_URL` (Proxy/Gateway, auch `http://`) gesetzt ist – oder setzt ein Agent sie –, geht der Jarvis-Schlüssel als Header an diesen Endpunkt statt an die Anthropic-API (Widerspruch zu security-decisions §1.3 „Netz nur zur Anthropic-API“). Sinngemäß gilt das auch für SDK-Debug-Variablen wie `ANTHROPIC_LOG`.
- Empfehlung: bei `messen` `env -u ANTHROPIC_BASE_URL -u ANTHROPIC_LOG -u ANTHROPIC_AUTH_TOKEN …` voranstellen (oder Minimalumgebung analog `sec/umgebung.py`); im Produkt-Adapter die Basis-URL fest setzen bzw. nur `https://api.anthropic.com` zulassen (eigenes Ticket, da Produktcode).
- Akzeptanzkriterium: Messprozess erhält `ANTHROPIC_BASE_URL` nachweislich nicht (Test mit Platzhalter-Messskript, das nur die Namen der Umgebungsvariablen ausgibt).
- Status: offen

### SEC-F-04 Werteparser übernimmt Kommentare/Leerzeichen in den Schlüssel
- Kategorie: Robustheit
- Schweregrad: niedrig
- Beleg: `spikes/echt-messen:43–46` – `KEY=wert # Kommentar` oder nachgestellte Leerzeichen bleiben im Wert; nur ein Paar Anführungszeichen wird entfernt.
- Folge: falscher Schlüssel → 401; kein Leck (Fehler des Adapters werden auf Kategorien abgebildet). Abweichung von der systemd-`EnvironmentFile`-Semantik möglich.
- Empfehlung: nachgestellte Leerzeichen und ` #…` entfernen oder Format dokumentieren.
- Status: offen

### SEC-F-05 Wurzelbestimmung abhängig von `CDPATH`/Symlink
- Kategorie: Pfadtricks / Robustheit
- Schweregrad: niedrig
- Beleg: `spikes/echt-messen:17` `cd "$(dirname …)/.."` – bei relativem Aufruf (`spikes/echt-messen`) wirkt `CDPATH`; `cd` gibt dann zusätzlich den Pfad aus, `WURZEL` wird mehrzeilig bzw. zeigt auf ein anderes Verzeichnis. Ein Symlink auf das Skript verlegt die Wurzel ebenfalls. Kein Leck des Projektschlüssels (anderer Stamm → andere Schlüsseldatei), aber unerwartetes Verhalten.
- Empfehlung: `WURZEL="$(CDPATH= cd -P -- "$(dirname -- "$(readlink -f -- "${BASH_SOURCE[0]}")")/.." && pwd -P)"`.
- Status: offen

### SEC-F-06 Keine automatisierten Tests, Dateimodus nicht versioniert
- Kategorie: Verifikation (S2-Nachweis)
- Schweregrad: niedrig
- Beleg: `tickets/TASK-066.md` `verification.tests: []`, Akzeptanzkriterien „manuell geprüft“; `git ls-files -s spikes/echt-messen` → `100644` (im Arbeitsbaum 0777 durch das Netzlaufwerk). In einem frischen Klon ist das Skript nicht ausführbar.
- Empfehlung: pytest gegen eine Kopie des Skripts in `tmp_path` (Platzhalter-Messskript, Testschlüssel `sk-test-JARVIS-…`, `JARVIS_PY` nur für `probe`): ungültige ID, Kostengrenzen-Varianten, fehlende/leere Schlüsseldatei, `probe` ohne Variable, `messen` mit Variable, kein Wert in stdout/stderr. Ausführbit versionieren (`git update-index --chmod=+x`).
- Status: offen

## Ergebnis
**Ticket-Audit TASK-066: zurück** (wegen SEC-F-01, hoch). Die Grundmechanik ist sauber umgesetzt: kein Wert in Ausgabe, argv, xtrace oder Fehlermeldungen; `probe` ohne Schlüssel; Spike-ID und Argumente injektionsfest; Abbruch bei fehlender oder leerer Schlüsseldatei. Für die Freigabe genügen die Punkte 1 und 2 aus SEC-F-01 plus Test. SEC-F-02 und SEC-F-03 sollten im selben Zug behoben werden (kleine Änderungen im selben Skript); sonst als Ticket bzw. DEC des PO festhalten. SEC-F-04 bis -06: Backlog bzw. mit den Tests.
Restrisiko unabhängig von den Fixes: Code, den der Agent selbst schreibt, sieht den Schlüssel – diese Vertrauensgrenze begrenzt technisch nur ein eigener Spike-Schlüssel mit Ausgabenlimit (Entscheidung PO).

URTEIL: G8 nicht bestanden
