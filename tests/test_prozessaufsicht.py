"""TASK-133: Prozessaufsicht des Gedächtnis-Arbeiters (SIC-18, ARCH-007): Unit, Betriebsart, Neustartregel, Priorität,
Dateirechte, getrennte Schlüssel, Startprüfung. Alles in tmp_path, ohne Netz, ohne Schlüssel, ohne echten Prozess.
"""

from __future__ import annotations

import configparser
import json
import os
import pwd
import shutil
import socket
import stat
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from jarvis.config.laden import KonfigFehler, lade
from jarvis.core.gk_auftrag import Auftragsordner
from jarvis.core.gk_start import ArbeiterAufsicht, starte_arbeiter
from jarvis.gk import __main__ as gk_main
from jarvis.gk.aufsicht import anthropic_namen, bereite_prozess_vor
from jarvis.gk.pruefung import FEHLT, OK, UNSICHER, pruefe
from jarvis.gk.sperre import Instanzsperre
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START

WURZEL = Path(__file__).resolve().parents[1]
UNIT = WURZEL / "systemd" / "jarvis-gedaechtnis.service"


# ── Unit-Datei ──────────────────────────────────────────────────────────────────────────────────────────────


def _unit() -> configparser.ConfigParser:
    p = configparser.ConfigParser(strict=False, interpolation=None)
    p.optionxform = str  # type: ignore[assignment,method-assign]
    p.read(UNIT, encoding="utf-8")
    return p


def test_unit_hat_alle_pflichtschluessel_mit_den_geforderten_werten():
    s = _unit()["Service"]
    assert s["ExecStart"].endswith(".venv/bin/python -m jarvis.gk")
    assert s["Restart"] == "on-failure" and int(s["RestartSec"]) > 0
    assert s["Nice"] == "19" and s["CPUSchedulingPolicy"] == "idle" and s["IOSchedulingClass"] == "idle"
    assert s["UMask"] == "0077" and s["NoNewPrivileges"] == "yes" and s["PrivateTmp"] == "yes"
    assert s["ProtectSystem"] == "strict" and s["ReadWritePaths"] == "%h/.jarvis"


def test_unit_gibt_nur_jarvis_home_weiter_und_kennt_keine_schluessel():
    text = UNIT.read_text(encoding="utf-8")
    envs = [z.split("=", 1)[1] for z in text.splitlines() if z.startswith("Environment")]
    assert envs == ["JARVIS_HOME=%h/.jarvis"]
    klein = text.lower()
    for verboten in ("environmentfile", "anthropic", "api_key", "token", "secret", "passwort", "openrouter"):
        assert verboten not in klein, verboten
    assert "NoNewPrivileges" in text and "[Install]" in text


@pytest.mark.skipif(shutil.which("systemd-analyze") is None, reason="systemd-analyze nicht vorhanden")
def test_unit_besteht_systemd_analyze_verify(tmp_path):
    kopie = tmp_path / UNIT.name
    shutil.copy(UNIT, kopie)
    kopie.chmod(0o644)  # das Netzlaufwerk meldet sonst nur Rechtehinweise
    # echtes HOME (die Testumgebung biegt es um), sonst fehlt .venv/bin/python für %h
    echt = pwd.getpwuid(os.getuid()).pw_dir
    umgebung = {k: v for k, v in os.environ.items() if not k.startswith("XDG_")}
    umgebung.update(HOME=echt, XDG_RUNTIME_DIR=f"/run/user/{os.getuid()}")
    erg = subprocess.run(["systemd-analyze", "--user", "verify", str(kopie)], capture_output=True, text=True,
                         timeout=60, check=False, env=umgebung)
    assert erg.returncode == 0, erg.stderr


