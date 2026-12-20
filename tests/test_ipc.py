"""IPC-Server Kern ↔ Anzeige (docs/ipc-api.md v1): Socket-Rechte, Zustandsabbild, Ausgang, Wiederverbindung."""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import os
import shutil
import stat
import tempfile
from pathlib import Path

import pytest

from jarvis.ipc.server import MAX_ZEILE, AnzeigeServer, IpcFehler
from jarvis.sec.schwaerzung import MARKE, Schwaerzer

WURZEL = Path(__file__).resolve().parents[1]
PRAEFIX = "sk-ant" + "-"
KEY = PRAEFIX + "test-" + "Q" * 40
ZEIT = "2026-12-17T10:00:00+01:00"
FRIST = 5.0


# ── Hilfen ──────────────────────────────────────────────────────


@pytest.fixture
def kurz_run(monkeypatch):
    """Kurzer XDG_RUNTIME_DIR: Unix-Socket-Pfade sind auf ~107 Zeichen begrenzt, tmp_path ist zu lang."""
    verzeichnis = tempfile.mkdtemp(prefix="jv", dir="/tmp")
    os.chmod(verzeichnis, 0o700)
    monkeypatch.setenv("XDG_RUNTIME_DIR", verzeichnis)
    yield Path(verzeichnis)
    shutil.rmtree(verzeichnis, ignore_errors=True)


def kosten() -> dict:
    return {
        "heute_usd": 0.42,
        "monat_usd": 18.1,
        "budget_usd": 100,
        "rest_usd": 81.9,
        "warnstufe": "normal",
        "geschaetzt": True,
        "zugang": "haupt",
        "zugang_name": "Claude",
    }


def abbild(**ueber) -> dict:
    daten = {
        "zustand": "zuhoeren",
        "thema": None,
        "modus": "kurz",
        "kosten": kosten(),
        "offline": False,
        "debug": False,
        "langfassung": None,
        "schritte": None,
        "fenster": [],
        "zwischenmeldung": None,
    }
    daten.update(ueber)
    return daten


def nachricht(typ: str, id_: int = 0, **felder) -> dict:
    return {"v": 1, "typ": typ, "id": id_, "zeit": ZEIT, **felder}


def hallo(id_: int = 0) -> dict:
    return nachricht("hallo", id_, client="jarvis-anzeige", client_version="0.1.0")


def zeile(obj: dict) -> bytes:
    return (json.dumps(obj) + "\n").encode()


class Client:
    def __init__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self.reader, self.writer, self.roh = reader, writer, b""

    @classmethod
    async def verbinde(cls, pfad: Path) -> Client:
        r, w = await asyncio.wait_for(asyncio.open_unix_connection(str(pfad), limit=4 * MAX_ZEILE), FRIST)
        return cls(r, w)

    async def sende(self, obj: dict | bytes) -> None:
        self.writer.write(obj if isinstance(obj, bytes) else zeile(obj))
        await self.writer.drain()

    async def lies(self) -> dict:
        roh = await asyncio.wait_for(self.reader.readline(), FRIST)
        assert roh, "Verbindung unerwartet getrennt"
        self.roh += roh
        return json.loads(roh)

    async def getrennt(self) -> bool:
        """True, wenn der Server die Verbindung schließt (EOF/Reset), ohne vorher etwas zu senden."""
        try:
            roh = await asyncio.wait_for(self.reader.read(), FRIST)
        except ConnectionResetError:
            return True
        self.roh += roh
        return roh == b""

    async def schliessen(self) -> None:
        self.writer.close()
        with contextlib.suppress(ConnectionError, BrokenPipeError):
            await self.writer.wait_closed()


def lauf(coro):
    return asyncio.run(asyncio.wait_for(coro, 20))


async def mit_server(schwaerzer=None, zustand=None, eingang=None, **kw) -> AnzeigeServer:
    server = AnzeigeServer(
        zustand_quelle=zustand or (lambda: abbild()),
        schwaerzer=schwaerzer or Schwaerzer(),
        bei_nachricht=eingang,
        **kw,
    )
    await server.start()
    return server


async def bis(bedingung, frist: float = FRIST) -> None:
    schleife = asyncio.get_running_loop()
    ende = schleife.time() + frist
    while not bedingung():
        assert schleife.time() < ende, "Bedingung nicht erreicht"
        await asyncio.sleep(0.01)


def test_rechte_verzeichnis_0700_socket_0600(kurz_run):
    async def ablauf():
        server = await mit_server()
        try:
            pfad = server.pfad
            assert stat.S_ISSOCK(os.lstat(pfad).st_mode)
            assert stat.S_IMODE(os.lstat(pfad).st_mode) == 0o600
            assert stat.S_IMODE(os.lstat(pfad.parent).st_mode) == 0o700
        finally:
            await server.stop()
        assert not pfad.exists()

    lauf(ablauf())


