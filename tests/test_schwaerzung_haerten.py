"""TASK-050: Schwärzung vollständig (Audit M-2, M-3, N-1, N-2; Kritiker F-01, F-02)."""

from __future__ import annotations

import asyncio
import base64
import io
import json
import logging
import subprocess
import sys
import textwrap
import threading
from pathlib import Path

import pytest

import jarvis
from jarvis.sec import absicherung as ab
from jarvis.sec.schwaerzung import MARKE, ProtokollFilter, Schwaerzer

PRAEFIX = "sk-ant" + "-"
KEY = PRAEFIX + "test-" + "ABCDEFGHIJ" * 4  # erfundener Platzhalter
PASSWORT = "geheimes-Passwort-123456XYZ"  # erfundener Platzhalter
SRC = Path(jarvis.__file__).resolve().parent.parent
REPO = SRC.parent


@pytest.fixture
def schwaerzer():
    s = Schwaerzer()
    s.registriere(KEY)
    s.registriere(PASSWORT)
    return s


class Objekt:
    def __str__(self) -> str:
        return f"Objekt mit {KEY}"

    __repr__ = __str__


class JsonFormatter(logging.Formatter):
    def format(self, record):
        extra = {k: v for k, v in record.__dict__.items() if k not in _STD and not k.startswith("_")}
        return json.dumps({"msg": record.getMessage(), **extra}, default=str, ensure_ascii=False)


_STD = set(logging.LogRecord("", 0, "", 0, "", (), None).__dict__) | {"message", "asctime", "taskName"}


def _logger(schwaerzer, formatter=None):
    puffer = io.StringIO()
    handler = logging.StreamHandler(puffer)
    handler.setFormatter(formatter or logging.Formatter("%(levelname)s %(message)s"))
    handler.addFilter(ProtokollFilter(schwaerzer))
    logger = logging.getLogger(f"test.haerten.{id(puffer)}")
    logger.setLevel(logging.DEBUG)
    logger.propagate = False
    logger.addHandler(handler)
    return logger, puffer


# --- M-2: Zusatzfelder -------------------------------------------------------------------------------------------

def test_extra_felder_geschwaerzt_im_json_formatter(schwaerzer):
    logger, puffer = _logger(schwaerzer, JsonFormatter())
    logger.info("Anfrage", extra={"token": KEY, "tief": {"a": [KEY, (PASSWORT,)]}, "obj": Objekt(), "n": 3})
    ausgabe = puffer.getvalue()
    assert KEY not in ausgabe and PASSWORT not in ausgabe
    assert MARKE in ausgabe
    assert json.loads(ausgabe)["n"] == 3


def test_extra_bytes_und_menge(schwaerzer):
    logger, puffer = _logger(schwaerzer, JsonFormatter())
    logger.info("x", extra={"roh": KEY.encode(), "menge": frozenset({PASSWORT})})
    assert KEY not in puffer.getvalue() and PASSWORT not in puffer.getvalue()


def test_filter_wirft_nie_und_faellt_geschlossen_aus(schwaerzer, monkeypatch):
    logger, puffer = _logger(schwaerzer, JsonFormatter())

    def kaputt(self, text):
        raise RuntimeError("kaputt")

    monkeypatch.setattr(Schwaerzer, "schwaerze", kaputt)
    logger.info(f"Text {KEY}", extra={"token": KEY})
    assert KEY not in puffer.getvalue()


# --- F-01/N-3: fehlerhafte Formatargumente -----------------------------------------------------------------------

def test_formatfehler_wirft_nicht_und_gibt_ersatztext(schwaerzer):
    logger, puffer = _logger(schwaerzer)
    logger.warning("%s %s", "a")
    assert "Formatfehler" in puffer.getvalue()


def test_formatfehler_schwaerzt_auch_ersatztext(schwaerzer):
    logger, puffer = _logger(schwaerzer)
    logger.warning(f"{KEY} %s %s", "a", KEY, KEY)  # zu viele Argumente
    logger.warning(f"{KEY} %d", KEY)  # falscher Typ
    assert KEY not in puffer.getvalue()
    assert puffer.getvalue().count("Formatfehler") == 2


# --- N-1: Umbruch, Leerraum, Präfixe, base64 ---------------------------------------------------------------------

