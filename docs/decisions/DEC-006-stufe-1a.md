# DEC-006 – Stufe 1a: Entscheidungen zu Gedächtnis-KI, Vault und Betriebsart

- **Datum:** 2026-12-19
- **Entscheider:** PO Stefan Trinkert
- **Bezug:** `docs/discovery/stufe-1a-konzept.md`, ARCH-011 (Entwurf), DEC-003, DEC-005, TASK-109

## Entscheidungen
1. **Laufzeitform:** Die Gedächtnis-KI läuft als **eigener Prozess**, gekoppelt nur über Dateien (nicht als Thread). Der OpenRouter-Schlüssel liegt nur dort, der Anthropic-Schlüssel nur im Kern.
2. **Vault:** `~/.jarvis/brain/` ist der Obsidian-Vault (Korrektur PO 2026-12-19: nicht `memory/` allein). Darin liegen `brain/memory/` (Gedächtnis) und `brain/verlauf/<JJJJ>/` (Tagesnotizen); der Wortlaut bleibt außerhalb unter `~/.jarvis/wortlaut/`. Maschinenzustand in `brain/.gk/`. Der Mensch gewinnt bei gleichzeitiger Bearbeitung, `.obsidian/` fasst Jarvis nie an.
3. **Betriebsart:** Die Gedächtnis-KI darf Struktur (Themen anlegen, teilen, zusammenführen, archivieren) **von Anfang an direkt** umbauen, ohne vorher zu fragen. Das weicht von der Empfehlung des Architekten ab (erst Vorschlagsphase). Der Schalter `probe` bleibt als Rückfall. Schutz: prüfender Schreiber, Journal, Vorzustand, Rücknahme, nie Löschen.
4. **Neue Abhängigkeit und Dienst:** OpenRouter (nur Hintergrund, freie Modelle) und `httpx` als direkte Abhängigkeit sind freigegeben. **Ergänzung 2026-12-19 (PO):** Die Umsetzung nutzt `httpx2`, das schon über `anthropic` im Projekt und mit Hashes gepinnt ist; der PO akzeptiert es als Erfüllung dieser Freigabe, ein Rückgriff auf `httpx` besteht nicht. Konto und Schlüssel liegen außerhalb des Repos.
5. **Ausgabeordner (PO 2026-12-19):** `~/NetworkDrives/Data/JarvisOut`, vom PO angelegt; Jarvis darf dort immer schreiben (einmalige Erlaubnis „immer“), legt Monatsordner an (`2026-12/`), **keine Grenzen** für Größe, Anzahl und Ordnergröße (Konfiguration möglich). Nur Positivliste der Formate, nur neue Dateien.
6. **Erste schreibende lokale Aktion (Ergänzung):** Dateiausgabe nur neuer Dateien im Ausgabeordner `NetworkDrives/Data/JarvisOut`, Standard Markdown und PDF.

## Vorbehalt
- ~~Widerspruch DEC-005 ↔ DEC-003~~ **aufgelöst am 2026-12-19:** PO widerruft die Empfängerbeschränkung von DEC-003; Angaben über Dritte dürfen auch an freie Modelle (Konzept F-1 erledigt). Datenabfluss insgesamt bleibt Thema von TASK-109.
- Alle Grenzwerte und Schalter von OpenRouter sind ungeprüft und im Spike zu belegen.

## Ergänzung 2026-12-19 (PO): kleine Entscheidungen
- Vorschläge angenommen: Startvorrat der Bereiche (`technik, haushalt, familie, gesundheit, arbeit, freizeit, finanzen, projekt, jarvis`); PDF über Qt, Layout nach den ersten Dateien neu bewerten; Rückfall bei Ausfall der freien Modelle auf Haiku wie heute; Sicherung ohne Versionen und Papierkorb, Ziel bleibt das Netzlaufwerk; Obsidian-Vault ohne Synchronisierung und ohne Git, eigener Vault.
- Namensliste (`~/.config/jarvis/namen.yaml`, TASK-109): Jarvis darf sie selbst pflegen, der PO darf sie ebenfalls ändern.
- Stufe 2: **E-Mails löscht Jarvis nur auf ausdrückliche Aufforderung des Nutzers**, nie von sich aus und nie aufgrund von Fremdinhalten (SIC-03). **Korrektur PO 2026-12-19:** Die ausdrückliche Aufforderung per Sprache genügt; eine zusätzliche Klick-Bestätigung nach SIC-12 entfällt für das Löschen von E-Mails. Senden und Bestellen bleiben kritisch.

## Ergänzung 2026-12-19 (PO): neue Bereiche und Themen
- **Variante B:** Die Gedächtnis-KI darf neue **Bereiche** (oberste Tag-Ebene) erkennen und per Operation `bereich_vorschlagen` vorschlagen; sie gehören erst nach Bestätigung des PO zum Register. Auch im Betrieb „auto“ ist das immer ein Vorschlag.
- **Neue Themen** (Dateien `memory_<bereich>_<thema>.md`) legt sie **selbstständig und ohne Bestätigung** an, **ohne Obergrenze** je Lauf (bisher: höchstens 3); PO 2026-12-19: keine Freigabe nötig.
- Geändert: `docs/discovery/stufe-1a-konzept.md` (§8.4, Operationstabelle), `docs/requirements.md` MEM-14. Umsetzung in den Gedächtnis-Tickets (Schreiber ARCH-054, Tag-Register ARCH-055).
