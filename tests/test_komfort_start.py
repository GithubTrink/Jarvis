"""TASK-088: Schlüsseldatei, Echo-Modul selbst laden, nur eine Instanz."""

from __future__ import annotations

import os
import subprocess
import sys
import time
from types import SimpleNamespace

import pytest

from jarvis.einzelinstanz import pid_datei, uebernehme
from jarvis.sec.schluesseldatei import NAME, lade_schluessel
from jarvis.voice.audio_in import lade_echo_cancel

GEHEIM = "sk-ant-test-" + "x" * 30


def _datei(tmp_path, inhalt: str):
    pfad = tmp_path / "schluessel.txt"
    pfad.write_text(inhalt, encoding="utf-8")
    pfad.chmod(0o600)
    return pfad


# ── Schlüsseldatei ──────────────────────────────────────────────


def test_schluessel_aus_datei_in_die_umgebung(tmp_path):
    umgebung: dict[str, str] = {}
    hinweise = lade_schluessel(umgebung, _datei(tmp_path, f"ANDERES=1\n# Kommentar\n{NAME}={GEHEIM}\nNOCH=2\n"))
    assert umgebung == {NAME: GEHEIM} and hinweise == []


def test_schluessel_formen_export_und_anfuehrungszeichen(tmp_path):
    for zeile in (f'export {NAME}="{GEHEIM}"', f"{NAME}='{GEHEIM}'", f"{NAME}={GEHEIM} # Kommentar"):
        umgebung: dict[str, str] = {}
        lade_schluessel(umgebung, _datei(tmp_path, zeile + "\n"))
        assert umgebung == {NAME: GEHEIM}, zeile


def test_umgebung_gewinnt_und_fehlende_datei_ist_kein_fehler(tmp_path):
    umgebung = {NAME: "aus-der-umgebung"}
    assert lade_schluessel(umgebung, _datei(tmp_path, f"{NAME}={GEHEIM}\n")) == []
    assert umgebung[NAME] == "aus-der-umgebung"
    leer: dict[str, str] = {}
    assert lade_schluessel(leer, tmp_path / "gibtsnicht") == [] and leer == {}


def test_hinweise_nennen_nie_den_wert_und_warnen_vor_offenen_rechten(tmp_path):
    pfad = _datei(tmp_path, f"{NAME}={GEHEIM}\n")
    pfad.chmod(0o644)
    hinweise = lade_schluessel({}, pfad)
    assert hinweise and all(GEHEIM not in h for h in hinweise)


def test_andere_variablen_werden_nie_uebernommen(tmp_path):
    umgebung: dict[str, str] = {}
    lade_schluessel(umgebung, _datei(tmp_path, "PATH=/boese\nHOME=/x\n"))
    assert umgebung == {}


# ── Echo-Modul ──────────────────────────────────────────────────


def _pactl(geladen: bool):
    aufrufe: list[list[str]] = []
    zustand = {"geladen": geladen}

    def ausfuehren(args, **_kw):
        aufrufe.append(args)
        if args[1:3] == ["load-module", "module-echo-cancel"]:
            zustand["geladen"] = True
            return SimpleNamespace(returncode=0, stdout="1\n")
        if args[1:4] == ["list", "short", "modules"]:
            zeile = "7\tmodule-echo-cancel\tsource_name=echo-cancel-source sink_name=echo-cancel-sink\t\n"
            return SimpleNamespace(returncode=0, stdout=zeile if zustand["geladen"] else "")
        if args[1:4] == ["list", "short", "sources"]:
            return SimpleNamespace(returncode=0, stdout="4\techo-cancel-source\tPipeWire\n")
        return SimpleNamespace(returncode=1, stdout="")

    return ausfuehren, aufrufe


def test_echo_modul_wird_geladen_wenn_es_fehlt():
    ausfuehren, aufrufe = _pactl(geladen=False)
    pruefung = lade_echo_cancel(ausfuehren)
    assert pruefung.ok
    assert sum(a[1] == "load-module" for a in aufrufe) == 1


def test_echo_modul_wird_nicht_doppelt_geladen():
    ausfuehren, aufrufe = _pactl(geladen=True)
    assert lade_echo_cancel(ausfuehren).ok
    assert not any(a[1] == "load-module" for a in aufrufe)


def test_echo_modul_ohne_pactl_bleibt_fail_closed():
    def kaputt(*_a, **_k):
        raise FileNotFoundError("pactl")

    assert not lade_echo_cancel(kaputt).ok


# ── Eine Instanz ────────────────────────────────────────────────


def _schlaefer() -> subprocess.Popen:
    return subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])


def test_aeltere_instanz_wird_beendet_und_eigene_pid_eingetragen(tmp_path):
    datei = tmp_path / "jarvis.pid"
    alt = _schlaefer()
    try:
        datei.write_text(f"{alt.pid}\n", encoding="ascii")
        meldungen: list[str] = []
        uebernehme(datei, frist_s=5, melde=meldungen.append, ist_jarvis=lambda _p: True)
        assert alt.wait(5) is not None  # beendet
        assert datei.read_text().strip() == str(os.getpid())
        assert meldungen and str(alt.pid) in meldungen[0]
    finally:
        alt.kill()