def test_umbrochener_schluessel(schwaerzer):
    for trenner in ("\n", "\r\n", " \n  ", " "):
        out = schwaerzer.schwaerze(f"a {KEY[:20]}{trenner}{KEY[20:]} b")
        assert KEY[:20] not in out and KEY[20:] not in out, repr(trenner)
        assert MARKE in out


def test_umbrochener_unregistrierter_anthropic_schluessel():
    fremd = PRAEFIX + "api03-" + "Ab_-" * 6
    out = Schwaerzer().schwaerze(f"x {fremd[:15]}\n{fremd[15:]} y")
    assert fremd[15:] not in out and fremd[:15] not in out


def test_text_nach_schluessel_mit_zeilenende_bleibt(schwaerzer):
    assert schwaerzer.schwaerze(f"{KEY}\nweiter") == f"{MARKE}\nweiter"


def test_lange_praefixe_werden_geschwaerzt(schwaerzer):
    for laenge in (16, 24, len(KEY) - 1):
        assert KEY[:laenge] not in schwaerzer.schwaerze(f"x {KEY[:laenge]} y")
    for laenge in (16, 20, len(PASSWORT) - 1):
        assert PASSWORT[:laenge] not in schwaerzer.schwaerze(f"x {PASSWORT[:laenge]} y")


def test_kurze_praefixe_bleiben(schwaerzer):
    assert schwaerzer.schwaerze("geheimes-Pass") == "geheimes-Pass"


def test_base64_formen(schwaerzer):
    roh = PASSWORT.encode()
    formen = [
        base64.b64encode(roh).decode(),
        base64.urlsafe_b64encode(roh).decode(),
        base64.b64encode(roh).decode().rstrip("="),
    ]
    for form in formen:
        assert form not in schwaerzer.schwaerze(f"Authorization: {form}")
    gebrochen = base64.b64encode(PASSWORT.encode() * 4).decode()
    mime = "\n".join(textwrap.wrap(gebrochen, 20))
    assert "\n" in mime
    assert gebrochen[:16] not in schwaerzer.schwaerze(mime)
    kein = base64.b64encode(KEY.encode()).decode()
    assert kein not in schwaerzer.schwaerze(kein)


# --- N-2: Daten --------------------------------------------------------------------------------------------------

def test_daten_bytes_und_mengen(schwaerzer):
    neu = schwaerzer.schwaerze_daten(
        {"b": KEY.encode(), "ba": bytearray(PASSWORT.encode()), "s": {KEY, "x"},
         "fs": frozenset({PASSWORT}), "t": (KEY,)}
    )
    assert KEY.encode() not in neu["b"] and MARKE.encode() in neu["b"]
    assert isinstance(neu["b"], bytes) and isinstance(neu["ba"], bytearray)
    assert PASSWORT.encode() not in neu["ba"]
    assert isinstance(neu["s"], set) and KEY not in neu["s"] and "x" in neu["s"]
    assert isinstance(neu["fs"], frozenset) and PASSWORT not in neu["fs"]
    assert KEY not in repr(neu)


def test_daten_ungueltiges_utf8_bleibt_erhalten(schwaerzer):
    assert schwaerzer.schwaerze_daten(b"\xff" + KEY.encode()) == b"\xff" + MARKE.encode()


def test_daten_schluesselkollision_verliert_nichts(schwaerzer):
    fremd = PRAEFIX + "api03-" + "Ab_-" * 6  # unregistriert, wird per Muster geschwärzt
    neu = schwaerzer.schwaerze_daten({KEY: "eins", PASSWORT: "zwei", fremd: "drei"})
    assert {schwaerzer.schwaerze(k) for k in (KEY, PASSWORT, fremd)} == {MARKE}  # echte Kollision
    assert len(neu) == 3
    assert sorted(neu.values()) == ["drei", "eins", "zwei"]
    assert KEY not in repr(neu) and PASSWORT not in repr(neu) and fremd not in repr(neu)


def test_daten_unbekannte_objekte_nur_auf_wunsch_als_text(schwaerzer):
    o = Objekt()
    assert schwaerzer.schwaerze_daten({"o": o})["o"] is o
    neu = schwaerzer.schwaerze_daten({"o": [o]}, unbekannt_als_text=True)
    assert KEY not in repr(neu) and MARKE in repr(neu)


# --- M-3: Absturz-Hooks, alle Handler ----------------------------------------------------------------------------

