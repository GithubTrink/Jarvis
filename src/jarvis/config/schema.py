"""Schemas der Konfiguration als Code-Typen (ARCH-008, PO 2026-12-17: dataclasses statt JSON-Schema).

Jede YAML-Datei hat eine unveränderliche dataclass. Felder ohne Standardwert sind Pflicht in der
mitgelieferten Standarddatei; Nutzerdateien überschreiben sie schlüsselweise.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class Sicherung:
    ziel: str
    uhrzeit: str


@dataclass(frozen=True)
class Allgemein:
    debug: bool
    sicherung: Sicherung


@dataclass(frozen=True)
class Befehl:
    woerter: tuple[str, ...]


@dataclass(frozen=True)
class Befehle:
    befehle: Mapping[str, Befehl]
    #: Kurze Äußerungen, die direkt nach einer Unterbrechung ohne Modellaufruf verworfen werden (SWR-CORE-009).
    verwerfen: tuple[str, ...] = ()


@dataclass(frozen=True)
class Kurz:
    saetze_max: int


@dataclass(frozen=True)
class Gespraech:
    sprechdauer_max_s: float
    woerter_je_minute: float


@dataclass(frozen=True)
class Ansagen:
    kurz: str
    schritte: str
    gespraech: str
    langfassung: str   # Hinweis auf die Langfassung, vom Kern angehängt (SWR-CORE-003, TASK-064)


@dataclass(frozen=True)
class Antwort:
    kurz: Kurz
    gespraech: Gespraech
    ansagen: Ansagen

    @property
    def kurz_saetze_max(self) -> int:
        return self.kurz.saetze_max


@dataclass(frozen=True)
class Ebene:
    anbieter: str
    id: str
    max_tokens: int
    denken: str = "adaptiv"     # aus | adaptiv – Thinking des Modells (TASK-064, SPIKE-063)
    effort: str | None = None   # low | medium | high | xhigh | max; None = Standard des Modells


@dataclass(frozen=True)
class Eskalation:
    sicherheit_unter: float
    modell_wunsch_erlaubt: bool
    modell_wunsch_max: str
    max_stufen_je_anfrage: int
    stichworte_ebene_3: tuple[str, ...]


@dataclass(frozen=True)
class Ausweich:
    aktiv: bool
    adapter: str | None
    budget_usd: float | None


@dataclass(frozen=True)
class Hintergrund:
    aufraeumen: str
    verdichtung: str
    tageszusammenfassung: str
    max_laeufe_je_tag: int


@dataclass(frozen=True)
class Zeitlimits:
    verbindung: float
    erstes_token: float
    gesamt: float


@dataclass(frozen=True)
class Modelle:
    ebenen: Mapping[str, Ebene]
    eskalation: Eskalation
    ausweich: Ausweich
    hintergrund: Hintergrund
    zeitlimits_s: Zeitlimits


@dataclass(frozen=True)
class Preis:
    eingabe: float
    ausgabe: float
    cache_schreiben: float
    cache_lesen: float


@dataclass(frozen=True)
class Preise:
    stand: str
    quelle: str
    modelle: Mapping[str, Preis]


@dataclass(frozen=True)
class Korrektur:
    monat: str
    usd: float
    grund: str


@dataclass(frozen=True)
class Budget:
    monatsbudget_usd: float
    stichtag: int
    warnung_ab_prozent: float
    sperre_ab_prozent: float
    tageswarnung_usd: float
    korrekturen: tuple[Korrektur, ...]


@dataclass(frozen=True)
class Vad:
    nachlauf_s: float
    block_s: float


@dataclass(frozen=True)
class Stt:
    pause_ms: int
    stueck_s: float


@dataclass(frozen=True)
class Audio:
    quelle: str | None
    senke: str | None
    vad: Vad
    stt: Stt
    stimme: str
    lautstaerke: float


@dataclass(frozen=True)
class Fenster:
    breite: int
    hoehe: int


@dataclass(frozen=True)
class Anzeige:
    monitor: str | None
    fenster: Fenster


# Dateiname → Feld in Konfiguration und Schema der Datei.
DATEIEN: dict[str, tuple[str, type]] = {
    "jarvis.yaml": ("jarvis", Allgemein),
    "befehle.yaml": ("befehle", Befehle),
    "antwort.yaml": ("antwort", Antwort),
    "modelle.yaml": ("modelle", Modelle),
    "preise.yaml": ("preise", Preise),
    "budget.yaml": ("budget", Budget),
    "audio.yaml": ("audio", Audio),
    "anzeige.yaml": ("anzeige", Anzeige),
}


@dataclass(frozen=True)
class Konfiguration:
    jarvis: Allgemein
    befehle: Befehle
    antwort: Antwort
    modelle: Modelle
    preise: Preise
    budget: Budget
    audio: Audio
    anzeige: Anzeige
    warnungen: tuple[str, ...] = ()
