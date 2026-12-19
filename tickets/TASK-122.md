---
id: TASK-122
type: TASK
title: "Stufe 1a: `MEMORY.md` als erzeugte Themenliste; getrennte Prompt-Budgets"
level: B
parent: EPIC-110
depends_on: [TASK-121]
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-12 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-12)" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 3 vom PO freigegeben" }
---

## Beschreibung
- **Ziel:** `MEMORY.md` als erzeugte Themenliste; getrennte Prompt-Budgets
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-12), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** löst das heutige Abschneiden des Profils
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [x] `MEMORY.md` hat Kopfdaten (`typ: hub`, `verwaltet: jarvis`, `aktualisiert`, `schema: 1`) und die Abschnitte `## Themen`, `## Immer wichtig`, `## Notizen` (Konzept §9.5); `## Themen` wird vom Schreiber aus den Kopfdaten der Themendateien erzeugt (Titel + `kurz`, nur Status `aktiv`, zwei Ebenen), nie frei vom Modell geschrieben (Test: Themenliste stimmt mit den Dateien überein, Reihenfolge stabil)
- [x] Bereiche des Menschen bleiben unberührt: `## Immer wichtig` (höchstens 10 Zeilen) und `## Notizen` werden beim Erzeugen nicht verändert; hat der Mensch `## Themen` von Hand geändert, gilt „Mensch gewinnt“ (Vorschlag in `_eingang/`, Datei bleibt) (Tests)
- [x] Bestandsdatei: eine vorhandene freie `MEMORY.md` (heutige Form mit Merkpunkten) geht nicht verloren; ihr Inhalt wird beim ersten Erzeugen nach `## Notizen` übernommen, der Vorzustand liegt in `.gk/versionen/` (Migrationstest mit Beispieldatei)
- [x] Erzeugen ist idempotent und schreibt nur bei Änderung (gleicher Stand → keine neue Version, keine Journalzeile); die Datei entsteht über den Schreiber (atomar, Sperre, Journal)
- [x] Getrennte Prompt-Budgets (Konzept §9.6): `MEMORY.md` 1500 Zeichen, Profil 1500, Themenauszug 1000, Summe ≤ `kontext_max_zeichen` (4000, bleibt Obergrenze); Kürzen nie mitten in der Zeile, bei `MEMORY.md` erst die Beschreibungen, dann die zweite Ebene; beim Profil Kürzung am Ende mit Vermerk; `Gedaechtnis.kontext()` liefert die Bausteine getrennt gekennzeichnet (Tests mit übergroßen Dateien; ein langes Profil verdrängt die Themenliste nicht mehr und umgekehrt)
- [x] Der feste Teil des Prompts (Themenliste + Profil) ist bei unverändertem Gedächtnis byte-gleich, damit der Zwischenspeicher gilt (Test); der Themenauszug steht im veränderlichen Teil
- [x] Ohne Themendateien verhält sich der Prompt wie heute (Regression der bestehenden Gedächtnis- und Prompt-Tests)
- [x] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün

