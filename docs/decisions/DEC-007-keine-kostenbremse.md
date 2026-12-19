# DEC-007 – SWR-CORE-016 entfällt: keine Kostenwarnung, keine Sperre, kein Ausweichzugang

- **Datum:** 2026-12-19 · **Entscheider:** PO Stefan Trinkert · **Bezug:** DEC-001, TASK-027, TASK-103, ORC-05
- **Entscheidung:** Die Anforderung SWR-CORE-016 (Warnung bei 80 % des Monatsguthabens, Tageswarnung ab 10 USD, Sperre oder Ausweichzugang bei 100 %) **entfällt ersatzlos** (Variante A). Die Kosten werden weiter geschätzt, aufsummiert (je Tag und Abrechnungsmonat, `kosten.json`) und angezeigt; Jarvis bremst, warnt und sperrt nicht. Die Obergrenze liegt beim Nutzer (`--kosten-max` optional, TASK-103) und beim Ausgabenlimit der API-Organisation.
- **Folgen:** ORC-05 gekürzt; Tickets TASK-027 und STORY-010 ohne dieses Kriterium abgeschlossen; Ausweichzugang (P-15) und Zustand `gesperrt`/`ausweich` für Kosten sind nicht mehr gefordert; der freie OpenRouter-Zugang der Gedächtnis-KI (ORC-07) ist davon unabhängig.
- **Restrisiko:** Ein Fehler oder eine Endlosschleife kann unbemerkt Kosten verursachen. Gegenmittel: Anzeige der Summen, Ausgabenlimit der Organisation, Kein Nachkauf von Guthaben (AGENTS.md).