def test_anleitung_und_arch007_nennen_die_zweite_unit():
    anleitung = (WURZEL / "docs" / "gedaechtnis-dienst.md").read_text(encoding="utf-8")
    assert "systemctl --user" in anleitung and "start: extern" in anleitung and "--pruefe" in anleitung
    assert not (WURZEL / "systemd" / "install.sh").exists()
    arch = (WURZEL / "docs" / "adr" / "ARCH-007-prozessaufsicht.md").read_text(encoding="utf-8")
    assert "jarvis-gedaechtnis" in arch and "kern" in arch and "extern" in arch and "Nice=19" in arch
    req = (WURZEL / "docs" / "requirements.md").read_text(encoding="utf-8")
    zeile = next(z for z in req.splitlines() if z.startswith("| SIC-18 "))
    assert "TASK-133" in zeile and "tests/test_prozessaufsicht.py" in zeile


# ── Betriebsart start: kern | extern ───────────────────────────────────────────────────────────────────────


class FakePopen:
    aufrufe: list = []

    def __init__(self, args, **kw):
        FakePopen.aufrufe.append((args, kw))
        self.args = args


def _konf(tmp_path, text: str):
    ordner = tmp_path / "konf"
    ordner.mkdir(exist_ok=True)
    (ordner / "gedaechtnis_ki.yaml").write_text(text, encoding="utf-8")
    return lade(ordner).gedaechtnis_ki


def test_start_vorgabe_ist_kern_und_ungueltige_werte_ergeben_warnung_und_standard(tmp_path):
    assert lade(None).gedaechtnis_ki.start == "kern"
    assert _konf(tmp_path, "start: extern\n").start == "extern"
    for schlecht in ("start: irgendwo\n", "start: ''\n", "start: 3\n"):
        ordner = tmp_path / "konf"
        ordner.mkdir(exist_ok=True)
        (ordner / "gedaechtnis_ki.yaml").write_text(schlecht, encoding="utf-8")
        konf = lade(ordner)
        assert konf.gedaechtnis_ki.start == "kern"
        assert konf.warnungen


@pytest.mark.parametrize(("start", "aktiv", "erwartet"), [("kern", True, 1), ("extern", True, 0),
                                                           ("kern", False, 0), ("extern", False, 0)])
def test_kern_startet_den_arbeiter_je_betriebsart(tmp_path, start, aktiv, erwartet):
    FakePopen.aufrufe = []
    ki = replace(lade(None).gedaechtnis_ki, aktiv=aktiv, start=start)
    prozess = starte_arbeiter(ki, tmp_path, popen=FakePopen)
    assert len(FakePopen.aufrufe) == erwartet and (prozess is not None) == bool(erwartet)


# ── Aufsicht über den Kindprozess (Betrieb kern) ───────────────────────────────────────────────────────────


class FakeProzess:
    def __init__(self, args=None, **kw):
        self.args, self.kw = args, kw
        self.code: int | None = None
        self.haengt = False
        self.signale: list[str] = []

    def poll(self):
        return self.code

    def terminate(self):
        self.signale.append("TERM")
        if not self.haengt:
            self.code = -15

    def kill(self):
        self.signale.append("KILL")
        self.code = -9

    def wait(self, timeout=None):
        if self.code is None:
            raise subprocess.TimeoutExpired("arbeiter", timeout)
        return self.code


class Baukasten:
    def __init__(self, tmp_path, *, aktiv=True, start="kern"):
        self.prozesse: list[FakeProzess] = []
        self.meldungen: list[str] = []
        self.jetzt = [1000.0]
        self.ki = replace(lade(None).gedaechtnis_ki, aktiv=aktiv, start=start)

        def popen(args, **kw):
            self.prozesse.append(FakeProzess(args, **kw))
            return self.prozesse[-1]

        self.aufsicht = ArbeiterAufsicht(self.ki, tmp_path, popen=popen, zeit=lambda: self.jetzt[0],
                                         melde=self.meldungen.append)

    def absturz(self, nr=-1, code=1):
        self.prozesse[nr].code = code

    def weiter(self, sekunden):
        self.jetzt[0] += sekunden


def test_aufsicht_startet_einmal_und_beendet_mit_sigterm(tmp_path):
    k = Baukasten(tmp_path)
    k.aufsicht.starte()
    assert len(k.prozesse) == 1 and k.aufsicht.prozess is k.prozesse[0]
    k.aufsicht.beende(frist_s=2)
    assert k.prozesse[0].signale == ["TERM"]


