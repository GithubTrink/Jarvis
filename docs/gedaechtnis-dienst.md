# Gedächtnis-Arbeiter als eigener Dienst (optional)

Der Gedächtnis-Arbeiter (`python -m jarvis.gk`) kann auf zwei Wegen laufen. Die Vorgabe braucht nichts davon.

| `start:` in `gedaechtnis_ki.yaml` | Wer startet den Arbeiter | Wann sinnvoll |
|---|---|---|
| `kern` (Vorgabe) | der Kern als Kindprozess, mit Neustart nach Absturz (5/30/120 s, höchstens 3 je Stunde) | normal: nichts einzurichten |
| `extern` | die Benutzer-Unit `jarvis-gedaechtnis.service`; der Kern startet nichts | der Arbeiter soll unabhängig vom Kern laufen |

Es darf immer nur einer der beiden Wege aktiv sein.

## Unit einrichten (nur auf Wunsch, macht der Mensch)

```
systemctl --user link ~/NetworkDrives/Projekte/PRG_DesktopTools/Jarvis/systemd/jarvis-gedaechtnis.service
systemctl --user enable --now jarvis-gedaechtnis.service
systemctl --user status jarvis-gedaechtnis.service
```

Danach in `~/.config/jarvis/gedaechtnis_ki.yaml` eintragen:

```
start: extern
```

Zurück zur Vorgabe: `systemctl --user disable --now jarvis-gedaechtnis.service` und `start: kern` (oder die Zeile löschen). Ein Installationsskript gibt es bewusst nicht.

## Startprüfung

```
python -m jarvis.gk --pruefe
```

Gibt je Punkt `ok`, `fehlt` oder `unsicher` aus (Konfiguration, Datenwurzel, Schlüsseldatei, Zugangsordner, Plattenplatz); Exitcode 0 nur, wenn alles `ok` ist. Es gibt keinen Netzaufruf; die Schlüsseldatei wird nur angesehen (Rechte 0600, eigener Benutzer, keine Verknüpfung), nie gelesen. Beim normalen Start mit `aktiv: true` läuft dieselbe Prüfung; bei einem Befund startet der freie Zugang nicht, die Anzeige bekommt einen Hinweis und der Kern arbeitet wie bisher.

Die Datenwurzel `~/.jarvis` muss Rechte 0700 haben (`chmod 700 ~/.jarvis`).

## Schlüssel

Der Arbeiter liest nur seine eigene Schlüsseldatei. Eine Umgebungsvariable mit Präfix `ANTHROPIC` führt zum Abbruch beim Start (nur der Name wird genannt, nie der Wert). Die Unit gibt nur `JARVIS_HOME` weiter.
