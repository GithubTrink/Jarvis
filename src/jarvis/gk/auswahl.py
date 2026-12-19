"""Auswahl des Modells aus dem Katalog (TASK-120, ARCH-053, Konzept §6.6).

Kandidaten = Katalog ∩ frei ∩ nicht gesperrt ∩ Kontext ≥ ``kontext_min``. Ordnung: Rang in ``bevorzugt``
(Muster mit ``*``), zuletzt erfolgreich, größerer Kontext. Der erste Kandidat bleibt „klebend“, bis er ausfällt oder
nicht mehr zulässig ist.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Mapping
from datetime import datetime

from jarvis.config.schema import GedaechtnisKiKonf
from jarvis.gk.katalog import ist_frei


def _muster(text: str) -> re.Pattern[str]:
    return re.compile("".join(".*" if c == "*" else re.escape(c) for c in text), re.DOTALL)


class Auswahl:
    def __init__(self, konf: GedaechtnisKiKonf) -> None:
        self._nur_frei = konf.zugang.nur_freie_modelle
        self._kontext_min = konf.modelle.kontext_min
        self._bevorzugt = [_muster(m) for m in konf.modelle.bevorzugt]
        self._gesperrt = [_muster(m) for m in konf.modelle.gesperrt]
        self._klebend: str | None = None

    def _rang(self, kennung: str) -> int:
        return next((i for i, m in enumerate(self._bevorzugt) if m.fullmatch(kennung)), len(self._bevorzugt))

    def zulaessig(self, eintrag: Mapping) -> bool:
        """Prüfung des **aktuellen** Katalogeintrags; vor jedem Aufruf anzuwenden (kein Preiswechsel ohne Wirkung)."""
        kennung = str(eintrag["id"])
        return ((ist_frei(dict(eintrag)) or not self._nur_frei)
                and not any(m.fullmatch(kennung) for m in self._gesperrt)
                and int(eintrag.get("kontext") or 0) >= self._kontext_min)

    def kandidaten(self, katalog: list[dict], erfolge: Mapping[str, datetime],
                   ausschluss: Collection[str] = (), dauern: Mapping[str, float] | None = None) -> list[dict]:
        liste = [e for e in katalog if e["id"] not in ausschluss and self.zulaessig(e)]
        return sorted(liste, key=lambda e: (
            self._rang(e["id"]),
            -(erfolge[e["id"]].timestamp() if e["id"] in erfolge else float("-inf")),
            -int(e.get("kontext") or 0),
            (dauern or {}).get(e["id"], float("inf")),  # kürzere gemessene Antwortzeit zuerst
            e["id"],
        ))

    def waehle(self, katalog: list[dict], erfolge: Mapping[str, datetime],
               ausschluss: Collection[str] = (), dauern: Mapping[str, float] | None = None) -> dict | None:
        liste = self.kandidaten(katalog, erfolge, ausschluss, dauern)
        if self._klebend is not None:
            for e in liste:
                if e["id"] == self._klebend:
                    return e
        if not liste:
            self._klebend = None
            return None
        self._klebend = liste[0]["id"]
        return liste[0]

    def ausgefallen(self, kennung: str) -> None:
        if self._klebend == kennung:
            self._klebend = None