def test_aufsicht_beendet_mit_sigkill_wenn_die_frist_ablaeuft(tmp_path):
    k = Baukasten(tmp_path)
    k.aufsicht.starte()
    k.prozesse[0].haengt = True
    k.aufsicht.beende(frist_s=0.1)
    assert k.prozesse[0].signale == ["TERM", "KILL"]


def test_aufsicht_startet_den_arbeiter_nach_absturz_mit_wachsender_pause_neu(tmp_path):
    k = Baukasten(tmp_path)
    k.aufsicht.starte()
    k.aufsicht.pruefe()
    assert len(k.prozesse) == 1  # läuft noch, nichts zu tun
    pausen = []
    for erwartete_pause in (5, 30, 120):
        k.absturz()
        k.aufsicht.pruefe()  # erkennt den Absturz, startet aber noch nicht
        zahl = len(k.prozesse)
        k.weiter(erwartete_pause - 1)
        k.aufsicht.pruefe()
        assert len(k.prozesse) == zahl, f"nach {erwartete_pause - 1} s noch kein Neustart"
        k.weiter(1)
        k.aufsicht.pruefe()
        assert len(k.prozesse) == zahl + 1
        pausen.append(erwartete_pause)
    assert pausen == [5, 30, 120] and k.meldungen == []


def test_aufsicht_gibt_nach_drei_neustarts_je_stunde_auf_und_meldet_einmal(tmp_path):
    k = Baukasten(tmp_path)
    k.aufsicht.starte()
    for pause in (5, 30, 120):
        k.absturz()
        k.aufsicht.pruefe()
        k.weiter(pause)
        k.aufsicht.pruefe()
    assert len(k.prozesse) == 4
    k.absturz()
    k.aufsicht.pruefe()
    k.weiter(10_000)
    k.aufsicht.pruefe()
    k.aufsicht.pruefe()
    assert len(k.prozesse) == 4, "kein vierter Neustart"
    assert len(k.meldungen) == 1 and "bisherigen Verfahren" in k.meldungen[0]
    assert "token" not in k.meldungen[0].lower()


def test_aufsicht_zaehlt_neustarts_nur_innerhalb_einer_stunde(tmp_path):
    k = Baukasten(tmp_path)
    k.aufsicht.starte()
    for _ in range(6):  # je Absturz mehr als eine Stunde Abstand: nie mehr als ein Neustart in der Stunde
        k.absturz()
        k.aufsicht.pruefe()
        k.weiter(3700)
        k.aufsicht.pruefe()
    assert len(k.prozesse) == 7 and k.meldungen == []


@pytest.mark.parametrize(("aktiv", "start"), [(False, "kern"), (True, "extern"), (False, "extern")])
def test_aufsicht_ist_ohne_kindprozess_wirkungslos(tmp_path, aktiv, start):
    k = Baukasten(tmp_path, aktiv=aktiv, start=start)
    k.aufsicht.starte()
    k.aufsicht.pruefe()
    k.aufsicht.beende()
    assert k.prozesse == [] and k.meldungen == [] and k.aufsicht.prozess is None


def test_app_beendet_den_arbeiter_am_ende_mit_term_und_frist(tmp_path):
    from tests.test_freier_zugang import _app_lauf

    prozesse = _app_lauf(tmp_path, True)
    assert len(prozesse) == 1 and prozesse[0].beendet and prozesse[0].gewartet


# ── Priorität und umask im Arbeiter ────────────────────────────────────────────────────────────────────────


def _os_attrappe(**fehler):
    protokoll: list = []

    def tue(name):
        def f(*a):
            protokoll.append((name, a))
            if name in fehler:
                raise fehler[name]
            return 0o022 if name == "umask" else None
        return f

    ns = SimpleNamespace(nice=tue("nice"), sched_setscheduler=tue("sched"), SCHED_IDLE=5,
                         sched_param=lambda p: ("param", p), umask=tue("umask"))
    return ns, protokoll


def test_arbeiter_setzt_nice_19_sched_idle_und_umask_077():
    ns, prot = _os_attrappe()
    meldungen: list[str] = []
    bereite_prozess_vor(ns, melde=meldungen.append)
    assert ("nice", (19,)) in prot and ("umask", (0o077,)) in prot
    assert ("sched", (0, 5, ("param", 0))) in prot and meldungen == []


