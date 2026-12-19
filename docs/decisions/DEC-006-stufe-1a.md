# DEC-006 – Stufe 1a: Entscheidungen zu Gedächtnis-KI, Vault und Betriebsart

- **Datum:** 2026-12-19
- **Entscheider:** PO Stefan Trinkert
- **Bezug:** `docs/discovery/stufe-1a-konzept.md`, ARCH-011 (Entwurf), DEC-003, DEC-005, TASK-109

## Entscheidungen
1. **Laufzeitform:** Die Gedächtnis-KI läuft als **eigener Prozess**, gekoppelt nur über Dateien (nicht als Thread). Der OpenRouter-Schlüssel liegt nur dort, der Anthropic-Schlüssel nur im Kern.
2. **Vault:** `~/.jarvis/brain/` ist der Obsidian-Vault (Korrektur PO 2026-12-19: nicht `memory/` allein). Darin liegen `brain/memory/` (Gedächtnis) und `brain/verlauf/<JJJJ>/` (Tagesnotizen); der Wortlaut bleibt außerhalb unter `~/.jarvis/wortlaut/`. Maschinenzustand in `brain/.gk/`. Der Mensch gewinnt bei gleichzeitiger Bearbeitung, `.obsidian/` fasst Jarvis nie an.
3. **Betriebsart:** Die Gedächtnis-KI darf Struktur (Themen anlegen, teilen, zusammenführen, archivieren) **von Anfang an direkt** umbauen, ohne vorher zu fragen. Das weicht von der Empfehlung des Architekten ab (erst Vorschlagsphase). Der Schalter `probe` bleibt als Rückfall. Schutz: prüfender Schreiber, Journal, Vorzustand, Rücknahme, nie Löschen.
4. **Neue Abhängigkeit und Dienst:** OpenRouter (nur Hintergrund, freie Modelle) und `httpx` als direkte Abhängigkeit sind freigegeben. Konto und Schlüssel liegen außerhalb des Repos.
5. **Erste schreibende lokale Aktion:** Dateiausgabe nur neuer Dateien im Ausgabeordner `NetworkDrives/Data/Jarvis/out`, Standard Markdown und PDF.

## Vorbehalt
- DEC-005 erlaubt freien Modellen Wortlaut und Gedächtnis, lässt DEC-003 für Daten Dritter aber maßgeblich. Dieser **Widerspruch ist vor dem Echtbetrieb der Gedächtnis-KI mit Wortlaut oder Gedächtnisinhalten zu klären** (Konzept F-1, TASK-109). Bis dahin bleibt `gedaechtnis_ki.aktiv` aus, oder die betroffenen Datenklassen stehen auf `anthropic`.
- Alle Grenzwerte und Schalter von OpenRouter sind ungeprüft und im Spike zu belegen.
