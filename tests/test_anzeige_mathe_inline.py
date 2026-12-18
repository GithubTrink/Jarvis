"""Einfache Formeln im Fließtext werden als Unicode gezeigt, nicht als rohes ``$…$``."""

from __future__ import annotations

import pytest

from jarvis.anzeige.markdown import bereite_auf
from jarvis.anzeige.mathe_inline import inline_formeln


@pytest.mark.parametrize("roh, erwartet", [
    ("Diskriminante $D = b^2 - 4ac$:", "Diskriminante D = b² - 4ac:"),
    ("$x_1 = 3$ und $x_2 = 2$", "x₁ = 3 und x₂ = 2"),
    ("$\\frac{-b \\pm \\sqrt{b^2-4ac}}{2a}$", "(-b ± √(b²-4ac))/(2a)"),
    ("$a \\neq 0$ gilt", "a ≠ 0 gilt"),
    ("Kosten 5 $ und 6 $ heute", "Kosten 5 $ und 6 $ heute"),
    ("ohne Formel", "ohne Formel"),
])
def test_inline_formeln(roh, erwartet):
    assert inline_formeln(roh) == erwartet


def test_absatz_im_blockmodell_enthaelt_kein_dollar_der_formel():
    (block, *_) = bereite_auf("Beispiel: $x^2 - 5x + 6 = 0$ ergibt $x_1 = 3$.", vorspann=False)
    assert block["text"] == "Beispiel: x² - 5x + 6 = 0 ergibt x₁ = 3."