def test_fehler_bei_der_prioritaet_sind_nicht_fatal_und_werden_einmal_gemeldet():
    ns, _ = _os_attrappe(nice=PermissionError("nein"), sched=OSError("nein"))
    meldungen: list[str] = []
    bereite_prozess_vor(ns, melde=meldungen.append)  # wirft nicht
    assert len(meldungen) == 1 and "Priorität" in meldungen[0]


def test_fehlt_sched_idle_auf_dem_system_ist_das_kein_fehler():
    ns, _ = _os_attrappe()
    del ns.SCHED_IDLE
    meldungen: list[str] = []
    bereite_prozess_vor(ns, melde=meldungen.append)
    assert meldungen == []


# ── Dateirechte in gk/ ─────────────────────────────────────────────────────────────────────────────────────


@pytest.fixture
def umask_022():
    alt = os.umask(0o022)
    yield
    os.umask(alt)


def _modi(wurzel: Path):
    ordner = {stat.S_IMODE(p.stat().st_mode) for p in [wurzel, *wurzel.rglob("*")] if p.is_dir()}
    dateien = {stat.S_IMODE(p.stat().st_mode) for p in wurzel.rglob("*") if p.is_file()}
    return ordner, dateien


def test_kern_legt_gk_mit_0700_und_dateien_mit_0600_an_auch_bei_umask_022(tmp_path, umask_022):
    ordner = Auftragsordner(tmp_path / "gk", SimulierteUhr(START))
    ordner.lege_ab({"id": "2026-12-19-01", "art": "abschnitt", "zusammenfassung": "x", "merken": []})
    ordner.hinweis_schreiben("Hinweis")
    modi_o, modi_d = _modi(tmp_path / "gk")
    assert modi_o == {0o700} and modi_d == {0o600}


def test_vorhandener_gk_ordner_mit_offenen_rechten_wird_auf_0700_gesetzt(tmp_path, umask_022):
    (tmp_path / "gk").mkdir()
    (tmp_path / "gk").chmod(0o755)
    Auftragsordner(tmp_path / "gk", SimulierteUhr(START)).herzschlag_schreiben()
    assert stat.S_IMODE((tmp_path / "gk").stat().st_mode) == 0o700


def test_arbeiter_legt_unter_gk_nur_0700_und_0600_an_auch_bei_umask_022(tmp_path, umask_022):
    wurzel = tmp_path / "w"
    wurzel.mkdir()
    ns, _ = _os_attrappe()
    ns.umask = os.umask  # die echte umask, damit die Wirkung auf die Dateirechte sichtbar wird
    assert gk_main.main(["--einmal", "--wurzel", str(wurzel)], vorbereiten=lambda: bereite_prozess_vor(ns)) == 0
    modi_o, modi_d = _modi(wurzel / "gk")
    assert modi_o == {0o700} and modi_d <= {0o600} and modi_d


# ── Getrennte Schlüssel ────────────────────────────────────────────────────────────────────────────────────


def test_anthropic_namen_findet_nur_den_praefix_ohne_werte():
    env = {"PATH": "/usr/bin", "ANTHROPIC_API_KEY": "geheim", "ANTHROPIC_AUTH_TOKEN": "x", "MEIN_ANTHROPIC": "y"}
    assert anthropic_namen(env) == ["ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"]


def test_arbeiter_bricht_mit_anthropic_variable_ab_und_nennt_keinen_wert(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "wert-darf-nie-erscheinen")
    code = gk_main.main(["--einmal", "--wurzel", str(tmp_path / "w")], vorbereiten=lambda: None)
    out = capsys.readouterr()
    assert code != 0
    assert "ANTHROPIC_API_KEY" in out.err and "wert-darf-nie-erscheinen" not in out.err + out.out
    assert not (tmp_path / "w").exists(), "vor dem Abbruch wird nichts angelegt"


