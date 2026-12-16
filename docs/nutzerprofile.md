# Nutzerprofile – Jarvis

Grundlage für Verhaltenstests (Profil agent-system). Bis Stufe 6 kann Jarvis Personen nicht unterscheiden; jede Stimme gilt als Creator (SIC-09).

## P1 – Creator (Stefan)
- **Rolle:** Creator, einziger Nutzer in Stufe 1–5. Softwareentwickler, technisch versiert, arbeitet täglich am Linux-Laptop.
- **Umgebung:** Schreibtisch, Raummikrofon (USB), Monitorlautsprecher, Anzeige auf eigenem Monitor.
- **Sprache:** Deutsch mit vielen englischen Fachbegriffen (Branch, Pull Request, Backend, Docker).
- **Erwartungen:** kurze, präzise Antworten; Details zum Nachlesen auf der Anzeige; Schritt-für-Schritt nur auf Wunsch; Unterbrechen jederzeit; Kosten im Blick.
- **Typische Anfragen (Stufe 1):** Wissensfragen zu Technik, Erklärungen mit Schritten, Rechnen, Gespräch über eigene Architekturideen, Rückblick „Was haben wir heute/gestern besprochen?“.
- **Stört ihn:** lange Monologe, Raten statt Nachfragen, Reaktion auf Gespräche anderer, Fehlauslösungen.

## P2 – Familienmitglied im Raum (ab Stufe 6 als eigener User)
- **Bis Stufe 6:** keine eigene Rolle; spricht es im Raum, hält Jarvis es für den Creator. Gegenmittel: Mute.
- **Testfall:** Gespräch zweier Personen im Raum bei Mute → Jarvis reagiert nicht.
