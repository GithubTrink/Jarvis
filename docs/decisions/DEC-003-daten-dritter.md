# DEC-003 – Personenbezogene Daten Dritter im Dialog

- **Datum:** 2026-12-16 · **Entscheider:** PO (Stefan Trinkert) · **Ticket:** EPIC-002 · **Herkunft:** architecture.md P-10
- **Abweichung:** Security-Invariante S13 (`process/docs/06`) verbietet personenbezogene Daten in Prompts an Cloud-Modelle.
- **Entscheidung:** Für den Produktbetrieb von Jarvis (privater Haushalt) ist erlaubt, dass Äußerungen des Creators und von Familienmitgliedern – auch mit Angaben über Dritte – an das Sprachmodell des Anbieters gehen (SYS-REQ-SEC-001). Der Anbieter verarbeitet sie nach seinen API-Bedingungen.
- **Rahmen:** Audio verlässt den Rechner nie (nur Text); Tests und CI laufen mit Fake-Modell und synthetischen Daten, dort gilt S13 unverändert; Geheimnisse gehen nie in Prompts. Restrisiko im Threat Model.
- **Wiedervorlage:** vor Stufe 3 (Mails und Aufträge von außen) bzw. vor dem Security-Audit G8.

## Ergänzung 2026-12-16 (Security-Review, PO)
- **Personenkreis:** Erfasst sind auch Gäste sowie Stimmen aus Fernseher und Radio, die Jarvis im Raum hört – nicht nur Familienmitglieder.
- **Empfänger:** Ausschließlich Anthropic. Jeder weitere Empfänger (Cloud-Sicherung, Ausweichzugang wie OpenRouter, andere Dienste) braucht eine eigene Entscheidung. Die Sicherung geht auf eine interne Platte, ohne Wortlaut.
- **Weitere Wiedervorlage:** bei „Personen und Rollen“ (ARCH-044) und vor jeder Weitergabe der Software an andere.

## Änderung 2026-12-19 (PO): Empfängerbeschränkung widerrufen
- **Widerrufen:** Der Satz „Empfänger: Ausschließlich Anthropic. Jeder weitere Empfänger … braucht eine eigene Entscheidung“ gilt nicht mehr.
- **Bleibt:** Die Erlaubnis, dass Äußerungen auch mit Angaben über Dritte an Sprachmodelle gehen (S13-Abweichung), samt Rahmen (kein Audio nach außen, Tests mit Fake-Modell und synthetischen Daten, Geheimnisse nie in Prompts).
- **Wirkung:** Auch freie OpenRouter-Modelle der Gedächtnis-KI dürfen Gesprächs- und Gedächtnisinhalte mit Angaben über Dritte sehen (DEC-005, DEC-006). Der Widerspruch DEC-005 ↔ DEC-003 ist damit aufgelöst.
- **Wiedervorlage:** weiter vor Stufe 3 (Mails und Aufträge von außen), vor G8 und vor jeder Weitergabe der Software; zusätzlich TASK-109 (Datenabfluss an freie Modelle). Bei Mails und Aufträgen von außen ist neu zu bewerten.
