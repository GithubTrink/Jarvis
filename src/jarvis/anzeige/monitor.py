"""Monitorwahl (SWR-UI-001): ``anzeige.monitor`` = Anschlussname (``QScreen.name()``), sonst primärer Monitor."""

from __future__ import annotations


def waehle_screen(screens, primaer, name):
    if name:
        for screen in screens:
            if screen.name() == name:
                return screen
    return primaer
