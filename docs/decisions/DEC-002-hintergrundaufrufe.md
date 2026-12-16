# DEC-002 – Hintergrundaufrufe des Modells (Ergänzung zu DEC-001)

- **Datum:** 2026-12-16 · **Entscheider:** PO (Stefan Trinkert) · **Ticket:** EPIC-002 · **Herkunft:** architecture.md P-04
- **Anlass:** DEC-001 begründet „keine Tageslimits“ damit, dass Jarvis Modelle nur im Live-Dialog aufruft. Aufräumen nach 10 min Pause (SWR-MEM-003), Verdichten des Kontexts (SWR-MEM-001) und die Tageszusammenfassung (SWR-MEM-004) sind jedoch zeitgesteuerte Aufrufe ohne Live-Dialog.
- **Entscheidung:**
  - Diese Aufrufe laufen in der eigenen Kostenkategorie `hintergrund` und zählen voll gegen das Monatsguthaben (Warnung 80 %, Sperre 100 %).
  - Obergrenze für Aufräumläufe je Tag als Konfiguration, Startwert 30; darüber entfällt das Aufräumen bis zum nächsten Tag (Protokolleintrag).
  - Sonst bleibt DEC-001 unverändert; Wiedervorlage wie dort.
