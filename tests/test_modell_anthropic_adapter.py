"""TASK-018 / ARCH-002: Anthropic-Adapter gegen einen gefälschten Client (kein echter Aufruf, kein Netz).

Das Anbieter-SDK wird hier bewusst nicht importiert (SWR-CORE-014); die Fehlerklassen kommen über das
Adapter-Modul.
"""

from __future__ import annotations

import dataclasses
from types import SimpleNamespace as NS

import pytest

from jarvis.config.schema import Zeitlimits
from jarvis.model import anthropic_adapter as modul
from jarvis.model.anthropic_adapter import AnthropicAdapter, erzeuge
from jarvis.model.port import (
    Abbruchsignal,
    Abgebrochen,
    Fehler,
    Fertig,
    ModellAnfrage,
    Nachricht,
    Nutzung,
    Prompt,
    TextTeil,
)

PRAEFIX = "sk-ant" + "-"
KEY = PRAEFIX + "test-" + "Z" * 40


def _start(eingabe=12, lesen=100, schreiben=0):
    usage = NS(input_tokens=eingabe, cache_read_input_tokens=lesen, cache_creation_input_tokens=schreiben)
    return NS(type="message_start", message=NS(usage=usage))


def _text(t):
    return NS(type="content_block_delta", delta=NS(type="text_delta", text=t))


def _ende(ausgabe=5, grund="end_turn"):
    return NS(type="message_delta", delta=NS(stop_reason=grund), usage=NS(output_tokens=ausgabe))


STANDARD = [
    _start(),
    NS(type="content_block_start"),
    _text("<sprechtext>Hallo"),
    NS(type="content_block_delta", delta=NS(type="input_json_delta", partial_json="{}")),
    _text(".</sprechtext>"),
    NS(type="content_block_stop"),
    _ende(),
    NS(type="message_stop"),
]


class FalscherStrom:
    def __init__(self, ereignisse, fehler_nach=None, abbruch_nach=None, abbruch=None):
        self._ereignisse = list(ereignisse)
        self._fehler_nach = fehler_nach
        self._abbruch_nach = abbruch_nach
        self._abbruch = abbruch
        self.geschlossen = 0

    def __iter__(self):
        for i, e in enumerate(self._ereignisse):
            if self._fehler_nach is not None and i == self._fehler_nach[0]:
                raise self._fehler_nach[1]
            if self._abbruch_nach is not None and i == self._abbruch_nach:
                self._abbruch.abbrechen()
            if self.geschlossen:
                raise ConnectionError("Strom geschlossen")
            yield e

    def close(self):
        self.geschlossen += 1


class FalscherClient:
    def __init__(self, strom=None, fehler=None):
        self.aufrufe = []
        self._strom = strom if strom is not None else FalscherStrom(STANDARD)
        self._fehler = fehler
        self.messages = self

    def create(self, **kwargs):
        self.aufrufe.append(kwargs)
        if self._fehler is not None:
            raise self._fehler
        return self._strom


def _anfrage(variabel="") -> ModellAnfrage:
    prompt = Prompt(
        fest="Fester Anfang: System und Gedächtnis",
        variabel=variabel,
        nachrichten=(Nachricht("user", "Frage"), Nachricht("assistant", "Antwort"), Nachricht("user", "Noch eine")),
    )
    return ModellAnfrage("modell-klein", 1200, prompt)


def _fehler(name: str) -> Exception:
    cls = getattr(modul.anthropic, name)
    exc = cls.__new__(cls)
    Exception.__init__(exc, f"{name} mit Kopfzeile x-api-key")
    return exc


def test_anfrage_mit_streaming_und_prompt_caching_des_festen_anfangs():
    client = FalscherClient()
    list(AnthropicAdapter(client).sende(_anfrage(variabel="Steuerblock"), Abbruchsignal()))
    kw = client.aufrufe[0]
    assert kw["model"] == "modell-klein"
    assert kw["max_tokens"] == 1200
    assert kw["stream"] is True
    assert kw["system"] == [
        {"type": "text", "text": "Fester Anfang: System und Gedächtnis", "cache_control": {"type": "ephemeral"}},
        {"type": "text", "text": "Steuerblock"},
    ]
    assert kw["messages"] == [
        {"role": "user", "content": "Frage"},
        {"role": "assistant", "content": "Antwort"},
        {"role": "user", "content": "Noch eine"},
    ]


def test_ohne_variablen_teil_nur_der_feste_block():
    client = FalscherClient()
    list(AnthropicAdapter(client).sende(_anfrage(), Abbruchsignal()))
    assert len(client.aufrufe[0]["system"]) == 1


def test_strom_wird_in_ereignisse_uebersetzt():
    client = FalscherClient()
    ereignisse = list(AnthropicAdapter(client).sende(_anfrage(), Abbruchsignal()))
    assert ereignisse == [
        TextTeil("<sprechtext>Hallo"),
        TextTeil(".</sprechtext>"),
        Fertig(Nutzung(eingabe=12, ausgabe=5, cache_lesen=100, cache_schreiben=0), "end_turn"),
    ]
    assert client._strom.geschlossen >= 1


def test_fehlende_cache_angaben_zaehlen_als_null():
    usage = NS(input_tokens=3, cache_read_input_tokens=None, cache_creation_input_tokens=None)
    strom = FalscherStrom([NS(type="message_start", message=NS(usage=usage)), _ende(1, None)])
    ereignisse = list(AnthropicAdapter(FalscherClient(strom)).sende(_anfrage(), Abbruchsignal()))
    assert ereignisse == [Fertig(Nutzung(eingabe=3, ausgabe=1), "")]


