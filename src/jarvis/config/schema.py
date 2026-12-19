"""Schemas der Konfiguration als Code-Typen (PO 2026-12-17: dataclasses statt JSON-Schema).

Jede YAML-Datei hat eine unveränderliche dataclass. Felder ohne Standardwert sind Pflicht in der
mitgelieferten Standarddatei; Nutzerdateien überschreiben sie schlüsselweise.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class Befehl:
    woerter: tuple[str, ...]
    #: Feste Tags für den Wortlaut (TASK-113); leer = ``befehl/<name>``.
    tags: tuple[str, ...] = ()


@dataclass(frozen=True)
class Befehle:
    befehle: Mapping[str, Befehl]
    #: Kurze Äußerungen, die direkt nach einer Unterbrechung ohne Modellaufruf verworfen werden.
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
    langfassung: str   # Hinweis auf die Langfassung, vom Kern angehängt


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
    denken: str = "adaptiv"     # aus | adaptiv – Thinking des Modells
    effort: str | None = None   # low | medium | high | xhigh | max; None = Standard des Modells


@dataclass(frozen=True)
class Eskalation:
    sicherheit_unter: float
    modell_wunsch_erlaubt: bool
    modell_wunsch_max: str
    max_stufen_je_anfrage: int
    stichworte_ebene_3: tuple[str, ...]


@dataclass(frozen=True)
class Zeitlimits:
    verbindung: float
    erstes_token: float
    gesamt: float


@dataclass(frozen=True)
class Modelle:
    ebenen: Mapping[str, Ebene]
    eskalation: Eskalation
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
    stimmen: dict[str, str]   # weitere Sprachen (Kürzel → Piper-Stimme), z. B. en, fr
    lautstaerke: float


@dataclass(frozen=True)
class Fenster:
    breite: int
    hoehe: int


@dataclass(frozen=True)
class Anzeige:
    monitor: str | None
    fenster: Fenster


@dataclass(frozen=True)
class AusgabeKonf:
    ordner: str
    formate: tuple[str, ...]
    max_bytes: int
    max_dateien_tag: int
    max_ordner_bytes: int
    immer_erlaubt: bool
    befehl_woerter: tuple[str, ...]
    pdf_zeitlimit_s: float
    befehl_woerter_pdf: tuple[str, ...]


@dataclass(frozen=True)
class GedaechtnisKiKonf:
    aktiv: bool
    frist_s: float
    herzschlag_ablauf_s: float


# Dateiname → Feld in Konfiguration und Schema der Datei.
DATEIEN: dict[str, tuple[str, type]] = {
    "befehle.yaml": ("befehle", Befehle),
    "antwort.yaml": ("antwort", Antwort),
    "modelle.yaml": ("modelle", Modelle),
    "preise.yaml": ("preise", Preise),
    "audio.yaml": ("audio", Audio),
    "anzeige.yaml": ("anzeige", Anzeige),
    "ausgabe.yaml": ("ausgabe", AusgabeKonf),
    "gedaechtnis_ki.yaml": ("gedaechtnis_ki", GedaechtnisKiKonf),
}


@dataclass(frozen=True)
class Konfiguration:
    befehle: Befehle
    antwort: Antwort
    modelle: Modelle
    preise: Preise
    audio: Audio
    anzeige: Anzeige
    ausgabe: AusgabeKonf
    gedaechtnis_ki: GedaechtnisKiKonf
    warnungen: tuple[str, ...] = ()
