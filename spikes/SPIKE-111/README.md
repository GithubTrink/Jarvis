# SPIKE-111 – freie OpenRouter-Modelle

Wegwerf-Messung (nur Standardbibliothek) für Stufe 1a: Welche freien Modelle taugen für die Gedächtnis-KI (ARCH-011)?
Ticket: `tickets/SPIKE-111.md`. Bericht: `docs/spikes/SPIKE-111-freie-modelle.md`. Kostenprotokoll:
`docs/spikes/SPIKE-111-kosten.csv`.

## Messungen

1. **Katalog** – `GET https://openrouter.ai/api/v1/models` (öffentlich, ohne Schlüssel). Frei = Kennung endet auf `:free`
   oder alle Preisfelder sind 0. Zahl der freien Modelle, belegte Felder (Kontext, Preise, unterstützte Parameter).
2. **Eignungsprobe** – je Kandidat „Antworte mit genau: OK“ mit Streaming (Zeit bis zum ersten Delta, Gesamtzeit),
   Fehlerdeutung 400/401/402/403/404/408/429/5xx. Zusätzlich dieselbe Probe mit `provider.data_collection = deny`
   (Datenschutzschalter „ohne Training“, Stichprobe) und die öffentliche Endpunktliste auf Datenschutzfelder.
3. **Grenzwerte** – Kontoangaben (`/key`, nur ausgewählte Felder) und beobachtete Rate-Limit-/Retry-After-Köpfe.
4. **Planqualität** – je ausgewähltem Modell (Standard 2) 20 synthetische Fälle: das Modell soll einen Operationsplan als
   JSON liefern; geprüft wird gegen ein festes Schema (streng; tolerant = JSON aus Text herausgelöst). Empfehlung für die
   Rangliste, Entscheidung beim PO.

## Kosten und Schutz

- Nur freie Modelle, nur synthetische Daten (keine Gedächtnis-, Verlaufs- oder Nutzerdaten). Erwartet: **0 USD**.
- Vor jedem Chat-Aufruf Prüfung gegen den Katalog des Laufs; nach jedem Aufruf Prüfung der gemeldeten Kosten.
  Nicht freies Modell oder Kosten > 0 → Abbruch. `KOSTEN_GRENZE_USD = 0.10` ist nur das Sicherheitsnetz des Startskripts.
- Harte Obergrenze 120 Chat-Anfragen je Lauf, Pause 4 s zwischen Anfragen, bis zu 2 Wiederholungen nach 429,
  Tagesgrenze beendet den Lauf. Alle Anfragen stehen im Kostenprotokoll.
- Der Schlüssel (`OPENROUTER_API_KEY`) kommt nur über die Umgebung, wird nie ausgegeben und aus Bericht und Protokoll
  entfernt.

## Ablauf

```
spikes/echt-messen SPIKE-111 probe            # Fake-Transport, ohne Netz, ohne Schlüssel (schreibt …-probe.md)
spikes/echt-messen SPIKE-111 messen           # echt; nur wenn spikes/SPIKE-111 und src/ committet sind
spikes/echt-messen SPIKE-111 messen --nur katalog,probe --probe-max 3   # Teilmessung
```

Weitere Argumente: `--modelle N`, `--faelle N`, `--pause S`, `--bevorzugt id1,id2`.

### Erweiterung des Startskripts (SPIKE-111)

`spikes/echt-messen` liest für SPIKE-111 statt des Claude-Schlüssels nur die Zeile `OPENROUTER_API_KEY` aus
`~/.config/jarvis/openrouter.env` (ohne die Datei auszuführen). Alle Schutzmaßnahmen SEC-F-01..08 (nur committeter Code,
Kostengrenze-Zuweisung, `env -i`, feste PATH) gelten unverändert; der Claude-Schlüssel erreicht diesen Spike nicht,
andere Spikes lesen weiter nur `ANTHROPIC_API_KEY`. Zu prüfen durch PO bzw. Eltern-Agent vor dem ersten echten Lauf.
