"""Katalog der Modelle des freien Zugangs (TASK-120, ARCH-053, Konzept §6.3).

Der Katalog ist **fremder Inhalt**: Größenobergrenze, Schemaprüfung, Kennung gegen ein enges Zeichenmuster, nur wenige
Felder werden behalten. Nichts daraus gelangt in einen Prompt. Der Abruf geht ohne Schlüssel hinaus.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import tempfile
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from jarvis.core.uhr import Uhr
from jarvis.model.http import httpx

MAX_BYTES = 5 * 1024 * 1024
MAX_ALTER = timedelta(days=7)
KENNUNG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$")
_PARAMETER = re.compile(r"^[a-z_]{1,40}$")
_PREIS = re.compile(r"^-?\d{1,3}(\.\d{1,12})?([eE]-?\d{1,3})?$")
ABRUF_ZEITLIMIT_S = 20.0  # Abruf des Katalogs, getrennt vom Chat
ABRUF_PAUSE = timedelta(minutes=5)  # nach einem Fehlschlag wird nicht bei jeder Anfrage neu abgerufen (F-07)
_WEITERE_PREISE_MAX = 20


class KatalogFehler(Exception):
    """Der Katalog konnte nicht abgerufen oder gelesen werden (ohne Inhalte der Antwort)."""


def _preis(wert: object) -> str | None:
    if isinstance(wert, int | float) and not isinstance(wert, bool):
        wert = repr(wert)
    return wert if isinstance(wert, str) and _PREIS.match(wert) else None


def _hauptpreis(wert: object) -> str | None:
    """Fehlt der Preis (nicht vorhanden oder ``null``), ist es ``None``; ist er unlesbar, ``"?"`` (nicht frei, F-14)."""
    return None if wert is None else _preis(wert) or "?"


def _zahl(wert: object) -> float | None:
    try:
        zahl = float(wert)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return zahl if zahl == zahl and abs(zahl) != float("inf") else None


def ist_frei(eintrag: dict) -> bool:
    """Frei: beide Preise sind 0, oder es ist kein Preis genannt und die Kennung endet auf ``:free``.

    Ein Preis ungleich 0 (oder nicht lesbar) gewinnt immer gegen den Namen; so kann kein Preiswechsel Kosten auslösen.
    Das gilt für **alle** genannten Preisfelder (``request``, ``image``, ``web_search``, ``internal_reasoning`` …),
    nicht nur für Prompt und Completion (SEC-F-14).
    """
    weitere = eintrag.get("preise_weitere")
    if not isinstance(weitere, dict):
        weitere = {}
    if any(_zahl(wert) != 0.0 for wert in weitere.values()):
        return False
    roh = (eintrag.get("preis_prompt"), eintrag.get("preis_completion"))
    if tuple(_zahl(x) for x in roh) == (0.0, 0.0):
        return True
    return roh == (None, None) and str(eintrag.get("id", "")).endswith(":free")


def _weitere_preise(preise: dict) -> dict[str, str]:
    """Alle Preisfelder außer Prompt/Completion; Unlesbares wird ``"?"`` (gilt als nicht frei)."""
    ergebnis: dict[str, str] = {}
    for feld, wert in preise.items():
        if feld in ("prompt", "completion"):
            continue
        if len(ergebnis) >= _WEITERE_PREISE_MAX:
            ergebnis["?"] = "?"
            break
        name = re.sub(r"[^a-z0-9_]", "_", feld.lower())[:40] if isinstance(feld, str) else ""
        schluessel = name or "feld"
        n = 1
        # Kollisionen eindeutig machen (SEC-F-24, SEC-F-27); „prompt“/„completion“ gehören den Hauptpreisen
        while schluessel in ergebnis or schluessel in ("prompt", "completion"):
            n += 1
            schluessel = f"{name or 'feld'}_{n}"
        ergebnis[schluessel] = _preis(wert) or "?"
    return ergebnis


def _eintrag(roh: object) -> dict | None:
    if not isinstance(roh, dict):
        return None
    kennung = roh.get("id")
    if not isinstance(kennung, str) or not KENNUNG.match(kennung) or ".." in kennung:
        return None
    name = roh.get("name")
    name = " ".join(name.split())[:100] if isinstance(name, str) else kennung
    kontext = roh.get("context_length")
    preise = roh.get("pricing") if isinstance(roh.get("pricing"), dict) else {}
    parameter = roh.get("supported_parameters")
    return {
        "id": kennung,
        "name": "".join(c for c in name if c.isprintable()),
        "kontext": kontext if isinstance(kontext, int) and not isinstance(kontext, bool) and kontext >= 0 else 0,
        "preis_prompt": _hauptpreis(preise.get("prompt")),
        "preis_completion": _hauptpreis(preise.get("completion")),
        "preise_weitere": _weitere_preise(preise),
        "parameter": [p for p in parameter[:50] if isinstance(p, str) and _PARAMETER.match(p)]
        if isinstance(parameter, list) else [],
    }


def lese_katalog(roh: bytes) -> list[dict]:
    """Prüft die Antwort des Dienstes und liefert die behaltenen Felder; sonst ``KatalogFehler``."""
    try:
        daten = json.loads(roh)
    except ValueError:
        raise KatalogFehler("Katalog nicht lesbar") from None
    liste = daten.get("data") if isinstance(daten, dict) else None
    if not isinstance(liste, list):
        raise KatalogFehler("Katalog hat nicht die erwartete Form")
    return [e for e in (_eintrag(x) for x in liste) if e is not None]


def http_abruf(client: Any, basis_url: str) -> bytes:
    """``GET <basis_url>/models`` ohne Schlüssel, höchstens ``MAX_BYTES``."""
    try:
        with client.stream("GET", basis_url.rstrip("/") + "/models", headers={"Accept": "application/json"}) as antwort:
            if antwort.status_code != 200:
                raise KatalogFehler(f"Katalogabruf: Status {antwort.status_code}")
            teile, gesamt = [], 0
            for teil in antwort.iter_bytes():
                gesamt += len(teil)
                if gesamt > MAX_BYTES:
                    raise KatalogFehler("Katalog ist zu groß")
                teile.append(teil)
    except httpx.HTTPError as exc:
        raise KatalogFehler(f"Katalogabruf: {type(exc).__name__}") from None
    return b"".join(teile)


# Schema der Ablage. 1: unlesbarer Hauptpreis wurde als ``None`` gespeichert (bei ``:free`` frei); 2: ``"?"`` (F-09)
SCHEMA = 2


class Katalog:
    def __init__(self, ordner: Path, uhr: Uhr, abruf: Callable[[], bytes], *, erneuern_h: float = 24.0) -> None:
        self._datei = Path(ordner) / "katalog.json"
        self._uhr = uhr
        self._abruf = abruf
        self._erneuern = timedelta(hours=erneuern_h)
        self._pause_bis: datetime | None = None

    def _gespeichert(self) -> tuple[datetime, list[dict]] | None:
        try:
            daten = json.loads(self._datei.read_text(encoding="utf-8"))
            # alte oder unbrauchbare Ablage: neu abrufen, bis dahin gilt nichts als frei
            if not isinstance(daten, dict) or daten.get("schema") != SCHEMA:
                return None
            zeit = datetime.fromisoformat(daten["abruf"])
            modelle = [e for e in (_eintrag({"id": m["id"], **_zurueck(m)}) for m in daten["modelle"]) if e]
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return None
        return zeit, modelle

    def laden(self, erzwingen: bool = False) -> list[dict] | None:
        """Katalog (aus der Ablage oder frisch); ``None``, wenn es keinen brauchbaren Stand gibt."""
        jetzt = self._uhr.jetzt()
        alt = self._gespeichert()
        if alt is not None and not erzwingen and jetzt - alt[0] < self._erneuern:
            return alt[1]
        zurueck = alt[1] if alt is not None and jetzt - alt[0] <= MAX_ALTER else None
        if self._pause_bis is not None and jetzt < self._pause_bis:
            return zurueck  # Pause nach Fehlschlag, auch bei ``erzwingen``
        try:
            modelle = lese_katalog(self._abruf())
        except KatalogFehler:
            self._pause_bis = jetzt + ABRUF_PAUSE
            return zurueck
        self._pause_bis = None
        self._speichere(jetzt, modelle)
        return modelle

    def _speichere(self, zeit: datetime, modelle: list[dict]) -> None:
        self._datei.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps({"schema": SCHEMA, "abruf": zeit.isoformat(), "modelle": modelle}, ensure_ascii=False)
        fd, temp = tempfile.mkstemp(prefix=".", suffix=".tmp", dir=self._datei.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as datei:
                datei.write(text)
                datei.flush()
                os.fsync(datei.fileno())
            os.chmod(temp, 0o600)
            os.replace(temp, self._datei)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(temp)
            raise


def _zurueck(m: dict) -> dict:
    """Gespeicherte Felder zurück in die Form der Dienstantwort, damit dieselbe Prüfung gilt."""
    return {"name": m.get("name"), "context_length": m.get("kontext"),
            "pricing": {**(m.get("preise_weitere") if isinstance(m.get("preise_weitere"), dict) else {}),
                        "prompt": m.get("preis_prompt"), "completion": m.get("preis_completion")},
            "supported_parameters": m.get("parameter")}
