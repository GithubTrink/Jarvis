"""Formelsatz für die Anzeige: LaTeX-Formel → Bild (matplotlib-Mathtext), geliefert über ``image://formel/<Text>``.

Mathtext ist ein reiner Formelsetzer, kein TeX: es führt nichts aus und liest keine Dateien. Was er nicht versteht,
ergibt kein Bild; QML zeigt dann den Formeltext (siehe MarkdownAnsicht). Rechnen und Zeichnen geschehen im
Bildlade-Thread von Qt, nicht im Oberflächen-Thread.
"""

from __future__ import annotations

import io
import logging
import threading
from functools import lru_cache
from urllib.parse import unquote

from PySide6.QtCore import QSize
from PySide6.QtGui import QImage
from PySide6.QtQuick import QQuickImageProvider

log = logging.getLogger(__name__)
MAX_ZEICHEN = 500
SCHRIFTGROESSE = 30  # pt bei 100 dpi, ergibt rund 40 px Zeilenhöhe
FARBE = "#e3f7ff"  # wie Tok.farbe.text (Fließtext)


@lru_cache(maxsize=64)
def rendere_png(latex: str) -> bytes | None:
    """PNG (transparent, helle Schrift) der Formel oder ``None``, wenn sie sich nicht setzen lässt."""
    latex = latex.strip()
    if not latex or len(latex) > MAX_ZEICHEN:
        return None
    try:
        from matplotlib.figure import Figure

        figur = Figure(figsize=(0.01, 0.01))
        figur.text(0, 0, f"${latex}$", fontsize=SCHRIFTGROESSE, color=FARBE)
        puffer = io.BytesIO()
        figur.savefig(puffer, format="png", dpi=100, transparent=True, bbox_inches="tight", pad_inches=0.05)
        return puffer.getvalue()
    except Exception as exc:  # unbekannter Befehl, Syntaxfehler, matplotlib fehlt
        log.info("Formel nicht darstellbar (%s): %r", type(exc).__name__, latex[:80])
        return None


def lade_vorab() -> None:
    """Startet das Laden von matplotlib im Hintergrund (nur im echten Lauf, nicht in Tests)."""
    threading.Thread(target=_lade_matplotlib, name="jarvis-formel-laden", daemon=True).start()


def _lade_matplotlib() -> None:
    """Das Laden dauert Sekunden; es geschieht beim Start im Hintergrund, nicht erst im Bildlade-Thread von Qt."""
    try:
        import matplotlib.font_manager  # noqa: F401
        import matplotlib.mathtext  # noqa: F401
    except Exception as exc:
        log.info("matplotlib nicht ladbar (%s)", type(exc).__name__)


class FormelProvider(QQuickImageProvider):
    def __init__(self) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)

    def requestImage(self, bild_id: str, size: QSize, requested_size: QSize) -> QImage:
        daten = rendere_png(unquote(bild_id))
        bild = QImage()
        if daten is not None:
            bild.loadFromData(daten, "PNG")
        return bild
