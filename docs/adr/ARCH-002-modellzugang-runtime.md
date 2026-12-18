# ARCH-002 Modellzugang und Agent-Runtime

- Status: **entschieden** (Gate G2 freigegeben durch PO am 2026-12-16; Security-Review R10 bestätigt mit Auflagen)
- Datum: 2026-12-16
- Ticket: EPIC-002 (P3)
- Grundlage: `docs/discovery/konzept.md` §4, §7, §7.1; `docs/requirements.md` RB-03, RB-04, ORC-05, NFA-01, NFA-12; SWR-CORE-002, -009, -013, -014, -015, -016, -018, -020, SWR-VOICE-006; Profil agent-system §2–§3; Anbieter-Doku „Usage and Cost API“ / „Usage and Cost Analytics API“ (abgerufen 2026-12-16)

## Kontext
Jarvis braucht in Stufe 1 einen Modellzugang für Dialogantworten (Haiku, Eskalation Sonnet/Opus) und Hintergrundaufträge (Aufräumen, Tageszusammenfassung). Anforderungen: Streaming mit frühem Sprechtext (SWR-VOICE-006 < 2 s), Abbruch einer laufenden Anfrage (SWR-CORE-009), Tokenzählung für Kosten (SWR-CORE-015), Offline-Erkennung (SWR-CORE-018), Anbieter-SDK nur im Adapter (SWR-CORE-014), Tests mit Fake-Modell. Ab Stufe 2 kommen Werkzeuge (MCP) mit Rechteprüfung **im Kern** (SIC-04) dazu. Das Konzept nennt als erste Umsetzung das Claude Agent SDK; RB-03 lässt „Claude-API bzw. Agent SDK“ zu. Zugang: API-Schlüssel der mit dem Max-Abo verknüpften API-Organisation (100 USD/Monat).

## Optionen
**A – Claude Agent SDK (Python `claude-agent-sdk`).** Agentenschleife, Werkzeuge, MCP-Anbindung, Berechtigungs-Callbacks und Sitzungen fertig. Startet unter der Haube die Claude-Code-Laufzeit als Unterprozess.
**B – Direkte Messages-API über das offizielle Python-SDK `anthropic`** hinter dem eigenen Port `ModellGateway`. Streaming, Abbruch, Nutzungsdaten direkt; Agentenschleife und Werkzeugaufrufe (ab Stufe 2) baut der Kern selbst.
**C – B jetzt, A später als zweiter Adapter** für Agentenaufgaben ab Stufe 2 (Sonnet/Opus mit mehreren Werkzeugschritten), wenn eine eigene ADR das belegt.

## Vergleich (Bewertung, keine Messung)

| Kriterium | A Agent SDK | B Messages-API |
|---|---|---|
| Stufe 1 braucht Werkzeuge? | nein – die mitgebrachten Werkzeuge (Dateien, Shell …) müssten vollständig abgeschaltet werden | keine vorhanden, nichts abzuschalten |
| Latenz Antwortbeginn | zusätzlicher Unterprozess und Laufzeit-Prompt; ohne dauerhaft offene Sitzung Startzeit je Anfrage – **nicht gemessen**, Risiko für SWR-VOICE-006 | nur HTTP-Streaming; Verbindung warm haltbar |
| Kontrolle über den Prompt (Token-Budget, Daten-Kennzeichnung, Prompt-Caching) | eingeschränkt: Laufzeit fügt eigenen System-Prompt und Kontext hinzu | vollständig |
| Steuerung im Kern (Profil §3, SIC-04) | möglich über Callbacks, aber Agentenschleife liegt im Framework | vollständig im Kern |
| Abbruch (Stopp) | über Client-Unterbrechung | Stream schließen |
| Kosten/Nutzungsdaten | Gesamtkosten und Nutzung je Lauf werden gemeldet | `usage` je Antwort (inkl. Cache-Tokens) |
| Ungewollte Einflüsse | Laufzeit kann Einstellungen/Projektdateien lesen, wenn nicht abgeschaltet (zu prüfen) – Risiko, dass Konfiguration des Entwicklers (z. B. eigene MCP-Server) in Jarvis gelangt | keine |
| Abhängigkeiten | SDK + mitgelieferte Laufzeit (eigene Lizenzbedingungen des Anbieters), größer | ein SDK (MIT), `httpx` |
| Testbarkeit ohne API | Fake auf Port-Ebene möglich | Fake auf Port-Ebene möglich |
| Aufwand Stufe 2 (Werkzeugschleife) | gering | mittel: eigene Schleife „Modell → Werkzeugwunsch → Rechteprüfung → MCP-Aufruf → Ergebnis“ |
| Wechsel zu OpenRouter (NFA-12) | Adapter muss die Agentenschleife ersetzen | Schleife bleibt, nur der Adapter wechselt |

