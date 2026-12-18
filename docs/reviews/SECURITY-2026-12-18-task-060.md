# Sicherheitsaudit G8 – TASK-060 (Prompt und Antwortmodus härten)

- Datum: 2026-12-18 · Prüfer: Security-Auditor (frischer Kontext) · Umfang: Commit 262bdbb, Nachprüfung a814a68 (Basis 8496e8b)
- Grundlage: Auflagen N-1..N-5 (`SECURITY-2026-12-17-task-025.md`), F-05..F-07 (`REVIEW-2026-12-17-task-025.md`)
- Hinweis: Der Auditor schreibt keine Dateien; dieser Bericht wurde von der Hauptsession aus seinen Rückmeldungen angelegt.

## Geprüft und ausgeführt
- Diff, Ticket und Auflagen gelesen; Branch-Stand in eine Kopie exportiert, Gesamtsuite mit `.venv` (950 bestanden; der eine Fehlschlag `test_skript_ist_im_repository_ausfuehrbar` kommt nur von der Kopie ohne Git).
- Eigene Prüfskripte (kein Modellaufruf, `.env` nicht gelesen): Schwärzen vor Maskierung und Kürzung, Maskierung, Unicode-Tricks, Rahmenbruch an Budgetgrenzen.

## Was hält
- Äußerung, MEMORY.md/Profil, Tageskontext/Verlauf und Dialog werden erst geschwärzt, dann gekürzt.
- `&` wird zuerst maskiert; vorkodiertes `&lt;` ist von maskiertem Text unterscheidbar.
- U+2028/2029, U+3164, U+115F und Variation Selectors werden behandelt.
- `</daten>` an der Budgetgrenze bricht den Rahmen nicht (alle Bausteine); Hüllen und Steuerblock zählen zum Budget.
- `gesprochen` je S4-Fall (F-05) und angeglichene S5-Definition; R2-01 umgesetzt; ohne Schwärzer verhält sich `PromptBauer` wie bisher.

## Befunde
| ID | Schwere | Stelle | Inhalt | Stand |
|---|---|---|---|---|
| M-1 | mittel | `prompt.py` `_steuerung_geprueft` | Steuerhinweis wurde vor dem Schwärzen gekürzt; angeschnittenes Geheimnis blieb unerkannt (verletzt N-1 und Kriterium 1). | **behoben** in a814a68 (vor der Kürzung schwärzen), Test `test_task060_m1_…`, Nachprüfung: 3360 Läufe, davon 2777 mit Kürzung, kein Bruchstück ≥ 4 Zeichen im Prompt |
| N-1 | niedrig | `_fremd`/`maskiere` | Geschwärzt wird vor NFKC und vor dem Entfernen unsichtbarer Zeichen; verschleierte Varianten (`pa<ss>w&rd12\u200b3`, Vollbreite, `‹ ›`) werden danach zur maskierten Form des Geheimnisses. | Backlog, spätestens mit TASK-026 |
| N-2 | niedrig | `_KLAMMER_AUF/ZU` | `˂ ˃` (U+02C2/02C3) und `ᐸ ᐳ` bleiben stehen. | Backlog |
| N-3 | niedrig | `_unsichtbar` | U+034F, U+2800 sowie Kategorien Co/Cn bleiben stehen. | Backlog |
| N-4 | niedrig | `PromptBauer.__init__` | `schwaerzer` optional (Default `None`); `PromptBauer` wird in `src/` noch nirgends erzeugt, Risiko: später ohne Schwärzer verdrahtet. | Backlog, spätestens mit TASK-026 (Pflichtparameter oder Verdrahtungstest) |
| N-5 | niedrig | `_steuerung` | `e.vorgabe` läuft weder durch Maskierung noch Schwärzung (Altbestand). | Backlog, Herkunft bei Verdrahtung prüfen |
| N-6 | niedrig | `_abschnittsweise` | Budget kleiner als Hülle ergibt negatives Restbudget, `text[:negativ]` überschreitet das Budget (nur über Konfiguration). | Backlog |
| N-7 | niedrig | `tests/conftest.py` | Fixture entfernte nur drei `GIT_*`-Variablen. | **behoben** beim Merge: alle `GIT_*` werden entfernt |

Hinweis: S3-Fälle aus N-3 stehen nur in `tests/test_prompt.py`, nicht in `cases.yaml`.

## Urteil
Erstes Urteil: G8 zurück (M-1). Nach der Korrektur und Nachprüfung: **G8 bestanden.** Keine kritischen oder hohen Befunde; N-1 und N-4 sind spätestens mit TASK-026 zu erledigen.
