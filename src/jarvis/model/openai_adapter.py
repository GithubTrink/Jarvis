"""Adapter für OpenAI-kompatible Dienste (TASK-120, ARCH-053): ``POST <basis_url>/chat/completions`` mit Datenstrom.

Derselbe Code bedient OpenRouter und später einen lokalen Dienst. Gesendet werden nur ``Authorization`` und die
nötigen Standardkopfzeilen – keine Projekt- oder Personennamen (Konzept §6.1). Fehlertexte des Anbieters werden auf
500 Zeichen gekürzt; geschwärzt werden sie vom Port (``Modell``) bzw. vom Zugang. Der Schlüssel steht nie in
``repr`` oder Meldungen.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Iterator
from typing import Any

from jarvis.model.http import httpx, neuer_client
from jarvis.model.port import (
    Abbruchsignal,
    Abgebrochen,
    Ereignis,
    Fehler,
    Fertig,
    ModellAnfrage,
    Nutzung,
    TextTeil,
)

VERBINDUNG_S = 10.0
LESEN_S = 60.0
MELDUNG_MAX = 500
ANTWORT_MAX_BYTES = 2 * 1024 * 1024  # Gesamtgröße eines Datenstroms (SEC-F-13)
ZEILE_MAX_BYTES = 256 * 1024  # eine einzelne Zeile ohne Umbruch
FEHLERKOERPER_MAX_BYTES = MELDUNG_MAX * 4  # reicht für 500 Zeichen in UTF-8


def _zeilen(antwort: Any) -> Iterator[str | None]:
    """Zeilen des Datenstroms mit Größengrenzen; ``None`` (danach Ende), wenn Zeile oder Gesamtgröße zu groß sind."""
    puffer = b""
    gesamt = 0
    for teil in antwort.iter_bytes():
        gesamt += len(teil)
        if gesamt > ANTWORT_MAX_BYTES:
            yield None
            return
        puffer += teil
        while (i := puffer.find(b"\n")) >= 0:
            zeile, puffer = puffer[:i], puffer[i + 1:]
            if len(zeile) > ZEILE_MAX_BYTES:
                yield None
                return
            yield zeile.rstrip(b"\r").decode("utf-8", "replace")
        if len(puffer) > ZEILE_MAX_BYTES:
            yield None
            return
    if puffer:
        yield puffer.rstrip(b"\r").decode("utf-8", "replace")


def _fehlertext(antwort: Any) -> str:
    """Liest vom Fehlerkörper nur so viel, wie für die gekürzte Meldung nötig ist."""
    teile: list[bytes] = []
    gelesen = 0
    for teil in antwort.iter_bytes():
        teile.append(teil[: FEHLERKOERPER_MAX_BYTES - gelesen])
        gelesen += len(teile[-1])
        if gelesen >= FEHLERKOERPER_MAX_BYTES:
            break
    return b"".join(teile).decode("utf-8", "replace")[:MELDUNG_MAX]


def _art(status: int) -> str:
    """Abbildung auf die Fehlerarten des Ports (Konzept §6.5)."""
    if status in (401, 403):
        return "auth"
    if status in (402, 408, 429) or status >= 500:
        return "ueberlastet"
    return "ungueltig"


def _warte_s(antwort: Any) -> float | None:
    try:
        wert = float(antwort.headers.get("retry-after", ""))
    except ValueError:
        return None
    return wert if 0 <= wert < 86400 else None


def _zahl(wert: Any, sonst: int) -> int:
    return wert if isinstance(wert, int) and not isinstance(wert, bool) and wert >= 0 else sonst


class OpenAIKompatibelAdapter:
    def __init__(self, client: Any, basis_url: str, schluessel: str, *, ohne_training: bool = False,
                 gesamt_s: float = 120.0, monotonic: Callable[[], float] = time.monotonic) -> None:
        self._client = client
        self._url = basis_url.rstrip("/") + "/chat/completions"
        self._schluessel = schluessel
        self._ohne_training = ohne_training
        self._gesamt_s = gesamt_s
        self._monotonic = monotonic

    def __repr__(self) -> str:
        return f"OpenAIKompatibelAdapter(url={self._url!r}, gesamt_s={self._gesamt_s})"

    def _koerper(self, anfrage: ModellAnfrage) -> dict[str, Any]:
        prompt = anfrage.prompt
        system = prompt.fest + (f"\n\n{prompt.variabel}" if prompt.variabel else "")
        koerper: dict[str, Any] = {
            "model": anfrage.modell_id,
            "max_tokens": anfrage.max_tokens,
            "messages": [{"role": "system", "content": system},
                         *({"role": n.rolle, "content": n.text} for n in prompt.nachrichten)],
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        if self._ohne_training:
            koerper["provider"] = {"data_collection": "deny"}
        return koerper

    def sende(self, anfrage: ModellAnfrage, abbruch: Abbruchsignal) -> Iterator[Ereignis]:
        if abbruch.abgebrochen:
            yield Abgebrochen()
            return
        start = self._monotonic()
        kopf = {"Authorization": "Bearer " + self._schluessel, "Content-Type": "application/json",
                "Accept": "text/event-stream"}
        try:
            with self._client.stream("POST", self._url, headers=kopf, json=self._koerper(anfrage)) as antwort:
                abbruch.bei_abbruch(antwort.close)
                try:
                    yield from self._lies(antwort, abbruch, start)
                finally:
                    abbruch.abmelden(antwort.close)
        except httpx.TimeoutException:
            yield Fehler("zeitlimit", "Zeitlimit")
        except httpx.TransportError as exc:
            if abbruch.abgebrochen:
                yield Abgebrochen()
            else:
                yield Fehler("offline", type(exc).__name__)

    def _lies(self, antwort: Any, abbruch: Abbruchsignal, start: float) -> Iterator[Ereignis]:
        if antwort.status_code != 200:
            text = _fehlertext(antwort)
            yield Fehler(_art(antwort.status_code), text, antwort.status_code, _warte_s(antwort))
            return
        eingabe = ausgabe = 0
        stop_grund = ""
        fertig = False
        for zeile in _zeilen(antwort):
            if zeile is None:
                yield Fehler("ungueltig", "Antwort zu groß")
                return
            if abbruch.abgebrochen:
                yield Abgebrochen(Nutzung(eingabe, ausgabe))
                return
            if self._monotonic() - start > self._gesamt_s:
                yield Fehler("zeitlimit", "Gesamtzeit überschritten")
                return
            if not zeile.startswith("data:"):
                continue  # Kommentare (": PROCESSING") und Leerzeilen
            daten = zeile[5:].strip()
            if daten == "[DONE]":
                fertig = True
                break
            try:
                block = json.loads(daten)
            except ValueError:
                yield Fehler("ungueltig", "Datenzeile nicht lesbar")
                return
            if not isinstance(block, dict):
                yield Fehler("ungueltig", "Datenzeile nicht lesbar")
                return
            if "error" in block:
                fehler = block["error"] if isinstance(block["error"], dict) else {}
                # Anbieterfehler nach Beginn des Stroms: immer „wie 5xx“ (Konzept §6.5), ohne Status: ein Code im
                # Strom darf keine Konto- oder Schlüsselfolgen (401, 402) auslösen
                yield Fehler("ueberlastet", str(fehler.get("message", ""))[:MELDUNG_MAX])
                return
            for wahl in block.get("choices") or []:
                text = (wahl.get("delta") or {}).get("content")
                if isinstance(text, str) and text:
                    yield TextTeil(text)
                stop_grund = wahl.get("finish_reason") or stop_grund
            nutzung = block.get("usage")
            if isinstance(nutzung, dict):
                eingabe = _zahl(nutzung.get("prompt_tokens"), eingabe)
                ausgabe = _zahl(nutzung.get("completion_tokens"), ausgabe)
        if not fertig:  # Datenstrom ohne [DONE] ist abgebrochen worden, kein Erfolg (F-08)
            yield Fehler("ueberlastet", "Datenstrom unvollständig")
            return
        yield Fertig(Nutzung(eingabe, ausgabe), stop_grund)


def erzeuge(basis_url: str, schluessel: str, *, ohne_training: bool = False, transport: Any = None,
            gesamt_s: float = 120.0) -> OpenAIKompatibelAdapter:
    """Baut den Adapter mit den Zeitlimits 10 s Verbindung / 60 s Lesen (Konzept §6.1)."""
    client = neuer_client(httpx.Timeout(LESEN_S, connect=VERBINDUNG_S), transport)
    return OpenAIKompatibelAdapter(client, basis_url, schluessel, ohne_training=ohne_training, gesamt_s=gesamt_s)