Nicht getestet: Latenz beider Varianten mit Haiku auf diesem Rechner, Verhalten des Agent SDK mit vollständig abgeschalteten Werkzeugen und Einstellungsquellen, Prompt-Caching-Wirkung bei Haiku. Aktuelle SDK-Versionen und Modell-IDs werden vor Umsetzung geprüft.

## Entscheidungsvorschlag
**C, das heißt für Stufe 1: B – direkte Messages-API über das `anthropic`-SDK, ausschließlich im Adapter `jarvis.model.anthropic_adapter`.**

Begründung:
- Stufe 1 hat keine Werkzeuge; der Hauptnutzen von A (Agentenschleife, Werkzeuge) fällt weg, seine Kosten (Unterprozess, fremder Prompt-Anteil, abzuschaltende Werkzeuge) bleiben.
- Das Latenzbudget ist ohnehin auf Kante (architecture.md §7.1); jede zusätzliche Schicht verschärft R-01.
- Token-Budget je Prompt-Baustein und Daten-Kennzeichnung (SWR-CORE-021) verlangen volle Kontrolle über den Prompt.
- Das Profil verlangt Steuerung, Rechte und Gedächtnis als eigenen Code; mit B ist das strukturell gesichert, auch beim späteren Wechsel zu OpenRouter.

Was dagegen spricht: Ab Stufe 2 muss die Werkzeugschleife selbst gebaut werden; Konzept §4 nennt A als erste Umsetzung (Abweichung → PO, architecture.md P-01). Belastbarkeit: Bewertung ohne Messung; die Latenzaussage wird im Durchstich gemessen.

## Bedingungen und Folgerungen (unabhängig von der Wahl)
- Port `ModellGateway` (Entwurf): `stream(anfrage: ModellAnfrage, abbruch: Abbruchsignal) → Folge von Ereignissen` mit Ereignissen `text_teil`, `fertig(nutzung, stop_grund)`, `fehler(art)`; `art ∈ {offline, zeitlimit, ueberlastet, auth, ungueltig}`. Modell wird als **logische Ebene** (`ebene_1`, `ebene_2`, `ebene_3`) angefordert; die Zuordnung zu Modell-IDs steht in `config/modelle.yaml` (ARCH-008).
- Import des Anbieter-SDK nur in `jarvis/model/anthropic_adapter.py`; CI-Prüfung (SWR-CORE-014).
- Fake-Adapter mit Drehbuch (feste Antworten, Verzögerung, Abbruch, Fehlerarten, Tokenzahlen) für alle Tests.
- Schlüssel kommt aus ARCH-024, nie aus Konfigurationsdateien; der Adapter loggt keine Anfrage-Header.
- Prompt-Caching des festen Prompt-Anfangs (System, Gedächtnis) vorsehen, wenn der Anbieter es für das Modell anbietet (vor Umsetzung prüfen).
- Zeitlimits: Verbindungsaufbau 3 s, erstes Token 10 s, Gesamt 60 s (Konfiguration).
- Keine automatischen Wiederholungen bei Fehlern außer einmal bei `ueberlastet`; nie Wiederholung nach Guthaben-Sperre.

## Ausweichzugang bei aufgebrauchtem Monatsguthaben (SWR-CORE-016)

