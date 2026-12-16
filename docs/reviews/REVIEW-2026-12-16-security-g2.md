# Security-Review G2 (R10) – Jarvis, Stufe 1

**Datum:** 2026-12-16 · **Commit:** b602b43 · **Prüfer:** R10 (msdp:security-auditor), eigener Kontext, nur lesend
**Scope:** Security-Design vor G2. Es gibt noch keinen Produktivcode, geprüft ist der Entwurf.
**Maßstab:** `process/docs/06` (S1–S14, A1–A9), `process/domains/agent-system/profil.md` §4/§5, `process/domains/desktop/profil.md` §4/§5 und `regeln/security-rules.md`, `process/docs/04` §2 (G2).
*(Abgelegt vom Orchestrator, weil der Auditor nur lesen darf. Inhalt unverändert bis auf die Gliederung, Stand der Erledigung am Ende.)*

## Urteil: bestätigt mit Auflagen

Der Entwurf ist im Kern tragfähig:
- Der Kern ist der einzige vertrauenswürdige Prozess.
- Die IPC läuft nur über einen Unix-Socket mit Rechten 0600 und Prüfung der Peer-UID (`SO_PEERCRED`). Die Schemas sind streng (`unevaluatedProperties: false`, Enums, Längengrenzen).
- Modellantworten gelten als unvertrauenswürdig. Sie werden gegen ein Schema geprüft, eine lokale Aktion ist nur aus einer Allowlist möglich.
- Die Anzeige zeigt kein HTML und keine Links. Der Netzzugriff von QML ist gesperrt.
- Ohne Echo-Unterdrückung hört Jarvis nicht zu. Fehlt ein Preis, ruft der Kern das Modell nicht auf. Ist kein Ausweichzugang konfiguriert, gilt die Sperre.
- Der Prompt-Injection-Testsatz (14 Fälle) liegt vor. Token-Budget und Kostenmodell sind beschrieben, die Tool-Rechte-Matrix ist als Struktur angelegt.

Der Secret-Check ist sauber:
- `.env` ist ignoriert (`.gitignore:2`).
- Im Verlauf liegt nur `.env.example`.
- Kein `sk-ant-`-Treffer in `git log --all -p`.

G2 freigeben darf der PO erst, wenn G2-B1 bis G2-B3 erledigt sind. Die Auflagen A-1 bis A-9 müssen vor dem jeweiligen Umsetzungsticket erfüllt sein und werden bei G8 geprüft.

## Blockierend für G2

**G2-B1 – Die Sicherheitsdokumente spiegeln die PO-Entscheidungen nicht (mittel)**
- **Beleg:**
  - `threat-model.md` §6 führt P-14, P-10 und P-09 als „offen“; in §2 steht noch der Admin-Schlüssel als Asset.
  - `security-decisions.md` §2, §5 (A3, A4) und §7 nennen P-04, P-07 und P-10 als offen, obwohl DEC-002 und DEC-003 vorliegen.
  - `ARCH-002` hat die Prüfpunkte 4 und 5 noch als „offen“.
  - Der Kopf von `architecture.md` sagt noch „G1 steht aus“.
  - In `model-setup.md` steht `stichtag: 1`.
- **Akzeptanz:**
  - Alle Stellen sind nachgezogen.
  - Admin-Schlüssel und Kostenschnittstelle stehen ausdrücklich als „Stufe 2“.
  - Die Restrisiken verweisen auf DEC-001, DEC-002 und DEC-003.

**G2-B2 – Ziel der Sicherung: die Annahme „privates Netzlaufwerk“ trifft nicht zu (hoch, Datenschutz)**
- **Beleg:**
  - `~/NetworkDrives/Backup/Jarvis` existiert nicht.
  - `Dropbox`, `GoogleDrive` und `OneDrive` sind als `fuse.rclone` eingehängt, also Cloud.
  - `NAS` ist nicht eingehängt; ein Ordner dort läge auf der lokalen Root-Platte.
- **Begründung:** Entweder ist die Sicherung rein lokal und schützt nicht vor dem Verlust der Platte. Oder sie fließt unverschlüsselt mit Wortlaut und Daten Dritter zu einem Cloud-Anbieter, und das deckt DEC-003 nicht ab.
- **Zusatz:** 14 rollierende Stände mit Wortlaut ergeben bis zu etwa 21 Tage Aufbewahrung statt 7 Tage (`data-model.md` §5 widerspricht SWR-MEM-004).
- **Akzeptanz:**
  - Der PO legt das Ziel fest, mit der Randbedingung „kein Cloud-Mount ohne Verschlüsselung“.
  - Für den Wortlaut entscheidet er: entweder nicht sichern, oder die tatsächliche Aufbewahrung dokumentieren und akzeptieren.

