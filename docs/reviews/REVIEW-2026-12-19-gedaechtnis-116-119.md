# Kritische Bestandsaufnahme – Gedächtnis-Schreiber, Tagesnotizen, Arbeiter (TASK-116, TASK-117, TASK-119)

> Kritiker-Review in frischem Kontext (`process/rollen/generalist-stufe-s.md`, `r7-reviewer.md`). Gate-Urteil je Ticket (G4/G7), keine Freigabe.

Stand 2026-12-19 · Prüfer: Kritiker-Subagent, frischer Kontext (ohne „Notizen & Entscheidungen“ und ohne Verlauf des Umsetzers) · Commit: 4b2242e + nicht committete Änderungen im Arbeitsbaum
Quellen: `src/jarvis/core/gedaechtnis_schreiber.py` (459 Z.), `src/jarvis/core/gedaechtnis.py` (Diff), `src/jarvis/core/gk_auftrag.py` (192), `src/jarvis/gk/arbeiter.py` (94), `src/jarvis/gk/__main__.py` (40), `src/jarvis/core/verlauf.py` (Diff), `src/jarvis/sicherung.py` (Diff), `src/jarvis/app.py`/`core/orchestrator.py` (Diff, nur gk-Anteile), `config/default/gedaechtnis_ki.yaml`; Konzept `docs/discovery/stufe-1a-konzept.md` §4.3, §7.4, §7.5, §9.8–9.13; `process/docs/06`; Tests `test_gedaechtnis_schreiber.py`, `test_tagesnotiz.py`, `test_gk.py`, `test_gedaechtnis.py`, `test_verlauf.py`
Anlass: Abnahme Welle 2 (EPIC-110), vor dem Commit
Auftrag: Ticket-Prüfung TASK-116, TASK-117, TASK-119 = Gate mit URTEIL (`docs/04` §1)
Bewusst nicht geprüft: Tags- und PDF-Strang (TASK-113/114/115/127), echte Obsidian-Sichtprüfung (TASK-137), Leistungsverhalten unter Last.

Prüfläufe: die fünf genannten Testdateien 81 passed (11 s); die gesamte Suite 1197 passed (99 s; ein erster Lauf mit `-x` scheiterte an `test_ausgabe_pdf.py` aus dem PDF-Strang, der zweite Lauf war grün – der andere Strang war gleichzeitig in Arbeit). Eigene Prüfungen mit `python -c` nur in temporären Ordnern (Ergebnisse unter F-01 bis F-04).
Akzeptanzkriterien seit der Freigabe (`4b2242e`, Stand `ready`) unverändert – nur der Status ist auf `in-arbeit` gewechselt.

## Zusammenfassung in 60 Sekunden
Der Schreiber trägt: atomares Schreiben, Sperre, Vorzustand, nur anhängendes Journal, Papierkorb statt Löschen, Idempotenz über Anker und „Mensch gewinnt“ für KI-Operationen sind umgesetzt und getestet. Neue Themen sind wie in DEC-006 verlangt nicht begrenzt und brauchen keine Bestätigung. TASK-117 erfüllt seine Kriterien. **Zwei Funde blockieren:** (1) Bei einem Rückfall wegen abgelaufener Frist arbeitet der noch lebende Arbeiter weiter und schreibt in den Vault – Merkpunkte stehen danach doppelt im Profil, ein Thema entsteht trotz Rückfall (TASK-119, „nichts doppelt“, „genau ein Bearbeiter“). (2) Der Dateiname eines neuen Themas entsteht aus dem Titel des Modells, ohne dass der Schwärzer darüber läuft. Ein Schlüssel im Titel landet als Dateiname im Vault, im Journal und in der Sicherung (TASK-116, „Schwärzer auf jedem Schreibweg“). Beide lassen sich mit wenig Aufwand beheben.

