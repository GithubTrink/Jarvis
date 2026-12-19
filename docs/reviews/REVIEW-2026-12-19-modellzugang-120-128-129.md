# Kritische Bestandsaufnahme – Freier Modellzugang (TASK-120, TASK-129, TASK-128)

> Kritiker-Review in frischem Kontext (`process/rollen/generalist-stufe-s.md`, `r7-reviewer.md`). Ticket-Prüfung = Gate G4 und Abnahme G7.

Stand 2026-12-19 · Prüfer: Kritiker (Sub-Agent, frischer Kontext) · Commit: f2e59a2 + uncommittete Änderungen im Arbeitsbaum
Quellen: `tickets/TASK-120.md`, `TASK-129.md`, `TASK-128.md` (Beschreibung, Akzeptanzkriterien, Nachweise); `docs/discovery/stufe-1a-konzept.md` §6.4–6.7; `docs/decisions/DEC-006-stufe-1a.md`; `docs/third-party.md`; `process/docs/06_Security_Invarianten.md`; Code `src/jarvis/model/{openai_adapter,http,port}.py`, `src/jarvis/gk/{zugang,katalog,auswahl,planer,zustand,zaehler,eignung,datenklassen,protokoll,schluessel,__main__}.py`, `src/jarvis/core/gk_start.py`, `src/jarvis/app.py`, `src/jarvis/config/{laden,schema}.py`, `src/jarvis/sec/{schwaerzung,umgebung}.py`; Tests `tests/test_freier_zugang.py`, `test_zugang_zustand.py`, `test_datenklassen.py`
Anlass: Abschluss Welle 3, Strang A
Auftrag: Ticket-Prüfung TASK-120, TASK-129, TASK-128 = Gate mit URTEIL (`docs/04` §1)
Bewusst nicht geprüft: Strang B (TASK-121..124) im selben Arbeitsbaum, außer wo er die drei Tickets berührt; `ci/local --voll`/pip-audit (braucht Netz); Gerätetest (PO).

Eigene Läufe: die drei Testdateien 177 bestanden; schnelle Suite 1500 bestanden; `ci/local` grün (1452 bestanden); `ruff` sauber. Zusätzlich zwei Messläufe mit dem Fake-Dienst der Tests (nur Lesen, temporäre Wurzel) zu F-01, F-02 und F-04.

Akzeptanzkriterien unverändert gegenüber dem Stand `ready` (Commit f2e59a2), nur abgehakt. Reihenfolge im Aktivitätsprotokoll: ready → gestartet → „Test zuerst“ je Ticket, kein `AUTO-`Eintrag nötig.

## Zusammenfassung in 60 Sekunden
Das Gerüst trägt: Adapter, Katalog als Fremdinhalt (5 MB, enges Kennungsmuster, nur fünf Felder, auch beim Neuladen geprüft), Filter „frei“ (Preis schlägt Name), Auswahl mit Klebe-Regel, harte Zähler vor dem Aufruf, Schwärzer vor jedem Netzaufruf, Kindprozess mit minimaler Umgebung ohne jeden Schlüssel. Die Tests laufen mit `MockTransport` ohne Netz und sind überwiegend aussagekräftig.
Drei Mängel verhindern die Abnahme: (1) Eine kurze Pause des Zugangs (offline, 429-Serie) verbraucht das ganze Tageskontingent an Läufen. Danach ruht der freie Zugang bis zum nächsten UTC-Tag, und alles läuft über den Rückfall (Haiku, kostet). (2) Das Anfragenprotokoll (SIC-17) trägt beim ersten echten Aufruf jedes Modells (nach dem Eignungstest) und bei jedem Modellwechsel leere Datenklassen ein, obwohl K2/K4 gesendet werden. (3) `httpx2` statt der freigegebenen `httpx`: Das Kriterium ist so nicht erfüllt, und der PO hat die Abweichung nicht vermerkt.

