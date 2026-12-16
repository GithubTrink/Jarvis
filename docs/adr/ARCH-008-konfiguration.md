# ARCH-008 Konfigurationsformat und -ablage

- Status: **angenommen** (Empfehlung vom PO am 2026-12-16 angenommen; wird mit Gate G2 nach dem Security-Audit R10 „entschieden“)
- Datum: 2026-12-16
- Ticket: EPIC-002 (P3)
- Grundlage: NFA-11; SWR-CORE-019, -013, SWR-VOICE-005; konzept §6 (`module.yaml`), §9.1 (`config/rechte/<person>.yaml`)

## Kontext
Befehle, Antwortlängen, Modellwahl, Geräte, Preise und Budget müssen in lesbaren Dateien stehen und ohne Codeänderung anpassbar sein (Wirkung nach Neustart genügt). Spätere Stufen bringen Modulbeschreibungen und Rechte-Dateien – das Konzept nutzt dafür bereits YAML. Kommentare in den Dateien sind erwünscht (der User pflegt sie von Hand).

## Optionen
**A – YAML** (PyYAML, nur `safe_load`) mit Schema-Prüfung beim Laden.
**B – TOML** (`tomllib` aus der Standardbibliothek, nur lesen).
**C – JSON.**

## Entscheidungsvorschlag
**A – YAML**, weil konzept §6 und §9.1 YAML schon für Module und Rechte festlegen (ein Format für alles), Kommentare möglich sind und verschachtelte Regeln (Rechte mit Bedingungen) gut lesbar bleiben. Nachteil: eine Abhängigkeit (PyYAML, MIT) und YAML-Fallstricke („no“ → false) – abgefangen durch Schema-Prüfung mit festen Typen.

Ablage und Vorrang:
- Mitgelieferte Standardwerte im Repo: `config/default/*.yaml` (versioniert).
- Nutzerwerte: `~/.config/jarvis/*.yaml` (XDG), überschreiben Standardwerte schlüsselweise.
- Dateien (Stufe 1): `jarvis.yaml` (Allgemein, Pfade, Debug, Aufbewahrung, Sicherungsziel), `befehle.yaml` (Befehlswörter und Varianten je Befehl, Ansagetexte), `antwort.yaml` (Satzgrenze „kurz“, 30-s-Grenze „Gespräch“, Sprechrate), `modelle.yaml` (Ebenen → Modell-IDs, Eskalationskriterien, Zeitlimits, Token-Budgets), `preise.yaml` (Preistabelle, `docs/model-setup.md` §4), `budget.yaml` (Monatsbudget, Stichtag, Warnschwelle), `audio.yaml` (Quelle/Senke, VAD-Parameter, Stimme, Lautstärke), `anzeige.yaml` (Monitor, Fenstergrößen).
- Reserviert: `module/`, `rechte/<person>.yaml` (Stufe 2).
- Beim Start wird jede Datei gegen ihr Schema geprüft. Ungültige **Nutzerdatei** → diese Datei wird ignoriert, Standardwerte gelten, Meldung auf der Anzeige und im Protokoll (Jarvis startet trotzdem; kein Neustart-Kreislauf). Unbekannte Schlüssel → Warnung.
- **Keine Geheimnisse in Konfigurationsdateien** (Schlüssel kommt aus ARCH-024); ein Schlüssel `api_key` o. Ä. wird abgelehnt.

## Bedingungen und Folgerungen (unabhängig von der Wahl)
- Konfiguration wird einmal beim Start geladen und als unveränderliches Objekt weitergereicht (testbar, SWR-CORE-019 „wirkt nach Neustart“).
- Schemas der Konfiguration liegen als Code-Typen vor; Beispieldatei je Typ wird im Test gegen das Schema geprüft.

## Prüfpunkte vor der Freigabe

| # | Prüfpunkt | Stand |
|---|---|---|
| 1 | PO einverstanden mit YAML statt TOML | offen |

## Alternativen, nicht weiterverfolgt
- B: ohne Abhängigkeit, aber zweites Format neben dem YAML aus konzept §6/§9.1; verschachtelte Regellisten unhandlich.
- C: keine Kommentare.

## Konsequenzen
- PyYAML als Abhängigkeit (third-party.md); `yaml.load` ohne `safe` ist verboten (Review/SAST).

## Entscheidung
Tech Lead: ______ · Datum: ______ · Entscheidung: A / B / C / weitere Prüfung
