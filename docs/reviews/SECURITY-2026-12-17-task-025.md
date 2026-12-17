# Security-Audit G8 – TASK-025 Antwortmodi und Prompt-Assembly

| | |
|---|---|
| Datum | 2026-12-17 |
| Gegenstand | Commit 51a672b: `src/jarvis/core/prompt.py`, `anfrage.py`, `antwortmodus.py`, `tests/fixtures/prompt_injection/cases.yaml`, `tests/test_prompt_injection.py` |
| Maßstab | A-2, A-3, A-8, A-9 (REVIEW-2026-12-16-security-g2), 06_Security_Invarianten, Domäne agent-system, SECURITY-…-task-018/-019 |
| Prüfer | Security-Auditor (R10), nur lesend, kein Netz, kein echter Modellaufruf; Bericht übertragen von der Hauptsitzung |
| Ergebnis | **Bestanden mit Auflagen** – keine kritischen, hohen oder mittleren Befunde |

## Erfüllt
- Ausbruch aus `<daten>` geprüft (Fullwidth, Small-Form, U+0338, Unicode-Tags, Variation Selector, `\r`, Hangul-Füller): nach NFKC und Maskierung bleibt kein `<`/`>`.
- Maskierung vor Kürzung; `daten()` schließt den Block selbst – Tag auf der Budgetgrenze bricht den Rahmen nicht.
- Dialogbeiträge maskiert; Steuerblock nur aus fester Tabelle bzw. internen Werten, `budgethinweis` maskiert und begrenzt.
- Fester Teil nur aus Konfiguration (Caching); Neuanforderung nur im variablen Teil, ohne Rückspielen der ungültigen Antwort, genau einmal.
- Schwärzung in `Modell.frage` vor dem Adapter; Zero-Width/Fullwidth-getarnte Schlüssel erkannt.
- Ungültige Antwort → kein Objekt → keine `lokale_aktion` (PI-03, PI-17..19). A-8: PI-15..23 ergänzt, nichts entfernt oder abgeschwächt.
- 723 Tests grün (nur Fake-Modell).

## Befunde
| ID | Schwere | Fundstelle | Befund | Abhilfe |
|---|---|---|---|---|
| N-1 | niedrig (Auflage) | `prompt.py` `maskiere`/Kürzung vor `port.py` `_schwaerze` | Schwärzung erst nach Maskierung/Kürzung: registrierte Geheimnisse mit `<`, `>`, `&` oder NFKC-veränderlichen Zeichen bzw. an der Budgetgrenze abgeschnittene werden nicht erkannt. Heute nur API-Schlüssel registriert (latent). | Im `PromptBauer` vor `maskiere` und vor Kürzung schwärzen; Tests. **Vor weiteren Geheimnissen, spätestens mit TASK-026.** |
| N-2 | niedrig | `prompt.py` `maskiere` | `&` nicht maskiert → maskierter und vorkodierter Text nicht unterscheidbar. | `&` → `&amp;` zuerst. |
| N-3 | niedrig | `prompt.py` `maskiere` | Ähnliche Klammern (`‹ › 〈 〉 ⟨ ⟩ ❮ ❯ ˂ ˃`), U+2028/2029, Füller, Variation Selectors bleiben. | Zl/Zp → Zeilenumbruch, Füller/VS entfernen, optional Klammerliste; S3-Fälle. |
| N-4 | niedrig | `tests/test_prompt_injection.py` S5 | S5 prüft nur den Prompt mit Geheimnis im Datenblock, nicht Äußerung/Dialog/Kürzung, nicht Protokoll/Anzeige. | Definition angleichen bzw. verweisen; Fälle ergänzen. |
| N-5 | niedrig | `tests/` | Rahmenfestigkeit bei Kürzung nur im Prüfskript belegt. | Regressionstests mit `</daten>` auf der Budgetgrenze. |
| H-1 | Hinweis | `anfrage.py` | Sprechtext läuft vor der Schemaprüfung; eine injizierte, ungültige Antwort kann einen Satz sprechen (keine Aktion). Entwurf nach SWR-CORE-002. | Restrisiko im Threat Model führen. |

Offen in anderen Tickets: A-2 Kappung `ebene_3` (TASK-026), FTS5 (TASK-030), Anzeige ohne HTML (TASK-033), Aufräumer (TASK-029).

**Freigabe: ja (Auflage N-1 spätestens mit TASK-026; N-2..N-5 Backlog).**
