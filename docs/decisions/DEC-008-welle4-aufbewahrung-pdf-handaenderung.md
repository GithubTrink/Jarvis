# DEC-008 – Aufbewahrung, PDF-Ersatz, Sicherungsausnahmen, Handänderung (Stufe 1a)

- **Datum:** 2026-12-19 · **Entscheider:** PO Stefan Trinkert · **Bezug:** TASK-143, TASK-144, TASK-117, TASK-131, TASK-136, Konzept §9.12, §9.13, §10.4, FF-14
- **Entscheidungen:**
  1. **Papierkorb 30 Tage (TASK-143):** Was „Verlauf gelöscht“ entfernt, bleibt 30 Tage im Papierkorb (`.gk/papierkorb/`) und ist in dieser Zeit wiederherstellbar; Jarvis sagt das ehrlich in der Antwort. Danach löscht der Auftrag `aufbewahrung` (TASK-136) endgültig.
  2. **PDF-Fehler (TASK-144, FF-14):** Scheitert die PDF-Erzeugung oder überschreitet sie das Zeitlimit, wird die Markdown-Fassung gespeichert; die Antwort nennt es („PDF hat nicht geklappt, ich habe Markdown abgelegt.“). Der Ersatz greift nur, wenn `md` in der Positivliste der Ausgabeformate steht; sonst wird nichts gespeichert und die Antwort sagt es.
  3. **Sicherungsausnahmen bestätigt (TASK-117 Kriterium 6):** `.gk/versionen/`, `.gk/papierkorb/`, `.gk/sperre` und `.obsidian/workspace*.json` werden nicht gesichert.
  4. **Handänderung (TASK-131, Konzept §10.4):** Ändert der Mensch eine Datei, gilt seine Fassung als neue Grundlage und die Gedächtnis-KI plant im nächsten Lauf neu; statt eines Vorschlags in `_eingang/` wie heute.
  5. **Startweg des Arbeiters (TASK-133):** Vorgabe `start: kern` (Kindprozess des Kerns, wie heute); `extern` (Systemd-Unit) bleibt optional, die Unit wird als Datei bereitgestellt und vom PO selbst installiert.
  6. **Freigabe Welle 4 ("ist so freigegeben"):** damit gelten auch die Entwürfe: Rücknahmen durch den PO zählen für die Notbremse mit (TASK-130); das Journal bleibt unbegrenzt erhalten, ab 50 MB nur ein Hinweis (TASK-136).
- **Folgen:** Tickets TASK-136, 143, 144, 131 und 117 tragen die Entscheidung; die zugehörigen Tests werden mit den Tickets angepasst.