def test_fremder_prozess_wird_nicht_angefasst(tmp_path):
    datei = tmp_path / "jarvis.pid"
    fremd = _schlaefer()
    try:
        datei.write_text(f"{fremd.pid}\n", encoding="ascii")
        uebernehme(datei, ist_jarvis=lambda _p: False)
        time.sleep(0.2)
        assert fremd.poll() is None  # läuft weiter
        assert datei.read_text().strip() == str(os.getpid())
    finally:
        fremd.kill()


def test_eigene_oder_tote_pid_ist_harmlos(tmp_path):
    datei = tmp_path / "jarvis.pid"
    datei.write_text(f"{os.getpid()}\n", encoding="ascii")
    uebernehme(datei, ist_jarvis=lambda _p: True)  # eigene Nummer: nicht beenden
    datei.write_text("999999\n", encoding="ascii")
    uebernehme(datei, ist_jarvis=lambda _p: True)  # kein Prozess: ignorieren
    datei.write_text("kaputt\n", encoding="ascii")
    uebernehme(datei, ist_jarvis=lambda _p: True)
    assert datei.read_text().strip() == str(os.getpid())


def test_pid_datei_liegt_im_laufzeitverzeichnis():
    assert str(pid_datei({"XDG_RUNTIME_DIR": "/run/user/1"})) == "/run/user/1/jarvis.pid"


# ── Silero-Format ab v5 (state + sr) ─────────────────────────────


def test_silero_neues_format_state_und_sr():
    import numpy as np

    from jarvis.voice.vad import SILERO_BLOCK, SileroVad

    class Sitzung:
        gesehen: dict = {}

        def get_inputs(self):
            return [SimpleNamespace(name=n) for n in ("input", "state", "sr")]

        def run(self, _aus, eingaben):
            Sitzung.gesehen = eingaben
            return [np.array([[0.9]], dtype=np.float32), eingaben["state"] + 1]

    vad = SileroVad(sitzung=Sitzung())
    assert vad(np.zeros(SILERO_BLOCK, dtype=np.float32)) > 0.5
    assert set(Sitzung.gesehen) == {"input", "state", "sr"} and int(Sitzung.gesehen["sr"]) == 16000
    vad(np.zeros(SILERO_BLOCK, dtype=np.float32))
    assert float(Sitzung.gesehen["state"].max()) == 1.0  # Zustand wird weitergereicht


# ── Logdatei ────────────────────────────────────────────────────


def test_logdatei_schreibt_zeilen_und_aufnahmen_mit_engen_rechten(tmp_path):
    import numpy as np

    from jarvis.logdatei import Logdatei

    log = Logdatei(tmp_path / "logs")
    log.schreibe("· Zustand: zuhoeren")
    wav = log.speichere_aufnahme(np.zeros(1600, dtype=np.float32))
    assert "· Zustand: zuhoeren" in log.pfad.read_text(encoding="utf-8")
    assert oct(log.pfad.stat().st_mode & 0o777) == "0o600" and oct(wav.stat().st_mode & 0o777) == "0o600"
    assert wav.suffix == ".wav" and wav.stat().st_size > 44
    neu = Logdatei(tmp_path / "logs")  # nächster Lauf: der vorige bleibt als jarvis.alt.log
    neu.schreibe("zweiter Lauf")
    assert "· Zustand: zuhoeren" in (tmp_path / "logs" / "jarvis.alt.log").read_text(encoding="utf-8")


def test_alte_aufnahmen_werden_beim_start_geloescht_und_ohne_ordner_passiert_nichts(tmp_path):
    import os

    from jarvis.logdatei import Logdatei

    (tmp_path / "audio").mkdir()
    alt, neu = tmp_path / "audio" / "alt.wav", tmp_path / "audio" / "neu.wav"
    alt.write_bytes(b"x")
    neu.write_bytes(b"x")
    os.utime(alt, (1, 1))
    Logdatei(tmp_path).schreibe("start")
    assert not alt.exists() and neu.exists()
    ohne = Logdatei(None)
    ohne.schreibe("nichts")
    assert ohne.speichere_aufnahme(__import__("numpy").zeros(10, dtype="float32")) is None


def test_protokolladapter_schreibt_anfrage_und_antwort_und_reicht_ereignisse_durch():
    from jarvis.logdatei import ProtokollAdapter
    from jarvis.model.port import Fertig, ModellAnfrage, Nachricht, Nutzung, Prompt, TextTeil

    class Innen:
        def sende(self, _anfrage, _abbruch):
            yield TextTeil("Hallo ")
            yield TextTeil("Welt")
            yield Fertig(Nutzung(3, 2), "end_turn")

    import logging

    zeilen: list[str] = []

    class Sammler(logging.Handler):
        def emit(self, record):
            zeilen.append(record.getMessage())

    sammler = Sammler()
    logging.getLogger("jarvis.protokoll").addHandler(sammler)
    logging.getLogger("jarvis.protokoll").setLevel(logging.INFO)
    anfrage = ModellAnfrage("m", 100, Prompt("SYSTEM", (Nachricht("user", "Frage?"),)))
    try:
        ereignisse = list(ProtokollAdapter(Innen()).sende(anfrage, None))
    finally:
        logging.getLogger("jarvis.protokoll").removeHandler(sammler)
    assert [type(e).__name__ for e in ereignisse] == ["TextTeil", "TextTeil", "Fertig"]
    assert "Frage?" in zeilen[0] and "SYSTEM" in zeilen[0]
    assert "'Hallo Welt'" in zeilen[1] and "end_turn" in zeilen[1]


