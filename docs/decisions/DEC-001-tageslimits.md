# DEC-001 – Zu Beginn keine Tageslimits

- **Datum:** 2026-12-16 · **Entscheider:** PO (Stefan Trinkert) · **Ticket:** TASK-001
- **Entscheidung:** `security.agent_daily_call_limit` und `security.agent_daily_cost_limit` bleiben zu Beginn leer – kein Tageslimit für Modellaufrufe und Kosten.
- **Abweichung:** Security-Invariante A4 (`process/docs/06`) und Profil agent-system §4/§5 verlangen harte Tageslimits für autonome Tool-Aufrufe und Kosten vom ersten Tag an, mit Abschaltung.
- **Begründung / Rahmen:**
  - Stufe 1 hat keine Werkzeuge und keine autonomen Auslöser; Jarvis ruft Modelle nur im Live-Dialog mit dem Creator auf.
  - Harte Obergrenze bleibt das Monatsguthaben von 100 USD: automatisches Aufladen ist aus, Jarvis warnt ab 80 % und stoppt die Modellaufrufe bei leerem Guthaben (ORC-05).
- **Wiedervorlage:** spätestens vor dem ersten autonomen Auslöser (z. B. Aufträge über `jarvis@trinkert.de`, Stufe 3) bzw. vor dem Security-Audit G8 – dann Tageslimits mit Abschaltung festlegen und testen.

## Ergänzung 2026-12-16 (Security-Review G2-B3, PO)
- **Fremdstimmen:** Jarvis behandelt jede Stimme als Creator (E-47) – auch Fernseher, Radio und Gäste können Modellaufrufe auslösen. Das ist als Restrisiko akzeptiert.
- **Verfügbarkeitsverlust:** Im ungünstigen Fall ist das Monatsguthaben nach wenigen Tagen aufgebraucht und Jarvis bis zum Stichtag (11.) gesperrt. Akzeptiert.
- **Tageswarnung:** Ab 10 USD Kosten an einem Tag zeigt die Anzeige einmal eine Warnung, ohne Abschaltung (SWR-CORE-016, `budget.tageswarnung_usd`).
- **Harte Grenze geprüft:** Der PO hat in der Anthropic-Konsole bestätigt, dass das Ausgabenlimit höchstens 100 USD beträgt und die automatische Aufladung aus ist (2026-12-16). Diese Grenze gilt unabhängig von Jarvis, das die Kosten nur schätzt.
- Hintergrundaufrufe: DEC-002. Eskalation: Das Modell darf höchstens Ebene 2 anfordern (Review A-2).
