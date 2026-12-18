"""Test-Leitplanken (TASK-015, Auflage A-1; gehärtet in TASK-036): keine echten Daten, kein Schlüssel, kein Netz.

- Wächter: Zugriffe auf das echte Datenverzeichnis (~/.local/share/jarvis) oder die echte Konfiguration
  (~/.config/jarvis) sowie auf jede Schlüsseldatei (``.env``, ``*.env``, ``.env.*`` außer ``.env.example``,
  ohne Unterscheidung der Groß- und Kleinschreibung) werfen ``EchteDatenFehler`` – vor jedem Zugriff auf das
  Dateisystem. Zwei Schichten: ``open``/``io.open``/``os.open`` werden je Test ersetzt; dazu ein Audit-Hook
  (``sys.addaudithook``) für ``open``, ``sqlite3.connect``, ``os.remove``, ``os.rename``, ``os.mkdir``,
  ``os.listdir``, ``os.scandir``, ``os.rmdir`` und ``shutil.rmtree``; seit TASK-052 auch ``os.truncate``,
  ``os.chmod``, ``os.chown``, ``os.utime``, ``os.symlink`` und ``os.link``; SQLite-URIs werden prozentdekodiert.
  Der Hook wird in ``pytest_configure`` eingesetzt (Schutz schon beim Einsammeln) und ist nur scharf, solange
  der Testlauf läuft. Grenzen: kein Audit-Ereignis für ``os.stat`` (Metadaten lesen); der Hook wirkt nur im
  Testprozess, nicht in Unterprozessen und nicht in C-Erweiterungen (z. B. SQLite ``ATTACH DATABASE``);
  ``realpath`` kostet Laufzeit; ein offener Verzeichnis-Deskriptor plus relativer Name (``dir_fd``) wird nur
  über den Namen geprüft; ``os.mkfifo``/``os.mknod`` lösen kein Audit-Ereignis aus, ``os.setxattr``/
  ``os.removexattr`` werden nicht ausgewertet; ``_socket.*``, früh gebundene Importe (``from socket import
  getaddrinfo``) und Unterprozesse umgehen die Netzsperre.
- Pfade werden roh und aufgelöst (Symlinks) verglichen; die echten Pfade werden beim Import festgehalten.
- Netzsperre: Verbindungen über AF_INET/AF_INET6 werfen ``NetzGesperrtFehler``; AF_UNIX bleibt erlaubt.
  Seit TASK-037 auch DNS (``getaddrinfo``, ``gethostbyname``, ``gethostbyname_ex`` für andere Namen als
  localhost und IP-Adressen) und ``sendto``/``sendmsg`` über AF_INET/AF_INET6 (UDP ohne ``connect``).
  Seit TASK-052 auch die Rückauflösung (``gethostbyaddr``, ``getnameinfo``; nur Loopback/localhost erlaubt)
  und Schlüsselwortaufrufe (``getaddrinfo(host=...)``).
  Grenzen: Die Sperre wirkt nur im Testprozess. Unterprozesse (``subprocess``, ``os.system``) und
  C-Erweiterungen mit eigenem Netzcode erreicht sie nicht; dafür gilt, dass Tests keine netzfähigen
  Programme starten (Fake-Modell, aufgezeichnete Dateien).
Aktiviert wird alles in ``tests/conftest.py``.
"""

from __future__ import annotations

import builtins
import io
import ipaddress
import os
import socket
import sys
import threading
from collections.abc import Iterable
from pathlib import Path
from urllib.parse import unquote, urlsplit

ENV_NAME = "." + "env"
_ENV_ERLAUBT = ENV_NAME + ".example"


class EchteDatenFehler(RuntimeError):
    """Ein Test wollte echte Jarvis-Daten oder eine Schlüsseldatei öffnen."""


class NetzGesperrtFehler(RuntimeError):
    """Ein Test wollte eine Netzverbindung öffnen."""


def pfade_festhalten(verzeichnisse: Iterable[os.PathLike | str]) -> tuple[Path, ...]:
    """Liefert jedes Verzeichnis roh (absolut) und aufgelöst (Symlinks), ohne Doppelte."""
    pfade: list[Path] = []
    for verzeichnis in verzeichnisse:
        for pfad in (Path(os.path.abspath(verzeichnis)), Path(os.path.realpath(verzeichnis))):
            if pfad not in pfade:
                pfade.append(pfad)
    return tuple(pfade)


_HEIM = Path.home()  # beim Import, vor jeder Umlenkung von HOME
_ECHT_DATA = _HEIM / ".jarvis"
_ALT_DATA = _HEIM / ".local" / "share" / "jarvis"  # früherer Ort, bleibt geschützt
_ECHT_CONFIG = _HEIM / ".config" / "jarvis"
ECHTE_PFADE: tuple[Path, ...] = pfade_festhalten([_ECHT_DATA, _ALT_DATA, _ECHT_CONFIG])


def echte_verzeichnisse() -> tuple[Path, Path]:
    return Path(os.path.realpath(_ECHT_DATA)), Path(os.path.realpath(_ECHT_CONFIG))