def _lauf(code: str) -> subprocess.CompletedProcess:
    skript = textwrap.dedent(f"""
        import logging, sys, threading
        sys.path.insert(0, {str(SRC)!r})
        from jarvis.sec.schwaerzung import Schwaerzer
        from jarvis.sec.absicherung import installiere
        KEY = {KEY!r}
        s = Schwaerzer(); s.registriere(KEY)
        installiere(s)
    """) + textwrap.dedent(code)
    return subprocess.run(
        [sys.executable, "-I", "-c", skript], capture_output=True, text=True, timeout=60, cwd=REPO,
        env={"PATH": "/usr/bin:/bin"},
    )


def test_unbehandelte_ausnahme_hauptthread_geschwaerzt_auf_stderr():
    p = _lauf("raise RuntimeError('invalid x-api-key: ' + KEY)")
    assert p.returncode != 0
    assert "RuntimeError" in p.stderr and MARKE in p.stderr
    assert KEY not in p.stderr and KEY not in p.stdout


def test_unbehandelte_ausnahme_nebenthread_geschwaerzt_auf_stderr():
    p = _lauf("""
        def lauf():
            raise RuntimeError('invalid x-api-key: ' + KEY)
        t = threading.Thread(target=lauf, name='nebenfaden'); t.start(); t.join()
    """)
    assert "RuntimeError" in p.stderr and MARKE in p.stderr and "nebenfaden" in p.stderr
    assert KEY not in p.stderr


def test_asyncio_fehler_geschwaerzt():
    p = _lauf("""
        import asyncio
        async def haupt():
            asyncio.get_running_loop().call_soon(lambda: (_ for _ in ()).throw(RuntimeError('x ' + KEY)))
            await asyncio.sleep(0.05)
        asyncio.run(haupt())
    """)
    assert "RuntimeError" in p.stderr
    assert KEY not in p.stderr


def test_lastresort_und_sdk_logger_ohne_handler_geschwaerzt():
    p = _lauf("logging.getLogger('anthropic._base_client').error('Fehler ' + KEY, extra={'k': KEY})")
    assert "Fehler" in p.stderr and KEY not in p.stderr


def test_root_handler_vor_und_nach_installation_geschwaerzt():
    p = _lauf("""
        logging.basicConfig(level=logging.INFO, force=True)
        logging.getLogger('x').info('spaet %s', KEY)
        h = logging.StreamHandler(sys.stderr); h.setFormatter(logging.Formatter('%(message)s'))
        logging.getLogger('anthropic').addHandler(h)
        logging.getLogger('anthropic').warning('sdk %s', KEY)
    """)
    assert "spaet" in p.stderr and "sdk" in p.stderr
    assert KEY not in p.stderr


def test_bestehender_handler_wird_nachgeruestet():
    puffer = io.StringIO()
    handler = logging.StreamHandler(puffer)
    logger = logging.getLogger("test.haerten.bestehend")
    logger.propagate = False
    logger.addHandler(handler)
    s = Schwaerzer()
    s.registriere(KEY)
    inst = ab.installiere(s)
    try:
        logger.error("x %s", KEY)
        assert KEY not in puffer.getvalue() and MARKE in puffer.getvalue()
    finally:
        inst.rueckgaengig()
        logger.removeHandler(handler)


def test_installation_ist_idempotent_und_umkehrbar(schwaerzer):
    vorher = (sys.excepthook, threading.excepthook, logging.Handler.__init__)
    a = ab.installiere(schwaerzer)
    b = ab.installiere(schwaerzer)
    h = logging.StreamHandler(io.StringIO())
    assert sum(isinstance(f, ProtokollFilter) for f in h.filters) == 1
    b.rueckgaengig()
    a.rueckgaengig()
    assert (sys.excepthook, threading.excepthook, logging.Handler.__init__) == vorher
    assert not any(isinstance(f, ProtokollFilter) for f in logging.StreamHandler(io.StringIO()).filters)


def test_hooks_im_prozess(schwaerzer, capsys):
    inst = ab.installiere(schwaerzer)
    try:
        try:
            raise ValueError(f"x {KEY}")
        except ValueError:
            sys.excepthook(*sys.exc_info())

        def lauf():
            raise ValueError(f"y {KEY}")

        t = threading.Thread(target=lauf, name="n1")
        t.start()
        t.join()
        threading.Thread(target=lambda: sys.exit(0)).start()  # SystemExit bleibt still
        err = capsys.readouterr().err
        assert err.count("ValueError:") == 2 and KEY not in err and MARKE in err
    finally:
        inst.rueckgaengig()