## F-01 — Pause des Zugangs verbraucht das Tageskontingent an Läufen [hoch] (TASK-129)
**Befund.** `ModellPlaner.__call__`/`_buendel` buchen den Lauf (`_lauf()` → `FreierZugang.neuer_lauf` → `Zaehler.buche_lauf`) **bevor** der Zugang prüft, ob er überhaupt darf (`src/jarvis/gk/planer.py:182-184, 201, 250`; `src/jarvis/gk/zugang.py:102-105` gegenüber `:165-166`). Messlauf: Zugang 1 min offline-pausiert, 40 Aufträge → `laeufe` = 30 (Grenze). Nach Ende der Pause liefert der nächste Auftrag `None` ohne einen Chat-Aufruf. Gleiches gilt bei fehlendem Katalog (`zugang.py:167-170`) und bei 401.
**Szenario.** WLAN fällt beim Aufwachen des Laptops für eine Minute aus, der Arbeiter arbeitet seinen Rückstand ab. Alle Läufe des Tages sind weg, und der Zugang setzt nicht „nach 1 → 5 → 15 min“ wieder ein (Konzept §6.5, AC 2). Jeder weitere Auftrag des Tages geht in den Rückfall auf das kostenpflichtige Verfahren. `test_100_auftraege_bei_pausiertem_zugang_machen_keinen_netzaufruf` prüft nur 0 Netzaufrufe und deckt das nicht auf.
**Was ich anders machen würde.** Vor dem Buchen fragen, ob der Zugang bereit ist (Pause, 401, Tagesgrenze, Katalog), oder den Lauf erst beim ersten tatsächlichen Netzaufruf buchen. Test: Pause → Pausenende → Auftrag wird mit Modell geplant. · Aufwand: klein

## F-02 — Anfragenprotokoll nennt nach Eignungstest und Modellwechsel falsche Datenklassen und Auftragsart [hoch] (TASK-128)
**Befund.** `_rufe` verbraucht die mit `markiere` gesetzten Metadaten beim **ersten** Netzaufruf, auch beim Eignungstest mit eigener Art/Klasse (`src/jarvis/gk/zugang.py:213-215`). Der danach folgende echte Aufruf und jeder Aufruf am nächsten Modell (`:172-193`) werden als `art: abschnitt, klassen: []` protokolliert. Messlauf: Eignung `["K0"]` ok, danach echter Aufruf mit Zusammenfassung und Merkpunkten → `"klassen": []`. Beim Wechsel nach 503: erstes Modell `["K2","K4"]`, zweites Modell `[]`. Auftragsart `themenpflege` wird in diesen Fällen zu `abschnitt`.
**Szenario.** Genau beim ersten Kontakt eines neuen freien Modells mit privaten Daten sagt das Protokoll „keine Datenklassen“. AC 4 („Datenklassen im Prompt“) ist damit nicht verlässlich erfüllt. SIC-17 verliert seinen Nachweis. Die Tests prüfen Felder und Inhaltsfreiheit, nicht die Klassen nach Eignung oder Wechsel.
**Was ich anders machen würde.** Art und Klassen als Parameter von `frage` durchreichen (statt Zustandsfeld) oder erst nach dem echten Aufruf zurücksetzen. Test: Eignung + echter Aufruf und 503 → zweites Modell, beide Zeilen mit `K2,K4`. · Aufwand: klein

## F-03 — `httpx2` statt `httpx` ohne Vermerk des PO [hoch] (TASK-120, AC 10)
**Befund.** `pyproject.toml` legt `httpx2>=2.18,<3` fest. Das Kriterium und DEC-006 Punkt 4 nennen `httpx`. `docs/third-party.md:17,19` führt weiter `httpx`. `src/jarvis/model/http.py:9-12` fällt ohne `httpx2` still auf `httpx` zurück (`pragma: no cover`, ungetestet). Das System-`python3` hat `httpx 0.28.1` und kein `httpx2`.
**Bewertung der Abweichung.** Technisch vertretbar: `httpx2` 2.18.1 ist die Bibliothek, die `anthropic` 2.22 tatsächlich mitbringt. Sie ist in `ci/requirements-ci.txt` mit Hashes festgeschrieben und läuft durch pip-audit (S4 gewahrt). Formal aber ist das eine andere PyPI-Distribution als die freigegebene. Eine neue Abhängigkeit entscheidet der Mensch, und der Umsetzer hat die Messlatte damit selbst verschoben. Der Rückfall-Import erzeugt zwei Laufzeitpfade mit unterschiedlichen Bibliotheksversionen. Es reicht nicht, dass die Abweichung im Ticket transparent genannt ist.
**Was ich anders machen würde.** Der PO vermerkt im Ticket bzw. als Nachtrag zu DEC-006, dass `httpx2` die Freigabe erfüllt. `third-party.md` nachziehen und den Rückfall auf `httpx` entfernen (fehlt `httpx2`, ist das ein Installationsfehler). Ohne diesen Vermerk: auf `httpx` umstellen. · Aufwand: klein

