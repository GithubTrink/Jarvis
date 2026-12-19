"""Zweiteiliges Antwortformat: Streaming-Parser für ``<sprechtext>``, ``<anzeige>``, ``<meta>``.

Sprechtext wird stückweise sofort weitergegeben; nach Stromende wird das Objekt zusammengesetzt und gegen
``modell-antwort.schema.json`` geprüft (FormatChecker aktiv, Auflage A-3). Eine ungültige
Antwort wird verworfen; der bis dahin gesammelte Sprechtext bleibt als reiner Text erhalten.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date
from functools import cache
from importlib import resources
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

SCHEMA_DATEI = "modell-antwort.schema.json"
MAX_SPRECHTEXT = 4000  # wie maxLength im Schema; beim Streamen erzwungen
# Zeichen; aus dem Schema: 50 Schritte je bis 600 + 4000 Zeichen (rund 230 000) plus Reserve für Escape-Zeichen.
# Gegen Verschachtelung schützt das Abfangen von RecursionError, nicht diese Grenze.
MAX_META = 500_000

_ABSCHNITTE = ("sprechtext", "anzeige", "meta")
_OEFFNER = {f"<{name}>": name for name in _ABSCHNITTE}
_ESKALATION = "<eskalation"
_ESKALATION_MUSTER = re.compile(r'<eskalation\s+ebene="(ebene_2|ebene_3)"\s+grund="([^"<>]{0,200})"\s*/>')
_MAX_MARKE = 300


@cache
def schema() -> dict[str, Any]:
    return json.loads((resources.files("jarvis.model") / SCHEMA_DATEI).read_text(encoding="utf-8"))


def _ablehnen(konstante: str) -> None:
    raise ValueError(f"{konstante} ist kein gültiger JSON-Wert")


_DATUM = re.compile(r"\d{4}-\d{2}-\d{2}", re.ASCII)


def _ist_datum(wert: object) -> bool:
    """Eigene Datumsprüfung nur mit der Standardbibliothek (A-3), unabhängig von optionalen jsonschema-Paketen."""
    if not isinstance(wert, str):
        return True
    if not _DATUM.fullmatch(wert):
        return False
    try:
        date.fromisoformat(wert)
    except ValueError:
        return False
    return True


@cache
def _validator() -> Draft202012Validator:
    pruefer = FormatChecker(formats=())
    pruefer.checks("date")(_ist_datum)
    return Draft202012Validator(schema(), format_checker=pruefer)


def pruefe(objekt: object) -> list[str]:
    """Fehler des Objekts gegen das Antwortschema; leere Liste = gültig."""
    return [
        f"{'/'.join(str(p) for p in f.absolute_path) or '(wurzel)'}: {f.message}"
        for f in _validator().iter_errors(objekt)
    ]


@dataclass(frozen=True)
class Sprechtext:
    text: str


@dataclass(frozen=True)
class Eskalation:
    ebene: str
    grund: str


@dataclass(frozen=True)
class Antwort:
    objekt: dict[str, Any]
    verworfen: str = ""


@dataclass(frozen=True)
class Ungueltig:
    grund: str
    sprechtext: str
    verworfen: str = ""


def _rest_praefix(text: str, marke: str) -> int:
    """Länge des längsten Endes von ``text``, das ein Anfang von ``marke`` ist."""
    for n in range(min(len(text), len(marke) - 1), 0, -1):
        if marke.startswith(text[-n:]):
            return n
    return 0


_MARKEN = (*_OEFFNER, _ESKALATION)


def _verwerf_laenge(puffer: str) -> int:
    """Länge des Anfangs, der sicher kein Abschnittsanfang ist: bis zum nächsten möglichen Anfang (linear)."""
    j = puffer.find("<", 1)
    while j >= 0:
        if any(puffer.startswith(m, j) for m in _MARKEN):
            return j
        if len(puffer) - j < max(map(len, _MARKEN)) and any(m.startswith(puffer[j:]) for m in _MARKEN):
            return j
        j = puffer.find("<", j + 1)
    return len(puffer)


ARTEN = ("frage", "auftrag", "gespraech", "merken", "rueckfrage", "sonstiges")


def _entferne_ungueltige_metadaten(meta: dict) -> None:
    """``tags`` und ``art`` sind optional (Stufe 1a): Ungültiges entfällt, die Antwort bleibt gültig und der Kern bildet
    die Tags lokal (Rückfall). Die Regeln entsprechen dem Schema (1–5 eindeutige Zeichenketten der Länge 2–40)."""
    tags = meta.get("tags")
    if "tags" in meta and not (
            isinstance(tags, list) and 1 <= len(tags) <= 5 and len(set(map(str, tags))) == len(tags)
            and all(isinstance(t, str) and 2 <= len(t) <= 40 for t in tags)):
        del meta["tags"]
    if "art" in meta and meta["art"] not in ARTEN:
        del meta["art"]


class AntwortParser:
    def __init__(self) -> None:
        self._puffer = ""
        self._abschnitt: str | None = None
        self._teile: dict[str, list[str]] = {}
        self._geschlossen: set[str] = set()
        self._fehler: list[str] = []
        self._verworfen: list[str] = []
        self._eskalation: Eskalation | None = None
        self._sprech_laenge = 0

    def fuettere(self, stueck: str) -> list[Sprechtext | Eskalation]:
        if self._eskalation is not None:
            return []
        self._puffer += stueck
        aus: list[Sprechtext | Eskalation] = []
        while self._puffer:
            if self._abschnitt is None:
                if not self._ausserhalb(aus):
                    break
            elif not self._innerhalb(aus):
                break
        return aus

    def _ausserhalb(self, aus: list) -> bool:
        """Verarbeitet Text außerhalb eines Abschnitts; False = auf weitere Stücke warten."""
        puffer = self._puffer
        i = puffer.find("<")
        if i < 0:
            self._verwerfe(puffer, len(puffer))
            return False
        if i:
            self._verwerfe(puffer[:i], i)
            return True
        for marke, name in _OEFFNER.items():
            if puffer.startswith(marke):
                if name in self._teile:
                    self._fehler.append(f"Abschnitt {name} doppelt")
                self._teile.setdefault(name, [])
                self._abschnitt = name
                self._puffer = puffer[len(marke) :]
                return True
        if puffer.startswith(_ESKALATION):
            treffer = _ESKALATION_MUSTER.match(puffer)
            if treffer and not self._teile:
                self._eskalation = Eskalation(treffer.group(1), treffer.group(2))
                aus.append(self._eskalation)
                self._puffer = ""
                return False
            if treffer:
                self._verwerfe(treffer.group(0), treffer.end())
                return True
            if ">" not in puffer and len(puffer) <= _MAX_MARKE:
                return False
        elif any(m.startswith(puffer) for m in (*_OEFFNER, _ESKALATION)):
            return False
        n = _verwerf_laenge(puffer)
        self._verwerfe(puffer[:n], n)
        return True

    def _innerhalb(self, aus: list) -> bool:
        name = self._abschnitt
        assert name is not None
        schluss = f"</{name}>"
        j = self._puffer.find(schluss)
        if j >= 0:
            self._gib(self._puffer[:j], aus)
            self._puffer = self._puffer[j + len(schluss) :]
            self._geschlossen.add(name)
            self._abschnitt = None
            return True
        n = len(self._puffer) - _rest_praefix(self._puffer, schluss)
        self._gib(self._puffer[:n], aus)
        self._puffer = self._puffer[n:]
        return False

    def _gib(self, text: str, aus: list) -> None:
        if not text:
            return
        assert self._abschnitt is not None
        if self._abschnitt == "sprechtext":
            text = text[: max(MAX_SPRECHTEXT - self._sprech_laenge, 0)]
            if not text:
                return
            self._sprech_laenge += len(text)
            aus.append(Sprechtext(text))
        self._teile[self._abschnitt].append(text)

    def _verwerfe(self, text: str, laenge: int) -> None:
        self._verworfen.append(text)
        self._puffer = self._puffer[laenge:]

    def ende(self) -> Antwort | Ungueltig | Eskalation:
        if self._eskalation is not None:
            return self._eskalation
        if self._abschnitt is not None:
            self._teile[self._abschnitt].append(self._puffer)
        else:
            self._verworfen.append(self._puffer)
        self._puffer = ""
        sprechtext = "".join(self._teile.get("sprechtext", ())).strip()
        verworfen = "".join(self._verworfen).strip()

        def ungueltig(grund: str) -> Ungueltig:
            return Ungueltig(grund, sprechtext, verworfen)

        if self._fehler:
            return ungueltig("; ".join(self._fehler))
        for name in _ABSCHNITTE:
            if name not in self._geschlossen:
                return ungueltig(f"Abschnitt {name} fehlt oder ist nicht geschlossen")
        meta_text = "".join(self._teile["meta"])
        if len(meta_text) > MAX_META:
            return ungueltig("meta ist zu lang")
        try:
            meta = json.loads(meta_text, parse_constant=_ablehnen)
        except ValueError as exc:
            return ungueltig(f"meta ist kein JSON: {exc}")
        except RecursionError:
            return ungueltig("meta ist zu tief verschachtelt")
        objekt = {"sprechtext": sprechtext, "anzeige": "".join(self._teile["anzeige"]).strip(), "meta": meta}
        if isinstance(meta, dict):
            _entferne_ungueltige_metadaten(meta)
        fehler = pruefe(objekt)
        if fehler:
            return ungueltig("; ".join(fehler))
        return Antwort(objekt, verworfen)
