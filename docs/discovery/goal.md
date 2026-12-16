# Ziel – Jarvis (Gate G0)

## SMART-Ziel
Bis **31.01.2027** läuft Jarvis in **Ausbaustufe 1 („Unterhaltung“)** auf dem Laptop „LAPTOP-STEFAN“ im täglichen Einsatz: Der Creator führt nach dem Start einen gesprochenen Dialog ohne Aktivierungswort, über Raummikrofon und Monitorlautsprecher, mit kurzen Antworten und Langfassung auf der Anzeige – ohne Werkzeuge und ohne Kosten über das 100-USD-Monatsguthaben hinaus.

| Kriterium | Ausprägung |
|---|---|
| Spezifisch | Stufe 1 nach `docs/discovery/konzept.md` §12: Unterhaltung, keine Werkzeuge |
| Messbar | Erfolgskriterien unten, je als Abnahmetest |
| Erreichbar | Bausteine sind verfügbar (Claude Agent SDK, faster-whisper/Vosk, Piper, PySide6, PipeWire); Risiko Spracherkennung wird zuerst per Spike geklärt |
| Relevant | Grundlage aller weiteren Stufen (Dialog, Anzeige, Orchestrierung, Kostenanzeige) |
| Terminiert | 2027-01-31 (`process-profile.yaml` budget.timebox) |

## Erfolgskriterien (Abnahme Stufe 1)
1. Nach dem Start beantwortet Jarvis eine Wissensfrage in 1–3 gesprochenen Sätzen; die Langfassung steht aufbereitet auf der Anzeige.
2. Eine Schritt-für-Schritt-Anleitung kommt Schritt für Schritt; der Wechsel in diesen Modus wird angesagt.
3. „kürzer“ und „ausführlicher“ wirken auf die nächste Antwort.
4. Mute, „Jarvis weiter“, Stopp und Unterbrechen durch Sprechen funktionieren über Raummikrofon und Monitorlautsprecher – Jarvis unterbricht sich nicht selbst durch die eigene Stimme.
5. Die Statusleiste zeigt, was Jarvis tut, sowie Verbrauch und Restguthaben; der Hintergrund pulsiert blau, solange Jarvis spricht.
6. Nach 10 Minuten Pause wird aufgeräumt; „Was haben wir heute besprochen?“ zeigt den Verlauf.
7. Reaktionszeit: vom Ende der Frage bis zum Beginn der gesprochenen Antwort im Mittel höchstens ~3 Sekunden (Zielwert, wird im STT-Spike bestätigt oder angepasst).
8. Kosten: kein API-Verbrauch über die Tagesgrenze (`security.agent_daily_cost_limit`); keine Aufladung des Guthabens.

## Risiken und Spike-Bedarf
| Risiko | Spike / Maßnahme |
|---|---|
| Spracherkennung auf dem Laptop-Prozessor zu langsam oder zu ungenau | **SPIKE-002:** faster-whisper (small/base, int8) vs. Vosk vs. Cloud-Dienst, N ≥ 10 Messungen je Variante (Latenz, Fehlerrate, CPU-Last) |
| Echo über Raummikrofon und Monitorlautsprecher | im selben Spike: PipeWire-Echo-Unterdrückung + Silero VAD, Selbstunterbrechung messen |
| Kosten des Orchestrators | Token-Budget je Prompt-Baustein (Profil agent-system), Messung mit Fake-Modell und echtem Haiku |
| Umfang | strikte Ausbaustufen; Stufe 1 ohne Werkzeuge |

## Nicht Ziel dieser Etappe
Werkzeuge (ab Stufe 2), Gedächtnis über den Tag hinaus, Kamera, mehrere User.