- Das Gateway kennt **Zugänge**: `haupt` (Anthropic) und optional `ausweich` (eigener Adapter, gleicher Port, eigene Ebenen-Zuordnung in `modelle.yaml`, eigener Schlüssel über ARCH-024). Der Orchestrator wählt den Zugang, nicht der Adapter.
- Bei ≥ 100 % des Monatsguthabens (bestätigt + geschätzt) schaltet der Orchestrator für alle Ebenen auf `ausweich`, sagt den Wechsel einmal an und meldet ihn an die Anzeige; ist kein Ausweichzugang konfiguriert → `gesperrt` (keine Modellaufrufe, feste Meldung). Am Stichtag zurück auf `haupt`.
- Hintergrundaufträge (Aufräumen, Verdichtung, Tageszusammenfassung) folgen derselben Regel; im Zustand `gesperrt` werden sie aufgeschoben, der Wortlaut bleibt erhalten.
- Stufe 1: kein Ausweichzugang (PO 2026-12-16). Kandidaten für später (eigene ADR mit Pflicht-Budget, Auflage A-6; Datenweitergabe an weitere Empfänger braucht eine eigene DEC): OpenRouter (Cloud, eigener Schlüssel und eigenes Guthaben – Kosten außerhalb des Claude-Guthabens), lokales Modell **im Prozess** (kein lokaler TCP-Server wegen A6). Vor Inbetriebnahme eigene ADR mit Messung von Formattreue (ARCH-003) und Latenz.
- Kosten des Ausweichzugangs werden in eigener Kategorie `ausweich` gebucht, mit eigener Preistabelle; die Grenzen des Claude-Guthabens gelten dafür nicht – ein eigenes Budget legt der PO fest.

## Kostenerfassung beim Anbieter (SWR-CORE-015)

Befund aus der Anbieter-Doku (abgerufen 2026-12-16, vor Umsetzung erneut prüfen):

| Quelle | Liefert | Voraussetzung | Aktualität |
|---|---|---|---|
| Messages-Antwort (`usage`) | Tokens je Art (Eingabe, Ausgabe, Cache) – **keinen Betrag** | normaler API-Schlüssel | sofort |
| `GET /v1/organizations/usage_report/messages` (als „legacy“ bezeichnet) | Token-Nutzung in Zeitfenstern 1 min / 1 h / 1 d, filterbar nach Modell, API-Schlüssel, Workspace | **Admin-API-Zugang** (Admin-Schlüssel, OAuth `org:admin` oder organisationsweiter Personen-/Service-Account-Schlüssel); Workspace-Schlüssel gehen nicht; Einzelkonto muss erst eine Organisation einrichten | ca. 30 min Verzögerung, laufendes Fenster fehlt |
| `GET /v1/organizations/cost_report` (legacy) | Kosten in USD (Dezimalzeichenkette in Cent) | wie oben | **täglich**, Tag erscheint erst nach Ende des UTC-Tages |
| `GET /v1/organizations/analytics/cost` (Beta, empfohlen für neue Integrationen) | Kosten (`amount` nach Rabatten, vor Guthabenanrechnung; `list_amount`) mit Zeitfenstern | Admin-API-Zugang | nicht geprüft |
| Restguthaben (Prepaid) | **keine Schnittstelle gefunden** | – | – |
| Spend Limits API | nur Claude-Enterprise-Organisationen | – | nicht anwendbar |