def _ist_schluesseldatei(name: str) -> bool:
    klein = name.lower()
    if klein == _ENV_ERLAUBT:
        return False
    return klein == ENV_NAME or klein.endswith(ENV_NAME) or klein.startswith(ENV_NAME + ".")


def pruefe_pfad(datei: object, *, nur_name: bool = False, eltern: bool = False) -> None:
    """Wirft EchteDatenFehler, wenn ``datei`` ein verbotener Pfad ist. Dateideskriptoren (int) bleiben erlaubt.

    ``nur_name``: Pfad ist relativ zu einem Verzeichnis-Deskriptor; dann wird nur der Dateiname geprüft.
    """
    if datei is None or isinstance(datei, int):
        return
    try:
        roh = os.fsdecode(os.fspath(datei))
    except TypeError:
        return
    roh_pfad = Path(os.path.abspath(roh))
    pfade = (roh_pfad,) if nur_name else (roh_pfad, Path(os.path.realpath(roh)))
    for pfad in pfade:
        if _ist_schluesseldatei(pfad.name):
            raise EchteDatenFehler(
                f"Test-Leitplanke: Schlüsseldatei '{pfad.name}' darf in Tests nicht geöffnet werden ({roh_pfad}).")
    if nur_name:
        return
    for pfad in pfade:
        for echt in ECHTE_PFADE:
            if pfad == echt or pfad.is_relative_to(echt) or (eltern and echt.is_relative_to(pfad)):
                raise EchteDatenFehler(
                    f"Test-Leitplanke: Zugriff auf echte Jarvis-Daten unter {echt} ist in Tests verboten "
                    f"({roh_pfad}). Tests nutzen die temporären XDG-Verzeichnisse.")