## Nachweise
Tests in `tests/test_themenliste.py` (Kriterien der Reihe nach):
1. Aufbau: `test_hub_hat_kopfdaten_abschnitte_und_themenliste_aus_den_dateien`, `test_nur_aktive_themen_stehen_in_der_liste`, `test_reihenfolge_ist_stabil_bei_wiederholtem_erzeugen`
2. Menschenbereiche: `test_immer_wichtig_und_notizen_bleiben_beim_erzeugen_unveraendert`, `test_handaenderung_an_der_themenliste_gilt_mensch_gewinnt`, `test_gesperrter_hub_wird_nicht_geschrieben`
3. Bestand: `test_bestehende_freie_memory_md_wandert_nach_notizen_und_der_vorzustand_bleibt`
4. Idempotent/Schreiber: `test_zweites_erzeugen_bei_gleichem_stand_schreibt_nichts`, `test_hub_entsteht_ueber_den_schreiber_mit_journal`, `test_der_arbeiter_aktualisiert_den_hub_nach_einem_plan`
5. Budgets: `test_themenliste_wird_auf_das_budget_gekuerzt_beschreibungen_zuerst_dann_die_zweite_ebene`, `test_kleine_liste_bleibt_vollstaendig`, `test_langes_profil_verdraengt_die_themenliste_nicht_und_umgekehrt`, `test_summe_der_bausteine_bleibt_unter_kontext_max_zeichen`, `test_kuerzen_schneidet_nie_mitten_in_der_zeile`
5a. Korrektur nach Review (F-01, F-05, F-06; Bericht `docs/reviews/REVIEW-2026-12-19-gedaechtnis-121-124.md`): `kuerze_hub()` in `core/themen.py` kürzt `MEMORY.md` im Prompt nach der Reihenfolge Beschreibungen, zweite Ebene, Themen von hinten, und kürzt `## Immer wichtig`/`## Notizen` erst zuletzt am Ende mit Vermerk; `kuerze()` hält das Budget einschließlich Vermerk exakt ein. Tests: `test_viele_themen_verdraengen_immer_wichtig_und_notizen_nicht_aus_dem_prompt`, `test_zu_grosse_notizen_werden_zuletzt_am_ende_gekuerzt_die_themenliste_bleibt`, `test_kuerze_hub_kuerzt_beschreibungen_vor_der_zweiten_ebene`, `test_kuerze_haelt_das_budget_exakt_ein_auch_mit_vermerk`, `test_kuerze_schneidet_eine_einzelne_lange_zeile_am_wortende_und_haelt_das_budget`, `test_kuerze_laesst_kurzen_text_unveraendert`; die Budgetprüfungen in `test_langes_profil_verdraengt_die_themenliste_nicht_und_umgekehrt` gelten ohne Toleranz. Der 500-Themen-Test in `tests/test_themenabruf.py` trägt jetzt den Marker `zeit`.
5b. Korrektur Z-01 (zweiter Durchgang): `kuerze_hub()` kürzt nach fester Rangfolge und findet die Abschnitte nach ihrem Namen (`## Themen`, `## Immer wichtig`, übrige als Notizen), nicht nach Position: (1) Überschriften und Immer wichtig (nur eine überlange Zeile wird auf ein Drittel des Budgets gekürzt), (2) Namen der ersten Ebene, (3) Notizen und übrige Abschnitte, (4) Beschreibungen und zweite Ebene. Die Themenzahl ist monoton und fällt nicht auf 0, solange alle Namen passen; die Erkennung hängt nicht mehr am Zeichen „–“; `kuerze()` liefert bei zu wenig Platz kein Bruchstück des Vermerks. Tests (zuerst rot): `test_themenzahl_faellt_mit_wachsenden_notizen_nie_ab_und_nie_auf_null[30|40]`, `test_titel_mit_gedankenstrich_verdraengt_die_themenliste_nicht`, `test_abschnitte_werden_nach_namen_gefunden_auch_bei_vertauschter_reihenfolge_und_anderem_titel`, `test_sehr_kleines_budget_liefert_kein_bruchstueck_des_vermerks`, `test_lange_zeile_ohne_leerzeichen_in_immer_wichtig_wird_gekuerzt_und_nicht_verworfen`.
6. Fester Teil: `test_fester_teil_ist_bei_unveraendertem_gedaechtnis_byte_gleich`
7. Regression ohne Themendateien: `tests/test_gedaechtnis.py` und `tests/test_prompt.py` unverändert grün, außer zwei Zeilen (siehe Abweichung); `test_ohne_themendateien_und_ohne_hub_gibt_es_keinen_block`
8. Regression (ohne die noch laufende Datei `tests/test_freier_zugang.py` aus Strang A): 1222 Tests grün, ruff sauber für die geänderten Dateien.

Umsetzung: neues Modul `core/themen.py` (Kopfdaten lesen, `Themenverzeichnis` mit Cache, `themenliste`, `schreibe_hub`), `core/gedaechtnis.py` (`kontext()` mit getrennten Bausteinen und `budgets()`, `hub_aktualisieren()`, `kuerze()`), `core/prompt.py` (Gedächtnis im festen Teil, Feld `Eingabe.themenauszug` für den variablen Teil), `gk/arbeiter.py` (Themenliste nach jedem Plan), `core/gedaechtnis_schreiber.py` (`Lauf.sichere`).
Abweichung/Hinweis: Das Gedächtnis stand bisher im variablen Teil des Prompts. Das Kriterium verlangt es im festen (zwischengespeicherten) Teil; deshalb prüfen zwei bestehende Assertions in `tests/test_gedaechtnis.py` (Zeilen 62–63 und 98) jetzt `prompt.fest` statt `prompt.variabel` (gleiche Inhaltsprüfung, nur der Ort). Der Hub liegt unter `brain/memory/MEMORY.md` (Vault); `kontext()` fällt auf die frühere `memory/MEMORY.md` zurück, solange kein Hub erzeugt wurde. Das Profil bleibt unter `memory/users/` (eine Verlagerung ins Vault hat kein Ticket). Die Grenze „höchstens 10 Zeilen“ unter `## Immer wichtig` wird nicht erzwungen (Bereich des Menschen; im Prompt gilt das Budget).

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 3 ergänzt (Freigabe durch den PO am 2026-12-19, Stand `ready`).
