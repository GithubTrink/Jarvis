# Fremdkomponenten und Lizenzen – Jarvis, Stufe 1

| | |
|---|---|
| Status | **Entwurf** (P3, Lizenzprüfung nach `process/docs/02` P3 Schritt 7) |
| Stand | 2026-12-16 |
| Verwertung | privater Einsatz auf einem Rechner, **keine Weitergabe** (konzept §1.1, RB-02, NFA-10). Bei jeder Weitergabe (auch an Familie als Installationspaket) ist die Prüfung zu wiederholen – besonders GPL-3.0 (piper-tts) und LGPL (Qt) |
| Versionen | werden mit dem ersten Umsetzungsticket in einer Lockdatei festgeschrieben; die Spalte „Version“ nennt den Stand aus SPIKE-003 bzw. „festlegen“ |

Lizenzangaben sind nach bestem Wissen aus den Paketangaben bzw. SPIKE-003 übernommen; vor dem Festschreiben der Versionen je Paket gegen die Paketmetadaten prüfen (Spalte „geprüft“).

## 1 Laufzeit-Abhängigkeiten (Python)

| Komponente | Zweck | Version | Lizenz | Privat ok | Hinweis | geprüft |
|---|---|---|---|---|---|---|
| Python | Laufzeit | 3.12.3 (System) | PSF-2.0 | ja | | System |
| httpx2 | HTTP-Client für den freien Modellzugang (OpenRouter, nur Gedächtnis-Prozess, ab Stufe 1a) | 2.18.1 (gepinnt in `ci/requirements-ci.txt`, `pyproject.toml`: `>=2.18,<3`) | BSD-3-Clause | ja | direkte Abhängigkeit freigegeben durch PO 2026-12-19 (DEC-006, `httpx2` statt `httpx` vom PO am selben Tag akzeptiert); bisher nur transitiv über `anthropic`; Lizenz und Version geprüft (pip-audit ohne Fund für diese Abhängigkeit) | freigegeben |
| `anthropic` | Modell-Adapter (ARCH-002) | >=2.22,<3 (2.22.0) | MIT | ja | nur in `jarvis.model.anthropic_adapter` | PO 2026-12-17 |
| `httpx` (+ Abhängigkeiten des SDK) | HTTP | über SDK | BSD-3-Clause | ja | | offen |
| PySide6 (Qt 6: QtCore, QtGui, QtQuick, QtQml, QtQuick.Shapes, QtNetwork) | Anzeige (ARCH-004) | festlegen | LGPL-3.0 (alternativ GPL/kommerziell) | ja | dynamisch gelinkt; bei Weitergabe LGPL-Pflichten | offen |
| Qt Quick 3D (später, STL) | Stufe 3 | – | GPL-3.0 (bzw. kommerziell) | ja | nicht in Stufe 1 | – |
| `onnx-asr` | Spracherkennung Parakeet (ARCH-001 Nachtrag 2026-12-17) | 0.13.0 | MIT | ja | nur im STT-Adapter | SPIKE-044 |
| `onnx` | Quantisierung des Modells bei der Einrichtung | 1.23.2 | Apache-2.0 | ja | nicht zur Laufzeit | SPIKE-044 |
| `faster-whisper` | Rückweg Spracherkennung (nicht eingebaut) | 1.2.1 | MIT | ja | PyAV-Pfad meiden | SPIKE-003 |
| `ctranslate2` | whisper-Laufzeit | 4.9.3 | MIT | ja | | SPIKE-003 |
| `vosk` | „Jarvis weiter“ im Mute | 0.3.45 | Apache-2.0 | ja | | SPIKE-003 |
| `piper-tts` | Sprachausgabe | 1.9.2 | **GPL-3.0** | ja (privat) | Weitergabe nur unter GPL-3.0-Bedingungen (ARCH-001) | SPIKE-003 |
| `onnxruntime` | Parakeet, Piper, Silero-VAD | 1.32.0 | MIT | ja | | SPIKE-003 |
| Silero-VAD (Modell + ggf. Paket) | Sprechpausen (ARCH-009) | festlegen | MIT | ja | ohne PyTorch einsetzen | offen |
| `numpy` | Audio-Puffer | 2.5.5 | BSD-3-Clause | ja | | SPIKE-003 |
| `sounddevice` | Audio-E/A (ARCH-009) | >=0.5.6,<0.6 | MIT | ja | nutzt PortAudio (MIT, System) | PO 2026-12-17 |
| `PyYAML` | Konfiguration (ARCH-008) | >=6 (6.0.x) | MIT | ja | nur `safe_load` | eingesetzt (TASK-016) |
| `pydantic` (Kandidat) | Typen für IPC | festlegen | MIT | ja | Konfiguration nutzt dataclasses (PO 2026-12-17) | offen |
| `jsonschema` | Schema-Prüfung IPC/Antwort | >=4.26,<5 (4.26.0) | MIT | ja | FormatChecker (A-3, A-4) | PO 2026-12-17 |
| SQLite (über `sqlite3`) | Persistenz, FTS5 (ARCH-006) | 3.45.1 (System) | Public Domain | ja | FTS5 vorhanden (geprüft) | 2026-12-16 |
| `sqlite-vec` (später) | Vektorsuche, Stufe 4 | – | Apache-2.0 / MIT | ja | nicht in Stufe 1 | – |
| `markdown-it-py` + `Pygments` (nur falls nötig) | Markdown/Code-Darstellung (ARCH-004 #5) | – | MIT / BSD-2-Clause | ja | nur wenn Qt-Markdown nicht reicht | – |

Ausweichzugang (SWR-CORE-016, P-15): Bibliothek und Lizenz werden mit der eigenen ADR geprüft (z. B. OpenRouter über HTTP ohne eigenes SDK; lokales Modell mit Lizenz des Modells).

## 2 Modelle und Daten

| Modell | Lizenz | Quelle | Privat ok | Hinweis |
|---|---|---|---|---|
| NVIDIA Parakeet TDT 0.6B v3 (mehrsprachig; Nachschulung primeLine nur im Spike verglichen) | CC-BY-4.0 | HF `istupakov/parakeet-tdt-0.6b-v3-onnx` bzw. `OpenVoiceOS-Model-Exports/primeline-parakeet-onnx` | ja | Namensnennung; Umwandlung von Dritten, Prüfsumme bei Einrichtung |
| faster-whisper `base` (Gewichte OpenAI Whisper, Rückweg) | MIT | HF `Systran/faster-whisper-base` | ja | |
| `vosk-model-small-de-0.15` | Apache-2.0 | alphacephei.com | ja | |
| Piper-Stimme `de_DE-thorsten-medium` | Datensatz Thorsten CC0; Modellkarte der Stimme prüfen | HF `rhasspy/piper-voices` | ja (vorbehaltlich Modellkarte) | |
| Silero-VAD | MIT | GitHub `snakers4/silero-vad` | ja | |
| Claude-Modelle (Haiku/Sonnet/Opus) | Nutzungsbedingungen des Anbieters (API) | Anthropic | PO prüft | Cloud, kein Download |

## 3 System- und Entwicklungswerkzeuge

| Komponente | Zweck | Lizenz | Hinweis |
|---|---|---|---|
| PipeWire + `module-echo-cancel` (WebRTC-AEC) | Echo-Unterdrückung | MIT (PipeWire), BSD-3-Clause (WebRTC) | System |
| PortAudio | Audio für `sounddevice` | MIT | System/Paket |
| systemd (User-Units) | Prozessaufsicht (ARCH-007) | LGPL-2.1+ | System |
| ffmpeg | Einlesen von Testaudio | LGPL-2.1+/GPL (je nach Build) | nur Tests/Werkzeug, System |
| Mesa (OpenGL, llvmpipe) | Qt-Quick-Rendering, xvfb | MIT | System |
| pytest, pytest-qt | Tests | MIT | Entwicklung |
| ruff | Lint | MIT | Entwicklung |
| pytest-cov (mit coverage.py, Apache-2.0) | Abdeckungsbericht `reports/coverage/cobertura.xml` (TASK-015) | MIT | Entwicklung |
| gitleaks | Secret-Scan | MIT | Entwicklung/CI |
| Xvfb | virtueller Desktop für UI-Tests | MIT/X11 | Entwicklung |

## 3a Externe Dienste

| Dienst | Zweck | Daten | Entscheidung |
|---|---|---|---|
| Anthropic-API | Dialog, Rückfall der Gedächtnispflege | Prompts ohne Geheimnisse | DEC-003 |
| OpenRouter (freie Modelle) | Gedächtnis-KI im Hintergrund (ab Stufe 1a) | Gesprächs- und Gedächtnisinhalte ohne Geheimnisse; freie Modelle können protokollieren oder trainieren | DEC-005, DEC-006 (Prototyp); Überarbeitung TASK-109; Daten Dritter: Vorbehalt DEC-003 |

## 4 Nicht verwendet (bewusst)

| Komponente | Grund |
|---|---|
| `claude-agent-sdk` + Claude-Code-Laufzeit | in Stufe 1 nicht verwendet; **ab Stufe 2 vorgesehen** für die Arbeitsspur (ARCH-010, DEC-004). Aufnahme in Abschnitt 3 (Version, Lizenz, Prüfung) mit SPIKE-104 |
| PyTorch | zu groß; Silero über onnxruntime |
| `python-dotenv` | `.env` wird über systemd `EnvironmentFile` geladen |
| mem0 | konzept §8.1 |