## F-01 — Frist-Rückfall: Arbeiter und Kern verarbeiten denselben Auftrag [hoch] (TASK-119)
**Befund.** `Arbeiter.bearbeite` (`src/jarvis/gk/arbeiter.py:63-74`) schreibt Tagesnotiz, Profil und Plan in den Vault, ohne unter der Sperre zu prüfen, ob er den Auftrag noch hält. Erst `liefere` (`:74`, `gk_auftrag.py:187-192`) prüft `haelt()` und verwirft dann nur die Ergebnisdatei. Der Kern holt den Auftrag nach Ablauf der Frist bei lebendem Herzschlag zurück (`gk_auftrag.py:141-156`) und verarbeitet ihn selbst (`gedaechtnis.py` `_rueckfall`, Merkpunkte über `uebernehme` angehängt). Nachgestellt mit simulierter Uhr und einem Planer, der länger als 180 s braucht: `## Gelernt am` steht 2-mal im Profil, „Bello“ 2-mal, dazu das Thema `memory_es-ging-um-den-cronjob.md` vom Arbeiter und der Eintrag `quelle: rueckfall` in `_eingang/unsortiert.md`. Gleiches gilt, wenn der Arbeiter zwischen dem Ende seines Laufs und `liefere` abstürzt. Außerdem schreibt `lauf_einmal` (`arbeiter.py:76-86`) den Herzschlag nur einmal vor der Schleife. Dauert die Bearbeitung mehrerer Aufträge länger als 90 s, gilt der Arbeiter als tot, obwohl er arbeitet. Der Test `test_rueckfall_nach_ablauf_der_frist_trotz_lebendem_herzschlag` (`tests/test_gk.py:170`) lässt den Arbeiter den Auftrag nie übernehmen und deckt diesen Fall deshalb nicht ab.
**Warum das trägt.** Die Frist ist laut Kriterium genau der Fall „Arbeiter lebt, ist aber zu langsam“. Gerade dann gelten „genau ein Bearbeiter je Auftrag“ und „nichts wird doppelt verarbeitet“ nicht (Kriterien 2 und 4). Mit TASK-120 (Median 10–22 s je Plan, freie Modelle mit Ausreißern) wird der Fall häufig.
**Was ich anders machen würde.** Die Besitzprüfung und das Schreiben gehören unter dieselbe Sperre: Der Arbeiter prüft `haelt()` im `lauf()` vor der ersten Schreiboperation, und der Kern holt `in_arbeit/` nur unter `schreibsperre` nach `rueckfall/` zurück (oder er setzt vor der Verarbeitung eine Erledigt-Marke, die der Arbeiter unter der Sperre prüft – §9.11 nennt die Abschnittskennung in `stand.json`). Der Herzschlag wird je Auftrag erneuert. Dazu ein Test mit einem langsamen Planer wie oben beschrieben. · Aufwand: klein (≈ 1–2 h)

## F-02 — Der Schwärzer läuft nicht über den Dateinamen neuer Themen [hoch] (TASK-116)
**Befund.** `_thema_anlegen` bildet den Dateinamen aus `slug(op["titel"])` (`src/jarvis/core/gedaechtnis_schreiber.py:399-405`). Der Schwärzer läuft nur über den Dateiinhalt (`schreibe`, `:283`), nicht über den Namen. Nachgestellt: Ein Titel aus einem zusammengesetzten Beispielschlüssel `sk-ant-[Beispielpräfix]-…` ergibt Status `ok` und die Datei `brain/memory/themen/memory_sk-ant-[Beispielpräfix]-abcdefghijklmnopq.md`. Im Inhalt ist der Schlüssel geschwärzt, im Dateinamen stehen 30 Zeichen des Schlüssels im Klartext. Der Name steht auch im Journal (`datei`, `:244`), in `stand.json` (`:202`) und wird nach §9.13 unverschlüsselt gesichert (`sicherung.py:64`). Später gelangt er über die Themenliste in Prompts.
**Warum das trägt.** Das Kriterium 6 verlangt den „Schwärzer auf jedem Schreibweg“, und die Invarianten S6/S13 (`process/docs/06`) verbieten Geheimnisse in solchen Dateien. Der Titel stammt aus Modellhand, und genau dafür sind die Prüfungen nach §9.8 gedacht. Im Fake-Betrieb ist der Titel schon vorgeschwärzt (der Auftrag läuft durch `schwaerze_daten`). Die Schutzschicht des Schreibers selbst fehlt aber, und mit TASK-120 liefert ein Modell den Titel.
**Was ich anders machen würde.** In `_pruefe_operation` die Operation ablehnen (oder als Vorschlag ablegen), wenn `schwaerze(titel) != titel` ist. Alternativ den Slug aus dem geschwärzten Titel bilden. Dazu ein Test mit einem zusammengesetzten Schlüssel im Titel. · Aufwand: klein

