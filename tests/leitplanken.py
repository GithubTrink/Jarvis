"""Test-Leitplanken (TASK-015, Auflage A-1): keine echten Daten, kein Schlüssel, kein Netz in Tests.

- Wächter: Öffnen von Dateien unter dem echten Datenverzeichnis (~/.local/share/jarvis) oder der echten
  Konfiguration (~/.config/jarvis) sowie jeder Datei namens ``.env`` oder ``*.env`` (nicht ``.env.example``)
  wirft ``EchteDatenFehler`` – vor jedem Zugriff auf das Dateisystem.
- Netzsperre: Verbindungen über AF_INET/AF_INET6 werfen ``NetzGesperrtFehler``; AF_UNIX bleibt erlaubt.
Aktiviert werden beide in ``tests/conftest.py`` für jeden Test.
"""

from __future__ import annotations

import builtins
import io
import os
import socket
from pathlib import Path

ENV_NAME = "." + "env"


class EchteDatenFehler(RuntimeError):
    """Ein Test wollte echte Jarvis-Daten oder eine Schlüsseldatei öffnen."""


class NetzGesperrtFehler(RuntimeError):
    """Ein Test wollte eine Netzverbindung öffnen."""


def echte_verzeichnisse() -> tuple[Path, Path]:
    heim = Path.home()
    return (heim / ".local" / "share" / "jarvis").resolve(), (heim / ".config" / "jarvis").resolve()


def pruefe_pfad(datei: object) -> None:
    """Wirft EchteDatenFehler, wenn ``datei`` ein verbotener Pfad ist. Dateideskriptoren (int) bleiben erlaubt."""
    if isinstance(datei, int):
        return
    try:
        roh = os.fsdecode(os.fspath(datei))
    except TypeError:
        return
    pfad = Path(os.path.abspath(roh))
    name = pfad.name
    if name == ENV_NAME or name.endswith(ENV_NAME):
        raise EchteDatenFehler(
            f"Test-Leitplanke: Schlüsseldatei '{name}' darf in Tests nicht geöffnet werden ({pfad}).")
    for echt in echte_verzeichnisse():
        if pfad == echt or pfad.is_relative_to(echt):
            raise EchteDatenFehler(
                f"Test-Leitplanke: Zugriff auf echte Jarvis-Daten unter {echt} ist in Tests verboten ({pfad}). "
                "Tests nutzen die temporären XDG-Verzeichnisse.")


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

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", connect_ex)
    monkeypatch.setattr(socket, "create_connection", create_connection)
