"""Probe-Adapter (TASK-087): Fake-Modell für ``python -m jarvis --fake`` – ohne Schlüssel, ohne Netz, ohne Kosten.

Antwortet je Anfrage im vorgeschriebenen Format (``<sprechtext>``, ``<anzeige>``, ``<meta>``), passend zur letzten
Nutzernachricht. Die Nutzung (Tokens) wird aus der Länge geschätzt, damit Kostenanzeige und Kostengrenze auch im
Fake-Lauf durchlaufen. Es ist kein Modell: die Antworten sind Platzhalter.
"""

from __future__ import annotations

import json
import time
from collections.abc import Iterator

from jarvis.model.port import (
    Abbruchsignal,
    Abgebrochen,
    Ereignis,
    Fertig,
    ModellAnfrage,
    Nutzung,
    TextTeil,
)

_ZEICHEN_JE_TOKEN = 3.5
_STUECK = 12


def antwort_xml(sprechtext: str, anzeige: str = "", *, rueckfrage: bool = False, thema: str = "Probe") -> str:
    meta = {"modus": "kurz", "thema": thema[:60], "rueckfrage": rueckfrage, "sicherheit": 0.9, "eskalation": None,
            "thema_abgeschlossen": True, "lokale_aktion": None}
    return (f"<sprechtext>{sprechtext}</sprechtext><anzeige>{anzeige}</anzeige>"
            f"<meta>{json.dumps(meta, ensure_ascii=False)}</meta>")


def _ohne_markierungen(text: str) -> str:
    return " ".join(text.replace("<", " ").replace(">", " ").split())[:200]


class ProbeAdapter:
    """Erfüllt ``ModellAdapter``; ``verzoegerung_s`` simuliert die Wartezeit auf das erste Stück."""

    def __init__(self, verzoegerung_s: float = 0.2) -> None:
        self._verzoegerung_s = verzoegerung_s

    def sende(self, anfrage: ModellAnfrage, abbruch: Abbruchsignal) -> Iterator[Ereignis]:
        frage = _ohne_markierungen(anfrage.prompt.nachrichten[-1].text) if anfrage.prompt.nachrichten else ""
        sprechtext = f"Das ist eine Probeantwort des Fake-Modells. Du hast gefragt: {frage}"
        text = antwort_xml(sprechtext, f"## Fake-Modell\n\nFrage: {frage}\n\nEchte Antworten gibt es nur mit "
                                       "Schlüssel und ohne --fake.")
        eingabe = round((len(anfrage.prompt.fest) + len(anfrage.prompt.variabel) + len(frage)) / _ZEICHEN_JE_TOKEN)
        nutzung = Nutzung(eingabe=eingabe, ausgabe=round(len(text) / _ZEICHEN_JE_TOKEN))
        if self._verzoegerung_s:
            time.sleep(self._verzoegerung_s)
        for start in range(0, len(text), _STUECK):
            if abbruch.abgebrochen:
                yield Abgebrochen(Nutzung(eingabe=eingabe))
                return
            yield TextTeil(text[start:start + _STUECK])
        yield Fertig(nutzung, "end_turn")