def test_stromquelle_schreibt_den_gesamten_strom_und_reicht_bloecke_durch(tmp_path):
    import numpy as np

    from jarvis.logdatei import Logdatei, StromQuelle

    class Innen:
        geschlossen = False

        def pruefen(self):
            return "ok"

        def bloecke(self):
            yield np.full(512, 0.5, dtype=np.float32)
            yield np.zeros(512, dtype=np.float32)

        def schliessen(self):
            Innen.geschlossen = True

        def bindung_pruefen(self):
            return "gebunden"

    q = StromQuelle(Innen(), Logdatei(tmp_path))
    assert q.pruefen() == "ok" and q.bindung_pruefen() == "gebunden"
    assert len(list(q.bloecke())) == 2
    q.schliessen()
    datei = next((tmp_path / "audio").glob("strom-*.s16"))
    assert datei.stat().st_size == 2 * 512 * 2 and Innen.geschlossen


# ── Messung der Spracherkennung ─────────────────────────────────


def test_wortfehlerrate_zaehlt_ersetzung_einfuegung_loeschung_und_ignoriert_satzzeichen():
    from jarvis.messung_stt import wortfehlerrate

    assert wortfehlerrate("Wie spät ist es?", "wie spät ist es") == 0.0
    assert wortfehlerrate("a b c d", "a x c d") == 0.25          # Ersetzung
    assert wortfehlerrate("a b c d", "a b c d e") == 0.25        # Einfügung
    assert wortfehlerrate("a b c d", "a b d") == 0.25            # Löschung
    assert wortfehlerrate("a b", "") == 1.0 and wortfehlerrate("", "") == 0.0


def test_messung_hat_zehn_saetze_und_waehlt_die_rohe_quelle(monkeypatch):
    from jarvis import messung_stt

    assert len(messung_stt.SAETZE) == 10 and len(set(messung_stt.SAETZE)) == 10
    monkeypatch.setattr(messung_stt, "_pactl", lambda *_a: (
        "1\talsa_output.x.monitor\t-\t-\tIDLE\n2\techo-cancel-source\t-\t-\tIDLE\n3\talsa_input.mic\t-\t-\tIDLE\n"))
    assert messung_stt.rohe_quelle() == "alsa_input.mic"


# ── F-03 (TASK-035): Handstart beendet den laufenden Dienst nicht ─────────────────────────────────────────

def test_handstart_beendet_den_laufenden_dienst_nicht_und_meldet_es_klar(tmp_path):
    from jarvis.einzelinstanz import DienstLaeuft

    datei = tmp_path / "jarvis.pid"
    dienst = _schlaefer()
    try:
        datei.write_text(f"{dienst.pid}\ndienst\n", encoding="ascii")
        with pytest.raises(DienstLaeuft) as exc:
            uebernehme(datei, melde=lambda _t: None, ist_jarvis=lambda _p: True, umgebung={})
        assert "systemctl --user stop jarvis-kern" in str(exc.value)
        time.sleep(0.2)
        assert dienst.poll() is None  # läuft weiter
        assert datei.read_text().splitlines()[0] == str(dienst.pid)  # Sperre unverändert
    finally:
        dienst.kill()


def test_der_dienst_selbst_traegt_die_marke_ein_und_loest_eine_alte_instanz_ab(tmp_path):
    datei = tmp_path / "jarvis.pid"
    alt = _schlaefer()
    try:
        datei.write_text(f"{alt.pid}\ndienst\n", encoding="ascii")
        dienst_umgebung = {"NOTIFY_SOCKET": "/run/user/1000/systemd/notify"}
        uebernehme(datei, frist_s=5, ist_jarvis=lambda _p: True, umgebung=dienst_umgebung)
        assert alt.wait(5) is not None
        assert datei.read_text().splitlines() == [str(os.getpid()), "dienst"]
    finally:
        alt.kill()


def test_main_meldet_den_laufenden_dienst_und_endet_mit_1(monkeypatch, capsys):
    from jarvis import app
    from jarvis.einzelinstanz import DienstLaeuft

    def laeuft(*_a, **_k):
        raise DienstLaeuft("Der Dienst läuft.")

    monkeypatch.setattr(app, "uebernehme", laeuft)
    monkeypatch.setattr(app, "lese_optionen", lambda argv: SimpleNamespace())
    assert app.main([]) == 1
    assert "Der Dienst läuft." in capsys.readouterr().out
