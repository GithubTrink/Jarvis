"""Schnittstellen des Kerns: Der Kern kennt weder Audio noch Qt. Eingabe (Sprache oder Tastatur), Erkennung und
Sprachausgabe passen sich diesen Typen an."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

from jarvis.model.port import Abbruchsignal


@dataclass(frozen=True)
class Anfrage:
    text: str
    unterbrochen: bool = False  # die vorige Antwort wurde durch Sprechen unterbrochen


@dataclass(frozen=True)
class Aeusserung:
    """Eine abgeschlossene Äußerung des Nutzers; ``inhalt`` versteht nur der ``Erkenner`` (Audio oder Text)."""

    inhalt: Any
    im_mute: bool = False


class Ereignis(Protocol):
    """Sprachbeginn oder -ende (``art``: ``sprachbeginn`` | ``sprachende``) aus der Eingabe."""

    art: str


class Erkenner(Protocol):
    def erkenne(self, inhalt: Any) -> str: ...


@dataclass(frozen=True)
class Ausgabe:
    saetze: int
    samples: int
    abgebrochen: bool


@runtime_checkable
class Sprecher(Protocol):
    def sprich(self, text: str) -> Ausgabe: ...

    def stopp(self) -> None: ...

    def lauter(self) -> float: ...

    def leiser(self) -> float: ...

    def wiederholen(self) -> Ausgabe | None: ...


class Bearbeiter(Protocol):
    """Port zum Orchestrator: liefert die Sätze des Sprechtexts der Reihe nach; blockiert.

    ``offline``: der letzte Modellaufruf scheiterte am Netz, die Statusleiste zeigt es an.
    """

    offline: bool

    def bearbeite(self, anfrage: Anfrage, abbruch: Abbruchsignal) -> Iterable[str]: ...
