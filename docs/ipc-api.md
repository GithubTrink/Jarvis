# IPC-API Kern ↔ Anzeige und Modell-Antwortformat

| | |
|---|---|
| Status | **Entwurf** (P3) – Protokollversion `v = 1` |
| Stand | 2026-12-16 |
| Entscheidungen | ARCH-005 (Transport), ARCH-003 (Antwortformat), ARCH-004 (Anzeige) |
| Maschinenlesbar (führend) | `docs/schemas/ipc-nachricht.schema.json`, `docs/schemas/modell-antwort.schema.json` (JSON Schema 2020-12) |
| Profilformat | `artifacts.interface_format`: Python-Typdefinitionen + JSON-Nachrichten. Im Code werden die Typen (z. B. pydantic-Modelle) aus bzw. gegen diese Schemas geprüft; weicht der Code ab, gilt das Schema |

## 1 Transport

| Punkt | Festlegung |
|---|---|
| Verbindung | Unix-Domain-Socket (Stream) `$XDG_RUNTIME_DIR/jarvis/anzeige.sock`; Verzeichnis `0700`, Socket `0600` |
| Rollen | Kern = Server (asyncio), Anzeige = Client (`QLocalSocket`) |
| Zugriff | nur eigener Benutzer: Dateirechte + Prüfung `SO_PEERCRED` (UID); höchstens eine Anzeige gleichzeitig; `XDG_RUNTIME_DIR` muss vorhanden, eigen und `0700` sein; eine zweite Kern-Instanz bricht ab (`flock` auf `anzeige.lock`), ein Socket wird nur ersetzt, wenn dort niemand lauscht (`ECONNREFUSED`) |
| Rahmen | NDJSON: eine JSON-Nachricht je Zeile, UTF-8, `\n` als Trenner, ≤ 1 MiB je Zeile (gilt auch beim Senden: Übergröße wird verworfen und protokolliert; Steuerzeichen außer `\n`/`\t` werden entfernt; Schema-Grenzen so, dass `zustand_voll` unter 1 MiB bleibt, z. B. `anzeige` je Schritt ≤ 1000 Zeichen) |
| Pflichtfelder | `v` (= 1), `typ`, `id` (laufend je Richtung), `zeit` (ISO 8601 mit Zeitzone) |
| Validierung | beide Seiten gegen das Schema; ungültig → verwerfen + Protokoll (ohne Inhalt); Rahmenfehler/Übergröße → Verbindung trennen |
| Wiederverbindung | Anzeige versucht jede 1 s neu; nach `hallo` sendet der Kern `zustand_voll` |
| Rückstau | Kern puffert ≤ 256 Nachrichten; `pegel` wird bei Rückstau verworfen, alles andere nicht; läuft der Puffer trotzdem voll, trennt der Kern und die Anzeige holt sich per `hallo` das volle Abbild |
| Versionen | Unbekanntes `v` → Verbindung trennen, Meldung im Protokoll; neue optionale Felder erhöhen `v` nicht, neue Pflichtfelder oder Typen schon |

## 2 Nachrichten Anzeige → Kern

| `typ` | Felder | Wirkung im Kern |
|---|---|---|
| `hallo` | `client`, `client_version` | antwortet mit `zustand_voll` |
| `fenster_geschlossen` | `fenster_id`, `ursache` (maus/tastatur) | Fenster aus dem Anzeigestapel entfernen |
| `bedienung` | `aktion` = `zurueck` | wie Sprachbefehl „Zurück“ (§5) |
| `anzeige_fehler` | `art`, optional `bezug_id` | Protokolleintrag; keine Inhalte |

Die Anzeige sendet **keine** Befehle, die Daten oder den Dialog ändern (Mute, Debug, Kosten …). Grund: Minimalprinzip – der Socket ist nicht der Ort für Steuerbefehle.

## 3 Nachrichten Kern → Anzeige

