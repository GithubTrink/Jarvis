---
id: TASK-129
type: TASK
title: "Stufe 1a: Fehlerdeutung, Abkühlen, Tages- und Minutengrenzen, Eignungstest"
level: B
parent: EPIC-110
depends_on: [TASK-120]
sprint: null
release: "0.1.0"
status: ready
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-19 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-19)" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 3 vom PO freigegeben" }
---

## Beschreibung
- **Ziel:** Fehlerdeutung, Abkühlen, Tages- und Minutengrenzen, Eignungstest
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-19), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** SIC-21
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Zustand je Modell nach Konzept §6.4 (Unbekannt, Geeignet, Bereit, Abkühlen, Ungeeignet 24 h, Entfernt) in `~/.jarvis/gk/modelle.json`, atomar geschrieben, überlebt Neustart (Test je Übergang mit Fake-Uhr, auch Neustart zwischen zwei Zuständen)
- [ ] Fehlerdeutung nach Konzept §6.5, je Zeile ein Test: 400 → Modell 24 h ungeeignet, nächstes Modell; 401 → **alle** freien Aufrufe bis Neustart oder Schlüsselwechsel angehalten, einmalige Meldung an die Anzeige, Rückfall; 402 → Zugang bis zum nächsten Tag (UTC) pausiert; 404 → Modell entfernt, Katalog neu laden; 429 → Wartezeit aus der Antwort (`Retry-After`), sonst 1 → 5 → 30 min, nächstes Modell, drei Modelle nacheinander → Zugang 15 min pausiert; 408/5xx/Zeitlimit wie 429 ohne Kontopause; Fehlerblock im Datenstrom wie 5xx; Namensauflösung/keine Verbindung → alle Aufrufe pausiert, erneut nach 1 → 5 → 15 min; leere, unlesbare oder planwidrige Antwort → einmal neu anfordern, dann nächstes Modell, dreimal → ungeeignet
- [ ] Zähler: je Minute und je Tag in `~/.jarvis/gk/zaehler.json`, **vor** dem Aufruf geprüft; `anfragen_je_tag` (Vorgabe 40, enthält Proben) ist die harte Obergrenze, beim Erreichen ruht der freie Zugang bis zum nächsten Tag (UTC), `anfragen_je_minute` (Vorgabe 6) verzögert statt zu verwerfen; `laeufe_je_tag` (30) und `operationen_je_lauf` (20) werden durchgesetzt; **kein** Zähler für neue Themen (Tests mit Fake-Uhr: Minutenfenster, Tagesumbruch, Neustart mitten am Tag, Zähler nicht rücksetzbar durch Neustart)
- [ ] Eignungstest: einmal je Modellkennung ein Aufruf mit **synthetischen** Beispieldaten (fest im Paket, nachweislich ohne private Daten), der einen gültigen Plan nach Schema liefern muss; Ergebnis wird gemerkt, ungeeignete Modelle werden 24 h nicht benutzt; zählt zum Tageszähler (Tests: bestanden, durchgefallen, Ergebnis wiederverwendet; Prüfung, dass die Beispieldaten keine Zeichenfolgen aus dem Nutzerbestand enthalten)
- [ ] Probe sparsam: eine eigene Verfügbarkeitsprobe nur, wenn der letzte Erfolg älter als `probe_gueltig_h` ist; sonst ist der echte Aufruf die Probe (Test)
- [ ] Aufträge werden gebündelt: mehrere Abschnitte desselben Tages gehen in **einen** Aufruf, wenn das Kontextlimit des Modells es erlaubt (Test: drei Abschnitte → ein Aufruf); Vorrang bei knappem Kontingent wie in TASK-124
- [ ] Bei jedem Ausfall (alle Modelle gesperrt, Zugang pausiert, Zähler erschöpft) erhält der Kern ein „kein Plan“ und greift auf das bisherige Verfahren zurück; es entsteht weder eine Endlosschleife noch ein Dauerfeuer auf den Dienst (Test: 100 Aufträge bei pausiertem Zugang → 0 Netzaufrufe)
- [ ] Anforderung SIC-21 ist in `docs/requirements.md` mit Prüfung und Nachweis verknüpft
- [ ] Tests mit Fake-Transport und Fake-Uhr, kein echter Netzaufruf; gesamte Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 3 ergänzt (Freigabe durch den PO am 2026-12-19, Stand `ready`).