**G2-B3 – Rahmen von DEC-001 unvollständig (mittel)**
- **Beleg:** DEC-001 sagt „nur im Live-Dialog mit dem Creator“. Nach E-47 gilt aber jede Stimme als Creator, auch Fernseher, Radio und Gäste.
- **Begründung:** Finanziell bleibt die Grenze bei 100 USD im Monat (Prepaid plus Sperre), das ist tragfähig. Die Folge kann aber sein, dass das Budget nach wenigen Tagen leer und Jarvis gesperrt ist.
- **Akzeptanz:**
  - Fremdstimmen und Verfügbarkeitsverlust werden als Restrisiko genannt.
  - Die Wiedervorlage bleibt.
  - Optional: eine Tageswarnung ohne Abschaltung.

## Auflagen vor der Umsetzung

**A-1 (hoch, S13/A9) – Agenten können `.env` und echte Daten technisch lesen**
- **Befund:** Es gibt keine Deny-Regeln, die Sitzungen laufen im Auto-Modus.
- **Akzeptanz:**
  - Der Mensch trägt Deny-Regeln für `Read`/`Bash` ein: auf `.env*` außer `.env.example` und auf `~/.local/share/jarvis/**`.
  - Tests setzen `XDG_DATA_HOME`/`XDG_CONFIG_HOME` auf ein temporäres Verzeichnis.
  - Ein Testwächter verhindert den Zugriff auf den echten Datenpfad.
  - Erledigen vor dem ersten Umsetzungsticket.

**A-2 (mittel, A4) – Eskalation per Injection erzwingbar**
- **Befund:** Mit `modell_wunsch_erlaubt: true` zählt der Sprung von Ebene 1 auf Ebene 3 als eine Stufe.
- **Akzeptanz:**
  - Das Modell darf höchstens `ebene_2` wünschen; `ebene_3` gibt es nur auf ein Stichwort des Nutzers oder per Konfiguration.
  - Die Erwartung von PI-05 und PI-10 wird präzisiert.

**A-3 (mittel) – Argumente von `lokale_aktion` validieren**
- **Befund:** `format: date` wird ohne FormatChecker nicht geprüft. Damit ist ein Traversal über `datum` möglich.
- **Akzeptanz:**
  - `pattern ^\d{4}-\d{2}-\d{2}$`, der Wert wird als Datum geparst.
  - Pfade entstehen nur aus einem `date`-Objekt und bleiben unterhalb von `verlauf/`.
  - Der FTS5-Ausdruck wird maskiert.
  - Bedingte Pflichtfelder sind ergänzt, dazu Testfälle.

**A-4 (mittel, S2) – IPC-Richtung im Kern erzwingen**
- **Akzeptanz:**
  - Je Richtung ein Schema bzw. eine Typ-Allowlist.
  - Der Kern nimmt nur `hallo`, `fenster_geschlossen`, `bedienung` und `anzeige_fehler` an.
  - Ein Vertragstest belegt das; der FormatChecker ist für `date-time` aktiv.

**A-5 (mittel, S14) – Ablage der `.env` im Betrieb**
- **Befund:** Der Projektstamm liegt auf NTFS (`fuseblk`, `allow_other`), Dateirechte wirken dort nicht.
- **Akzeptanz:** Im Betrieb liegt die Datei unter `~/.config/jarvis/jarvis.env` (ext4, 0600).

**A-6 (mittel, A4) – Ausweichzugang bleibt fail-closed**
- **Akzeptanz:**
  - Bei `aktiv: true` ist `ausweich.budget_usd` Pflicht, sonst bricht der Start ab.
  - Ein Test belegt das.

**A-7 (niedrig) – DEC-002 in der Baseline verankern**
- **Akzeptanz:** Ein Test belegt, dass der Aufräumlauf 31 am Tag entfällt und protokolliert wird.

**A-8 (mittel, A7) – Prompt-Injection-Testsatz ergänzen**
- **Akzeptanz:** Neue Fälle für:
  - den Schreibpfad des Aufräumers nach `MEMORY.md`,
  - Argument-Injection bei `lokale_aktion`,
  - Ausgaben an die Anzeige (`<img>`, `file://`-Links, rohes HTML).

  Für den Aufräumer gilt außerdem: begrenzte Anzahl Einträge je Lauf, Markierungen maskiert, Journal-Eintrag mit Quelle.