| `typ` | Felder | Wann | SWR |
|---|---|---|---|
| `zustand_voll` | `zustand`, `thema`, `modus`, `kosten`, `offline`, `debug`, `langfassung`, `schritte`, `fenster[]`, `zwischenmeldung` | nach `hallo` | UI-001, CORE-017 |
| `zustand` | `zustand` ∈ {startet, zuhoeren, erkennen, arbeiten, sprechen, mute, idle}, `thema`, `offline` | jeder Zustandswechsel | UI-002, CORE-008 |
| `modus` | `modus` ∈ {kurz, schritte, gespraech}, `schritt`, `schritte_gesamt` | Modus- oder Schrittwechsel | CORE-006, UI-002 |
| `kosten` | `kosten{heute_usd, monat_usd, budget_usd, rest_usd, warnstufe, geschaetzt, zugang, zugang_name}` | nach jeder Buchung, nach jedem Kostenabgleich, Tages-/Monatswechsel, Zugangswechsel | UI-002, CORE-015/016 |
| `zwischenmeldung` | `an`, `text` (z. B. „Ich denke …“) | 3 s nach Satzende ohne ersten Satz (`an=true`); mit Antwort/Abbruch `an=false` – **nie gesprochen** | VOICE-007 |
| `langfassung` | `antwort_id`, `markdown` | neue Antwort mit Langfassung | UI-003 |
| `schritte` | `schritte{eintraege[nr, anzeige, erledigt], aktuell}` | Schrittmodus, jeder Schrittwechsel | UI-005, CORE-011 |
| `pegel` | `wert` 0..1 | ~10 Hz während `sprechen` | UI-004 |
| `debug` | `an` | Debug an/aus | UI-007 |
| `debug_text` | `text`, `erkenner` | nach jeder Erkennung, nur bei Debug an | UI-007 |
| `fenster_oeffnen` | `fenster_id`, `art` ∈ {verlauf, hilfe}, `titel`, `markdown` | Verlauf, Hilfe | UI-006, CORE-010 |
| `fenster_schliessen` | `fenster_id` oder `@oberstes` | „Anzeige schließen“, „Zurück“ | CORE-010 |
| `anzeige_leeren` | – | „Anzeige schließen“ ohne Zusatzfenster | CORE-010 |
| `scrollen` | `richtung` (runter/hoch) | „Weiter runter/hoch“: Langfassung bzw. oberstes Zusatzfenster um eine Bildschirmseite | UI-008 |
| `meldung` | `stufe`, `text`, `dauer_s` | Warnung 80 %, Wechsel auf Ausweichzugang, Sperre, offline, Konfigurationsfehler, „Echo-Unterdrückung fehlt“ | CORE-016, -018 |

Anzeigeregeln: Markdown ohne HTML, keine Links, keine externen Ressourcen (ARCH-004). Text aus `debug_text` und `markdown` wird nie als Steuerzeichen interpretiert.

## 4 Ablaufbeispiel

```
A→K {"v":1,"typ":"hallo","id":0,"zeit":"2026-12-16T10:00:00+01:00","client":"jarvis-anzeige","client_version":"0.1.0"}
K→A {"v":1,"typ":"zustand_voll","id":0,…,"zustand":"zuhoeren","thema":null,"modus":"kurz","kosten":{"heute_usd":0.42,"monat_usd":18.1,"budget_usd":100,"rest_usd":81.9,"warnstufe":"normal","geschaetzt":true,"zugang":"haupt","zugang_name":"Claude"},"offline":false,"debug":false,"langfassung":null,"schritte":null,"fenster":[],"zwischenmeldung":null}
K→A {"v":1,"typ":"zustand","id":1,…,"zustand":"arbeiten","thema":"Cronjob einrichten","offline":false}
K→A {"v":1,"typ":"zustand","id":2,…,"zustand":"sprechen","thema":"Cronjob","offline":false}
K→A {"v":1,"typ":"pegel","id":3,…,"wert":0.62}
K→A {"v":1,"typ":"langfassung","id":4,…,"antwort_id":"a-20261216-0007","markdown":"## Cronjob einrichten\n1. …"}
K→A {"v":1,"typ":"kosten","id":5,…,"kosten":{…}}
K→A {"v":1,"typ":"zustand","id":6,…,"zustand":"zuhoeren","thema":null,"offline":false}
```

## 5 Befehle der Stufe 1 und ihre Wirkung (Vorschlag, siehe architecture.md P-13)

Befehle werden **nicht** über den Socket ausgelöst, sondern per Sprache (Befehlserkennung ARCH-014); die Tabelle zeigt, welche Nachrichten sie erzeugen. Befehlswörter und Varianten stehen in `config/befehle.yaml`.

