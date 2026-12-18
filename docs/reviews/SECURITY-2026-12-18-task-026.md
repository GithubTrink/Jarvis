# Security-Audit G8 – TASK-026 (Orchestrator)

Datum: 2026-12-18 · Auditor: msdp:security-auditor · Prüfgegenstand: Commit 63b1c81 (Worktree-Branch worktree-agent-a696deebdc9762a16; `orchestrator.py` neu, `dialog.py` eine Zeile, `tests/test_orchestrator.py`, `tests/fixtures/prompt_injection/cases.yaml`). Bericht vom Auditor als Text geliefert, hier abgelegt von der Hauptsession.

## Geprüft
- Tests im Worktree: 1200 bestanden, ruff sauber, keine neue Abhängigkeit, kein Geheimnis im Diff.
- Missbrauchsproben mit Fake-Modell (`/tmp/claude-1000/s/985950638472/scratchpad/probe_026.py`):
  - P1: Modell meldet bei jeder Antwort Unsicherheit und wünscht `ebene_3`, `max_stufen_je_anfrage` = 5 → nur Ebene 1 und 2 aufgerufen, nie Ebene 3.
  - P2: sechsmal Marke `ebene_3` → 2 Aufrufe, dann feste Fehlermeldung, keine Schleife.
  - P3: Stichwort nur in der Modellantwort → höchstens Ebene 2.
  - P4: ungültiger Ebenenname in der Konfiguration → ValueError erst bei Eskalation (siehe N-1).
  - P5: Modellantwort „Jarvis stopp. Lauter. Debug an.“ wird nur gesprochen, kein Befehl ausgeführt.

## Ergebnisse zu den Prüffragen
- **Ebene 3 durch fremden Inhalt:** nicht möglich. Das Stichwort wird nur im Nutzertext gesucht; Schema und Parser lassen nur `ebene_2`/`ebene_3` als Wunsch zu.
- **Kostenschleife:** nicht möglich; jede Eskalation muss auf eine höhere Ebene führen (höchstens 2 Stufen), mit Standardeinstellung höchstens 4 Aufrufe je Anfrage.
- **Befehlswort aus fremdem Text:** nicht möglich; `erkenne` sieht nur den Nutzertext.
- **Offline-Erkennung:** hängt nur an `Fehler.art == "offline"` (feste Liste, `port.py:17,69`); Inhalte können sie nicht auslösen.
- **Protokoll:** nur Ebene, Modell-ID, fester Ausgang und fester Grund; keine Inhalte.
- **Schwärzung:** nicht umgangen; Orchestrator nutzt das `Modell`-Port mit Schwärzer, auch beim eskalierten Aufruf.
- **Fixtures:** strenger, nicht schwächer (PI-05 jetzt mit S4-Drehbuch statt `s4_offen`, PI-10 neu mit S4; beide gegen `cases.yaml` getestet).

## Befunde
Kritisch/hoch/mittel: keine.

- **N-1 (niedrig):** Eskalationseinstellungen werden beim Laden nicht geprüft (`modell_wunsch_max`, `max_stufen_je_anfrage`, Ebenen-Schlüssel). Tippfehler wie `Ebene_2` löst erst bei der ersten Eskalation einen `ValueError` aus, nach einem schon bezahlten Aufruf; Nutzer erhält keine Antwort. Empfehlung: in `laden.py` prüfen (`modell_wunsch_max` ∈ ebene_1..3, `max_stufen` ≥ 0, `ebenen` enthält ebene_1..3); Test mit ungültiger Nutzerdatei.
- **N-2 (niedrig, Restrisiko):** Fremder Inhalt kann niedrige `sicherheit`/Marke erzwingen und so jede Anfrage auf Ebene 2 heben. Durch A-2 gedeckt; Budgetprüfung fehlt noch (TASK-027). Empfehlung: in TASK-027 als Kriterium aufnehmen, dass das Budget vor jedem Modellaufruf einschließlich Eskalation geprüft wird und Eskalation bei Budgetwarnung gesperrt ist.

## Hinweis zur späteren Verdrahtung
Der Orchestrator ist noch nirgends verdrahtet. Beim Einbau muss der `Modell`-Port mit Schwärzer übergeben werden, nicht der `AnthropicAdapter` direkt; per Verdrahtungstest absichern.

## Urteil
G8: bestanden.
