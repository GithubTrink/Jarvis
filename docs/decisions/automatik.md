# Entscheidungen im Automatikmodus – Jarvis

> Protokoll des Auto-Kritikers (`process/docs/04_Quality_Gates.md` §5, Rolle `process/rollen/auto-kritiker.md`). Ablage: `docs/decisions/automatik.md`, versioniert.
> Eine Zeile je Entscheidung, nur anhängen, nie ändern. IDs `AUTO-<NNN>` fortlaufend, nie wiederverwendet. Auch was der Auto-Kritiker an den PO zurückgibt, steht hier (Entscheidung „an den PO“).
> **Durchsicht:** Der PO sieht die Liste an Meilensteinen und vor jedem Release (G9) durch und trägt in der letzten Spalte `ok <Datum>` oder `widerrufen <Datum> → <Ticket>` ein. Diese Spalte füllt nur der Mensch; Agenten lassen sie leer. Ein Widerruf ist ein neues Ticket, kein Zurückdrehen der Historie.

Anlass: `Freigabe` · `Sinnprüfung` · `Rückfrage` · `Neu/riskant` · `G1` · `G2` · `Designauswahl` · `Prüfrunden` · `Meilenstein-Funde` · `G6`
Stand: `vor Umsetzung` · `Umsetzung begonnen` (zum Ticket gibt es Tests oder Code – vom Auto-Kritiker selbst festgestellt) · `–` (Ticket „Projekt“). Akzeptanzkriterien setzt oder ändert nur eine Zeile mit Stand `vor Umsetzung`.

| Nr | Datum | Anlass | Ticket | Stand | Entscheidung | Begründung | Durchsicht PO |
|---|---|---|---|---|---|---|---|
