"""TASK-019: IPC-Server Kern ↔ Anzeige (ARCH-005, ARCH-025, docs/ipc-api.md v1).

Akzeptanz: SWR-CORE-022 (nur Unix-Socket 0600, kein TCP/UDP-Lauschport, fremde UID abgewiesen),
Auflage A-4 (Typ-Allowlist je Richtung, FormatChecker für date-time), A-9 (Testschlüssel nie an die Anzeige).
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import os
import shutil
import socket
import stat
import tempfile
from pathlib import Path

import pytest

from jarvis.ipc import schema as ipc_schema
from jarvis.ipc import server as ipc_server
from jarvis.ipc.schema import AUSGEHEND, EINGEHEND, pruefe
from jarvis.ipc.server import MAX_ZEILE, AnzeigeServer, IpcFehler, socket_pfad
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


# ── Schema (A-4) ────────────────────────────────────────────────


def test_schema_kopie_gleich_docs():
    """Schema ist führend: die im Paket mitgelieferte Kopie entspricht docs/schemas."""
    docs = json.loads((WURZEL / "docs/schemas/ipc-nachricht.schema.json").read_text(encoding="utf-8"))
    assert ipc_schema.lade_schema() == docs


def test_allowlist_je_richtung():
    assert {"hallo", "fenster_geschlossen", "bedienung", "anzeige_fehler"} == EINGEHEND
    alle = {d["$ref"].rsplit("/", 1)[1] for d in ipc_schema.lade_schema()["oneOf"]}
    assert alle == EINGEHEND | AUSGEHEND
    assert not EINGEHEND & AUSGEHEND


GUELTIG_EIN = {
    "hallo": hallo(),
    "fenster_geschlossen": nachricht("fenster_geschlossen", fenster_id="verlauf-1", ursache="maus"),
    "bedienung": nachricht("bedienung", aktion="zurueck"),
    "anzeige_fehler": nachricht("anzeige_fehler", art="render", bezug_id=3),
}
UNGUELTIG_EIN = {
    "hallo": nachricht("hallo", client="fremd", client_version="1"),
    "fenster_geschlossen": nachricht("fenster_geschlossen", fenster_id="X Y", ursache="maus"),
    "bedienung": nachricht("bedienung", aktion="mute"),
    "anzeige_fehler": nachricht("anzeige_fehler", art="x", inhalt="geheim"),
}
GUELTIG_AUS = {
    "zustand_voll": nachricht("zustand_voll", **abbild()),
    "zustand": nachricht("zustand", zustand="arbeiten", thema="Cronjob", offline=False),
    "modus": nachricht("modus", modus="schritte", schritt=1, schritte_gesamt=3),
    "kosten": nachricht("kosten", kosten=kosten()),
    "langfassung": nachricht("langfassung", antwort_id="a-1", markdown="## Titel"),
    "zwischenmeldung": nachricht("zwischenmeldung", an=True, text="Ich denke …"),
    "schritte": nachricht(
        "schritte", schritte={"eintraege": [{"nr": 1, "anzeige": "a", "erledigt": False}], "aktuell": 1}
    ),
    "pegel": nachricht("pegel", wert=0.5),
    "debug": nachricht("debug", an=True),
    "debug_text": nachricht("debug_text", text="hallo", erkenner="vosk"),
    "fenster_oeffnen": nachricht("fenster_oeffnen", fenster_id="hilfe", art="hilfe", titel="Hilfe", markdown="x"),
    "fenster_schliessen": nachricht("fenster_schliessen", fenster_id="@oberstes"),
    "anzeige_leeren": nachricht("anzeige_leeren"),
    "scrollen": nachricht("scrollen", richtung="runter"),
    "meldung": nachricht("meldung", stufe="warnung", text="80 %", dauer_s=5),
}
UNGUELTIG_AUS = {
    "zustand_voll": nachricht("zustand_voll", **abbild(zustand="schlafen")),
    "zustand": nachricht("zustand", zustand="arbeiten", thema="x"),
    "modus": nachricht("modus", modus="lang", schritt=None, schritte_gesamt=None),
    "kosten": nachricht("kosten", kosten={**kosten(), "zugang": "x"}),
    "langfassung": nachricht("langfassung", antwort_id="a 1", markdown="x"),
    "zwischenmeldung": nachricht("zwischenmeldung", an=True, text="x" * 81),
    "schritte": nachricht("schritte", schritte={"eintraege": [], "aktuell": 1}),
    "pegel": nachricht("pegel", wert=1.5),
    "debug": nachricht("debug", an="ja"),
    "debug_text": nachricht("debug_text", text="x", erkenner="google"),
    "fenster_oeffnen": nachricht("fenster_oeffnen", fenster_id="h", art="web", titel="t", markdown="x"),
    "fenster_schliessen": nachricht("fenster_schliessen", fenster_id="@alle"),
    "anzeige_leeren": nachricht("anzeige_leeren", extra=1),
    "scrollen": nachricht("scrollen", richtung="seitwaerts"),
    "meldung": nachricht("meldung", stufe="panik", text="x"),
}


def test_vertrag_jede_art_hat_beispiele():
    assert set(GUELTIG_EIN) == set(UNGUELTIG_EIN) == EINGEHEND
    assert set(GUELTIG_AUS) == set(UNGUELTIG_AUS) == AUSGEHEND


@pytest.mark.parametrize("typ", sorted(EINGEHEND))
def test_vertrag_eingehend(typ):
    assert pruefe(GUELTIG_EIN[typ], EINGEHEND) is None
    assert pruefe(UNGUELTIG_EIN[typ], EINGEHEND) is not None


@pytest.mark.parametrize("typ", sorted(AUSGEHEND))
def test_vertrag_ausgehend(typ):
    assert pruefe(GUELTIG_AUS[typ], AUSGEHEND) is None
    assert pruefe(UNGUELTIG_AUS[typ], AUSGEHEND) is not None


@pytest.mark.parametrize("typ", sorted(AUSGEHEND))
def test_kern_nimmt_ausgehende_arten_nicht_an(typ):
    """A-4: eine schemagültige Kern→Anzeige-Nachricht ist in Gegenrichtung nicht erlaubt."""
    assert "nicht erlaubt" in pruefe(GUELTIG_AUS[typ], EINGEHEND)


@pytest.mark.parametrize("zeit", ["kaputt", "2026-12-17", "2026-12-17T10:00:00", "2026-13-01T10:00:00Z", 5])
def test_formatchecker_date_time_aktiv(zeit):
    assert pruefe({**hallo(), "zeit": zeit}, EINGEHEND) is not None


@pytest.mark.parametrize("zeit", ["2026-12-17T10:00:00Z", "2026-12-17T10:00:00.123+01:00", "2026-12-17t10:00:00z"])
def test_formatchecker_date_time_gueltig(zeit):
    assert pruefe({**hallo(), "zeit": zeit}, EINGEHEND) is None


def test_pruefe_kein_objekt_und_fehlender_typ():
    assert pruefe([1], EINGEHEND) is not None
    assert pruefe({"v": 1}, EINGEHEND) is not None


# ── Pfad und Rechte (SWR-CORE-022) ──────────────────────────────


def test_socket_pfad_unter_xdg_runtime_dir(kurz_run):
    assert socket_pfad() == kurz_run / "jarvis" / "anzeige.sock"


def test_socket_pfad_ohne_xdg_runtime_dir(monkeypatch):
    monkeypatch.delenv("XDG_RUNTIME_DIR")
    with pytest.raises(IpcFehler):
        socket_pfad()


def test_socket_pfad_zu_lang(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / ("x" * 120)))
    with pytest.raises(IpcFehler, match="zu lang"):
        socket_pfad()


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


def test_verzeichnis_rechte_werden_korrigiert(kurz_run):
    (kurz_run / "jarvis").mkdir(mode=0o755)
    (kurz_run / "jarvis").chmod(0o755)

    async def ablauf():
        server = await mit_server()
        assert stat.S_IMODE(os.lstat(server.pfad.parent).st_mode) == 0o700
        await server.stop()

    lauf(ablauf())


def test_verzeichnis_als_symlink_abgewiesen(kurz_run):
    ziel = kurz_run / "woanders"
    ziel.mkdir()
    (kurz_run / "jarvis").symlink_to(ziel)
    with pytest.raises(IpcFehler):
        lauf(mit_server())


def test_veralteter_socket_wird_ersetzt(kurz_run):
    alt = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    (kurz_run / "jarvis").mkdir(mode=0o700)
    alt.bind(str(kurz_run / "jarvis" / "anzeige.sock"))
    alt.close()

    async def ablauf():
        server = await mit_server()
        client = await Client.verbinde(server.pfad)
        await client.sende(hallo())
        assert (await client.lies())["typ"] == "zustand_voll"
        await client.schliessen()
        await server.stop()

    lauf(ablauf())


def test_fremde_datei_am_socketpfad_wird_nicht_geloescht(kurz_run):
    (kurz_run / "jarvis").mkdir(mode=0o700)
    datei = kurz_run / "jarvis" / "anzeige.sock"
    datei.write_text("x")
    with pytest.raises(IpcFehler):
        lauf(mit_server())
    assert datei.read_text() == "x"


def _socket_inodes() -> set[str]:
    inodes = set()
    for fd in os.listdir("/proc/self/fd"):
        try:
            ziel = os.readlink(f"/proc/self/fd/{fd}")
        except OSError:
            continue
        if ziel.startswith("socket:["):
            inodes.add(ziel[8:-1])
    return inodes


def _inet_lauschend(inodes: set[str]) -> list[str]:
    """Nachbau von `ss -ltnup` für diesen Prozess: TCP im Zustand LISTEN (0A) bzw. jeder UDP-Socket."""
    treffer = []
    for datei in ("tcp", "tcp6", "udp", "udp6"):
        pfad = Path("/proc/net") / datei
        if not pfad.exists():
            continue
        for zeile_ in pfad.read_text().splitlines()[1:]:
            felder = zeile_.split()
            lauscht = felder[3] == "0A" if datei.startswith("tcp") else True
            if lauscht and felder[9] in inodes:
                treffer.append(f"{datei} {felder[1]}")
    return treffer


def _unix_lauschend(inodes: set[str]) -> list[str]:
    """Nachbau von `ss -lx` für diesen Prozess: Unix-Sockets mit Flag __SO_ACCEPTCON (00010000)."""
    treffer = []
    for zeile_ in Path("/proc/net/unix").read_text().splitlines()[1:]:
        felder = zeile_.split()
        if len(felder) >= 8 and felder[3] == "00010000" and felder[6] in inodes:
            treffer.append(felder[7])
    return treffer


def test_swr_core_022_kein_tcp_udp_port_nur_unix_socket(kurz_run):
    async def ablauf():
        server = await mit_server()
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo())
            await client.lies()
            inodes = _socket_inodes()
            assert _inet_lauschend(inodes) == []
            assert _unix_lauschend(inodes) == [str(server.pfad)]
            await client.schliessen()
        finally:
            await server.stop()

    lauf(ablauf())


# ── Peer-UID (SWR-CORE-022) ─────────────────────────────────────


def test_echte_peer_uid_ist_eigene(kurz_run):
    a, b = socket.socketpair(socket.AF_UNIX)
    try:
        assert ipc_server._peer_uid(a) == os.getuid()
    finally:
        a.close()
        b.close()


def test_fremde_uid_wird_abgewiesen(kurz_run, monkeypatch, caplog):
    monkeypatch.setattr(ipc_server, "_peer_uid", lambda sock: os.getuid() + 1)
    eingang = []

    async def ablauf():
        server = await mit_server(eingang=eingang.append)
        try:
            client = await Client.verbinde(server.pfad)
            with contextlib.suppress(ConnectionError, BrokenPipeError):
                await client.sende(hallo())
            assert await client.getrennt()
            assert not server.verbunden
            assert not server.sende({"typ": "debug", "an": True})
        finally:
            await server.stop()

    with caplog.at_level(logging.WARNING, logger="jarvis.ipc"):
        lauf(ablauf())
    assert eingang == []
    assert any("fremder UID" in r.getMessage() for r in caplog.records)


def test_peer_uid_unlesbar_wird_abgewiesen(kurz_run, monkeypatch, caplog):
    def kaputt(sock):
        raise OSError("keine Angabe")

    monkeypatch.setattr(ipc_server, "_peer_uid", kaputt)

    async def ablauf():
        server = await mit_server()
        try:
            client = await Client.verbinde(server.pfad)
            assert await client.getrennt()
        finally:
            await server.stop()

    with caplog.at_level(logging.WARNING, logger="jarvis.ipc"):
        lauf(ablauf())
    assert any("Peer" in r.getMessage() for r in caplog.records)


# ── Eingang (A-4) ───────────────────────────────────────────────


@pytest.mark.parametrize("typ", sorted(AUSGEHEND) + ["befehl", "mute", "kosten_zuruecksetzen"])
def test_a4_nicht_erlaubte_art_abgewiesen_und_protokolliert(kurz_run, caplog, typ):
    eingang = []
    fremd = GUELTIG_AUS.get(typ, nachricht(typ, wert=1))

    async def ablauf():
        server = await mit_server(eingang=eingang.append)
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo(0))
            assert (await client.lies())["typ"] == "zustand_voll"
            await client.sende({**fremd, "id": 1})
            # Verbindung bleibt: nachfolgende gültige Nachricht kommt an
            await client.sende(GUELTIG_EIN["bedienung"] | {"id": 2})
            await bis(lambda: eingang)
            await client.schliessen()
        finally:
            await server.stop()

    with caplog.at_level(logging.WARNING, logger="jarvis.ipc"):
        lauf(ablauf())
    assert [m["typ"] for m in eingang] == ["bedienung"]
    meldungen = [r.getMessage() for r in caplog.records]
    assert any("abgewiesen" in m and "nicht erlaubt" in m for m in meldungen)


def test_ungueltige_erlaubte_nachricht_verworfen_ohne_inhalt_im_protokoll(kurz_run, caplog):
    eingang = []

    async def ablauf():
        server = await mit_server(eingang=eingang.append)
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(nachricht("anzeige_fehler", art="x", inhalt="VERTRAULICH-123"))
            await client.sende(GUELTIG_EIN["fenster_geschlossen"])
            await bis(lambda: eingang)
            await client.schliessen()
        finally:
            await server.stop()

    with caplog.at_level(logging.DEBUG, logger="jarvis.ipc"):
        lauf(ablauf())
    assert [m["typ"] for m in eingang] == ["fenster_geschlossen"]
    assert "VERTRAULICH" not in caplog.text
    assert "abgewiesen" in caplog.text


def test_typ_im_protokoll_wird_nicht_roh_uebernommen(kurz_run, caplog):
    async def ablauf():
        server = await mit_server()
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(nachricht("x\n" + KEY))
            await client.sende(hallo())
            await client.lies()
            await client.schliessen()
        finally:
            await server.stop()

    with caplog.at_level(logging.DEBUG, logger="jarvis.ipc"):
        lauf(ablauf())
    assert KEY not in caplog.text
    assert "abgewiesen" in caplog.text


@pytest.mark.parametrize(
    "roh",
    [b"kein json\n", b"\xff\xfe\n", b"[1,2]\n", zeile({**hallo(), "v": 2})],
    ids=["kein-json", "kein-utf8", "kein-objekt", "falsche-version"],
)
def test_rahmenfehler_trennt_verbindung(kurz_run, caplog, roh):
    async def ablauf():
        server = await mit_server()
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(roh)
            assert await client.getrennt()
        finally:
            await server.stop()

    with caplog.at_level(logging.WARNING, logger="jarvis.ipc"):
        lauf(ablauf())
    assert caplog.records


def test_ndjson_laengengrenze_trennt(kurz_run, caplog):
    async def ablauf():
        server = await mit_server()
        try:
            client = await Client.verbinde(server.pfad)
            with contextlib.suppress(ConnectionError, BrokenPipeError):
                await client.sende(b"x" * (MAX_ZEILE + 10) + b"\n")
            assert await client.getrennt()
            assert not server.verbunden
        finally:
            await server.stop()

    with caplog.at_level(logging.WARNING, logger="jarvis.ipc"):
        lauf(ablauf())
    assert any("Länge" in r.getMessage() for r in caplog.records)


def test_zeile_genau_an_der_grenze_wird_angenommen(kurz_run):
    eingang = []

    async def ablauf():
        server = await mit_server(eingang=eingang.append, max_zeile=200)
        try:
            client = await Client.verbinde(server.pfad)
            roh = json.dumps(GUELTIG_EIN["bedienung"]).encode()
            await client.sende(roh + b" " * (200 - len(roh) - 1) + b"\n")
            await bis(lambda: eingang)
            await client.schliessen()
        finally:
            await server.stop()

    lauf(ablauf())
    assert eingang[0]["aktion"] == "zurueck"


def test_unvollstaendige_letzte_zeile_wird_verworfen(kurz_run):
    eingang = []

    async def ablauf():
        server = await mit_server(eingang=eingang.append)
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(json.dumps(GUELTIG_EIN["bedienung"]).encode())
            await client.schliessen()
            await bis(lambda: not server.verbunden)
        finally:
            await server.stop()

    lauf(ablauf())
    assert eingang == []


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
            await client.sende(GUELTIG_EIN["bedienung"])
            await client.sende(GUELTIG_EIN["bedienung"] | {"id": 1})
            await bis(lambda: len(eingang) == 2)
            await client.schliessen()
        finally:
            await server.stop()

    with caplog.at_level(logging.DEBUG, logger="jarvis.ipc"):
        lauf(ablauf())
    assert KEY not in caplog.text


# ── Zustandsabbild, Ausgang, Wiederverbindung ───────────────────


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
    assert pruefe(antwort, AUSGEHEND) is None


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
    assert pruefe(a, AUSGEHEND) is None and pruefe(b, AUSGEHEND) is None


def test_ausgang_ungueltig_oder_eingehende_art_wird_nicht_gesendet(kurz_run, caplog):
    async def ablauf():
        server = await mit_server()
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo())
            await client.lies()
            assert not server.sende({"typ": "hallo", "client": "jarvis-anzeige", "client_version": "1"})
            assert not server.sende({"typ": "pegel", "wert": 7})
            assert server.sende({"typ": "debug", "an": True})
            folgende = await client.lies()
            await client.schliessen()
        finally:
            await server.stop()
        return folgende

    with caplog.at_level(logging.ERROR, logger="jarvis.ipc"):
        folgende = lauf(ablauf())
    assert folgende["typ"] == "debug" and folgende["id"] == 1
    assert len(caplog.records) == 2


def test_ohne_verbindung_wird_nichts_gepuffert(kurz_run):
    async def ablauf():
        server = await mit_server()
        try:
            assert not server.sende({"typ": "debug", "an": True})
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo())
            erste = await client.lies()
            await client.schliessen()
        finally:
            await server.stop()
        return erste

    assert lauf(ablauf())["typ"] == "zustand_voll"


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


def test_fehlerhaftes_zustandsabbild_wird_nicht_gesendet(kurz_run, caplog):
    async def ablauf():
        server = await mit_server(zustand=lambda: abbild(zustand="unbekannt"))
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo())
            await bis(lambda: server.verbunden)
            assert server.sende({"typ": "debug", "an": True})
            antwort = await client.lies()
            await client.schliessen()
        finally:
            await server.stop()
        return antwort

    with caplog.at_level(logging.ERROR, logger="jarvis.ipc"):
        antwort = lauf(ablauf())
    assert antwort["typ"] == "debug"
    assert caplog.records


# ── A-9: Testschlüssel nie an die Anzeige ───────────────────────


def test_a9_testschluessel_in_keiner_nachricht_an_die_anzeige(kurz_run):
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


def test_bindefehler_schliesst_socket_und_stellt_umask_wieder_her(kurz_run):
    maske = os.umask(0o022)
    os.umask(maske)
    server = AnzeigeServer(
        zustand_quelle=abbild, schwaerzer=Schwaerzer(), pfad=kurz_run / ("y" * 100) / "anzeige.sock"
    )
    with pytest.raises(OSError):
        lauf(server.start())
    aktuell = os.umask(maske)
    assert aktuell == maske


def test_zustandsquelle_wirft_kein_abbild_verbindung_bleibt(kurz_run, caplog):
    def kaputt():
        raise RuntimeError("weg " + KEY)

    async def ablauf():
        server = await mit_server(zustand=kaputt)
        try:
            client = await Client.verbinde(server.pfad)
            await client.sende(hallo())
            await bis(lambda: server.verbunden)
            assert server.sende({"typ": "debug", "an": True})
            antwort = await client.lies()
            await client.schliessen()
        finally:
            await server.stop()
        return antwort

    with caplog.at_level(logging.ERROR, logger="jarvis.ipc"):
        assert lauf(ablauf())["typ"] == "debug"
    assert "Zustandsabbild" in caplog.text
    assert KEY not in caplog.text
