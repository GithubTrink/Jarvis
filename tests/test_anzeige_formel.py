"""Formelsatz der Anzeige: LaTeX → Bild (Mathtext) und Darstellung in der Langfassung."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("matplotlib")

from jarvis.anzeige.formel import MAX_ZEICHEN, rendere_png  # noqa: E402


def test_formel_wird_zu_png():
    daten = rendere_png(r"x_{1,2} = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}")
    assert daten is not None and daten.startswith(b"\x89PNG")


def test_nicht_darstellbares_und_zu_langes_ergibt_kein_bild():
    assert rendere_png(r"\begin{pmatrix} 1 \end{pmatrix}") is None
    assert rendere_png("   ") is None
    assert rendere_png("x" * (MAX_ZEICHEN + 1)) is None