def test_fehler_im_empfaenger_trennt_nicht(kurz_run, caplog):
    eingang = []

    def empfaenger(msg):
        eingang.append(msg)
        if len(eingang) == 1:
            raise RuntimeError("kaputt " + KEY)

    async def ablauf():
        schw = Schwaerzer()
        schw.registriere(KEY)
        server = await mit_server(schwaerzer=schw, eingang=empfaenger)
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(nachricht("bedienung", 0, aktion="x"))
            await client.sende(nachricht("bedienung", 1, aktion="x"))
            await bis(lambda: len(eingang) == 2)
            await client.schliessen()
        finally:
            await server.stop()

    with caplog.at_level(logging.DEBUG, logger="jarvis.ipc"):
        lauf(ablauf())
    assert KEY not in caplog.text


def test_hallo_liefert_zustandsabbild(kurz_run):
    async def ablauf():
        server = await mit_server(zustand=lambda: abbild(zustand="arbeiten", thema="Cronjob"))
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo())
            antwort = await client.lies()
            await client.schliessen()
        finally:
            await server.stop()
        return antwort

    antwort = lauf(ablauf())
    assert antwort["typ"] == "zustand_voll"
    assert antwort["zustand"] == "arbeiten" and antwort["thema"] == "Cronjob"
    assert antwort["v"] == 1 and antwort["id"] == 0


def test_ausgang_laufende_id_und_gueltig(kurz_run):
    async def ablauf():
        server = await mit_server()
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo())
            await client.lies()
            assert server.sende({"typ": "zustand", "zustand": "arbeiten", "thema": None, "offline": False})
            ergebnis = [await client.lies()]
            assert server.sende({"typ": "pegel", "wert": 0.3})  # kein Rückstau mehr → Pegel wird gesendet
            ergebnis.append(await client.lies())
            await client.schliessen()
        finally:
            await server.stop()
        return ergebnis

    a, b = lauf(ablauf())
    assert (a["id"], b["id"]) == (1, 2)
    assert a["typ"] == "zustand" and b["typ"] == "pegel"


def test_wiederverbindung_nach_trennung(kurz_run):
    async def ablauf():
        server = await mit_server()
        try:
            for _ in range(3):
                client = await Client.verbinde(server.pfad)
                await client.sende(hallo())
                antwort = await client.lies()
                assert antwort["typ"] == "zustand_voll" and antwort["id"] == 0
                await client.schliessen()
                await bis(lambda: not server.verbunden)
        finally:
            await server.stop()

    lauf(ablauf())


def test_neue_anzeige_ersetzt_alte(kurz_run):
    async def ablauf():
        server = await mit_server()
        try:
            alt = await Client.verbinde(server.pfad)
            await alt.sende(hallo())
            await alt.lies()
            neu = await Client.verbinde(server.pfad)
            await neu.sende(hallo())
            assert (await neu.lies())["typ"] == "zustand_voll"
            assert await alt.getrennt()
            assert server.sende({"typ": "debug", "an": False})
            assert (await neu.lies())["typ"] == "debug"
            await neu.schliessen()
        finally:
            await server.stop()

    lauf(ablauf())


def test_kern_ueberlebt_absturz_der_anzeige(kurz_run):
    """Abbruch mitten im Senden: der Server bleibt erreichbar."""

    async def ablauf():
        server = await mit_server()
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo())
            await client.lies()
            client.writer.transport.abort()
            await bis(lambda: not server.verbunden)
            for _ in range(5):
                server.sende({"typ": "pegel", "wert": 0.1})
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo())
            assert (await client.lies())["typ"] == "zustand_voll"
            await client.schliessen()
        finally:
            await server.stop()

    lauf(ablauf())


def test_rueckstau_pegel_verworfen_sonst_trennen(kurz_run, caplog):
    async def ablauf():
        server = await mit_server(puffer=4)
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo())
            await client.lies()
            # synchron hintereinander: der Schreiber kommt nicht dazwischen
            assert server.sende({"typ": "debug", "an": True})
            assert not server.sende({"typ": "pegel", "wert": 0.2})  # Rückstau → verworfen
            for _ in range(3):
                assert server.sende({"typ": "debug", "an": True})
            assert not server.sende({"typ": "debug", "an": False})  # Puffer voll → trennen
            assert not server.verbunden
            await client.getrennt()
        finally:
            await server.stop()

    with caplog.at_level(logging.WARNING, logger="jarvis.ipc"):
        lauf(ablauf())
    assert any("Sendepuffer voll" in r.getMessage() for r in caplog.records)


def test_start_zweimal_und_stop_ohne_start(kurz_run):
    async def ablauf():
        server = AnzeigeServer(zustand_quelle=abbild, schwaerzer=Schwaerzer())
        await server.stop()
        await server.start()
        with pytest.raises(IpcFehler):
            await server.start()
        await server.stop()
        await server.stop()

    lauf(ablauf())