Folgerung für die Architektur:
1. Port `KostenQuelle.kosten(zeitraum) → [(fenster, usd, bestaetigt)]` mit Adaptern `anthropic_admin` (nur im Modell-Paket, Admin-Schlüssel über ARCH-024) und `fake`.
2. **Je Anfrage** wird sofort aus `usage` × Preistabelle geschätzt und als `geschaetzt` gebucht (Statusleiste mit „≈“).
3. Ein Abgleichlauf (stündlich, bei Start, nach Tageswechsel UTC; höchstens 1 Abfrage/min) holt die Anbieterwerte; für abgeschlossene Zeitfenster ersetzen sie die Schätzungen (`bestaetigt`). Differenzen > 5 % werden protokolliert (Hinweis auf veraltete Preistabelle).
4. Ist die Abfrage nicht möglich (kein Admin-Zugang, Fehler, offline), bleibt es bei der Schätzung, gekennzeichnet in Statusleiste und Protokoll (Rückfall nach SWR-CORE-015).
5. Grenzen 80 %/100 % wirken auf bestätigt + noch geschätzt (konservativ).
6. Ohne Filter nach API-Schlüssel enthalten die Anbieterkosten auch Fremdverbrauch der Organisation (z. B. Spikes) – das ist für das Restguthaben gewollt (architecture.md P-05).

Offen (architecture.md P-14, K-05): ob die mit dem Max-Abo verknüpfte Organisation Admin-Zugang erlaubt; ob ein nur lesender Schlüssel möglich ist (ein Admin-Schlüssel ist ein deutlich mächtigeres Geheimnis); Aktualität des Analytics-Endpunkts.

## Prüfpunkte vor der Freigabe

| # | Prüfpunkt | Stand |
|---|---|---|
| 1 | Tech Lead bestätigt Abweichung von konzept §4 (Agent SDK als erste Umsetzung) | erledigt – PO 2026-12-16 |
| 2 | Durchstich misst Zeit bis erster Satz Sprechtext mit Haiku (N ≥ 10, Kostenprotokoll) | erledigt 2026-12-16: erstes Token 0,75 s, erster Satz 0,95 s Median (N = 20, 0,033 USD; docs/spikes/SPIKE-014-durchstich.md) |
| 3 | Aktuelle Modell-IDs und Preise für Haiku/Sonnet/Opus in `config/modelle.yaml`/`preise.yaml` eintragen und belegen | offen (vor Umsetzung) |
| 4 | PO klärt Admin-/organisationsweiten Schlüssel für die Kostenabfrage (P-14); sonst Dauerbetrieb mit Schätzung | erledigt – Stufe 1 ohne Admin-Schlüssel, Abgleich ab Stufe 2 (K-05) |
| 5 | PO wählt Ausweichzugang und dessen Budget oder bestätigt „keiner = Sperre“ für Stufe 1 (P-15) | erledigt – keiner = Sperre |

## Alternativen, nicht weiterverfolgt
- OpenRouter als erster Zugang: zusätzliche Partei, kein Max-Guthaben – später als Adapter (NFA-12).
- Lokales Sprachmodell: kein GPU-Rechner (RB-06), Qualität für Orchestrierung nicht belegt.

## Konsequenzen
- Selbst zu bauen: Gateway-Port, Anthropic-Adapter, Fake-Adapter, Zugangswahl haupt/ausweich, Kostenquelle mit Abgleich, Streaming-Parser für das Antwortformat (ARCH-003), ab Stufe 2 Werkzeugschleife mit Rechteprüfung (ARCH-040/041).
- Vor Stufe 2 neue ADR „Agentenschleife“: **entschieden am 2026-12-18 als ARCH-010 / DEC-004 (Weg C: Arbeitsspur mit Agent SDK; die schnelle Spur bleibt auf der Messages-API).**
- Rückweg: Wechsel des Anbieters oder auf A betrifft nur `jarvis.model`.

## Entscheidung
Tech Lead: PO · Datum: 2026-12-16 · Entscheidung: C (B für Stufe 1). Stand 2026-12-18: Agentenschleife ab Stufe 2 → ARCH-010 (zwei Spuren).

## Nachtrag 2026-12-17 (TASK-064, SPIKE-063)
- `ModellAnfrage` trägt zusätzlich `denken` (`aus | adaptiv`) und `effort` aus der Ebenen-Konfiguration (`modelle.yaml`); der Adapter übersetzt sie in `thinking` und `output_config.effort`. Ebene 1 läuft ohne Denken mit Effort `low` (Antwortzeit SWR-VOICE-006), Ebene 2/3 adaptiv. Keine Strukturänderung am Port.
