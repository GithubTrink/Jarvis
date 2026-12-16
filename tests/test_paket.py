"""Importierbarkeit des Projektgerüsts (TASK-015, Paketstruktur)."""

from __future__ import annotations

import importlib

import pytest

UNTERPAKETE = ["core", "voice", "mem", "model", "ipc", "sec", "ops", "config"]


def test_paket_jarvis_importierbar():
    modul = importlib.import_module("jarvis")
    assert modul.__doc__


@pytest.mark.parametrize("name", UNTERPAKETE)
def test_paket_unterpaket_importierbar(name):
    modul = importlib.import_module(f"jarvis.{name}")
    assert modul.__doc__


def test_paket_jarvis_anzeige_importierbar():
    modul = importlib.import_module("jarvis_anzeige")
    assert modul.__doc__
