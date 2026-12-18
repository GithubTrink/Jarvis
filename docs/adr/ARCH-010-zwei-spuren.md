# ARCH-010 Zwei Spuren: schneller Dialog und Arbeitsspur

- Status: **entschieden** (PO 2026-12-18, DEC-004; Weg C aus `docs/reviews/BEWERTUNG-2026-12-18-unterbau.md`). Umsetzung gebunden an die Messung in SPIKE-104.
- Ersetzt den Ausblick „vor Stufe 2 neue ADR Agentenschleife“ in ARCH-002 (dort Option C).
- Grundlage: ARCH-002, ARCH-003, konzept §4, §6, §9; SIC-03, SIC-04, SIC-06, SIC-08, SIC-09.

## Kontext
Stufe 1 (Unterhaltung) ist gebaut und gemessen. Ab Stufe 2 braucht Jarvis Werkzeuge, MCP-Anbindung, Rechte, Dateien, Web, Programme und Unteragenten. Das ist im Kern die Claude-Code-Laufzeit; sie selbst nachzubauen wäre der größte Aufwand des Projekts. Für die Unterhaltung wäre sie dagegen zu schwer (Prozessstart, großer Vorspann, Antwortzeit, Ziel 2 s).

## Entscheidung
```
Sprache → Befehl? → schnelle Spur (Kern, Haiku, Messages-API)         ← unverändert
                         │  Antwort in 1–2 s, Gedächtnis, Anzeige
                         └─ „das braucht Werkzeuge“ → Arbeitsspur
                                Agent SDK als eigener Prozess, eigene Konfiguration
                                MCP-Server, Dateien, Web, Programme
                                Rechte-Rückruf → Jarvis fragt (Stimme / Klick)
                                Fortschritt und Ergebnis → Anzeige, Kurzfassung gesprochen
```
- **Schnelle Spur** entscheidet zusätzlich, ob eine Anfrage Arbeit ist (Antwortformat: `meta.arbeit` bzw. lokale Aktion `arbeit_starten`), sagt „Ich kümmere mich darum.“ und gibt ab.
- **Arbeitsspur** läuft im Hintergrund, ist unterbrechbar („Stopp“), meldet Fortschritt an die Anzeige und das Ergebnis als Kurzfassung (gesprochen) und Langfassung (Anzeige).
- **Übergabestelle** (`jarvis.arbeit`, Port `Arbeitsspur`): *hinein* Auftrag (Text, Gesprächskontext, Rechteprofil); *heraus* Fortschritt, Rückfrage (Recht), Ergebnis, Fehler. Fake-Implementierung für alle Tests; Agent SDK nur in einem Adapter-Modul.
- **Der Kern ist der Auftraggeber (Orchestrator über Aufträge):** Jeder Auftrag hat Ziel, **Prüfkriterium** (nach Möglichkeit ein Werkzeugaufruf, nicht die Meinung des schnellen Modells), Stand und Ergebnis und steht in einem Auftragsbuch (`memory/tasks/<id>.md`, übersteht Neustarts, Grundlage für „Wo waren wir?“). Der Kern prüft das Ergebnis, erteilt bei Fehlern oder Lücken einen Folgeauftrag (höchstens 2 Wiederholungen, dann Rückfrage an den User, Kosten zählen mit) und meldet erst nach bestandener Prüfung „erledigt“. Ohne Prüfkriterium gilt ein Auftrag als „abgegeben“, nicht „erledigt“.
- **Rechte:** Jarvis' Rechteprüfung (SIC-04, SIC-08) sitzt im Rückruf der Laufzeit: Regeln erlauben/fragen/verweigern (Verweigern gilt in jedem Modus), Rest per Rückruf mit Frage an den User. Gespeicherte Regeln bleiben in `config/rechte/`.
- **Abschottung:** Die Laufzeit läuft mit eigener Konfiguration; keine Einstellungen, Hooks, Skills oder MCP-Server aus `~/.claude` oder dem Arbeitsordner (zu belegen im Spike). Version festgenagelt. Eigene Module bleiben MCP-Server mit `module.yaml`; der Modul-Loader erzeugt Serverliste und Rechte-Regeln für die Laufzeit.
- **Kritische Aktionen** (Senden, Löschen, Bestellen, Shell) brauchen einen zweiten Kanal (Klick/Taste auf der Anzeige), solange jede Stimme als Creator gilt (SIC-09, SIC-12).
- **Anbieterunabhängigkeit** gilt nur noch für die schnelle Spur (ARCH-002 bleibt dort in Kraft).

## Offene Schwachstelle und Rückfall
Einzelabfragen („Was steht morgen an?“) dauern über die Arbeitsspur vermutlich mehrere Sekunden. Erst messen; stört es, bekommt die schnelle Spur eine kleine eigene Schleife für wenige lesende Werkzeuge, bedient von denselben MCP-Servern. Zeigt SPIKE-104 unbrauchbare Werte insgesamt, entscheidet der PO neu (Weg A).

## Preis
Zwei Laufzeiten, zwei Abrechnungswege, eine sauber zu schneidende Übergabestelle; neue Abhängigkeit `claude-agent-sdk` samt Claude-Code-Laufzeit (Lizenz, Version) – Freigabe des PO mit DEC-004, Eintrag in `docs/third-party.md` erst mit dem Spike.

## Nicht belegt (Spike klärt)
Antwortzeit und Kosten der Laufzeit; Abrechnung per Abo (`claude -p` ohne `--bare`) und deren Zulässigkeit für ein privates Dauerwerkzeug; Start der vorhandenen Thunderbird-/WhatsApp-MCP-Server aus der eigenen Laufzeit; Streaming von Teilantworten.