## F-03 — Eine ungültige Operation bricht den ganzen Lauf ab [mittel] (TASK-116)
**Befund.** `_eine` fängt nur `MenschGewinnt` und `GrenzeUeberschritten` ab (`gedaechtnis_schreiber.py:350-360`). `_thema_anlegen` wirft ein einfaches `SchreiberFehler` („Titel ergibt keinen gültigen Namen“, „Name zu lang oder zu tief“, `:400-404`), und diese Prüfungen laufen erst nach `_pruefe_operation`. Nachgestellt mit dem Plan `[Gut, "!!!", Danach]`: Der Lauf bricht mit einer Ausnahme ab, `memory_gut.md` ist geschrieben, „Danach“ nicht. Im Arbeiter ergibt das einen Auftrag, der nie geliefert wird – und über die Frist entsteht dann der Doppelfall aus F-01.
**Warum das trägt.** Eine einzelne Operation soll abgelehnt werden („Prüfungen je Operation“), statt den Lauf halb ausgeführt abzubrechen. Mit dem Fake-Planer tritt das nicht ein (er sichert den Slug ab), ab TASK-120 schon.
**Was ich anders machen würde.** Die Namensprüfung nach `_pruefe_operation` verlegen oder in `_eine` `SchreiberFehler` als `abgelehnt` mit Journalzeile behandeln. Test mit einem Titel aus Satzzeichen. · Aufwand: klein

## F-04 — „Mensch gewinnt“ auf dem Weg von `gedaechtnis.py`: Ausnahme statt Vorschlag [mittel] (TASK-116)
**Befund.** `_pruefe_mensch` wirft bei `gesperrt: true` oder `verwaltet: mensch` immer (`gedaechtnis_schreiber.py:267-268`), auch auf dem Weg von `merke`, `aufraeumen` und `_rueckfall`. Diese Aufrufer behandeln die Ausnahme nicht. Nachgestellt mit dem Profil `gesperrt: true`: Sowohl `merke()` als auch `aufraeumen()` werfen `MenschGewinnt`, und ein Vorschlag entsteht nicht. In `aufraeumen` ist die Tagesnotiz im selben Lauf dann schon geschrieben (`gedaechtnis.py:120-123`). Die Pflege wiederholt den Vorgang, und die Abschnittsnummer ohne Wortlaut steigt bei jedem Versuch (`abschnitt_info`, „max+1“). Der Dialog wird nicht gekürzt.
**Warum das trägt.** Kriterium 9 verlangt, dass die Operation zum Vorschlag wird. Für KI-Operationen ist das erfüllt (`_eine`, `:356-357`), für die Schreibwege des Kerns nicht. Selten (die Profildatei hat normalerweise keinen Kopf), aber ein Fehlerpfad, der sich endlos wiederholt.
**Was ich anders machen würde.** `uebernehme`/`merke` fangen `MenschGewinnt` ab und legen den Text als Vorschlag in `_eingang/vorschlaege.md` ab. Test mit gesperrtem Profil. · Aufwand: klein

