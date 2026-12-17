# ruff: noqa: F401, F811
"""TASK-054: IPC-Server härten (G8-Audit M-1, N-1..N-3; Kritiker F-03..F-05).

Zeilengröße beim Senden, Steuerzeichen, zweite Instanz, Drosselung abgewiesener Nachrichten,
Prüfung von ``XDG_RUNTIME_DIR``, Protokollierung von ``anzeige_fehler``, Aufräumen bei Startfehlern.
Alle Sockets liegen in einem temporären Verzeichnis (Fixture ``kurz_run``).
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import os
import socket

import pytest

from jarvis.ipc import server as ipc_server
from jarvis.ipc.schema import AUSGEHEND, pruefe
from jarvis.ipc.server import MAX_ZEILE, AnzeigeServer, IpcFehler, socket_pfad
from jarvis.sec.schwaerzung import Schwaerzer
from tests.test_ipc import (
    Client,
    abbild,
    bis,
    hallo,
    kurz_run,
    lauf,
    mit_server,
    nachricht,
)

VIER_BYTE = "\U0001f600"  # ein Zeichen = 4 Bytes in UTF-8


# ── M-1: Zeilengröße beim Senden, Steuerzeichen ─────────────────


def test_uebergroesse_gesendete_zeile_wird_verworfen_und_protokolliert(kurz_run, caplog):
    async def ablauf():
        server = await mit_server(max_zeile=2000)
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo())
            assert (await client.lies())["typ"] == "zustand_voll"
            # 1000 Zeichen zu je 4 Bytes: unter dem Zeichenlimit des Schemas, aber 4000 Bytes lang
            assert server.sende({"typ": "langfassung", "antwort_id": "a1", "markdown": VIER_BYTE * 1000}) is False
            assert server.sende({"typ": "debug", "an": True}) is True  # nachfolgende Nachrichten kommen an
            folge = await client.lies()
            await client.schliessen()
        finally:
            await server.stop()
        return client.roh, folge

    with caplog.at_level(logging.ERROR, logger="jarvis.ipc"):
        roh, folge = lauf(ablauf())
    assert folge["typ"] == "debug"
    assert max(len(z) for z in roh.splitlines()) <= 2000
    assert any("zu groß" in r.getMessage() for r in caplog.records)


def test_zeile_genau_an_der_grenze_wird_gesendet(kurz_run):
    async def ablauf():
        grenze = 600
        server = await mit_server(max_zeile=grenze)
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo())
            await client.lies()
            leer = {"typ": "langfassung", "antwort_id": "a1", "markdown": ""}
            server.sende(leer)
            laenge_leer = len((await client.lies()) and client.roh.splitlines()[-1])
            fuell = grenze - laenge_leer
            assert server.sende({**leer, "markdown": "x" * fuell}) is True
            zeile = (await client.lies()) and client.roh.splitlines()[-1]
            assert len(zeile) == grenze
            assert server.sende({**leer, "markdown": "x" * (fuell + 1)}) is False
            await client.schliessen()
        finally:
            await server.stop()

    lauf(ablauf())


def test_zustand_voll_im_unguenstigsten_fall_unter_max_zeile(kurz_run):
    """Alle Schemagrenzen voll ausgeschöpft, jedes Zeichen 4 Bytes: die Zeile bleibt < 1 MiB und gültig."""
    schema_zeichen = {"markdown": 200_000, "anzeige": 1000, "thema": 60, "zwischen": 80, "fenster_id": 40}
    worst = abbild(
        thema=VIER_BYTE * schema_zeichen["thema"],
        zwischenmeldung=VIER_BYTE * schema_zeichen["zwischen"],
        langfassung=VIER_BYTE * schema_zeichen["markdown"],
        schritte={
            "eintraege": [
                {"nr": i + 1, "anzeige": VIER_BYTE * schema_zeichen["anzeige"], "erledigt": False} for i in range(50)
            ],
            "aktuell": 1,
        },
        fenster=[{"fenster_id": "f" * schema_zeichen["fenster_id"], "art": "verlauf"} for _ in range(10)],
    )
    worst["kosten"]["zugang_name"] = VIER_BYTE * 40

    async def ablauf():
        server = await mit_server(zustand=lambda: worst)
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo())
            antwort = await client.lies()
            zeile = client.roh.splitlines()[-1]
            await client.schliessen()
        finally:
            await server.stop()
        return antwort, zeile

    antwort, zeile = lauf(ablauf())
    assert antwort["typ"] == "zustand_voll"
    assert len(zeile) < MAX_ZEILE
    assert len(antwort["langfassung"]) == 200_000


def test_schema_begrenzt_fenster_id():
    ungueltig = nachricht("zustand_voll", **abbild(fenster=[{"fenster_id": "f" * 41, "art": "verlauf"}]))
    assert pruefe(ungueltig, AUSGEHEND) is not None


def test_schema_begrenzt_schrittanzeige_auf_1000_zeichen():
    def mit(laenge: int) -> dict:
        schritte = {"eintraege": [{"nr": 1, "anzeige": "x" * laenge, "erledigt": False}], "aktuell": 1}
        return nachricht("zustand_voll", **abbild(schritte=schritte))

    assert pruefe(mit(1000), AUSGEHEND) is None
    assert pruefe(mit(1001), AUSGEHEND) is not None


def test_steuerzeichen_werden_gefiltert_zeilenumbruch_und_tab_bleiben(kurz_run):
    boese = "a\x00b\x01c\x1b[31md\x7fe\x85f\nzeile2\tTab"

    async def ablauf():
        server = await mit_server(zustand=lambda: abbild(langfassung=boese, thema="t\x07hema"))
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo())
            antwort = await client.lies()
            await client.schliessen()
        finally:
            await server.stop()
        return antwort

    antwort = lauf(ablauf())
    assert antwort["langfassung"] == "abc[31mde" + "f\nzeile2\tTab"
    assert antwort["thema"] == "thema"


def test_steuerzeichen_flut_blaeht_die_zeile_nicht_auf(kurz_run):
    """200000 Steuerzeichen würden als \\u00XX je 6 Bytes (1,2 MB) gesendet; gefiltert bleibt die Zeile klein."""

    async def ablauf():
        server = await mit_server(zustand=lambda: abbild(langfassung="\x01" * 200_000))
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo())
            antwort = await client.lies()
            await client.schliessen()
        finally:
            await server.stop()
        return antwort

    assert lauf(ablauf())["langfassung"] == ""


def test_einzelner_surrogat_bricht_das_senden_nicht(kurz_run):
    async def ablauf():
        server = await mit_server()
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo())
            await client.lies()
            assert server.sende({"typ": "langfassung", "antwort_id": "a", "markdown": "a\ud800b"}) is True
            antwort = await client.lies()
            await client.schliessen()
        finally:
            await server.stop()
        return antwort

    assert lauf(ablauf())["markdown"] == "ab"


# ── N-1/F-03: zweite Instanz, eigener Socket ────────────────────


def test_zweiter_start_bei_laufender_instanz_bricht_ab_und_laesst_socket_bestehen(kurz_run):
    async def ablauf():
        erste = await mit_server()
        try:
            zweite = AnzeigeServer(zustand_quelle=abbild, schwaerzer=Schwaerzer())
            with pytest.raises(IpcFehler):
                await zweite.start()
            await zweite.stop()  # darf den fremden Socket nicht löschen
            assert os.path.exists(erste.pfad)
            client = await Client.verbinde(erste.pfad)
            await client.sende(hallo())
            assert (await client.lies())["typ"] == "zustand_voll"
            await client.schliessen()
        finally:
            await erste.stop()
        assert not erste.pfad.exists()

    lauf(ablauf())


def test_lauschender_fremder_socket_wird_nicht_ersetzt(kurz_run):
    """Ohne Sperre, aber mit Listener am Pfad: kein ECONNREFUSED, also bleibt der Socket bestehen."""
    (kurz_run / "jarvis").mkdir(mode=0o700)
    pfad = kurz_run / "jarvis" / "anzeige.sock"
    fremd = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    fremd.bind(str(pfad))
    fremd.listen()
    try:
        with pytest.raises(IpcFehler):
            lauf(mit_server())
        assert pfad.exists()
    finally:
        fremd.close()


def test_sperre_wird_nach_stop_freigegeben(kurz_run):
    async def ablauf():
        for _ in range(2):
            server = await mit_server()
            await server.stop()

    lauf(ablauf())


def test_stop_loescht_nur_den_eigenen_socket(kurz_run):
    async def ablauf():
        server = await mit_server()
        pfad = server.pfad
        os.unlink(pfad)  # jemand ersetzt den Socket durch einen anderen
        fremd = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        fremd.bind(str(pfad))
        try:
            await server.stop()
            assert pfad.exists()
        finally:
            fremd.close()

    lauf(ablauf())


# ── N-2: Drosselung ─────────────────────────────────────────────


def test_tausend_ungueltige_nachrichten_erzeugen_begrenzt_viele_eintraege(kurz_run, caplog):
    ungueltig = nachricht("bedienung", aktion="gibt_es_nicht")

    async def ablauf():
        server = await mit_server()
        try:
            client = await Client.verbinde(server.pfad)
            with contextlib.suppress(ConnectionError):
                await client.sende(b"".join(ipc_zeile(ungueltig) for _ in range(1000)))
            getrennt = await client.getrennt()
            await client.schliessen()
            await bis(lambda: not server.verbunden)
        finally:
            await server.stop()
        return getrennt

    with caplog.at_level(logging.INFO, logger="jarvis.ipc"):
        getrennt = lauf(ablauf())
    assert getrennt
    eintraege = [r for r in caplog.records if r.name == "jarvis.ipc"]
    assert len(eintraege) <= ipc_server.MAX_ABLEHNUNGEN + 5
    assert any("zu viele" in r.getMessage() for r in eintraege)


def test_gueltige_nachrichten_zaehlen_nicht_als_ablehnung(kurz_run):
    eingang = []

    async def ablauf():
        server = await mit_server(eingang=eingang.append)
        try:
            client = await Client.verbinde(server.pfad)
            for i in range(ipc_server.MAX_ABLEHNUNGEN * 3):
                await client.sende({**nachricht("bedienung", i, aktion="zurueck")})
            await bis(lambda: len(eingang) == ipc_server.MAX_ABLEHNUNGEN * 3)
            assert server.verbunden
            await client.schliessen()
        finally:
            await server.stop()

    lauf(ablauf())


def ipc_zeile(obj: dict) -> bytes:
    import json

    return (json.dumps(obj) + "\n").encode()


# ── N-3: XDG_RUNTIME_DIR ────────────────────────────────────────


def test_xdg_runtime_dir_fehlt_auf_platte(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "gibt-es-nicht"))
    with pytest.raises(IpcFehler, match="XDG_RUNTIME_DIR"):
        socket_pfad()


def test_xdg_runtime_dir_ist_eine_datei(monkeypatch, tmp_path):
    datei = tmp_path / "datei"
    datei.write_text("x")
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(datei))
    with pytest.raises(IpcFehler, match="XDG_RUNTIME_DIR"):
        socket_pfad()


@pytest.mark.parametrize("modus", [0o755, 0o750, 0o770, 0o777, 0o701])
def test_xdg_runtime_dir_nicht_0700(kurz_run, modus):
    kurz_run.chmod(modus)
    with pytest.raises(IpcFehler, match="0700"):
        socket_pfad()


def test_xdg_runtime_dir_fremder_eigentuemer(kurz_run, monkeypatch):
    monkeypatch.setattr(ipc_server, "_eigene_uid", lambda: os.getuid() + 1)
    with pytest.raises(IpcFehler, match="Eigentümer"):
        socket_pfad()


def test_xdg_runtime_dir_ist_symlink(kurz_run, tmp_path, monkeypatch):
    ziel = kurz_run / "ziel"
    ziel.mkdir(mode=0o700)
    link = tmp_path / "link"
    link.symlink_to(ziel)
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(link))
    with pytest.raises(IpcFehler, match="XDG_RUNTIME_DIR"):
        socket_pfad()


def test_start_mit_fremdem_xdg_runtime_dir_schlaegt_fehl(kurz_run):
    kurz_run.chmod(0o755)
    with pytest.raises(IpcFehler):
        lauf(mit_server())


# ── F-04: anzeige_fehler protokollieren ─────────────────────────


def test_anzeige_fehler_wird_protokolliert_auch_ohne_empfaenger(kurz_run, caplog):
    async def ablauf():
        server = await mit_server()  # kein bei_nachricht
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(nachricht("anzeige_fehler", art="render_fehler", bezug_id=3))
            await client.sende(nachricht("anzeige_fehler", 1, art="böse\nzeile\x1b[0m"))
            await asyncio.sleep(0.2)
            await client.schliessen()
        finally:
            await server.stop()

    with caplog.at_level(logging.INFO, logger="jarvis.ipc"):
        lauf(ablauf())
    meldungen = [r.getMessage() for r in caplog.records]
    assert any("anzeige_fehler" in m and "render_fehler" in m for m in meldungen)
    assert not any("\n" in m or "\x1b" in m for m in meldungen)


def test_anzeige_fehler_wird_auch_mit_empfaenger_protokolliert(kurz_run, caplog):
    eingang = []

    async def ablauf():
        server = await mit_server(eingang=eingang.append)
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(nachricht("anzeige_fehler", art="render_fehler"))
            await bis(lambda: eingang)
            await client.schliessen()
        finally:
            await server.stop()

    with caplog.at_level(logging.INFO, logger="jarvis.ipc"):
        lauf(ablauf())
    assert any("anzeige_fehler" in r.getMessage() for r in caplog.records)


# ── F-05: Aufräumen, wenn start_unix_server scheitert ───────────


def test_scheitert_start_unix_server_wird_aufgeraeumt(kurz_run, monkeypatch):
    async def kaputt(*args, **kwargs):
        raise OSError("kaputt")

    async def ablauf():
        server = AnzeigeServer(zustand_quelle=abbild, schwaerzer=Schwaerzer())
        with monkeypatch.context() as m:
            m.setattr(asyncio, "start_unix_server", kaputt)
            with pytest.raises(OSError, match="kaputt"):
                await server.start()
        pfad = socket_pfad()
        assert not pfad.exists()  # Socket-Datei entfernt
        await server.start()  # Sperre freigegeben, erneuter Start möglich
        await server.stop()

    lauf(ablauf())
