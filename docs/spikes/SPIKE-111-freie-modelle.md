# SPIKE-111 – freie OpenRouter-Modelle

Stand: 2026-12-19 14:25, Lauf 20261219-135921. Nur freie Modelle, nur synthetische Daten.

## Lauf
- Chat-Anfragen: 114 (Obergrenze 120), davon 429: 27
- Kosten laut Protokoll: 0.000000 USD (Grenze 0.1 USD, erwartet 0)
- Tagesgrenze erreicht: nein

## Katalog (P-4)
- Modelle im Katalog: 479, davon frei (`:free` oder alle Preise 0): 15
- Felder je Modell: alias_target, architecture, benchmarks, canonical_slug, context_length, created, default_parameters, description, endpoints, expiration_date, hugging_face_id, id, is_open_weight, knowledge_cutoff, links, name, per_request_limits, pricing, reasoning, supported_parameters, supported_voices, top_provider
- Beispiel `supported_parameters`: include_reasoning, logprobs, max_tokens, parallel_tool_calls, reasoning, reasoning_effort, response_format, structured_outputs, temperature, tool_choice, tools, top_logprobs

## Eignungsprobe (Streaming, „Antworte mit genau: OK“)

| Modell | Kontext | Status | erstes Delta ms | gesamt ms | Antwort OK | Deutung |
|---|---|---|---|---|---|---|
| prime-intellect/intellect-4:free | 1048576 | 200 | 960 | 961 | ja | ok |
| z-ai/glm-5.3:free | 1048576 | 429 | None | 510 | nein | zu viele Anfragen (Minuten- oder Tagesgrenze) – {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"z-ai/glm-5.3:free is temporarily rate-limited upstream. Please retry shortly, or add |
| ~z-ai/glm-latest:free | 1048576 | 429 | None | 754 | nein | zu viele Anfragen (Minuten- oder Tagesgrenze) – {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"z-ai/glm-5.3:free is temporarily rate-limited upstream. Please retry shortly, or add |
| nvidia/nemotron-3-ultra-550b-a55b:free | 1000000 | 200 | 1437 | 1448 | ja | ok |
| nvidia/nemotron-3.5-lightning:free | 1000000 | 200 | 1698 | 1712 | ja | ok |
| nvidia/nemotron-3.5-super-vl:free | 1000000 | 200 | 1953 | 1957 | ja | ok |

## Datenschutzschalter „ohne Training“ (P-2, Stichprobe)
Mit `provider.data_collection = deny` antworteten 0 von 6 geprüften freien Modellen (ohne Schalter: 4). Hochrechnung auf den Katalog nur grob.

| Modell | Status mit deny | Deutung |
|---|---|---|
| prime-intellect/intellect-4:free | 404 | Modell oder Endpunkt unbekannt oder kein Anbieter passt zu den Einstellungen – {"error":{"message":"No endpoints found matching your data policy (Free model training). Configure: https://openrouter.ai/settings/privacy","code":404,"metadata |
| z-ai/glm-5.3:free | 429 | zu viele Anfragen (Minuten- oder Tagesgrenze) – {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"z-ai/glm-5.3:free is temporarily rate-limited upstream. Please retry shortly, or add |
| ~z-ai/glm-latest:free | 429 | zu viele Anfragen (Minuten- oder Tagesgrenze) – {"error":{"message":"Provider returned error","code":429,"metadata":{"raw":"z-ai/glm-5.3:free is temporarily rate-limited upstream. Please retry shortly, or add |
| nvidia/nemotron-3-ultra-550b-a55b:free | 404 | Modell oder Endpunkt unbekannt oder kein Anbieter passt zu den Einstellungen – {"error":{"message":"No endpoints found matching your data policy (Free model training). Configure: https://openrouter.ai/settings/privacy","code":404,"metadata |
| nvidia/nemotron-3.5-lightning:free | 404 | Modell oder Endpunkt unbekannt oder kein Anbieter passt zu den Einstellungen – {"error":{"message":"No endpoints found matching your data policy (Free model training). Configure: https://openrouter.ai/settings/privacy","code":404,"metadata |
| nvidia/nemotron-3.5-super-vl:free | 404 | Modell oder Endpunkt unbekannt oder kein Anbieter passt zu den Einstellungen – {"error":{"message":"No endpoints found matching your data policy (Free model training). Configure: https://openrouter.ai/settings/privacy","code":404,"metadata |

Felder der Endpunktliste (öffentlich, ohne Schlüssel), soweit sie Datenschutz betreffen:
- prime-intellect/intellect-4:free: keine Datenschutzfelder gefunden
- z-ai/glm-5.3:free: keine Datenschutzfelder gefunden
- ~z-ai/glm-latest:free: keine Datenschutzfelder gefunden

## Grenzwerte (P-1)
- Kontoangaben (nur ausgewählte Felder): {"is_free_tier": false, "rate_limit": {"requests": -1, "interval": "10s", "note": "This field is deprecated and safe to ignore."}, "limit": null, "usage": 0.707021897}
- Beobachtete Antwortköpfe (Rate-Limit/Retry-After): {"retry-after": "1"}
- Minuten- und Tagesgrenzen sind aus den Zahlen oben nur ableitbar, wenn sie erreicht wurden; sonst aus der Anbieterdokumentation zu belegen.

## Planqualität (synthetische Fälle)

| Modell | Fälle | Schema streng | Schema tolerant | Stichwort getroffen | Median s | 429/Fehler |
|---|---|---|---|---|---|---|
| prime-intellect/intellect-4:free | 20 | 0/20 | 0/20 | 0/20 | 9.0 | 1 |
| nvidia/nemotron-3-ultra-550b-a55b:free | 20 | 17/20 | 17/20 | 20/20 | 21.6 | 0 |
| nvidia/nemotron-3.5-lightning:free | 20 | 0/20 | 0/20 | 1/20 | 12.2 | 0 |
| nvidia/nemotron-3.5-super-vl:free | 20 | 16/20 | 16/20 | 20/20 | 10.3 | 0 |

Empfehlung zur Rangliste (Entscheidung bleibt beim PO): Modelle mit Probe OK und hoher Quote streng.
Reihenfolge nach Quote streng, dann Median: nvidia/nemotron-3-ultra-550b-a55b:free, nvidia/nemotron-3.5-super-vl:free, prime-intellect/intellect-4:free, nvidia/nemotron-3.5-lightning:free

## Hinweise
- Alle Angaben stammen aus diesem Lauf; Grenzwerte und Schalter der Anbieter ändern sich.
- Es wurden keine Gedächtnis-, Verlaufs- oder Nutzerdaten verwendet.