## F-05 — Aufbewahrung nach „Vergiss“ und „Verlauf löschen“; Erststand ohne Ablauf [mittel] (TASK-116/117, S11)
**Befund.** `verlauf_loeschen` verschiebt die Notiz nur noch in den Papierkorb (`gedaechtnis.py` Diff, `lauf.entferne`). Die Antwort lautet aber weiter „Verlauf gelöscht.“ (`orchestrator.py:215`). „Vergiss“ legt die entfernten Zeilen nach `papierkorb/<lauf>/…entfernt.txt` (`gedaechtnis_schreiber.py:324-326`). Der Erststand wird von der Bereinigung ausgenommen (`:183`, `:189`) und hält damit den gesamten Altbestand – auch später „vergessene“ Merkpunkte und gelöschte Tagesnotizen – auf unbestimmte Zeit.
**Warum das trägt.** Das entspricht „nie löschen“ (§9.12), ändert aber, was der Nutzer mit „löschen“ und „vergiss“ bekommt. Nach S11 müssen Zweck und Aufbewahrung geklärt sein. Für den Erststand nennt weder das Konzept noch das Ticket eine Frist.
**Was ich anders machen würde.** Der PO entscheidet die Aufbewahrung des Erststands und ob „Verlauf löschen“ ausdrücklich endgültig löschen darf. Die Antwort sollte sagen, was geschieht („in den Papierkorb, 30 Tage“). Nachtrag in `docs/data-model.md`. · Aufwand: klein (Entscheidung und Text)

## F-06 — Papierkorbdatei wird innerhalb eines Laufs überschrieben [niedrig] (TASK-116)
**Befund.** `entferne_zeilen` schreibt `papierkorb/<lauf>/<rel>.entfernt.txt` mit `write_text` (`:324-326`), und `entferne` verschiebt auf einen festen Zielnamen (`:308-310`). Bei einem zweiten Aufruf für dieselbe Datei im selben Lauf wird der erste Inhalt überschrieben. Heute ruft kein Weg das zweimal auf.
**Was ich anders machen würde.** Anhängen oder mit `nr` im Namen ablegen. · Aufwand: sehr klein

## F-07 — Ein abgebrochener Erststand wird nie nachgeholt [niedrig] (TASK-116)
**Befund.** `_erststand` legt den Zielordner vor dem Kopieren an und prüft danach nur `exists()` (`:167-174`). Bricht `copytree` ab, bleibt der Erststand dauerhaft unvollständig.
**Was ich anders machen würde.** In einen temporären Ordner kopieren und danach umbenennen. · Aufwand: sehr klein

## F-08 — Verweisprüfung lückenhaft [niedrig] (TASK-116)
**Befund.** `_text` sperrt nur `[[`/`]]` (`:454`). Markdown-Verweise `[x](y)` und gefälschte Blockanker (` ^f-abcdef` im Faktentext, die die Idempotenzprüfung in `:433` täuschen) sind möglich.
**Was ich anders machen würde.** `](` und `^` am Zeilenende ebenfalls ablehnen. · Aufwand: sehr klein

## F-09 — Sicherung: `memory/` und `verlauf/` ohne Sperre [niedrig] (TASK-117)
**Befund.** Nur `brain/` wird unter `schreibsperre` kopiert (`sicherung.py:64`). `memory/` (`:56-57`) und `verlauf/*.md` (`:61`) schreibt derselbe Schreiber, die Sicherung kopiert sie aber ohne Sperre. Das Kriterium ist wörtlich erfüllt, ein Stand kann aber zwischen zwei Dateien eines Laufs liegen.
**Was ich anders machen würde.** Die Sperre um die ganze Kopie legen (das dauert Millisekunden bis Sekunden). · Aufwand: sehr klein

## F-10 — Ticket und Konzept widersprechen sich bei der PO-Bestätigung der Sicherungsausnahmen [niedrig] (TASK-117)
**Befund.** Laut Kriterium 6 und den Nachweisen steht die Bestätigung des PO aus. Das Konzept führt F-10 dagegen als „ENTSCHIEDEN 2026-12-19, PO: Vorschlag angenommen … bleibt; ausnehmen“. `themen` im Kopf der Tagesnotiz bleibt stets `[]` – bei Ebene A zulässig.
**Was ich anders machen würde.** Ticket angleichen (PO-Vermerk), damit G7 nicht scheinbar offen bleibt. · Aufwand: sehr klein

## F-11 — Bei `aktiv: true` startet niemand den Arbeiter [niedrig] (TASK-119)
**Befund.** `app.py` legt bei `aktiv: true` nur den `Auftragsordner` an. Einen Start von `python -m jarvis.gk` (Unterprozess oder systemd-Einheit) gibt es nicht. Das Kriterium verlangt nur „bei `false` startet kein Arbeiter“ und ist damit erfüllt. Ohne Startweg bleibt `aktiv: true` aber wirkungslos (der Kern fällt mangels Herzschlag auf sein bisheriges Verfahren zurück).
**Was ich anders machen würde.** Den Startweg in TASK-120 oder einem eigenen Ticket festlegen. · Aufwand: klein