@pytest.mark.parametrize(
    ("name", "art"),
    [
        ("APITimeoutError", "zeitlimit"),
        ("APIConnectionError", "offline"),
        ("RateLimitError", "ueberlastet"),
        ("OverloadedError", "ueberlastet"),
        ("InternalServerError", "ueberlastet"),
        ("AuthenticationError", "auth"),
        ("PermissionDeniedError", "auth"),
        ("BadRequestError", "ungueltig"),
    ],
)
def test_fehlerklassen_beim_aufruf(name, art):
    ereignisse = list(AnthropicAdapter(FalscherClient(fehler=_fehler(name))).sende(_anfrage(), Abbruchsignal()))
    assert len(ereignisse) == 1
    assert ereignisse[0].art == art
    # Keine Nachricht des SDK (könnte Kopfzeilen enthalten) – nur der Klassenname.
    assert ereignisse[0].meldung == name


def test_fehler_mitten_im_strom():
    strom = FalscherStrom(STANDARD, fehler_nach=(3, _fehler("APIConnectionError")))
    ereignisse = list(AnthropicAdapter(FalscherClient(strom)).sende(_anfrage(), Abbruchsignal()))
    assert ereignisse == [TextTeil("<sprechtext>Hallo"), Fehler("offline", "APIConnectionError")]
    assert strom.geschlossen >= 1


def test_fremder_fehler_ohne_abbruch_wird_weitergereicht():
    strom = FalscherStrom(STANDARD, fehler_nach=(1, RuntimeError("Programmfehler")))
    with pytest.raises(RuntimeError):
        list(AnthropicAdapter(FalscherClient(strom)).sende(_anfrage(), Abbruchsignal()))


def test_abbruch_schliesst_den_strom_sofort():
    abbruch = Abbruchsignal()
    strom = FalscherStrom(STANDARD, abbruch_nach=3, abbruch=abbruch)
    ereignisse = list(AnthropicAdapter(FalscherClient(strom)).sende(_anfrage(), abbruch))
    assert ereignisse[0] == TextTeil("<sprechtext>Hallo")
    assert ereignisse[-1] == Abgebrochen(Nutzung(eingabe=12, cache_lesen=100))
    assert strom.geschlossen >= 1


def test_abbruch_zwischen_ereignissen():
    abbruch = Abbruchsignal()
    adapter = AnthropicAdapter(FalscherClient())
    ereignisse = []
    for e in adapter.sende(_anfrage(), abbruch):
        ereignisse.append(e)
        abbruch.abbrechen()
    assert ereignisse == [TextTeil("<sprechtext>Hallo"), Abgebrochen(Nutzung(eingabe=12, cache_lesen=100))]


def test_abbruch_vor_dem_aufruf():
    abbruch = Abbruchsignal()
    abbruch.abbrechen()
    client = FalscherClient()
    assert list(AnthropicAdapter(client).sende(_anfrage(), abbruch)) == [Abgebrochen(Nutzung())]
    assert client.aufrufe == []


def test_gesamtzeitlimit():
    zeiten = iter([0.0, 1.0, 61.0, 62.0, 63.0])
    adapter = AnthropicAdapter(FalscherClient(), gesamt_s=60, monotonic=lambda: next(zeiten))
    ereignisse = list(adapter.sende(_anfrage(), Abbruchsignal()))
    assert ereignisse[-1] == Fehler("zeitlimit", "Gesamtzeit überschritten")


def test_erzeuge_mit_schluessel_aus_geheimnisquelle_und_zeitlimits():
    erzeugt = {}

    class Quelle:
        def hole(self, name):
            assert name == "ANTHROPIC_API_KEY"
            return KEY

    def client_klasse(**kwargs):
        erzeugt.update(kwargs)
        return FalscherClient()

    adapter = erzeuge(Quelle(), Zeitlimits(verbindung=3, erstes_token=10, gesamt=60), client_klasse=client_klasse)
    assert isinstance(adapter, AnthropicAdapter)
    assert erzeugt["api_key"] == KEY
    assert erzeugt["max_retries"] == 0
    assert erzeugt["timeout"].connect == 3
    assert erzeugt["timeout"].read == 10
    assert KEY not in repr(adapter)


# ── TASK-064: Thinking und Effort je Ebene (SPIKE-063 U1) ───────────────────────────────


def test_task064_thinking_aus_und_effort_low_werden_gesendet():
    client = FalscherClient()
    anfrage = dataclasses.replace(_anfrage(), denken="aus", effort="low")
    list(AnthropicAdapter(client).sende(anfrage, Abbruchsignal()))
    kw = client.aufrufe[0]
    assert kw["thinking"] == {"type": "disabled"}
    assert kw["output_config"] == {"effort": "low"}


def test_task064_ohne_vorgabe_adaptiv_ohne_effort():
    # Kritiker F-04: thinking folgt immer ``denken``; ohne effort entscheidet der Standard des Modells.
    client = FalscherClient()
    list(AnthropicAdapter(client).sende(_anfrage(), Abbruchsignal()))
    kw = client.aufrufe[0]
    assert kw["thinking"] == {"type": "adaptive"}
    assert "output_config" not in kw


def test_task064_thinking_aus_ohne_effort():
    client = FalscherClient()
    list(AnthropicAdapter(client).sende(dataclasses.replace(_anfrage(), denken="aus"), Abbruchsignal()))
    assert client.aufrufe[0]["thinking"] == {"type": "disabled"}
    assert "output_config" not in client.aufrufe[0]


def test_task064_adaptiv_mit_effort():
    client = FalscherClient()
    anfrage = dataclasses.replace(_anfrage(), denken="adaptiv", effort="medium")
    list(AnthropicAdapter(client).sende(anfrage, Abbruchsignal()))
    kw = client.aufrufe[0]
    assert kw["thinking"] == {"type": "adaptive"}
    assert kw["output_config"] == {"effort": "medium"}