def test_kern_gibt_dem_arbeiter_keinen_schluessel_siehe_test_freier_zugang():
    # Regression (a): die Umgebung des Kindprozesses und „Kern liest die OpenRouter-Datei nie“ sind belegt in
    # tests/test_freier_zugang.py; dieser Test sichert, dass sie weiter existieren.
    quelle = (WURZEL / "tests" / "test_freier_zugang.py").read_text(encoding="utf-8")
    assert "def test_kern_startet_den_arbeiter_mit_minimaler_umgebung_ohne_irgendeinen_schluessel" in quelle
    assert "def test_kern_liest_die_openrouter_schluesseldatei_nie" in quelle


# ── Startprüfung ───────────────────────────────────────────────────────────────────────────────────────────


@pytest.fixture
def aufbau(tmp_path):
    """Gültiger Zustand: Datenwurzel 0700, Schlüsseldatei-Attrappe 0600, aktiv: true."""
    wurzel = tmp_path / "w"
    wurzel.mkdir(mode=0o700)
    wurzel.chmod(0o700)
    key = tmp_path / "attrappe.schluessel"
    key.write_text("OPENROUTER_API_KEY=attrappe\n", encoding="utf-8")
    key.chmod(0o600)
    ki = replace(lade(None).gedaechtnis_ki, aktiv=True)
    ki = replace(ki, zugang=replace(ki.zugang, schluessel_datei=str(key)))
    return SimpleNamespace(wurzel=wurzel, key=key, ki=ki, tmp=tmp_path)


def _status(punkte):
    return {p.name: p.status for p in punkte}


def test_pruefung_alles_in_ordnung(aufbau):
    punkte = pruefe(aufbau.ki, aufbau.wurzel)
    assert {p.status for p in punkte} == {OK}
    assert set(_status(punkte)) == {"Konfiguration", "Datenwurzel", "Schlüsseldatei", "Zugangsordner", "Plattenplatz"}


def test_pruefung_datenwurzel_fehlt_und_unsicher(aufbau):
    shutil.rmtree(aufbau.wurzel)
    assert _status(pruefe(aufbau.ki, aufbau.wurzel))["Datenwurzel"] == FEHLT
    aufbau.wurzel.mkdir()
    aufbau.wurzel.chmod(0o755)
    assert _status(pruefe(aufbau.ki, aufbau.wurzel))["Datenwurzel"] == UNSICHER


def test_pruefung_schluesseldatei_fehlt_rechte_symlink_und_eigentuemer(aufbau):
    aufbau.key.chmod(0o644)
    assert _status(pruefe(aufbau.ki, aufbau.wurzel))["Schlüsseldatei"] == UNSICHER
    aufbau.key.chmod(0o600)
    assert _status(pruefe(aufbau.ki, aufbau.wurzel, uid=os.getuid() + 1))["Schlüsseldatei"] == UNSICHER
    ziel = aufbau.tmp / "ziel.schluessel"
    aufbau.key.rename(ziel)
    aufbau.key.symlink_to(ziel)
    assert _status(pruefe(aufbau.ki, aufbau.wurzel))["Schlüsseldatei"] == UNSICHER
    aufbau.key.unlink()
    ziel.unlink()
    assert _status(pruefe(aufbau.ki, aufbau.wurzel))["Schlüsseldatei"] == FEHLT


def test_pruefung_liest_keinen_schluesselwert(aufbau, monkeypatch):
    offen: list = []
    echtes_open = Path.read_text
    monkeypatch.setattr(Path, "read_text", lambda self, *a, **k: (offen.append(self), echtes_open(self, *a, **k))[1])
    monkeypatch.setattr("builtins.open", lambda *a, **k: pytest.fail("keine Datei öffnen"))
    pruefe(aufbau.ki, aufbau.wurzel)
    assert aufbau.key not in offen


def test_pruefung_zugangsordner_nicht_schreibbar_und_platz(aufbau):
    (aufbau.wurzel / "gk").mkdir(mode=0o700)
    (aufbau.wurzel / "gk").chmod(0o500)
    try:
        if os.access(aufbau.wurzel / "gk", os.W_OK):
            pytest.skip("als Superuser ist jeder Ordner schreibbar")
        assert _status(pruefe(aufbau.ki, aufbau.wurzel))["Zugangsordner"] == UNSICHER
    finally:
        (aufbau.wurzel / "gk").chmod(0o700)
    knapp = lambda _p: SimpleNamespace(free=1024)  # noqa: E731
    assert _status(pruefe(aufbau.ki, aufbau.wurzel, disk_usage=knapp))["Plattenplatz"] == UNSICHER