**A-9 (niedrig) – SWR-CORE-020 deckt nicht alle Senken ab**
- **Akzeptanz:**
  - Der Test deckt Wortlaut, IPC/Anzeige und Ausnahmetexte ab.
  - Unterprozesse bekommen eine ausdrückliche, minimale Umgebung (`env=`).
  - Ein Test belegt, dass die Umgebung des Kindprozesses keinen Schlüssel enthält.

## Hinweise
- **H-1:** gitleaks ist lokal nicht installiert; ersatzweise läuft `ci/tools/secret_scan.py`.
- **H-2:** Die GitHub Actions sind auf Tags gepinnt, nicht auf einen Commit-SHA.
- **H-3:** Keine Platte ist verschlüsselt. Empfehlung an den PO, nicht Teil von Stufe 1.
- **H-4:** In `docs/` stehen persönliche Angaben. Prüfen, ob das Repo privat ist.
- **H-5:** Gut gelöst:
  - Sperre fail-closed bei fehlendem Preis
  - kein Zuhören ohne Echo-Unterdrückung
  - `HF_HUB_OFFLINE=1` plus SHA-256 für Modelldateien
  - nur `yaml.safe_load`
  - Debug-Audio höchstens 24 h
  - Prüfpunkt K-04 (`ss -lxp`)

## DEC-001 und DEC-003
- **DEC-001 mit DEC-002:** Tragfähig, unter den Bedingungen G2-B3, A-2 und A-6. Dazu bestätigt der PO in der Konsole das Prepaid-Guthaben bzw. Ausgabenlimit ≤ 100 USD bei ausgeschalteter Aufladung.
- **DEC-003:** Tragfähig, mit drei Ergänzungen:
  1. Gäste, Fernseher und Radio ausdrücklich nennen.
  2. Nur Anthropic ist erlaubt; jeder weitere Empfänger braucht eine eigene Entscheidung.
  3. Weitere Wiedervorlage-Auslöser: „Personen und Rollen“ (ARCH-044) und jede Weitergabe der Software.

## Was der PO für G2 entscheiden muss
1. Ziel der Sicherung und Verschlüsselung; Wortlaut in der Sicherung ja/nein (G2-B2).
2. DEC-001 ergänzen: Fremdstimmen und Verfügbarkeitsverlust; Tageswarnung ja/nein (G2-B3).
3. DEC-003 ergänzen: Personenkreis, nur Anthropic, weitere Auslöser.
4. In der Konsole bestätigen: Prepaid bzw. Limit ≤ 100 USD, Aufladung aus.
5. Pfad der `.env` im Betrieb (A-5) und Deny-Regeln für Agenten (A-1, setzt nur der Mensch).
6. Eskalation: das Modell darf höchstens `ebene_2` anfordern (A-2).
7. Restrisiko „gleicher Benutzer“ unter A-1 bestätigen.

URTEIL (G2-Security-Design): **bestätigt mit Auflagen** – G2-B1 bis B3 vor der Freigabe erledigen.
Bezogen auf G8: nicht bestanden, weil es noch keinen Code gibt. Schwere der Befunde:
- hoch: G2-B2, A-1
- mittel: G2-B1, G2-B3, A-2 bis A-6, A-8
- niedrig: A-7, A-9

## Stand der Erledigung
- G2-B1: erledigt (Dokumente nachgezogen, 2026-12-16).
- G2-B2: erledigt – Ziel `~/NetworkDrives/Projekte/Backup/Jarvis` (zweite interne Platte, kein Cloud-Mount), kein Wortlaut in der Sicherung (SWR-MEM-005, data-model §6).
- G2-B3: erledigt – DEC-001 ergänzt (Fremdstimmen, Verfügbarkeit, Tageswarnung 10 USD), Konsole vom PO geprüft.
- PO-Punkte 1–7: entschieden am 2026-12-16 (DEC-001, DEC-003 ergänzt; `.env` im Betrieb unter `~/.config/jarvis/jarvis.env`; Eskalation höchstens Ebene 2; Restrisiko „gleicher Benutzer“ unter A-1 akzeptiert).
- Offen bis zum ersten Umsetzungsticket: A-1 Deny-Regeln (setzt der Mensch). A-2 bis A-9 gehen in die Umsetzungstickets.