def test_schluessel_in_keiner_nachricht_an_die_anzeige(kurz_run):
    fremd = PRAEFIX + "api03-" + "Zz_-" * 6  # nicht registriert, nur am Muster erkennbar
    schw = Schwaerzer()
    schw.registriere(KEY)

    async def ablauf():
        server = await mit_server(
            schwaerzer=schw,
            zustand=lambda: abbild(thema="k " + KEY[:50], langfassung=f"# Titel\n{KEY}\n", zwischenmeldung=KEY[:60]),
        )
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo())
            await client.lies()
            sendungen = [
                {"typ": "langfassung", "antwort_id": "a-1", "markdown": f"Schlüssel: {KEY} und {fremd}"},
                {"typ": "meldung", "stufe": "fehler", "text": f"Fehler {KEY}", "dauer_s": None},
                {"typ": "debug_text", "text": KEY, "erkenner": "vosk"},
                {"typ": "zustand", "zustand": "arbeiten", "thema": KEY[:52], "offline": False},
                {"typ": "fenster_oeffnen", "fenster_id": "verlauf", "art": "verlauf", "titel": KEY, "markdown": KEY},
                {"typ": "schritte", "schritte": {"eintraege": [{"nr": 1, "anzeige": KEY, "erledigt": False}],
                                                 "aktuell": 1}},
            ]
            for s in sendungen:
                assert server.sende(s)
            for _ in sendungen:
                await client.lies()
            await client.schliessen()
            return client.roh
        finally:
            await server.stop()

    roh = lauf(ablauf()).decode()
    # Registrierter Wert und Muster werden geschwärzt; auch gekürzte Reste mit Präfix kommen nicht durch.
    assert KEY not in roh
    assert fremd not in roh
    assert PRAEFIX not in roh.replace(MARKE, "")
    assert roh.count(MARKE) >= 8


def test_stop_kehrt_auch_mit_nicht_lesendem_client_zurueck(kurz_run):
    """TASK-079: eine eingefrorene Anzeige (liest nicht) darf das Herunterfahren nicht blockieren."""
    async def ablauf():
        server = await mit_server(puffer=500)
        client = await Client.verbinde(server.pfad)
        await client.sende(hallo())
        await client.lies()
        for i in range(60):  # weit mehr, als in den Socketpuffer passt: der Schreiber hängt in drain()
            server.sende({"typ": "langfassung", "antwort_id": f"a{i}", "markdown": "x" * 100_000})
        await asyncio.sleep(0.2)
        await asyncio.wait_for(server.stop(), timeout=4)
        assert not server.verbunden

    lauf(ablauf())


# ── Peer-Prüfung per SO_PEERCRED (TASK-173, SWR-CORE-022) ───────


def test_fremde_uid_wird_abgewiesen_und_die_bestehende_anzeige_bleibt(kurz_run, caplog):
    """Zusätzlich zu den Dateirechten: ein Peer mit anderer UID (simuliert) bekommt weder Abbild noch Platz."""
    async def ablauf():
        fremd = {"an": False}
        server = await mit_server(peer=lambda sock: 4711 if fremd["an"] else os.getuid())
        try:
            eigene = await Client.verbinde(server.pfad)
            await eigene.sende(hallo())
            assert (await eigene.lies())["typ"] == "zustand_voll"
            fremd["an"] = True
            eindringling = await Client.verbinde(server.pfad)
            await eindringling.sende(hallo())
            assert await eindringling.getrennt() and eindringling.roh == b""  # nichts gesendet, getrennt
            await eindringling.schliessen()
            assert server.verbunden  # die eigene Anzeige wurde nicht ersetzt
            fremd["an"] = False
            await eigene.sende(hallo(1))
            assert (await eigene.lies())["typ"] == "zustand_voll"
            await eigene.schliessen()
        finally:
            await server.stop()

    with caplog.at_level(logging.DEBUG, logger="jarvis.ipc"):
        lauf(ablauf())
    assert "abgewiesen (uid=4711)" in caplog.text


def test_unbekannte_uid_wird_abgewiesen(kurz_run):
    """Lässt sich die UID nicht ermitteln, gilt: abweisen (Fail-closed)."""
    async def ablauf():
        server = await mit_server(peer=lambda sock: None)
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo())
            assert await client.getrennt() and client.roh == b""
            await client.schliessen()
            assert not server.verbunden
        finally:
            await server.stop()

    lauf(ablauf())


def test_eigene_uid_wird_mit_echtem_so_peercred_angenommen(kurz_run):
    """Ohne Simulation: die Standardprüfung liest die UID wirklich vom Socket (eigener Prozess = eigene UID)."""
    async def ablauf():
        server = await mit_server()
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo())
            assert (await client.lies())["typ"] == "zustand_voll"
            await client.schliessen()
        finally:
            await server.stop()

    lauf(ablauf())


def test_peer_uid_liest_die_uid_des_gegenuebers_und_meldet_fehler_als_none():
    import socket

    from jarvis.ipc.server import peer_uid

    a, b = socket.socketpair()
    try:
        assert peer_uid(a) == os.getuid() == peer_uid(b)
    finally:
        a.close()
        b.close()
    assert peer_uid(a) is None  # geschlossener Socket
    tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        assert peer_uid(tcp) is None  # kein Unix-Socket: keine Credentials
    finally:
        tcp.close()
