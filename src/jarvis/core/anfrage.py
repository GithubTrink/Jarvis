"""Geprüfte Modellanfrage (SWR-CORE-002, ARCH-003; Baustein des Orchestrators ARCH-015).

Die Antwort wird gestreamt, nach Stromende gegen ``docs/schemas/modell-antwort.schema.json`` geprüft und bei
Formatfehler **einmal** mit Fehlerhinweis neu angefordert; scheitert auch das, gilt die feste Fehlermeldung.
Wurde bereits Sprechtext weitergegeben, wird nicht neu angefordert – die Anzeige meldet „Langfassung fehlt“.
Gateway-Fehler, Abbruch und Eskalationsmarke gehen unverändert an den Aufrufer (Orchestrator, TASK-026).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

from jarvis.model.antwort import AntwortParser, Eskalation, Sprechtext, Ungueltig
from jarvis.model.port import Abbruchsignal, Abgebrochen, Fehler, Fertig, Modell, Nutzung, Prompt, TextTeil

FEHLERMELDUNG = "Das hat nicht geklappt, bitte noch einmal."
NEUANFORDERUNG = (
    "Hinweis des Systems: Deine letzte Antwort hatte nicht das verlangte Format. Antworte noch einmal vollständig "
    "mit <sprechtext>, <anzeige> und <meta> nach den Regeln oben."
)


@dataclass(frozen=True)
class Ergebnis:
    objekt: dict[str, Any] | None = None
    sprechtext: str = ""
    fehlermeldung: str | None = None
    langfassung_fehlt: bool = False
    eskalation: Eskalation | None = None
    fehler: str | None = None
    abgebrochen: bool = False
    versuche: int = 0
    gruende: tuple[str, ...] = ()  # Protokoll: warum Antworten verworfen wurden
    nutzung: tuple[Nutzung, ...] = ()


def frage_geprueft(
    modell: Modell,
    prompt: Prompt,
    ebene: str,
    *,
    abbruch: Abbruchsignal | None = None,
    bei_sprechtext: Callable[[str], None] | None = None,
) -> Ergebnis:
    gruende: list[str] = []
    nutzung: list[Nutzung] = []
    for versuch in (1, 2):
        if versuch == 2:
            prompt = replace(prompt, variabel=f"{prompt.variabel}\n\n{NEUANFORDERUNG}".lstrip())
        parser = AntwortParser()
        gesprochen = False
        basis = {"versuche": versuch, "nutzung": nutzung}
        for ereignis in modell.frage(prompt, ebene, abbruch):
            if isinstance(ereignis, TextTeil):
                for teil in parser.fuettere(ereignis.text):
                    if isinstance(teil, Sprechtext) and bei_sprechtext is not None:
                        bei_sprechtext(teil.text)
                        gesprochen = True
            elif isinstance(ereignis, Fertig):
                nutzung.append(ereignis.nutzung)
            elif isinstance(ereignis, Abgebrochen):
                nutzung.append(ereignis.nutzung)
                return _ergebnis(basis, gruende, abgebrochen=True)
            elif isinstance(ereignis, Fehler):
                return _ergebnis(basis, gruende, fehler=ereignis.art)
        ende = parser.ende()
        if isinstance(ende, Eskalation):
            return _ergebnis(basis, gruende, eskalation=ende)
        if not isinstance(ende, Ungueltig):
            return _ergebnis(basis, gruende, objekt=ende.objekt, sprechtext=ende.objekt["sprechtext"])
        gruende.append(ende.grund)
        if gesprochen:
            return _ergebnis(basis, gruende, sprechtext=ende.sprechtext, langfassung_fehlt=True)
    return _ergebnis(basis, gruende, fehlermeldung=FEHLERMELDUNG)


def _ergebnis(basis: dict[str, Any], gruende: list[str], **felder: Any) -> Ergebnis:
    return Ergebnis(versuche=basis["versuche"], nutzung=tuple(basis["nutzung"]), gruende=tuple(gruende), **felder)