## F-04 — Planer prüft `schema: 1` und die Operationen nicht; planwidrige Pläne gelten als gültig [mittel] (TASK-120 AC 7, TASK-129 AC 2 letzte Zeile)
**Befund.** `_plan` verlangt nur eine Liste von Objekten unter `operationen` (`src/jarvis/gk/planer.py:144-152`). `schema`, `auftrag` und die Operationsnamen werden nicht geprüft. Messlauf: `{"operationen":[{"op":"loesche_alles"}]}` wird ohne Wiederholung als Plan angenommen, und `plan_gueltig()` setzt die Strikes zurück (`:216-220`). Die strengere Prüfung `pruefe_plan` (`gk/eignung.py`) gibt es, sie gilt aber nur beim Eignungstest.
**Warum das trägt.** Der Schreiber weist unbekannte Operationen zurück. Ein Datenrisiko besteht also nicht. Ein Modell, das Unsinn in gültiger Form liefert, wird aber nie „ungeeignet“, und der Auftrag endet ohne Ergebnis statt im Rückfall. Die acht Testfälle „ungültig“ decken nur die oberste Ebene ab.
**Was ich anders machen würde.** `schema == 1` und die geschlossene Operationsmenge (Felder wie in `pruefe_plan`, ohne die Pflicht zum Anlegen) im Planer prüfen und Tests mit unbekannter Operation und falschem Schema ergänzen. · Aufwand: klein

## F-05 — Schlüsseltrennung nur per Vorgabe, nicht erzwungen [mittel] (TASK-120 AC 8, S13)
**Befund.** `_pruefe_ki` (`src/jarvis/config/laden.py:253-256`) lässt `schluessel_name: ANTHROPIC_API_KEY` und eine `schluessel_datei` zu, die auf die Anthropic-Schlüsseldatei im Projektstamm zeigt. Dann liest der Arbeiter (`gk/schluessel.py:30-47`) den Anthropic-Schlüssel und sendet ihn als `Bearer` an `basis_url` (`model/openai_adapter.py:87`).
**Szenario.** Eine Fehlkonfiguration aus Versehen, etwa der Name aus einer Anleitung kopiert, schickt den Anthropic-Schlüssel an OpenRouter. Das Kriterium „nie `ANTHROPIC_API_KEY`“ ist im Normalfall erfüllt (Kern gibt gar keinen Schlüssel), aber nicht abgesichert.
**Was ich anders machen würde.** `ANTHROPIC_API_KEY` als `schluessel_name` ablehnen. Eine `schluessel_datei`, die nach `resolve()` gleich `sec.schluesseldatei.standard_pfad()` ist, ebenfalls ablehnen. Dazu je ein Test. · Aufwand: klein

## F-06 — Fehlerblock im Datenstrom nicht durchgängig „wie 5xx“ [niedrig] (TASK-129 AC 2)
**Befund.** `openai_adapter.py:131-136` bildet einen `error`-Block mit `code` < 500 auf `auth`/`ungueltig` ab, mit Status. Ein Block mit 401 hält so alle Aufrufe an, 400 sperrt das Modell 24 h, 402 pausiert den ganzen Tag. Konzept §6.5 und das Kriterium sagen: „wie 5xx“. Das ist vertretbar, weicht aber ab und ist nicht im Ticket genannt.
**Was ich anders machen würde.** Entweder strikt „wie 5xx“ oder die Abweichung vom PO bestätigen lassen und dokumentieren. · Aufwand: sehr klein

