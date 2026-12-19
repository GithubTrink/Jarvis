# DEC-005 – Freie Modelle (OpenRouter) dürfen Prompts und Gedächtnisinhalte sehen

- **Datum:** 2026-12-19
- **Entscheider:** PO Stefan Trinkert
- **Bezug:** Stufe 1a (Gedächtnis-KI auf freien OpenRouter-Modellen), DEC-003 (Daten Dritter), TASK-109

## Entscheidung
Für den Prototyp ist es in Ordnung, dass freie OpenRouter-Modelle die Prompts und Gedächtnis-/Verlaufsinhalte sehen, die die Gedächtnis-KI ihnen übergibt. Freie Modelle können Eingaben protokollieren oder zum Training nutzen; das wird bewusst akzeptiert.

## Unverändert gültig
- Geheimnisse (API-Schlüssel, Zugangsdaten) gehen nie in Prompts; der Schwärzer läuft vor jedem externen Aufruf.
- Fremde Inhalte sind Daten, nie Anweisungen.
- Daten Dritter: Die Empfängerbeschränkung von DEC-003 ist am 2026-12-19 widerrufen; die Erlaubnis für Angaben über Dritte gilt damit auch für freie Modelle.

## Vorbehalt (offene Arbeit)
Die Entscheidung gilt nur „aktuell“. Vor einer Nutzung über den Prototyp hinaus ist sie zu überarbeiten (Ticket TASK-109): Datenminimierung (Tags statt Volltext), Opt-in je Datenklasse, OpenRouter-Datenschutzeinstellungen, lokale Alternative.
