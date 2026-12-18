"""Anthropic-Adapter (ARCH-002): einzige Stelle, an der das Anbieter-SDK importiert wird (SWR-CORE-014).

Messages-API mit Streaming; der feste Prompt-Anfang wird für Prompt-Caching markiert. Keine automatischen
Wiederholungen im SDK (``max_retries=0``) – Wiederholungen entscheidet der Orchestrator. Fehlermeldungen
enthalten nur den Klassennamen, nie Text des SDK (könnte Anfragedaten enthalten).
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from typing import Any

import anthropic

from jarvis.config.schema import Zeitlimits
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
from jarvis.sec.geheimnisse import Geheimnisquelle

SCHLUESSEL = "ANTHROPIC_API_KEY"

# Reihenfolge zählt: Unterklassen vor Oberklassen.
_FEHLERARTEN: tuple[tuple[type[BaseException], str], ...] = (
    (anthropic.APITimeoutError, "zeitlimit"),
    (anthropic.APIConnectionError, "offline"),
    (anthropic.RateLimitError, "ueberlastet"),
    (anthropic.InternalServerError, "ueberlastet"),
    (anthropic.AuthenticationError, "auth"),
    (anthropic.PermissionDeniedError, "auth"),
)


class AdapterFehler(RuntimeError):
    """Unerwartete Ausnahme im Adapter; nur der Klassenname, nie Text oder Ursache (könnte Anfragedaten enthalten)."""


def _ist_ueberlastet(exc: BaseException) -> bool:
    """Überlastung mitten im Strom kommt mit HTTP 200 als Fehlerereignis im Körper (``overloaded_error``)."""
    body = getattr(exc, "body", None)
    fehler = body.get("error") if isinstance(body, dict) else None
    return isinstance(fehler, dict) and fehler.get("type") == "overloaded_error"


def _fehler(exc: BaseException) -> Fehler:
    if _ist_ueberlastet(exc):
        return Fehler("ueberlastet", type(exc).__name__)
    art = next((a for cls, a in _FEHLERARTEN if isinstance(exc, cls)), "ungueltig")
    return Fehler(art, type(exc).__name__)


class AnthropicAdapter:
    def __init__(self, client: Any, *, gesamt_s: float = 60.0, monotonic: Callable[[], float] = time.monotonic) -> None:
        self._client = client
        self._gesamt_s = gesamt_s
        self._monotonic = monotonic

    def __repr__(self) -> str:
        return f"AnthropicAdapter(gesamt_s={self._gesamt_s})"

    @staticmethod
    def _parameter(anfrage: ModellAnfrage) -> dict[str, Any]:
        prompt = anfrage.prompt
        system: list[dict[str, Any]] = [{"type": "text", "text": prompt.fest, "cache_control": {"type": "ephemeral"}}]
        if prompt.variabel:
            system.append({"type": "text", "text": prompt.variabel})
        parameter: dict[str, Any] = {
            "model": anfrage.modell_id,
            "max_tokens": anfrage.max_tokens,
            "system": system,
            "messages": [{"role": n.rolle, "content": n.text} for n in prompt.nachrichten],
            "stream": True,
        }
        # Thinking und Effort je Ebene (TASK-064): Dialog-Ebene ohne Thinking, Effort low – sonst denkt Haiku 5.5
        # standardmäßig, das erste Token kommt spät und Ausgabe-Tokens fehlen für die Antwort (SPIKE-063).
        parameter["thinking"] = {"type": "disabled" if anfrage.denken == "aus" else "adaptive"}
        if anfrage.effort is not None:
            parameter["output_config"] = {"effort": anfrage.effort}
        return parameter

    def sende(self, anfrage: ModellAnfrage, abbruch: Abbruchsignal) -> Iterator[Ereignis]:
        if abbruch.abgebrochen:
            yield Abgebrochen()
            return
        start = self._monotonic()
        try:
            strom = self._client.messages.create(**self._parameter(anfrage))
        except anthropic.APIError as exc:
            yield _fehler(exc)
            return
        except Exception as exc:
            raise AdapterFehler(type(exc).__name__) from None
        abbruch.bei_abbruch(strom.close)
        eingabe = ausgabe = cache_lesen = cache_schreiben = 0
        stop_grund = ""

        def nutzung() -> Nutzung:
            return Nutzung(eingabe, ausgabe, cache_lesen, cache_schreiben)

        try:
            for ereignis in strom:
                if abbruch.abgebrochen:
                    yield Abgebrochen(nutzung())
                    return
                if self._monotonic() - start > self._gesamt_s:
                    yield Fehler("zeitlimit", "Gesamtzeit überschritten")
                    return
                if ereignis.type == "message_start":
                    u = ereignis.message.usage
                    eingabe = u.input_tokens
                    cache_lesen = u.cache_read_input_tokens or 0
                    cache_schreiben = u.cache_creation_input_tokens or 0
                elif ereignis.type == "content_block_delta" and ereignis.delta.type == "text_delta":
                    yield TextTeil(ereignis.delta.text)
                elif ereignis.type == "message_delta":
                    ausgabe = ereignis.usage.output_tokens
                    stop_grund = ereignis.delta.stop_reason or stop_grund
        except Exception as exc:
            if abbruch.abgebrochen:
                yield Abgebrochen(nutzung())
                return
            if not isinstance(exc, anthropic.APIError):
                raise AdapterFehler(type(exc).__name__) from None
            yield _fehler(exc)
            return
        finally:
            abbruch.abmelden(strom.close)
            strom.close()
        yield Fertig(nutzung(), stop_grund)


def erzeuge(
    geheimnisse: Geheimnisquelle,
    zeitlimits: Zeitlimits,
    *,
    client_klasse: Callable[..., Any] = anthropic.Anthropic,
) -> AnthropicAdapter:
    """Baut den Adapter; der Schlüssel kommt nur aus der Geheimnisquelle (ARCH-024)."""
    client = client_klasse(
        api_key=geheimnisse.hole(SCHLUESSEL),
        max_retries=0,
        timeout=anthropic.Timeout(zeitlimits.gesamt, connect=zeitlimits.verbindung, read=zeitlimits.erstes_token),
    )
    return AnthropicAdapter(client, gesamt_s=zeitlimits.gesamt)