## F-07 — Katalog-Neuabruf ohne Rückhalt bei Abruffehlern [niedrig] (TASK-120 AC 3)
**Befund.** Ist der gespeicherte Katalog älter als `erneuern_h` und schlägt der Abruf fehl, versucht `Katalog.laden` bei **jedem** `frage` und nach jedem Modellfehler erneut (`gk/katalog.py:126-137`, `gk/zugang.py:167, 182, 193`). Ein Netzfehler beim Katalogabruf löst keine Offline-Pause aus. Begrenzt ist das nur indirekt über `laeufe_je_tag`. „Höchstens alle `erneuern_h` Stunden“ gilt im Fehlerfall nicht.
**Was ich anders machen würde.** Den letzten Fehlversuch merken und erst nach einer Frist (z. B. Offline-Stufen) erneut abrufen. · Aufwand: klein

## F-08 — Kleinere Robustheits- und Sauberkeitsstellen [niedrig]
- Ein Datenstrom, der ohne `[DONE]` endet, gilt als Erfolg (`openai_adapter.py:111-147`). Abgeschnittene Antworten fängt erst der Planer ab.
- `FreierZugang.probe` ist nirgends verdrahtet (`zugang.py:136-143`). Das Kriterium ist erfüllt, weil der echte Aufruf die Probe ist, die Funktion aber außerhalb der Tests tot.
- `Zustaende._lade` übernimmt Einträge ohne `zustand`. `zustand()` wirft dann `KeyError` (`gk/zustand.py:49, 90`), eine beschädigte `modelle.json` legt also den Zugang lahm, statt ihn leer zu starten.

## F-09 — Ticketpflege [niedrig]
TASK-128 und TASK-129 stehen auf `done`, obwohl das Kriterium „`ci/local` grün“ offen ist. `ci/local` ist im jetzigen Stand grün (eigener Lauf), das Kriterium also nachzutragen. Der Arbeitsbaum mischt Strang A und B (TASK-121..124, u. a. `tests/test_gedaechtnis.py`, `tests/test_gk.py`). Die Commits sollten nach Ticket getrennt werden. Die Nachweise zu TASK-120 nennen `tests/test_gk.py` „unverändert“, die Datei ist aber (durch TASK-124) geändert.

## Abnahme je Kriterium (Kurzfassung)
- **TASK-120:** AC 1, 2, 4, 5, 6, 9, 12 erfüllt, Nachweise tragen. AC 3 erfüllt (F-07 niedrig). AC 7 teilweise (F-04). AC 8 erfüllt mit Absicherungslücke (F-05). **AC 10 nicht erfüllt ohne PO-Vermerk (F-03).** AC 11 Gerätetest: offen für den PO.
- **TASK-129:** AC 1, 3, 4, 5, 6, 8 erfüllt. **AC 2 und AC 7 durch F-01 im Ergebnis nicht erfüllt.** AC 2 zusätzlich F-04 und F-06. AC 9 jetzt grün, Häkchen fehlt. Bündelung: Vorrang bei knappem Kontingent wird auf TASK-124 verwiesen; das ist im Ticket genannt.
- **TASK-128:** AC 1, 2, 3, 5, 6, 7 erfüllt. **AC 4 durch F-02 nicht verlässlich erfüllt.** AC 8 grün, Häkchen fehlt.

## Vorgeschlagene Reihenfolge
1. F-01 und F-02 (je klein, mit Test).
2. F-03: PO-Vermerk einholen, `third-party.md` nachziehen, Rückfall-Import entfernen.
3. F-04 und F-05 in derselben Runde, weil klein.
4. F-06 bis F-09 als Backlog-Tickets.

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

URTEIL: zurück an Umsetzung

---

## Zweiter Durchgang (2026-12-19, Kritiker, frischer Kontext)

