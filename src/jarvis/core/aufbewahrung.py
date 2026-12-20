"""Auftrag ``aufbewahrung`` (TASK-136, Konzept §7.1, §9.12, §9.13, ARCH-011, DEC-008).

Einmal je Tag, ohne Modell, ohne Netz und ohne Schlüssel: Wortlaut, Vorzustände und Papierkorb nach ihren Fristen
endgültig löschen, den Suchindex abgleichen und beim Journal nur über die Größe wachen. Der Arbeiter führt den Auftrag
selbst aus; ist er aus, übernimmt ihn der Kern (``Gedaechtnis.gk_pflege``). Der Auftrag wartet auf die Schreibsperre,
damit er nie neben einem Schreiblauf oder der Sicherung läuft; ein ausgefallener Tag wird beim nächsten Aufruf
nachgeholt. Jede endgültige Löschung steht im Journal; außerhalb der Ordner in ``REGELN`` wird nichts entfernt.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from jarvis.config.schema import KiAufbewahrung
from jarvis.core.gedaechtnis_schreiber import Schreiber, SperreBelegt, schreibsperre
from jarvis.core.uhr import Uhr
from jarvis.core.verlauf import Verlauf

log = logging.getLogger("jarvis.aufbewahrung")

STAND_SCHLUESSEL = "aufbewahrung"
JOURNAL_GRENZE_BYTES = 50 * 1024 * 1024  # darüber erhält die Anzeige einmalig einen Hinweis; gelöscht wird nie
WARTEN_S = 10.0  # so lange wartet der Arbeiter je Versuch auf die Schreibsperre; danach nächster Durchgang


@dataclass(frozen=True)
class Regel:
    """Ein Ordner, den ``aufbewahrung`` bereinigt: Ordner relativ zur Datenwurzel, Name der Frist in
    ``KiAufbewahrung`` und die Stelle im Code, die löscht."""

    ordner: str
    frist: str
    quelle: str


# Zentrale Liste (TASK-136). TASK-142 (``rueckfall/``, ``defekt/``) und TASK-147 (``plaene/``) tragen ihre Ordner hier
# ein; sie werden nicht an anderer Stelle noch einmal geregelt.
REGELN: tuple[Regel, ...] = (
    Regel("wortlaut", "wortlaut_tage", "Verlauf.bereinige"),
    Regel("brain/.gk/versionen", "versionen_tage", "Schreiber.bereinige"),  # zusätzlich ``versionen_laeufe``
    Regel("brain/.gk/papierkorb", "papierkorb_tage", "Schreiber.bereinige"),
)


class Aufbewahrung:
    def __init__(self, wurzel: Path, uhr: Uhr, fristen: KiAufbewahrung | None = None, *,
                 schreiber: Schreiber | None = None, gleiche_ab: Sequence[Callable[[], None]] = (),
                 melde: Callable[[str], None] | None = None) -> None:
        self._wurzel = Path(wurzel)
        self._uhr = uhr
        fristen = fristen or (schreiber.fristen if schreiber is not None else KiAufbewahrung())
        self._schreiber = schreiber or Schreiber(self._wurzel, uhr, fristen=fristen)
        self._verlauf = Verlauf(self._wurzel, uhr, wortlaut_tage=fristen.wortlaut_tage)
        self._gleiche_ab = tuple(gleiche_ab)
        self._melde = melde
        self._hinweise: list[str] = []  # ohne ``melde``: Hinweise zum Abholen (Kern)

    def hinweise_abholen(self) -> list[str]:
        hinweise, self._hinweise = self._hinweise, []
        return hinweise

    def taeglich(self, frist: float | None = WARTEN_S) -> bool:
        """Führt den Auftrag aus, wenn er heute noch nicht gelaufen ist; ``True``, wenn er gelaufen ist. Ist die
        Schreibsperre nach ``frist`` Sekunden noch belegt, passiert nichts und der Tag gilt nicht als erledigt."""
        tag = self._uhr.jetzt().date().isoformat()
        if self._erledigt(tag):
            return False
        try:
            with schreibsperre(self._wurzel, frist):
                if self._erledigt(tag):  # ein anderer Prozess war schneller
                    return False
                self._bereinige()
                self._pruefe_journal()
                stand = self._schreiber.stand_wert(STAND_SCHLUESSEL)
                self._schreiber.stand_setze(STAND_SCHLUESSEL, {**(stand if isinstance(stand, dict) else {}),
                                                              "tag": tag})
        except SperreBelegt:
            return False
        except OSError as exc:  # die Aufbewahrung ist nachrangig: morgen (bzw. beim nächsten Durchgang) noch einmal
            log.error("Aufbewahrung fehlgeschlagen: %s", type(exc).__name__)
            return False
        return True

    def _erledigt(self, tag: str) -> bool:
        stand = self._schreiber.stand_wert(STAND_SCHLUESSEL)
        return isinstance(stand, dict) and str(stand.get("tag", "")) >= tag

    def _bereinige(self) -> None:
        self._schreiber.bereinige()  # Vorzustände und Papierkorb; schreibt die Journalzeilen selbst
        entfernt: list[str] = []
        self._verlauf.bereinige(lambda pfad: entfernt.append(f"wortlaut/{pfad.name}"))
        self._schreiber.journal_loeschungen(entfernt)
        self._verlauf.gleiche_index_ab()
        for gleiche in self._gleiche_ab:
            gleiche()

    def _pruefe_journal(self) -> None:
        """Das Journal wird nie gelöscht; ab 50 MB gibt es genau einen Hinweis (Vermerk in ``stand.json``)."""
        stand = self._schreiber.stand_wert(STAND_SCHLUESSEL)
        stand = stand if isinstance(stand, dict) else {}
        if stand.get("journal_gemeldet"):
            return
        ordner = self._schreiber.gk / "journal"
        groesse = sum(p.stat().st_size for p in ordner.glob("*") if p.is_file()) if ordner.is_dir() else 0
        if groesse <= JOURNAL_GRENZE_BYTES:
            return
        text = (f"Gedächtnis: Das Journal ist größer als {JOURNAL_GRENZE_BYTES // 1024 // 1024} MB. Es wird nie "
                "gelöscht; der Mensch kann es bei Gelegenheit auslagern.")
        if self._melde is not None:
            self._melde(text)
        else:
            self._hinweise.append(text)
        self._schreiber.stand_setze(STAND_SCHLUESSEL, {**stand, "journal_gemeldet": True})