def waechter_aktivieren(monkeypatch) -> None:
    orig_open, orig_os_open = builtins.open, os.open

    def open_(datei, *args, **kwargs):
        pruefe_pfad(datei)
        return orig_open(datei, *args, **kwargs)

    def os_open(pfad, *args, **kwargs):
        pruefe_pfad(pfad)
        return orig_os_open(pfad, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", open_)
    monkeypatch.setattr(io, "open", open_)
    monkeypatch.setattr(os, "open", os_open)


# --- Audit-Hook (TASK-036) -------------------------------------------------------------

_hook_eingesetzt = False
_hook_aktiv = False
_im_hook = threading.local()


def _sqlite_pfad(datenbank: object) -> object:
    if isinstance(datenbank, bytes):
        datenbank = os.fsdecode(datenbank)
    if not isinstance(datenbank, str):
        return datenbank
    if datenbank in ("", ":memory:"):
        return None
    if datenbank.startswith("file:"):
        pfad = unquote(urlsplit(datenbank).path)
        return pfad if pfad and pfad != ":memory:" else None
    return datenbank


def _pruefe_mit_fd(pfad: object, dir_fd: object, *, eltern: bool = False) -> None:
    """Pfad relativ zu einem Verzeichnis-Deskriptor: nur den Namen prüfen (Verzeichnis prüft das Aufruf-Ereignis).

    ``eltern``: auch sperren, wenn der Pfad ein Elternverzeichnis der echten Daten ist (Löschen im Ganzen).
    Als Deskriptor gilt nur ``dir_fd >= 0``; ohne ``dir_fd`` meldet Python ``-1`` und der Pfad wird voll geprüft.
    """
    relativ = (isinstance(dir_fd, int) and dir_fd >= 0 and isinstance(pfad, (str, bytes))
               and not os.path.isabs(os.fsdecode(pfad)))
    pruefe_pfad(pfad, nur_name=relativ, eltern=eltern and not relativ)


def _audit(ereignis: str, args: tuple) -> None:
    if not _hook_aktiv or getattr(_im_hook, "an", False):
        return
    _im_hook.an = True
    try:
        if ereignis == "open":
            pruefe_pfad(args[0])
        elif ereignis == "sqlite3.connect":
            pruefe_pfad(_sqlite_pfad(args[0]))
        elif ereignis == "os.rename":  # (src, dst, src_dir_fd, dst_dir_fd); auch os.replace
            _pruefe_mit_fd(args[0], args[2])
            _pruefe_mit_fd(args[1], args[3])
        elif ereignis in ("os.remove", "os.rmdir", "shutil.rmtree"):  # (path, dir_fd)
            _pruefe_mit_fd(args[0], args[1], eltern=True)
        elif ereignis == "os.mkdir":  # (path, mode, dir_fd)
            _pruefe_mit_fd(args[0], args[2])
        elif ereignis in ("os.listdir", "os.scandir", "os.truncate"):  # (path,) bzw. (path_oder_fd, length)
            pruefe_pfad(args[0])
        elif ereignis in ("os.chmod", "os.chown", "os.utime"):  # (path, ..., dir_fd) – dir_fd ist das letzte Element
            _pruefe_mit_fd(args[0], args[-1])
        elif ereignis == "os.symlink":  # (src, dst, dir_fd); nur der neue Verweis (dst): ein Verweis auf echte
            _pruefe_mit_fd(args[1], args[2])  # Daten ist harmlos, der Zugriff darüber wird per realpath gesperrt
        elif ereignis == "os.link":  # (src, dst, src_dir_fd, dst_dir_fd)
            _pruefe_mit_fd(args[0], args[2])
            _pruefe_mit_fd(args[1], args[3])
    finally:
        _im_hook.an = False


def audit_hook_einsetzen() -> None:
    """Setzt den Audit-Hook einmal je Prozess ein und schaltet ihn scharf (``pytest_configure``)."""
    global _hook_eingesetzt, _hook_aktiv
    if not _hook_eingesetzt:
        sys.addaudithook(_audit)
        _hook_eingesetzt = True
    _hook_aktiv = True


def audit_hook_abschalten() -> None:
    """Ein Audit-Hook lässt sich nicht entfernen; nach dem Testlauf (``pytest_unconfigure``) wird er stumm."""
    global _hook_aktiv
    _hook_aktiv = False


_INET = (socket.AF_INET, socket.AF_INET6)


def netzsperre_aktivieren(monkeypatch) -> None:
    orig_connect, orig_connect_ex = socket.socket.connect, socket.socket.connect_ex

    def gesperrt(ziel) -> NetzGesperrtFehler:
        return NetzGesperrtFehler(f"Test-Leitplanke: Netzverbindung zu {ziel!r} ist in Tests gesperrt "
                                  "(Fake-Modell nutzen; Ausnahme nur mit @pytest.mark.netz).")

    def connect(self, adresse):
        if self.family in _INET:
            raise gesperrt(adresse)
        return orig_connect(self, adresse)

    def connect_ex(self, adresse):
        if self.family in _INET:
            raise gesperrt(adresse)
        return orig_connect_ex(self, adresse)

    def create_connection(adresse, *args, **kwargs):
        raise gesperrt(adresse)  # vor jeder Namensauflösung

    def sendto(self, daten, *args):
        if self.family in _INET:
            raise gesperrt(args[-1] if args else None)
        return orig_sendto(self, daten, *args)

    def sendmsg(self, puffer, *args):
        if self.family in _INET:
            raise gesperrt(args[2] if len(args) > 2 else None)
        return orig_sendmsg(self, puffer, *args)

    def namensaufloesung(orig):
        def gepruefte(*args, **kwargs):
            name = args[0] if args else kwargs.get("host")  # getaddrinfo(host=...) und gethostbyname(hostname=...)
            if not args and name is None:
                name = kwargs.get("hostname")
            if not _lokaler_name(name):
                raise gesperrt(name)
            return orig(*args, **kwargs)
        return gepruefte

    def rueckaufloesung(orig, host_von):
        """gethostbyaddr/getnameinfo: PTR-Abfragen; nur Loopback und localhost sind erlaubt."""
        def gepruefte(*args, **kwargs):
            host = host_von(args, kwargs)
            if not _loopback_oder_localhost(host):
                raise gesperrt(host)
            return orig(*args, **kwargs)
        return gepruefte

    orig_sendto, orig_sendmsg = socket.socket.sendto, socket.socket.sendmsg
    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", connect_ex)
    monkeypatch.setattr(socket, "create_connection", create_connection)
    monkeypatch.setattr(socket.socket, "sendto", sendto)
    monkeypatch.setattr(socket.socket, "sendmsg", sendmsg)
    for funktion in ("getaddrinfo", "gethostbyname", "gethostbyname_ex"):
        monkeypatch.setattr(socket, funktion, namensaufloesung(getattr(socket, funktion)))
    monkeypatch.setattr(socket, "gethostbyaddr", rueckaufloesung(
        socket.gethostbyaddr, lambda a, k: a[0] if a else k.get("ip_address")))
    monkeypatch.setattr(socket, "getnameinfo", rueckaufloesung(
        socket.getnameinfo, lambda a, k: _sockaddr_host(a[0] if a else k.get("sockaddr"))))


_LOKALE_NAMEN = {"localhost", "localhost.", "localhost.localdomain", "ip6-localhost", "ip6-loopback"}


def _lokaler_name(name: object) -> bool:
    """Erlaubt sind kein Name, localhost und IP-Adressen (keine DNS-Abfrage)."""
    if name is None:
        return True
    if isinstance(name, (bytes, bytearray)):
        name = bytes(name).decode("ascii", "replace")
    if not isinstance(name, str):
        return False
    if name == "" or name.lower() in _LOKALE_NAMEN:
        return True
    try:
        ipaddress.ip_address(name)  # %Zone nur bei IPv6 gültig
    except ValueError:
        return False
    return True


def _sockaddr_host(sockaddr: object) -> object:
    return sockaddr[0] if isinstance(sockaddr, tuple) and sockaddr else sockaddr


def _loopback_oder_localhost(host: object) -> bool:
    """Erlaubt für die Rückauflösung: localhost und Loopback-Adressen (andere lösen eine DNS-Abfrage aus)."""
    if isinstance(host, (bytes, bytearray)):
        host = bytes(host).decode("ascii", "replace")
    if not isinstance(host, str):
        return False
    if host.lower() in _LOKALE_NAMEN:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False
