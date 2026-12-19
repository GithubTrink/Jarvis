---
id: TASK-115
type: TASK
title: "Stufe 1a: Antwortformat: `meta.tags`, `meta.art`; Prompt mit Tag-Vorrat; lokaler Rückfall"
level: A
parent: EPIC-110
depends_on: [TASK-114]
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-05 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-05)" }
---

## Beschreibung
- **Ziel:** Antwortformat: `meta.tags`, `meta.art`; Prompt mit Tag-Vorrat; lokaler Rückfall
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-05), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** ARCH-003 nachziehen
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [x] Schema `modell-antwort.schema.json`: `meta.tags` (Liste, 1–5, eindeutig, Zeichenketten 2–40) und `meta.art` (`frage`, `auftrag`, `gespraech`, `merken`, `rueckfrage`, `sonstiges`) sind **nicht** in `required`; Altantworten ohne beide Felder bleiben gültig (Schematests, §8.2)
- [x] Reihenfolge im Strom: `<meta>` steht hinter Sprechtext und Anzeige; der erste Satz wird nie auf Tags gewartet (Test mit Fake-Strom, Zeitpunkt „erster Satz an Sprachausgabe“ unverändert); gemessen im Spike: Zusatzlatenz −0,078 s, also nicht merklich (SPIKE-112)
- [x] Der Prompt enthält den Tag-Vorrat (TASK-114) im festen, zwischengespeicherten Teil und die Regel aus §8.2 („zuerst Stichworte aus der Liste, nur sonst neue bilden …, keine Namen, keine Zugangsdaten“); der Vorrat ändert sich nur an Abschnittsgrenzen (Test: Vorrat bleibt innerhalb des Abschnitts bytegleich)
- [x] Ergebnis aus `meta.tags` wird im Kern normalisiert und über Synonyme aufgelöst (TASK-114), die Antwortzeile im Wortlaut bekommt `tags`, `art`, `tags_quelle = modell`; neue Tags werden nur als Kandidaten gezählt (Test)
- [x] **Lokaler Rückfall (T4):** fehlen die Tags oder sind sie ungültig, entstehen sie ohne Modellaufruf aus Thema und Schlüsselwörtern der Antwort (`tags_quelle = lokal`); die Antwort wird nie verworfen und wegen Metadaten nie neu angefordert (Kosten, Latenz). Grund der Vorgabe: im Spike waren 92 % der `meta.tags` gültig (Ziel 95 %), der Rückfall ist also im Dauerbetrieb Normalfall (Test mit 8 % ungültigen Fake-Antworten: alle Wortwechsel haben danach Tags)
- [x] Kosten und Anteil: Zusatzkosten je Anfrage im Kostenprotokoll sichtbar (Spike: 0,000059 USD, 24 %); der Tag-Vorratsanteil (Tags aus dem Vorrat / alle Tags) wird im Protokoll als Zahl geführt (Spike: 69 % bei Ziel 70 %) – kein Abbruchkriterium, nur Messgröße
- [x] Antwortformat ARCH-003 und `docs/ipc-api.md` sind nachgezogen (Felder, Rückfall, Anzeige blendet Tags aus); die Anzeige und IPC übertragen keine Tags
- [x] Tests mit Fake-Modell (kein echter Modellaufruf); Regression grün, `ci/local` grün

## Nachweise
Tests in `tests/test_tags_antwort.py` (Kriterien der Reihe nach):
1. Schema: `test_schema_tags_und_art_sind_nicht_pflicht_und_altantworten_bleiben_gueltig`, `test_schema_lehnt_ungueltige_tags_ab`, `test_schema_nimmt_ein_bis_fuenf_tags_und_alle_arten`, `test_parser_verwirft_nur_die_ungueltigen_metadaten_nicht_die_antwort`
2. Reihenfolge: `test_der_erste_satz_wartet_nie_auf_die_tags` (Fake-Strom: der erste Satz ist gesprochen, bevor `<meta>` eintrifft)
3. Prompt: `test_systemtext_nennt_tags_art_und_die_regel_aus_dem_konzept`, `test_prompt_enthaelt_den_vorrat_im_festen_teil_und_nur_dann`, `test_vorrat_im_prompt_bleibt_innerhalb_des_abschnitts_bytegleich`
4. Normalisieren/Wortlaut/Kandidaten: `test_modell_tags_werden_normalisiert_aufgeloest_und_im_wortlaut_vermerkt`, `test_ohne_register_gibt_es_keine_tags_im_wortlaut`
5. Rückfall: `test_lokale_tags_aus_thema_und_schluesselwoertern`, `test_fehlende_tags_ergeben_lokale_tags_die_antwort_bleibt_und_wird_nicht_neu_angefordert`, `test_ungueltige_tags_ergeben_ebenfalls_lokale_tags_ohne_neuanforderung`, `test_nach_acht_prozent_ungueltigen_antworten_haben_alle_wortwechsel_tags` (25 Antworten, 2 ungültig = 8 %), `test_ohne_jeden_treffer_gibt_es_den_festen_notfall_tag`
6. Protokoll: `test_anfrageprotokoll_fuehrt_zusatzkosten_und_vorratsanteil`, `test_protokoll_bei_lokalem_rueckfall_nennt_die_quelle` (Feld `tags`: Quelle, Anzahl, `aus_vorrat`, `vorrat_anteil`, geschätzte `zusatz_tokens` und `zusatz_kosten_usd`; nur Zahlen)
7. Dokumentation/Anzeige: `test_die_anzeige_bekommt_keine_tags`, `test_dokumentation_nennt_tags_und_rueckfall` (`docs/ipc-api.md`, `docs/adr/ARCH-003-antwortformat-streaming.md`)
8. Regression: 1062 Tests grün (schnelle Suite ohne die noch laufenden Tickets TASK-116/117/119/127); `ci/local` beim Commit.

Umsetzung: `modell-antwort.schema.json` (`meta.tags`, `meta.art`), `AntwortParser` (ungültige Metadaten entfallen), `core/tags.py` (`lokale_tags`, `TagRegister.bereite_lokal_auf`), `core/prompt.py` (Regel, Beispiel, Vorrat im festen Teil), `Verlauf.abschnitt()`, `Orchestrator._tag_felder`, `app.py` (TagRegister, Vorrat je Abschnitt).
Hinweis: Die Zusatzkosten sind aus der Länge von `meta.tags`/`meta.art` geschätzt (keine eigene Abrechnung); der Mehrverbrauch an Eingabe-Token durch den Vorrat im festen Teil ist in den Gesamtkosten enthalten.

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 2 ergänzt (Stand `backlog`, Freigabe durch den PO steht aus).