## Hinweis an den anderen Strang (nicht Teil dieser Prüfung)
`tests/test_verlauf.py:43` prüft weiterhin `verlauf/wortlaut/…` auf Nichtexistenz. Seit der Wortlaut unter `<wurzel>/wortlaut/` liegt (TASK-113), ist diese Zusicherung immer wahr, der Test ist also unbemerkt schwächer geworden. Bitte im Tags-Strang auf den neuen Pfad umstellen.

## Abgleich Akzeptanzkriterien (G7)
| Ticket | Kriterium | Nachweis | Ergebnis |
|---|---|---|---|
| 116 | 1 Schreibwege über den Schreiber | `test_gedaechtnis_schreibt_ueber_den_schreiber…`, `test_gedaechtnis.py` (nur Pfade der Tagesnotiz durch TASK-117 angepasst) | erfüllt |
| 116 | 2 atomar | `test_atomar_…`, `test_abbruch_beim_umbenennen…` | erfüllt |
| 116 | 3 Sperre | `test_zwei_gleichzeitige_schreiber…`, `test_lesen_braucht_keine_sperre` | erfüllt |
| 116 | 4 Vorzustand, Journal | `test_vorzustand_und_journal_nur_anhaengend`, `test_bereinigung_…` | erfüllt |
| 116 | 5 nie löschen | `test_loeschversuch_endet_im_papierkorb` u. a. | erfüllt (F-05, F-06) |
| 116 | 6 Prüfungen, Schwärzer auf jedem Weg | `test_pruefung_…`, `test_schwaerzer_laeuft_auf_jedem_schreibweg` | **nicht erfüllt** (F-02), F-03, F-08 |
| 116 | 7 Grenzen, Themen unbegrenzt | `test_grenze_gilt_fuer_operationen_nicht_fuer_neue_themen` | erfüllt (DEC-006) |
| 116 | 8 Idempotenz | `test_wiederholte_operation_wirkt_nicht_doppelt` | erfüllt |
| 116 | 9 Mensch gewinnt | zwei Tests | für KI-Operationen erfüllt, für die Wege des Kerns nicht (F-04) |
| 116 | 10 Erststand | `test_erststand_…` | erfüllt (F-07) |
| 117 | 1–9 | 15 Tests in `test_tagesnotiz.py` | erfüllt; Sichtprüfung in Obsidian offen für den PO (TASK-137) |
| 119 | 1, 3, 5–9 | `test_gk.py` | erfüllt |
| 119 | 2 genau ein Bearbeiter | `test_genau_ein_bearbeiter_je_auftrag` | **nicht erfüllt** im Frist-Fall (F-01) |
| 119 | 4 Rückfall, nichts doppelt | Rückfall-Tests | **nicht erfüllt** im Frist-Fall (F-01) |

## Vorgeschlagene Reihenfolge
1. F-01 und F-02 beheben (blockieren), jeweils mit Test.
2. F-03 und F-04 gleich mitnehmen (gleiche Stellen, klein) oder als Backlog-Tickets.
3. F-05 dem PO vorlegen.
4. F-06 bis F-11 als Backlog (Ebene B/C).

## Urteil
- TASK-116: **zurück an Umsetzung** (F-02)
- TASK-117: **bestanden** (Commit erst zusammen mit dem korrigierten TASK-116, von dem es abhängt)
- TASK-119: **zurück an Umsetzung** (F-01)

## Entscheidung (PO / Tech Lead)
| Fund | Entscheidung (umsetzen → Ticket / zurückstellen / ablehnen) | Ticket |
|---|---|---|
| F-01 | | |
| F-02 | | |
| F-03 | | |
| F-04 | | |
| F-05 | | |
| F-06 | | |
| F-07 | | |
| F-08 | | |
| F-09 | | |
| F-10 | | |
| F-11 | | |
