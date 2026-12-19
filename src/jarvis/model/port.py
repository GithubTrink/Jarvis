"""Port des Modell-Gateways: Anfrage nach logischer Ebene, Antwort als Ereignisfolge.

Alle Teile außer den Adaptern sprechen nur mit ``Modell``. Vor dem Senden wird jeder Prompt-Text
geschwärzt (Auflage), damit kein Geheimnis an ein Modell geht.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field, replace
from typing import Literal, Protocol

from jarvis.config.schema import Ebene
from jarvis.sec.schwaerzung import Schwaerzer

FEHLERARTEN = frozenset({"offline", "zeitlimit", "ueberlastet", "auth", "ungueltig"})


@dataclass(frozen=True)
class Nachricht:
    rolle: Literal["user", "assistant"]
    text: str


@dataclass(frozen=True)
class Prompt:
    """``fest``: stabiler Anfang (System, Gedächtnis) – wird zwischengespeichert. ``variabel``: Rest des Systemteils."""

    fest: str
    nachrichten: tuple[Nachricht, ...]
    variabel: str = ""


@dataclass(frozen=True)
class ModellAnfrage:
    modell_id: str
    max_tokens: int
    prompt: Prompt
    denken: str = "adaptiv"     # aus | adaptiv
    effort: str | None = None


@dataclass(frozen=True)
class Nutzung:
    eingabe: int = 0
    ausgabe: int = 0
    cache_lesen: int = 0
    cache_schreiben: int = 0


@dataclass(frozen=True)
class TextTeil:
    text: str


@dataclass(frozen=True)
class Fertig:
    nutzung: Nutzung
    stop_grund: str


@dataclass(frozen=True)
class Fehler:
    art: str
    meldung: str = ""
    status: int | None = None       # HTTP-Status, falls der Adapter einen kennt (freier Zugang, TASK-129)
    warte_s: float | None = None    # vom Dienst genannte Wartezeit (``Retry-After``)

    def __post_init__(self) -> None:
        if self.art not in FEHLERARTEN:
            raise ValueError(f"unbekannte Fehlerart {self.art!r}")


@dataclass(frozen=True)
class Abgebrochen:
    nutzung: Nutzung = field(default_factory=Nutzung)


Ereignis = TextTeil | Fertig | Fehler | Abgebrochen


class Abbruchsignal:
    """Abbruch einer laufenden Anfrage; Rückrufe schließen z. B. den Strom sofort."""

    def __init__(self) -> None:
        self._ereignis = threading.Event()
        self._sperre = threading.Lock()
        self._rueckrufe: list[Callable[[], None]] = []

    @property
    def abgebrochen(self) -> bool:
        return self._ereignis.is_set()

    def bei_abbruch(self, rueckruf: Callable[[], None]) -> None:
        with self._sperre:
            if not self._ereignis.is_set():
                self._rueckrufe.append(rueckruf)
                return
        rueckruf()

    def abmelden(self, rueckruf: Callable[[], None]) -> None:
        with self._sperre:
            if rueckruf in self._rueckrufe:
                self._rueckrufe.remove(rueckruf)

    def abbrechen(self) -> None:
        with self._sperre:
            if self._ereignis.is_set():
                return
            self._ereignis.set()
            rueckrufe, self._rueckrufe = self._rueckrufe, []
        for rueckruf in rueckrufe:
            rueckruf()


class ModellAdapter(Protocol):
    def sende(self, anfrage: ModellAnfrage, abbruch: Abbruchsignal) -> Iterator[Ereignis]: ...


class Modell:
    def __init__(self, adapter: ModellAdapter, ebenen: Mapping[str, Ebene], schwaerzer: Schwaerzer) -> None:
        self._adapter = adapter
        self._ebenen = ebenen
        self._schwaerzer = schwaerzer

    def frage(self, prompt: Prompt, ebene: str, abbruch: Abbruchsignal | None = None) -> Iterator[Ereignis]:
        try:
            konf = self._ebenen[ebene]
        except KeyError:
            raise ValueError(f"Ebene {ebene!r} ist nicht konfiguriert") from None
        anfrage = ModellAnfrage(konf.id, konf.max_tokens, self._schwaerze(prompt), konf.denken, konf.effort)
        return self._lauf(anfrage, abbruch or Abbruchsignal())

    def _lauf(self, anfrage: ModellAnfrage, abbruch: Abbruchsignal) -> Iterator[Ereignis]:
        for ereignis in self._adapter.sende(anfrage, abbruch):
            if isinstance(ereignis, Fehler):
                ereignis = replace(ereignis, meldung=self._schwaerzer.schwaerze(ereignis.meldung))
            yield ereignis

    def _schwaerze(self, prompt: Prompt) -> Prompt:
        s = self._schwaerzer.schwaerze
        return Prompt(
            fest=s(prompt.fest),
            variabel=s(prompt.variabel),
            nachrichten=tuple(Nachricht(n.rolle, s(n.text)) for n in prompt.nachrichten),
        )
