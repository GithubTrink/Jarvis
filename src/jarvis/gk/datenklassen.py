"""Datenklassen an der Prompt-Stelle (TASK-128, SIC-17, ARCH-053, Konzept §3 und §9.13).

Jeder Baustein eines Prompts an ein freies Modell trägt eine Datenklasse; sie wird dort gesetzt, wo der Baustein in den
Prompt kommt. K0 nichts Privates, K1 Tags und Zählwerte, K2 Zusammenfassungen, K3 Wortlaut, K4 Profil und
Themeninhalte. Ein Baustein ohne (gültige) Klasse wird nie gesendet. Die Schalter je Klasse (``datenklassen``):

* ``frei_extern`` – der Baustein darf an das freie Modell,
* ``aus`` und ``lokal`` (reserviert, wirkt wie ``aus``) – der Baustein bleibt weg,
* ``anthropic`` – der ganze Auftrag geht an das bisherige Verfahren (Rückfall).

Fehlt dadurch ein für die Auftragsart wesentlicher Baustein, geht der Auftrag in den Rückfall; es entsteht nie ein
halber Prompt. Die Klassen der gesendeten Bausteine gehen ins Protokoll (nie die Inhalte).
"""

from __future__ import annotations

from dataclasses import dataclass

from jarvis.config.schema import KiDatenklassen

KLASSEN = ("K0", "K1", "K2", "K3", "K4")
_FELD = {"K1": "tags", "K2": "zusammenfassung", "K3": "wortlaut", "K4": "profil_themen"}

# Wesentliche Bausteine je Auftragsart: fehlen sie, ist ein Auftrag nicht mehr sinnvoll.
ERFORDERLICH: dict[str, tuple[str, ...]] = {
    "abschnitt": ("zusammenfassung",),
    "organisieren": ("zusammenfassung",),
    "themenpflege": ("gruppen",),  # Statistik (K1); Kurzfassungen (K4) sind nur eine Zugabe
    "tagpflege": ("tags",),  # Register (K1): Tag, Status, Anzahl, Bereich, Synonyme (TASK-126)
}
STANDARD_ART = "abschnitt"


class Rueckfall(Exception):
    """Der Auftrag darf so nicht an ein freies Modell; der Kern arbeitet nach dem bisherigen Verfahren."""


@dataclass(frozen=True)
class Baustein:
    klasse: str | None
    text: str | list[str]
    name: str


@dataclass(frozen=True)
class Gesendet:
    bausteine: tuple[Baustein, ...]
    klassen: tuple[str, ...]


class Freigabe:
    def __init__(self, konf: KiDatenklassen | None = None) -> None:
        self._konf = konf or KiDatenklassen()

    def _ziel(self, klasse: str) -> str:
        return "frei_extern" if klasse == "K0" else getattr(self._konf, _FELD[klasse])

    def pruefe(self, bausteine: list[Baustein], erforderlich: tuple[str, ...]) -> Gesendet:
        """Lässt nur Bausteine mit gültiger Klasse und erlaubtem Empfänger durch; sonst ``Rueckfall``."""
        durch: list[Baustein] = []
        for b in bausteine:
            if b.klasse not in KLASSEN:
                continue  # ohne Klasse wird nichts gesendet
            ziel = self._ziel(b.klasse)
            if ziel == "anthropic":
                raise Rueckfall(f"Klasse {b.klasse} geht an das bisherige Verfahren")
            if ziel == "frei_extern":
                durch.append(b)
        vorhanden = {b.name for b in durch}
        fehlend = [n for n in erforderlich if n not in vorhanden]
        if fehlend:
            raise Rueckfall(f"wesentlicher Baustein nicht freigegeben: {', '.join(fehlend)}")
        return Gesendet(tuple(durch), tuple(sorted({b.klasse for b in durch if b.klasse})))
