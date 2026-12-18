# Sicherheitsaudit G8 – TASK-024 (Befehlserkennung und Befehle)

- Datum: 2026-12-18 · Prüfer: Security-Auditor (frischer Kontext) · Umfang: Commit 439814c (Basis 2d666b5)
- Grundlage: `REVIEW-2026-12-16-security-g2.md` (DEC-001: Fremdstimmen als Restrisiko angenommen), Rolle R10
- Hinweis: Der Auditor schreibt keine Dateien; dieser Bericht wurde von der Hauptsession aus seiner Rückmeldung angelegt.

## Geprüft
- Diff und Ticket gelesen; `pytest tests/test_befehle.py tests/test_dialog.py` im Worktree: 111 bestanden; `ci/tools/secret_scan.py`: Exit 0; keine neue Abhängigkeit (kein neuer pip-audit nötig).
- Ähnlichkeitsabgleich (`steuerwort_abgleich` mit der echten `befehle.yaml`) mit 44 kurzen Äußerungen durchgespielt.

## Was hält
- Befehle entstehen nur aus der Ausgabe des Spracherkenners (`Dialog._befehl` nur in `_erkenne`); Modellsätze, Langfassungen, Schrittanzeigen, Verlauf und IPC-Eingänge laufen nicht durch die Befehlserkennung; die IPC-Nachricht `bedienung` ist nicht an den Befehlssatz angebunden. Fremdinhalt kann keinen Befehl auslösen (Ausnahme: akustischer Umweg, M-1).
- Mute lässt sich nur durch den exakten Text „jarvis weiter“ des eigenen Weiter-Erkenners aufheben; das Wort `weiter` außerhalb von Mute bewirkt nichts; Ergebnis einer beim Mute-Eintritt laufenden Erkennung wird verworfen.
- Stopp/Abbruch: `_stopp` bricht die Anfrage ab, verwirft die Ausgabe und erhöht `_nr`; verspätete Sätze der alten Anfrage werden verworfen; keine Race gefunden, durch die eine abgebrochene Antwort doch ausgegeben wird.
- Die Wendung muss die ganze Äußerung sein („Stopp“ allein und „Wann muss ich stoppen?“ lösen nichts aus); die Nummer bei „Schritt n“ wird auf den Bereich geprüft; kein Befehl beendet den Prozess.
- Protokollierung nur mit den Messpunkten „befehl“ und „verworfen“, ohne erkannten Text; ausgehende IPC-Nachrichten werden gegen das Schema geprüft und bei Fehler nicht gesendet.

## Befunde
| ID | Schwere | Stelle | Inhalt | Stand |
|---|---|---|---|---|
| M-1 | mittel | `befehle.py` ~133–135, `steuerwort.py` ~34–41 | Debug lässt sich per Stimme (auch Fremdstimme/eigene TTS-Ausgabe über Echo-Leck) einschalten, ohne Zeitbegrenzung und ohne Gegenprüfung; heute nur ein Flag, sobald Mitschnitt/`debug_text` daran hängen, entsteht eine unbemerkte Aufzeichnung. Empfehlung: automatisches Abschalten (höchstens 24 h), dauerhaft sichtbarer Zustand, Einschalten nicht annehmen, solange Jarvis spricht. | Backlog TASK-075, vor Anbindung des Mitschnitts |
| N-1 | niedrig | Abgleich | Sehr kurze Wörter lösen Fehlbedienungen aus („Mut“→mute, „Heiter“→weiter, „Leise“→leiser, „Beende“→schritt_fertig); Wirkungen harmlos. Schwelle für Wörter ≤ 4 Buchstaben anheben, Negativtest „Mut“. | Backlog TASK-075 |
| N-2 | niedrig | `dialog.py` `_befehl`/`_stopp` | `verwerfen` wirkt ohne Zeitgrenze; nach einem Stopp bleibt `_verworfen` gesetzt, die nächste echte Frage geht mit `unterbrochen=True` ans Modell. | Backlog TASK-075 |
| N-3 | niedrig | `befehle.py` ~157 | IPC-Nachricht `scrollen` fehlt im Schema (wird sicher abgewiesen). | Backlog TASK-075 / TASK-033 |
| N-4 | niedrig | `_letzte_antwort` | „wiederholen“ nach „Jarvis stopp“ spricht auch nie gesprochene Sätze; auf ausdrücklichen Wunsch, kein Risiko. | Backlog TASK-075 (Auslegung klären) |
| N-5 | niedrig | `befehle.yaml` 2–3 | Kommentar widerspricht dem Code („zurück“/„nochmal“ wirken überall). | Backlog TASK-075 |

Restrisiken: Fremdstimmen und akustischer Umweg über Echo-Lecks laut DEC-001 angenommen; „Jarvis weiter“ ≥ 19/20 nur mit Fake-Erkenner belegt (Messung beim PO).

## Urteil
**G8: bestanden** (kritisch 0, hoch 0, mittel 1, niedrig 5).
