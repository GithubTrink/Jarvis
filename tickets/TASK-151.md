---
id: TASK-151
type: TASK
title: "Stufe 1a: Härtung Prozessaufsicht Gedächtnis-Dienst (F-02..F-06 TASK-133, SEC-F-32..35 des Audits)"
level: C
parent: EPIC-181
depends_on: []
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde 2026-12-20 (Kritiker, Security-Audit)"
  summary: "docs/reviews/REVIEW-2026-12-20-task-133-145.md F-02..F-07; docs/reviews/SECURITY-2026-12-20-task-133.md SEC-F-32..35 (Nummern des Audits)"
history:
  - { ts: 2026-12-20T02:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Härtung Prozessaufsicht Gedächtnis-Dienst (F-02..F-06 TASK-133, SEC-F-32..35 des Audits)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-task-133-145.md F-02..F-07; docs/reviews/SECURITY-2026-12-20-task-133.md SEC-F-32..35 (Nummern des Audits)
- Hinweis: Die Nummern SEC-F-30..35 sind im Bericht SECURITY-2026-12-20-task-133.md neu vergeben; maßgeblich ist der Berichtsname.
- Abgrenzung: Startweg, Aufsicht, Unit; kein neues Verhalten für den Nutzer.

## Akzeptanzkriterien
- [ ] Instanzsperre wird direkt nach `vorbereiten()` geprüft, vor dem Lesen des Schlüssels (F-02)
- [ ] Aufsicht: Pausen genau, Meldung bei fehlgeschlagenem Neustart, kein Neustart nach Exit 0/2, Arbeiter beendet sich, wenn der Kern stirbt (F-03, F-04, SEC-F-33)
- [ ] Ist `gk/` eine Verknüpfung, meldet die Startprüfung `unsicher` (SEC-F-32)
- [ ] Unit: `ProtectHome=read-only`, `RestrictAddressFamilies`, `MemoryMax`, `InaccessiblePaths` für Schlüsseldateien (SEC-F-34); Arbeiter startet mit `-P` und festem `cwd` (SEC-F-35)
- [ ] Doppelter Vorschlag aus `profil_ergaenzen` wird entdoppelt (F-05); der Test zu `MERKEN:` prüft das direkte Schreiben ins Profil (F-06)
- [ ] `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-20: angelegt (Entwurf der Kriterien, Freigabe durch den PO steht aus).
- 2026-12-20: Aus dem Nachtest F-01 (niedrig, `docs/reviews/REVIEW-2026-12-20-task-133-145.md` N-01..N-04): N-01 Folge „Warnung/unbekannter Schlüssel ergibt unsicher, freier Zugang bleibt aus“ in ARCH-007 und `docs/gedaechtnis-dienst.md` festhalten; N-02 bei verworfener Nutzerdatei auch bei `aktiv: false` einmal einen Hinweis; N-03 Tests für normalen Start mit Konfigurationswarnung und `KonfigFehler` ohne `--pruefe`; N-04 Schlüsselnamen aus der Nutzerdatei vor der Ausgabe schwärzen (`sk-or-v1-…` erschien in der Probe vollständig).