Geprüft wurden nur die Korrekturen zu F-01 bis F-06. Grundlage: Arbeitsbaum auf f2e59a2. Code: `gk/zugang.py` (`neuer_lauf`, `lauf_ende`, `frage`/`_rufe`), `gk/zaehler.py` (`storniere_lauf`), `gk/planer.py` (`_operation_ok`, `_operationen`, `_buendel_plaene`, `__call__`/`_buendel` mit `finally`), `model/http.py`, `model/openai_adapter.py:131-136`, `config/laden.py` (`_pruefe_ki`), `docs/decisions/DEC-006-stufe-1a.md` Punkt 4, `docs/third-party.md`. Tests: `tests/test_modellzugang_korrektur.py` (31 Fälle).
Eigene Läufe: betroffene Testdateien 302 bestanden; volle Suite **1540 bestanden** (120 s); `ruff check src tests` sauber. `ci/local` habe ich nicht selbst gestartet, dafür Suite und ruff einzeln.
Akzeptanzkriterien der drei Tickets habe ich mit dem Stand `ready` (f2e59a2) verglichen, Häkchen nicht mitgezählt. Der Wortlaut ist **unverändert** (12/9/8 Kriterien).

### Je Fund

| Fund | Korrektur | Ursache behoben? | Test rot vor der Korrektur? |
|---|---|---|---|
| F-01 | `neuer_lauf` bucht nicht, wenn 401, Pause oder Tagesgrenze vorliegt. `lauf_ende` (im `finally` von `__call__` und `_buendel`) nimmt einen Lauf ohne `Fertig` zurück. | **Ja.** Beide Wege sind abgedeckt: die Prüfung vor dem Buchen (Pause, 401, Tagesgrenze) und die Rücknahme danach (fehlender Katalog, Offline während des Laufs, 402). | Ja: Vorher war `laeufe` = 30 und Auftrag 41 lieferte `None`. Der Test prüft beides und dazu, dass nach Pausenende wieder gearbeitet wird. |
| F-02 | `_meta` gilt für alle Versuche einer `frage`, Rücksetzen im `finally`. Der Eignungstest übergibt Art und Klassen ausdrücklich. | **Ja.** Kein Zustand bleibt über die Anfrage hinaus erhalten (`test_klassen_gelten_nicht_fuer_den_naechsten_unmarkierten_aufruf`). | Ja: Vorher stand im Protokoll `[]` nach Eignung und Wechsel. |
| F-03 | `http.py` importiert nur `httpx2`, ohne Rückfall. DEC-006 Punkt 4 trägt die Ergänzung des PO, `third-party.md` führt `httpx2`. | **Ja.** Der PO-Entscheid ist dokumentiert, es gibt nur noch einen Laufzeitpfad. | entfällt |
| F-04 | Planer prüft `schema` (wenn genannt: int 1), Operationen je Auftragsart (Abschnitt: 2, Themenpflege: geschlossene Menge), Felder, Pflichtfelder und Typen. Das Bündel prüft jede Operation. | **Ja.** `loesche_alles` führt zu Wiederholung, Strike und nächstem Modell. `plan_gueltig` greift nicht. | Ja: Vorher wurde der Plan angenommen und die Strikes zurückgesetzt. |
| F-05 | Konfiguration lehnt `schluessel_name` mit Präfix `ANTHROPIC` ab, ebenso eine `schluessel_datei`, die nach `expanduser().resolve()` gleich `standard_pfad()` ist. Die Datei wird dabei nie geöffnet. | **Ja** für Name und Pfad samt Verschleierung (`.`, `..`, Symlink über `resolve`). | Ja. |
| F-06 | Ein `error`-Block im Strom wird immer zu `ueberlastet` ohne Status. Damit gilt `abkuehlen`, also „wie 5xx“. | **Ja.** Ein Code im Strom löst weder Kontopause noch 401-Sperre aus. | Ja: Vorher war 401 im Strom `auth`. |