def test_hook_faellt_geschlossen_aus_wenn_schwaerzung_scheitert(schwaerzer, capsys, monkeypatch):
    inst = ab.installiere(schwaerzer)
    try:
        monkeypatch.setattr(Schwaerzer, "schwaerze", lambda self, t: 1 / 0)
        try:
            raise ValueError(KEY)
        except ValueError:
            sys.excepthook(*sys.exc_info())
        assert KEY not in capsys.readouterr().err
    finally:
        inst.rueckgaengig()


def test_asyncio_handler_direkt(schwaerzer, caplog):
    inst = ab.installiere(schwaerzer)
    loop = asyncio.new_event_loop()
    try:
        inst.behandle_loop(loop)
        loop.call_exception_handler({"message": f"m {KEY}", "exception": ValueError(KEY), "x": KEY})
        assert KEY not in caplog.text
    finally:
        loop.close()
        inst.rueckgaengig()


# --- Prüfung TASK-050: unraisablehook, Warnungen, maskierter Umbruch, ReDoS ----------------------------------------

def test_ausnahme_in_del_geschwaerzt_auf_stderr():
    p = _lauf("""
        class A:
            def __del__(self):
                raise RuntimeError('del ' + KEY)
        a = A(); del a
    """)
    assert "RuntimeError" in p.stderr and MARKE in p.stderr
    assert KEY not in p.stderr


def test_warnung_geschwaerzt_auf_stderr():
    p = _lauf("""
        import warnings
        warnings.warn('warnung ' + KEY)
    """)
    assert "warnung" in p.stderr and KEY not in p.stderr


def test_unraisablehook_und_warnungen_werden_wiederhergestellt(schwaerzer):
    vorher = (sys.unraisablehook, logging.getLogger("py.warnings").handlers[:])
    import warnings
    show = warnings.showwarning
    inst = ab.installiere(schwaerzer)
    assert sys.unraisablehook != vorher[0]
    inst.rueckgaengig()
    assert sys.unraisablehook == vorher[0] and warnings.showwarning == show


def _bruchstuecke(text: str, wert: str, laenge: int = 8):
    return [wert[i:i + laenge] for i in range(len(wert) - laenge + 1) if wert[i:i + laenge] in text]


@pytest.mark.parametrize("stelle", [11, 40])
@pytest.mark.parametrize("wert", [KEY, PASSWORT + "ABCDEFGHIJKLMNOPQRSTUVWXYZ"])
def test_maskierter_umbruch_repr_und_json(stelle, wert):
    s = Schwaerzer()
    s.registriere(wert)
    gebrochen = wert[:stelle] + "\n" + wert[stelle:]
    for text in (repr(gebrochen), json.dumps(gebrochen), repr(wert[:stelle] + "\r\n\t" + wert[stelle:])):
        assert _bruchstuecke(s.schwaerze(text), wert) == [], text


@pytest.mark.parametrize("stelle", [11, 40])
def test_maskierter_umbruch_unregistrierter_schluessel(stelle):
    fremd = PRAEFIX + "api03-" + "Ab_-" * 12
    gebrochen = fremd[:stelle] + "\n" + fremd[stelle:]
    for text in (repr(gebrochen), json.dumps(gebrochen)):
        assert _bruchstuecke(Schwaerzer().schwaerze(text), fremd) == []


def test_wert_mit_leerraum_keine_redos():
    import time
    s = Schwaerzer()
    passphrase = "correct horse   battery staple " * 3
    s.registriere(passphrase)
    angriff = " " * 20000 + "x"
    start = time.monotonic()
    s.schwaerze(angriff)
    s.schwaerze("correct " + " " * 20000)
    assert time.monotonic() - start < 2.0
    assert "battery" not in s.schwaerze(f"a {passphrase} b")
    assert "battery" not in s.schwaerze("correct\nhorse battery staple correct horse battery staple correct horse "
                                        "battery staple")


# --- F-02/N-6: eine Marke ----------------------------------------------------------------------------------------

def test_einheitliche_marke_im_dokument():
    text = (REPO / "docs" / "security-decisions.md").read_text(encoding="utf-8")
    assert MARKE in text
    assert "[GEHEIM]" not in text