| Befehl | Wirkung | Nachrichten |
|---|---|---|
| Mute | Ausgabe/Anfrage abbrechen, Zustand `mute` | `zustand` |
| Jarvis weiter (nur Vosk, nur im Mute) | Zustand `zuhoeren`, Dialog dort fortsetzen | `zustand` |
| Jarvis stopp | Ausgabe ≤ 0,5 s beenden, laufende Anfrage abbrechen, Zustand `idle` (wie Mute: hört erst wieder auf „Jarvis weiter“); „Stopp“ allein ist kein Befehl (P-16) | `zustand`, `zwischenmeldung{an:false}` |
| Wiederholen | letzten Sprechtext (bzw. aktuellen Schritt) erneut sprechen | `zustand` |
| Lauter / Leiser | Ausgabelautstärke ± Schritt (Konfiguration), gespeichert | `meldung` (kurz) |
| Zurück | Schrittmodus: vorheriger Schritt; sonst oberstes Zusatzfenster schließen bzw. vorherige Langfassung | `schritte` / `fenster_schliessen` / `langfassung` |
| Anzeige schließen | oberstes Zusatzfenster schließen, sonst `anzeige_leeren` | `fenster_schliessen` / `anzeige_leeren` |
| Debug an / aus | Debugmodus umschalten | `debug` |
| Hilfe | Befehlsliste anzeigen | `fenster_oeffnen{art: hilfe}` |
| kürzer / ausführlicher / Schritt für Schritt | Modus für nächste Antwort, Ansage | `modus` |
| weiter / zurück / nochmal / Schritt n / fertig, beenden (nur Schrittmodus) | Schrittführung | `schritte`, `modus` |

Es gibt keinen Befehl zum Beenden (SWR-CORE-010).

## 6 Modell-Antwortformat (SWR-CORE-002)

Strom vom Modell (ARCH-003), in dieser Reihenfolge, nichts außerhalb der Abschnitte:

```
<sprechtext>Ja, das geht am einfachsten mit einem Cronjob. Die Anleitung steht auf dem Bildschirm.</sprechtext>
<anzeige>
## Cronjob einrichten
1. `crontab -e`
…
</anzeige>
<meta>{"modus":"kurz","thema":"Cronjob","rueckfrage":false,"sicherheit":0.9,"eskalation":null,"thema_abgeschlossen":true,"lokale_aktion":null,"tags":["technik/linux","cronjob"],"art":"frage"}</meta>
```

Der Kern setzt daraus das Objekt `{sprechtext, anzeige, meta}` zusammen und prüft es gegen `docs/schemas/modell-antwort.schema.json`.

| Feld | Bedeutung | SWR |
|---|---|---|
| `sprechtext` | gesprochener Text, ohne Markdown, nicht leer | CORE-002, -003 |
| `anzeige` | Langfassung (Markdown), Feld Pflicht, Inhalt darf leer sein | CORE-002, UI-003 |
| `meta.modus` | vom Modell gewählter Modus | CORE-006 |
| `meta.thema` | Kurzthema (Statusleiste, Themenliste) | UI-002, MEM-004 |
| `meta.rueckfrage` | Sprechtext ist Rückfrage wegen Mehrdeutigkeit | CORE-001 |
| `meta.sicherheit`, `meta.eskalation` | Grundlage der Eskalation | CORE-013 |
| `meta.thema_abgeschlossen` | zurück zu „kurz“ | CORE-005 |
| `meta.tags`, `meta.art` | Stufe 1a (TASK-115): 1–5 Stichworte (je 2–40 Zeichen) und Art der Äußerung (`frage`, `auftrag`, `gespraech`, `merken`, `rueckfrage`, `sonstiges`); **nicht Pflicht**. Fehlen sie oder sind sie ungültig, bildet der Kern die Tags lokal aus Thema und Schlüsselwörtern (Rückfall, `tags_quelle = lokal`); die Antwort wird deshalb nie verworfen oder neu angefordert. Sie stehen im Wortlaut und im Protokoll (nur Zahlen), **nie in der Anzeige und nie in der IPC** | MEM-13 |
| `meta.schritte[]` | alle Schritte (Pflicht bei `modus = schritte`) | CORE-004, UI-005 |
| `meta.lokale_aktion` | `verlauf_zeigen` / `verlauf_suchen` (nur lesend, Rechteprüfung); `gedaechtnis_zeigen{thema}` (TASK-123, nur lesend: zeigt die Themendatei im Fenster „Verlauf“, der Name wird nur gegen vorhandene Themen aufgelöst, nie als Pfad); `datei_schreiben{titel, format}` (TASK-118: schreibt nur die Langfassung in den Ausgabeordner, kein Pfad, kein Name, kein Inhalt vom Modell) | UI-006, MEM-004, AUS-01 |

Eskalation: Ebene 1 beginnt den Strom stattdessen mit `<eskalation ebene="ebene_2" grund="…"/>`; dann wird nichts gesprochen und die größere Ebene angefragt (ARCH-003).

Fehlerbehandlung: ungültig → einmal neu anfordern; erneut ungültig → feste Fehlermeldung; schon gesprochener Sprechtext wird nicht wiederholt (ARCH-003).
