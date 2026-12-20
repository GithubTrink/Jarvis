"""TASK-087: Durchstich ``python -m jarvis`` (App-Verdrahtung, Betriebsarten, Schlüssel, Kostengrenze, Rückfall).

Nur Fakes: Fake-Modell oder ein Fake-Client statt des Anthropic-SDK, aufgezeichnete Audiodatei statt Mikrofon,
Fake-Sprecher, echter IPC-Server mit einem Fake-Anzeige-Client am Unix-Socket. Kein Netz, keine Live-Aufnahme.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from jarvis import app
from jarvis.app import Bausteine, Optionen, baue, lauf, lese_optionen, main, starte_anzeige
from jarvis.config import lade
from jarvis.core.dialog import Zustand
from jarvis.model.laufkosten import Laufkosten
from jarvis.model.port import Fertig, Modell, ModellAnfrage, Prompt
from jarvis.model.probe import antwort_xml
from jarvis.voice.audio_in import DateiQuelle
from jarvis.voice.vad import EnergieVad
from tests.audio_synthetisch import RATE, sprachersatz, stille
from tests.fakes import Antwort, FakeModell, FakeSprecher

PRAEFIX = "sk-ant" + "-"
KEY = PRAEFIX + "test-" + "Z" * 40
WURZEL = Path(__file__).resolve().parents[1]
KONF = lade()
FRAGE = "Wie hoch ist die Zugspitze?"


@pytest.fixture
def kurz_run(monkeypatch):
    """Kurzer XDG_RUNTIME_DIR: Unix-Socket-Pfade sind auf ~107 Zeichen begrenzt."""
    verzeichnis = tempfile.mkdtemp(prefix="jv", dir="/tmp")
    os.chmod(verzeichnis, 0o700)
    monkeypatch.setenv("XDG_RUNTIME_DIR", verzeichnis)
    yield Path(verzeichnis)
    shutil.rmtree(verzeichnis, ignore_errors=True)


class Sammler:
    """Ausgabe der App (Terminal) für die Prüfung."""

    def __init__(self) -> None:
        self.zeilen: list[str] = []

    def __call__(self, text: str) -> None:
        self.zeilen.append(text)

    @property
    def text(self) -> str:
        return "\n".join(self.zeilen)


def _bausteine(**kw) -> tuple[Bausteine, Sammler, FakeSprecher]:
    ausgabe, sprecher = Sammler(), FakeSprecher()
    kw.setdefault("umgebung", {})
    kw.setdefault("sprecher", sprecher)
    kw.setdefault("ohne_anzeige_prozess", True)
    return Bausteine(ausgabe=ausgabe, **kw), ausgabe, kw["sprecher"]


def _lauf(opt: Optionen, b: Bausteine) -> int:
    return asyncio.run(asyncio.wait_for(lauf(opt, b), 60))


# ── Optionen ────────────────────────────────────────────────────


def test_optionen_standard_und_betriebsarten():
    opt = lese_optionen([])
    assert (opt.text, opt.sprache, opt.fake, opt.kosten_max) == (False, True, False, None)  # Standard: Sprache
    opt = lese_optionen(["--fake", "--text", "--kosten-max", "0.25"])
    assert (opt.text, opt.sprache, opt.fake, opt.kosten_max) == (True, False, True, 0.25)
    assert lese_optionen(["--audiodatei", "a.wav"]).sprache is True


@pytest.mark.parametrize("wert", ["0", "-1", "abc"])  # PO 2026-12-18: keine Obergrenze mehr, nur Werte > 0
def test_ungueltige_kostengrenze_wird_abgelehnt(wert, capsys):
    with pytest.raises(SystemExit) as ende:
        lese_optionen(["--kosten-max", wert])
    assert ende.value.code == 2


# ── Ende zu Ende: --fake --text mit echtem IPC-Server ───────────


class FakeAnzeige:
    """Fake-Anzeige: Client am echten Unix-Socket, sendet ``hallo`` und sammelt, was der Kern schickt."""

    def __init__(self, run: Path) -> None:
        self.pfad = run / "jarvis" / "anzeige.sock"
        self.nachrichten: list[dict] = []
        self.bereit = threading.Event()
        self.thread = threading.Thread(target=self._lauf, daemon=True)
        self.thread.start()

    def _lauf(self) -> None:
        ende = time.monotonic() + 20
        sock = None
        while time.monotonic() < ende:
            try:
                sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                sock.connect(str(self.pfad))
                break
            except OSError:
                sock.close()
                sock = None
                time.sleep(0.01)
        if sock is None:
            return
        hallo = {"v": 1, "typ": "hallo", "id": 0, "zeit": "2026-12-18T10:00:00+01:00", "client": "jarvis-anzeige",
                 "client_version": "0.1.0"}
        sock.sendall(json.dumps(hallo).encode() + b"\n")
        puffer = b""
        with sock:
            while True:
                try:
                    daten = sock.recv(65536)
                except OSError:
                    return
                if not daten:
                    return
                puffer += daten
                while b"\n" in puffer:
                    zeile, puffer = puffer.split(b"\n", 1)
                    self.nachrichten.append(json.loads(zeile))
                    self.bereit.set()

    @property
    def typen(self) -> list[str]:
        return [n["typ"] for n in self.nachrichten]


def test_fake_text_ende_zu_ende_mit_ipc(kurz_run):
    anzeige = FakeAnzeige(kurz_run)

    def eingabe():
        assert anzeige.bereit.wait(20), "Anzeige hat kein Zustandsabbild bekommen"
        yield FRAGE

    b, ausgabe, sprecher = _bausteine(eingabe=eingabe())
    assert _lauf(Optionen(text=True, fake=True), b) == 0
    anzeige.thread.join(10)

    assert "Jarvis:" in ausgabe.text and "Zugspitze" in ausgabe.text  # Antwort als Text im Terminal
    assert any(a.startswith("sprich:") and "Zugspitze" in a for a in sprecher.aufrufe)  # und gesprochen
    assert anzeige.typen[0] == "zustand_voll"
    zustaende = [n["zustand"] for n in anzeige.nachrichten if n["typ"] == "zustand"]
    assert "erkennen" in zustaende and "arbeiten" in zustaende and "sprechen" in zustaende
    assert zustaende[-1] == "zuhoeren"
    assert "langfassung" in anzeige.typen
    kosten = [n for n in anzeige.nachrichten if n["typ"] == "kosten"]
    assert kosten and kosten[-1]["kosten"]["budget_usd"] is None and kosten[-1]["kosten"]["monat_usd"] > 0
    assert not (kurz_run / "jarvis" / "anzeige.sock").exists()  # sauber beendet, Socket aufgeräumt


def test_ende_befehl_beendet_ohne_weitere_eingabe():
    b, ausgabe, _ = _bausteine(eingabe=iter(["ende", FRAGE]))
    assert _lauf(Optionen(text=True, fake=True), b) == 0
    assert "Zugspitze" not in ausgabe.text


def test_ohne_schluessel_startet_der_fake_mit_hinweis():
    b, ausgabe, _ = _bausteine(eingabe=iter([FRAGE]))
    assert _lauf(Optionen(text=True), b) == 0  # kein --fake, kein Schlüssel
    assert "ANTHROPIC_API_KEY" in ausgabe.text and "Fake" in ausgabe.text
    assert "Probeantwort" in ausgabe.text


def test_ipc_nicht_verfuegbar_ist_kein_absturz(monkeypatch):
    monkeypatch.delenv("XDG_RUNTIME_DIR")
    b, ausgabe, _ = _bausteine(eingabe=iter([FRAGE]))
    assert _lauf(Optionen(text=True, fake=True), b) == 0
    assert "Anzeige" in ausgabe.text and "XDG_RUNTIME_DIR" in ausgabe.text
    assert "Probeantwort" in ausgabe.text


# ── Schlüssel, schwärzender Port ────────────────────────────────


class _FakeClient:
    gebaut: list[dict] = []
    anfragen: list[dict] = []

    def __init__(self, **kwargs) -> None:
        _FakeClient.gebaut.append(kwargs)
        self.messages = SimpleNamespace(create=self._create)

    @staticmethod
    def _create(**parameter):
        _FakeClient.anfragen.append(parameter)
        text = antwort_xml("Der Schlüssel ist geheim.", "Langfassung.")

        class Strom:
            def __iter__(self):
                yield SimpleNamespace(type="message_start", message=SimpleNamespace(usage=SimpleNamespace(
                    input_tokens=100, cache_read_input_tokens=0, cache_creation_input_tokens=0)))
                yield SimpleNamespace(type="content_block_delta",
                                      delta=SimpleNamespace(type="text_delta", text=text))
                yield SimpleNamespace(type="message_delta", usage=SimpleNamespace(output_tokens=50),
                                      delta=SimpleNamespace(stop_reason="end_turn"))

            def close(self) -> None:
                pass

        return Strom()


def test_schluessel_nur_aus_der_prozessumgebung_nie_ausgegeben_und_modell_ueber_schwaerzenden_port(
        monkeypatch, capsys, caplog):
    _FakeClient.gebaut.clear()
    _FakeClient.anfragen.clear()
    monkeypatch.setenv("ANTHROPIC_API_KEY", KEY)
    b, ausgabe, _ = _bausteine(eingabe=iter([f"Mein Schlüssel ist {KEY}, merk ihn dir."]), umgebung=None,
                               client_klasse=_FakeClient)
    caplog.set_level(0)
    assert _lauf(Optionen(text=True), b) == 0

    assert _FakeClient.gebaut and _FakeClient.gebaut[0]["api_key"] == KEY  # Schlüssel kam aus der Prozessumgebung
    assert "ANTHROPIC_API_KEY" not in os.environ  # und ist danach nicht mehr darin
    assert _FakeClient.anfragen, "echtes Modell (Fake-Client) wurde nicht angefragt"
    gesendet = json.dumps(_FakeClient.anfragen, ensure_ascii=False)
    assert KEY not in gesendet and "[" in gesendet  # der Port hat den Schlüssel vor dem Senden geschwärzt
    ausgegeben = ausgabe.text + capsys.readouterr().out + capsys.readouterr().err + caplog.text
    assert KEY not in ausgegeben and KEY[:20] not in ausgegeben
    assert "Fake" not in ausgabe.text  # mit Schlüssel läuft das echte Modell, kein Fake


def test_verdrahtung_orchestrator_nutzt_den_port_nicht_den_adapter():
    b, _, _ = _bausteine()
    laufzeit = baue(Optionen(text=True, fake=True), b)
    assert isinstance(laufzeit.modell, Modell)
    assert laufzeit.orchestrator._modell is laufzeit.modell
    assert laufzeit.dialog is not None and laufzeit.befehle is not None


def test_app_liest_keine_dateien_und_kein_dotenv():
    quelle = (WURZEL / "src" / "jarvis" / "app.py").read_text(encoding="utf-8")
    for verboten in ("read_text", "dotenv", "." + "env", "getenv("):
        assert verboten not in quelle, verboten
    assert not re.search(r"\bopen\(", quelle)


# ── Kostengrenze ────────────────────────────────────────────────


def _anfrage(modell_id: str = "claude-haiku-5-5", max_tokens: int = 100) -> ModellAnfrage:
    return ModellAnfrage(modell_id, max_tokens, Prompt("fest", ()), "aus", "low")


def _fake_adapter(eingabe_tokens: int = 10, ausgabe_tokens: int = 10) -> FakeModell:
    return FakeModell([Antwort("x", eingabe_tokens=eingabe_tokens, ausgabe_tokens=ausgabe_tokens)] * 3)


def test_laufkosten_bucht_nach_nutzung_und_meldet():
    gebucht: list[float] = []
    k = Laufkosten(_fake_adapter(1_000_000, 0), KONF.preise, 5.0, bei_buchung=gebucht.append)
    from jarvis.model.port import Abbruchsignal

    ereignisse = list(k.sende(_anfrage(), Abbruchsignal()))
    assert isinstance(ereignisse[-1], Fertig)
    preis = KONF.preise.modelle["claude-haiku-5-5"].eingabe
    assert k.summe_usd == pytest.approx(preis) and gebucht == [k.summe_usd] and not k.erreicht


def test_swr_core_015_sollwert_mit_allen_vier_tokenarten_fuer_beide_wege():
    """SWR-CORE-015: Kosten je Anfrage weichen höchstens 1 % vom Sollwert ab, alle vier Tokenarten zählen.

    Sollwert von Hand: Haiku 0,10 / 0,50 / 0,125 / 0,01 USD je Mio. (Eingabe/Ausgabe/Cache schreiben/Cache lesen).
    """
    from datetime import UTC, datetime

    from jarvis.core.protokoll import Anfrageprotokoll
    from jarvis.model.port import Abbruchsignal, Nutzung
    from tests.hilfen import SimulierteUhr

    modell = "claude-haiku-5-5"
    nutzung = Nutzung(eingabe=2_000_000, ausgabe=1_000_000, cache_lesen=10_000_000, cache_schreiben=4_000_000)
    soll = 2 * 0.10 + 1 * 0.50 + 10 * 0.01 + 4 * 0.125  # = 1,30 USD
    assert soll == pytest.approx(1.30)
    # Weg 1: Protokoll (Kosten je Anfrage)
    ist_protokoll = Anfrageprotokoll(Path("/nicht/benutzt"), SimulierteUhr(datetime(2026, 12, 1, tzinfo=UTC)),
                                     preise=KONF.preise).kosten_usd(modell, nutzung)
    assert ist_protokoll == pytest.approx(soll, rel=0.01)
    # Weg 2: Laufkosten (Buchung im Lauf) mit denselben Zahlen über den Adapter
    adapter = FakeModell([Antwort("x", eingabe_tokens=2_000_000, ausgabe_tokens=1_000_000,
                                  cache_lesen=10_000_000, cache_schreiben=4_000_000)])
    k = Laufkosten(adapter, KONF.preise, None)
    list(k.sende(_anfrage(modell), Abbruchsignal()))
    assert k.summe_usd == pytest.approx(soll, rel=0.01)
    assert k.summe_usd == pytest.approx(ist_protokoll)  # beide Wege rechnen mit derselben Formel


def test_laufkosten_bricht_vor_dem_aufruf_ab_wenn_die_schaetzung_die_grenze_sprengt():
    grenze_erreicht: list[bool] = []
    adapter = _fake_adapter()
    k = Laufkosten(adapter, KONF.preise, 0.000001, bei_grenze=lambda: grenze_erreicht.append(True))
    from jarvis.model.port import Abbruchsignal

    ereignisse = list(k.sende(_anfrage(max_tokens=1000), Abbruchsignal()))
    assert len(ereignisse) == 1 and ereignisse[0].art == "ungueltig"
    assert adapter.aufrufe == 0 and k.erreicht and grenze_erreicht == [True]


def test_laufkosten_meldet_grenze_nach_der_buchung_und_sperrt_weitere_aufrufe():
    from jarvis.model.port import Abbruchsignal

    meldungen: list[bool] = []
    adapter = _fake_adapter(20_000_000, 0)  # 20 Mio. Eingabetokens (Haiku 0,10 USD je Mio.) kosten über 1 USD
    k = Laufkosten(adapter, KONF.preise, 1.0, bei_grenze=lambda: meldungen.append(True))
    list(k.sende(_anfrage(), Abbruchsignal()))
    assert k.erreicht and meldungen == [True]
    nachher = list(k.sende(_anfrage(), Abbruchsignal()))
    assert adapter.aufrufe == 1 and nachher[0].art == "ungueltig"


def test_laufkosten_ohne_preis_ruft_nicht_auf():
    from jarvis.model.port import Abbruchsignal

    adapter = _fake_adapter()
    k = Laufkosten(adapter, KONF.preise, 1.0)
    ereignisse = list(k.sende(_anfrage("unbekanntes-modell"), Abbruchsignal()))
    assert ereignisse[0].art == "ungueltig" and adapter.aufrufe == 0


def test_kostengrenze_bricht_den_lauf_ab():
    teuer = FakeModell([Antwort(antwort_xml("Teuer."), eingabe_tokens=30_000_000)] * 5)
    b, ausgabe, _ = _bausteine(eingabe=iter(["Erste Frage?", "Zweite Frage?"]), adapter=teuer)
    assert _lauf(Optionen(text=True, kosten_max=1.0), b) == 3
    assert "Kostengrenze" in ausgabe.text and "1.00" in ausgabe.text
    assert teuer.aufrufe == 1  # kein zweiter Aufruf


def test_kosten_max_zu_klein_fuer_den_ersten_aufruf():
    b, ausgabe, _ = _bausteine(eingabe=iter([FRAGE]))
    assert _lauf(Optionen(text=True, fake=True, kosten_max=0.000001), b) == 3
    assert "Kostengrenze" in ausgabe.text


# ── Sprache: aufgezeichnete Datei statt Mikrofon ─────────────────


class _Erkenner:
    def __init__(self, text: str) -> None:
        self.text, self.audio = text, []

    def erkenne(self, audio: np.ndarray) -> str:
        self.audio.append(len(audio))
        return self.text


def test_sprache_mit_aufgezeichneter_datei_in_einem_prozess():
    audio = np.concatenate([stille(0.5), sprachersatz(6), stille(1.2)])
    erkenner = _Erkenner(FRAGE)
    b, ausgabe, sprecher = _bausteine(quelle=DateiQuelle(audio), vad=EnergieVad(), erkenner=erkenner,
                                      einschwingzeit_s=0.0)
    assert _lauf(Optionen(sprache=True, fake=True), b) == 0
    assert len(erkenner.audio) == 1 and erkenner.audio[0] > RATE // 4  # Audio → VAD → Erkenner
    assert any(a.startswith("sprich:") and "Zugspitze" in a for a in sprecher.aufrufe)  # Dialog → Sprachausgabe
    assert "Jarvis:" in ausgabe.text


def test_sprache_ohne_modelle_faellt_auf_text_zurueck_mit_klaren_meldungen():
    # Datenverzeichnis ist leer (conftest): weder Parakeet noch Silero noch Piper-Stimme vorhanden.
    b = Bausteine(ausgabe=(ausgabe := Sammler()), umgebung={}, eingabe=iter([FRAGE]), ohne_anzeige_prozess=True)
    assert _lauf(Optionen(sprache=True, fake=True), b) == 0
    text = ausgabe.text
    assert "Spracherkennung" in text and "parakeet" in text.lower()
    assert "Stimme" in text and "de_DE-thorsten-medium" in text
    assert "Text" in text  # Rückfall genannt
    assert "Probeantwort" in text  # und es läuft trotzdem


def test_sprache_ohne_echo_unterdrueckung_faellt_auf_text_zurueck():
    class OhneEcho:
        def pruefen(self):
            from jarvis.voice.audio_in import EchoPruefung

            return EchoPruefung(False, None, "module-echo-cancel ist nicht geladen – kein Zuhören")

        def bloecke(self):
            return iter(())

        def schliessen(self) -> None:
            pass

    b, ausgabe, _ = _bausteine(quelle=OhneEcho(), vad=EnergieVad(), erkenner=_Erkenner("egal"),
                               eingabe=iter([FRAGE]))
    assert _lauf(Optionen(sprache=True, fake=True), b) == 0
    assert "module-echo-cancel" in ausgabe.text and "Text" in ausgabe.text
    assert "Probeantwort" in ausgabe.text


# ── Anzeige als Prozess ─────────────────────────────────────────


def test_anzeige_ohne_grafische_sitzung_wird_uebersprungen():
    ausgabe = Sammler()
    assert starte_anzeige({"PATH": "/usr/bin"}, ausgabe) is None
    assert "Anzeige" in ausgabe.text and "ohne" in ausgabe.text


def test_anzeige_prozess_bekommt_keine_geheimnisse(monkeypatch):
    aufrufe = []

    class FakePopen:
        def __init__(self, args, **kwargs) -> None:
            aufrufe.append((args, kwargs))

    monkeypatch.setattr(app.subprocess, "Popen", FakePopen)
    umgebung = {"DISPLAY": ":0", "ANTHROPIC_API_KEY": KEY, "PATH": "/usr/bin", "XDG_RUNTIME_DIR": "/run/user/1"}
    assert starte_anzeige(umgebung, Sammler()) is not None
    args, kwargs = aufrufe[0]
    assert args == [sys.executable, "-m", "jarvis.anzeige"]
    assert "ANTHROPIC_API_KEY" not in kwargs["env"] and kwargs["env"]["DISPLAY"] == ":0"


# ── Einstieg und Doku ───────────────────────────────────────────


def test_main_gibt_den_exitcode_zurueck():
    b, _, _ = _bausteine(eingabe=iter([FRAGE]))
    assert main(["--fake", "--text"], bausteine=b) == 0


def test_main_modul_existiert():
    assert (WURZEL / "src" / "jarvis" / "__main__.py").is_file()


def test_kurzanleitung_nennt_start_mit_und_ohne_sprache():
    doku = (WURZEL / "docs" / "prototyp-starten.md").read_text(encoding="utf-8")
    for muss in ("python -m jarvis --fake --text", "--sprache", "--text", "ANTHROPIC_API_KEY", "--kosten-max",
                 "fehlt"):
        assert muss in doku, muss


def test_zustand_enum_importierbar():
    assert Zustand.ZUHOEREN.value == "zuhoeren"


def test_schluessel_aus_der_schluesseldatei_wenn_die_umgebung_keinen_hat(tmp_path, monkeypatch):
    """TASK-088: ohne Variable liest der Prototyp den Schlüssel aus der Datei im Projektstamm; nie ausgegeben."""
    _FakeClient.gebaut.clear()
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    datei = tmp_path / "schluessel.txt"
    datei.write_text(f"ANTHROPIC_API_KEY={KEY}\n", encoding="utf-8")
    datei.chmod(0o600)
    b, ausgabe, _ = _bausteine(eingabe=iter(["Hallo"]), umgebung=None, client_klasse=_FakeClient)
    b.schluesseldatei = datei
    assert _lauf(Optionen(text=True), b) == 0
    assert _FakeClient.gebaut and _FakeClient.gebaut[0]["api_key"] == KEY
    assert "ANTHROPIC_API_KEY" not in os.environ and KEY not in ausgabe.text


@pytest.mark.parametrize("echo_ok", [True, False])
def test_sprachausgabe_geht_ueber_die_echo_senke_nur_wenn_die_echo_unterdrueckung_laeuft(monkeypatch, echo_ok):
    """TASK-088: Piper muss über ``echo-cancel-sink`` laufen, sonst kennt die Echo-Unterdrückung die Stimme nicht."""
    b, _, _ = _bausteine(echo_laden=lambda: SimpleNamespace(ok=echo_ok, meldung="x"), eingabe=iter([]))
    laufzeit = baue(Optionen(text=True, fake=True), b)
    gesehen: dict = {}
    monkeypatch.setattr(app.tts, "aus_konfiguration", lambda _k, **kw: gesehen.update(kw) or "stimme")
    laufzeit.opt.sprache, laufzeit.opt.audiodatei = True, None
    assert laufzeit._lade_sprecher() == "stimme"
    assert (gesehen["senke"] is not None and gesehen["senke"].geraet == "pulse") is echo_ok


def test_audioeingang_nimmt_vor_dem_sprachbeginn_den_eingestellten_vorlauf_mit(tmp_path):
    from jarvis.config.schema import Vad
    from jarvis.voice.audio_in import Audioeingang
    from tests.audio_synthetisch import schreibe_wav

    audio = np.concatenate([stille(1.0), sprachersatz(3), stille(1.0)])
    gesehen: list = []
    ein = Audioeingang(DateiQuelle(schreibe_wav(tmp_path / "a.wav", audio)), EnergieVad(),
                       Vad(nachlauf_s=0.3, block_s=0.032), gesehen.append, einschwingzeit_s=0.0, vorlauf_s=0.5)
    ein.laufen()
    assert gesehen[0].beginn_s == pytest.approx(1.0 - 0.5, abs=0.05)


def test_beenden_aus_der_anzeige_beendet_den_lauf():
    import asyncio

    from jarvis.app import Laufzeit

    lz = Laufzeit.__new__(Laufzeit)
    lz.ende = asyncio.Event()
    lz._bei_nachricht({"typ": "beenden"})
    assert lz.ende.is_set()


@pytest.mark.parametrize("name, modell_id", [("haiku", "claude-haiku-5-5"), ("sonnet", "claude-sonnet-5-5"),
                                             ("opus", "claude-opus-5-5")])
def test_modell_option_waehlt_das_startmodell(name, modell_id):
    from jarvis.app import Laufzeit, lese_optionen

    opt = lese_optionen(["--text", "--fake", "--modell", name])
    assert opt.modell == name
    b, *_ = _bausteine()
    assert Laufzeit(opt, b).konf.modelle.ebenen["ebene_1"].id == modell_id


def test_ohne_modell_option_bleibt_haiku_das_startmodell():
    from jarvis.app import Laufzeit, lese_optionen

    b, *_ = _bausteine()
    assert Laufzeit(lese_optionen(["--text", "--fake"]), b).konf.modelle.ebenen["ebene_1"].id == "claude-haiku-5-5"