def test_pruefung_ohne_aktiv_braucht_keine_schluesseldatei(aufbau):
    aufbau.key.unlink()
    ki = replace(aufbau.ki, aktiv=False)
    assert {p.status for p in pruefe(ki, aufbau.wurzel)} == {OK}


def test_pruefe_aufruf_gibt_exitcode_und_bericht_ohne_netz(aufbau, monkeypatch, capsys):
    def kein_netz(*a, **k):
        raise AssertionError("Netzaufruf in der Startprüfung")

    monkeypatch.setattr(socket.socket, "connect", kein_netz)
    monkeypatch.setattr(gk_main, "lade", lambda: SimpleNamespace(gedaechtnis_ki=aufbau.ki))
    assert gk_main.main(["--pruefe", "--wurzel", str(aufbau.wurzel)], vorbereiten=lambda: None) == 0
    out = capsys.readouterr().out
    assert "Datenwurzel: ok" in out and "attrappe" not in out
    aufbau.key.chmod(0o644)
    assert gk_main.main(["--pruefe", "--wurzel", str(aufbau.wurzel)], vorbereiten=lambda: None) == 1
    assert "Schlüsseldatei: unsicher" in capsys.readouterr().out


def test_pruefung_ungueltige_nutzerdatei_ist_nicht_ok_und_nennt_keinen_wert(aufbau, tmp_path):
    ordner = tmp_path / "konf"
    ordner.mkdir()
    (ordner / "gedaechtnis_ki.yaml").write_text("start: geheimwert123\n", encoding="utf-8")
    konf = lade(ordner)
    assert konf.warnungen, "lade() verwirft die Datei still und meldet nur eine Warnung"
    punkte = pruefe(konf.gedaechtnis_ki, aufbau.wurzel, warnungen=konf.warnungen)
    status = _status(punkte)
    assert status["Konfiguration"] == UNSICHER
    text = " ".join(p.zeile() for p in punkte)
    assert "gedaechtnis_ki.yaml" in text and "start" in text
    assert "geheimwert123" not in text and str(ordner) not in text


def test_pruefe_aufruf_mit_ungueltiger_nutzerdatei_gibt_exit_1(aufbau, monkeypatch, capsys):
    warnung = ("gedaechtnis_ki.yaml: start: Wert geheimwert123 ungültig – Datei ignoriert, Standardwerte gelten",)
    monkeypatch.setattr(gk_main, "lade", lambda: SimpleNamespace(gedaechtnis_ki=aufbau.ki, warnungen=warnung))
    assert gk_main.main(["--pruefe", "--wurzel", str(aufbau.wurzel)], vorbereiten=lambda: None) == 1
    out = capsys.readouterr().out
    assert "Konfiguration: unsicher" in out and "geheimwert123" not in out


def test_pruefe_aufruf_mit_kaputtem_standard_meldet_fehlt_und_exit_1_ohne_traceback(aufbau, monkeypatch, capsys):
    def kaputt():
        raise KonfigFehler("gedaechtnis_ki.yaml", "start", "Standardwert ungültig: geheimwert123")

    monkeypatch.setattr(gk_main, "lade", kaputt)
    assert gk_main.main(["--pruefe", "--wurzel", str(aufbau.wurzel)], vorbereiten=lambda: None) == 1
    out = capsys.readouterr()
    assert "Konfiguration: fehlt" in out.out
    assert "Traceback" not in out.out + out.err and "geheimwert123" not in out.out + out.err