### Auf neue Fehler geprüft (ohne Fund)
- **Rücknahme bei Absturz:** Ein Prozessabbruch zwischen Buchen und `lauf_ende` lässt den Lauf gebucht. Das ist die sichere Seite, nichts wird doppelt freigegeben. Eine Ausnahme im Planer erreicht `lauf_ende` über `finally`.
- **Mehrfachaufruf:** `lauf_ende` setzt `_lauf_offen` zurück, ein zweiter Aufruf storniert nichts. `neuer_lauf` setzt den Zustand neu. Der Rückweg des Bündels auf Einzelaufträge (`self(a)`) läuft erst nach dem `lauf_ende` des Bündels und bucht eigene Läufe.
- **Tageswechsel zwischen Buchen und Rücknahme:** `storniere_lauf` arbeitet auf dem neuen Tag. Dort ist der Zähler 0 (der Arbeiter läuft in einem einzigen Faden), und die Prüfung `> 0` macht daraus nichts.
- **Läufe mit Netzfehlern** (z. B. 503 an drei Modellen) zählen nach der Korrektur nicht gegen `laeufe_je_tag`. Die harte Obergrenze bleibt `anfragen_je_tag` (AC 3, A4). Gebucht wird jede Anfrage vor dem Aufruf, ein Dauerfeuer ist also ausgeschlossen. Mit dem Kriterium vereinbar.
- **Zähler-Rennen:** `zaehler.json` wird ohne Sperre gelesen, geändert und geschrieben. Das gab es schon vor der Korrektur, und die Korrektur verschärft es nicht. Ein Rennen ist nur möglich, wenn `python -m jarvis.gk --einmal` neben dem laufenden Arbeiter gestartet wird. Siehe Z-03.

### Neue Funde (zweiter Durchgang)

**Z-01 — Nachweis in TASK-120 veraltet [niedrig].** In `tickets/TASK-120.md` (Nachweise, Absatz „Korrektur Kritiker-Funde“) steht „F-03 (`httpx2`) unverändert, Entscheidung des PO steht aus“. DEC-006 trägt die Entscheidung inzwischen, und `http.py` hat keinen Rückgriff mehr. In `third-party.md` steht bei `httpx2` noch „Version festlegen / offen“, obwohl `pyproject.toml` `>=2.18,<3` festlegt und CI 2.18.1 mit Hash pinnt. Vorschlag: Ticket und Tabelle nachziehen.

**Z-02 — Fehlendes `schema` gilt als 1 [niedrig].** `_operationen(..., mit_schema=True)` nimmt einen Plan ohne `schema`-Feld an (`test_gueltiger_plan_ohne_schema_feld…`). AC 7 sagt „verlangt einen Plan nach `schema: 1`“. Der Systemtext fordert das Feld zwar, nachgeprüft wird es aber nicht. Das ist eine vertretbare Auslegung, weil die Operationen jetzt streng geprüft werden. Ein Abschnittsplan nennt außerdem kein `auftrag`, das wird ebenfalls nicht geprüft. Vorschlag: im Ticket vermerken oder streng machen (Ebene C).

**Z-03 — `zaehler.json` ohne Dateisperre [niedrig, vorbestehend].** Laufen Arbeiter und `--einmal` gleichzeitig, kann eine Buchung verloren gehen. Dann wird die harte Grenze `anfragen_je_tag` um wenige Anfragen überschritten. Vorschlag: Einzelinstanz-Sperre für den Arbeiter oder `fcntl`-Sperre im Zähler (Ebene B, eigenes Ticket).

**F-09 bleibt offen [niedrig].** Das Kriterium „`ci/local` grün“ ist in TASK-128 und TASK-129 weiter nicht abgehakt. Laut eigenem Lauf (Suite und ruff) ist es erfüllt. Abhaken lässt es sich nach einem `ci/local`-Lauf auf dem Endstand. Die Commits nach Ticket trennen.

F-07 und F-08 aus dem ersten Durchgang waren nicht Gegenstand der Korrektur. Sie bleiben Vorschläge für Backlog-Tickets.

### Abnahme
- **TASK-120:** AC 7 jetzt erfüllt (F-04, Z-02 niedrig). AC 8 abgesichert (F-05). AC 10 durch den PO-Vermerk in DEC-006 erfüllt (F-03). Der Gerätetest bleibt offen für den PO und verhindert G7 nicht. → **URTEIL: freigegeben**
- **TASK-128:** AC 4 erfüllt (F-02). AC 8 laut eigenem Lauf grün, das Häkchen fehlt (F-09). → **URTEIL: freigegeben**
- **TASK-129:** AC 2 und AC 7 erfüllt (F-01, F-04, F-06). AC 9 laut eigenem Lauf grün, das Häkchen fehlt. → **URTEIL: freigegeben**

| Fund (2. Durchgang) | Entscheidung (PO / Tech Lead) | Ticket |
|---|---|---|
| Z-01 | | |
| Z-02 | | |
| Z-03 | | |
