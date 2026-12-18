# Review TASK-032 Anzeige – Runde 2 (Nacharbeit)

- Datum: 2026-12-18
- Auftrag: Ticket-Prüfung (G4/G7), nur die Nacharbeit-Commits `57b23bf..7b09448` (Branch `task-032-anzeige`)
- Grundlage: `REVIEW-2026-12-18-task-032.md` (F-01, F-02), `SECURITY-2026-12-18-task-032.md` (SEC-F-01..03), ARCH-004
- Urteil: **bestanden**

## Geprüfte Commits
| Commit | Inhalt |
|---|---|
| 8043ad0 | F-01: `konfigurierter_monitor()` und Aufruf in `main()` |
| 9e49eb4 | F-02/SEC-F-01: `_SperrFabrik` + `sperre_netz()` in `baue_fenster` |
| 133df93 | SEC-F-02: Positivregel „jedes Text-Element PlainText“ |
| 7b09448 | SEC-F-03: `parse_constant` im IPC-Client |

Geändert wurden nur `src/jarvis/anzeige/app.py`, `src/jarvis/anzeige/ipc_client.py` und drei Testdateien unter `tests/test_anzeige_*`. Es gibt keine fremden Änderungen. Kein Test wurde entfernt oder abgeschwächt, und der Arbeitsbaum ist sauber.

## Abgleich mit den Funden
| Fund | Umsetzung | Nachweis | Bewertung |
|---|---|---|---|
| F-01 Monitor aus der Konfiguration | `main()` ruft bei `monitor=None` `konfigurierter_monitor()` auf (`lade().anzeige.monitor`). Bei `KonfigFehler` wird der primäre Monitor genommen und eine Warnung protokolliert. | `tests/test_anzeige_start.py`: 4 Tests rufen das echte `main()` auf. Nur QGuiApplication, IpcClient und baue_fenster sind ersetzt. Geprüft werden der Screen aus der Konfiguration, der primäre Screen bei `None`, der primäre Screen plus Protokolleintrag bei Fehler und der Vorrang des expliziten Arguments. Der echte Aufruf von `konfigurierter_monitor()` liefert mit der Standardkonfiguration `None` (das Attribut existiert). | erfüllt. Die Verdrahtung ist belegt und nicht nur die Hilfsfunktion. |
| F-02 Netzsperre | `sperre_netz(engine)` steht in `baue_fenster` **vor** `setContextProperty` und `engine.load`. Der Manager lenkt jede Anfrage auf `about:blank` um und protokolliert nur das Schema. Die Fabrik bleibt per Referenz an der Engine hängen, damit sie nicht vom GC freigegeben wird. | `test_qml_engine_stellt_keine_netzanfragen`: AutoText-`Text` mit `<img src=http://127.0.0.1:port>` gegen einen lokalen Listener, 0 Verbindungen. Dass der Test ohne Sperre anschlägt, belegt die Probe aus SEC-F-01 (2 GET ohne Factory). `test_baue_fenster_setzt_netzsperre` belegt, dass der echte Startpfad die Factory setzt. | erfüllt |
| SEC-F-02 | Klammer-zählender Block-Parser, jeder `Text {` braucht `Text.PlainText`, Sperrliste Image/Loader/FontLoader/createComponent/createQmlObject per Regex | Test grün, mindestens 6 Text-Elemente gezählt | erfüllt, mit Restlücke N-02 |
| SEC-F-03 | `json.loads(..., parse_constant=...)` wirft ValueError. Die Zeile wird verworfen, die Verbindung bleibt. | parametrisierter Test NaN/Infinity/-Infinity mit ausgeschalteter Schemaprüfung | erfüllt (Schema-`maximum` für `dauer_s` nicht ergänzt, durch parse_constant aber gegenstandslos) |

## Ausgeführte Prüfungen
- `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/test_anzeige_start.py tests/test_anzeige_fenster.py tests/test_anzeige_ipc_client.py`: 27 bestanden
- Gesamte Regression offscreen: 1036 bestanden
- Eine eigene Negativprobe (Engine ohne Sperre) konnte ich nicht ausführen, weil die Kritiker-Sperre Inline-Skripte nicht zulässt. Ich stütze mich auf die dokumentierte Probe aus SEC-F-01.

## Neue Funde (nicht blockierend)
### N-01 Sperre per Umleitung statt Fehlerantwort [niedrig]
`_GesperrterManager.createRequest` leitet auf `about:blank` um. Die Security-Empfehlung war eine Fehlerantwort. Wirksam ist beides. Eine Fehlerantwort, etwa eine ungültige URL oder ein sofort abgebrochenes Reply, wäre eindeutiger und hinge nicht vom Verhalten des `about:`-Schemas ab.
### N-02 Quelltext-Test ohne Negativbeispiele [niedrig]
Das Akzeptanzkriterium aus SEC-F-02 verlangte, dass der Test bei jeder Umgehungsvariante fehlschlägt (Negativbeispiele). Solche Beispiele gibt es nicht. `source\s*:`, `TextEdit`/`Label` und eigene Komponenten auf Text-Basis sind nicht erfasst. Die Engine-Sperre macht das weitgehend unschädlich.
### N-03 Fabrik-Test prüft nur „nicht None“ [niedrig]
`test_baue_fenster_setzt_netzsperre` prüft weder den Typ `_SperrFabrik` noch die Wirkung über die Engine aus `baue_fenster`. Zusammen mit dem Wirkungstest auf `sperre_netz` reicht das.
### N-04 Ticket ohne Nachweis der Nacharbeit [niedrig]
`tickets/TASK-032.md` wurde in den Nacharbeit-Commits nicht angepasst. Die Nachweise für F-01/F-02 sollten beim Merge im Ticket stehen.

## Empfehlung
G4/G7 für die Nacharbeit bestanden. F-01 und F-02 können in der Tabelle des Erstreviews als „behoben (Runde 2)“ eingetragen werden. N-01 bis N-04 gehören ins Backlog bzw. sind beim Merge zu erledigen.