def test_normaler_start_mit_unsicherer_pruefung_startet_den_freien_zugang_nicht(aufbau, monkeypatch):
    aufbau.key.chmod(0o644)
    monkeypatch.setattr(gk_main, "lade", lambda: SimpleNamespace(gedaechtnis_ki=aufbau.ki))
    aufgerufen: list = []
    monkeypatch.setattr(gk_main, "planer_aus_konfiguration", lambda *a, **k: aufgerufen.append(1))
    uhr = SimulierteUhr(START)
    ordner = Auftragsordner(aufbau.wurzel / "gk", uhr)
    ordner.lege_ab({"id": "2026-12-19-01", "art": "abschnitt", "zusammenfassung": "Es ging um etwas.", "merken": []})
    assert gk_main.main(["--einmal", "--wurzel", str(aufbau.wurzel)], vorbereiten=lambda: None) == 0
    assert aufgerufen == [], "der freie Zugang wurde gar nicht erst gebaut"
    hinweise = Auftragsordner(aufbau.wurzel / "gk", uhr).hinweise_abholen()
    assert len(hinweise) == 1 and "Schlüsseldatei" in hinweise[0] and "attrappe" not in hinweise[0]
    assert not list((aufbau.wurzel / "brain").rglob("*.md")), "ohne Modell wird nichts geschrieben"


def test_normaler_start_ohne_befund_baut_den_freien_zugang(aufbau, monkeypatch):
    monkeypatch.setattr(gk_main, "lade", lambda: SimpleNamespace(gedaechtnis_ki=aufbau.ki))
    gebaut: list = []
    monkeypatch.setattr(gk_main, "planer_aus_konfiguration", lambda *a, **k: gebaut.append(1) or (lambda a: None))
    assert gk_main.main(["--einmal", "--wurzel", str(aufbau.wurzel)], vorbereiten=lambda: None) == 0
    assert gebaut == [1]
    assert Auftragsordner(aufbau.wurzel / "gk", SimulierteUhr(START)).hinweise_abholen() == []


def test_json_bericht_nennt_nie_pfade_zu_schluesseln_im_klartext_wert(aufbau):
    text = json.dumps([p.text for p in pruefe(aufbau.ki, aufbau.wurzel)])
    assert "attrappe\\n" not in text and "OPENROUTER_API_KEY=" not in text


def test_python_m_jarvis_gk_pruefe_laeuft_als_programm(aufbau):
    env = {"PATH": os.environ["PATH"], "JARVIS_HOME": str(aufbau.wurzel), "PYTHONPATH": str(WURZEL / "src"),
           "XDG_CONFIG_HOME": str(aufbau.tmp / "leer")}
    erg = subprocess.run([sys.executable, "-m", "jarvis.gk", "--pruefe"], capture_output=True, text=True, env=env,
                         timeout=60, check=False)
    assert erg.returncode == 0, erg.stdout + erg.stderr
    assert "Konfiguration: ok" in erg.stdout


# ── Zwei Instanzen: Kindprozess des Kerns und Unit teilen sich die Sperre (SEC-F-19, TASK-146) ───────────────


@pytest.mark.parametrize("zweiter_weg", [["--einmal"], []], ids=["einzellauf", "dauerbetrieb"])
def test_zweite_instanz_bricht_sauber_ab_egal_ob_kern_oder_unit_zuerst_lief(aufbau, monkeypatch, capsys, zweiter_weg):
    """Beide Startwege rufen ``python -m jarvis.gk``: Hält eine Instanz die Sperre, endet die andere sofort."""
    monkeypatch.setattr(gk_main, "lade", lambda: SimpleNamespace(gedaechtnis_ki=replace(aufbau.ki, aktiv=False)))
    erste = Instanzsperre(aufbau.wurzel / "gk")  # läuft schon (Kindprozess des Kerns bzw. Unit)
    assert erste.halte()
    try:
        # ohne --einmal liefe die Schleife endlos, wenn die Sperre nicht griffe: Rückkehr belegt den Abbruch
        code = gk_main.main([*zweiter_weg, "--wurzel", str(aufbau.wurzel)], vorbereiten=lambda: None)
    finally:
        erste.gib_frei()
    assert code in (0, 3)
    if zweiter_weg:
        assert code == 3 and "läuft bereits" in capsys.readouterr().err
    # nach Freigabe kann eine neue Instanz die Sperre wieder halten
    nachher = Instanzsperre(aufbau.wurzel / "gk")
    assert nachher.halte()
    nachher.gib_frei()
